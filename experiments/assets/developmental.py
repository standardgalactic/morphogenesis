"""Export a developmental stage and optionally render one studio preview."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from morphogenesis.developmental.grammar import build_asset
from morphogenesis.developmental.environment import build_conditioned
from morphogenesis.backends.blender import clear_scene,create_mesh,save_blend,export_glb
from experiments.assets.phyllotaxis import material,render

COLORS={
    "axis":(.25,.12,.042),
    "lateral":(.22,.36,.09),
    "tip":(.39,.56,.16),
    "flower":(.96,.42,.075),
    "bud":(.55,.72,.20),
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe",type=Path)
    parser.add_argument("--stage",type=int)
    parser.add_argument("--environment",type=Path)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32:
        parser.error("Preview budget exceeded")
    tick=perf_counter()
    if args.recipe.stat().st_size>16384:
        parser.error("Recipe exceeds 16 KiB")
    recipe=json.loads(args.recipe.read_text())
    print("Predicting growth and verifying mesh...",flush=True)
    environment=None
    if args.environment:
        if args.stage is not None:
            parser.error("Conditioned export currently supports completed growth only")
        if args.environment.stat().st_size>16384:
            parser.error("Environment exceeds 16 KiB")
        environment=json.loads(args.environment.read_text())
        asset,report=build_conditioned(recipe,environment)
        plan={}
        name=f"{recipe['name']}-{environment['name']}"
    else:
        asset,plan,report=build_asset(recipe,args.stage)
        name=recipe["name"] if args.stage is None else f"{recipe['name']}-stage{args.stage}"
    clear_scene()
    obj=create_mesh(name,asset.vertices,asset.faces)
    names=sorted(set(asset.materials))
    slots={key:i for i,key in enumerate(names)}
    for key in names:
        obj.data.materials.append(material(key,COLORS[key],.48))
    for poly,key in zip(obj.data.polygons,asset.materials):
        poly.material_index=slots[key]
        poly.use_smooth=True
    obj["developmental_stage"]=report.get("stage",report.get("stages",[{"age":0}])[-1]["age"])
    obj["branch_count"]=report["branches"]
    assets=ROOT/"assets"/"developmental"
    manifests=ROOT/"manifests"/"developmental"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{name}.blend",assets/f"{name}.glb"
    save_blend(blend)
    export_glb(glb)
    manifest=dict(recipe=recipe,environment_recipe=environment,prediction={k:v for k,v in plan.items() if k!="nodes"},
                  **{**report,"vertices":len(asset.vertices),"faces":len(asset.faces)},
                  blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size)
    (manifests/f"{name}.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(f"Exported {name}: {len(asset.vertices)} vertices, {len(asset.faces)} faces; "
          f"{perf_counter()-tick:.3f}s",flush=True)
    if args.preview:
        render("pinecone",obj,args.size,args.samples,identifier=name,folder="developmental")
    print(f"Total elapsed: {perf_counter()-tick:.3f}s",flush=True)


if __name__=="__main__":
    main()
