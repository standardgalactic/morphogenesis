import unittest

from morphogenesis.geometry.solid_boundary import (
    Box,
    extract_boundary,
)

from morphogenesis.topology.analysis import analyze_topology

from morphogenesis.topology.surface_components import (
    analyze_surface_components,
    signed_surface_volume,
)

from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
)

from morphogenesis.architecture.connected_assembly import (
    ConnectedAssembly,
)

from morphogenesis.architecture.entities import Room, Portal

from morphogenesis.architecture.placement import Placement

from morphogenesis.architecture.cyclic_forms import (
    rectangular_gallery,
    double_gallery,
)

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
)

from morphogenesis.spatial.realization import realize_tree


class BoundaryConsolidationTests(unittest.TestCase):

    def assert_closed_manifold(self, vertices, faces):
        topology = analyze_topology(vertices, faces)

        self.assertTrue(topology["manifold"])
        self.assertTrue(topology["closed"])
        self.assertTrue(topology["orientable"])

    def assert_enclosed_genus(self, assembly, genus):
        result = consolidate_assembly(assembly)
        vertices, faces = result.mesh()

        self.assert_closed_manifold(vertices, faces)

        components = analyze_surface_components(
            vertices, faces
        )

        self.assertEqual(len(components), 2)

        self.assertEqual(
            [component["genus"] for component in components],
            [genus, genus],
        )

        self.assertGreater(
            components[0]["signed_volume"], 0
        )

        self.assertLess(
            components[1]["signed_volume"], 0
        )

        self.assertAlmostEqual(
            sum(c["signed_volume"] for c in components),
            result.statistics["material_volume"],
            places=6,
        )

    def test_single_box(self):
        result = extract_boundary(
            [Box(0, 0, 0, 2, 3, 4)]
        )

        self.assertEqual(len(result["vertices"]), 8)
        self.assertEqual(len(result["faces"]), 6)
        self.assertAlmostEqual(result["material_volume"], 24)

        self.assert_closed_manifold(
            result["vertices"],
            result["faces"],
        )

    def test_adjacent_boxes(self):
        result = extract_boundary([
            Box(0, 0, 0, 1, 1, 1),
            Box(1, 0, 0, 2, 1, 1),
        ])

        self.assertEqual(len(result["faces"]), 10)
        self.assertAlmostEqual(result["material_volume"], 2)

        self.assert_closed_manifold(
            result["vertices"],
            result["faces"],
        )

    def test_overlapping_boxes(self):
        result = extract_boundary([
            Box(0, 0, 0, 2, 1, 1),
            Box(1, 0, 0, 3, 1, 1),
        ])

        self.assertAlmostEqual(result["material_volume"], 3)

    def test_hollow_box(self):
        result = extract_boundary(
            [Box(0, 0, 0, 4, 4, 4)],
            [Box(1, 1, 1, 3, 3, 3)],
        )

        components = analyze_surface_components(
            result["vertices"],
            result["faces"],
        )

        self.assertEqual(len(components), 2)
        self.assertEqual(
            [c["genus"] for c in components],
            [0, 0],
        )

        self.assertAlmostEqual(result["material_volume"], 56)
        self.assertAlmostEqual(components[0]["signed_volume"], 64)
        self.assertAlmostEqual(components[1]["signed_volume"], -8)

    def test_through_hole(self):
        result = extract_boundary(
            [Box(0, 0, 0, 4, 4, 4)],
            [Box(1, 1, 0, 3, 3, 4)],
        )

        components = analyze_surface_components(
            result["vertices"],
            result["faces"],
        )

        self.assertEqual(len(components), 1)
        self.assertEqual(components[0]["genus"], 1)

    def test_single_room(self):
        assembly = ConnectedAssembly()
        assembly.add(Room(name="chamber"))

        self.assert_enclosed_genus(assembly, 0)

    def test_open_room(self):
        assembly = ConnectedAssembly()

        assembly.add(Room(
            name="chamber",
            portals=(Portal(name="exit", wall="north"),),
        ))

        result = consolidate_assembly(assembly)

        components = analyze_surface_components(
            *result.mesh()
        )

        self.assertEqual(len(components), 1)
        self.assertEqual(components[0]["genus"], 0)

    def test_linear_index(self):
        result = realize_tree(
            linear_index(), "entrance"
        )

        self.assert_enclosed_genus(result.assembly, 0)

    def test_disciplinary_library(self):
        result = realize_tree(
            disciplinary_library(), "entrance"
        )

        self.assert_enclosed_genus(result.assembly, 0)

    def test_mathematical_archive(self):
        result = realize_tree(
            mathematical_archive(), "entrance"
        )

        self.assert_enclosed_genus(result.assembly, 0)

    def test_rectangular_gallery(self):
        self.assert_enclosed_genus(
            rectangular_gallery(), 1
        )

    def test_double_gallery(self):
        self.assert_enclosed_genus(
            double_gallery(), 2
        )

    def test_deterministic_consolidation(self):
        assembly = rectangular_gallery()

        first = consolidate_assembly(assembly)
        second = consolidate_assembly(assembly)

        self.assertEqual(first.mesh(), second.mesh())
        self.assertEqual(first.manifest(), second.manifest())

    def test_volume_conservation(self):
        result = consolidate_assembly(double_gallery())

        volume = signed_surface_volume(*result.mesh())

        self.assertAlmostEqual(
            volume,
            result.statistics["material_volume"],
            places=6,
        )

    def test_cell_budget(self):
        with self.assertRaises(ValueError):
            consolidate_assembly(
                double_gallery(),
                max_cells=1,
            )

    def test_nonorthogonal_orientation_rejected(self):
        assembly = ConnectedAssembly()

        assembly.add(
            Room(name="rotated"),
            Placement(yaw=0.3),
        )

        with self.assertRaises(ValueError):
            consolidate_assembly(assembly)


if __name__ == "__main__":
    unittest.main()
