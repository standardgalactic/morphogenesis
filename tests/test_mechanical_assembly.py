import unittest
from math import tau
from collections import Counter,defaultdict

from morphogenesis.mechanics.assembly import (
    assembly, mesh_for, exploded_position, part_angle, cylinder, annulus
)
from morphogenesis.topology.analysis import analyze_topology


class TestMechanicalAssembly(unittest.TestCase):
    def test_parts_and_identity(self):
        for counts in ((20,40),(20,30,40)):
            rotors,parts,interfaces=assembly(counts)
            self.assertEqual(len(parts),1+5*len(counts))
            self.assertEqual(len({p.name for p in parts}),len(parts))
            self.assertEqual(len(interfaces),len(counts))
            self.assertEqual(Counter(p.kind for p in parts)["housing"],len(counts))
            for part in parts:
                if part.rotor is not None:
                    self.assertEqual(part.position[0],rotors[part.rotor].x)

    def test_interfaces(self):
        for counts in ((20,40),(18,96)):
            rotors,parts,interfaces=assembly(counts)
            for i,info in enumerate(interfaces):
                self.assertGreater(info["shaft_gear_radial_clearance"],0)
                self.assertGreater(info["shaft_housing_radial_clearance"],0)
                by_kind={p.kind:p for p in parts if p.rotor==i}
                g=rotors[i].gear
                h,s,c=by_kind["housing"],by_kind["spacer"],by_kind["collar"]
                shaft=by_kind["shaft"]
                self.assertAlmostEqual(s.position[2]+s.dimensions[-1]/2,-g.width/2)
                self.assertAlmostEqual(c.position[2]-c.dimensions[-1]/2,g.width/2)
                self.assertAlmostEqual(s.position[2]-s.dimensions[-1]/2
                                       -h.position[2]-h.dimensions[-1]/2,.02)
                self.assertGreater(shaft.position[2]+shaft.dimensions[-1]/2,
                                   c.position[2]+c.dimensions[-1]/2)
                self.assertGreater(shaft.position[2]-shaft.dimensions[-1]/2,-1.)

    def test_meshes(self):
        rotors,parts,_=assembly()
        for p in parts:
            with self.subTest(part=p.name):
                v,f=mesh_for(p,rotors)
                result=analyze_topology(v,f)
                self.assertTrue(result["closed"] and result["manifold"] and result["orientable"])
                self.assertEqual(result["connected_components"],1)
                self.assertEqual(result["euler_characteristic"],
                                 2 if p.kind in ("base","shaft") else 0)
                edges=defaultdict(list)
                for face in f:
                    for a,b in zip(face,face[1:]+face[:1]):
                        edges[tuple(sorted((a,b)))].append(a<b)
                self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_rotary_groups(self):
        rotors,parts,_=assembly()
        for p in parts:
            delta=part_angle(p,rotors,.75)-part_angle(p,rotors,0)
            expected=tau*.75*float(rotors[p.rotor].ratio) if p.moving else 0
            self.assertAlmostEqual(delta,expected)

    def test_explosion(self):
        rotors,parts,_=assembly()
        self.assertEqual(len({exploded_position(p) for p in parts}),len(parts))
        for p in parts:
            self.assertNotEqual(exploded_position(p),p.position)
            self.assertEqual(exploded_position(p)[0],p.position[0])
        for counts in ((20,40),(18,96)):
            rotors,parts,_=assembly(counts)
            for i,r in enumerate(rotors):
                by_kind={p.kind:p for p in parts if p.rotor==i}
                shaft=by_kind["shaft"]
                sx,sy,sz=exploded_position(shaft)
                self.assertLess(sz+shaft.dimensions[-1]/2,
                                exploded_position(by_kind["gear"])[2]-r.gear.width/2)
                for kind in ("spacer","housing","collar"):
                    p=by_kind[kind]
                    self.assertGreater(abs(sy),shaft.dimensions[0]+p.dimensions[0])

    def test_invalid(self):
        for fn,args in ((cylinder,(0,1)),(annulus,(1,2,1)),(assembly,((20,),))):
            with self.assertRaises(ValueError):
                fn(*args)


if __name__=="__main__":
    unittest.main()
