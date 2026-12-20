"""Install a return doorway in already generated library viewers."""
import json
from pathlib import Path
import shutil
import tempfile

from .__main__ import ROOT

VIEWER_TAG = '<script src="viewer.js"></script>'
CAMPUS_TAG = '<script src="campus.js"></script>'
RETURN_TAG = '<script src="campus-return.js"></script>'
BUTTON_MARKER = '<button id="toggle-map"'


def refresh_returns(root, entrances):
    """Refresh generated viewer code without recompiling any corpus scene."""
    staged = []
    for entrance in entrances:
        if not entrance["href"]:
            continue
        directory = root / entrance["href"].removeprefix("../")
        directory = directory.parent
        index = directory / "index.html"
        html = index.read_text(encoding="utf-8")
        if html.count(VIEWER_TAG) != 1 or BUTTON_MARKER not in html:
            raise ValueError(f"Unrecognized generated viewer: {index}")
        if 'id="campus-enter"' not in html:
            html = html.replace(BUTTON_MARKER,
                '<button id="campus-enter" hidden>Exit to campus</button>\n            ' + BUTTON_MARKER,1)
        if CAMPUS_TAG not in html:
            html = html.replace(VIEWER_TAG,CAMPUS_TAG+"\n"+VIEWER_TAG,1)
        if RETURN_TAG not in html:
            html = html.replace(VIEWER_TAG,RETURN_TAG+"\n"+VIEWER_TAG,1)
        staged.append((directory, html, entrance["identifier"]))
    for directory, html, identifier in staged:
        with tempfile.TemporaryDirectory(prefix=".return-",dir=directory) as temp:
            stage = Path(temp)
            for filename in ("viewer.js","campus.js"):
                shutil.copy2(ROOT/"viewer"/filename,stage/filename)
            (stage/"campus-return.js").write_text(
                "globalThis.MORPHOGENESIS_CAMPUS_BUILDING = "+json.dumps(identifier)+";\n",
                encoding="utf-8")
            (stage/"index.html").write_text(html,encoding="utf-8")
            for filename in ("viewer.js","campus.js","campus-return.js","index.html"):
                (stage/filename).replace(directory/filename)
    return len(staged)
