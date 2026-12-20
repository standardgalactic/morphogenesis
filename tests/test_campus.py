import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock
from morphogenesis.corpus.index import CorpusIndex
from morphogenesis.corpus.records import CorpusRecord
from morphogenesis.campus.planning import plan_campus,building_records,campus_manifest
from morphogenesis.campus.__main__ import build_scene, hub


class TestCampus(TestCase):
    def fixture(self):
        return CorpusIndex([CorpusRecord("a","Alpha","Math",references=("b","c")),
                            CorpusRecord("b","Beta","Math"),
                            CorpusRecord("c","Gamma","Physics")])

    def test_partition(self):
        index=self.fixture()
        buildings,links=plan_campus(index,1)
        self.assertEqual(len(buildings),3)
        self.assertEqual(sum(len(b.keys) for b in buildings),3)
        self.assertEqual(len({b.identifier for b in buildings}),3)
        self.assertEqual(len(links),2)
        self.assertEqual(buildings,plan_campus(index,1)[0])
        self.assertEqual(building_records(index,buildings[0])[0]["references"],[])

    def test_internal_reference(self):
        index=self.fixture()
        buildings,links=plan_campus(index)
        self.assertEqual(len(links),1)
        self.assertEqual(building_records(index,buildings[0])[0]["references"],["b"])
        self.assertEqual(campus_manifest(index,buildings,links)["documents"],3)

    def test_large_corpus(self):
        records=[CorpusRecord(str(i),f"Work {i}",f"Subject {i%6}") for i in range(200)]
        buildings,links=plan_campus(CorpusIndex(records),60)
        self.assertEqual(len(buildings),6)
        self.assertEqual(sum(len(b.keys) for b in buildings),200)
        self.assertEqual(len({(b.x,b.y) for b in buildings}),6)
        with self.assertRaises(ValueError):
            plan_campus(CorpusIndex(records),1)
        with self.assertRaises(ValueError):
            plan_campus(CorpusIndex([]))

    def test_build_stage(self):
        index=self.fixture()
        buildings,_=plan_campus(index)
        b=buildings[0]
        with TemporaryDirectory() as directory:
            out=Path(directory)
            files=out/"index.html"
            files.write_text('<div class="viewer-toolbar"></div>')
            def fake_run(cmd,**kwargs):
                self.assertEqual(kwargs["timeout"],5)
                source=Path(cmd[3])
                self.assertEqual(len(json.loads(source.read_text())),2)
                Path(cmd[-1]).write_text("globalThis.MORPHOGENESIS_SCENE = {};")
            with mock.patch("morphogenesis.campus.__main__.subprocess.run",side_effect=fake_run):
                build_scene(out,b,building_records(index,b),"test",[files],"abc",5)
            target=out/"buildings"/(b.identifier+"-abc")
            self.assertTrue((target/"scene.js").is_file())
            self.assertFalse((target/"records.json").is_file())
            self.assertIn("../../index.html",(target/"index.html").read_text())
            hub(out,buildings,{b.identifier:"abc",buildings[1].identifier:"def"})
            self.assertIn("Not built",(out/"index.html").read_text())
            self.assertIn(b.identifier+"-abc/index.html",(out/"index.html").read_text())

    def test_failed_build_preserves_previous(self):
        index=self.fixture()
        b=plan_campus(index)[0][0]
        with TemporaryDirectory() as directory:
            out=Path(directory)
            with mock.patch("morphogenesis.campus.__main__.subprocess.run",side_effect=ValueError("failed")):
                with self.assertRaises(ValueError):
                    build_scene(out,b,building_records(index,b),"test",[],"abc",5)
            self.assertFalse((out/"buildings"/(b.identifier+"-abc")).exists())


if __name__=="__main__":
    import unittest
    unittest.main()
