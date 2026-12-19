"""Construct bounded-degree spatial corpus organizations."""

from morphogenesis.spatial.graph import (
    SpatialGraph,
    SpatialNode,
    SpatialEdge,
)


def organize_corpus(allocations):
    graph = SpatialGraph()

    graph.add_node(SpatialNode(
        name="entrance",
        width=8.0,
        depth=8.0,
        category="index",
        content="Corpus directory",
    ))

    names = ["entrance"]

    for allocation in allocations:
        graph.add_node(SpatialNode(
            name=allocation.name,
            width=8.0,
            depth=8.0,
            height=3.0,
            category=allocation.collection,
            content=allocation.collection,
        ))

        names.append(allocation.name)

    for index in range(1, len(names)):
        parent = (index - 1) // 2

        graph.add_edge(SpatialEdge(
            source=names[parent],
            destination=names[index],
            length=4.0,
            relationship="collection_access",
        ))

    return graph
