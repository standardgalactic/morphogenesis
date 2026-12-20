from copy import deepcopy
import random
import unittest
from unittest.mock import patch

from morphogenesis.evolutionary_search import evolve
from morphogenesis.mechanics.composition import compile_graph
from morphogenesis.mechanics.evolve import (
    constrain,evolve_machines,genotype_key,mutate,population_catalogue
)
from morphogenesis.mechanics.generate import Options,search
from morphogenesis.mechanics.select import catalogue_descriptors


def toy(founders,**overrides):
    settings=dict(seed=7,generations=2,offspring=2,max_attempts=20,
                  mutate=lambda g,r:({"x":g["x"]+r.randint(1,8)},{"operation":"increase"}),
                  evaluate=lambda g:g["x"],identity=lambda g:g["x"],
                  choose=lambda pool,n:sorted(pool,key=lambda p:-p["evaluation"])[:n],
                  rename=lambda g,i:{**g,"name":str(i)})
    settings.update(overrides)
    return evolve(founders,**settings)


class TestEvolutionEngine(unittest.TestCase):
    def test_generic_lineage(self):
        initial=[({"x":1},1),({"x":2},2)]
        a=toy(initial)
        self.assertEqual(a,toy(initial))
        self.assertEqual(a["status"],"complete")
        self.assertEqual(len(a["records"]),6)
        self.assertEqual(len({r["genotype"] for r in a["records"]}),6)
        for r in a["records"][2:]:
            prior=a["history"][r["generation"]-1]["population"]
            self.assertIn(r["parent"],prior)
            self.assertEqual(r["mutation"]["operation"],"increase")
        self.assertEqual(initial,[({"x":1},1),({"x":2},2)])

    def test_rejection_and_attempt_limit(self):
        a=toy([({"x":1},1)],mutate=lambda g,r:(g,{"operation":"same"}),
              max_attempts=3)
        self.assertEqual(a["status"],"attempt_budget")
        self.assertEqual(len(a["records"]),1)
        self.assertEqual(a["population"],[1])
        self.assertEqual(len(a["rejected"]),3)
        self.assertEqual(a["attempts"],3)

    def test_time_limit_and_checkpoint(self):
        with patch("morphogenesis.evolutionary_search.monotonic",side_effect=[0,2]):
            a=toy([({"x":1},1)],seconds=1)
        self.assertEqual(a["status"],"time_budget")
        self.assertEqual(a["attempts"],0)
        states=[]
        a=toy([({"x":1},1)],generations=1,offspring=2,
              checkpoint=lambda s:states.append(deepcopy(s)))
        self.assertEqual(states[-1],a)
        self.assertTrue(any(s["pending"] and s["pending"]["accepted"] for s in states))
        self.assertIsNone(a["pending"])

    def test_rename_cannot_change_identity(self):
        with self.assertRaisesRegex(ValueError,"preserve genotype"):
            toy([({"x":1},1)],rename=lambda g,i:{"x":99})


class TestEvolutionaryMachinery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.options=Options(seed=73,count=3,min_stations=1,max_stations=3,
                            kinds=("gear_train","slider_crank","eccentric_cam"))
        cls.cat=search(cls.options)
        cls.state=evolve_machines(cls.cat,cls.options,population=2,generations=2,
                                  offspring=2,max_attempts=20)

    def test_canonical_identity(self):
        a=self.cat["accepted"][0]["recipe"]
        b=deepcopy(a)
        b["name"]="renamed"
        names={s["id"]:f"node{i}" for i,s in enumerate(b["stations"])}
        for s in b["stations"]:
            s["id"]=names[s["id"]]
            s["source"]=names.get(s["source"],s["source"])
        b["stations"].reverse()
        self.assertEqual(genotype_key(a),genotype_key(b))
        b["fps"]+=1
        self.assertNotEqual(genotype_key(a),genotype_key(b))

    def test_each_mutation_is_typed(self):
        recipe=dict(version=1,name="machine",fps=24,frames_per_turn=24,stations=[
            dict(id="gear",kind="gear_train",source="drive",parameters={"teeth":[24,24]}),
            dict(id="press",kind="slider_crank",source="gear",parameters={}),
            dict(id="cam",kind="eccentric_cam",source="drive",parameters={})])
        opts=Options(min_stations=1,max_stations=5,frames_per_turn=24)
        original=deepcopy(recipe)
        for op in ("parameters","replace","rewire","add","insert_ratio","remove"):
            with self.subTest(op=op):
                child,event=mutate(recipe,random.Random(7),opts,operation=op)
                self.assertEqual(event["operation"],op)
                self.assertEqual(recipe,original)
                constrain(child,opts)
                genotype_key(child)
                # Some mutation choices may exceed the animation budget;
                # this particular fixed seed supplies admissible variants.
                compile_graph(child)

    def test_physical_validation_and_elitism(self):
        state=self.state
        self.assertEqual(state["status"],"complete")
        self.assertEqual(len(state["records"]),6)
        best=[h["best_quality"] for h in state["history"]]
        self.assertEqual(best,sorted(best))
        for r in state["records"]:
            self.assertEqual(r["evaluation"]["validation"],"mesh_and_motion")
            self.assertFalse(r["evaluation"]["physical_connections_verified"])
            self.assertEqual(genotype_key(r["genome"]),r["genotype"])
            self.assertLessEqual(r["evaluation"]["plan"]["keys"],self.options.max_keys)
        cat=population_catalogue(state)
        self.assertEqual(len(catalogue_descriptors(cat)),2)
        self.assertEqual(state,evolve_machines(self.cat,self.options,population=2,generations=2,
                                              offspring=2,max_attempts=20))

    def test_reject_planned_catalogue(self):
        planned=search(self.options,plan_only=True)
        with self.assertRaisesRegex(ValueError,"fully validated"):
            evolve_machines(planned,self.options,population=2,generations=1,offspring=1)

    def test_founder_budget(self):
        low=Options(count=2,max_parts=1,min_stations=1,max_stations=3)
        with self.assertRaisesRegex(ValueError,"eligible founders"):
            evolve_machines(self.cat,low,population=2,generations=1,offspring=1)


if __name__=="__main__":
    unittest.main()
