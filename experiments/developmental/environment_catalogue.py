"""Bounded comparison of a fixed developmental genome across environments."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from morphogenesis.developmental.environment import build_conditioned


def read(path):
    if path.stat().st_size>16384:
        raise ValueError("Input exceeds 16 KiB")
    return json.loads(path.read_text())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recipe",type=Path,default=ROOT/"configurations/developmental/floral_tree.json")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    recipe=read(args.recipe)
    folder=ROOT/"configurations/developmental/environments"
    names=("open","east_light","west_light","canopy","crowded")
    reports=[]
    start=perf_counter()
    for i,name in enumerate(names,1):
        tick=perf_counter()
        print(f"[{i}/{len(names)}] {name}...",flush=True)
        _,r=build_conditioned(recipe,read(folder/f"{name}.json"))
        reports.append(r)
        eta=(perf_counter()-start)/i*(len(names)-i)
        print(f"  branches={r['branches']} buds={r['buds']} retired={r['rejected_resource']} "
              f"mean x={r['tip_centroid'][0]:.4f} time={perf_counter()-tick:.3f}s ETA={eta:.2f}s",flush=True)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(dict(recipe=recipe,reports=reports),indent=2,allow_nan=False)+"\n")
    print(f"Total: {perf_counter()-start:.3f}s",flush=True)


if __name__=="__main__":
    main()
