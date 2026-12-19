import unittest
from collections import Counter

from morphogenesis.architecture.furnishings import make_furnishing
from morphogenesis.architecture.bookshelves import articulate_bookshelf
from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene


class TestBookshelves(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.item = make_furnishing("bookshelf", "test_shelf")
        cls.ids = [f"document_{i:03d}" for i in range(64)]
        cls.shelf = articulate_bookshelf(cls.item, cls.ids)

        compiled = compile_corpus(
            read_corpus("examples/corpus/research.json"),
            namespace="flyxion",
        )
        realized = realize_corpus(compiled)
        cls.detail = build_scene(realized)
        cls.proxy = build_scene(realized, detailed=False)

    def test_empty_shelf(self):
        shelf = articulate_bookshelf(self.item)
        self.assertEqual(len(shelf.parts), 1)
        self.assertEqual(shelf.books, ())

    def test_identity(self):
        self.assertEqual(
            {book.entity for book in self.shelf.books},
            set(self.ids),
        )

        counts = Counter(
            part.entity for part in self.shelf.parts
            if part.entity is not None
        )

        self.assertEqual(counts, dict.fromkeys(self.ids, 2))

    def test_containment(self):
        b = self.item.bounds

        for part in self.shelf.parts:
            for x, y, z in part.vertices:
                for value, lo, hi in (
                    (x, b.xmin, b.xmax),
                    (y, b.ymin, b.ymax),
                    (z, b.zmin, b.zmax),
                ):
                    self.assertGreaterEqual(value, lo - 1e-8)
                    self.assertLessEqual(value, hi + 1e-8)

    def test_closed_parts(self):
        for part in self.shelf.parts:
            edges = Counter()

            for face in part.faces:
                for a, b in zip(face, face[1:] + face[:1]):
                    edges[tuple(sorted((a, b)))] += 1

            self.assertTrue(all(n == 2 for n in edges.values()))

    def test_book_separation(self):
        boxes = [book.bounds for book in self.shelf.books]

        for i, a in enumerate(boxes):
            for b in boxes[i + 1:]:
                overlap = (
                    min(a.xmax, b.xmax) - max(a.xmin, b.xmin),
                    min(a.ymax, b.ymax) - max(a.ymin, b.ymin),
                    min(a.zmax, b.zmax) - max(a.zmin, b.zmin),
                )

                self.assertFalse(all(v > 1e-8 for v in overlap))

    def test_determinism(self):
        self.assertEqual(
            self.shelf,
            articulate_bookshelf(self.item, reversed(self.ids)),
        )

    def test_capacity(self):
        with self.assertRaises(ValueError):
            articulate_bookshelf(self.item, self.ids + ["excess"])

        with self.assertRaises(ValueError):
            articulate_bookshelf(self.item, ["duplicate", "duplicate"])

    def test_facing(self):
        north = make_furnishing("bookshelf", "north", y=3)
        south = make_furnishing("bookshelf", "south", y=-3)

        self.assertEqual(articulate_bookshelf(north).facing, -1)
        self.assertEqual(articulate_bookshelf(south).facing, 1)

    def test_collision_invariance(self):
        for field in (
            "collision",
            "navigation",
            "semantic_fingerprint",
        ):
            self.assertEqual(self.detail[field], self.proxy[field])

    def test_scene_correspondence(self):
        self.assertEqual(
            {(b["identifier"], b["room"], b["furnishing"])
             for b in self.detail["books"]},
            {(d["identifier"], d["room"], d["furnishing"])
             for d in self.detail["documents"]},
        )

        self.assertGreater(
            self.detail["statistics"]["triangles"],
            self.proxy["statistics"]["triangles"],
        )


if __name__ == "__main__":
    unittest.main()
