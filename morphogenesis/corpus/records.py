"""Validated records for curated intellectual corpora."""

from dataclasses import dataclass, asdict

from morphogenesis.spatial.semantic_entities import (
    require_identifier,
)


class CorpusError(ValueError):
    """Invalid or inadmissible corpus specification."""


def normalize_terms(values):
    if isinstance(values, str):
        values = values.split(";")

    if not isinstance(values, (tuple, list)):
        raise CorpusError("Expected a collection of terms")

    result = set()

    for value in values:
        if not isinstance(value, str):
            raise CorpusError("Expected textual metadata")

        value = value.strip()

        if value:
            require_identifier(value)
            result.add(value)

    return tuple(sorted(result))


@dataclass(frozen=True)
class CorpusRecord:
    key: str
    title: str
    collection: str
    kind: str = "document"
    source: str = ""
    abstract: str = ""
    categories: tuple = ()
    tags: tuple = ()
    references: tuple = ()

    def __post_init__(self):
        for field in (
            "key", "title", "collection", "kind"
        ):
            value = getattr(self, field)
            require_identifier(value)
            object.__setattr__(
                self, field, value.strip()
            )

        for field in ("source", "abstract"):
            if not isinstance(
                getattr(self, field), str
            ):
                raise CorpusError(
                    f"{field} must be textual"
                )

        for field in (
            "categories", "tags", "references"
        ):
            object.__setattr__(
                self,
                field,
                normalize_terms(getattr(self, field)),
            )

        if self.key in self.references:
            raise CorpusError(
                f"Self-reference: {self.key}"
            )

    def manifest(self):
        return asdict(self)
