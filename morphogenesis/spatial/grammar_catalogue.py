"""Reusable spatial grammar specifications."""

from .grammar import (
    SpatialGrammar,
    Rule,
    Production,
    RoomTemplate,
    Attachment,
)


def recursive_sequence():
    return SpatialGrammar(
        rules=(
            Rule(
                symbol="chamber",
                template=RoomTemplate(
                    category="sequence",
                ),
                children=(
                    Production(
                        label="next",
                        symbol="chamber",
                    ),
                ),
            ),
        ),
        root="chamber",
    )


def recursive_hierarchy(branching=2):
    return SpatialGrammar(
        rules=(
            Rule(
                symbol="chamber",
                template=RoomTemplate(
                    category="hierarchy",
                ),
                children=(
                    Production(
                        label="branch",
                        symbol="chamber",
                        count=branching,
                    ),
                ),
            ),
        ),
        root="chamber",
    )


def semantic_library():
    attachment = Attachment(
        length=6.0,
        relationship="classification",
    )

    return SpatialGrammar(
        rules=(
            Rule(
                symbol="library",
                template=RoomTemplate(
                    width=12.0,
                    depth=12.0,
                    category="library",
                    content="General index",
                ),
                children=(
                    Production(
                        "mathematics",
                        "mathematics",
                        attachment=attachment,
                    ),
                    Production(
                        "physics",
                        "physics",
                        attachment=attachment,
                    ),
                    Production(
                        "philosophy",
                        "philosophy",
                        attachment=attachment,
                    ),
                ),
            ),

            Rule(
                symbol="mathematics",
                template=RoomTemplate(
                    category="mathematics",
                    content="Mathematical index",
                ),
                children=(
                    Production("geometry", "gallery"),
                    Production("algebra", "gallery"),
                ),
            ),

            Rule(
                symbol="physics",
                template=RoomTemplate(
                    category="physics",
                    content="Physical sciences index",
                ),
                children=(
                    Production("mechanics", "gallery"),
                    Production("fields", "gallery"),
                ),
            ),

            Rule(
                symbol="philosophy",
                template=RoomTemplate(
                    category="philosophy",
                    content="Philosophical index",
                ),
                children=(
                    Production("logic", "gallery"),
                    Production("epistemology", "gallery"),
                ),
            ),

            Rule(
                symbol="gallery",
                template=RoomTemplate(
                    content="Thematic gallery",
                ),
                children=(
                    Production(
                        label="collection",
                        symbol="collection",
                        count=2,
                    ),
                ),
            ),

            Rule(
                symbol="collection",
                template=RoomTemplate(
                    content="Document collection",
                ),
            ),
        ),
        root="library",
    )


GRAMMAR_CATALOGUE = {
    "recursive_sequence": (
        recursive_sequence,
        8,
    ),
    "binary_hierarchy": (
        lambda: recursive_hierarchy(2),
        5,
    ),
    "ternary_hierarchy": (
        lambda: recursive_hierarchy(3),
        4,
    ),
    "semantic_library": (
        semantic_library,
        3,
    ),
}
