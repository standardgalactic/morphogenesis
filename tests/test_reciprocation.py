import unittest
from math import hypot
from morphogenesis.mechanics.reciprocation import (
    SliderCrank, pose, parts, mesh_for, transform, animation_targets,
    animation_plan, joint_error, interpolation_report
)
from morphogenesis.topology.analysis import analyze_topology


class TestReciprocation(unittest.TestCase):
    def test_linkage(self):
        for spec in (SliderCrank(),SliderCrank(.25,.7),SliderCrank(2,12)):
            lo,hi=spec.travel
            for i in range(361):
                p=pose(spec,i/360)
                self.assertTrue(lo-1e-12<=p.slider<=hi+1e-12)
                self.assertAlmostEqual(hypot(*p.crankpin),spec.radius)
                self.assertAlmostEqual(hypot(p.slider-p.crankpin[0],p.crankpin[1]),spec.rod_length)
                self.assertLess(joint_error(spec,p.crankpin,p.slider,p.rod_angle),1e-12)

    def test_dead_centers(self):
        s=SliderCrank()
        for turns,x in ((0,s.travel[1]),(.5,s.travel[0]),(1,s.travel[1])):
            p=pose(s,turns)
            self.assertAlmostEqual(p.slider,x)
            self.assertAlmostEqual(p.rod_angle,0)
            self.assertAlmostEqual(p.slider_derivative,0)
        self.assertAlmostEqual(s.travel[1]-s.travel[0],s.stroke)

    def test_velocity(self):
        s=SliderCrank()
        from math import tau
        h=1e-6
        for t in (.13,.31,.63,.87):
            p=pose(s,t)
            derivative=(pose(s,t+h).slider-pose(s,t-h).slider)/(2*h*tau)
            self.assertAlmostEqual(p.slider_derivative,derivative,places=8)

    def test_parts(self):
        s=SliderCrank()
        model=parts(s)
        self.assertEqual(len(model),10)
        self.assertEqual(len({p.name for p in model}),10)
        self.assertEqual(sum(len(animation_targets(p)) for p in model),6)
        for part in model:
            v,f=mesh_for(part,s)
            r=analyze_topology(v,f)
            self.assertTrue(r["closed"] and r["orientable"] and r["manifold"])
            self.assertEqual(r["euler_characteristic"],2)
            self.assertEqual(r["connected_components"],1)
            for t in (0,.25,.5,1):
                position,angle=transform(part,pose(s,t))
                if part.motion=="fixed":
                    self.assertEqual(position,part.position)
                    self.assertEqual(angle,0)

    def test_guide_envelope(self):
        s=SliderCrank()
        p={part.name:part for part in parts(s)}
        base=p["bedplate"]
        top=base.position[2]+base.dimensions[2]/2
        for name in ("guide_bed","guide_left","guide_right","main_bearing"):
            part=p[name]
            self.assertAlmostEqual(part.position[2]-part.dimensions[-1]/2,top)
        slider=p["slider"]
        bed=p["guide_bed"]
        self.assertAlmostEqual(bed.position[2]+bed.dimensions[2]/2,
                               slider.position[2]-slider.dimensions[2]/2)
        for t in (0,.25,.5,1):
            x=pose(s,t).slider
            self.assertLessEqual(bed.position[0]-bed.dimensions[0]/2,x-slider.dimensions[0]/2)
            self.assertGreaterEqual(bed.position[0]+bed.dimensions[0]/2,x+slider.dimensions[0]/2)

    def test_sampling(self):
        s=SliderCrank()
        a=interpolation_report(s,animation_plan(30))
        b=interpolation_report(s,animation_plan(60))
        self.assertLess(b["key_joint_residual"],1e-12)
        self.assertLess(b["midpoint_joint_residual"],a["midpoint_joint_residual"]*.26)
        self.assertLess(b["midpoint_joint_residual"],.005)
        self.assertEqual(animation_plan()["frame_end"],61)
        self.assertEqual(animation_plan()["duration_seconds"],2)

    def test_rejection(self):
        for args in ((0,1),(.8,.6),(.8,1.2),(.8,6),(float("nan"),3)):
            with self.assertRaises(ValueError):
                SliderCrank(*args)
        for args in ((12,30),(121,30),(60,0)):
            with self.assertRaises(ValueError):
                animation_plan(*args)
        with self.assertRaises(ValueError):
            pose(SliderCrank(),float("inf"))


if __name__=="__main__":
    unittest.main()
