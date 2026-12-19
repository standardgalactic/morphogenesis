"""Expand recursive spatial grammars into declarative graphs."""

from dataclasses import dataclass
from copy import deepcopy

from .graph import (
    SpatialGraph,
    SpatialNode,
    SpatialEdge,
)

from .grammar import GrammarError, validate_identifier
from .grammar_prediction import predict_expansion


@dataclass
class GrammarExpansion:
    grammar: object
    graph: SpatialGraph
    root: str
    prediction: dict
    provenance: dict

    def manifest(self):
        return {
            "grammar": self.grammar.manifest(),
            "root": self.root,
            "prediction": deepcopy(self.prediction),
            "graph": self.graph.manifest(),
            "provenance": deepcopy(self.provenance),
        }


def expand_grammar(
    grammar,
    depth,
    root_name="entrance",
    max_nodes=512,
    max_depth=32,
):
    """Materialize a bounded recursive spatial organization."""

    validate_identifier(root_name)

    prediction = predict_expansion(
        grammar,
        depth,
        max_nodes=max_nodes,
        max_depth=max_depth,
    )

    graph = SpatialGraph()
    provenance = {}

    def expand(
        symbol,
        name,
        parent,
        level,
        inherited_category,
        attachment=None,
    ):
        rule = grammar.rules[symbol]
        template = rule.template

        category = (
            template.category
            or inherited_category
        )

        graph.add_node(SpatialNode(
            name=name,
            width=template.width,
            depth=template.depth,
            height=template.height,
            thickness=template.thickness,
            category=category,
            content=template.content,
        ))

        provenance[name] = {
            "symbol": symbol,
            "parent": parent,
            "depth": level,
            "category": category,
            "truncated": (
                level == depth
                and bool(rule.children)
            ),
        }

        if parent is not None:
            graph.add_edge(SpatialEdge(
                source=parent,
                destination=name,
                length=attachment.length,
                width=attachment.width,
                height=attachment.height,
                thickness=attachment.thickness,
                relationship=attachment.relationship,
            ))

        if level == depth:
            return

        generated_labels = set()

        for production in rule.children:
            for label in production.labels():
                if label in generated_labels:
                    raise GrammarError(
                        f"Generated label collision: {label}"
                    )

                generated_labels.add(label)

                child_name = f"{name}/{label}"

                expand(
                    production.symbol,
                    child_name,
                    name,
                    level + 1,
                    category,
                    production.attachment,
                )

    expand(
        grammar.root,
        root_name,
        None,
        0,
        "",
    )

    if len(graph.nodes) != prediction["nodes"]:
        raise GrammarError(
            "Expansion size differs from prediction"
        )

    if len(graph.edges) != prediction["edges"]:
        raise GrammarError(
            "Expansion edge count differs from prediction"
        )

    return GrammarExpansion(
        grammar=grammar,
        graph=graph,
        root=root_name,
        prediction=prediction,
        provenance=provenance,
    )
