"""Synthetic semantic environments for validation."""

from .semantic_entities import (
    SemanticEntity,
    SemanticRelation,
)

from .semantic_registry import SemanticRegistry

from .semantic_bindings import (
    SpatialBinding,
    SpatialBindings,
)

from .semantic_manifest import SemanticManifest

from .catalogue import disciplinary_library
from .realization import realize_tree


def mathematical_semantic_library():
    registry = SemanticRegistry()

    specifications = (
        (
            "mathematics",
            "Mathematical Collection",
            "collection",
            "mathematics",
            ("geometry", "algebra"),
        ),
        (
            "geometry",
            "Differential Geometry",
            "concept",
            "mathematics",
            ("curvature", "manifold"),
        ),
        (
            "topology",
            "Topological Invariants",
            "document",
            "mathematics",
            ("topology", "geometry"),
        ),
        (
            "curvature",
            "Curvature and Geometric Evolution",
            "document",
            "mathematics",
            ("curvature", "geometry"),
        ),
        (
            "physics",
            "Physical Sciences Collection",
            "collection",
            "physics",
            ("fields", "dynamics"),
        ),
        (
            "fields",
            "Field Dynamics",
            "document",
            "physics",
            ("fields", "geometry"),
        ),
        (
            "logic",
            "Constraint and Logical Inference",
            "document",
            "philosophy",
            ("logic", "constraints"),
        ),
        (
            "computation",
            "Computational Geometry",
            "document",
            "computation",
            ("geometry", "algorithms"),
        ),
        (
            "unassigned",
            "Unassigned Research Notes",
            "document",
            "mathematics",
            ("draft",),
        ),
    )

    identifiers = {}

    for key, title, kind, category, tags in specifications:
        entity = SemanticEntity.from_source(
            "synthetic",
            key,
            title,
            kind,
            categories=(category,),
            tags=tags,
        )

        identifiers[key] = registry.add(entity)

    relations = (
        ("mathematics", "geometry", "contains"),
        ("mathematics", "topology", "contains"),
        ("mathematics", "curvature", "contains"),
        ("geometry", "curvature", "elaborated_by"),
        ("topology", "geometry", "related_to"),
        ("physics", "fields", "contains"),
        ("fields", "curvature", "related_to"),
        ("computation", "geometry", "applies"),
        ("logic", "computation", "related_to"),
    )

    for source, destination, relationship in relations:
        registry.add_relation(SemanticRelation(
            identifiers[source],
            identifiers[destination],
            relationship,
        ))

    realization = realize_tree(
        disciplinary_library(),
        "entrance",
    )

    bindings = SpatialBindings(
        registry,
        realization.assembly.rooms,
        furnishings={
            "mathematics": (
                "geometry_panel",
                "collection_shelf",
            ),
            "physics": ("field_panel",),
            "computation": ("algorithm_panel",),
        },
    )

    assignments = (
        ("mathematics", "entrance", None, "index"),
        ("mathematics", "mathematics",
         "collection_shelf", "collection"),
        ("geometry", "mathematics",
         "geometry_panel", "exhibit"),
        ("topology", "mathematics",
         "collection_shelf", "document"),
        ("curvature", "mathematics",
         "collection_shelf", "document"),
        ("physics", "entrance", None, "index"),
        ("physics", "physics", None, "collection"),
        ("fields", "physics", "field_panel", "exhibit"),
        ("logic", "philosophy", None, "document"),
        ("computation", "computation",
         "algorithm_panel", "exhibit"),
        ("geometry", "computation",
         "algorithm_panel", "cross_reference"),
    )

    for key, room, furnishing, role in assignments:
        bindings.add(SpatialBinding(
            entity=identifiers[key],
            room=room,
            furnishing=furnishing,
            role=role,
        ))

    return (
        SemanticManifest(registry, bindings),
        realization,
        identifiers,
    )
