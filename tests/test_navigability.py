import unittest

from morphogenesis.spatial.admissibility import (
    AgentProfile,
    AGENT_PROFILES,
    evaluate_clearance,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)

from morphogenesis.spatial.navigation_paths import (
    shortest_navigation_path,
    alternative_navigation_path,
    reachable_rooms,
)

from morphogenesis.spatial.navigation_analysis import (
    analyze_navigation,
)

from morphogenesis.architecture.cyclic_forms import (
    rectangular_gallery,
    double_gallery,
)

from morphogenesis.architecture.connected_assembly import (
    ConnectedAssembly,
)

from morphogenesis.architecture.entities import Room, Portal

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
)

from morphogenesis.spatial.realization import realize_tree


PEDESTRIAN = AGENT_PROFILES["pedestrian"]


def realized(generator):
    return realize_tree(
        generator(), "entrance"
    ).assembly


class NavigabilityTests(unittest.TestCase):

    def test_pedestrian_clearance(self):
        report = evaluate_clearance(
            PEDESTRIAN, 1.2, 2.2
        )

        self.assertTrue(report["admissible"])
        self.assertAlmostEqual(report["width_slack"], 0.5)
        self.assertAlmostEqual(report["height_slack"], 0.35)

    def test_insufficient_width(self):
        report = evaluate_clearance(
            AGENT_PROFILES["wide_occupant"],
            1.2,
            2.2,
        )

        self.assertFalse(report["admissible"])
        self.assertIn(
            "insufficient_width",
            report["reasons"],
        )

    def test_insufficient_height(self):
        report = evaluate_clearance(
            AGENT_PROFILES["tall_occupant"],
            1.2,
            2.2,
        )

        self.assertFalse(report["admissible"])
        self.assertIn(
            "insufficient_height",
            report["reasons"],
        )

    def test_excessive_step(self):
        report = evaluate_clearance(
            PEDESTRIAN,
            1.2,
            2.2,
            step=0.3,
        )

        self.assertFalse(report["admissible"])
        self.assertIn("excessive_step", report["reasons"])

    def test_invalid_agent(self):
        with self.assertRaises(ValueError):
            AgentProfile("invalid", radius=-1)

    def test_linear_accessibility(self):
        graph = build_navigation_graph(
            realized(linear_index),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(report["reachable_count"], 5)
        self.assertEqual(report["accessibility_ratio"], 1.0)
        self.assertEqual(report["cycle_rank"], 0)

    def test_linear_bridges(self):
        graph = build_navigation_graph(
            realized(linear_index),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(len(report["bridges"]), 4)
        self.assertEqual(
            len(report["articulation_points"]), 3
        )

    def test_library_articulation(self):
        graph = build_navigation_graph(
            realized(disciplinary_library),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(
            report["articulation_points"],
            ["entrance"],
        )

    def test_archive_bridges(self):
        graph = build_navigation_graph(
            realized(mathematical_archive),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(len(report["bridges"]), 8)
        self.assertEqual(
            len(report["articulation_points"]), 5
        )

    def test_rectangular_redundancy(self):
        graph = build_navigation_graph(
            rectangular_gallery(),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(report["cycle_rank"], 1)
        self.assertEqual(report["bridges"], [])
        self.assertEqual(report["articulation_points"], [])

    def test_double_gallery_redundancy(self):
        graph = build_navigation_graph(
            double_gallery(),
            PEDESTRIAN,
        )

        report = analyze_navigation(graph, "southwest")

        self.assertEqual(report["cycle_rank"], 2)
        self.assertEqual(report["bridges"], [])
        self.assertEqual(report["articulation_points"], [])

    def test_weighted_shortest_path(self):
        graph = build_navigation_graph(
            rectangular_gallery(),
            PEDESTRIAN,
        )

        path = shortest_navigation_path(
            graph, "entrance", "northeast"
        )

        self.assertEqual(path.connections, 2)
        self.assertAlmostEqual(path.distance, 20.8)
        self.assertAlmostEqual(path.minimum_width, 1.2)

    def test_alternative_cyclic_path(self):
        graph = build_navigation_graph(
            rectangular_gallery(),
            PEDESTRIAN,
        )

        primary = shortest_navigation_path(
            graph, "entrance", "northeast"
        )

        alternative = alternative_navigation_path(
            graph, "entrance", "northeast"
        )

        self.assertIsNotNone(alternative)
        self.assertNotEqual(primary.rooms, alternative.rooms)

        self.assertAlmostEqual(
            primary.distance,
            alternative.distance,
        )

    def test_no_tree_alternative(self):
        graph = build_navigation_graph(
            realized(linear_index),
            PEDESTRIAN,
        )

        self.assertIsNone(
            alternative_navigation_path(
                graph, "entrance", "conclusions"
            )
        )

    def test_wide_occupant_isolation(self):
        graph = build_navigation_graph(
            rectangular_gallery(),
            AGENT_PROFILES["wide_occupant"],
        )

        report = analyze_navigation(graph, "entrance")

        self.assertEqual(report["reachable_count"], 1)
        self.assertEqual(report["components"], 4)
        self.assertEqual(report["rejected_connections"], 4)

    def test_compact_robot_accessibility(self):
        graph = build_navigation_graph(
            double_gallery(),
            AGENT_PROFILES["compact_robot"],
        )

        self.assertEqual(
            len(reachable_rooms(graph, "southwest")),
            6,
        )

    def test_unreachable_destination(self):
        graph = build_navigation_graph(
            rectangular_gallery(),
            AGENT_PROFILES["tall_occupant"],
        )

        self.assertIsNone(
            shortest_navigation_path(
                graph, "entrance", "northeast"
            )
        )

    def test_raised_portal(self):
        assembly = ConnectedAssembly()

        assembly.add(Room(
            name="a",
            portals=(
                Portal(
                    name="north",
                    wall="north",
                    sill=0.3,
                ),
            ),
        ))

        assembly.connect_corridor(
            "a",
            "north",
            Room(
                name="b",
                portals=(
                    Portal(
                        name="south",
                        wall="south",
                        sill=0.3,
                    ),
                ),
            ),
            "south",
            length=4.0,
        )

        graph = build_navigation_graph(
            assembly, PEDESTRIAN
        )

        self.assertEqual(len(graph.edges), 0)

        self.assertIn(
            "excessive_step",
            graph.rejected[0]["clearance"]["reasons"],
        )

    def test_room_budget(self):
        with self.assertRaises(ValueError):
            build_navigation_graph(
                double_gallery(),
                PEDESTRIAN,
                max_rooms=1,
            )

    def test_removal_budget(self):
        graph = build_navigation_graph(
            double_gallery(), PEDESTRIAN
        )

        with self.assertRaises(ValueError):
            analyze_navigation(
                graph,
                max_removal_checks=1,
            )

    def test_path_budget(self):
        graph = build_navigation_graph(
            double_gallery(), PEDESTRIAN
        )

        with self.assertRaises(ValueError):
            shortest_navigation_path(
                graph,
                "southwest",
                "northeast",
                max_expansions=1,
            )

    def test_deterministic_navigation(self):
        first = build_navigation_graph(
            double_gallery(), PEDESTRIAN
        )

        second = build_navigation_graph(
            double_gallery(), PEDESTRIAN
        )

        self.assertEqual(
            first.manifest(),
            second.manifest(),
        )

        self.assertEqual(
            analyze_navigation(first, "southwest"),
            analyze_navigation(second, "southwest"),
        )


if __name__ == "__main__":
    unittest.main()
