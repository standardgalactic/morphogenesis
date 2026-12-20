import json
from pathlib import Path
import unittest
from unittest.mock import patch

from morphogenesis.developmental.environment import (
    build_conditioned,develop,validate_environment,segment_distance,branch_clearance,bud_clearance,norm,sub
)
from morphogenesis.developmental.grammar import build_asset,plan

ROOT=Path(__file__).resolve().parents[1]/"configurations/developmental"


class EnvironmentalTests(unittest.TestCase):
    def setUp(self):
        self.recipe=json.loads((ROOT/"floral_tree.json").read_text())

    def env(self,name):
        return json.loads((ROOT/"environments"/f"{name}.json").read_text())

    def test_empty_environment_identity(self):
        asset,r=build_conditioned(self.recipe,self.env("open"))
        original,_,_=build_asset(self.recipe)
        self.assertEqual(asset.vertices,original.vertices)
        self.assertEqual(asset.faces,original.faces)
        self.assertEqual(asset.materials,original.materials)
        self.assertEqual(r["branches"],27)

    def test_light_response(self):
        east=develop(self.recipe,self.env("east_light"))[2]
        west=develop(self.recipe,self.env("west_light"))[2]
        self.assertGreater(east["tip_centroid"][0],1.)
        self.assertLess(west["tip_centroid"][0],-.5)
        self.assertEqual(east["branches"],west["branches"])
        self.assertEqual(east,develop(self.recipe,self.env("east_light"))[2])

    def test_obstacle(self):
        env=self.env("canopy")
        branches,buds,r=develop(self.recipe,env)
        self.assertEqual(r["branches"],11)
        self.assertEqual(r["rejected_resource"],47)
        self.assertGreater(r["min_obstacle_clearance"],0.)
        for b in branches.values():
            self.assertGreater(branch_clearance(b,env["obstacles"]),0.)
        for i in buds:
            self.assertGreater(bud_clearance(branches[i],env["obstacles"]),0.)
        asset,report=build_conditioned(self.recipe,env)
        for v in asset.vertices:
            for o in env["obstacles"]:
                self.assertGreater(norm(sub(v,o["position"])),o["radius"])
        self.assertEqual(len(asset.vertices),report["vertices"])
        self.assertTrue(report["topology"]["closed"])
        self.assertFalse(report["intersection_free_verified"])

    def test_ledger_and_pruning(self):
        nodes=plan(self.recipe)["nodes"]
        for name in ("open","canopy","crowded","west_light"):
            accepted,buds,r=develop(self.recipe,self.env(name))
            self.assertEqual(r["spent"]+r["unused"]+r["rejected_resource"],self.recipe["resource"])
            self.assertEqual(r["rejected_resource"],sum(n["allocation"] for n in r["rejected"]))
            for n in r["rejected"]:
                queue=[n["id"]]
                for i in queue:
                    self.assertNotIn(i,accepted)
                    queue.extend(nodes[i]["children"])
            for i,s in enumerate(r["stages"]):
                self.assertEqual(s["allocation"],s["spent"]+s["unused"]+s["rejected_resource"]+s["next_allocation"])
                self.assertEqual(s["next_allocation"],r["stages"][i+1]["allocation"] if i+1<len(r["stages"]) else 0)

    def test_spacing(self):
        branches,_,r=develop(self.recipe,self.env("crowded"))
        self.assertGreater(r["rejection_reasons"]["spacing"],0)
        pairs=list(branches.items())
        for j,(i,b) in enumerate(pairs):
            for k,a in pairs[:j]:
                if k!=b.parent:
                    self.assertGreaterEqual(norm(sub(a.points[-1],b.points[-1])),.5)

    def test_preflight_and_validation(self):
        with patch("morphogenesis.developmental.environment.branch_mesh") as mesh:
            with self.assertRaises(ValueError):
                build_conditioned(self.recipe,self.env("open"),max_vertices=100)
            mesh.assert_not_called()
        env=self.env("open")
        env["obstacles"]=[dict(position=[0,0,.5],radius=.5)]
        with self.assertRaisesRegex(ValueError,"root"):
            develop(self.recipe,env)
        for k,v in (("name","../bad"),("lights",[{}]),("tip_spacing",True),("obstacles",[dict(position=[0,0,0],radius=-1)])):
            with self.assertRaises(ValueError):
                validate_environment({**self.env("open"),k:v})

    def test_segment_distance(self):
        self.assertEqual(segment_distance((1,2,0),(0,0,0),(2,0,0)),2.)
        self.assertEqual(segment_distance((3,0,0),(0,0,0),(2,0,0)),1.)
        self.assertEqual(segment_distance((3,0,0),(2,0,0),(2,0,0)),1.)


if __name__=="__main__":
    unittest.main()
