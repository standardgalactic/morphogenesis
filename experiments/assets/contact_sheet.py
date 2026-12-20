"""Render a bounded set of variants and write a resumable local contact sheet."""

import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from morphogenesis.geometry.variants import FAMILIES,MAX_SEED,sample_recipe,construct,recipe_id
from morphogenesis.rendering.contact_sheet import MAX_PREVIEWS,sheet_id,valid_preview,write_sheet
from morphogenesis.topology.analysis import analyze_topology
from experiments.assets.variants import build,preview


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family",choices=FAMILIES)
    parser.add_argument("--generator")
    parser.add_argument("--seed",type=int)
    parser.add_argument("--count",type=int)
    parser.add_argument("--recipe",type=Path,action="append")
    parser.add_argument("--size",type=int,default=192)
    parser.add_argument("--samples",type=int,default=4)
    parser.add_argument("--refresh",action="store_true")
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
    if not 128<=args.size<=256 or not 1<=args.samples<=8:
        parser.error("Contact sheet budget: 128–256 pixels and 1–8 samples")
    if args.recipe:
        if any(x is not None for x in (args.family,args.generator,args.seed,args.count)):
            parser.error("--recipe cannot be combined with a sampled batch")
        if len(args.recipe)>MAX_PREVIEWS or any(p.stat().st_size>65536 for p in args.recipe):
            parser.error("Recipe count or size exceeds budget")
        recipes=[json.loads(p.read_text()) for p in args.recipe]
    else:
        count=8 if args.count is None else args.count
        seed=42 if args.seed is None else args.seed
        if not 1<=count<=MAX_PREVIEWS or not 0<=seed<=MAX_SEED-count+1:
            parser.error("Count or seed budget exceeded")
        try:
            recipes=[sample_recipe(args.family or "vessel",seed+i,args.generator) for i in range(count)]
        except ValueError as error:
            parser.error(str(error))
    # Validate before writing files or rendering.
    meshes=[construct(recipe) for recipe in recipes]
    names=[recipe_id(recipe) for recipe in recipes]
    if len(set(names))!=len(names):
        parser.error("Duplicate recipe in contact sheet")
    manifest=ROOT/"manifests"/"variants"
    renders=ROOT/"renders"/"variants"
    manifest.mkdir(parents=True,exist_ok=True)
    entries=[]
    for recipe,name in zip(recipes,names):
        path=manifest/f"{name}.json"
        path.write_text(json.dumps(recipe,indent=2)+"\n")
        image=renders/f"{name}-{args.size}-s{args.samples}.png"
        entries.append({"name":name,"generator":recipe["generator"],"seed":recipe["seed"],
                        "recipe":path,"image":image,
                        "ready":not args.refresh and valid_preview(image,args.size)})
    label=recipes[0]["family"] if all(r["family"]==recipes[0]["family"] for r in recipes) else "mixed"
    sheet=renders/"sheets"/f"{label}-{sheet_id(names,args.size,args.samples)}.html"
    write_sheet(sheet,entries,args.size,args.samples)
    # Publish the entry point as soon as the partially populated sheet exists.
    latest=renders/"sheets"/"latest.html"
    latest.write_text(f'<!doctype html><meta charset="utf-8"><title>Latest contact sheet</title>'
                      f'<meta http-equiv="refresh" content="0; url={sheet.name}">'
                      f'<a href="{sheet.name}">Open latest contact sheet</a>\n')
    print(f"Contact sheet: {sheet.relative_to(ROOT)}",flush=True)
    pending=sum(not e["ready"] for e in entries)
    print(f"{pending} renders needed out of {len(entries)} · {args.size}x{args.size}, "
          f"{args.samples} samples each",flush=True)
    start=perf_counter()
    completed=0
    for i,(recipe,mesh,entry) in enumerate(zip(recipes,meshes,entries),1):
        if entry["ready"]:
            print(f"[{i}/{len(entries)}] Cached {entry['name']}",flush=True)
            continue
        print(f"[{i}/{len(entries)}] Rendering {entry['name']}...",flush=True)
        tick=perf_counter()
        report=analyze_topology(mesh.vertices,mesh.faces)
        if not(report["closed"] and report["orientable"] and
               report["connected_components"]==mesh.components):
            raise ValueError("Invalid variant topology")
        obj=build(recipe,mesh,entry["name"])
        preview(recipe,obj,entry["name"],args.size,args.samples)
        if not valid_preview(entry["image"],args.size):
            raise RuntimeError("Preview output missing or incomplete")
        entry["ready"]=True
        completed+=1
        write_sheet(sheet,entries,args.size,args.samples)
        eta=(perf_counter()-start)/completed*(pending-completed)
        print(f"[{i}/{len(entries)}] {perf_counter()-tick:.3f}s, batch ETA {eta:.1f}s",flush=True)
    print(f"Complete: {sheet.relative_to(ROOT)}\n"
          f"Open: {latest.relative_to(ROOT)}\nTotal: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()
