from morphogenesis.architecture.connected_assembly import (
    ConnectedAssembly,
)

from morphogenesis.architecture.environments import (
    chamber,
    mesh_generator,
)


def connected_gallery():
    assembly = ConnectedAssembly()

    assembly.add(
        chamber(
            "entrance",
            walls=("north",),
        )
    )

    previous = "entrance"

    for i in range(4):
        name = f"gallery_{i+1}"

        assembly.connect_corridor(
            previous,
            "north",
            chamber(
                name,
                width=6,
                depth=8,
                walls=(
                    ("south","north")
                    if i < 3
                    else ("south",)
                ),
            ),
            "south",
            length=3+i,
        )

        previous = name

    return assembly


def connected_library():
    assembly = ConnectedAssembly()

    assembly.add(
        chamber(
            "central_hall",
            width=8,
            depth=8,
            walls=(
                "north","south",
                "east","west",
            ),
        )
    )

    for direction in (
        "north","south","east","west"
    ):
        assembly.connect_corridor(
            "central_hall",
            direction,
            chamber(
                f"{direction}_library",
                width=6,
                depth=8,
                walls=("south",),
            ),
            "south",
            length=5,
        )

    return assembly


def connected_archive():
    assembly = ConnectedAssembly()

    assembly.add(
        chamber(
            "reception",
            walls=("north",),
        )
    )

    assembly.connect_corridor(
        "reception",
        "north",
        chamber(
            "junction",
            width=8,
            depth=8,
            walls=("south","east","west"),
        ),
        "south",
        length=4,
    )

    for direction in ("east","west"):
        name = f"{direction}_archive"

        assembly.connect_corridor(
            "junction",
            direction,
            chamber(
                name,
                width=6,
                depth=7,
                walls=("south","north"),
            ),
            "south",
            length=4,
        )

        assembly.connect_corridor(
            name,
            "north",
            chamber(
                f"{direction}_repository",
                width=7,
                depth=7,
                walls=("south",),
            ),
            "south",
            length=6,
        )

    return assembly


CONNECTED_ENVIRONMENTS = {
    "connected_gallery": connected_gallery,
    "connected_library": connected_library,
    "connected_archive": connected_archive,
}


CONNECTED_FORMS = {
    name: mesh_generator(generator)
    for name,generator
    in CONNECTED_ENVIRONMENTS.items()
}
