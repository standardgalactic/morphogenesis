from math import isclose
from morphogenesis.differential.vector import distance


def triangulate(vertices, faces, tolerance=1e-10):
    triangles = []

    for face in faces:
        n = len(face)

        if n < 3:
            raise ValueError("Invalid polygon")

        if n == 3:
            triangles.append(tuple(face))

        elif n == 4:
            a, b, c, d = face

            ac = distance(vertices[a], vertices[c])
            bd = distance(vertices[b], vertices[d])

            if isclose(
                ac,
                bd,
                rel_tol=tolerance,
                abs_tol=0.0,
            ):
                use_ac = (
                    tuple(sorted((a, c)))
                    < tuple(sorted((b, d)))
                )
            else:
                use_ac = ac < bd

            if use_ac:
                triangles.extend([
                    (a, b, c),
                    (a, c, d),
                ])
            else:
                triangles.extend([
                    (a, b, d),
                    (b, c, d),
                ])

        else:
            for i in range(1, n - 1):
                triangles.append((
                    face[0],
                    face[i],
                    face[i + 1],
                ))

    return triangles
