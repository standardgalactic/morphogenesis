from dataclasses import dataclass, asdict
from math import isfinite


@dataclass(frozen=True)
class SpatialNode:
    name: str
    width: float = 6.0
    depth: float = 6.0
    height: float = 3.0
    thickness: float = 0.2
    category: str = ""
    content: str = ""

    def __post_init__(self):
        if not isinstance(self.name,str) or not self.name:
            raise ValueError("Node requires a name")

        dimensions = (
            self.width,
            self.depth,
            self.height,
            self.thickness,
        )

        if not all(map(isfinite,dimensions)):
            raise ValueError("Nonfinite node dimensions")

        if min(dimensions) <= 0:
            raise ValueError("Invalid node dimensions")


@dataclass(frozen=True)
class SpatialEdge:
    source: str
    destination: str
    length: float = 4.0
    width: float = 1.2
    height: float = 2.2
    thickness: float = 0.2
    relationship: str = "connection"

    def __post_init__(self):
        if not self.source or not self.destination:
            raise ValueError("Edge requires endpoints")

        if self.source == self.destination:
            raise ValueError("Self-connections unsupported")

        dimensions = (
            self.length,
            self.width,
            self.height,
            self.thickness,
        )

        if not all(map(isfinite,dimensions)):
            raise ValueError("Nonfinite edge dimensions")

        if min(dimensions) <= 0:
            raise ValueError("Invalid edge dimensions")

    @property
    def key(self):
        return tuple(sorted((
            self.source,
            self.destination,
        )))


class SpatialGraph:

    def __init__(self):
        self._nodes = {}
        self._edges = {}
        self._adjacency = {}

    @property
    def nodes(self):
        return dict(self._nodes)

    @property
    def edges(self):
        return tuple(self._edges.values())

    def add_node(self,node):
        if node.name in self._nodes:
            raise ValueError(
                f"Duplicate node: {node.name}"
            )

        self._nodes[node.name] = node
        self._adjacency[node.name] = {}

        return node

    def add_edge(self,edge):
        if edge.source not in self._nodes:
            raise ValueError("Unknown source node")

        if edge.destination not in self._nodes:
            raise ValueError("Unknown destination node")

        if edge.key in self._edges:
            raise ValueError("Duplicate connection")

        self._edges[edge.key] = edge

        self._adjacency[edge.source][
            edge.destination
        ] = edge

        self._adjacency[edge.destination][
            edge.source
        ] = edge

        return edge

    def neighbors(self,name):
        return tuple(sorted(
            self._adjacency[name]
        ))

    def degree(self,name):
        return len(self._adjacency[name])

    def get_edge(self,a,b):
        return self._adjacency[a][b]

    def manifest(self):
        return {
            "nodes": [
                asdict(node)
                for node in self._nodes.values()
            ],
            "edges": [
                asdict(edge)
                for edge in self._edges.values()
            ],
        }

    @classmethod
    def from_manifest(cls,manifest):
        graph = cls()

        for data in manifest["nodes"]:
            graph.add_node(
                SpatialNode(**data)
            )

        for data in manifest["edges"]:
            graph.add_edge(
                SpatialEdge(**data)
            )

        return graph
