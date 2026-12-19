import unittest

from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.viewer.scene import build_scene


class TestMetricWayfinding(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.compiled = compile_corpus(
            read_corpus("examples/corpus/cartography.json"), lexical_order=True
        )
        cls.agent = AGENT_PROFILES["pedestrian"]

    def test_semantic_portal_markers(self):
        realized = realize_corpus(
            self.compiled, agent=self.agent, semantic_connections=True
        )
        scene = build_scene(realized)
        pairs = {frozenset(link["rooms"]) for link in realized.connectivity["accepted"]}
        self.assertTrue(pairs)
        portals = scene["wayfinding"]["portals"]
        signs = {sign["id"]: sign for sign in scene["wayfinding"]["signs"]}
        self.assertEqual(sum(p.get("semantic", False) for p in portals), 2*len(pairs))
        for portal in portals:
            expected = frozenset((portal["room"], portal["destination"])) in pairs
            self.assertEqual(portal.get("semantic", False), expected)
            self.assertEqual(signs[portal["sign"]].get("semantic", False), expected)
        for edge in scene["navigation"]["edges"]:
            self.assertGreater(edge["distance"], 0)

    def test_original_portals_unchanged(self):
        realized = realize_corpus(self.compiled, agent=self.agent)
        scene = build_scene(realized)
        self.assertFalse(any(p.get("semantic") for p in scene["wayfinding"]["portals"]))
        self.assertFalse(any(s.get("semantic") for s in scene["wayfinding"]["signs"]))


if __name__ == "__main__":
    unittest.main()
