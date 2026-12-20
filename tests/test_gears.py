from collections import defaultdict
from math import pi, cos, radians, hypot
import unittest

from morphogenesis.mechanics.gears import Gear, tooth_profile, profile, gear_mesh, pair_layout
from morphogenesis.topology.analysis import analyze_topology


class TestGears(unittest.TestCase):
    def test_reference_radii(self):
        g = Gear(teeth=24, module=.2)
        self.assertAlmostEqual(g.pitch, 2.4)
        self.assertAlmostEqual(g.base, 2.4*cos(radians(20)))
        self.assertAlmostEqual(g.outer, 2.6)
        self.assertAlmostEqual(g.root, 2.15)
        self.assertAlmostEqual(g.half_angle(g.pitch)*2*g.pitch, g.pitch_thickness)

    def test_involute(self):
        g = Gear()
        for r in (g.base, g.pitch, g.outer):
            t = g.involute_parameter(r)
            self.assertAlmostEqual(g.base*hypot(1, t), r)
        self.assertGreater(g.half_angle(g.base), g.half_angle(g.outer))
        with self.assertRaises(ValueError):
            g.involute_parameter(g.base*.99)

    def test_periodicity_and_order(self):
        for teeth in (18, 24, 48, 96):
            g = Gear(teeth=teeth)
            s = tooth_profile(g)
            p = profile(g)
            self.assertEqual(len(p), teeth*len(s))
            self.assertTrue(all(a[0] < b[0] for a, b in zip(p, p[1:])))
            self.assertLess(p[-1][0], p[0][0]+2*pi)
            self.assertAlmostEqual(min(r for a,r in s), g.root)
            self.assertAlmostEqual(max(r for a,r in s), g.outer)
            for (a,r), (b,q) in zip(p, p[len(s):]):
                self.assertAlmostEqual(b-a, g.step)
                self.assertAlmostEqual(q,r)

    def test_mesh_topology(self):
        for g in (Gear(teeth=18), Gear(teeth=32), Gear(teeth=64)):
            v,f = gear_mesh(g)
            r = analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["manifold"] and r["orientable"])
            self.assertEqual(r["connected_components"],1)
            self.assertEqual(r["euler_characteristic"],0)
            edges = defaultdict(list)
            for face in f:
                for a,b in zip(face,face[1:]+face[:1]):
                    edges[tuple(sorted((a,b)))].append(a<b)
            self.assertTrue(all(sorted(e)==[False, True] for e in edges.values()))
            # Consistent outward orientation: signed volume positive,
            # equal to the difference of two planar polygon areas times width.
            def area(points):
                return sum(a[0]*b[1]-a[1]*b[0]
                           for a,b in zip(points,points[1:]+points[:1]))/2
            n=len(v)//4
            expected=(area(v[:n])-area(v[2*n:3*n]))*g.width
            volume=0.
            for face in f:
                a=v[face[0]]
                for i in range(1,len(face)-1):
                    b,c=v[face[i]],v[face[i+1]]
                    volume+=(a[0]*(b[1]*c[2]-b[2]*c[1])
                             +a[1]*(b[2]*c[0]-b[0]*c[2])
                             +a[2]*(b[0]*c[1]-b[1]*c[0]))/6
            self.assertGreater(volume,0)
            self.assertAlmostEqual(volume,expected,places=7)

    def test_pair(self):
        a,b=Gear(teeth=20),Gear(teeth=40)
        p=pair_layout(a,b)
        self.assertAlmostEqual(p["center_distance"],3.6)
        self.assertAlmostEqual(p["rotation_ratio"],-.5)
        self.assertAlmostEqual((pi-p["second_phase"])/b.step,.5)
        for other in (Gear(module=.13), Gear(pressure_angle=25)):
            with self.assertRaises(ValueError):
                pair_layout(a,other)

    def test_bounds(self):
        for args in ({"teeth":17},{"teeth":97},{"module":0},
                     {"pressure_angle":15},{"bore_ratio":1},
                     {"flank_samples":100},{"width":float("nan")}):
            with self.assertRaises(ValueError):
                Gear(**args)


if __name__ == "__main__":
    unittest.main()
