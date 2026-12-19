import json
import tempfile
import unittest

from pathlib import Path

from morphogenesis.corpus.records import (
    CorpusRecord,
    CorpusError,
)

from morphogenesis.corpus.index import (
    CorpusIndex,
    read_corpus,
)

from morphogenesis.corpus.allocation import (
    AllocationPolicy,
    predict_allocation,
    allocate_corpus,
)

from morphogenesis.corpus.compiler import (
    compile_corpus,
)

from morphogenesis.corpus.realization import (
    realize_corpus,
)

from morphogenesis.spatial.analysis import (
    analyze_graph,
)

from morphogenesis.spatial.semantic_manifest import (
    SemanticManifest,
)

from morphogenesis.spatial.semantic_analysis import (
    analyze_semantic_coverage,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)


def sample(count=10):
    return CorpusIndex(
        CorpusRecord(
            key=f"document_{i:04d}",
            title=f"Document {i}",
            collection="Mathematics",
        )
        for i in range(count)
    )


class CorpusIntegrationTests(unittest.TestCase):

    def test_record_normalization(self):
        record = CorpusRecord(
            "a", "Title", "Collection",
            tags=("geometry", "algebra", "geometry"),
        )

        self.assertEqual(
            record.tags,
            ("algebra", "geometry"),
        )

    def test_duplicate_keys(self):
        record = CorpusRecord(
            "a", "Title", "Collection"
        )

        with self.assertRaises(CorpusError):
            CorpusIndex([record, record])

    def test_unresolved_reference(self):
        record = CorpusRecord(
            "a", "Title", "Collection",
            references=("missing",),
        )

        with self.assertRaises(CorpusError):
            CorpusIndex([record])

    def test_partial_corpus(self):
        index = CorpusIndex(
            [CorpusRecord(
                "a", "Title", "Collection",
                references=("missing",),
            )],
            strict_references=False,
        )

        self.assertEqual(
            index.unresolved_references,
            (("a", "missing"),),
        )

    def test_record_budget(self):
        with self.assertRaises(CorpusError):
            CorpusIndex(
                sample(3).records,
                max_records=2,
            )

    def test_json_import(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.json"

            path.write_text(json.dumps([
                {
                    "key": "a",
                    "title": "Title",
                    "collection": "Geometry",
                }
            ]))

            index = read_corpus(path)

            self.assertEqual(len(index.records), 1)

    def test_tsv_import(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.tsv"

            path.write_text(
                "key\ttitle\tcollection\ttags\n"
                "a\tTitle\tGeometry\tmetric;distance\n"
            )

            index = read_corpus(path)

            self.assertEqual(
                index.records[0].tags,
                ("distance", "metric"),
            )

    def test_file_budget(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "index.json"

            path.write_text("[]")

            with self.assertRaises(CorpusError):
                read_corpus(path, max_bytes=1)

    def test_prediction(self):
        policy = AllocationPolicy(
            documents_per_room=4,
            documents_per_shelf=2,
        )

        prediction = predict_allocation(
            sample(), policy
        )

        self.assertEqual(prediction["rooms"], 4)
        self.assertEqual(prediction["shelves"], 5)

    def test_room_budget(self):
        policy = AllocationPolicy(
            documents_per_room=1,
            max_rooms=5,
        )

        with self.assertRaises(CorpusError):
            allocate_corpus(sample(), policy)

    def test_shelf_budget(self):
        policy = AllocationPolicy(
            documents_per_shelf=1,
            max_shelves=5,
        )

        with self.assertRaises(CorpusError):
            allocate_corpus(sample(), policy)

    def test_document_conservation(self):
        allocations = allocate_corpus(
            sample(),
            AllocationPolicy(
                documents_per_room=4,
                documents_per_shelf=2,
            ),
        )

        keys = [
            key
            for room in allocations
            for _, shelf in room.shelves
            for key in shelf
        ]

        self.assertEqual(len(keys), 10)
        self.assertEqual(len(set(keys)), 10)

    def test_graph_topology(self):
        compiled = compile_corpus(
            sample(20),
            policy=AllocationPolicy(
                documents_per_room=2,
            ),
        )

        analysis = analyze_graph(compiled.graph)

        self.assertTrue(analysis["tree"])

        self.assertLessEqual(
            analysis["maximum_degree"], 3
        )

    def test_semantic_coverage(self):
        compiled = compile_corpus(sample())

        coverage = analyze_semantic_coverage(
            compiled.semantics
        )

        self.assertEqual(coverage["entities"], 11)
        self.assertEqual(coverage["coverage_ratio"], 1)

    def test_stable_document_identity(self):
        first = compile_corpus(
            sample(),
            policy=AllocationPolicy(
                documents_per_room=2,
            ),
        )

        second = compile_corpus(
            sample(),
            policy=AllocationPolicy(
                documents_per_room=5,
            ),
        )

        self.assertEqual(
            first.document_identifiers,
            second.document_identifiers,
        )

    def test_source_preservation(self):
        index = CorpusIndex([
            CorpusRecord(
                "a", "Title", "Geometry",
                source="https://example.org/a.pdf",
            )
        ])

        compiled = compile_corpus(index)

        entity = compiled.semantics.registry.get(
            compiled.document_identifiers["a"]
        )

        self.assertEqual(
            entity.source,
            "https://example.org/a.pdf",
        )

    def test_reference_preservation(self):
        index = CorpusIndex([
            CorpusRecord(
                "a", "First", "Geometry",
                references=("b",),
            ),
            CorpusRecord(
                "b", "Second", "Geometry",
            ),
        ])

        compiled = compile_corpus(index)

        related = compiled.semantics.registry.related(
            compiled.document_identifiers["a"],
            relationship="references",
            direction="outgoing",
        )

        self.assertEqual(
            related,
            (compiled.document_identifiers["b"],),
        )

    def test_manifest_round_trip(self):
        compiled = compile_corpus(sample())

        serialized = compiled.semantics.to_json()

        restored = SemanticManifest.from_json(
            serialized
        )

        self.assertEqual(
            restored.to_json(),
            serialized,
        )

    def test_deterministic_compilation(self):
        first = compile_corpus(sample())

        second = compile_corpus(CorpusIndex(
            reversed(sample().records)
        ))

        self.assertEqual(
            first.manifest(),
            second.manifest(),
        )

    def test_empty_corpus(self):
        compiled = compile_corpus(CorpusIndex([]))

        self.assertEqual(
            len(compiled.graph.nodes), 1
        )

    def test_physical_realization(self):
        compiled = compile_corpus(sample(4))

        realized = realize_corpus(
            compiled,
            agent=AGENT_PROFILES["pedestrian"],
        )

        self.assertEqual(
            len(realized.furnished_rooms), 1
        )

        vertices, faces = realized.mesh()

        self.assertTrue(vertices)
        self.assertTrue(faces)

    def test_physical_binding_integrity(self):
        compiled = compile_corpus(sample(4))
        realized = realize_corpus(compiled)

        for binding in compiled.semantics.bindings.bindings:
            if binding.furnishing is None:
                continue

            room = realized.furnished_rooms[
                binding.room
            ]

            self.assertIn(
                binding.furnishing,
                {item.name for item in room.furnishings},
            )

    def test_physical_room_budget(self):
        compiled = compile_corpus(sample())

        with self.assertRaises(CorpusError):
            realize_corpus(
                compiled,
                max_rooms=1,
            )


if __name__ == "__main__":
    unittest.main()
