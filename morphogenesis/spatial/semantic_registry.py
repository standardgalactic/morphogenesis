"""Registry of semantic entities and their relationships."""

from .semantic_entities import SemanticError


class SemanticRegistry:

    def __init__(
        self,
        max_entities=10000,
        max_relations=50000,
    ):
        if (
            type(max_entities) is not int
            or max_entities < 1
            or type(max_relations) is not int
            or max_relations < 1
        ):
            raise SemanticError(
                "Invalid registry resource limits"
            )

        self.max_entities = max_entities
        self.max_relations = max_relations

        self._entities = {}
        self._relations = {}

    @property
    def entities(self):
        return dict(self._entities)

    @property
    def relations(self):
        return tuple(
            self._relations[key]
            for key in sorted(self._relations)
        )

    def add(self, entity):
        if entity.identifier in self._entities:
            raise SemanticError(
                f"Duplicate entity: {entity.identifier}"
            )

        if len(self._entities) >= self.max_entities:
            raise SemanticError(
                "Semantic entity budget exceeded"
            )

        self._entities[entity.identifier] = entity

        return entity.identifier

    def get(self, identifier):
        if identifier not in self._entities:
            raise SemanticError(
                f"Unknown entity: {identifier}"
            )

        return self._entities[identifier]

    def add_relation(self, relation):
        self.get(relation.source)
        self.get(relation.destination)

        if relation.key in self._relations:
            raise SemanticError(
                "Duplicate semantic relationship"
            )

        if len(self._relations) >= self.max_relations:
            raise SemanticError(
                "Semantic relation budget exceeded"
            )

        self._relations[relation.key] = relation

    def by_kind(self, kind):
        return tuple(
            entity
            for _, entity in sorted(
                self._entities.items()
            )
            if entity.kind == kind
        )

    def by_category(self, category):
        return tuple(
            entity
            for _, entity in sorted(
                self._entities.items()
            )
            if category in entity.categories
        )

    def by_tag(self, tag):
        return tuple(
            entity
            for _, entity in sorted(
                self._entities.items()
            )
            if tag in entity.tags
        )

    def related(
        self,
        identifier,
        relationship=None,
        direction="both",
    ):
        self.get(identifier)

        if direction not in (
            "incoming", "outgoing", "both"
        ):
            raise SemanticError(
                "Invalid relationship direction"
            )

        results = set()

        for relation in self.relations:
            if (
                relationship is not None
                and relation.relationship != relationship
            ):
                continue

            if (
                direction in ("outgoing", "both")
                and relation.source == identifier
            ):
                results.add(relation.destination)

            if (
                direction in ("incoming", "both")
                and relation.destination == identifier
            ):
                results.add(relation.source)

        return tuple(sorted(results))

    def manifest(self):
        return {
            "entities": [
                entity.manifest()
                for _, entity in sorted(
                    self._entities.items()
                )
            ],
            "relations": [
                relation.manifest()
                for relation in self.relations
            ],
        }
