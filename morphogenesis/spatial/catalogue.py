from morphogenesis.spatial.graph import (
    SpatialGraph,
    SpatialNode,
    SpatialEdge,
)


def linear_index():
    graph = SpatialGraph()

    names = (
        "entrance",
        "foundations",
        "development",
        "applications",
        "conclusions",
    )

    for name in names:
        graph.add_node(
            SpatialNode(
                name=name,
                category="chronological",
            )
        )

    for a,b in zip(names,names[1:]):
        graph.add_edge(
            SpatialEdge(
                a,b,
                relationship="sequence",
            )
        )

    return graph


def disciplinary_library():
    graph = SpatialGraph()

    graph.add_node(
        SpatialNode(
            "entrance",
            width=10,
            depth=10,
            category="index",
        )
    )

    disciplines = (
        "mathematics",
        "physics",
        "philosophy",
        "computation",
    )

    for discipline in disciplines:
        graph.add_node(
            SpatialNode(
                discipline,
                category="discipline",
            )
        )

        graph.add_edge(
            SpatialEdge(
                "entrance",
                discipline,
                length=5,
                relationship="classification",
            )
        )

    return graph


def mathematical_archive():
    graph = SpatialGraph()

    relationships = (
        ("entrance","geometry"),
        ("entrance","algebra"),
        ("geometry","topology"),
        ("geometry","differential_geometry"),
        ("algebra","linear_algebra"),
        ("algebra","abstract_algebra"),
        ("topology","manifolds"),
        ("differential_geometry","curvature"),
    )

    names = sorted({
        name
        for pair in relationships
        for name in pair
    })

    for name in names:
        graph.add_node(
            SpatialNode(
                name=name,
                category="mathematics",
            )
        )

    for a,b in relationships:
        graph.add_edge(
            SpatialEdge(
                a,b,
                relationship="classification",
            )
        )

    return graph


def cyclic_gallery():
    graph = SpatialGraph()

    names = (
        "entrance",
        "gallery_a",
        "gallery_b",
        "gallery_c",
    )

    for name in names:
        graph.add_node(
            SpatialNode(name)
        )

    for a,b in zip(
        names,
        names[1:]+names[:1],
    ):
        graph.add_edge(
            SpatialEdge(
                a,b,
                relationship="circulation",
            )
        )

    return graph


GRAPH_CATALOGUE = {
    "linear_index": linear_index,
    "disciplinary_library": disciplinary_library,
    "mathematical_archive": mathematical_archive,
    "cyclic_gallery": cyclic_gallery,
}
