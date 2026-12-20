import unittest
from math import hypot,pi,tau
from morphogenesis.mechanics.geneva import (
    Geneva,pose,local_pin,slot_outline,wheel_mesh,parts,mesh_for,
    transform,animation_targets,animation_plan
)
from morphogenesis.topology.analysis import analyze_topology


class TestGeneva(unittest.TestCase):
    def test_index_and_dwell(self):
        for n in (4,5,6):
            s=Geneva(n)
            start=pose(s,0).wheel
            self.assertAlmostEqual(pose(s,1).wheel-start,-s.sector)
            self.assertAlmostEqual(pose(s,n).wheel-start,-tau)
            self.assertAlmostEqual(pose(s,.5).wheel-start,-s.sector/2)
            self.assertAlmostEqual(pose(s,.05).wheel,start)
            self.assertAlmostEqual(pose(s,.95).wheel,start-s.sector)
            self.assertAlmostEqual(s.dwell_fraction,.5+1/n)

    def test_pin_alignment(self):
        for n in (4,5,6):
            s=Geneva(n)
            for i in range(n*300+1):
                p=pose(s,i/300)
                self.assertAlmostEqual(hypot(*p.pin),s.pin_orbit)
                if p.engaged:
                    x,y=local_pin(s,p)
                    self.assertLess(abs(y),1e-12)
                    self.assertGreaterEqual(x,s.slot_root_center-1e-12)
                    self.assertLessEqual(x,s.wheel_radius+1e-12)
                    self.assertLess(s.pin_radius,s.slot_half_width)

    def test_endpoints(self):
        for n in (4,5,6):
            s=Geneva(n)
            for sign in (-1,1):
                t=(pi+sign*s.half_engagement)/tau
                p=pose(s,t)
                self.assertAlmostEqual(p.wheel_derivative,0,places=10)
                self.assertAlmostEqual(p.wheel,pi+s.half_index-(0 if sign<0 else s.sector))
                h=1e-7
                self.assertLess(abs(pose(s,t+h).wheel-pose(s,t-h).wheel),1e-10)

    def test_velocity(self):
        s=Geneva()
        h=1e-6
        for t in (.1,.41,.5,.59,.9):
            d=(pose(s,t+h).wheel-pose(s,t-h).wheel)/(2*h*tau)
            self.assertAlmostEqual(d,pose(s,t).wheel_derivative,places=8)

    def test_geometry(self):
        for n in (4,5,6):
            s=Geneva(n)
            v,f=wheel_mesh(s)
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["orientable"] and r["manifold"])
            self.assertEqual(r["euler_characteristic"],2)
            self.assertEqual(r["connected_components"],1)
            self.assertAlmostEqual(max(hypot(*p) for p in slot_outline(s)),s.wheel_radius)
        model=parts(Geneva())
        self.assertEqual(len(model),8)
        self.assertEqual(len({p.name for p in model}),8)
        self.assertEqual(sum(len(animation_targets(p)) for p in model),5)
        for p in model:
            v,f=mesh_for(p,Geneva())
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["orientable"] and r["manifold"])
            self.assertEqual(r["euler_characteristic"],2)

    def test_slot_polygon(self):
        from morphogenesis.mechanics.kinematics import _cross
        for n in (4,5,6):
            outline=slot_outline(Geneva(n))
            edges=list(zip(outline,outline[1:]+outline[:1]))
            area=sum(a[0]*b[1]-a[1]*b[0] for a,b in edges)/2
            self.assertGreater(area,0)
            for i,(a,b) in enumerate(edges):
                for c,d in edges[i+1:]:
                    self.assertFalse(_cross(a,b,c)*_cross(a,b,d)<0 and
                                     _cross(c,d,a)*_cross(c,d,b)<0)

    def test_cycle_and_rejection(self):
        s=Geneva()
        p=animation_plan(s)
        self.assertEqual(p["frame_end"],145)
        self.assertEqual(p["duration_seconds"],6)
        for part in parts(s):
            a,x=transform(part,pose(s,0))
            b,y=transform(part,pose(s,s.slots))
            self.assertTrue(all(abs(i-j)<1e-12 for i,j in zip(a,b)))
            self.assertAlmostEqual((y-x)/tau,round((y-x)/tau))
        for args in ((3,2),(7,2),(4,0),(4,float("nan"))):
            with self.assertRaises(ValueError):
                Geneva(*args)
        with self.assertRaises(ValueError):
            animation_plan(Geneva(6),frames_per_turn=60)


if __name__=="__main__":
    unittest.main()
