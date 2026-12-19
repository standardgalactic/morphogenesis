import unittest

from morphogenesis.spatial.grammar import (
    GrammarError,
    SpatialGrammar,
    Rule,
    Production,
    RoomTemplate,
    Attachment,
)

from morphogenesis.spatial.grammar_prediction import (
    predict_expansion,
)

from morphogenesis.spatial.grammar_expansion import (
    expand_grammar,
)

from morphogenesis.spatial.grammar_catalogue import (
    recursive_sequence,
    recursive_hierarchy,
    semantic_library,
)

from morphogenesis.spatial.analysis import analyze_graph

from morphogenesis.spatial.realization import realize_tree

from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
)

from morphogenesis.topology.surface_components import (
    analyze_surface_components,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)

from morphogenesis.spatial.navigation_paths import (
    reachable_rooms,
)


class SpatialGrammarTests(unittest.TestCase):

    def test_zero_depth(self):
        result = expand_grammar(
            recursive_hierarchy(2), 0
        )

        self.assertEqual(len(result.graph.nodes), 1)
        self.assertEqual(len(result.graph.edges), 0)

    def test_sequence_prediction(self):
        prediction = predict_expansion(
            recursive_sequence(), 8
        )

        self.assertEqual(prediction["nodes"], 9)
        self.assertEqual(prediction["edges"], 8)

    def test_binary_prediction(self):
        prediction = predict_expansion(
            recursive_hierarchy(2), 5
        )

        self.assertEqual(prediction["nodes"], 63)

    def test_ternary_prediction(self):
        prediction = predict_expansion(
            recursive_hierarchy(3), 4
        )

        self.assertEqual(prediction["nodes"], 121)

    def test_semantic_library_size(self):
        result = expand_grammar(
            semantic_library(), 3
        )

        self.assertEqual(len(result.graph.nodes), 22)
        self.assertEqual(len(result.graph.edges), 21)

    def test_prediction_matches_expansion(self):
        grammar = recursive_hierarchy(2)

        for depth in range(6):
            result = expand_grammar(grammar, depth)

            self.assertEqual(
                result.prediction["nodes"],
                len(result.graph.nodes),
            )

    def test_expansion_is_tree(self):
        result = expand_grammar(
            recursive_hierarchy(3), 4
        )

        report = analyze_graph(result.graph)

        self.assertTrue(report["tree"])
        self.assertEqual(report["cycle_rank"], 0)

    def test_hierarchical_names(self):
        result = expand_grammar(
            recursive_hierarchy(2), 2
        )

        name = "entrance/branch_001/branch_002"

        self.assertIn(name, result.graph.nodes)

        self.assertEqual(
            result.provenance[name]["parent"],
            "entrance/branch_001",
        )

    def test_semantic_inheritance(self):
        result = expand_grammar(
            semantic_library(), 3
        )

        name = (
            "entrance/mathematics/geometry/"
            "collection_001"
        )

        self.assertEqual(
            result.graph.nodes[name].category,
            "mathematics",
        )

        self.assertEqual(
            result.provenance[name]["category"],
            "mathematics",
        )

    def test_category_override(self):
        result = expand_grammar(
            semantic_library(), 3
        )

        name = "entrance/physics/mechanics"

        self.assertEqual(
            result.graph.nodes[name].category,
            "physics",
        )

    def test_truncation_record(self):
        result = expand_grammar(
            recursive_sequence(), 1
        )

        self.assertTrue(
            result.provenance["entrance/next"][
                "truncated"
            ]
        )

        self.assertFalse(
            result.provenance["entrance"]["truncated"]
        )

    def test_attachment_parameters(self):
        grammar = SpatialGrammar(
            rules=(
                Rule(
                    "root",
                    children=(
                        Production(
                            "child",
                            "leaf",
                            attachment=Attachment(
                                length=7.0,
                                width=1.5,
                                relationship="sequence",
                            ),
                        ),
                    ),
                ),
                Rule("leaf"),
            ),
            root="root",
        )

        result = expand_grammar(grammar, 1)
        edge = result.graph.edges[0]

        self.assertEqual(edge.length, 7.0)
        self.assertEqual(edge.width, 1.5)
        self.assertEqual(edge.relationship, "sequence")

    def test_node_budget(self):
        with self.assertRaises(GrammarError):
            expand_grammar(
                recursive_hierarchy(3),
                10,
                max_nodes=100,
            )

    def test_depth_budget(self):
        with self.assertRaises(GrammarError):
            predict_expansion(
                recursive_sequence(),
                100,
                max_depth=32,
            )

    def test_large_multiplicity_rejected_early(self):
        with self.assertRaises(GrammarError):
            expand_grammar(
                recursive_hierarchy(1000000),
                1,
                max_nodes=512,
            )

    def test_undefined_symbol(self):
        with self.assertRaises(GrammarError):
            SpatialGrammar(
                rules=(
                    Rule(
                        "root",
                        children=(
                            Production("child", "missing"),
                        ),
                    ),
                ),
                root="root",
            )

    def test_duplicate_rule(self):
        with self.assertRaises(GrammarError):
            SpatialGrammar(
                rules=(Rule("root"), Rule("root")),
                root="root",
            )

    def test_duplicate_production_label(self):
        with self.assertRaises(GrammarError):
            Rule(
                "root",
                children=(
                    Production("child", "root"),
                    Production("child", "root"),
                ),
            )

    def test_generated_label_collision(self):
        grammar = SpatialGrammar(
            rules=(
                Rule(
                    "root",
                    children=(
                        Production("child", "leaf", count=2),
                        Production("child_001", "leaf"),
                    ),
                ),
                Rule("leaf"),
            ),
            root="root",
        )

        with self.assertRaises(GrammarError):
            expand_grammar(grammar, 1)

    def test_invalid_template(self):
        with self.assertRaises(GrammarError):
            RoomTemplate(width=-1)

    def test_deterministic_expansion(self):
        grammar = semantic_library()

        first = expand_grammar(grammar, 3)
        second = expand_grammar(grammar, 3)

        self.assertEqual(
            first.manifest(),
            second.manifest(),
        )

    def test_realization_compatibility(self):
        expansion = expand_grammar(
            recursive_sequence(), 4
        )

        realization = realize_tree(
            expansion.graph,
            expansion.root,
        )

        self.assertEqual(
            len(realization.assembly.rooms), 5
        )

        self.assertEqual(
            len(realization.assembly.corridors), 4
        )

    def test_consolidation_compatibility(self):
        expansion = expand_grammar(
            recursive_sequence(), 4
        )

        realization = realize_tree(
            expansion.graph,
            expansion.root,
        )

        consolidated = consolidate_assembly(
            realization.assembly
        )

        components = analyze_surface_components(
            *consolidated.mesh()
        )

        self.assertEqual(
            [component["genus"] for component in components],
            [0, 0],
        )

    def test_navigation_compatibility(self):
        expansion = expand_grammar(
            recursive_sequence(), 4
        )

        realization = realize_tree(
            expansion.graph,
            expansion.root,
        )

        navigation = build_navigation_graph(
            realization.assembly,
            AGENT_PROFILES["pedestrian"],
        )

        self.assertEqual(
            len(reachable_rooms(
                navigation, expansion.root
            )),
            5,
        )


if __name__ == "__main__":
    unittest.main()
