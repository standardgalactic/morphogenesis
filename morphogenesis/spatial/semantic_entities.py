"""Persistent semantic entities for spatial environments."""

from dataclasses import dataclass, asdict
from hashlib import sha256
import json


class SemanticError(ValueError):
    """Invalid semantic specification."""


def require_identifier(value):
    if not isinstance(value, str) or not value.strip():
        raise SemanticError("Identifier must be nonempty")

    if any(ord(character) < 32 for character in value):
        raise SemanticError(
            "Identifier contains control characters"
        )

    return value


def stable_identifier(namespace, key):
    """Derive an identifier from a persistent source key."""

    require_identifier(namespace)
    require_identifier(key)

    payload = json.dumps(
        [namespace, key],
        ensure_ascii=False,
        separators=(",", ":"),
    ).encode("utf-8")

    return f"{namespace}:{sha256(payload).hexdigest()}"


@dataclass(frozen=True)
class SemanticEntity:
    identifier: str
    title: str
    kind: str
    source: str = ""
    description: str = ""
    categories: tuple = ()
    tags: tuple = ()

    def __post_init__(self):
        require_identifier(self.identifier)
        require_identifier(self.title)
        require_identifier(self.kind)

        for field in ("categories", "tags"):
            values = getattr(self, field)

            if isinstance(values, str):
                raise SemanticError(
                    f"{field} must be a collection"
                )

            values = tuple(sorted(set(values)))

            for value in values:
                require_identifier(value)

            object.__setattr__(self, field, values)

    def manifest(self):
        return asdict(self)

    @classmethod
    def from_source(
        cls,
        namespace,
        source_key,
        title,
        kind,
        **metadata,
    ):
        return cls(
            identifier=stable_identifier(
                namespace, source_key
            ),
            title=title,
            kind=kind,
            **metadata,
        )


@dataclass(frozen=True)
class SemanticRelation:
    source: str
    destination: str
    relationship: str

    def __post_init__(self):
        require_identifier(self.source)
        require_identifier(self.destination)
        require_identifier(self.relationship)

        if self.source == self.destination:
            raise SemanticError(
                "Self-relations are not supported"
            )

    @property
    def key(self):
        return (
            self.source,
            self.destination,
            self.relationship,
        )

    def manifest(self):
        return asdict(self)
