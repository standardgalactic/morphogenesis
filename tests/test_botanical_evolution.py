from copy import deepcopy
import random
import unittest
from unittest.mock import patch

from morphogenesis.botanical.evolution import (
    FAMILIES,COUNTS,TRAITS,PROFILES,build_asset,evaluate,identity,mutate,
    predict,run,seed_recipe,validate,distance,choose
)
from morphogenesis.geometry.phyllotaxis import BOTANICAL,GOLDEN_ANGLE


def genome(family):
    return dict(version=1,name="test",family=family,count=COUNTS[family][0],
                divergence=GOLDEN_ANGLE*180/3.141592653589793,organ_scale=1.,height_scale=1.)


class TestBotanicalEvolution(unittest.TestCase):
    def test_geometry_bounds_and_topology(self):
        for f in FAMILIES:
            with self.subTest(family=f):
                recipe=genome(f)
                predicted=predict(recipe)
                a=build_asset(recipe)
                self.assertEqual(len(a.vertices),predicted["vertices"])
                self.assertEqual(len(a.faces),predicted["faces"])
                self.assertEqual(len(a.component_ranges),a.organs+1)
                self.assertEqual(len(a.materials),len(a.faces))
                r=evaluate(recipe,PROFILES["balanced"])
                self.assertEqual(r["topology"]["connected_components"],a.organs+1)
                self.assertTrue(r["topology"]["closed"] and r["topology"]["manifold"])
                self.assertTrue(all(0<=v<=1 for v in r["metrics"].values()))

    def test_defaults_preserved(self):
        for family in FAMILIES:
            n=COUNTS[family][0]
            self.assertEqual(BOTANICAL[family](n),BOTANICAL[family](n,GOLDEN_ANGLE))

    def test_nontrivial_traits(self):
        g=genome("jade_rosette")
        a=build_asset(g)
        for k,v in (("divergence",125.),("organ_scale",1.2),("height_scale",1.3)):
            h={**g,k:v}
            b=build_asset(h)
            self.assertNotEqual(a.vertices,b.vertices)
            self.assertEqual(a.faces,b.faces)
            self.assertEqual(a.materials,b.materials)
        h={**g,"height_scale":1.3}
        self.assertAlmostEqual(max(v[2] for v in build_asset(h).vertices),
                               1.3*max(v[2] for v in a.vertices))

    def test_mutations_and_identity(self):
        g=genome("jade_rosette")
        parent=deepcopy(g)
        for k in ("family","count",*TRAITS):
            c,event=mutate(g,random.Random(7),FAMILIES,k)
            validate(c)
            self.assertEqual(event["operation"],k)
            self.assertEqual(g,parent)
            self.assertNotEqual(identity(c),identity(g))
        self.assertEqual(identity(g),identity({**g,"name":"renamed"}))

    def test_budget_rejected_before_build(self):
        with patch("morphogenesis.botanical.evolution.BOTANICAL") as mock:
            with self.assertRaisesRegex(ValueError,"budget"):
                build_asset(genome("sunflower"),max_vertices=1000)
            mock.__getitem__.assert_not_called()
        for k,v in (("count",999),("organ_scale",float("nan")),("family","unknown"),("height_scale",0)):
            with self.assertRaises(ValueError):
                validate({**genome("pinecone"),k:v})

    def test_distance_and_selection(self):
        a=genome("jade_rosette")
        b={**a,"organ_scale":1.2}
        c=genome("pinecone")
        self.assertEqual(distance(a,a),0)
        self.assertAlmostEqual(distance(a,b),distance(b,a))
        self.assertGreater(distance(a,c),distance(a,b))
        def record(g,q):
            return dict(genome=g,genotype=identity(g),evaluation=dict(objective_quality=q))
        p,q,r=record(a,.9),record(b,.8),record(c,.3)
        self.assertEqual(choose([p,q,r],2,0),[p,q])
        self.assertEqual(choose([p,q,r],2,1),[p,r])

    def test_independent_reproducible_run(self):
        kwargs=dict(seed=123,population=2,generations=1,offspring=2,max_attempts=20,
                    families=("jade_rosette",),seconds=10)
        a=run(**kwargs)
        b=run(**kwargs)
        self.assertEqual(a["status"],"complete")
        self.assertEqual(a["records"],b["records"])
        self.assertEqual(a["history"],b["history"])
        self.assertEqual(len(a["records"]),4)
        self.assertEqual(len({r["genotype"] for r in a["records"]}),4)
        self.assertGreaterEqual(a["history"][-1]["best_quality"],a["history"][0]["best_quality"])
        for r in a["records"][2:]:
            self.assertIn(r["parent"],a["history"][0]["population"])
            self.assertEqual(r["genome"]["family"],"jade_rosette")

    def test_founder_limits(self):
        with self.assertRaisesRegex(ValueError,"Founder search exhausted"):
            run(population=1,generations=1,offspring=1,max_vertices=1000,
                families=("sunflower",),seconds=5)


if __name__=="__main__":
    unittest.main()
