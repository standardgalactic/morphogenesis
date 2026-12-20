import unittest
from math import isfinite
from collections import Counter

from morphogenesis.geometry.branching import (
    STYLES, MAX_BRANCHES, SIDES, STEPS, grow, branch_mesh, predicted_count, metrics
)
from morphogenesis.topology.analysis import analyze_topology


class TestBranching(unittest.TestCase):
    def test_prediction(self):
        for name, style in STYLES.items():
            branches = grow(name)
            self.assertEqual(len(branches), predicted_count(style.forks, style.depth))
            self.assertEqual(metrics(branches)["tips"], style.forks**style.depth)

    def test_budget(self):
        for args in ({"depth": 8, "forks": 3}, {"depth": 9}, {"seed": -1}, {"forks": 4}):
            with self.assertRaises(ValueError):
                grow("winter_tree", **args)
        self.assertLessEqual(len(grow("winter_tree", depth=7)), MAX_BRANCHES)

    def test_reproducibility(self):
        self.assertEqual(grow("winter_tree", 19), grow("winter_tree", 19))
        self.assertNotEqual(grow("winter_tree", 19), grow("winter_tree", 20))

    def test_tree_structure(self):
        for name, style in STYLES.items():
            branches = grow(name)
            counts = Counter(b.parent for b in branches)
            self.assertEqual(counts[None], 1)
            for i, b in enumerate(branches):
                self.assertGreater(b.radius, b.tip_radius)
                self.assertGreater(b.tip_radius, 0)
                self.assertEqual(counts[i], style.forks if b.level < style.depth else 0)
                if b.parent is not None:
                    self.assertLess(b.parent, i)
                    p = branches[b.parent]
                    self.assertEqual(b.points[0], p.points[-1])
                    self.assertEqual(b.level, p.level+1)
                    self.assertLess(b.radius, p.tip_radius)
                    self.assertAlmostEqual(style.forks*b.radius**2, .97**2*p.radius**2)

    def test_planarity(self):
        self.assertTrue(all(p[1] == 0 for b in grow("gilded_filigree") for p in b.points))

    def test_mesh(self):
        for name in STYLES:
            with self.subTest(name=name):
                branches = grow(name)
                v, f = branch_mesh(branches)
                self.assertEqual(len(v), len(branches)*(STEPS+1)*SIDES)
                self.assertTrue(all(isfinite(x) for p in v for x in p))
                r = analyze_topology(v, f)
                self.assertTrue(r["closed"] and r["manifold"] and r["orientable"])
                self.assertEqual(r["connected_components"], len(branches))
                self.assertEqual(r["euler_characteristic"], 2*len(branches))


if __name__ == "__main__":
    unittest.main()
