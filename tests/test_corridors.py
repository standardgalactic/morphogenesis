import unittest

from math import dist

from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.placement import (
    Placement,
)

from morphogenesis.architecture.connections import (
    world_portal,
)

from morphogenesis.architecture.corridors import (
    Corridor,
)

from morphogenesis.architecture.connected_assembly import (
    ConnectedAssembly,
)

from morphogenesis.architecture.connected_forms import (
    CONNECTED_ENVIRONMENTS,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.differential.measurements import (
    signed_volume,
)


def source_room():
    return Room(
        "source",
        portals=(
            Portal("exit","north"),
        ),
    )


def destination_room():
    return Room(
        "destination",
        portals=(
            Portal("entrance","south"),
        ),
    )


class TestCorridors(unittest.TestCase):

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            Corridor("invalid",length=0)

    def test_corridor_volume(self):
        corridor = Corridor(
            "test",
            length=5,
            width=2,
            height=3,
            thickness=0.2,
        )

        vertices,faces = corridor.mesh()

        self.assertAlmostEqual(
            signed_volume(vertices,faces),
            corridor.material_volume(),
        )

        self.assertAlmostEqual(
            corridor.material_volume(),
            10.8,
        )

    def test_corridor_topology(self):
        vertices,faces = Corridor("test").mesh()

        report = analyze_topology(
            vertices,faces
        )

        self.assertTrue(report["manifold"])
        self.assertTrue(report["closed"])
        self.assertTrue(report["orientable"])
        self.assertEqual(report["genus"],1)

    def test_endpoint_alignment(self):
        assembly = ConnectedAssembly()

        a = source_room()
        b = destination_room()

        assembly.add(a)

        assembly.connect_corridor(
            "source","exit",
            b,"entrance",
            length=5,
            name="passage",
        )

        corridor = assembly.corridors["passage"]

        placement = (
            assembly.corridor_placements["passage"]
        )

        start = placement.point(
            corridor.endpoint("start")
        )

        finish = placement.point(
            corridor.endpoint("finish")
        )

        source = world_portal(
            a,a.portals[0],
            assembly.placements[a.name],
        )

        destination = world_portal(
            b,b.portals[0],
            assembly.placements[b.name],
        )

        self.assertLess(
            dist(start,source["position"]),
            1e-9,
        )

        self.assertLess(
            dist(finish,destination["position"]),
            1e-9,
        )

        self.assertAlmostEqual(
            dist(start,finish),
            5,
        )

    def test_corridor_collision(self):
        assembly = ConnectedAssembly()

        assembly.add(source_room())

        assembly.add(
            Room(
                "obstruction",
                width=2,
                depth=2,
            ),
            Placement((0,7,0)),
        )

        before = assembly.manifest()

        with self.assertRaises(ValueError):
            assembly.connect_corridor(
                "source","exit",
                destination_room(),"entrance",
                length=10,
            )

        self.assertEqual(
            assembly.manifest(),
            before,
        )

    def test_room_intersects_corridor(self):
        assembly = ConnectedAssembly()

        assembly.add(source_room())

        assembly.connect_corridor(
            "source","exit",
            destination_room(),"entrance",
            length=10,
        )

        with self.assertRaises(ValueError):
            assembly.add(
                Room(
                    "obstruction",
                    width=2,
                    depth=2,
                ),
                Placement((0,8,0)),
            )

    def test_connected_environments(self):
        for name,generator in CONNECTED_ENVIRONMENTS.items():
            with self.subTest(environment=name):
                assembly = generator()

                self.assertEqual(
                    len(assembly.corridors),
                    len(assembly.rooms)-1,
                )

                vertices,faces = assembly.mesh()

                report = analyze_topology(
                    vertices,faces
                )

                self.assertTrue(report["manifold"])
                self.assertTrue(report["closed"])
                self.assertTrue(report["orientable"])


if __name__ == "__main__":
    unittest.main()
