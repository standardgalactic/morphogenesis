import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from morphogenesis.campus.exterior import export, load_plan
from morphogenesis.campus.planning import Building


class TestExterior(TestCase):
    def fixture(self, root):
        counts = [19,13,19,17,16,19,17]
        buildings = [Building(f"building_{i:016x}_01",f"Subject {i}",
                              f"Subject {i}",tuple(f"{i}:{j}" for j in range(n)),
                              -10. if i%2==0 else 10.,20.*(i//2))
                     for i,n in enumerate(counts)]
        revisions = {b.identifier:"abcdef012345" for b in buildings}
        plan = dict(schema_version=1,documents=120,
                    buildings=[asdict(b) for b in buildings],revisions=revisions)
        (root/"campus.json").write_text(json.dumps(plan))
        ready=root/"buildings"/(buildings[0].identifier+"-abcdef012345")
        ready.mkdir(parents=True)
        (ready/"index.html").write_text(
            '<button id="toggle-map">Map</button>\n<script src="viewer.js"></script>')
        (ready/"scene.js").write_text("original scene")
        return plan

    def test_export(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            plan=self.fixture(root)
            scene=export(root)
            self.assertEqual(scene["campus"]["documents"],120)
            self.assertEqual(len(scene["rooms"]),7)
            self.assertEqual(sum(bool(e["href"]) for e in scene["campus"]["entrances"]),1)
            self.assertLess(scene["statistics"]["triangles"],3000)
            self.assertEqual(len(scene["collision"]["obstacles"]),7)
            for mesh in scene["meshes"]:
                self.assertTrue(all(0<=i<len(mesh["vertices"]) for tri in mesh["triangles"] for i in tri))
            self.assertTrue((root/"outdoors/campus.js").is_file())
            self.assertIn("outdoors/index.html",(root/"index.html").read_text())
            self.assertEqual((root/"campus.json").read_text(),json.dumps(plan))
            ready = next((root/"buildings").iterdir())
            html = (ready/"index.html").read_text()
            self.assertIn('src="campus-return.js"',html)
            self.assertIn('id="campus-enter"',html)
            self.assertIn(plan["buildings"][0]["identifier"],(ready/"campus-return.js").read_text())
            self.assertEqual((ready/"scene.js").read_text(),"original scene")
            export(root)
            self.assertEqual((ready/"index.html").read_text(),html)

    def test_invalid_plot(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            plan=self.fixture(root)
            plan["buildings"][0]["x"]=0
            (root/"campus.json").write_text(json.dumps(plan))
            with self.assertRaises(ValueError):
                load_plan(root)
