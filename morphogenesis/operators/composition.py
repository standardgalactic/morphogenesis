def concatenate(meshes):
    vertices = []
    faces = []

    for local_vertices, local_faces in meshes:
        offset = len(vertices)

        vertices.extend(
            tuple(vertex) for vertex in local_vertices
        )

        faces.extend(
            tuple(index + offset for index in face)
            for face in local_faces
        )

    return vertices, faces


def repeat(mesh, offsets):
    from .transforms import translate

    vertices, faces = mesh

    return concatenate(
        (translate(vertices, offset), faces)
        for offset in offsets
    )
