"""Mutate validated machine recipes and preserve the resulting lineages."""
import argparse
from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import asdict
from hashlib import sha256
import json
from math import isfinite
from pathlib import Path

from morphogenesis.evolutionary_search import evolve
from .composition import REGISTRY
from .generate import (ALL_KINDS,GEOMETRY_KINDS,Options,assess,enforce_budget,
                       fingerprint,parameters,write_json)
from .select import describe,parse_weights,PROFILES,quality,select,weights_for


def genotype_key(recipe):
    """Ignore station names and declaration order, retain types and parameters."""
    by={s["id"]:s for s in recipe["stations"]}
    if len(by)!=len(recipe["stations"]):
        raise ValueError("Duplicate station id")
    children=defaultdict(list)
    for s in by.values():
        children[s["source"]].append(s["id"])
    visited=set()
    def canonical(value):
        return json.dumps(value,sort_keys=True,separators=(",",":"))
    def node(name):
        if name in visited:
            raise ValueError("Cyclic genotype")
        visited.add(name)
        s=by[name]
        return [s["kind"],s.get("parameters",{}),
                sorted((node(c) for c in children[name]),key=canonical)]
    forest=sorted((node(name) for name in children["drive"]),key=canonical)
    if len(visited)!=len(by):
        raise ValueError("Genotype is not a rooted forest")
    signature=dict(version=recipe["version"],fps=recipe.get("fps",24),
                   frames_per_turn=recipe.get("frames_per_turn",48),forest=forest)
    return sha256(canonical(signature).encode()).hexdigest()


def constrain(recipe,options):
    entries=recipe["stations"]
    if not options.min_stations<=len(entries)<=options.max_stations:
        raise ValueError("Station count outside evolutionary limits")
    if any(s["kind"] not in options.kinds for s in entries):
        raise ValueError("Disallowed mechanism kind")
    if not any(s["kind"] in GEOMETRY_KINDS for s in entries):
        raise ValueError("No geometry-producing station")
    sources={s["source"] for s in entries}
    if any(s["kind"]=="ratio" and s["id"] not in sources for s in entries):
        raise ValueError("Orphan abstract ratio")


def mutate(recipe,rng,options,operation=None):
    """One bounded structural or parameter mutation, leaving the parent intact."""
    child=deepcopy(recipe)
    entries=child["stations"]
    by={s["id"]:s for s in entries}
    children=defaultdict(list)
    for s in entries:
        children[s["source"]].append(s["id"])
    rotors=["drive"]+[s["id"] for s in entries if REGISTRY[s["kind"]].output_kind=="rotation"]
    visible=[k for k in options.kinds if k in GEOMETRY_KINDS]
    def descendants(name):
        result={name}
        pending=[name]
        while pending:
            for nxt in children[pending.pop()]:
                if nxt not in result:
                    result.add(nxt)
                    pending.append(nxt)
        return result
    def new_id():
        i=1
        while f"n{i:02d}" in by:
            i+=1
        return f"n{i:02d}"
    def orphan_on_disconnect(s):
        source=s["source"]
        return source!="drive" and by[source]["kind"]=="ratio" and len(children[source])==1
    replacements=[(s,k) for s in entries for k in options.kinds if k!=s["kind"]
                  and ((REGISTRY[k].output_kind=="rotation") if children[s["id"]] else k!="ratio")]
    rewires=[(s,source) for s in entries if not orphan_on_disconnect(s)
             for source in rotors if source!=s["source"] and source not in descendants(s["id"])]
    leaves=[s for s in entries if not children[s["id"]] and not orphan_on_disconnect(s)]
    available=["parameters"]
    if replacements:
        available.append("replace")
    if rewires:
        available.append("rewire")
    if len(entries)<options.max_stations:
        available.append("add")
        if "ratio" in options.kinds:
            available.append("insert_ratio")
    if len(entries)>options.min_stations and leaves:
        available.append("remove")
    op=operation if operation is not None else rng.choice(available)
    if op not in available:
        raise ValueError(f"Mutation unavailable: {op}")
    event={"operation":op}
    if op=="parameters":
        s=rng.choice(entries)
        old=s.get("parameters",{})
        s["parameters"]=parameters(rng,s["kind"])
        event.update(station=s["id"],before=old,after=s["parameters"])
    elif op=="replace":
        s,kind=rng.choice(replacements)
        event.update(station=s["id"],before=dict(kind=s["kind"],parameters=s.get("parameters",{})))
        s["kind"]=kind
        s["parameters"]=parameters(rng,kind)
        event["after"]=dict(kind=kind,parameters=s["parameters"])
    elif op=="rewire":
        s,source=rng.choice(rewires)
        event.update(station=s["id"],before=s["source"],after=source)
        s["source"]=source
    elif op=="add":
        kind=rng.choice(visible)
        s=dict(id=new_id(),kind=kind,source=rng.choice(rotors),parameters=parameters(rng,kind))
        entries.append(s)
        event["added"]=s
    elif op=="insert_ratio":
        s=rng.choice(entries)
        added=dict(id=new_id(),kind="ratio",source=s["source"],parameters=parameters(rng,"ratio"))
        event.update(station=s["id"],before=s["source"],after=added["id"],added=added)
        s["source"]=added["id"]
        entries.append(added)
    elif op=="remove":
        removed=rng.choice(leaves)
        entries.remove(removed)
        event["removed"]=removed
    constrain(child,options)
    return child,event


def entry_for(recipe,report):
    return dict(recipe=recipe,sha256=fingerprint(recipe),**report)


def prepare_founders(catalogue,options,population,weights,diversity):
    if catalogue.get("version")!=1:
        raise ValueError("Unsupported catalogue")
    entries=catalogue["accepted"]
    if not isinstance(entries,list) or not 1<=len(entries)<=32:
        raise ValueError("Expected 1–32 catalogue entries")
    if any(e["validation"]!="mesh_and_motion" for e in entries):
        raise ValueError("Evolution requires a fully validated catalogue")
    available={}
    descriptors=[]
    seen=set()
    for e in sorted(entries,key=lambda item:item["sha256"]):
        recipe=e["recipe"]
        d=describe(e)
        try:
            constrain(recipe,options)
            enforce_budget(options,e["plan"],e["geometry_upper_bound"])
        except ValueError:
            continue
        key=genotype_key(recipe)
        if key in seen:
            continue
        seen.add(key)
        report={k:deepcopy(v) for k,v in e.items() if k not in
                ("recipe","sha256","lineage_id","parent","generation","objective_quality")}
        report["objective_quality"]=quality(d,weights)
        available[d.digest]=(recipe,report)
        descriptors.append(d)
    if len(descriptors)<population:
        raise ValueError(f"Only {len(descriptors)} unique eligible founders for population {population}")
    selected=select(descriptors,population,weights,diversity)
    return [available[e["sha256"]] for e in selected["selected"]]


def evolve_machines(catalogue,options,*,population=4,generations=3,offspring=4,
                    max_attempts=96,weights=None,diversity=.45,seconds=None,
                    progress=None,checkpoint=None):
    weights=weights_for() if weights is None else weights_for(custom=weights)
    if type(population) is not int or not 1<=population<=16 or not isfinite(diversity) or not 0<=diversity<=1:
        raise ValueError("Population 1–16 and diversity 0–1 required")
    founders=prepare_founders(catalogue,options,population,weights,diversity)
    def evaluate(recipe):
        constrain(recipe,options)
        report=assess(recipe,options)
        report["objective_quality"]=quality(describe(entry_for(recipe,report)),weights)
        return report
    def choose(pool,size):
        entries={fingerprint(r["genome"]):r for r in pool}
        descriptors=[describe(entry_for(r["genome"],r["evaluation"])) for r in pool]
        return [entries[e["sha256"]] for e in select(descriptors,size,weights,diversity)["selected"]]
    def rename(recipe,ordinal):
        recipe["name"]=f"evo_{options.seed}_{ordinal:03d}"
        return recipe
    def decorate(state):
        archive={r["id"]:r for r in state["records"]}
        history=[]
        for h in state["history"]:
            scores=[archive[i]["evaluation"]["objective_quality"] for i in h["population"]]
            history.append({**h,"best_quality":max(scores),"mean_quality":sum(scores)/len(scores)})
        return {**state,"history":history,"options":asdict(options),
                "weights":weights,"diversity":diversity,"physical_connections_verified":False}
    def save(state):
        if checkpoint:
            checkpoint(decorate(state))
    result=evolve(founders,seed=options.seed,generations=generations,offspring=offspring,
                  max_attempts=max_attempts,mutate=lambda g,r:mutate(g,r,options),evaluate=evaluate,
                  identity=genotype_key,choose=choose,rename=rename,seconds=seconds,
                  progress=progress,checkpoint=save)
    return decorate(result)


def population_catalogue(state):
    archive={r["id"]:r for r in state["records"]}
    accepted=[]
    for i in state["population"]:
        r=archive[i]
        accepted.append(dict(**entry_for(r["genome"],r["evaluation"]),
                             lineage_id=i,parent=r["parent"],generation=r["generation"]))
    return dict(version=1,options=state["options"],plan_only=False,status=state["status"],
                attempts=state["attempts"],accepted=accepted,
                rejected=dict(Counter(r["reason"] for r in state["rejected"])),
                physical_connections_verified=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue",type=Path)
    parser.add_argument("--seed",type=int,default=73)
    parser.add_argument("--population",type=int,default=4)
    parser.add_argument("--generations",type=int,default=3)
    parser.add_argument("--offspring",type=int,default=4)
    parser.add_argument("--max-attempts",type=int,default=96)
    parser.add_argument("--time-budget",type=float,default=20.)
    parser.add_argument("--profile",choices=PROFILES,default="balanced")
    parser.add_argument("--weight",action="append",metavar="METRIC=VALUE")
    parser.add_argument("--diversity",type=float,default=.45)
    for k in ("min-stations","max-stations","max-keys","max-parts","max-vertices","max-faces"):
        parser.add_argument("--"+k,type=int)
    parser.add_argument("--kinds",nargs="+",choices=ALL_KINDS)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    try:
        if (not 1<=args.population<=16 or not 1<=args.generations<=8 or not 1<=args.offspring<=16
                or args.population+args.offspring>32 or args.population+args.generations*args.offspring>128
                or not 1<=args.max_attempts<=256 or not 0<args.time_budget<=120
                or not 0<=args.diversity<=1):
            raise ValueError("Evolution population, generation, attempt, time or diversity budget exceeded")
        if args.catalogue.stat().st_size>2*1024*1024:
            raise ValueError("Catalogue exceeds 2 MiB")
        source_data=args.catalogue.read_bytes()
        catalogue=json.loads(source_data)
        source=dict(path=str(args.catalogue),sha256=sha256(source_data).hexdigest())
        inherited=catalogue["options"]
        opts={k:inherited[k] for k in Options.__dataclass_fields__ if k in inherited}
        opts.update(seed=args.seed,count=args.population)
        for k in ("min_stations","max_stations","max_keys","max_parts","max_vertices","max_faces","kinds"):
            if getattr(args,k) is not None:
                opts[k]=getattr(args,k)
        opts["kinds"]=tuple(opts.get("kinds",ALL_KINDS))
        options=Options(**opts)
        weights=weights_for(args.profile,parse_weights(args.weight))
        path=args.output or Path("manifests/mechanics/evolution")/f"seed-{options.seed}"
        if path.exists():
            raise ValueError("Output already exists; choose a new --output")
        written=set()
        print(f"Founders={args.population}, generations={args.generations}, offspring={args.offspring} per generation; "
              f"attempt limit={args.max_attempts}, soft time budget={args.time_budget:g}s",flush=True)
        def checkpoint(state):
            if not written:
                path.mkdir(parents=True,exist_ok=False)
            state={**state,"source_catalogue":source}
            for r in state["records"]:
                name=r["genome"]["name"]
                if name not in written:
                    write_json(path/f"{name}.json",r["genome"])
                    written.add(name)
            write_json(path/"lineage.json",state)
            write_json(path/"catalogue.json",population_catalogue(state))
        def progress(g,attempt,done,target,elapsed,reason,child):
            completed=(g-1)*target+done
            eta=f"{elapsed/completed*(args.generations*target-completed):.1f}s" if completed else "pending"
            if reason is None:
                info=f"{child['genome']['name']} {child['mutation']['operation']}, quality={child['evaluation']['objective_quality']:.3f}"
            else:
                info=f"rejected ({reason})"
            print(f"[generation {g}/{args.generations}, {done}/{target}] attempt {attempt}: {info}; "
                  f"elapsed={elapsed:.2f}s ETA={eta}",flush=True)
        state=evolve_machines(catalogue,options,population=args.population,generations=args.generations,
                              offspring=args.offspring,max_attempts=args.max_attempts,weights=weights,
                              diversity=args.diversity,seconds=args.time_budget,progress=progress,checkpoint=checkpoint)
        print(f"{'Generation':>10} {'Population':>10} {'Best':>9} {'Mean':>9} {'Children':>8}")
        for h in state["history"]:
            print(f"{h['generation']:10} {len(h['population']):10} {h['best_quality']:9.4f} "
                  f"{h['mean_quality']:9.4f} {len(h['accepted']):8}")
        print(f"{state['status']}: {len(state['records'])} archived recipes; {state['attempts']} attempts; {path}",flush=True)
        return 0 if state["status"]=="complete" else 2
    except (OSError,ValueError,KeyError,TypeError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
