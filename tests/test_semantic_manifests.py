import json
import unittest

from morphogenesis.spatial.semantic_entities import (
    SemanticEntity,
    SemanticRelation,
    SemanticError,
    stable_identifier,
)

from morphogenesis.spatial.semantic_registry import (
    SemanticRegistry,
)

from morphogenesis.spatial.semantic_bindings import (
    SpatialBinding,
    SpatialBindings,
)

from morphogenesis.spatial.semantic_manifest import (
    SemanticManifest,
)

from morphogenesis.spatial.semantic_analysis import (
    search_entities,
    analyze_semantic_coverage,
)

from morphogenesis.spatial.semantic_navigation import (
    navigate_to_entity,
)

from morphogenesis.spatial.semantic_catalogue import (
    mathematical_semantic_library,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)


class SemanticManifestTests(unittest.TestCase):

    def setUp(self):
        (
            self.manifest,
            self.realization,
            self.identifiers,
        ) = mathematical_semantic_library()

        self.registry = self.manifest.registry
        self.bindings = self.manifest.bindings

    def test_stable_identifier(self):
        self.assertEqual(
            stable_identifier("corpus", "document"),
            stable_identifier("corpus", "document"),
        )

    def test_distinct_identifiers(self):
        self.assertNotEqual(
            stable_identifier("corpus", "document_a"),
            stable_identifier("corpus", "document_b"),
        )

    def test_title_independent_identity(self):
        first = SemanticEntity.from_source(
            "corpus", "key", "Old title", "document"
        )

        second = SemanticEntity.from_source(
            "corpus", "key", "New title", "document"
        )

        self.assertEqual(
            first.identifier,
            second.identifier,
        )

    def test_namespace_separation(self):
        self.assertNotEqual(
            stable_identifier("first", "document"),
            stable_identifier("second", "document"),
        )

    def test_registry_size(self):
        self.assertEqual(
            len(self.registry.entities), 9
        )

        self.assertEqual(
            len(self.registry.relations), 9
        )

    def test_duplicate_entity(self):
        entity = self.registry.get(
            self.identifiers["geometry"]
        )

        with self.assertRaises(SemanticError):
            self.registry.add(entity)

    def test_unknown_relation_endpoint(self):
        with self.assertRaises(SemanticError):
            self.registry.add_relation(
                SemanticRelation(
                    self.identifiers["geometry"],
                    "missing",
                    "related_to",
                )
            )

    def test_duplicate_relation(self):
        relation = self.registry.relations[0]

        with self.assertRaises(SemanticError):
            self.registry.add_relation(relation)

    def test_category_index(self):
        entities = self.registry.by_category(
            "mathematics"
        )

        self.assertEqual(len(entities), 5)

    def test_kind_index(self):
        entities = self.registry.by_kind("document")

        self.assertEqual(len(entities), 6)

    def test_semantic_relationships(self):
        related = self.registry.related(
            self.identifiers["mathematics"],
            relationship="contains",
            direction="outgoing",
        )

        self.assertEqual(len(related), 3)

    def test_binding_count(self):
        self.assertEqual(
            len(self.bindings.bindings), 11
        )

    def test_multiple_locations(self):
        locations = self.bindings.locations(
            self.identifiers["geometry"]
        )

        self.assertEqual(
            {location.room for location in locations},
            {"mathematics", "computation"},
        )

    def test_room_contents(self):
        contents = self.bindings.room_contents(
            "mathematics"
        )

        self.assertEqual(len(contents), 4)

    def test_furnishing_contents(self):
        contents = self.bindings.furnishing_contents(
            "mathematics",
            "collection_shelf",
        )

        self.assertEqual(len(contents), 3)

    def test_unknown_room(self):
        with self.assertRaises(SemanticError):
            self.bindings.add(SpatialBinding(
                self.identifiers["geometry"],
                "missing_room",
            ))

    def test_unknown_furnishing(self):
        with self.assertRaises(SemanticError):
            self.bindings.add(SpatialBinding(
                self.identifiers["geometry"],
                "mathematics",
                "missing_furnishing",
            ))

    def test_duplicate_binding(self):
        binding = self.bindings.bindings[0]

        with self.assertRaises(SemanticError):
            self.bindings.add(binding)

    def test_semantic_coverage(self):
        report = analyze_semantic_coverage(
            self.manifest
        )

        self.assertEqual(
            report["represented_entities"], 8
        )

        self.assertAlmostEqual(
            report["coverage_ratio"], 8 / 9
        )

        self.assertEqual(
            report["unrepresented_entities"],
            [self.identifiers["unassigned"]],
        )

    def test_lexical_search(self):
        results = search_entities(
            self.registry,
            "geometry",
        )

        self.assertTrue(results)

        self.assertGreaterEqual(
            results[0]["score"], 3
        )

    def test_filtered_search(self):
        results = search_entities(
            self.registry,
            "geometry",
            kind="document",
            category="mathematics",
        )

        self.assertEqual(len(results), 2)

    def test_json_round_trip(self):
        restored = SemanticManifest.from_json(
            self.manifest.to_json()
        )

        self.assertEqual(
            restored.to_json(),
            self.manifest.to_json(),
        )

    def test_deterministic_fingerprint(self):
        second, _, _ = mathematical_semantic_library()

        self.assertEqual(
            self.manifest.manifest()["fingerprint"],
            second.manifest()["fingerprint"],
        )

    def test_modified_manifest_rejected(self):
        data = json.loads(self.manifest.to_json())

        data["registry"]["entities"][0]["title"] = (
            "Modified title"
        )

        with self.assertRaises(SemanticError):
            SemanticManifest.from_manifest(data)

    def test_unsupported_schema(self):
        data = self.manifest.manifest()
        data["schema_version"] = 999

        with self.assertRaises(SemanticError):
            SemanticManifest.from_manifest(data)

    def test_entity_budget(self):
        registry = SemanticRegistry(max_entities=1)

        registry.add(SemanticEntity(
            "first", "First", "document"
        ))

        with self.assertRaises(SemanticError):
            registry.add(SemanticEntity(
                "second", "Second", "document"
            ))

    def test_binding_budget(self):
        bindings = SpatialBindings(
            self.registry,
            ("room",),
            max_bindings=1,
        )

        bindings.add(SpatialBinding(
            self.identifiers["geometry"], "room"
        ))

        with self.assertRaises(SemanticError):
            bindings.add(SpatialBinding(
                self.identifiers["curvature"], "room"
            ))

    def test_semantic_navigation(self):
        navigation = build_navigation_graph(
            self.realization.assembly,
            AGENT_PROFILES["pedestrian"],
        )

        result = navigate_to_entity(
            self.manifest,
            navigation,
            "entrance",
            self.identifiers["curvature"],
        )

        self.assertEqual(
            result["destination"],
            "mathematics",
        )

        self.assertEqual(
            result["path"]["connections"], 1
        )

    def test_nearest_representation(self):
        navigation = build_navigation_graph(
            self.realization.assembly,
            AGENT_PROFILES["pedestrian"],
        )

        result = navigate_to_entity(
            self.manifest,
            navigation,
            "computation",
            self.identifiers["geometry"],
        )

        self.assertEqual(
            result["destination"], "computation"
        )

        self.assertEqual(
            result["path"]["distance"], 0.0
        )

    def test_inaccessible_semantic_entity(self):
        navigation = build_navigation_graph(
            self.realization.assembly,
            AGENT_PROFILES["wide_occupant"],
        )

        result = navigate_to_entity(
            self.manifest,
            navigation,
            "entrance",
            self.identifiers["curvature"],
        )

        self.assertIsNone(result)

    def test_unrepresented_entity(self):
        navigation = build_navigation_graph(
            self.realization.assembly,
            AGENT_PROFILES["pedestrian"],
        )

        result = navigate_to_entity(
            self.manifest,
            navigation,
            "entrance",
            self.identifiers["unassigned"],
        )

        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
