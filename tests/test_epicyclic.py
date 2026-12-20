import unittest
from fractions import Fraction
from math import hypot,tau
from morphogenesis.mechanics.epicyclic import (
    Planetary,pose,phase_residuals,ring_profile,ring_mesh,parts,mesh_for,
    animation_plan,animation_targets,transform,orbit_residual
)
from morphogenesis.topology.analysis import analyze_topology


class TestEpicyclic(unittest.TestCase):
    def test_ratios(self):
        s=Planetary()
        self.assertEqual(s.ring,72)
        self.assertEqual(s.carrier_ratio,Fraction(1,4))
        self.assertEqual(s.planet_ratio,Fraction(-1,2))
        for s in (s,Planetary(18,18,3),Planetary(20,22,3)):
            c,p=s.carrier_ratio,s.planet_ratio
            self.assertEqual(s.sun*(1-c),s.ring*c)
            self.assertEqual(s.sun*(1-c),-s.planet*(p-c))
            self.assertEqual(s.ring*(0-c),s.planet*(p-c))

    def test_geometry_and_phase(self):
        for s in (Planetary(),Planetary(18,18,3),Planetary(20,22,3),Planetary(21,21,3),Planetary(24,24,4)):
            for i in range(121):
                p=pose(s,i/20)
                self.assertLess(orbit_residual(s,p),1e-12)
                for a,b in phase_residuals(s,p):
                    self.assertLess(max(abs(a),abs(b)),1e-10)
                for a,b in zip(p.planets,p.planets[1:]+p.planets[:1]):
                    self.assertGreater(hypot(a.center[0]-b.center[0],a.center[1]-b.center[1]),
                                       2*s.planet_gear.outer)

    def test_ring(self):
        s=Planetary()
        profile=ring_profile(s)
        self.assertTrue(all(a[0]<b[0] for a,b in zip(profile,profile[1:])))
        self.assertAlmostEqual(min(r for _,r in profile),s.ring*s.module/2-s.module)
        self.assertAlmostEqual(max(r for _,r in profile),s.ring*s.module/2+1.25*s.module)
        v,f=ring_mesh(s)
        r=analyze_topology(v,f)
        self.assertTrue(r["closed"] and r["manifold"] and r["orientable"])
        self.assertEqual(r["euler_characteristic"],0)
        from collections import defaultdict
        edges=defaultdict(list)
        for face in f:
            for a,b in zip(face,face[1:]+face[:1]):
                edges[tuple(sorted((a,b)))].append(a<b)
        self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_parts(self):
        s=Planetary()
        model=parts(s)
        self.assertEqual(len(model),12)
        self.assertEqual(len({p.name for p in model}),12)
        self.assertEqual(sum(len(animation_targets(p)) for p in model),17)
        for part in model:
            v,f=mesh_for(part,s)
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["manifold"] and r["orientable"])
            self.assertEqual(r["connected_components"],1)
            self.assertEqual(r["euler_characteristic"],0 if part.kind in ("ring","sun","planet") else 2)
            if part.kind=="ring":
                self.assertEqual(transform(part,pose(s,0)),transform(part,pose(s,.5)))

    def test_cycle_and_budget(self):
        s=Planetary()
        a=animation_plan(s)
        self.assertEqual(a["driver_turns"],4)
        self.assertEqual(a["frame_end"],97)
        self.assertEqual(a["duration_seconds"],4)
        for part in parts(s):
            x,u=transform(part,pose(s,0))
            y,v=transform(part,pose(s,a["driver_turns"]))
            self.assertTrue(all(abs(a-b)<1e-12 for a,b in zip(x,y)))
            self.assertAlmostEqual((v-u)/tau,round((v-u)/tau))
        with self.assertRaises(ValueError):
            animation_plan(Planetary(20,22,3))

    def test_rejections(self):
        for args in ((17,24,3),(24,24,5),(24,22,3),(48,48,3),(18,38,4)):
            with self.assertRaises(ValueError):
                Planetary(*args)

if __name__=="__main__":
    unittest.main()
