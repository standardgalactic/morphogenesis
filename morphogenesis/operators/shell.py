from morphogenesis.geometry.frames import (
    parallel_transport_frames,
)

from morphogenesis.geometry.profiles import signed_area

from morphogenesis.operators.offset import inset_convex

from morphogenesis.differential.vector import (
    add,
    scale,
)


def shell_sweep(
    profile,
    path,
    thickness=0.2,
    capped=True,
    frame_generator=parallel_transport_frames,
):
    profile = list(profile)
    path = [tuple(p) for p in path]

    if len(path) < 2:
        raise ValueError("Invalid path")

    if signed_area(profile) < 0:
        profile.reverse()

    interior = inset_convex(
        profile,
        thickness,
    )

    frames = frame_generator(path)

    n = len(profile)
    m = len(path)

    vertices = []
    faces = []

    def index(layer, ring, point):
        return layer*m*n + ring*n + point%n

    for section in (profile, interior):
        for center, frame in zip(path, frames):
            tangent, normal, binormal = frame

            for x, y in section:
                offset = add(
                    scale(normal, x),
                    scale(binormal, y),
                )

                vertices.append(
                    add(center, offset)
                )

    for i in range(m-1):
        for j in range(n):
            k = (j+1)%n

            faces.append((
                index(0,i,j),
                index(0,i,k),
                index(0,i+1,k),
                index(0,i+1,j),
            ))

            faces.append((
                index(1,i+1,j),
                index(1,i+1,k),
                index(1,i,k),
                index(1,i,j),
            ))

    if capped:
        for j in range(n):
            k = (j+1)%n

            faces.append((
                index(0,0,k),
                index(0,0,j),
                index(1,0,j),
                index(1,0,k),
            ))

            faces.append((
                index(0,m-1,j),
                index(0,m-1,k),
                index(1,m-1,k),
                index(1,m-1,j),
            ))

    return vertices, faces
