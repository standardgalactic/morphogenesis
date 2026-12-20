"""Evolve typed developmental production rules, not finalized shapes."""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random
from time import monotonic

from morphogenesis.evolutionary_search import evolve
from .grammar import STATES,validate,plan,build_asset,MAX_VERTICES,MAX_FACES

PROFILES={
    "balanced":dict(differentiation=.15,utilization=.20,terminal_yield=.25,depth=.15,shape_balance=.15,economy=.10),
    "floral":dict(differentiation=.20,terminal_yield=.45,depth=.15,shape_balance=.10,economy=.10),
    "economical":dict(utilization=.30,economy=.40,differentiation=.15,terminal_yield=.15),
}


def identity(recipe):
    validate(recipe)
    genome={k:v for k,v in recipe.items() if k!="name"}
    return sha256(json.dumps(genome,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def random_recipe(rng,geometry_seed):
    axis=rng.choice((["axis","lateral"],["axis","lateral","lateral"],["lateral","lateral"],["axis","tip"]))
    lateral=rng.choice((["lateral","tip"],["tip","tip"],["lateral","tip","tip"],["axis","tip"],[]))
    rules={}
    for s,children in zip(STATES,(axis,lateral,[])):
        rules[s]=dict(children=list(children),cost=rng.randint(1,4),
                      decay=rng.choice((.65,.72,.78,.85)),spread=rng.choice((30,42,55,65)),
                      tropism=rng.choice((.05,.15,.25)))
    return dict(version=1,name="candidate",resource=rng.choice((72,96,120,144)),
                max_age=rng.choice((4,5,6)),geometry_seed=geometry_seed,rules=rules)


def mutate(recipe,rng,operation=None):
    child=deepcopy(recipe)
    op=operation or rng.choice(("successors","successors","cost","decay","spread","tropism","resource","max_age"))
    event=dict(operation=op)
    def move(value,lo,hi,steps):
        values=[round(max(lo,min(hi,value+s)),3) for s in steps]
        values=[v for v in values if v!=value]
        return rng.choice(values)
    if op=="resource":
        before=child[op]
        child[op]=int(move(before,12,240,(-16,-8,8,16)))
        event.update(before=before,after=child[op])
    elif op=="max_age":
        before=child[op]
        child[op]=int(move(before,2,7,(-1,1)))
        event.update(before=before,after=child[op])
    elif op=="successors":
        s=rng.choice(("axis","lateral"))
        children=child["rules"][s]["children"]
        before=children[:]
        available=[]
        if len(children)<3:
            available.append("insert")
        if len(children):
            available.append("replace")
        if len(children)>(1 if s=="axis" else 0):
            available.append("remove")
        action=rng.choice(available)
        if action=="insert":
            children.insert(rng.randrange(len(children)+1),rng.choice(STATES))
        elif action=="remove":
            del children[rng.randrange(len(children))]
        else:
            i=rng.randrange(len(children))
            children[i]=rng.choice([x for x in STATES if x!=children[i]])
        event.update(state=s,edit=action,before=before,after=children[:])
    elif op in ("cost","decay","spread","tropism"):
        # Terminal tip rules never use descendants' orientation controls.
        s=rng.choice(STATES if op=="cost" else tuple(s for s in ("axis","lateral") if child["rules"][s]["children"]))
        rule=child["rules"][s]
        before=rule[op]
        limits={"cost":(1,5,(-1,1)),"decay":(.55,.90,(-.05,.05)),
                "spread":(15,75,(-8,8)),"tropism":(0.,.35,(-.05,.05))}
        lo,hi,steps=limits[op]
        rule[op]=move(before,lo,hi,steps)
        if op=="cost":
            rule[op]=int(rule[op])
        event.update(state=s,before=before,after=rule[op])
    else:
        raise ValueError("Unknown mutation")
    validate(child)
    return child,event


def evaluate(recipe,weights,max_vertices=MAX_VERTICES,max_faces=MAX_FACES):
    asset,p,rendered=build_asset(recipe,max_vertices=max_vertices,max_faces=max_faces)
    ext=[max(v[i] for v in asset.vertices)-min(v[i] for v in asset.vertices) for i in range(3)]
    width=max(ext[:2])
    height=ext[2]
    metrics=dict(differentiation=len(p["states"])/3,utilization=p["spent"]/recipe["resource"],
                 terminal_yield=min(1.,p["tips"]/80),depth=p["stages"][-1]["age"]/7,
                 shape_balance=2*min(width,height)/(width+height),economy=1-p["vertices"]/MAX_VERTICES)
    return dict(spent=p["spent"],unused=p["unused"],
                stages=p["stages"],states=p["states"],stop_reasons=p["stop_reasons"],
                width=width,height=height,metrics=metrics,
                objective_quality=sum(metrics[k]*w for k,w in weights.items()),
                **rendered)


def distance(a,b):
    ra,rb=a["rules"],b["rules"]
    structural=sum(ra[s]["children"]!=rb[s]["children"] for s in ("axis","lateral"))/2
    scalar=[abs(a["resource"]-b["resource"])/228,abs(a["max_age"]-b["max_age"])/5]
    for s in STATES:
        scalar.append(abs(ra[s]["cost"]-rb[s]["cost"])/4)
        if s!="tip":
            scalar.extend(abs(ra[s][k]-rb[s][k])/span for k,span in (("decay",.35),("spread",60),("tropism",.35)))
    return .55*structural+.45*sum(scalar)/len(scalar)


def choose(pool,size,diversity):
    remaining=list(pool)
    selected=[]
    while len(selected)<size:
        def rank(r):
            score=r["evaluation"]["objective_quality"]
            novelty=min((distance(r["genome"],s["genome"]) for s in selected),default=0.)
            value=(1-diversity)*score+diversity*novelty if selected else score
            return (-value,-score,r["genotype"])
        r=min(remaining,key=rank)
        selected.append(r)
        remaining.remove(r)
    return selected


def run(*,seed=91,population=4,generations=3,offspring=3,max_attempts=72,seconds=20,
        profile="balanced",diversity=.40,max_vertices=MAX_VERTICES,max_faces=MAX_FACES,
        founder=None,progress=None,checkpoint=None):
    for name,value,lo,hi in (("seed",seed,0,2147483647),("population",population,1,8),
                             ("generations",generations,1,8),("offspring",offspring,1,8),
                             ("max_attempts",max_attempts,1,128),("max_vertices",max_vertices,1000,MAX_VERTICES),
                             ("max_faces",max_faces,1000,MAX_FACES)):
        if type(value) is not int or not lo<=value<=hi:
            raise ValueError(f"{name} outside [{lo},{hi}]")
    if profile not in PROFILES or not 0<=diversity<=1 or not 0<seconds<=120:
        raise ValueError("Invalid objective, diversity or time budget")
    weights=PROFILES[profile]
    rng=random.Random(seed)
    start=monotonic()
    founders=[]
    seen=set()
    attempts=0
    if founder is not None:
        validate(founder)
    geometry_seed=founder["geometry_seed"] if founder is not None else seed
    while len(founders)<population and attempts<population*8 and monotonic()-start<seconds:
        recipe=deepcopy(founder) if founder is not None and attempts==0 else random_recipe(rng,geometry_seed)
        attempts+=1
        key=identity(recipe)
        try:
            if key in seen:
                raise ValueError("Duplicate founder")
            seen.add(key)
            report=evaluate(recipe,weights,max_vertices,max_faces)
        except ValueError as exc:
            if founder is not None and attempts==1:
                raise ValueError(f"Supplied founder rejected: {exc}") from exc
            if progress:
                progress(0,attempts,len(founders),population,monotonic()-start,str(exc),None)
            continue
        founders.append((recipe,report))
        if progress:
            progress(0,attempts,len(founders),population,monotonic()-start,None,{"genome":recipe,"evaluation":report})
    if len(founders)!=population:
        raise ValueError("Founder search exhausted")
    elapsed=monotonic()-start
    if elapsed>=seconds:
        raise ValueError("Founder search used time budget")
    options=dict(profile=profile,weights=weights,diversity=diversity,max_vertices=max_vertices,
                 max_faces=max_faces,founder_attempts=attempts)
    def decorate(state):
        archive={r["id"]:r for r in state["records"]}
        history=[]
        for h in state["history"]:
            scores=[archive[i]["evaluation"]["objective_quality"] for i in h["population"]]
            history.append({**h,"best_quality":max(scores),"mean_quality":sum(scores)/len(scores)})
        return {**state,"options":options,"history":history,"intersection_free_verified":False}
    def rename(recipe,i):
        return {**recipe,"name":f"growth_{seed}_{i:03d}"}
    def report_progress(g,a,d,t,e,reason,child):
        if progress:
            progress(g,a,d,t,e+elapsed,reason,child)
    state=evolve(founders,seed=seed,generations=generations,offspring=offspring,max_attempts=max_attempts,
                 mutate=mutate,evaluate=lambda g:evaluate(g,weights,max_vertices,max_faces),
                 identity=identity,choose=lambda pool,n:choose(pool,n,diversity),rename=rename,
                 seconds=seconds-elapsed,progress=report_progress if progress else None,
                 checkpoint=(lambda s:checkpoint(decorate(s))) if checkpoint else None)
    return decorate(state)


def atomic_json(path,value):
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")
    temp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in (("seed",91),("population",4),("generations",3),("offspring",3),
                         ("max-attempts",72),("max-vertices",MAX_VERTICES),("max-faces",MAX_FACES)):
        parser.add_argument("--"+name,type=int,default=default)
    parser.add_argument("--time-budget",type=float,default=20.)
    parser.add_argument("--profile",choices=PROFILES,default="balanced")
    parser.add_argument("--diversity",type=float,default=.40)
    parser.add_argument("--founder",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    path=args.output or Path("manifests/developmental/evolution")/f"seed-{args.seed}"
    if path.exists():
        parser.error("Output already exists; choose another --output")
    written=set()
    print(f"Developmental population={args.population}, generations={args.generations}, offspring={args.offspring}; "
          f"soft time budget={args.time_budget:g}s",flush=True)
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
        atomic_json(path/"catalogue.json",dict(version=1,status=state["status"],options=state["options"],
            accepted=[archive[i] for i in state["population"]],rejected=dict(Counter(r["reason"] for r in state["rejected"]))))
    def progress(g,a,d,t,e,reason,child):
        text=f"rejected ({reason})" if reason else f"branches={child['evaluation']['branches']} quality={child['evaluation']['objective_quality']:.3f}"
        completed=(g-1)*t+d if g else 0
        eta=f"{e/completed*(args.generations*t-completed):.1f}s" if completed else "pending"
        print(f"[generation {g}, {d}/{t}] attempt={a}: {text}; elapsed={e:.2f}s ETA={eta}",flush=True)
    try:
        founder=None
        if args.founder:
            if args.founder.stat().st_size>16384:
                raise ValueError("Founder recipe exceeds 16 KiB")
            founder=json.loads(args.founder.read_text())
        state=run(seed=args.seed,population=args.population,generations=args.generations,offspring=args.offspring,
                  max_attempts=args.max_attempts,seconds=args.time_budget,profile=args.profile,diversity=args.diversity,
                  max_vertices=args.max_vertices,max_faces=args.max_faces,founder=founder,progress=progress,checkpoint=checkpoint)
        print(f"{'Generation':>10} {'Best':>9} {'Mean':>9} {'Children':>8}")
        for h in state["history"]:
            print(f"{h['generation']:10} {h['best_quality']:9.4f} {h['mean_quality']:9.4f} {len(h['accepted']):8}")
        print(f"{state['status']}: {len(state['records'])} archived; {state['attempts']} mutations; {path}",flush=True)
        return 0 if state["status"]=="complete" else 2
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
