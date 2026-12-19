import unittest

from morphogenesis.spatial.routing import (
    Rectangle,
    RoutingError,
    route_rectilinear,
    segment_clear,
    simplify_path,
)

from morphogenesis.architecture.routed_corridor import (
    RoutedCorridor,
)

from morphogenesis.architecture.routed_construction import (
    construct_routed_corridor,
)

from morphogenesis.topology.analysis import analyze_topology


class CorridorRoutingTests(unittest.TestCase):

    def test_straight_route(self):
        route = route_rectilinear((0, 0), (10, 0))

        self.assertEqual(route.length, 10)
        self.assertEqual(route.bends, 0)
        self.assertEqual(len(route.points), 2)

    def test_orthogonal_route(self):
        route = route_rectilinear((0, 0), (10, 10))

        self.assertEqual(route.length, 20)
        self.assertEqual(route.bends, 1)

    def test_obstacle_detour(self):
        obstacle = Rectangle(4, -2, 6, 2)

        route = route_rectilinear(
            (0, 0),
            (10, 0),
            obstacles=(obstacle,),
        )

        self.assertEqual(route.length, 14)
        self.assertEqual(route.bends, 2)

    def test_clearance_detour(self):
        obstacle = Rectangle(4, -2, 6, 2)

        route = route_rectilinear(
            (0, 0),
            (10, 0),
            obstacles=(obstacle,),
            clearance=1,
        )

        self.assertEqual(route.length, 16)

    def test_route_segments_are_clear(self):
        obstacles = (
            Rectangle(4, -2, 6, 2),
            Rectangle(8, -5, 10, 1),
        )

        route = route_rectilinear(
            (0, 0),
            (16, 0),
            obstacles=obstacles,
            clearance=1,
        )

        expanded = tuple(
            obstacle.expanded(1)
            for obstacle in obstacles
        )

        for a, b in zip(route.points, route.points[1:]):
            self.assertTrue(segment_clear(a, b, expanded))

    def test_endpoint_inside_obstacle(self):
        with self.assertRaises(RoutingError):
            route_rectilinear(
                (0, 0),
                (10, 0),
                obstacles=(Rectangle(-1, -1, 1, 1),),
            )

    def test_candidate_budget(self):
        with self.assertRaises(RoutingError):
            route_rectilinear(
                (0, 0),
                (10, 10),
                max_candidates=2,
            )

    def test_expansion_budget(self):
        with self.assertRaises(RoutingError):
            route_rectilinear(
                (0, 0),
                (10, 10),
                max_expansions=1,
            )

    def test_obstacle_budget(self):
        obstacles = (
            Rectangle(1, 1, 2, 2),
            Rectangle(3, 3, 4, 4),
        )

        with self.assertRaises(RoutingError):
            route_rectilinear(
                (0, 0),
                (10, 10),
                obstacles=obstacles,
                max_obstacles=1,
            )

    def test_simplification(self):
        points = simplify_path([
            (0, 0),
            (2, 0),
            (4, 0),
            (4, 0),
            (4, 5),
        ])

        self.assertEqual(
            points,
            ((0, 0), (4, 0), (4, 5)),
        )

    def test_deterministic_route(self):
        obstacle = Rectangle(4, -2, 6, 2)

        first = route_rectilinear(
            (0, 0), (10, 0), (obstacle,)
        )

        second = route_rectilinear(
            (0, 0), (10, 0), (obstacle,)
        )

        self.assertEqual(first, second)

    def test_straight_corridor_topology(self):
        corridor = RoutedCorridor(
            "straight",
            ((0, 0), (10, 0)),
        )

        vertices, faces = corridor.mesh()
        topology = analyze_topology(vertices, faces)

        self.assertTrue(topology["manifold"])
        self.assertTrue(topology["closed"])
        self.assertTrue(topology["orientable"])
        self.assertEqual(topology["genus"], 1)

    def test_bent_corridor_topology(self):
        corridor = RoutedCorridor(
            "elbow",
            ((0, 0), (10, 0), (10, 10)),
        )

        vertices, faces = corridor.mesh()
        topology = analyze_topology(vertices, faces)

        self.assertTrue(topology["manifold"])
        self.assertTrue(topology["closed"])
        self.assertTrue(topology["orientable"])
        self.assertEqual(topology["genus"], 1)

    def test_constructed_obstacle_detour(self):
        obstacles = (Rectangle(5, -3, 9, 3),)

        route, corridor = construct_routed_corridor(
            "detour",
            (0, 0),
            (14, 0),
            obstacles=obstacles,
        )

        self.assertFalse(corridor.collides(obstacles))
        self.assertGreater(route.length, 14)
        self.assertEqual(route.length, corridor.length)

        vertices, faces = corridor.mesh()
        topology = analyze_topology(vertices, faces)

        self.assertTrue(topology["manifold"])
        self.assertEqual(topology["genus"], 1)

    def test_diagonal_segment_rejected(self):
        with self.assertRaises(ValueError):
            RoutedCorridor(
                "diagonal",
                ((0, 0), (10, 10)),
            )

    def test_short_segment_rejected(self):
        with self.assertRaises(ValueError):
            RoutedCorridor(
                "short",
                ((0, 0), (0.1, 0)),
            )

    def test_mesh_budget(self):
        corridor = RoutedCorridor(
            "bounded",
            ((0, 0), (10, 0), (10, 10)),
        )

        with self.assertRaises(ValueError):
            corridor.mesh(max_cells=1)

    def test_actual_footprint_collision(self):
        corridor = RoutedCorridor(
            "collision",
            ((0, 0), (10, 0)),
        )

        obstacle = Rectangle(4, 0.5, 6, 2)

        self.assertTrue(corridor.collides((obstacle,)))


if __name__ == "__main__":
    unittest.main()
