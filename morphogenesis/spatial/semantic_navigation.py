"""Navigate toward semantic objects through spatial environments."""

from .semantic_entities import SemanticError

from .navigation_paths import (
    shortest_navigation_path,
)


def navigate_to_entity(
    manifest,
    navigation_graph,
    source,
    identifier,
    max_locations=128,
    max_expansions=4096,
):
    """Find the nearest accessible room representing an entity."""

    entity = manifest.registry.get(identifier)

    if source not in navigation_graph.nodes:
        raise SemanticError(
            f"Unknown navigation source: {source}"
        )

    locations = manifest.bindings.locations(
        identifier
    )

    rooms = sorted({
        binding.room
        for binding in locations
    })

    if len(rooms) > max_locations:
        raise SemanticError(
            "Semantic navigation location budget exceeded"
        )

    candidates = []

    for room in rooms:
        if room not in navigation_graph.nodes:
            continue

        path = shortest_navigation_path(
            navigation_graph,
            source,
            room,
            max_expansions=max_expansions,
        )

        if path is not None:
            candidates.append((room, path))

    if not candidates:
        return None

    room, path = min(
        candidates,
        key=lambda candidate: (
            candidate[1].distance,
            candidate[0],
            candidate[1].rooms,
        ),
    )

    return {
        "entity": entity.identifier,
        "title": entity.title,
        "destination": room,
        "bindings": [
            binding.manifest()
            for binding in locations
            if binding.room == room
        ],
        "path": path.manifest(),
    }
