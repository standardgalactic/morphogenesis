import unittest
from math import hypot,tau
from morphogenesis.mechanics.cams import (
    EccentricCam,pose,parts,mesh_for,animation_targets,transform,
    contact_residual,interpolation_report,animation_plan
)
from morphogenesis.topology.analysis import analyze_topology


class TestCams(unittest.TestCase):
    def test_contact(self):
        for s in (EccentricCam(),EccentricCam(1,.10,.20),EccentricCam(2,.90,.80)):
            lo,hi=s.travel
            for i in range(361):
                p=pose(s,i/360)
                self.assertLess(abs(contact_residual(s,p.angle,p.follower)),1e-12)
                self.assertAlmostEqual(hypot(p.contact[0]-p.center[0],
                                             p.contact[1]-p.center[1]),s.radius)
                self.assertAlmostEqual(hypot(p.contact[0],p.contact[1]-p.follower),s.roller_radius)
                self.assertTrue(lo-1e-12<=p.follower<=hi+1e-12)

    def test_stroke(self):
        s=EccentricCam()
        self.assertAlmostEqual(pose(s,.25).follower,s.travel[1])
        self.assertAlmostEqual(pose(s,.75).follower,s.travel[0])
        self.assertAlmostEqual(pose(s,.25).follower-pose(s,.75).follower,s.stroke)
        self.assertAlmostEqual(pose(s,0).follower,pose(s,1).follower)
        self.assertAlmostEqual(pose(s,.25).derivative,0)

    def test_velocity(self):
        s=EccentricCam()
        h=1e-6
        for t in (.13,.31,.63,.87):
            derivative=(pose(s,t+h).follower-pose(s,t-h).follower)/(2*h*tau)
            self.assertAlmostEqual(pose(s,t).derivative,derivative,places=8)

    def test_topology_and_motion(self):
        s=EccentricCam()
        model=parts(s)
        self.assertEqual(len(model),10)
        self.assertEqual(len({p.name for p in model}),10)
        self.assertEqual(sum(len(animation_targets(p)) for p in model),4)
        for part in model:
            v,f=mesh_for(part,s)
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["orientable"] and r["manifold"])
            self.assertEqual(r["euler_characteristic"],2)
            self.assertEqual(r["connected_components"],1)
            if part.motion=="fixed":
                self.assertEqual(transform(part,pose(s,.3)),(part.position,0.))
            if part.kind=="eccentric":
                self.assertAlmostEqual(sum(p[0] for p in v)/len(v),s.eccentricity)

    def test_guide(self):
        for s in (EccentricCam(),EccentricCam(1,.45,.2)):
            d={p.name:p for p in parts(s)}
            bed,stem,base=(d[k] for k in ("guide_bed","follower_stem","bedplate"))
            top=base.position[2]+base.dimensions[-1]/2
            for name in ("guide_bed","guide_left","guide_right","main_bearing"):
                p=d[name]
                self.assertAlmostEqual(p.position[2]-p.dimensions[-1]/2,top)
            self.assertAlmostEqual(bed.position[2]+bed.dimensions[-1]/2,stem.position[2]-stem.dimensions[-1]/2)
            guide_lo=bed.position[1]-bed.dimensions[1]/2
            self.assertGreater(guide_lo,s.radius+s.eccentricity)
            self.assertGreater(s.travel[0]+1.68*s.radius,guide_lo)

    def test_interpolation(self):
        s=EccentricCam()
        a,b=[interpolation_report(s,animation_plan(n)) for n in (30,60)]
        self.assertLess(b["key_contact_residual"],1e-12)
        for key in ("midpoint_max_gap","midpoint_max_penetration"):
            self.assertLess(b[key],a[key]*.27)
            self.assertLess(b[key],.002)

    def test_rejection(self):
        for args in ((0,.2,.2),(1,0,.2),(1,.9,.3),(1,.2,.5),(float("nan"),.2,.3)):
            with self.assertRaises(ValueError):
                EccentricCam(*args)
        with self.assertRaises(ValueError):
            pose(EccentricCam(),float("inf"))


if __name__=="__main__":
    unittest.main()
