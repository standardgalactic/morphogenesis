"""Declarative recursive grammars for spatial organizations."""

from dataclasses import dataclass, field
from math import isfinite


class GrammarError(ValueError):
    """Invalid or inadmissible spatial grammar."""


def validate_identifier(value):
    if (
        not isinstance(value, str)
        or not value
        or "/" in value
    ):
        raise GrammarError(
            "Identifiers must be nonempty and cannot contain '/'"
        )


@dataclass(frozen=True)
class RoomTemplate:
    width: float = 6.0
    depth: float = 6.0
    height: float = 3.0
    thickness: float = 0.2
    category: str = ""
    content: str = ""

    def __post_init__(self):
        dimensions = (
            self.width,
            self.depth,
            self.height,
            self.thickness,
        )

        if not all(
            isfinite(value) and value > 0
            for value in dimensions
        ):
            raise GrammarError(
                "Room dimensions must be finite and positive"
            )


@dataclass(frozen=True)
class Attachment:
    length: float = 4.0
    width: float = 1.2
    height: float = 2.2
    thickness: float = 0.2
    relationship: str = "containment"

    def __post_init__(self):
        dimensions = (
            self.length,
            self.width,
            self.height,
            self.thickness,
        )

        if not all(
            isfinite(value) and value > 0
            for value in dimensions
        ):
            raise GrammarError(
                "Attachment dimensions must be finite and positive"
            )


@dataclass(frozen=True)
class Production:
    label: str
    symbol: str
    count: int = 1
    attachment: Attachment = field(
        default_factory=Attachment
    )

    def __post_init__(self):
        validate_identifier(self.label)
        validate_identifier(self.symbol)

        if type(self.count) is not int or self.count < 1:
            raise GrammarError(
                "Production multiplicity must be a positive integer"
            )

    def labels(self):
        if self.count == 1:
            return (self.label,)

        return tuple(
            f"{self.label}_{index + 1:03d}"
            for index in range(self.count)
        )


@dataclass(frozen=True)
class Rule:
    symbol: str
    template: RoomTemplate = field(
        default_factory=RoomTemplate
    )
    children: tuple = ()

    def __post_init__(self):
        validate_identifier(self.symbol)

        object.__setattr__(
            self,
            "children",
            tuple(self.children),
        )

        labels = set()

        for production in self.children:
            if production.label in labels:
                raise GrammarError(
                    f"Duplicate production label: "
                    f"{production.label}"
                )

            labels.add(production.label)


class SpatialGrammar:

    def __init__(self, rules, root):
        self.rules = {}

        for rule in rules:
            if rule.symbol in self.rules:
                raise GrammarError(
                    f"Duplicate rule: {rule.symbol}"
                )

            self.rules[rule.symbol] = rule

        if root not in self.rules:
            raise GrammarError(
                f"Unknown root symbol: {root}"
            )

        self.root = root

        for rule in self.rules.values():
            for production in rule.children:
                if production.symbol not in self.rules:
                    raise GrammarError(
                        f"Undefined symbol: {production.symbol}"
                    )

    def manifest(self):
        from dataclasses import asdict

        return {
            "root": self.root,
            "rules": [
                asdict(self.rules[symbol])
                for symbol in sorted(self.rules)
            ],
        }
