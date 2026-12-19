from math import isfinite


def generate_quotient(
    mapping,
    u_range,
    v_range,
    nu=128,
    nv=64,
    u_seam="open",
    v_seam="open",
):
    modes = {"open", "periodic", "twisted"}

    if u_seam not in modes or v_seam not in modes:
        raise ValueError("Invalid seam identification")

    if min(nu, nv) < 3:
        raise ValueError("Insufficient subdivisions")

    if v_seam == "twisted":
        raise NotImplementedError("Twisted v-seam not supported")

    U = nu + int(u_seam == "open")
    V = nv + int(v_seam == "open")

    vertices = []
    faces = []

    for i in range(U):
        u = u_range[0] + (u_range[1] - u_range[0]) * i / nu

        for j in range(V):
            v = v_range[0] + (v_range[1] - v_range[0]) * j / nv

            point = tuple(mapping(u, v))

            if len(point) != 3 or not all(map(isfinite, point)):
                raise ValueError("Invalid mapped point")

            vertices.append(point)

    def index(i, j):
        if i == nu and u_seam != "open":
            i = 0

            if u_seam == "twisted":
                j = nv - j

        if v_seam == "periodic":
            j %= nv

        return i * V + j

    for i in range(nu):
        for j in range(nv):
            faces.append((
                index(i, j),
                index(i + 1, j),
                index(i + 1, j + 1),
                index(i, j + 1),
            ))

    return vertices, faces
