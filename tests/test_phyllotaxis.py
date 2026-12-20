import unittest
from collections import defaultdict
from math import pi, tau, isfinite

from morphogenesis.geometry.phyllotaxis import (
    GOLDEN_ANGLE, BOTANICAL, spiral_angles, leaf, succulent, ellipsoid
)
from morphogenesis.topology.analysis import analyze_topology


class TestPhyllotaxis(unittest.TestCase):
    def test_golden_angle(self):
        self.assertAlmostEqual(GOLDEN_ANGLE*180/pi,137.50776405003785)
        angles = spiral_angles(240)
        self.assertEqual(len(set(angles)),240)
        for a,b in zip(angles,angles[1:]):
            self.assertAlmostEqual((b-a)%tau,GOLDEN_ANGLE)

    def test_catalogue(self):
        for name,generate in BOTANICAL.items():
            with self.subTest(name=name):
                asset = generate()
                v,f = asset.vertices,asset.faces
                self.assertEqual(len(asset.materials),len(f))
                self.assertTrue(all(isfinite(x) for p in v for x in p))
                report = analyze_topology(v,f)
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["connected_components"],asset.organs+1)
                self.assertEqual(report["euler_characteristic"],2*(asset.organs+1))
                self.assertLess(len(v),30000)

    def test_winding(self):
        for v,f in (leaf(0,0.2,0.3,1,0.4,0.3,0.2,0.08),
                    ellipsoid((0,0,0),(1,1,1))):
            edges = defaultdict(list)
            volume = 0
            for face in f:
                for a,b in zip(face,face[1:]+face[:1]):
                    edges[tuple(sorted((a,b)))].append(a<b)
                x,y,z = v[face[0]]
                for a,b in zip(face[1:],face[2:]):
                    u,w,t = v[a]
                    p,q,r = v[b]
                    volume += x*(w*r-t*q)+y*(t*p-u*r)+z*(u*q-w*p)
            self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))
            self.assertGreater(volume,0)

    def test_deterministic(self):
        self.assertEqual(succulent(8),succulent(8))
        self.assertNotEqual(succulent(8),succulent(9))

    def test_budget(self):
        for count in (0,-1,513,1.5):
            with self.assertRaises(ValueError):
                spiral_angles(count)


if __name__ == "__main__":
    unittest.main()
