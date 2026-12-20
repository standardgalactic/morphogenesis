import unittest
from copy import deepcopy
from morphogenesis.geometry.variants import FAMILIES,sample_recipe,construct,recipe_id
from morphogenesis.topology.analysis import analyze_topology


class TestVariants(unittest.TestCase):
    def test_determinism(self):
        for family in FAMILIES:
            a=sample_recipe(family,42)
            self.assertEqual(a,sample_recipe(family,42))
            self.assertNotEqual(a,sample_recipe(family,43))
            self.assertEqual(construct(a),construct(a))
            self.assertEqual(recipe_id(a),recipe_id(deepcopy(a)))

    def test_topology(self):
        for family in FAMILIES:
            recipe=sample_recipe(family,42)
            asset=construct(recipe)
            report=analyze_topology(asset.vertices,asset.faces)
            self.assertTrue(report["closed"])
            self.assertTrue(report["orientable"])
            self.assertEqual(report["connected_components"],asset.components)
            self.assertEqual(len(asset.faces),len(asset.materials))

    def test_sampling_bounds(self):
        for family in FAMILIES:
            for seed in range(128):
                recipe=sample_recipe(family,seed)
                self.assertEqual(recipe["seed"],seed)
                if family=="vessel":
                    from morphogenesis.geometry.vessels import Vessel
                    Vessel(**recipe["parameters"])
                elif family=="lantern":
                    from morphogenesis.geometry.lanterns import Lantern
                    Lantern(**recipe["parameters"])

    def test_edited_recipe(self):
        recipe=sample_recipe("vessel",7)
        changed=deepcopy(recipe)
        changed["parameters"]["height"]*=1.1
        self.assertNotEqual(recipe_id(recipe),recipe_id(changed))
        self.assertNotEqual(construct(recipe).vertices,construct(changed).vertices)

    def test_named_generator(self):
        for seed in range(16):
            recipe=sample_recipe("vessel",seed,"spiral_vase")
            self.assertEqual(recipe["generator"],"spiral_vase")
        with self.assertRaises(ValueError):
            sample_recipe("vessel",0,"honeycomb")

    def test_invalid(self):
        for family,seed in (("unknown",0),("vessel",-1),("vessel",2**32)):
            with self.assertRaises(ValueError):
                sample_recipe(family,seed)
        r=sample_recipe("vessel",1)
        r["parameters"]["radial"]=99999
        with self.assertRaises(ValueError):
            construct(r)


if __name__=="__main__":
    unittest.main()
