import unittest

from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.furnishings import (
    Furnishing,
    make_furnishing,
)

from morphogenesis.architecture.furnished_room import (
    FurnishedRoom,
    FurnishingError,
)

from morphogenesis.architecture.furnishing_placement import (
    place_furnishing,
)

from morphogenesis.architecture.furnishing_catalogue import (
    empty_chamber,
    reading_room,
    exhibition_gallery,
    partitioned_chamber,
    bottleneck_chamber,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.interior_space import (
    analyze_interior_space,
)

from morphogenesis.topology.analysis import (
    analyze_topology,
)

from morphogenesis.topology.surface_components import (
    signed_surface_volume,
)


PEDESTRIAN = AGENT_PROFILES["pedestrian"]
WIDE = AGENT_PROFILES["wide_occupant"]
ROBOT = AGENT_PROFILES["compact_robot"]


class ArchitecturalFurnishingTests(unittest.TestCase):

    def test_furnishing_volume(self):
        item = Furnishing(
            "object", "block", 2, 3, 4
        )

        self.assertAlmostEqual(item.volume, 24)

    def test_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            Furnishing(
                "object", "block", -1, 2, 3
            )

    def test_primitive_mesh(self):
        item = make_furnishing(
            "bookshelf", "shelf"
        )

        vertices, faces = item.mesh()

        report = analyze_topology(vertices, faces)

        self.assertTrue(report["manifold"])
        self.assertTrue(report["closed"])
        self.assertEqual(report["genus"], 0)

        self.assertAlmostEqual(
            signed_surface_volume(vertices, faces),
            item.volume,
        )

    def test_room_containment(self):
        room = empty_chamber()

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "table", "outside", x=10
            ))

    def test_vertical_containment(self):
        room = empty_chamber()

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "bookshelf", "high", z=2
            ))

    def test_furnishing_collision(self):
        room = empty_chamber()

        room.add(make_furnishing(
            "table", "first"
        ))

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "table", "second"
            ))

    def test_portal_protection(self):
        room = empty_chamber()

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "cabinet", "obstruction",
                x=0, y=2.5,
            ))

    def test_duplicate_name(self):
        room = empty_chamber()

        room.add(make_furnishing(
            "pedestal", "object", x=-1
        ))

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "pedestal", "object", x=1
            ))

    def test_transactional_rejection(self):
        room = empty_chamber()

        before = room.manifest()

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "table", "invalid", x=20
            ))

        self.assertEqual(before, room.manifest())

    def test_remove_furnishing(self):
        room = empty_chamber()

        room.add(make_furnishing(
            "table", "table"
        ))

        room.remove("table")

        self.assertEqual(len(room.furnishings), 0)

    def test_furnishing_budget(self):
        room = FurnishedRoom(
            Room(name="room"),
            max_furnishings=1,
        )

        room.add(make_furnishing(
            "pedestal", "first", x=-1
        ))

        with self.assertRaises(FurnishingError):
            room.add(make_furnishing(
                "pedestal", "second", x=1
            ))

    def test_automatic_placement(self):
        room = empty_chamber()

        report = place_furnishing(
            room,
            make_furnishing(
                "bookshelf", "shelf"
            ),
        )

        self.assertGreater(
            report["candidates_examined"], 0
        )

        self.assertEqual(len(room.furnishings), 1)

    def test_candidate_budget(self):
        room = empty_chamber()

        with self.assertRaises(FurnishingError):
            place_furnishing(
                room,
                make_furnishing(
                    "bookshelf", "shelf"
                ),
                spacing=0.001,
                max_candidates=100,
            )

    def test_reading_room(self):
        room = reading_room()

        self.assertEqual(
            len(room.furnishings), 9
        )

        self.assertAlmostEqual(
            room.statistics()["floor_occupied"],
            4.96,
        )

    def test_exhibition_gallery(self):
        room = exhibition_gallery()

        self.assertEqual(
            len(room.furnishings), 9
        )

    def test_empty_configuration_space(self):
        report = analyze_interior_space(
            empty_chamber(),
            PEDESTRIAN,
        )

        self.assertEqual(report["components"], 1)
        self.assertAlmostEqual(report["free_ratio"], 1)
        self.assertAlmostEqual(
            report["free_area"], 5.3 ** 2
        )

    def test_partition_disconnects_room(self):
        report = analyze_interior_space(
            partitioned_chamber(),
            PEDESTRIAN,
        )

        self.assertEqual(report["components"], 2)

        self.assertAlmostEqual(
            report["largest_component_ratio"],
            0.5,
        )

    def test_pedestrian_bottleneck(self):
        report = analyze_interior_space(
            bottleneck_chamber(),
            PEDESTRIAN,
        )

        self.assertEqual(report["components"], 1)

    def test_wide_occupant_bottleneck(self):
        report = analyze_interior_space(
            bottleneck_chamber(),
            WIDE,
        )

        self.assertEqual(report["components"], 2)

    def test_robot_bottleneck(self):
        report = analyze_interior_space(
            bottleneck_chamber(),
            ROBOT,
        )

        self.assertEqual(report["components"], 1)

    def test_free_area_decreases(self):
        room = empty_chamber()

        before = analyze_interior_space(
            room, PEDESTRIAN
        )

        room.add(make_furnishing(
            "table", "table"
        ))

        after = analyze_interior_space(
            room, PEDESTRIAN
        )

        self.assertLess(
            after["free_area"],
            before["free_area"],
        )

    def test_overhead_clearance(self):
        room = empty_chamber()

        room.add(Furnishing(
            "overhead", "panel",
            1.0, 1.0, 0.2,
            z=2.5,
        ))

        report = analyze_interior_space(
            room, PEDESTRIAN
        )

        self.assertAlmostEqual(report["free_ratio"], 1)

    def test_interior_cell_budget(self):
        with self.assertRaises(ValueError):
            analyze_interior_space(
                reading_room(),
                PEDESTRIAN,
                max_cells=1,
            )

    def test_volume_conservation(self):
        room = reading_room()

        self.assertAlmostEqual(
            signed_surface_volume(*room.mesh()),
            room.statistics()["occupied_volume"],
        )

    def test_deterministic_placement(self):
        first = reading_room()
        second = reading_room()

        self.assertEqual(
            first.manifest(),
            second.manifest(),
        )


if __name__ == "__main__":
    unittest.main()
