"""Experimental furnished architectural interiors."""

from .entities import Room, Portal

from .furnishings import (
    Furnishing,
    make_furnishing,
)

from .furnished_room import FurnishedRoom

from .furnishing_placement import place_furnishing


def chamber(name, width=6.0, depth=6.0, portals=()):
    return FurnishedRoom(Room(
        name=name,
        width=width,
        depth=depth,
        portals=tuple(
            Portal(name=wall, wall=wall)
            for wall in portals
        ),
    ))


def empty_chamber():
    return chamber(
        "empty_chamber",
        portals=("north", "south"),
    )


def reading_room():
    room = chamber(
        "reading_room",
        width=8.0,
        depth=8.0,
        portals=("north", "south"),
    )

    for index in range(8):
        place_furnishing(
            room,
            make_furnishing(
                "bookshelf",
                f"bookshelf_{index + 1:02d}",
                content=f"Collection {index + 1}",
            ),
        )

    room.add(make_furnishing(
        "table",
        "reading_table",
        x=0.0,
        y=0.0,
    ))

    return room


def exhibition_gallery():
    room = chamber(
        "exhibition_gallery",
        width=10.0,
        depth=8.0,
        portals=("east", "west"),
    )

    for index in range(6):
        place_furnishing(
            room,
            make_furnishing(
                "display_panel",
                f"panel_{index + 1:02d}",
                content=f"Exhibit {index + 1}",
            ),
        )

    for index, x in enumerate((-2.0, 0.0, 2.0)):
        room.add(make_furnishing(
            "pedestal",
            f"pedestal_{index + 1:02d}",
            x=x,
            y=0.0,
        ))

    return room


def partitioned_chamber():
    room = chamber("partitioned_chamber")

    room.add(Furnishing(
        name="divider",
        kind="partition",
        width=0.2,
        depth=6.0,
        height=2.2,
    ))

    return room


def bottleneck_chamber():
    room = chamber("bottleneck_chamber")

    for name, y in (
        ("upper_partition", 1.75),
        ("lower_partition", -1.75),
    ):
        room.add(Furnishing(
            name=name,
            kind="partition",
            width=0.2,
            depth=2.5,
            height=2.2,
            x=0.0,
            y=y,
        ))

    return room


FURNISHING_CATALOGUE = {
    "empty_chamber": empty_chamber,
    "reading_room": reading_room,
    "exhibition_gallery": exhibition_gallery,
    "partitioned_chamber": partitioned_chamber,
    "bottleneck_chamber": bottleneck_chamber,
}
