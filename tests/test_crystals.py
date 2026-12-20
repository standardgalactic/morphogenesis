import unittest
from collections import defaultdict
from math import isfinite
from morphogenesis.geometry.crystals import (
    MINERALS, crystal, hopper, cluster, dendrite, place
)
from morphogenesis.topology.analysis import analyze_topology


def signed_volume(vertices,faces):
    total=0
    for face in faces:
        x,y,z=vertices[face[0]]
        for a,b in zip(face[1:],face[2:]):
            u,v,w=vertices[a]
            p,q,r=vertices[b]
            total+=x*(v*r-w*q)+y*(w*p-u*r)+z*(u*q-v*p)
    return total/6


class TestCrystals(unittest.TestCase):
    def test_catalogue(self):
        for name,generate in MINERALS.items():
            with self.subTest(name=name):
                asset=generate()
                v,f=asset.vertices,asset.faces
                report=analyze_topology(v,f)
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["connected_components"],asset.components)
                self.assertEqual(report["euler_characteristic"],2*asset.components)
                self.assertEqual(len(asset.materials),len(f))
                self.assertTrue(all(isfinite(x) for p in v for x in p))
                edges=defaultdict(list)
                for face in f:
                    for a,b in zip(face,face[1:]+face[:1]):
                        edges[tuple(sorted((a,b)))].append(a<b)
                self.assertTrue(all(sorted(x)==[False,True] for x in edges.values()))
                self.assertGreater(signed_volume(v,f),0)

    def test_rotation_preserves_volume(self):
        v,f,_=crystal()
        u=place(v,(1,-2,3),(0.5,1,2),0.7)
        self.assertAlmostEqual(signed_volume(v,f),signed_volume(u,f))

    def test_hopper(self):
        v,f,_=hopper(1,1,5)
        self.assertGreater(signed_volume(v,f),0)
        self.assertLess(signed_volume(v,f),4)
        self.assertEqual(analyze_topology(v,f)["genus"],0)

    def test_branch_count(self):
        self.assertEqual(dendrite(2).components,5*(1+4+16))

    def test_deterministic(self):
        self.assertEqual(cluster(17,"amethyst"),cluster(17,"amethyst"))
        self.assertNotEqual(cluster(17,"amethyst"),cluster(18,"amethyst"))

    def test_limits(self):
        for func,args in ((crystal,(0,1,0.2)),(hopper,(1,1,10)),
                          (cluster,(0,"quartz",65)),(dendrite,(5,))):
            with self.assertRaises(ValueError):
                func(*args)


if __name__=="__main__":
    unittest.main()
