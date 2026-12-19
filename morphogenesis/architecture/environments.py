from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.assembly import (
    Assembly,
)


def chamber(name,width=5,depth=5,walls=()):
    return Room(
        name=name,
        width=width,
        depth=depth,
        portals=tuple(
            Portal(wall,wall)
            for wall in walls
        ),
    )


def linear_gallery():
    assembly = Assembly()

    assembly.add(
        chamber(
            "entrance",
            walls=("north",),
        )
    )

    previous = "entrance"

    for i in range(4):
        name = f"gallery_{i+1}"

        assembly.connect(
            previous,
            "north",
            chamber(
                name,
                width=6,
                depth=8,
                walls=("south","north"),
            ),
            "south",
        )

        previous = name

    return assembly


def radial_library():
    assembly = Assembly()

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

    for wall in (
        "north","south","east","west"
    ):
        assembly.connect(
            "central_hall",
            wall,
            chamber(
                f"{wall}_library",
                width=5,
                depth=7,
                walls=("south",),
            ),
            "south",
        )

    return assembly


def branching_archive():
    assembly = Assembly()

    assembly.add(
        chamber(
            "reception",
            walls=("north",),
        )
    )

    assembly.connect(
        "reception",
        "north",
        chamber(
            "junction",
            width=8,
            depth=8,
            walls=("south","east","west"),
        ),
        "south",
    )

    for direction in ("east","west"):
        name = f"{direction}_archive"

        assembly.connect(
            "junction",
            direction,
            chamber(
                name,
                width=5,
                depth=7,
                walls=("south","north"),
            ),
            "south",
        )

        assembly.connect(
            name,
            "north",
            chamber(
                f"{direction}_repository",
                width=6,
                depth=6,
                walls=("south",),
            ),
            "south",
        )

    return assembly


ENVIRONMENTS = {
    "linear_gallery": linear_gallery,
    "radial_library": radial_library,
    "branching_archive": branching_archive,
}


def mesh_generator(generator):
    def generate():
        return generator().mesh()

    return generate


ENVIRONMENT_FORMS = {
    name: mesh_generator(generator)
    for name,generator in ENVIRONMENTS.items()
}
