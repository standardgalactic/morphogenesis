import json
from fractions import Fraction
from pathlib import Path
import unittest

from morphogenesis.mechanics.composition import compile_graph,compile_scene,evaluate


def recipe(*stations,**settings):
    return dict(version=1,name="test_machine",stations=list(stations),**settings)


def station(name,kind,source="drive",**parameters):
    return dict(id=name,kind=kind,source=source,parameters=parameters)


class TestMechanismComposition(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root=Path(__file__).resolve().parents[1]
        cls.example=json.loads((root/"configurations/mechanics/kinetic_workshop.json").read_text())
        cls.scene=compile_scene(cls.example)

    def test_graph_and_period(self):
        nodes,plan=compile_graph(self.example)
        by_id={s.name:s for s in nodes}
        self.assertEqual(by_id["indexer"].output_winding,Fraction(1,4))
        self.assertEqual(by_id["press"].input_winding,Fraction(1,4))
        self.assertEqual(by_id["reducer"].output_winding,Fraction(1,4))
        self.assertEqual(plan["driver_turns"],4)
        self.assertEqual(plan["keys"],193)
        self.assertEqual(plan["duration_seconds"],8)
        self.assertLess([s.name for s in nodes].index("transmission"),
                        [s.name for s in nodes].index("indexer"))

    def test_nonlinear_motion_propagates(self):
        nodes,_=compile_graph(self.example)
        a,va=evaluate(nodes,0)
        b,vb=evaluate(nodes,.1)
        c,vc=evaluate(nodes,.5)
        self.assertAlmostEqual(a["press"],b["press"]) # Geneva dwell
        self.assertAlmostEqual(va["press"],vb["press"])
        self.assertGreater(c["press"],a["press"]) # actual indexing
        self.assertNotAlmostEqual(va["press"],vc["press"])
        self.assertAlmostEqual(evaluate(nodes,4)[1]["indexer"],1)

    def test_ratio_and_budget(self):
        nodes,plan=compile_graph(recipe(station("a","ratio",ratio="3/2"),
                                      station("b","slider_crank","a")))
        self.assertEqual(plan["driver_turns"],2)
        self.assertAlmostEqual(evaluate(nodes,.5)[0]["b"],.75)
        with self.assertRaisesRegex(ValueError,"budget"):
            compile_graph(recipe(station("slow","ratio",ratio="1/97")))
        with self.assertRaisesRegex(ValueError,"keys"):
            compile_graph(recipe(station("slow","ratio",ratio="1/96"),
                                 station("b","slider_crank","slow")))
        with self.assertRaises(ValueError):
            compile_graph(recipe(station("bad","ratio",ratio="1e999999")))

    def test_reject_invalid_graphs(self):
        for stations in (
            (station("a","ratio","b"),station("b","ratio","a")),
            (station("a","ratio","missing"),),
            (station("a","ratio"),station("a","geneva")),
            (station("a","slider_crank"),station("b","geneva","a")),
            (station("a","orrery"),station("b","ratio","a")),
            (station("bad","unknown"),),
            (station("bad","geneva",slots=12),),
            (station("bad","geneva",unknown=3),),
        ):
            with self.subTest(stations=stations),self.assertRaises(ValueError):
                compile_graph(recipe(*stations))

    def test_package(self):
        s=self.scene
        self.assertEqual(s["totals"]["parts"],len(s["parts"]))
        self.assertEqual(s["totals"]["vertices"],sum(len(p["vertices"]) for p in s["parts"]))
        self.assertEqual(s["totals"]["faces"],sum(len(p["faces"]) for p in s["parts"]))
        self.assertEqual(len({p["name"] for p in s["parts"]}),len(s["parts"]))
        for p in s["parts"]:
            self.assertEqual(len(p["poses"]),s["plan"]["keys"] if p["tracks"] else 1)
            for x,y in zip(p["poses"][0][:3],p["poses"][-1][:3]):
                self.assertAlmostEqual(x,y)
        self.assertFalse(s["physical_connections_verified"])
        self.assertGreater(s["midpoint_translation_error"],0.)
        self.assertEqual(json.loads(json.dumps(s,allow_nan=False))["name"],s["name"])

    def test_disjoint_station_envelopes(self):
        bounds=[s["bounds"] for s in self.scene["stations"] if "bounds" in s]
        for i,(lo,hi) in enumerate(bounds):
            self.assertAlmostEqual(lo[2],0.)
            for other_lo,other_hi in bounds[:i]:
                self.assertTrue(any(hi[j]<other_lo[j] or other_hi[j]<lo[j]
                                    for j in (0,1)))

    def test_determinism(self):
        spec=recipe(station("a","eccentric_cam"))
        self.assertEqual(compile_scene(spec),compile_scene(spec))


if __name__=="__main__":
    unittest.main()
