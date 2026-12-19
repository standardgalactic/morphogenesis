from morphogenesis.architecture.primitives import block

from morphogenesis.operators.transforms import translate

from morphogenesis.operators.composition import concatenate


def wall_cells(width, height, portals=()):
    portals = tuple(portals)

    xs = {-width/2, width/2}
    zs = {0.0, height}

    for portal in portals:
        xs.update((
            portal.offset-portal.width/2,
            portal.offset+portal.width/2,
        ))

        zs.update((
            portal.sill,
            portal.sill+portal.height,
        ))

    xs = sorted(xs)
    zs = sorted(zs)

    cells = []

    for left, right in zip(xs, xs[1:]):
        for bottom, top in zip(zs, zs[1:]):
            x = (left+right)/2
            z = (bottom+top)/2

            opening = any(
                abs(x-p.offset) < p.width/2
                and p.sill < z < p.sill+p.height
                for p in portals
            )

            if not opening:
                cells.append((
                    left,
                    right,
                    bottom,
                    top,
                ))

    return cells


def wall_mesh(
    width,
    height,
    thickness,
    portals=(),
):
    meshes = []

    for left,right,bottom,top in wall_cells(
        width,
        height,
        portals,
    ):
        vertices,faces = block(
            right-left,
            thickness,
            top-bottom,
        )

        vertices = translate(
            vertices,
            (
                (left+right)/2,
                0,
                bottom,
            ),
        )

        meshes.append((vertices,faces))

    return concatenate(meshes)
