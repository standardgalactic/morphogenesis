"""Rank and select a diverse subset of a local machine catalogue."""
import argparse
from collections import Counter
from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
from time import monotonic

from .composition import compile_graph,compile_scene
from .generate import fingerprint,GEOMETRY_KINDS
from .morphology import graph_descriptors,multiset_distance,spatial_metrics


PROFILES={
    "balanced":dict(complexity=.25,hierarchy=.20,variety=.25,motion=.15,regularity=.05,economy=.10),
    "elaborate":dict(complexity=.40,hierarchy=.25,motion=.25,variety=.10),
    "economical":dict(economy=.55,variety=.20,hierarchy=.15,regularity=.10),
    "compact":dict(packing=.55,economy=.25,variety=.20),
}
METRICS=("complexity","hierarchy","variety","motion","regularity","economy","packing")


@dataclass(frozen=True)
class Descriptor:
    name: str
    digest: str
    validation: str
    raw: dict
    metrics: dict
    structure: Counter
    parameters: Counter


def bounded_int(x,lo,hi,label):
    if type(x) is not int or not lo<=x<=hi:
        raise ValueError(f"Invalid {label}")
    return x


def describe(entry,*,measure_spatial=False):
    recipe=entry["recipe"]
    stations,plan=compile_graph(recipe)
    digest=fingerprint(recipe)
    if entry["sha256"]!=digest or entry["plan"]!=plan:
        raise ValueError(f"Stale fingerprint or animation plan: {recipe['name']}")
    validation=entry["validation"]
    if validation not in ("planned","mesh_and_motion"):
        raise ValueError("Unknown validation level")
    bound=entry["geometry_upper_bound"]
    counts=entry["geometry"] if validation=="mesh_and_motion" else bound
    parts=bounded_int(counts["parts"],1,120,"part count")
    vertices=bounded_int(counts["vertices"],1,100000,"vertex count")
    faces=bounded_int(counts["faces"],1,100000,"face count")
    if parts!=bound["parts"] or vertices>bound["vertices"] or faces>bound["faces"]:
        raise ValueError("Geometry counts disagree with estimated bounds")
    channels=bounded_int(bound["channels"],1,240,"channel count")
    poses=bounded_int(bound["pose_records"],1,120*241,"pose record count")
    raw,structure,params=graph_descriptors(recipe)
    station_count=len(stations)
    keys=plan["keys"]
    raw.update(stations=station_count,parts=parts,vertices=vertices,faces=faces,
               channels=channels,pose_records=poses,keys=keys,
               driver_turns=plan["driver_turns"],duration_seconds=plan["duration_seconds"])
    metrics=dict(complexity=.5*(parts/120+vertices/100000),
                 hierarchy=raw["depth"]/12,
                 variety=raw["families"]/len(GEOMETRY_KINDS),
                 motion=channels/240,
                 regularity=raw["regularity"],
                 economy=1-(vertices/100000+poses/(120*241)+keys/241)/3)
    spatial=entry.get("spatial")
    if spatial is None and measure_spatial and validation=="mesh_and_motion":
        scene=compile_scene(recipe)
        if scene["totals"]!=counts:
            raise ValueError(f"Recompiled counts disagree: {recipe['name']}")
        spatial=spatial_metrics(scene)
    if spatial is not None:
        if validation!="mesh_and_motion":
            raise ValueError("Planned entry cannot claim spatial measurements")
        packing=spatial["packing"]
        if not isinstance(packing,(int,float)) or not isfinite(packing) or not 0<=packing<=1:
            raise ValueError("Invalid packing measurement")
        metrics["packing"]=packing
        raw["spatial"]=spatial
    return Descriptor(recipe["name"],digest,validation,raw,metrics,structure,params)


def weights_for(profile="balanced",custom=None):
    if profile not in PROFILES:
        raise ValueError("Unknown scoring profile")
    weights=dict(PROFILES[profile] if custom is None else custom)
    if (not weights or any(k not in METRICS or type(w) not in (int,float)
                           or not isfinite(w) or not 0<=w<=100 for k,w in weights.items())
            or not sum(weights.values())):
        raise ValueError("Weights must be valid nonnegative finite values; at least one positive")
    total=sum(weights.values())
    return {k:weights[k]/total for k in sorted(weights) if weights[k]>0}


def quality(descriptor,weights):
    missing=set(weights)-descriptor.metrics.keys()
    if missing:
        raise ValueError(f"{descriptor.name}: measurements missing: {', '.join(sorted(missing))}; "
                         "for packing use a new validated catalogue or --measure-spatial")
    return sum(descriptor.metrics[k]*w for k,w in weights.items())


def distance(a,b):
    return .70*multiset_distance(a.structure,b.structure)+.30*multiset_distance(a.parameters,b.parameters)


def select(descriptors,count,weights,diversity=.45):
    """Greedy max-min diversity mixed with normalized objective quality."""
    if type(count) is not int or not 1<=count<=len(descriptors)<=32:
        raise ValueError("Selection count must be within the available 1–32 candidates")
    if not isfinite(diversity) or not 0<=diversity<=1:
        raise ValueError("Diversity must lie in [0,1]")
    if len({d.digest for d in descriptors})!=len(descriptors) or len({d.name for d in descriptors})!=len(descriptors):
        raise ValueError("Duplicate candidate names or fingerprints")
    scores={d.digest:quality(d,weights) for d in descriptors}
    ranked=sorted(descriptors,key=lambda d:(-scores[d.digest],d.digest))
    def record(d):
        return dict(name=d.name,sha256=d.digest,quality=scores[d.digest],
                    validation=d.validation,metrics=d.metrics,raw=d.raw)
    ranking=[record(d) for d in ranked]
    chosen=[]
    remaining=ranked[:]
    nearest={d.digest:1. for d in ranked}
    selection=[]
    for i in range(count):
        def utility(d):
            q=scores[d.digest]
            return q if not chosen else (1-diversity)*q+diversity*nearest[d.digest]
        d=min(remaining,key=lambda x:(-utility(x),-scores[x.digest],x.digest))
        item=record(d)
        item.update(selection_score=utility(d),nearest_distance=nearest[d.digest] if chosen else None)
        selection.append(item)
        chosen.append(d)
        remaining.remove(d)
        for other in remaining:
            nearest[other.digest]=min(nearest[other.digest],distance(d,other))
    return dict(version=1,weights=weights,diversity=diversity,
                candidates=len(descriptors),ranking=ranking,selected=selection)


def catalogue_descriptors(catalogue,*,allow_planned=False,measure_spatial=False,progress=None):
    if catalogue.get("version")!=1:
        raise ValueError("Unsupported catalogue version")
    entries=catalogue["accepted"]
    if not isinstance(entries,list) or not 1<=len(entries)<=32:
        raise ValueError("Catalogue must contain 1–32 accepted recipes")
    levels={e["validation"] for e in entries}
    if levels!={"mesh_and_motion"} and not (allow_planned and levels=={"planned"}):
        raise ValueError("Use validated candidates, or explicitly --allow-planned for a plan-only catalogue")
    result=[]
    for i,e in enumerate(entries,1):
        result.append(describe(e,measure_spatial=measure_spatial))
        if progress:
            progress(i,len(entries),result[-1].name)
    return result


def parse_weights(values):
    if not values:
        return None
    weights={}
    for v in values:
        name,sep,number=v.partition("=")
        if not sep or name in weights:
            raise ValueError("Use unique --weight metric=number values")
        weights[name]=float(number)
    return weights


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue",type=Path)
    parser.add_argument("--count",type=int,default=6)
    parser.add_argument("--profile",choices=PROFILES,default="balanced")
    parser.add_argument("--weight",action="append",metavar="METRIC=VALUE",help="Replace profile with custom weights")
    parser.add_argument("--diversity",type=float,default=.45)
    parser.add_argument("--allow-planned",action="store_true")
    parser.add_argument("--measure-spatial",action="store_true",
                        help="Recompile validated entries lacking stored packing measurements")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    start=monotonic()
    try:
        path=args.output or args.catalogue.with_name("selection.json")
        if path.exists():
            raise ValueError("Output already exists; choose a new --output")
        if args.catalogue.stat().st_size>2*1024*1024:
            raise ValueError("Catalogue exceeds 2 MiB")
        cat=json.loads(args.catalogue.read_text())
        weights=weights_for(args.profile,parse_weights(args.weight))
        if not 1<=args.count<=32 or not isfinite(args.diversity) or not 0<=args.diversity<=1:
            raise ValueError("Count 1–32 and diversity 0–1 required")
        if not isinstance(cat.get("accepted"),list) or args.count>len(cat["accepted"]):
            raise ValueError("Selection count exceeds available candidates")
        def progress(i,total,name):
            elapsed=monotonic()-start
            if args.measure_spatial:
                print(f"[{i}/{total}] {name}; elapsed={elapsed:.2f}s ETA={elapsed/i*(total-i):.1f}s",flush=True)
        descriptors=catalogue_descriptors(cat,allow_planned=args.allow_planned,
                                          measure_spatial=args.measure_spatial,progress=progress)
        result=select(descriptors,args.count,weights,args.diversity)
        result.update(source_catalogue=str(args.catalogue),
                      profile=args.profile if args.weight is None else "custom",
                      physical_connections_verified=False)
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open("x") as f:
            json.dump(result,f,indent=2,allow_nan=False)
            f.write("\n")
        print(f"{'Recipe':24} {'Quality':>8} {'Novelty':>8} {'Keys':>5} {'Parts':>5}")
        for e in result["selected"]:
            novelty="-" if e["nearest_distance"] is None else f"{e['nearest_distance']:.3f}"
            print(f"{e['name']:24} {e['quality']:8.3f} {novelty:>8} {e['raw']['keys']:5} {e['raw']['parts']:5}")
        print(f"Selected {args.count}/{len(descriptors)} in {monotonic()-start:.3f}s; {path}",flush=True)
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    main()
