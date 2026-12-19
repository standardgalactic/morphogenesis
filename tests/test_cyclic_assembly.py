import unittest

from morphogenesis.architecture.entities import Room, Portal
from morphogenesis.architecture.placement import Placement
from morphogenesis.architecture.cyclic_assembly import (
    CyclicAssembly,
)
from morphogenesis.architecture.closure import ClosureError
from morphogenesis.architecture.cyclic_forms import (
    rectangular_gallery,
    double_gallery,
)


def chamber(name, wall):
    return Room(
        name=name,
        portals=(Portal(name=wall, wall=wall),),
    )


def facing_rooms(
    translation=(0.0, 10.4, 0.0),
    destination_wall="south",
):
    assembly = CyclicAssembly()

    assembly.add(chamber("a", "north"))

    assembly.add(
        chamber("b", destination_wall),
        Placement(translation=translation),
    )

    return assembly


class CyclicAssemblyTests(unittest.TestCase):

    def test_rectangular_gallery(self):
        assembly = rectangular_gallery()

        self.assertEqual(len(assembly.rooms), 4)
        self.assertEqual(len(assembly.corridors), 4)
        self.assertEqual(len(assembly.closures), 1)

    def test_single_cycle_rank(self):
        connectivity = rectangular_gallery().connectivity()

        self.assertEqual(connectivity["components"], 1)
        self.assertEqual(connectivity["cycle_rank"], 1)

    def test_double_gallery(self):
        assembly = double_gallery()

        self.assertEqual(len(assembly.rooms), 6)
        self.assertEqual(len(assembly.corridors), 7)
        self.assertEqual(len(assembly.closures), 2)

    def test_double_cycle_rank(self):
        connectivity = double_gallery().connectivity()

        self.assertEqual(connectivity["components"], 1)
        self.assertEqual(connectivity["cycle_rank"], 2)

    def test_closure_length(self):
        assembly = rectangular_gallery()
        geometry = assembly.closures[0]["geometry"]

        self.assertAlmostEqual(geometry["length"], 4.0)
        self.assertLess(geometry["alignment_error"], 1e-8)
        self.assertLess(geometry["opposition_error"], 1e-8)

    def test_existing_placements_preserved(self):
        assembly = facing_rooms()
        before = dict(assembly.placements)

        assembly.close_corridor(
            "a", "north", "b", "south"
        )

        self.assertEqual(before, assembly.placements)

    def test_nonopposing_portals_rejected(self):
        assembly = facing_rooms(
            destination_wall="north"
        )

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "north"
            )

    def test_lateral_misalignment_rejected(self):
        assembly = facing_rooms(
            translation=(1.0, 10.4, 0.0)
        )

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south"
            )

    def test_vertical_misalignment_rejected(self):
        assembly = facing_rooms(
            translation=(0.0, 10.4, 1.0)
        )

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south"
            )

    def test_incorrect_length_rejected(self):
        assembly = facing_rooms()

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south",
                expected_length=5.0,
            )

    def test_occupied_portal_rejected(self):
        assembly = facing_rooms()

        assembly.close_corridor(
            "a", "north", "b", "south"
        )

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south"
            )

    def test_collision_rejected_transactionally(self):
        assembly = facing_rooms(
            translation=(0.0, 20.4, 0.0)
        )

        assembly.add(
            Room(name="obstacle"),
            Placement(translation=(0.0, 10.2, 0.0)),
        )

        before = assembly.manifest()

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south"
            )

        self.assertEqual(before, assembly.manifest())

    def test_failed_closure_preserves_state(self):
        assembly = facing_rooms()
        before = assembly.manifest()

        with self.assertRaises(ClosureError):
            assembly.close_corridor(
                "a", "north", "b", "south",
                expected_length=100.0,
            )

        self.assertEqual(before, assembly.manifest())

    def test_deterministic_geometry(self):
        first = double_gallery()
        second = double_gallery()

        self.assertEqual(first.manifest(), second.manifest())
        self.assertEqual(first.mesh(), second.mesh())

    def test_valid_mesh_indices(self):
        vertices, faces = double_gallery().mesh()

        self.assertGreater(len(vertices), 0)
        self.assertGreater(len(faces), 0)

        self.assertTrue(all(
            0 <= index < len(vertices)
            for face in faces
            for index in face
        ))


if __name__ == "__main__":
    unittest.main()
