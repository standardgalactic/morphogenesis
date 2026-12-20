import json
from copy import deepcopy
from pathlib import Path
import random
import unittest
from unittest.mock import patch

from morphogenesis.developmental.grammar import plan,build_asset,validate
from morphogenesis.developmental.evolution import mutate,identity,run,distance

RECIPE=Path(__file__).resolve().parents[1]/"configurations/developmental/floral_tree.json"


class DevelopmentalTests(unittest.TestCase):
    def setUp(self):
        self.recipe=json.loads(RECIPE.read_text())

    def test_resources(self):
        p=plan(self.recipe)
        self.assertEqual((p["branches"],p["tips"],p["spent"],p["unused"]),(27,17,47,49))
        self.assertEqual(p["spent"]+p["unused"],self.recipe["resource"])
        for i,s in enumerate(p["stages"]):
            self.assertEqual(s["allocation"],s["spent"]+s["unused"]+s["next_allocation"])
            self.assertEqual(s["next_allocation"],p["stages"][i+1]["allocation"] if i+1<len(p["stages"]) else 0)
        for n in p["nodes"]:
            self.assertEqual(n["allocation"],n["cost"]+n["unused"]+sum(p["nodes"][c]["allocation"] for c in n["children"]))
            for c in n["children"]:
                self.assertEqual(p["nodes"][c]["parent"],n["id"])
            if n["state"]=="tip":
                self.assertEqual(n["children"],[])
        self.assertIn("resource",p["stop_reasons"])
        self.assertIn("rule",p["stop_reasons"])
        other={**self.recipe,"resource":240,"max_age":2}
        self.assertIn("age",plan(other)["stop_reasons"])

    def test_geometry_and_stage_prefix(self):
        full,p,r=build_asset(self.recipe)
        self.assertEqual(len(full.vertices),p["vertices"])
        self.assertEqual(len(full.faces),p["faces"])
        self.assertEqual(len(full.materials),len(full.faces))
        self.assertEqual(r["topology"]["connected_components"],p["branches"]+p["tips"])
        self.assertTrue(r["topology"]["closed"])
        self.assertFalse(r["intersection_free_verified"])
        for age in range(len(p["stages"])):
            stage,_,report=build_asset(self.recipe,age)
            n=report["branches"]*90
            self.assertEqual(stage.vertices[:n],full.vertices[:n])
            self.assertEqual(len(stage.vertices),n+72*report["tips"])
            self.assertTrue(report["topology"]["manifold"])

    def test_preflight(self):
        with patch("morphogenesis.developmental.grammar.branch_mesh") as mesh:
            with self.assertRaises(ValueError):
                build_asset(self.recipe,max_vertices=1000)
            mesh.assert_not_called()
        with self.assertRaises(ValueError):
            build_asset(self.recipe,stage=7)

    def test_invalid(self):
        for key,value in (("resource",0),("max_age",8),("geometry_seed",True),("name","../bad")):
            with self.subTest(key=key),self.assertRaises(ValueError):
                validate({**self.recipe,key:value})
        for key,value in (("children",["axis"]),("cost",0),("decay",float("nan"))):
            bad=deepcopy(self.recipe)
            bad["rules"]["tip"][key]=value
            with self.assertRaises(ValueError):
                validate(bad)

    def test_mutations(self):
        original=deepcopy(self.recipe)
        for op in ("successors","cost","decay","spread","tropism","resource","max_age"):
            child,event=mutate(self.recipe,random.Random(8),op)
            self.assertEqual(event["operation"],op)
            self.assertNotEqual(identity(child),identity(self.recipe))
            validate(child)
            self.assertEqual(self.recipe,original)
            self.assertGreater(distance(child,self.recipe),0.)
            self.assertAlmostEqual(distance(child,self.recipe),distance(self.recipe,child))
        self.assertEqual(identity({**self.recipe,"name":"renamed"}),identity(self.recipe))

    def test_evolution(self):
        options=dict(seed=91,population=2,generations=1,offspring=2,founder=self.recipe)
        a=run(**options)
        b=run(**options)
        self.assertEqual(a["status"],"complete")
        self.assertEqual(a["records"],b["records"])
        self.assertEqual(a["history"],b["history"])
        self.assertGreaterEqual(a["history"][-1]["best_quality"],a["history"][0]["best_quality"])
        for r in a["records"]:
            e=r["evaluation"]
            self.assertEqual(e["spent"]+e["unused"],r["genome"]["resource"])
            self.assertTrue(e["topology"]["manifold"])
            if r["parent"] is not None:
                self.assertIn(r["parent"],a["history"][0]["population"])


if __name__=="__main__":
    unittest.main()
