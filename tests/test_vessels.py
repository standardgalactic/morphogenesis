import unittest
from collections import defaultdict
from dataclasses import replace
from math import hypot, pi, tau

from morphogenesis.geometry.vessels import Vessel, VESSELS, vessel_mesh
from morphogenesis.topology.analysis import analyze_topology


def volume(vertices, faces):
    result = 0
    for a, *rest in faces:
        x, y, z = vertices[a]
        for b, c in zip(rest, rest[1:]):
            u, v, w = vertices[b]
            p, q, r = vertices[c]
            result += x*(v*r-w*q) + y*(w*p-u*r) + z*(u*q-v*p)
    return result/6


class TestVessels(unittest.TestCase):
    def test_catalogue(self):
        for name, spec in VESSELS.items():
            with self.subTest(name=name):
                v, f = vessel_mesh(spec)
                report = analyze_topology(v, f)
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])
                self.assertEqual(report["connected_components"], 1)
                self.assertEqual(report["euler_characteristic"], 2)
                self.assertEqual(len(v), (2*spec.axial+3)*spec.radial+2)
                edges = defaultdict(list)
                for face in f:
                    for i, a in enumerate(face):
                        b = face[(i+1)%len(face)]
                        edges[tuple(sorted((a,b)))].append(a < b)
                self.assertTrue(all(sorted(e)==[False, True] for e in edges.values()))
                self.assertGreater(volume(v,f), 0)

    def test_cavity(self):
        spec = VESSELS["spiral_vase"]
        v, _ = vessel_mesh(spec)
        n = spec.radial
        for k in range(spec.axial+1):
            for j in range(n):
                a = v[(k+1)*n+j]
                b = v[(2*spec.axial+2-k)*n+j]
                self.assertEqual(a[2], b[2])
                self.assertAlmostEqual(hypot(*a[:2])-hypot(*b[:2]), spec.wall)
        self.assertEqual(v[-2][2], 0)
        self.assertEqual(v[-1][2], spec.base)

    def test_cylindrical_volume(self):
        spec = Vessel(height=2,foot=1,mouth=1,belly=0,ribs=0,relief=0,
                      wall=0.1,base=0.2)
        v, f = vessel_mesh(spec)
        # Exact area of the sampled regular polygon.
        from math import sin
        area = spec.radial*sin(tau/spec.radial)/2
        expected = area*(spec.height-(1-spec.wall)**2*(spec.height-spec.base))
        self.assertAlmostEqual(volume(v,f), expected, places=10)

    def test_twist(self):
        spec = VESSELS["spiral_vase"]
        v, f = vessel_mesh(spec)
        u, g = vessel_mesh(replace(spec, turns=0))
        self.assertEqual(f,g)
        self.assertNotEqual(v,u)

    def test_deterministic(self):
        spec = Vessel()
        self.assertEqual(vessel_mesh(spec), vessel_mesh(spec))

    def test_rejections(self):
        for kwargs in ({"wall":1}, {"radial":16}, {"axial":200},
                       {"ribs":30}, {"turns":float("nan")}, {"base":3},
                       {"turns":2}, {"ribs":0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Vessel(**kwargs)


if __name__ == "__main__":
    unittest.main()
