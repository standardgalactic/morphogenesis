"""Deterministic geometric realization of spatial trees."""

from copy import deepcopy
from dataclasses import dataclass

from morphogenesis.architecture.entities import Portal, Room
from morphogenesis.architecture.connected_assembly import ConnectedAssembly

from .analysis import analyze_graph, breadth_first_tree
from .planning import plan_tree


ROOT_WALLS = ("north", "south", "east", "west")
CHILD_WALLS = ("north", "east", "west")


class RealizationError(ValueError):
    """A spatial graph cannot be realized under the current strategy."""


@dataclass
class SpatialRealization:
    graph: object
    plan: object
    assembly: ConnectedAssembly
    portal_assignments: dict

    def mesh(self):
        return self.assembly.mesh()

    def manifest(self):
        return deepcopy({
            "graph": self.graph.manifest(),
            "construction_plan": self.plan.manifest(),
            "portal_assignments": self.portal_assignments,
            "assembly": self.assembly.manifest(),
        })


def assign_portals(graph, root):
    """Assign one centered portal per incident edge."""

    traversal = breadth_first_tree(graph, root)
    assignments = {}

    for name in traversal["order"]:
        parent = traversal["parents"].get(name)
        neighbors = graph.neighbors(name)

        children = [
            neighbor
            for neighbor in neighbors
            if neighbor != parent
        ]

        walls = ROOT_WALLS if name == root else CHILD_WALLS

        if len(children) > len(walls):
            raise RealizationError(
                f"Insufficient portal walls for {name}"
            )

        mapping = {}

        if parent is not None:
            mapping[parent] = "south"

        mapping.update(zip(children, walls))
        assignments[name] = mapping

    return assignments


def construct_room(graph, name, assignments):
    """Translate a graph node into an architectural room."""

    node = graph.nodes[name]
    portals = []

    for neighbor, wall in assignments[name].items():
        edge = graph.get_edge(name, neighbor)

        portals.append(
            Portal(
                name=neighbor,
                wall=wall,
                offset=0.0,
                width=edge.width,
                height=edge.height,
                sill=0.0,
            )
        )

    return Room(
        name=node.name,
        width=node.width,
        depth=node.depth,
        height=node.height,
        thickness=node.thickness,
        portals=tuple(portals),
    )


def realize_tree(graph, root, max_nodes=128, portal_assignments=None):
    """Realize a spatial tree using bounded deterministic placement."""

    if max_nodes < 1:
        raise ValueError("max_nodes must be positive")

    if len(graph.nodes) > max_nodes:
        raise RealizationError(
            f"Graph exceeds realization limit of {max_nodes} nodes"
        )

    if root not in graph.nodes:
        raise RealizationError(f"Unknown root: {root}")

    analysis = analyze_graph(graph)

    if not analysis["tree"]:
        raise RealizationError(
            "Realization currently requires a connected acyclic graph"
        )

    if analysis["maximum_degree"] > 4:
        raise RealizationError(
            "Realization currently supports at most four portals per room"
        )

    plan = plan_tree(graph, root)
    if portal_assignments is None:
        assignments = assign_portals(graph, root)
    else:
        assignments = deepcopy(portal_assignments)
        if not isinstance(assignments, dict) or set(assignments) != set(graph.nodes):
            raise RealizationError("Portal assignment rooms do not match graph")
        for name, mapping in assignments.items():
            if (not isinstance(mapping, dict)
                or set(mapping) != set(graph.neighbors(name))
                or any(wall not in ROOT_WALLS for wall in mapping.values())
                or len(set(mapping.values())) != len(mapping)):
                raise RealizationError(f"Invalid portal assignments for {name}")

    try:
        rooms = {
            name: construct_room(graph, name, assignments)
            for name in graph.nodes
        }
    except ValueError as exc:
        raise RealizationError(
            f"Invalid room or portal geometry: {exc}"
        ) from exc

    assembly = ConnectedAssembly()
    assembly.add(rooms[root])

    for index, step in enumerate(plan.steps, start=1):
        try:
            assembly.connect_corridor(
                fixed_name=step.source,
                fixed_portal_name=step.destination,
                moving_room=rooms[step.destination],
                moving_portal_name=step.source,
                length=step.length,
                thickness=step.thickness,
                name=f"corridor_{index:04d}",
            )
        except ValueError as exc:
            raise RealizationError(
                f"Cannot realize connection "
                f"{step.source} -> {step.destination}: {exc}"
            ) from exc

    return SpatialRealization(
        graph=graph,
        plan=plan,
        assembly=assembly,
        portal_assignments=assignments,
    )
