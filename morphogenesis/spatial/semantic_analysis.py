"""Semantic retrieval and spatial representation analysis."""

from collections import Counter

from .semantic_entities import SemanticError


def search_entities(
    registry,
    query,
    kind=None,
    category=None,
    limit=50,
):
    """Deterministic lexical retrieval over semantic metadata."""

    if type(limit) is not int or limit < 1:
        raise SemanticError(
            "Search limit must be positive"
        )

    terms = tuple(
        sorted(set(query.casefold().split()))
    )

    if not terms:
        return ()

    matches = []

    for entity in registry.entities.values():
        if kind is not None and entity.kind != kind:
            continue

        if (
            category is not None
            and category not in entity.categories
        ):
            continue

        title = entity.title.casefold()

        metadata = " ".join((
            entity.description,
            entity.kind,
            *entity.categories,
            *entity.tags,
        )).casefold()

        if not all(
            term in title or term in metadata
            for term in terms
        ):
            continue

        score = sum(
            3 * int(term in title)
            + int(term in metadata)
            for term in terms
        )

        matches.append({
            "identifier": entity.identifier,
            "title": entity.title,
            "kind": entity.kind,
            "score": score,
        })

    matches.sort(
        key=lambda record: (
            -record["score"],
            record["title"].casefold(),
            record["identifier"],
        )
    )

    return tuple(matches[:limit])


def analyze_semantic_coverage(manifest):
    registry = manifest.registry
    bindings = manifest.bindings

    entities = registry.entities

    represented = {
        binding.entity
        for binding in bindings.bindings
    }

    occupied_rooms = {
        binding.room
        for binding in bindings.bindings
    }

    entity_locations = {}

    for binding in bindings.bindings:
        entity_locations.setdefault(
            binding.entity, set()
        ).add(binding.room)

    kinds = Counter(
        entity.kind
        for entity in entities.values()
    )

    relationships = Counter(
        relation.relationship
        for relation in registry.relations
    )

    return {
        "entities": len(entities),
        "relations": len(registry.relations),
        "bindings": len(bindings.bindings),
        "rooms": len(bindings.rooms),
        "represented_entities": len(represented),
        "unrepresented_entities": sorted(
            set(entities) - represented
        ),
        "coverage_ratio": (
            len(represented) / len(entities)
            if entities else 0.0
        ),
        "occupied_rooms": len(occupied_rooms),
        "empty_rooms": sorted(
            bindings.rooms - occupied_rooms
        ),
        "room_occupation_ratio": (
            len(occupied_rooms) / len(bindings.rooms)
            if bindings.rooms else 0.0
        ),
        "multiply_located_entities": sorted(
            identifier
            for identifier, rooms in entity_locations.items()
            if len(rooms) > 1
        ),
        "entity_kinds": dict(sorted(kinds.items())),
        "relationship_kinds": dict(
            sorted(relationships.items())
        ),
    }
