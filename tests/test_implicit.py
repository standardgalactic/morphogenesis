import unittest
from collections import defaultdict
from math import pi
from morphogenesis.geometry.implicit import (
    IMPLICIT_FORMS,ImplicitForm,implicit_mesh,extract_isosurface
)
from morphogenesis.topology.analysis import analyze_topology


def volume(v,f):
    total=0.0
    for a,b,c in f:
        x,y,z=v[a]
        u,w,t=v[b]
        p,q,r=v[c]
        total+=x*(w*r-t*q)+y*(t*p-u*r)+z*(u*q-w*p)
    return total/6


class TestImplicit(unittest.TestCase):
    def test_sphere(self):
        def sphere(x,y,z):
            return x*x+y*y+z*z-1
        v,f=extract_isosurface(sphere,16,1.3)
        r=analyze_topology(v,f)
        self.assertTrue(r["closed"])
        self.assertEqual(r["connected_components"],1)
        self.assertEqual(r["genus"],0)
        self.assertGreater(volume(v,f),0)
        self.assertLess(abs(volume(v,f)-4*pi/3)/(4*pi/3),0.05)

    def test_catalogue(self):
        for name,spec in IMPLICIT_FORMS.items():
            with self.subTest(name=name):
                # Smaller than the exporter preset, still >=8 samples per period.
                from dataclasses import replace
                v,f=implicit_mesh(replace(spec,resolution=18))
                r=analyze_topology(v,f)
                self.assertTrue(r["closed"])
                self.assertTrue(r["orientable"])
                self.assertGreater(volume(v,f),0)
                edges=defaultdict(list)
                for face in f:
                    for a,b in zip(face,face[1:]+face[:1]):
                        edges[tuple(sorted((a,b)))].append(a<b)
                self.assertTrue(all(sorted(e)==[False,True] for e in edges.values()))

    def test_deterministic(self):
        f=lambda x,y,z:x*x+y*y+z*z-0.5
        self.assertEqual(extract_isosurface(f,8,1),extract_isosurface(f,8,1))

    def test_rejections(self):
        with self.assertRaises(ValueError):
            extract_isosurface(lambda x,y,z:-1,8,1)
        with self.assertRaises(ValueError):
            extract_isosurface(lambda x,y,z:1,8,1)
        with self.assertRaises(ValueError):
            extract_isosurface(lambda x,y,z:float("nan"),8,1)
        with self.assertRaises(ValueError):
            ImplicitForm(resolution=100)
        with self.assertRaises(ValueError):
            ImplicitForm(period=0.8,resolution=12)


if __name__=="__main__":
    unittest.main()
