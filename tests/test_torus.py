import unittest

from morphogenesis.geometry.torus import generate_torus


class TestTorus(unittest.TestCase):

    def test_vertex_count(self):
        vertices, _ = generate_torus()
        self.assertEqual(len(vertices), 128 * 32)

    def test_face_count(self):
        _, faces = generate_torus()
        self.assertEqual(len(faces), 128 * 32)

    def test_euler_characteristic(self):
        vertices, faces = generate_torus()

        edges = {
            tuple(sorted((face[i], face[(i + 1) % len(face)])))
            for face in faces
            for i in range(len(face))
        }

        chi = len(vertices) - len(edges) + len(faces)
        self.assertEqual(chi, 0)

    def test_closed_manifold_edges(self):
        from collections import Counter

        _, faces = generate_torus()

        edges = Counter(
            tuple(sorted((face[i], face[(i + 1) % len(face)])))
            for face in faces
            for i in range(len(face))
        )

        self.assertTrue(all(count == 2 for count in edges.values()))


if __name__ == "__main__":
    unittest.main()
