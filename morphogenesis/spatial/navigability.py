"""Construct agent-relative navigability graphs."""

from dataclasses import dataclass, asdict
from math import dist

from morphogenesis.architecture.connections import world_portal

from .admissibility import evaluate_clearance


@dataclass(frozen=True)
class NavigationEdge:
    source: str
    destination: str
    distance: float
    corridor: str | None
    clearance: dict

    def manifest(self):
        return asdict(self)


class NavigationGraph:

    def __init__(self, agent):
        self.agent = agent
        self.nodes = {}
        self.edges = []
        self.rejected = []
        self.adjacency = {}

    def add_node(self, name, position, clearance):
        self.nodes[name] = {
            "position": tuple(position),
            "clearance": clearance,
        }

        self.adjacency[name] = []

    def add_edge(self, edge):
        self.edges.append(edge)

        self.adjacency[edge.source].append(
            (edge.destination, edge)
        )

        self.adjacency[edge.destination].append(
            (edge.source, edge)
        )

    def neighbors(self, name):
        if name not in self.nodes:
            raise ValueError(f"Unknown room: {name}")

        return tuple(sorted(
            self.adjacency[name],
            key=lambda item: (
                item[0],
                item[1].distance,
                item[1].corridor or "",
            ),
        ))

    def manifest(self):
        return {
            "agent": self.agent.manifest(),
            "nodes": self.nodes,
            "edges": [
                edge.manifest() for edge in self.edges
            ],
            "rejected": self.rejected,
        }


def connection_key(first, second):
    return tuple(sorted((tuple(first), tuple(second))))


def build_navigation_graph(
    assembly,
    agent,
    max_rooms=512,
    max_connections=2048,
):
    """Compile an assembly into an admissible movement graph."""

    if len(assembly.rooms) > max_rooms:
        raise ValueError("Navigation room budget exceeded")

    if len(assembly.connections) > max_connections:
        raise ValueError("Navigation connection budget exceeded")

    graph = NavigationGraph(agent)

    for name, room in sorted(assembly.rooms.items()):
        placement = assembly.placements[name]

        clearance = evaluate_clearance(
            agent,
            width=min(room.width, room.depth),
            height=room.height,
        )

        graph.add_node(
            name,
            placement.point((0.0, 0.0, 0.0)),
            clearance,
        )

    corridors = {}

    for record in getattr(
        assembly, "corridor_connections", ()
    ):
        key = connection_key(
            record["source"],
            record["destination"],
        )

        corridors[key] = record["corridor"]

    for first, second in assembly.connections:
        a, portal_a_name = first
        b, portal_b_name = second

        room_a = assembly.rooms[a]
        room_b = assembly.rooms[b]

        portal_a = room_a.get_portal(portal_a_name)
        portal_b = room_b.get_portal(portal_b_name)

        frame_a = world_portal(
            room_a,
            portal_a,
            assembly.placements[a],
        )

        frame_b = world_portal(
            room_b,
            portal_b,
            assembly.placements[b],
        )

        width = min(portal_a.width, portal_b.width)
        height = min(portal_a.height, portal_b.height)

        step = max(
            portal_a.sill,
            portal_b.sill,
            abs(
                frame_a["position"][2]
                - frame_b["position"][2]
            ),
        )

        key = connection_key(first, second)
        corridor_name = corridors.get(key)

        if corridor_name is not None:
            corridor = assembly.corridors[corridor_name]

            width = min(width, corridor.width)
            height = min(height, corridor.height)

            passage_distance = corridor.length

        else:
            passage_distance = dist(
                frame_a["position"],
                frame_b["position"],
            )

        clearance = evaluate_clearance(
            agent,
            width=width,
            height=height,
            step=step,
        )

        reasons = list(clearance["reasons"])

        if not graph.nodes[a]["clearance"]["admissible"]:
            reasons.append("source_room_inadmissible")

        if not graph.nodes[b]["clearance"]["admissible"]:
            reasons.append("destination_room_inadmissible")

        clearance["reasons"] = reasons
        clearance["admissible"] = not reasons

        if reasons:
            graph.rejected.append({
                "source": a,
                "destination": b,
                "corridor": corridor_name,
                "clearance": clearance,
            })

            continue

        center_a = graph.nodes[a]["position"]
        center_b = graph.nodes[b]["position"]

        distance = (
            dist(center_a, frame_a["position"])
            + passage_distance
            + dist(frame_b["position"], center_b)
        )

        graph.add_edge(NavigationEdge(
            source=a,
            destination=b,
            distance=distance,
            corridor=corridor_name,
            clearance=clearance,
        ))

    return graph
