import unittest

from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.portals import (
    portal_frame,
    compatible,
)

from morphogenesis.architecture.walls import (
    wall_cells,
    wall_mesh,
)

from morphogenesis.architecture.rooms import (
    realize_room,
    ROOM_FORMS,
)

from morphogenesis.differential.measurements import (
    signed_volume,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)


class TestRooms(unittest.TestCase):

    def test_invalid_portal(self):
        with self.assertRaises(ValueError):
            Portal("invalid","roof")

    def test_portal_outside_wall(self):
        with self.assertRaises(ValueError):
            Room(
                "invalid",
                portals=(
                    Portal(
                        "door",
                        "north",
                        offset=3,
                    ),
                ),
            )

    def test_overlapping_portals(self):
        with self.assertRaises(ValueError):
            Room(
                "invalid",
                portals=(
                    Portal("a","north"),
                    Portal("b","north",offset=0.5),
                ),
            )

    def test_wall_area(self):
        portal = Portal(
            "door",
            "north",
            width=2,
            height=2,
        )

        cells = wall_cells(
            6,
            3,
            (portal,),
        )

        area = sum(
            (r-l)*(t-b)
            for l,r,b,t in cells
        )

        self.assertAlmostEqual(area,14)

    def test_wall_volume(self):
        vertices,faces = wall_mesh(
            6,
            3,
            0.2,
            (
                Portal(
                    "door",
                    "north",
                    width=2,
                    height=2,
                ),
            ),
        )

        self.assertAlmostEqual(
            signed_volume(vertices,faces),
            2.8,
        )

    def test_portal_frame(self):
        room = Room(
            "test",
            width=6,
            depth=8,
            thickness=0.2,
        )

        portal = Portal("door","north")

        frame = portal_frame(room,portal)

        self.assertEqual(
            frame["position"],
            (0,4.2,0),
        )

        self.assertEqual(
            frame["normal"],
            (0,1,0),
        )

    def test_compatibility(self):
        a = Portal("a","north")
        b = Portal("b","south")

        self.assertTrue(compatible(a,b))

        c = Portal("c","east",width=2)

        self.assertFalse(compatible(a,c))

    def test_room_volume(self):
        room = Room(
            "test",
            width=6,
            depth=8,
            height=3,
            thickness=0.2,
            portals=(
                Portal("door","north"),
            ),
        )

        vertices,faces = realize_room(room)

        w,d,h,t = (
            room.width,
            room.depth,
            room.height,
            room.thickness,
        )

        outer = (w+2*t)*(d+2*t)

        expected = (
            h*(outer-w*d)
            + 2*t*outer
            - t*1.2*2.2
        )

        self.assertAlmostEqual(
            signed_volume(vertices,faces),
            expected,
        )

    def test_room_catalogue(self):
        for name,generator in ROOM_FORMS.items():
            with self.subTest(asset=name):
                vertices,faces = generator()

                report = analyze_topology(
                    vertices,faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])

                self.assertGreater(
                    signed_volume(vertices,faces),
                    0,
                )


if __name__ == "__main__":
    unittest.main()
