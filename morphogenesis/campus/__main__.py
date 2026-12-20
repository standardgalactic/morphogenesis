"""Plan a local university and optionally build selected existing viewer scenes."""
import argparse
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from time import perf_counter

from morphogenesis.corpus.index import read_corpus
from .planning import plan_campus, building_records, campus_manifest

ROOT=Path(__file__).resolve().parents[2]


def payload(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"))


def write_json(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def viewer_files():
    directory=ROOT/"viewer"
    return [directory/"index.html",*(p for p in sorted(directory.glob("*.js"))
                                      if p.name!="scene.js")]


def source_revision(files):
    paths=[*files,*sorted((ROOT/"morphogenesis").rglob("*.py"))]
    if len(paths)>1024 or sum(p.stat().st_size for p in paths)>16*1024*1024:
        raise ValueError("Source fingerprint budget exceeded")
    digest=sha256()
    for path in paths:
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def revision(records,namespace,source_digest):
    return sha256(payload([records,namespace,source_digest]).encode("utf-8")).hexdigest()[:12]


def build_scene(output,building,records,namespace,files,rev,seconds):
    parent=output/"buildings"
    parent.mkdir(parents=True,exist_ok=True)
    target=parent/f"{building.identifier}-{rev}"
    if target.is_dir():
        if (target/"scene.js").is_file() and (target/"index.html").is_file():
            print(f"  Already built: {building.title}",flush=True)
            return
        raise ValueError(f"Incomplete existing build: {target}")
    start=perf_counter()
    with tempfile.TemporaryDirectory(prefix=".campus-",dir=parent) as temp:
        stage=Path(temp)
        source=stage/"records.json"
        write_json(source,records)
        command=[sys.executable,"-m","morphogenesis.viewer",str(source),
                 "--namespace",namespace,"--layout","wings","--room-capacity","30",
                 "--shelf-capacity","15","--output",str(stage/"scene.js")]
        subprocess.run(command,cwd=ROOT,check=True,timeout=seconds)
        source.unlink()
        for file in files:
            shutil.copy2(file,stage/file.name)
        html=stage/"index.html"
        text=html.read_text(encoding="utf-8")
        marker='<div class="viewer-toolbar">'
        back='<a href="../../index.html" style="pointer-events:auto;background:#202b24;color:#d7e5d9;border:1px solid #52665a;padding:10px;text-decoration:none">Campus</a>'
        if marker not in text:
            raise ValueError("Viewer toolbar not found; install Spatial Navigation first")
        html.write_text(text.replace(marker,marker+back,1),encoding="utf-8")
        if not (stage/"scene.js").is_file():
            raise ValueError("Viewer scene was not created")
        stage.rename(target)
    print(f"  Built {building.title}: {perf_counter()-start:.3f}s",flush=True)


def hub(output,buildings,revisions):
    # A schematic campus site plan. Interior footprints are not the
    # exterior building envelope, and the plan has no collision model.
    height=max(30.,max(b.y for b in buildings)+20)
    shapes=[]
    rows=[]
    for b in buildings:
        rev=revisions[b.identifier]
        relative=f"buildings/{b.identifier}-{rev}/index.html"
        ready=(output/relative).is_file() and (output/relative).with_name("scene.js").is_file()
        title=escape(b.title)
        # Coordinates use a conceptual uniform site plot, not actual interiors.
        rect=f'<rect x="{b.x-b.width/2}" y="{b.y-b.depth/2}" width="{b.width}" height="{b.depth}" rx=".4"/>'
        short=escape(b.title if len(b.title)<=15 else b.title[:14]+"…")
        label=(f'<text x="{b.x}" y="{b.y-.5}">{short}</text>'
               f'<text x="{b.x}" y="{b.y+1.7}">{len(b.keys)} books</text>')
        if ready:
            shapes.append(f'<a href="{relative}" aria-label="{title}">{rect}{label}<title>{title}</title></a>')
            entry=f'<a href="{relative}">{title}</a>'
        else:
            shapes.append(f'<g class="unbuilt">{rect}{label}<title>{title} — not built</title></g>')
            entry=title+' <small>Not built</small>'
        rows.append(f'<tr><td>{entry}</td><td>{len(b.keys)}</td><td><code>{b.identifier}</code></td></tr>')
    exterior = ('<p><a href="outdoors/index.html">Walk through the campus</a></p>'
                if (output/"outdoors/index.html").is_file() else "")
    html=f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Morphogenesis University</title>
<style>
*{{box-sizing:border-box}} body{{background:#111714;color:#d7e5d9;font:14px monospace;margin:0;padding:24px}}
h1{{font-weight:normal;font-size:24px}} a{{color:#b6e0bc}} main{{display:grid;grid-template-columns:minmax(240px,1fr) minmax(300px,2fr);gap:24px;max-width:1100px;margin:auto}}
svg{{width:100%;height:min(70vh,700px);border:1px solid #405146;background:#101712}} rect{{fill:#274535;stroke:#a6c3ad;stroke-width:.15}}
.unbuilt rect{{fill:#29312d;stroke:#718378}} text{{fill:#e6ebdd;text-anchor:middle;font-size:1.13px;pointer-events:none}} .avenue{{fill:#16281e;stroke:#628073}}
table{{width:100%;border-collapse:collapse}} td,th{{text-align:left;padding:10px 6px;border-bottom:1px solid #405146;overflow-wrap:anywhere}}
small{{color:#94a79b}} code{{font-size:11px}} @media(max-width:720px){{main{{display:block}}svg{{height:48vh}} body{{padding:14px}}}}
</style>
<h1>Morphogenesis University</h1>
<p>{sum(len(b.keys) for b in buildings)} works · {len(buildings)} buildings</p>
{exterior}
<main><section>
<svg viewBox="-19 -10 38 {height}" role="img" aria-label="Schematic university site plan">
<rect class="avenue" x="-2" y="-10" width="4" height="{height}"/>{''.join(shapes)}
</svg><p><small>Conceptual plot plan. Select a built building to enter its library.</small></p>
</section><section><table><thead><tr><th>Building</th><th>Books</th><th>Build identifier</th></tr></thead><tbody>{''.join(rows)}</tbody></table></section></main></html>"""
    (output/"index.html").write_text(html,encoding="utf-8")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index")
    parser.add_argument("--output",default="manifests/university")
    parser.add_argument("--namespace",default="flyxion")
    parser.add_argument("--capacity",type=int,default=60)
    parser.add_argument("--build",action="append",default=[],metavar="BUILDING_ID",
                        help="Build selected building; repeat at most three times")
    parser.add_argument("--seconds-per-building",type=int,default=15)
    args=parser.parse_args()
    if not 1<=args.seconds_per_building<=30 or len(args.build)>3:
        parser.error("At most three buildings, 1–30 seconds per building")
    try:
        index=read_corpus(args.index)
        buildings,links=plan_campus(index,args.capacity)
        ids={b.identifier for b in buildings}
        if set(args.build)-ids:
            raise ValueError("Unknown building ID; run without --build to list IDs")
        files=viewer_files()
        if args.build and '<div class="viewer-toolbar">' not in files[0].read_text(encoding="utf-8"):
            raise ValueError("Viewer toolbar not found; install Spatial Navigation first")
        source_digest=source_revision(files)
        output=Path(args.output).resolve()
        output.mkdir(parents=True,exist_ok=True)
        revisions={}
        records={}
        for b in buildings:
            records[b.identifier]=building_records(index,b)
            revisions[b.identifier]=revision(records[b.identifier],args.namespace,source_digest)
            print(f"{b.identifier}  {len(b.keys):3d}  {b.title}",flush=True)
        manifest=campus_manifest(index,buildings,links)
        manifest["revisions"]=revisions
        write_json(output/"campus.json",manifest)
        hub(output,buildings,revisions)
        for i,identifier in enumerate(dict.fromkeys(args.build),1):
            b=next(b for b in buildings if b.identifier==identifier)
            print(f"[{i}/{len(set(args.build))}] {b.title} (timeout {args.seconds_per_building}s)",flush=True)
            build_scene(output,b,records[identifier],args.namespace,files,revisions[identifier],args.seconds_per_building)
            hub(output,buildings,revisions)
        print(f"Campus: {output/'index.html'}",flush=True)
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        parser.exit(1,f"Campus rejected: {exc}\n")


if __name__=="__main__":
    main()
