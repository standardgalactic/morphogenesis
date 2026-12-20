"""Evolutionary phyllotaxis using the domain-independent search engine."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from math import atan2, hypot, isfinite, pi, tau
from pathlib import Path
import random
import re
from time import monotonic

from morphogenesis.evolutionary_search import evolve
from morphogenesis.geometry.phyllotaxis import BOTANICAL
from morphogenesis.topology.analysis import analyze_topology

COUNTS={"jade_rosette":(24,96),"pinecone":(48,144),
        "sunflower":(80,240),"spherical_bud":(64,192)}
FAMILIES=tuple(sorted(COUNTS))
TRAITS={"divergence":(120.,155.),"organ_scale":(.70,1.30),"height_scale":(.70,1.40)}
PROFILES={
    "balanced":dict(uniformity=.35,spread=.20,abundance=.15,shape_balance=.20,economy=.10),
    "compact":dict(shape_balance=.50,uniformity=.25,economy=.25),
    "abundant":dict(abundance=.45,uniformity=.25,spread=.20,economy=.10),
}


def validate(recipe):
    fields={"version","name","family","count",*TRAITS}
    if not isinstance(recipe,dict) or set(recipe)!=fields or type(recipe["version"]) is not int or recipe["version"]!=1:
        raise ValueError("Invalid botanical recipe schema")
    if not isinstance(recipe["name"],str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",recipe["name"]):
        raise ValueError("Invalid botanical name")
    family=recipe["family"]
    if not isinstance(family,str) or family not in COUNTS:
        raise ValueError("Unknown botanical family")
    lo,hi=COUNTS[family]
    if type(recipe["count"]) is not int or not lo<=recipe["count"]<=hi:
        raise ValueError("Organ count outside family budget")
    for k,(lo,hi) in TRAITS.items():
        v=recipe[k]
        if type(v) not in (int,float) or not isfinite(v) or not lo<=v<=hi:
            raise ValueError(f"{k} outside [{lo},{hi}]")


def predict(recipe):
    """Exact vertex/face counts for the current fixed-resolution templates."""
    validate(recipe)
    family,n=recipe["family"],recipe["count"]
    # spindle: (levels-1)*sides+2 vertices; levels*sides faces.
    if family=="jade_rosette":
        v,f=110+112*n,120+120*n
    elif family in ("pinecone","spherical_bud"):
        v,f=610+112*n,640+120*n
    else:
        v,f=722+72*n+112*34,768+80*n+120*34
    return dict(vertices=v,faces=f,organs=n+(34 if family=="sunflower" else 0))


def build_asset(recipe,max_vertices=30000,max_faces=30000):
    expected=predict(recipe)
    if expected["vertices"]>max_vertices or expected["faces"]>max_faces:
        raise ValueError("Predicted botanical mesh exceeds budget")
    asset=BOTANICAL[recipe["family"]](recipe["count"],recipe["divergence"]*pi/180)
    if (len(asset.vertices),len(asset.faces),asset.organs)!=(expected["vertices"],expected["faces"],expected["organs"]):
        raise RuntimeError("Botanical template counts changed")
    scale=recipe["organ_scale"]
    for first,last,material in asset.component_ranges[1:]:
        # A closed spindle's last two vertices are its root and tip.
        # Scale leaves around their root and seed ellipsoids around center.
        root,tip=asset.vertices[last-2:last]
        anchor=tuple((a+b)/2 for a,b in zip(root,tip)) if material in ("seed","seed_dark") else root
        for i in range(first,last):
            asset.vertices[i]=tuple(a+scale*(x-a) for a,x in zip(anchor,asset.vertices[i]))
    floor=min(v[2] for v in asset.vertices)
    stretch=recipe["height_scale"]
    asset.vertices=[(x,y,(z-floor)*stretch) for x,y,z in asset.vertices]
    return asset


def measure(asset):
    """Phenotype descriptors; no collision or living-plant simulation."""
    v=asset.vertices
    ext=[max(p[i] for p in v)-min(p[i] for p in v) for i in range(3)]
    width=max(ext[:2])
    height=ext[2]
    radius=max(hypot(x,y) for x,y,z in v)
    bins=[0]*12
    radial=[]
    for first,last,_ in asset.component_ranges[1:]:
        points=v[first:last]
        x=sum(p[0] for p in points)/len(points)
        y=sum(p[1] for p in points)/len(points)
        r=hypot(x,y)
        if r>1e-12:
            bins[int((atan2(y,x)%tau)*12/tau)%12]+=1
        radial.append(r)
    total=sum(bins)
    uniformity=1-sum(abs(n/total-1/12) for n in bins)/2 if total else 0.
    metrics=dict(uniformity=uniformity,spread=sum(radial)/(len(radial)*radius),
                 abundance=asset.organs/274,shape_balance=2*min(width,height)/(width+height),
                 economy=1-len(v)/30000)
    return dict(width=width,height=height,radial_extent=radius,azimuth_bins=bins,metrics=metrics)


def evaluate(recipe,weights,max_vertices=30000,max_faces=30000):
    asset=build_asset(recipe,max_vertices,max_faces)
    if not all(isfinite(x) for p in asset.vertices for x in p):
        raise ValueError("Nonfinite botanical geometry")
    report=analyze_topology(asset.vertices,asset.faces)
    if not (report["closed"] and report["manifold"] and report["orientable"]
            and report["connected_components"]==asset.organs+1
            and report["euler_characteristic"]==2*(asset.organs+1)):
        raise ValueError("Invalid organ boundary")
    measured=measure(asset)
    score=sum(measured["metrics"][k]*w for k,w in weights.items())
    return dict(topology=report,organs=asset.organs,**measured,
                objective_quality=score,intersection_free_verified=False)


def identity(recipe):
    validate(recipe)
    data={k:v for k,v in recipe.items() if k!="name"}
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def seed_recipe(rng,family):
    lo,hi=COUNTS[family]
    return dict(version=1,name="candidate",family=family,count=rng.randint(lo,hi),
                divergence=round(rng.uniform(132,142),2),
                organ_scale=round(rng.uniform(.82,1.18),2),
                height_scale=round(rng.uniform(.82,1.18),2))


def mutate(recipe,rng,families,trait=None):
    child=deepcopy(recipe)
    allowed=["count",*TRAITS]+(["family"] if len(families)>1 else [])
    key=trait or rng.choice(allowed)
    if key not in allowed:
        raise ValueError("Mutation unavailable")
    before=child[key]
    event=dict(operation=key,before=before)
    if key=="family":
        child[key]=rng.choice([f for f in families if f!=before])
        lo,hi=COUNTS[child[key]]
        event["count_before"]=child["count"]
        child["count"]=rng.randint(lo,hi)
        event["count_after"]=child["count"]
    elif key=="count":
        lo,hi=COUNTS[child["family"]]
        moves=[d for d in (-16,-8,-4,4,8,16) if max(lo,min(hi,before+d))!=before]
        child[key]=max(lo,min(hi,before+rng.choice(moves)))
    else:
        lo,hi=TRAITS[key]
        steps=(-2.,-1.,1.,2.) if key=="divergence" else (-.10,-.05,.05,.10)
        moves=[d for d in steps if round(max(lo,min(hi,before+d)),2)!=before]
        child[key]=round(max(lo,min(hi,before+rng.choice(moves))),2)
    event["after"]=child[key]
    validate(child)
    return child,event


def distance(a,b):
    fa,fb=a["family"],b["family"]
    def count_fraction(g):
        lo,hi=COUNTS[g["family"]]
        return (g["count"]-lo)/(hi-lo)
    diffs=[abs(count_fraction(a)-count_fraction(b))]
    diffs.extend(abs(a[k]-b[k])/(hi-lo) for k,(lo,hi) in TRAITS.items())
    return .45*(fa!=fb)+.55*sum(diffs)/len(diffs)


def choose(pool,size,diversity):
    remaining=list(pool)
    chosen=[]
    while len(chosen)<size:
        def rank(r):
            score=r["evaluation"]["objective_quality"]
            novelty=min((distance(r["genome"],p["genome"]) for p in chosen),default=0.)
            utility=(1-diversity)*score+diversity*novelty if chosen else score
            return (-utility,-score,r["genotype"])
        r=min(remaining,key=rank)
        chosen.append(r)
        remaining.remove(r)
    return chosen


def run(*,seed=82,population=4,generations=3,offspring=3,max_attempts=72,
        families=FAMILIES,profile="balanced",diversity=.45,max_vertices=30000,max_faces=30000,
        seconds=20,progress=None,checkpoint=None):
    for label,value,lo,hi in (("seed",seed,0,2147483647),("population",population,1,8),
                            ("generations",generations,1,8),("offspring",offspring,1,8),
                            ("attempts",max_attempts,1,128),("max_vertices",max_vertices,1000,30000),
                            ("max_faces",max_faces,1000,30000)):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError(f"{label} outside [{lo},{hi}]")
    if not 0<seconds<=120 or not 0<=diversity<=1 or profile not in PROFILES:
        raise ValueError("Invalid time, diversity or profile")
    families=tuple(sorted(set(families)))
    if not families or any(f not in FAMILIES for f in families):
        raise ValueError("Unknown family")
    weights=PROFILES[profile]
    rng=random.Random(seed)
    schedule=list(families)
    rng.shuffle(schedule)
    start=monotonic()
    founders=[]
    seen=set()
    attempts=0
    while len(founders)<population and attempts<population*8 and monotonic()-start<seconds:
        family=schedule[len(founders)%len(schedule)]
        recipe=seed_recipe(rng,family)
        attempts+=1
        key=identity(recipe)
        if key in seen:
            if progress:
                progress(0,attempts,len(founders),population,monotonic()-start,"Duplicate founder",None)
            continue
        seen.add(key)
        try:
            report=evaluate(recipe,weights,max_vertices,max_faces)
        except ValueError as exc:
            if progress:
                progress(0,attempts,len(founders),population,monotonic()-start,str(exc),None)
            continue
        founders.append((recipe,report))
        if progress:
            progress(0,attempts,len(founders),population,monotonic()-start,None,{"genome":recipe,"evaluation":report})
    if len(founders)!=population:
        raise ValueError("Founder search exhausted; increase geometry/time budget")
    options=dict(families=families,profile=profile,weights=weights,diversity=diversity,
                 max_vertices=max_vertices,max_faces=max_faces,founder_attempts=attempts)
    def decorate(state):
        archive={r["id"]:r for r in state["records"]}
        history=[]
        for h in state["history"]:
            scores=[archive[i]["evaluation"]["objective_quality"] for i in h["population"]]
            history.append({**h,"best_quality":max(scores),"mean_quality":sum(scores)/len(scores)})
        return {**state,"history":history,"options":options,"intersection_free_verified":False}
    def rename(recipe,ordinal):
        return {**recipe,"name":f"flora_{seed}_{ordinal:03d}"}
    founder_elapsed=monotonic()-start
    remaining=seconds-founder_elapsed
    if remaining<=0:
        raise ValueError("Founder search used the time budget")
    def report_progress(g,a,d,t,elapsed,reason,child):
        if progress:
            progress(g,a,d,t,elapsed+founder_elapsed,reason,child)
    state=evolve(founders,seed=seed,generations=generations,offspring=offspring,max_attempts=max_attempts,
                 mutate=lambda g,r:mutate(g,r,families),evaluate=lambda g:evaluate(g,weights,max_vertices,max_faces),
                 identity=identity,choose=lambda pool,n:choose(pool,n,diversity),rename=rename,seconds=remaining,
                 progress=report_progress if progress else None,
                 checkpoint=(lambda s:checkpoint(decorate(s))) if checkpoint else None)
    return decorate(state)


def atomic_json(path,data):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(data,indent=2,allow_nan=False)+"\n")
    temp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key,default in (("seed",82),("population",4),("generations",3),("offspring",3),
                        ("max-attempts",72),("max-vertices",30000),("max-faces",30000)):
        parser.add_argument("--"+key,type=int,default=default)
    parser.add_argument("--families",nargs="+",choices=FAMILIES,default=FAMILIES)
    parser.add_argument("--profile",choices=PROFILES,default="balanced")
    parser.add_argument("--diversity",type=float,default=.45)
    parser.add_argument("--time-budget",type=float,default=20.)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    path=args.output or Path("manifests/botanical/evolution")/f"seed-{args.seed}"
    written=set()
    if path.exists():
        parser.error("Output already exists; choose another --output")
    print(f"Botanical population={args.population}, generations={args.generations}, children={args.offspring}; "
          f"soft budget={args.time_budget:g}s; no Blender",flush=True)
    def checkpoint(state):
        if not written:
            path.mkdir(parents=True,exist_ok=False)
        for r in state["records"]:
            name=r["genome"]["name"]
            if name not in written:
                atomic_json(path/f"{name}.json",r["genome"])
                written.add(name)
        atomic_json(path/"lineage.json",state)
        archive={r["id"]:r for r in state["records"]}
        atomic_json(path/"catalogue.json",dict(version=1,status=state["status"],
            accepted=[archive[i] for i in state["population"]],options=state["options"],
            rejected=dict(Counter(r["reason"] for r in state["rejected"]))))
    def progress(g,attempt,done,target,elapsed,reason,child):
        info=f"rejected ({reason})" if reason else f"{child['genome']['family']} quality={child['evaluation']['objective_quality']:.3f}"
        eta=f"{elapsed/((g-1)*target+done)*(args.generations*target-((g-1)*target+done)):.1f}s" if g and (g-1)*target+done else "pending"
        print(f"[generation {g}, {done}/{target}] attempt={attempt} {info}; elapsed={elapsed:.2f}s ETA={eta}",flush=True)
    try:
        state=run(seed=args.seed,population=args.population,generations=args.generations,offspring=args.offspring,
            max_attempts=args.max_attempts,families=args.families,profile=args.profile,diversity=args.diversity,
            max_vertices=args.max_vertices,max_faces=args.max_faces,seconds=args.time_budget,
            progress=progress,checkpoint=checkpoint)
        print(f"{'Generation':>10} {'Best':>9} {'Mean':>9} {'Children':>8}")
        for h in state["history"]:
            print(f"{h['generation']:10} {h['best_quality']:9.4f} {h['mean_quality']:9.4f} {len(h['accepted']):8}")
        print(f"{state['status']}: {len(state['records'])} archived; {state['attempts']} mutations; {path}",flush=True)
        return 0 if state["status"]=="complete" else 2
    except (ValueError,OSError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
