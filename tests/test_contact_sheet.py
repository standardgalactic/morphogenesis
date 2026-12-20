import struct
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from morphogenesis.rendering.contact_sheet import (
    sheet_id,relative_url,valid_preview,write_sheet
)


class TestContactSheet(unittest.TestCase):
    def test_identity(self):
        a=sheet_id(["a","b"],192,4)
        self.assertEqual(a,sheet_id(["a","b"],192,4))
        self.assertNotEqual(a,sheet_id(["b","a"],192,4))
        self.assertNotEqual(a,sheet_id(["a","b"],256,4))

    def test_relative_path(self):
        self.assertEqual(relative_url("/tmp/a b.png","/tmp/sheets/s.html"),
                         "../a%20b.png")

    def test_preview_validation(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/"image.png"
            self.assertFalse(valid_preview(path,192))
            path.write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"+
                             struct.pack(">II",192,192)+b"\x00\x00\x00\x00IEND\xaeB\x60\x82")
            self.assertTrue(valid_preview(path,192))
            self.assertFalse(valid_preview(path,256))
            path.write_bytes(path.read_bytes()[:-1])
            self.assertFalse(valid_preview(path,192))

    def test_progress(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            sheet=root/"sheets"/"test.html"
            entry={"name":"test<&","generator":"test","seed":4,
                   "recipe":root/"recipe.json","image":root/"preview.png","ready":False}
            write_sheet(sheet,[entry],192,4)
            self.assertIn("0 of 1 previews",sheet.read_text())
            self.assertIn("Preview pending",sheet.read_text())
            entry["ready"]=True
            write_sheet(sheet,[entry],192,4)
            page=sheet.read_text()
            self.assertIn("1 of 1 previews",page)
            self.assertIn('src="../preview.png"',page)
            self.assertIn("test&lt;&amp;",page)
            self.assertNotIn("Preview pending",page)
            with self.assertRaises(ValueError):
                write_sheet(sheet,[entry]*13,192,4)


if __name__=="__main__":
    unittest.main()
