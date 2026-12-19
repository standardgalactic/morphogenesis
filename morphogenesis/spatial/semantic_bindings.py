"""Many-to-many associations between semantics and space."""

from dataclasses import dataclass, asdict

from .semantic_entities import (
    SemanticError,
    require_identifier,
)


@dataclass(frozen=True)
class SpatialBinding:
    entity: str
    room: str
    furnishing: str | None = None
    role: str = "representation"

    def __post_init__(self):
        require_identifier(self.entity)
        require_identifier(self.room)
        require_identifier(self.role)

        if self.furnishing is not None:
            require_identifier(self.furnishing)

    @property
    def key(self):
        return (
            self.entity,
            self.room,
            self.furnishing or "",
            self.role,
        )

    def manifest(self):
        return asdict(self)


class SpatialBindings:

    def __init__(
        self,
        registry,
        rooms,
        furnishings=None,
        max_bindings=50000,
    ):
        if type(max_bindings) is not int or max_bindings < 1:
            raise SemanticError(
                "Invalid spatial binding budget"
            )

        self.registry = registry
        self.rooms = frozenset(rooms)
        self.max_bindings = max_bindings

        self.furnishings = {
            room: frozenset(names)
            for room, names in (
                furnishings or {}
            ).items()
        }

        if not set(self.furnishings).issubset(
            self.rooms
        ):
            raise SemanticError(
                "Furnishings reference unknown rooms"
            )

        self._bindings = {}

    @property
    def bindings(self):
        return tuple(
            self._bindings[key]
            for key in sorted(self._bindings)
        )

    def add(self, binding):
        self.registry.get(binding.entity)

        if binding.room not in self.rooms:
            raise SemanticError(
                f"Unknown spatial room: {binding.room}"
            )

        if binding.furnishing is not None:
            names = self.furnishings.get(
                binding.room, ()
            )

            if binding.furnishing not in names:
                raise SemanticError(
                    f"Unknown furnishing: "
                    f"{binding.furnishing}"
                )

        if binding.key in self._bindings:
            raise SemanticError(
                "Duplicate spatial binding"
            )

        if len(self._bindings) >= self.max_bindings:
            raise SemanticError(
                "Spatial binding budget exceeded"
            )

        self._bindings[binding.key] = binding

    def locations(self, identifier):
        self.registry.get(identifier)

        return tuple(
            binding
            for binding in self.bindings
            if binding.entity == identifier
        )

    def room_contents(self, room):
        if room not in self.rooms:
            raise SemanticError(
                f"Unknown room: {room}"
            )

        identifiers = {
            binding.entity
            for binding in self.bindings
            if binding.room == room
        }

        return tuple(
            self.registry.get(identifier)
            for identifier in sorted(identifiers)
        )

    def furnishing_contents(self, room, furnishing):
        if furnishing not in self.furnishings.get(
            room, ()
        ):
            raise SemanticError(
                "Unknown spatial furnishing"
            )

        identifiers = {
            binding.entity
            for binding in self.bindings
            if binding.room == room
            and binding.furnishing == furnishing
        }

        return tuple(
            self.registry.get(identifier)
            for identifier in sorted(identifiers)
        )

    def manifest(self):
        return [
            binding.manifest()
            for binding in self.bindings
        ]
