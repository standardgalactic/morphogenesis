import unittest

from math import pi, dist

from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.placement import (
    Placement,
)

from morphogenesis.architecture.connections import (
    align_portals,
    world_portal,
)

from morphogenesis.architecture.collision import (
    rooms_overlap,
)

from morphogenesis.architecture.assembly import (
    Assembly,
)

from morphogenesis.architecture.environments import (
    ENVIRONMENTS,
)


class TestAssembly(unittest.TestCase):

    def test_rigid_distance(self):
        placement = Placement(
            (4,7,2),
            pi/3,
        )

        a = (1,2,3)
        b = (4,5,6)

        self.assertAlmostEqual(
            dist(
                placement.point(a),
                placement.point(b),
            ),
            dist(a,b),
        )

    def test_composition(self):
        a = Placement((2,3,4),pi/3)
        b = Placement((1,2,3),pi/4)

        p = (3,4,5)

        expected = a.point(b.point(p))
        actual = a.compose(b).point(p)

        self.assertLess(
            dist(expected,actual),
            1e-9,
        )

    def test_portal_alignment(self):
        a = Room(
            "a",
            portals=(
                Portal("exit","east",offset=1),
            ),
        )

        b = Room(
            "b",
            portals=(
                Portal(
                    "entrance",
                    "north",
                    offset=-0.5,
                ),
            ),
        )

        pa = Placement((3,4,0),pi/5)

        pb = align_portals(
            a,a.portals[0],pa,
            b,b.portals[0],
        )

        fa = world_portal(
            a,a.portals[0],pa
        )

        fb = world_portal(
            b,b.portals[0],pb
        )

        self.assertLess(
            dist(
                fa["position"],
                fb["position"],
            ),
            1e-9,
        )

        self.assertLess(
            dist(
                fa["normal"],
                tuple(
                    -v for v in fb["normal"]
                ),
            ),
            1e-9,
        )

    def test_overlap(self):
        a = Room("a")
        b = Room("b")

        self.assertTrue(
            rooms_overlap(
                a,Placement(),
                b,Placement((1,1,0)),
            )
        )

    def test_touching(self):
        a = Room("a")
        b = Room("b")

        self.assertFalse(
            rooms_overlap(
                a,Placement(),
                b,Placement((6.4,0,0)),
            )
        )

    def test_vertical_separation(self):
        a = Room("a")
        b = Room("b")

        self.assertFalse(
            rooms_overlap(
                a,Placement(),
                b,Placement((0,0,5)),
            )
        )

    def test_rotated_collision(self):
        a = Room("a")
        b = Room("b")

        self.assertTrue(
            rooms_overlap(
                a,Placement(),
                b,Placement((3,0,0),pi/4),
            )
        )

    def test_rejected_connection(self):
        assembly = Assembly()

        a = Room(
            "a",
            portals=(
                Portal("exit","north"),
            ),
        )

        b = Room(
            "b",
            portals=(
                Portal("entrance","south"),
            ),
        )

        assembly.add(a)

        assembly.add(
            Room("obstruction"),
            Placement((0,6.4,0)),
        )

        before = assembly.manifest()

        with self.assertRaises(ValueError):
            assembly.connect(
                "a","exit",
                b,"entrance",
            )

        self.assertEqual(
            assembly.manifest(),
            before,
        )

    def test_environments(self):
        for name,generator in ENVIRONMENTS.items():
            with self.subTest(environment=name):
                assembly = generator()

                self.assertEqual(
                    len(assembly.connections),
                    len(assembly.rooms)-1,
                )

                for a,b in assembly.connections:
                    ra = assembly.rooms[a[0]]
                    rb = assembly.rooms[b[0]]

                    fa = world_portal(
                        ra,
                        ra.get_portal(a[1]),
                        assembly.placements[a[0]],
                    )

                    fb = world_portal(
                        rb,
                        rb.get_portal(b[1]),
                        assembly.placements[b[0]],
                    )

                    self.assertLess(
                        dist(
                            fa["position"],
                            fb["position"],
                        ),
                        1e-9,
                    )

                    self.assertLess(
                        dist(
                            fa["normal"],
                            tuple(
                                -v
                                for v in fb["normal"]
                            ),
                        ),
                        1e-9,
                    )

                vertices,faces = assembly.mesh()

                self.assertGreater(len(vertices),0)
                self.assertGreater(len(faces),0)


if __name__ == "__main__":
    unittest.main()
