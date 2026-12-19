from math import isfinite


def generate_surface(
    mapping,
    u_range,
    v_range,
    u_segments=128,
    v_segments=64,
    periodic_u=False,
    periodic_v=False,
):
    if min(u_segments, v_segments) < 3:
        raise ValueError("At least three segments required")

    u_min, u_max = u_range
    v_min, v_max = v_range

    nu = u_segments + int(not periodic_u)
    nv = v_segments + int(not periodic_v)

    vertices = []
    faces = []

    for i in range(nu):
        u = u_min + (u_max - u_min) * i / u_segments

        for j in range(nv):
            v = v_min + (v_max - v_min) * j / v_segments

            point = tuple(mapping(u, v))

            if len(point) != 3 or not all(map(isfinite, point)):
                raise ValueError(f"Invalid point at ({u}, {v})")

            vertices.append(point)

    def index(i, j):
        return (i % nu) * nv + (j % nv)

    for i in range(u_segments):
        for j in range(v_segments):
            faces.append((
                index(i, j),
                index(i + 1, j),
                index(i + 1, j + 1),
                index(i, j + 1),
            ))

    return vertices, faces
