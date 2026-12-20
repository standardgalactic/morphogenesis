import unittest
from math import isfinite
from collections import defaultdict
from morphogenesis.geometry.textiles import (
    TEXTILES, crossing, weave_centers, woven_shell, braid, panel
)
from morphogenesis.topology.analysis import analyze_topology


class TestTextiles(unittest.TestCase):
    def test_crossings(self):
        for pattern in ("plain","twill"):
            warp,weft=weave_centers(pattern=pattern)
            for i in range(12):
                for j in range(12):
                    a=warp[i][4+8*j]
                    b=weft[j][4+8*i]
                    self.assertAlmostEqual(a[0],b[0])
                    self.assertAlmostEqual(a[1],b[1])
                    self.assertAlmostEqual(a[2]-b[2],0.15*crossing(i,j,pattern))
                    self.assertGreater(abs(a[2]-b[2]),2*0.052)

    def test_topology(self):
        for name,generate in TEXTILES.items():
            with self.subTest(name=name):
                asset=generate()
                r=analyze_topology(asset.vertices,asset.faces)
                self.assertTrue(r["closed"])
                self.assertTrue(r["orientable"])
                self.assertEqual(r["connected_components"],asset.strands)
                self.assertEqual(r["euler_characteristic"],2*(asset.strands-asset.loops))
                self.assertEqual(len(asset.faces),len(asset.materials))
                self.assertTrue(all(isfinite(x) for v in asset.vertices for x in v))
                edges=defaultdict(list)
                for face in asset.faces:
                    for a,b in zip(face,face[1:]+face[:1]):
                        edges[tuple(sorted((a,b)))].append(a<b)
                self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_counts(self):
        self.assertEqual(panel().strands,24)
        self.assertEqual(woven_shell().loops,11)
        self.assertEqual(braid().loops,3)

    def test_determinism(self):
        self.assertEqual(braid(2),braid(2))
        self.assertNotEqual(braid(2),braid(3))

    def test_limits(self):
        for func,args in ((braid,(9,)),(panel,("plain",100)),(woven_shell,(15,))):
            with self.assertRaises(ValueError):
                func(*args)


if __name__=="__main__":
    unittest.main()
