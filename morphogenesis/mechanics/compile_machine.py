"""Compile a local JSON recipe to a portable mesh and motion package."""
import argparse
import json
from pathlib import Path
from time import perf_counter
from .composition import compile_graph, compile_scene


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe",type=Path)
    parser.add_argument("--output",type=Path)
    parser.add_argument("--plan",action="store_true",help="Validate graph without producing geometry")
    args=parser.parse_args()
    start=perf_counter()
    try:
        if args.recipe.stat().st_size>65536:
            raise ValueError("Recipe exceeds 64 KiB")
        recipe=json.loads(args.recipe.read_text())
        stations,plan=compile_graph(recipe)
        print(json.dumps(plan),flush=True)
        for s in stations:
            print(f"{s.name}: {s.kind} <- {s.source}; output winding {s.output_winding}",flush=True)
        if not args.plan:
            scene=compile_scene(recipe,progress=lambda name,parts,i,total:
                print(f"[{i}/{total}] {name}: {parts} parts",flush=True))
            path=args.output or Path("manifests/mechanics")/f"{scene['name']}.machine.json"
            path.parent.mkdir(parents=True,exist_ok=True)
            data=json.dumps(scene,separators=(",",":"),allow_nan=False)
            path.write_text(data+"\n")
            print(f"{scene['totals']} -> {path} ({len(data)} bytes)",flush=True)
        print(f"Elapsed: {perf_counter()-start:.3f}s",flush=True)
    except (OSError,ValueError,TypeError,ArithmeticError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    main()
