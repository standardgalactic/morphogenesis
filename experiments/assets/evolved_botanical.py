"""Export one independently evolved botanical recipe, optionally render a still."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

from morphogenesis.botanical.evolution import build_asset
from morphogenesis.backends.blender import save_blend,export_glb
from experiments.assets.phyllotaxis import build,render


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe",type=Path)
    parser.add_argument("--preview",action="store_true")
    parser.add_argument("--size",type=int,default=384)
    parser.add_argument("--samples",type=int,default=16)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    if not 128<=args.size<=512 or not 1<=args.samples<=32 or args.recipe.stat().st_size>16384:
        parser.error("Recipe or preview budget exceeded")
    start=perf_counter()
    recipe=json.loads(args.recipe.read_text())
    asset=build_asset(recipe)
    family,name=recipe["family"],recipe["name"]
    print(f"Building {name}: {family}, {asset.organs} organs, {len(asset.vertices)} vertices",flush=True)
    obj,report=build(family,asset=asset,identifier=name)
    del obj["golden_angle_degrees"]
    obj["divergence_degrees"]=recipe["divergence"]
    assets=ROOT/"assets/botanical-evolution"
    manifests=ROOT/"manifests/botanical-evolution"
    assets.mkdir(parents=True,exist_ok=True)
    manifests.mkdir(parents=True,exist_ok=True)
    blend,glb=assets/f"{name}.blend",assets/f"{name}.glb"
    save_blend(blend)
    export_glb(glb)
    (manifests/f"{name}.json").write_text(json.dumps(dict(recipe=recipe,topology=report,
        blend_bytes=blend.stat().st_size,glb_bytes=glb.stat().st_size,intersection_free_verified=False),
        indent=2)+"\n")
    print(f"Exported {name} in {perf_counter()-start:.3f}s",flush=True)
    if args.preview:
        render(family,obj,args.size,args.samples,identifier=name,folder="botanical-evolution")
    print(f"Total elapsed: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()
