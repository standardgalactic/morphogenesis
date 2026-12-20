import json
from pathlib import Path
import random
import tempfile
import unittest
from unittest.mock import patch

from morphogenesis.mechanics.composition import compile_graph,compile_scene
from morphogenesis.mechanics.generate import (
    Options,ALL_KINDS,assess,fingerprint,geometry_bound,propose,search,write_json
)


class TestMachineGenerator(unittest.TestCase):
    def test_seed_reproducibility(self):
        opts=Options(seed=42,count=6)
        a=search(opts,plan_only=True)
        b=search(opts,plan_only=True)
        self.assertEqual(a,b)
        self.assertEqual(a["status"],"complete")
        self.assertEqual(len({e["sha256"] for e in a["accepted"]}),6)
        self.assertNotEqual(a["accepted"],search(Options(seed=43,count=6),plan_only=True)["accepted"])
        self.assertEqual(a,search(Options(seed=42,count=6,kinds=tuple(reversed(ALL_KINDS))),plan_only=True))

    def test_proposal_constraints(self):
        opts=Options(seed=543,min_stations=3,max_stations=5)
        rng=random.Random(opts.seed)
        for _ in range(30):
            recipe=propose(rng,opts)
            stations=recipe["stations"]
            self.assertTrue(3<=len(stations)<=5)
            rotations={"drive"}
            for i,s in enumerate(stations):
                self.assertIn(s["source"],rotations)
                if s["kind"] in ("ratio","gear_train","geneva","planetary"):
                    rotations.add(s["id"])
                if s["kind"]=="ratio":
                    self.assertEqual(stations[i+1]["source"],s["id"])
        constrained=Options(kinds=("geneva","slider_crank"),min_stations=1,max_stations=3)
        self.assertTrue(all(s["kind"] in constrained.kinds for s in propose(rng,constrained)["stations"]))

    def test_actual_validation(self):
        result=search(Options(count=6))
        self.assertEqual(result["status"],"complete")
        self.assertGreater(result["attempts"],len(result["accepted"]))
        self.assertEqual(sum(result["rejected"].values())+6,result["attempts"])
        for e in result["accepted"]:
            self.assertEqual(e["validation"],"mesh_and_motion")
            self.assertEqual(e["sha256"],fingerprint(e["recipe"]))
            self.assertTrue(e["plan"]["keys"]<=241)
            for kind in ("parts","vertices","faces"):
                self.assertLessEqual(e["geometry"][kind],e["geometry_upper_bound"][kind])

    def test_geometry_bounds_all_kinds(self):
        root=Path(__file__).resolve().parents[1]
        recipe=json.loads((root/"configurations/mechanics/kinetic_workshop.json").read_text())
        stations,plan=compile_graph(recipe)
        bound=geometry_bound(stations,plan)
        scene=compile_scene(recipe)
        for k in ("parts","vertices","faces"):
            self.assertLessEqual(scene["totals"][k],bound[k])
        self.assertEqual(bound["pose_records"],sum(len(p["poses"]) for p in scene["parts"]))
        self.assertEqual(bound["channels"],sum(len(p["tracks"]) for p in scene["parts"]))

    def test_preflight_rejects_before_meshes(self):
        recipe=dict(version=1,name="tiny",stations=[dict(id="a",kind="orrery",source="drive")])
        with patch("morphogenesis.mechanics.generate.compile_scene") as compile_mock:
            with self.assertRaisesRegex(ValueError,"vertices estimate"):
                assess(recipe,Options(max_vertices=16))
            compile_mock.assert_not_called()
            self.assertEqual(assess(recipe,Options(),plan_only=True)["validation"],"planned")
            compile_mock.assert_not_called()

    def test_search_budget_and_checkpoints(self):
        checkpoints=[]
        r=search(Options(count=6),plan_only=True,max_attempts=1,
                 checkpoint=lambda a,r,n,s:checkpoints.append((len(a),n,s)))
        self.assertEqual(r["status"],"attempt_budget")
        self.assertEqual(r["attempts"],1)
        self.assertEqual(checkpoints,[(1,1,"running")])
        with patch("morphogenesis.mechanics.generate.monotonic",side_effect=[0,2]):
            r=search(Options(count=6),plan_only=True,seconds=1)
        self.assertEqual(r["status"],"time_budget")
        self.assertEqual(r["attempts"],0)

    def test_invalid_options(self):
        for kwargs in (dict(seed=-1),dict(count=33),dict(max_keys=10),dict(min_stations=6,max_stations=2),
                       dict(kinds=("ratio",)),dict(kinds=("unknown",)),dict(fps=0)):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                Options(**kwargs)

    def test_atomic_checkpoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"catalogue.json"
            write_json(p,{"status":"running"})
            write_json(p,{"status":"complete"})
            self.assertEqual(json.loads(p.read_text()),{"status":"complete"})
            self.assertEqual(list(Path(d).iterdir()),[p])


if __name__=="__main__":
    unittest.main()
