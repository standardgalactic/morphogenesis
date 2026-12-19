from dataclasses import dataclass, asdict

from morphogenesis.spatial.analysis import (
    analyze_graph,
    breadth_first_tree,
)


@dataclass(frozen=True)
class ConstructionStep:
    source: str
    destination: str
    length: float
    width: float
    height: float
    thickness: float
    relationship: str


@dataclass(frozen=True)
class ConstructionPlan:
    root: str
    steps: tuple

    def manifest(self):
        return {
            "root": self.root,
            "steps": [
                asdict(step)
                for step in self.steps
            ],
        }


def plan_tree(graph,root):
    report = analyze_graph(graph)

    if not report["connected"]:
        raise ValueError(
            "Architectural graph must be connected"
        )

    if not report["acyclic"]:
        raise ValueError(
            "Cyclic graph realization unsupported"
        )

    traversal = breadth_first_tree(
        graph,
        root,
    )

    steps = []

    for destination in traversal["order"]:
        source = traversal["parents"][destination]

        if source is None:
            continue

        edge = graph.get_edge(
            source,
            destination,
        )

        steps.append(
            ConstructionStep(
                source=source,
                destination=destination,
                length=edge.length,
                width=edge.width,
                height=edge.height,
                thickness=edge.thickness,
                relationship=edge.relationship,
            )
        )

    return ConstructionPlan(
        root=root,
        steps=tuple(steps),
    )
