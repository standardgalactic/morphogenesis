"""Versioned serialization of semantic spatial environments."""

import json

from hashlib import sha256

from .semantic_entities import (
    SemanticEntity,
    SemanticRelation,
    SemanticError,
)

from .semantic_registry import SemanticRegistry

from .semantic_bindings import (
    SpatialBinding,
    SpatialBindings,
)


SCHEMA_VERSION = 1


def canonical_json(value):
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def fingerprint(value):
    return sha256(
        canonical_json(value).encode("utf-8")
    ).hexdigest()


class SemanticManifest:

    def __init__(self, registry, bindings):
        if bindings.registry is not registry:
            raise SemanticError(
                "Registry and bindings do not correspond"
            )

        self.registry = registry
        self.bindings = bindings

    def payload(self):
        return {
            "schema_version": SCHEMA_VERSION,
            "registry": self.registry.manifest(),
            "spatial": {
                "rooms": sorted(
                    self.bindings.rooms
                ),
                "furnishings": {
                    room: sorted(names)
                    for room, names in sorted(
                        self.bindings.furnishings.items()
                    )
                },
                "bindings": self.bindings.manifest(),
            },
        }

    def manifest(self):
        payload = self.payload()

        return {
            **payload,
            "fingerprint": fingerprint(payload),
        }

    def to_json(self):
        return json.dumps(
            self.manifest(),
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
            allow_nan=False,
        ) + "\n"

    @classmethod
    def from_manifest(cls, manifest):
        if manifest.get("schema_version") != SCHEMA_VERSION:
            raise SemanticError(
                "Unsupported semantic schema version"
            )

        payload = {
            key: value
            for key, value in manifest.items()
            if key != "fingerprint"
        }

        if manifest.get("fingerprint") != fingerprint(
            payload
        ):
            raise SemanticError(
                "Semantic manifest fingerprint mismatch"
            )

        registry = SemanticRegistry()

        for record in payload["registry"]["entities"]:
            registry.add(SemanticEntity(**record))

        for record in payload["registry"]["relations"]:
            registry.add_relation(
                SemanticRelation(**record)
            )

        spatial = payload["spatial"]

        bindings = SpatialBindings(
            registry,
            spatial["rooms"],
            furnishings=spatial["furnishings"],
        )

        for record in spatial["bindings"]:
            bindings.add(SpatialBinding(**record))

        result = cls(registry, bindings)

        if canonical_json(result.payload()) != canonical_json(
            payload
        ):
            raise SemanticError(
                "Noncanonical semantic manifest"
            )

        return result

    @classmethod
    def from_json(cls, text):
        return cls.from_manifest(json.loads(text))
