import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from morphogenesis.mechanics.gltf_animation import read_glb, write_glb, merge_rotor_clips
from fractions import Fraction
from math import pi, tau, sin, cos

from morphogenesis.mechanics.gears import Gear
from morphogenesis.mechanics.kinematics import (
    train, cycle_turns, animation_plan, pose, interference_sample,
    proper_boundary_crossing, Rotor
)


class TestKinematics(unittest.TestCase):
    def setUp(self):
        self.rotors=train(Gear(teeth=n) for n in (20,30,40))

    def test_ratios(self):
        self.assertEqual([r.ratio for r in self.rotors],
                         [Fraction(1), Fraction(-2,3), Fraction(1,2)])
        for a,b in zip(self.rotors,self.rotors[1:]):
            self.assertAlmostEqual(b.x-a.x,a.gear.pitch+b.gear.pitch)
            self.assertEqual(a.ratio*a.gear.teeth,-b.ratio*b.gear.teeth)

    def test_phase(self):
        for t in (0.,.013,.12,1.3,5.9):
            angles=pose(self.rotors,t)
            for i,(a,b) in enumerate(zip(self.rotors,self.rotors[1:])):
                q=-angles[i]/a.gear.step+(pi-angles[i+1])/b.gear.step
                self.assertAlmostEqual(q-round(q-.5),.5,places=9)

    def test_cycle(self):
        self.assertEqual(cycle_turns(self.rotors),6)
        p=animation_plan(self.rotors)
        self.assertEqual(p["frame_end"],145)
        self.assertEqual(p["duration_seconds"],6.)
        for a,b in zip(pose(self.rotors,0),pose(self.rotors,6)):
            self.assertAlmostEqual(cos(a),cos(b))
            self.assertAlmostEqual(sin(a),sin(b))

    def test_budget(self):
        with self.assertRaises(ValueError):
            animation_plan(self.rotors,max_frames=100)
        with self.assertRaises(ValueError):
            animation_plan(self.rotors,frames_per_turn=60)
        with self.assertRaises(ValueError):
            train([Gear(), Gear(module=.13)])
        with self.assertRaises(ValueError):
            interference_sample(self.rotors,1000)
        with self.assertRaises(ValueError):
            pose(self.rotors,float("nan"))

    def test_sampled_interference(self):
        for rotors in (self.rotors,train([Gear(teeth=20),Gear(teeth=40)])):
            for r in interference_sample(rotors,24):
                self.assertEqual(r["crossing_samples"],[])
        a,b=train([Gear(teeth=20),Gear(teeth=40)])
        # Align opposing tooth centers so the model deliberately intersects.
        bad=Rotor(b.gear,b.x,b.phase+b.gear.step/2,b.ratio)
        self.assertTrue(interference_sample((a,bad),24)[0]["crossing_samples"])

    def test_polygon_crossing(self):
        a=((-1,-1),(1,-1),(1,1),(-1,1))
        b=((0,-2),(2,-2),(2,0),(0,0))
        c=((2,2),(3,2),(3,3),(2,3))
        self.assertTrue(proper_boundary_crossing(a,b))
        self.assertFalse(proper_boundary_crossing(a,c))

    def test_clip_merge(self):
        doc={"nodes":[{"name":"a"},{"name":"b"}],"animations":[
            {"samplers":[{"input":0,"output":1}],"channels":[
                {"sampler":0,"target":{"node":0,"path":"rotation"}}]},
            {"samplers":[{"input":2,"output":3}],"channels":[
                {"sampler":0,"target":{"node":1,"path":"rotation"}}]}]}
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"test.glb"
            write_glb(path,doc,b"")
            merge_rotor_clips(path,["a","b"])
            result,_=read_glb(path)
            clips=result["animations"]
            self.assertEqual(len(clips),1)
            self.assertEqual([c["sampler"] for c in clips[0]["channels"]],[0,1])
            self.assertEqual(clips[0]["samplers"][1]["output"],3)


if __name__=="__main__":
    unittest.main()
