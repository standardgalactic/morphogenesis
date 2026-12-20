"""Offline contact sheets for bounded procedural preview batches."""

import hashlib
import html
import json
import os
from pathlib import Path
import struct
from urllib.parse import quote


MAX_PREVIEWS = 12


def sheet_id(names,size,samples):
    payload=json.dumps([names,size,samples],separators=(",",":"))
    return hashlib.sha256(payload.encode()).hexdigest()[:12]


def relative_url(path,sheet):
    return quote(os.path.relpath(Path(path),Path(sheet).parent).replace(os.sep,"/"))


def valid_preview(path,size):
    """Recognize a complete PNG with the expected dimensions."""
    try:
        with Path(path).open("rb") as stream:
            head=stream.read(24)
            if len(head)!=24 or head[:16]!=b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR":
                return False
            if struct.unpack(">II",head[16:24])!=(size,size):
                return False
            stream.seek(-12,os.SEEK_END)
            return stream.read(12)==b"\x00\x00\x00\x00IEND\xaeB\x60\x82"
    except (OSError,ValueError):
        return False


def write_sheet(sheet,entries,size,samples):
    sheet=Path(sheet)
    sheet.parent.mkdir(parents=True,exist_ok=True)
    if not 1<=len(entries)<=MAX_PREVIEWS:
        raise ValueError("Contact sheet preview budget exceeded")
    complete=sum(bool(e["ready"]) for e in entries)
    page= [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        '<title>Morphogenesis | Variant contact sheet</title>',
        """<style>
        *{box-sizing:border-box}body{background:#141917;color:#dce2dd;font:15px system-ui,sans-serif;margin:0;padding:24px;max-width:1600px;margin-inline:auto}
        h1{font-size:1.35rem;margin:0 0 8px;font-weight:550}
        p{color:#a9b6ae;margin:0 0 20px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:16px}
        article{border:1px solid #394740;background:#1b2420;padding:10px;min-width:0;border-radius:6px}
        img,.pending{width:100%;aspect-ratio:1;display:block;background:#262e2a;object-fit:contain}
        .pending{display:grid;place-items:center;color:#a9b6ae}
        h2{font-size:1rem;margin:12px 0 4px;font-weight:550}
        small{display:block;color:#a9b6ae;overflow-wrap:anywhere}
        a{color:#b0dbbc}details{margin-top:8px;color:#a9b6ae}code{overflow-wrap:anywhere;font-size:.8rem}footer{margin-top:16px;font-size:.85rem;color:#a9b6ae}
        </style></head><body>""",
        '<h1>Variant contact sheet</h1>',
        f'<p>{complete} of {len(entries)} previews · {size} × {size} · {samples} samples</p>',
        '<main>',
    ]
    for entry in entries:
        title=html.escape(entry["generator"].replace("_"," ").title())
        name=html.escape(entry["name"])
        recipe=html.escape(relative_url(entry["recipe"],sheet),quote=True)
        image=html.escape(relative_url(entry["image"],sheet),quote=True)
        page.append("<article>")
        if entry["ready"]:
            page.append(f'<a href="{image}"><img src="{image}" alt="{title}, seed {entry["seed"]}"></a>')
        else:
            page.append('<div class="pending">Preview pending</div>')
        page.extend([
            f'<h2>{title} · {entry["seed"]}</h2>',
            f'<small>{name}</small>',
            f'<a href="{recipe}">Recipe JSON</a>',
            '<details><summary>Export command</summary><code>'
            f'./scripts/blender-run experiments/assets/variants.py --recipe '
            f'manifests/variants/{name}.json --preview 1</code></details>',
            '</article>'
        ])
    page.extend(['</main>','<footer>Click a preview to open the image. Use its recipe JSON to export or render the selected variant.</footer>',
                 '</body></html>'])
    temp=sheet.with_suffix(".tmp")
    temp.write_text("\n".join(page)+"\n",encoding="utf-8")
    temp.replace(sheet)
