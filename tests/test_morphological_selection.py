import copy
import unittest
from unittest.mock import patch

from morphogenesis.mechanics.generate import Options,search
from morphogenesis.mechanics.morphology import graph_descriptors,multiset_distance,spatial_metrics
from morphogenesis.mechanics.select import (
    Descriptor,catalogue_descriptors,describe,distance,select,weights_for
)


class TestMorphologicalSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cat=search(Options(count=6))
        cls.desc=catalogue_descriptors(cls.cat)

    def test_descriptor_ranges(self):
        for d in self.desc:
            self.assertTrue(all(0<=v<=1 for v in d.metrics.values()))
            self.assertGreater(d.raw["parts"],0)
            self.assertGreater(d.raw["channels"],0)
            self.assertGreater(d.raw["spatial"]["footprint_width"],0)
            self.assertIn("packing",d.metrics)

    def test_graph_invariance(self):
        recipe=self.cat["accepted"][4]["recipe"]
        rename=copy.deepcopy(recipe)
        mapping={s["id"]:f"node{i}" for i,s in enumerate(rename["stations"])}
        for s in rename["stations"]:
            s["id"]=mapping[s["id"]]
            s["source"]=mapping.get(s["source"],s["source"])
        rename["stations"].reverse()
        self.assertEqual(graph_descriptors(recipe),graph_descriptors(rename))

    def test_regular_branches(self):
        r=dict(stations=[dict(id="a",kind="gear_train",source="drive"),
                         dict(id="b",kind="gear_train",source="drive"),
                         dict(id="c",kind="orrery",source="drive")])
        raw,_,_=graph_descriptors(r)
        self.assertEqual(raw["branch_pairs"],3)
        self.assertEqual(raw["repeated_branch_pairs"],1)
        self.assertAlmostEqual(raw["regularity"],1/3)
        r["stations"][1]["source"]="a"
        raw,_,_=graph_descriptors(r)
        self.assertEqual(raw["depth"],2)
        self.assertEqual(raw["regularity"],0)

    def test_distance(self):
        for a in self.desc:
            self.assertAlmostEqual(distance(a,a),0)
            for b in self.desc:
                self.assertAlmostEqual(distance(a,b),distance(b,a))
                self.assertTrue(0<=distance(a,b)<=1)
        self.assertEqual(multiset_distance({},{}),0)
        self.assertAlmostEqual(multiset_distance({"a":2},{"a":1,"b":1}),2/3)

    def test_selection_deterministic(self):
        w=weights_for()
        a=select(self.desc,4,w)
        self.assertEqual(a,select(list(reversed(self.desc)),4,w))
        self.assertEqual(a["selected"][0]["name"],a["ranking"][0]["name"])
        self.assertEqual(len({s["name"] for s in a["selected"]}),4)
        self.assertEqual([s["name"] for s in select(self.desc,4,w,0)["selected"]],
                         [s["name"] for s in a["ranking"][:4]])
        selected=[s["nearest_distance"] for s in a["selected"]]
        self.assertIsNone(selected[0])
        self.assertTrue(all(x>=0 for x in selected[1:]))

    def test_diversity_prefers_distinct(self):
        def d(name,score,token):
            return Descriptor(name,name,"mesh_and_motion",{},{"economy":score},
                              {token:1},{token:1})
        a,b,c=d("a",.9,"x"),d("b",.8,"x"),d("c",.2,"y")
        w=weights_for(custom={"economy":1})
        self.assertEqual([p["name"] for p in select([a,b,c],2,w,0)["selected"]],["a","b"])
        self.assertEqual([p["name"] for p in select([a,b,c],2,w,1)["selected"]],["a","c"])

    def test_legacy_catalogue_and_opt_in(self):
        old=copy.deepcopy(self.cat["accepted"][0])
        original=old.pop("spatial")
        with patch("morphogenesis.mechanics.select.compile_scene") as compiler:
            d=describe(old)
            self.assertNotIn("packing",d.metrics)
            compiler.assert_not_called()
            with self.assertRaisesRegex(ValueError,"measurements missing"):
                select([d],1,weights_for("compact"))
        self.assertEqual(describe(old,measure_spatial=True).raw["spatial"],original)
        planned=search(Options(count=1),plan_only=True)
        with self.assertRaises(ValueError):
            catalogue_descriptors(planned)
        self.assertEqual(catalogue_descriptors(planned,allow_planned=True)[0].validation,"planned")

    def test_spatial_measurement(self):
        scene={"stations":[{"bounds":[[0,0,0],[1,1,1]]},{"bounds":[[2,0,0],[3,1,1]]}]}
        result=spatial_metrics(scene)
        self.assertEqual(result["envelope_area"],3)
        self.assertAlmostEqual(result["packing"],2/3)
        scene["stations"][1]["bounds"]=[[.5,0,0],[1.5,1,1]]
        with self.assertRaises(ValueError):
            spatial_metrics(scene)

    def test_invalid_inputs(self):
        for weights in ({},{"motion":0},{"unknown":1},{"motion":float("nan")},{"motion":-1}):
            with self.assertRaises(ValueError):
                weights_for(custom=weights)
        bad=copy.deepcopy(self.cat["accepted"][0])
        bad["recipe"]["stations"][0]["parameters"]["radius"]=99
        with self.assertRaises(ValueError):
            describe(bad)
        with self.assertRaises(ValueError):
            select(self.desc,7,weights_for())
        with self.assertRaises(ValueError):
            select(self.desc,1,weights_for(),-1)


if __name__=="__main__":
    unittest.main()
