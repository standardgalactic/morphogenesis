from morphogenesis.architecture.entities import (
    Room,
    Portal,
    WALLS,
)

from morphogenesis.architecture.primitives import block

from morphogenesis.architecture.walls import wall_mesh

from morphogenesis.operators.transforms import translate

from morphogenesis.operators.composition import concatenate


def realize_room(
    room,
    floor=True,
    ceiling=True,
):
    w = room.width
    d = room.depth
    h = room.height
    t = room.thickness

    meshes = []

    for wall in WALLS:
        portals = [
            p for p in room.portals
            if p.wall == wall
        ]

        span = room.wall_span(wall)

        vertices,faces = wall_mesh(
            span,
            h,
            t,
            portals,
        )

        if wall == "north":
            vertices = [
                (x,y+d/2+t/2,z)
                for x,y,z in vertices
            ]

        elif wall == "south":
            vertices = [
                (x,y-d/2-t/2,z)
                for x,y,z in vertices
            ]

        elif wall == "east":
            vertices = [
                (-y+w/2+t/2,x,z)
                for x,y,z in vertices
            ]

        elif wall == "west":
            vertices = [
                (-y-w/2-t/2,x,z)
                for x,y,z in vertices
            ]

        meshes.append((vertices,faces))

    # Corner columns fill the spaces between walls.
    for x in (-1,1):
        for y in (-1,1):
            vertices,faces = block(t,t,h)

            vertices = translate(
                vertices,
                (
                    x*(w/2+t/2),
                    y*(d/2+t/2),
                    0,
                ),
            )

            meshes.append((vertices,faces))

    if floor:
        vertices,faces = block(
            w+2*t,
            d+2*t,
            t,
        )

        meshes.append((
            translate(vertices,(0,0,-t)),
            faces,
        ))

    if ceiling:
        vertices,faces = block(
            w+2*t,
            d+2*t,
            t,
        )

        meshes.append((
            translate(vertices,(0,0,h)),
            faces,
        ))

    return concatenate(meshes)


def entrance_chamber():
    return realize_room(Room(
        name="entrance_chamber",
        width=6,
        depth=5,
        height=3.5,
        portals=(
            Portal("entrance","south"),
            Portal("exit","north"),
        ),
    ))


def library_chamber():
    return realize_room(Room(
        name="library_chamber",
        width=10,
        depth=8,
        height=4,
        portals=(
            Portal("entrance","south",width=2),
            Portal("west_exit","west"),
            Portal("east_exit","east"),
        ),
    ))


def junction_chamber():
    return realize_room(Room(
        name="junction_chamber",
        width=5,
        depth=5,
        portals=tuple(
            Portal(wall,wall)
            for wall in WALLS
        ),
    ))


def windowed_gallery():
    return realize_room(Room(
        name="windowed_gallery",
        width=12,
        depth=5,
        height=4,
        portals=(
            Portal("entrance","west"),
            Portal("exit","east"),
            Portal(
                "window_1",
                "north",
                offset=-3,
                width=2,
                height=1.8,
                sill=1,
            ),
            Portal(
                "window_2",
                "north",
                offset=3,
                width=2,
                height=1.8,
                sill=1,
            ),
        ),
    ))


ROOM_FORMS = {
    "entrance_chamber": entrance_chamber,
    "library_chamber": library_chamber,
    "junction_chamber": junction_chamber,
    "windowed_gallery": windowed_gallery,
}
