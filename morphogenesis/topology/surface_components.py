"""Component-wise analysis of disconnected surface boundaries."""

from collections import defaultdict
from math import fsum

from .analysis import analyze_topology


def signed_surface_volume(vertices, faces):
    """Calculate signed volume by oriented triangle decomposition."""

    def determinant(a, b, c):
        return (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            - a[1] * (b[0] * c[2] - b[2] * c[0])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )

    terms = []

    for face in faces:
        a = vertices[face[0]]

        for j in range(1, len(face) - 1):
            b = vertices[face[j]]
            c = vertices[face[j + 1]]

            terms.append(determinant(a, b, c) / 6)

    return fsum(terms)


def split_surface_components(vertices, faces):
    """Partition faces into vertex-connected components."""

    incident = defaultdict(list)

    for index, face in enumerate(faces):
        for vertex in face:
            incident[vertex].append(index)

    remaining = set(range(len(faces)))
    components = []

    while remaining:
        seed = min(remaining)
        stack = [seed]
        selected = []
        visited_vertices = set()

        while stack:
            index = stack.pop()

            if index not in remaining:
                continue

            remaining.remove(index)
            selected.append(index)

            for vertex in faces[index]:
                if vertex in visited_vertices:
                    continue

                visited_vertices.add(vertex)

                stack.extend(
                    neighbor
                    for neighbor in incident[vertex]
                    if neighbor in remaining
                )

        used = sorted(visited_vertices)

        mapping = {
            old: new
            for new, old in enumerate(used)
        }

        local_vertices = [
            vertices[index] for index in used
        ]

        local_faces = [
            tuple(mapping[index] for index in faces[f])
            for f in sorted(selected)
        ]

        components.append(
            (local_vertices, local_faces)
        )

    return components


def analyze_surface_components(vertices, faces):
    """Analyze topology and orientation of each surface component."""

    reports = []

    for local_vertices, local_faces in split_surface_components(
        vertices, faces
    ):
        topology = analyze_topology(
            local_vertices,
            local_faces,
        )

        volume = signed_surface_volume(
            local_vertices,
            local_faces,
        )

        reports.append({
            **topology,
            "signed_volume": volume,
            "orientation": (
                "positive" if volume > 0
                else "negative" if volume < 0
                else "degenerate"
            ),
        })

    reports.sort(
        key=lambda report: -abs(report["signed_volume"])
    )

    return reports
