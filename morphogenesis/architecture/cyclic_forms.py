"""Architectural environments containing circulation cycles."""

from .entities import Room, Portal
from .cyclic_assembly import CyclicAssembly


def chamber(name, walls):
    return Room(
        name=name,
        width=6.0,
        depth=6.0,
        height=3.0,
        thickness=0.2,
        portals=tuple(
            Portal(name=wall, wall=wall)
            for wall in walls
        ),
    )


def rectangular_gallery():
    assembly = CyclicAssembly()

    assembly.add(
        chamber("entrance", ("north", "east"))
    )

    assembly.connect_corridor(
        "entrance",
        "north",
        chamber("northwest", ("south", "east")),
        "south",
        length=4.0,
    )

    assembly.connect_corridor(
        "northwest",
        "east",
        chamber("northeast", ("west", "south")),
        "west",
        length=4.0,
    )

    assembly.connect_corridor(
        "northeast",
        "south",
        chamber("southeast", ("north", "west")),
        "north",
        length=4.0,
    )

    assembly.close_corridor(
        "southeast",
        "west",
        "entrance",
        "east",
        expected_length=4.0,
        name="gallery_closure",
    )

    return assembly


def double_gallery():
    assembly = CyclicAssembly()

    assembly.add(
        chamber("southwest", ("north", "east"))
    )

    assembly.connect_corridor(
        "southwest",
        "north",
        chamber("northwest", ("south", "east")),
        "south",
        length=4.0,
    )

    assembly.connect_corridor(
        "northwest",
        "east",
        chamber("northcenter", ("west", "south", "east")),
        "west",
        length=4.0,
    )

    assembly.connect_corridor(
        "northcenter",
        "south",
        chamber("southcenter", ("north", "west", "east")),
        "north",
        length=4.0,
    )

    assembly.close_corridor(
        "southcenter",
        "west",
        "southwest",
        "east",
        expected_length=4.0,
        name="western_closure",
    )

    assembly.connect_corridor(
        "northcenter",
        "east",
        chamber("northeast", ("west", "south")),
        "west",
        length=4.0,
    )

    assembly.connect_corridor(
        "northeast",
        "south",
        chamber("southeast", ("north", "west")),
        "north",
        length=4.0,
    )

    assembly.close_corridor(
        "southeast",
        "west",
        "southcenter",
        "east",
        expected_length=4.0,
        name="eastern_closure",
    )

    return assembly


CYCLIC_ENVIRONMENTS = {
    "rectangular_gallery": rectangular_gallery,
    "double_gallery": double_gallery,
}


def mesh_generator(generator):
    def generate():
        return generator().mesh()
    return generate


CYCLIC_FORMS = {
    name: mesh_generator(generator)
    for name, generator in CYCLIC_ENVIRONMENTS.items()
}
