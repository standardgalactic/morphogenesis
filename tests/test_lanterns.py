import unittest
from collections import defaultdict
from dataclasses import replace
from math import hypot

from morphogenesis.geometry.lanterns import LANTERNS, Lantern, lantern_mesh
from morphogenesis.topology.analysis import analyze_topology


class TestLanterns(unittest.TestCase):
    def test_topology(self):
        for name,spec in LANTERNS.items():
            with self.subTest(name=name):
                v,f = lantern_mesh(spec)
                report = analyze_topology(v,f)
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["connected_components"],1)
                self.assertEqual(report["genus"],spec.columns*spec.rows+1)
                edges = defaultdict(list)
                for face in f:
                    for a,b in zip(face,face[1:]+face[:1]):
                        edges[tuple(sorted((a,b)))].append(a<b)
                self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_radial_thickness(self):
        spec = LANTERNS["orbital"]
        v,_ = lantern_mesh(spec)
        n = len(v)//2
        for a,b in zip(v[:n],v[n:]):
            self.assertEqual(a[2],b[2])
            self.assertAlmostEqual(hypot(*a[:2])-hypot(*b[:2]),spec.wall)

    def test_outward_orientation(self):
        v,f = lantern_mesh(LANTERNS["honeycomb"])
        volume = 0
        for a,b,c,d in f:
            x,y,z = v[a]
            for i,j in ((b,c),(c,d)):
                u,w,t = v[i]
                p,q,r = v[j]
                volume += x*(w*r-t*q)+y*(t*p-u*r)+z*(u*q-w*p)
        self.assertGreater(volume,0)

    def test_determinism_and_twist(self):
        spec = LANTERNS["helical_diamond"]
        v,f = lantern_mesh(spec)
        self.assertEqual((v,f),lantern_mesh(spec))
        u,g = lantern_mesh(replace(spec,turns=0))
        self.assertNotEqual(u,v)
        self.assertEqual(g,f)

    def test_limits(self):
        for values in ({"columns":33},{"rows":13},{"wall":1},{"opening":0.5},
                       {"aperture":"star"},{"turns":float("nan")},{"turns":1},
                       {"columns":32,"rows":12}):
            with self.subTest(values=values), self.assertRaises(ValueError):
                Lantern(**values)


if __name__ == "__main__":
    unittest.main()
