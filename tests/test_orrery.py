import unittest
from math import hypot,tau
from morphogenesis.mechanics.orrery import (
    Orrery,orbits,moon_radius,moon_ratio,pose,parts,sphere,mesh_for,
    transform,animation_targets,animation_plan,radius_residuals
)
from morphogenesis.topology.analysis import analyze_topology


class TestOrrery(unittest.TestCase):
    def test_orbits(self):
        for s in (Orrery(),Orrery(.5,True),Orrery(2)):
            for i in range(241):
                p=pose(s,i/120)
                self.assertLess(max(radius_residuals(s,p)),1e-12)
                for j,a in enumerate(p.planets):
                    for k,b in enumerate(p.planets[:j]):
                        spec=orbits(s)
                        self.assertGreater(hypot(a.center[0]-b.center[0],a.center[1]-b.center[1]),
                                           spec[j].body_radius+spec[k].body_radius)
                for j,a in enumerate(p.planets):
                    self.assertGreater(hypot(a.center[0]-p.moon_center[0],a.center[1]-p.moon_center[1]),
                                       orbits(s)[j].body_radius+.1*s.scale)

    def test_ratios(self):
        s=Orrery()
        a,b=pose(s,0),pose(s,1)
        for j,o in enumerate(orbits(s)):
            self.assertAlmostEqual((b.planets[j].angle-a.planets[j].angle)/tau,float(o.ratio))
        self.assertAlmostEqual((b.moon_angle-a.moon_angle)/tau,float(moon_ratio(s)))
        self.assertAlmostEqual(float(moon_ratio(s)-orbits(s)[1].ratio),2.5)

    def test_cycle(self):
        for s in (Orrery(),Orrery(1,True)):
            a=animation_plan(s)
            self.assertEqual(a["driver_turns"],2)
            self.assertEqual(a["frame_end"],121)
            self.assertEqual(a["duration_seconds"],5)
            for part in parts(s):
                x,u=transform(part,pose(s,0))
                y,v=transform(part,pose(s,a["driver_turns"]))
                self.assertTrue(all(abs(i-j)<1e-12 for i,j in zip(x,y)))
                self.assertAlmostEqual((v-u)/tau,round((v-u)/tau))

    def test_meshes(self):
        s=Orrery()
        model=parts(s)
        self.assertEqual(len(model),22)
        self.assertEqual(len({p.name for p in model}),22)
        self.assertEqual(sum(len(animation_targets(p)) for p in model),16)
        from collections import defaultdict
        for part in model:
            v,f=mesh_for(part,s)
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["manifold"] and r["orientable"])
            self.assertEqual(r["connected_components"],1)
            self.assertEqual(r["euler_characteristic"],0 if part.kind=="annulus" else 2)
            edges=defaultdict(list)
            for face in f:
                for a,b in zip(face,face[1:]+face[:1]):
                    edges[tuple(sorted((a,b)))].append(a<b)
            self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_rejection(self):
        for args in ((0,),(2.1,),(float("nan"),),(1,1)):
            with self.assertRaises(ValueError):
                Orrery(*args)
        for args in ((0,60),(24,121),(24,12)):
            with self.assertRaises(ValueError):
                animation_plan(Orrery(),*args)
        with self.assertRaises(ValueError):
            sphere(-1)


if __name__=="__main__":
    unittest.main()
