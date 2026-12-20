"""Typed, resource-bounded developmental grammar and geometry adapter."""
import argparse
from collections import Counter
import json
from math import cos, sin, sqrt, tau, radians, isfinite
from pathlib import Path
import random
import re

from morphogenesis.geometry.branching import Branch, add, scale, sub, unit, frame, branch_mesh, SIDES, STEPS
from morphogenesis.geometry.phyllotaxis import ellipsoid, BotanicalAsset
from morphogenesis.topology.analysis import analyze_topology

STATES=("axis","lateral","tip")
FIELDS={"version","name","resource","max_age","geometry_seed","rules"}
RULE_FIELDS={"children","cost","decay","spread","tropism"}
MAX_VERTICES=30000
MAX_FACES=30000
MAX_BRANCHES=240


def validate(recipe):
    if not isinstance(recipe,dict) or set(recipe)!=FIELDS or type(recipe["version"]) is not int or recipe["version"]!=1:
        raise ValueError("Invalid developmental recipe")
    if not isinstance(recipe["name"],str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",recipe["name"]):
        raise ValueError("Invalid recipe name")
    for k,lo,hi in (("resource",12,240),("max_age",2,7),("geometry_seed",0,2147483647)):
        if type(recipe[k]) is not int or not lo<=recipe[k]<=hi:
            raise ValueError(f"{k} outside [{lo},{hi}]")
    rules=recipe["rules"]
    if not isinstance(rules,dict) or set(rules)!=set(STATES):
        raise ValueError("Exactly axis, lateral and tip rules required")
    for state,rule in rules.items():
        if not isinstance(rule,dict) or set(rule)!=RULE_FIELDS:
            raise ValueError(f"Invalid {state} production")
        children=rule["children"]
        if (not isinstance(children,list) or len(children)>3 or any(c not in STATES for c in children)
                or state=="tip" and children or state=="axis" and not children):
            raise ValueError(f"Invalid {state} successors")
        if type(rule["cost"]) is not int or not 1<=rule["cost"]<=5:
            raise ValueError("Rule cost must be 1–5")
        for k,lo,hi in (("decay",.55,.90),("spread",15.,75.),("tropism",0.,.35)):
            v=rule[k]
            if type(v) not in (float,int) or not isfinite(v) or not lo<=v<=hi:
                raise ValueError(f"{state}.{k} outside [{lo},{hi}]")


def plan(recipe):
    """Breadth-first development with exact integer resource conservation."""
    validate(recipe)
    rules=recipe["rules"]
    nodes=[dict(id=0,parent=None,age=0,state="axis",allocation=recipe["resource"])]
    for n in nodes:
        rule=rules[n["state"]]
        cost=rule["cost"]
        remainder=n["allocation"]-cost
        if remainder<0:
            raise RuntimeError("Resource allocation invariant violated")
        successors=rule["children"]
        minimum=sum(rules[s]["cost"] for s in successors)
        if not successors:
            stop="rule"
        elif n["age"]==recipe["max_age"]:
            stop="age"
        elif remainder<minimum:
            stop="resource"
        else:
            stop=None
        n.update(cost=cost,stop=stop,unused=remainder if stop else 0,children=[])
        if stop is None:
            q,r=divmod(remainder-minimum,len(successors))
            for j,s in enumerate(successors):
                i=len(nodes)
                n["children"].append(i)
                nodes.append(dict(id=i,parent=n["id"],age=n["age"]+1,state=s,
                                  allocation=rules[s]["cost"]+q+(j<r)))
        if len(nodes)>MAX_BRANCHES:
            raise ValueError("Predicted branch limit exceeded")
    stages=[]
    for age in range(max(n["age"] for n in nodes)+1):
        active=[n for n in nodes if n["age"]==age]
        allocated=sum(n["allocation"] for n in active)
        spent=sum(n["cost"] for n in active)
        retired=sum(n["unused"] for n in active)
        onward=sum(nodes[c]["allocation"] for n in active for c in n["children"])
        if allocated!=spent+retired+onward:
            raise RuntimeError("Stage resource conservation violated")
        stages.append(dict(age=age,branches=len(active),allocation=allocated,spent=spent,
                           unused=retired,next_allocation=onward,states=dict(Counter(n["state"] for n in active))))
    spent=sum(n["cost"] for n in nodes)
    unused=sum(n["unused"] for n in nodes)
    if spent+unused!=recipe["resource"]:
        raise RuntimeError("Total resource conservation violated")
    tips=sum(n["stop"] is not None for n in nodes)
    # Existing branch_mesh: (STEPS+1)*SIDES verts, STEPS*SIDES+2 faces per branch.
    # Terminal ellipsoid: 10 segments, 8 levels -> 72 vertices, 80 faces.
    vertices=len(nodes)*(STEPS+1)*SIDES+72*tips
    faces=len(nodes)*(STEPS*SIDES+2)+80*tips
    return dict(nodes=nodes,stages=stages,branches=len(nodes),tips=tips,spent=spent,unused=unused,
                vertices=vertices,faces=faces,stop_reasons=dict(Counter(n["stop"] for n in nodes if n["stop"])),
                states=dict(Counter(n["state"] for n in nodes)))


def build_asset(recipe,stage=None,max_vertices=MAX_VERTICES,max_faces=MAX_FACES):
    report=plan(recipe)
    if report["vertices"]>max_vertices or report["faces"]>max_faces:
        raise ValueError("Predicted developmental mesh exceeds budget")
    last=report["stages"][-1]["age"]
    if stage is None:
        stage=last
    if type(stage) is not int or not 0<=stage<=last:
        raise ValueError("Stage outside predicted development")
    nodes=[n for n in report["nodes"] if n["age"]<=stage]
    rng=random.Random(recipe["geometry_seed"])
    rules=recipe["rules"]
    branches=[]
    lengths=[]
    terminal=[]
    # Each parent gets its own phase. Earlier growth is invariant if later stages are omitted.
    phases={}
    for n in nodes:
        parent=n["parent"]
        if parent is None:
            start=(0.,0.,0.)
            direction=(0.,0.,1.)
            length=1.2
            radius=.14
        else:
            b=branches[parent]
            p=report["nodes"][parent]
            parent_rule=rules[p["state"]]
            forward=unit(sub(b.points[-1],b.points[-2]))
            u,v=frame(forward)
            if parent not in phases:
                phases[parent]=rng.uniform(0,tau)
            slot=p["children"].index(n["id"])
            phase=phases[parent]+tau*slot/len(p["children"])
            angle=radians(parent_rule["spread"])*(0.5 if n["state"]=="axis" else 1.0)
            lateral=add(scale(u,cos(phase)),scale(v,sin(phase)))
            direction=unit(add(add(scale(forward,cos(angle)),scale(lateral,sin(angle))),
                               (0.,0.,parent_rule["tropism"])))
            start=b.points[-1]
            length=lengths[parent]*parent_rule["decay"]
            radius=.95*b.tip_radius/sqrt(len(p["children"]))
        # Mild deterministic curvature, in the local forward plane.
        u,v=frame(direction)
        phase=rng.uniform(0,tau)
        bend=add(scale(u,cos(phase)),scale(v,sin(phase)))
        points=tuple(add(start,scale(add(scale(direction,i/STEPS),
                                        scale(bend,.10*(i/STEPS)**2)),length))
                     for i in range(STEPS+1))
        end_radius=radius*(.55 if n["stop"] else .83)
        branches.append(Branch(parent,n["age"],points,radius,end_radius))
        lengths.append(length)
        if n["stop"]:
            terminal.append((n,branches[-1]))
    v,f=branch_mesh(branches)
    colors=[]
    for n in nodes:
        colors.extend([n["state"]]*(STEPS*SIDES+2))
    asset=BotanicalAsset(v,f,colors,len(nodes)+len(terminal))
    stride=(STEPS+1)*SIDES
    asset.component_ranges=[(i*stride,(i+1)*stride,n["state"]) for i,n in enumerate(nodes)]
    for n,b in terminal:
        t=unit(sub(b.points[-1],b.points[-2]))
        u,w=frame(t)
        r=max(.045,2.5*b.tip_radius)
        center=add(b.points[-1],scale(t,.65*r))
        raw,faces=ellipsoid((0,0,0),(r,r,1.55*r),segments=10,levels=8)
        verts=[add(center,add(add(scale(u,x),scale(w,y)),scale(t,z))) for x,y,z in raw]
        asset.append(verts,faces,"flower" if n["state"]=="tip" else "bud")
    expected_v=len(nodes)*(STEPS+1)*SIDES+72*len(terminal)
    expected_f=len(nodes)*(STEPS*SIDES+2)+80*len(terminal)
    if len(asset.vertices)!=expected_v or len(asset.faces)!=expected_f:
        raise RuntimeError("Developmental mesh prediction changed")
    topology=analyze_topology(asset.vertices,asset.faces)
    components=len(nodes)+len(terminal)
    if not (topology["closed"] and topology["manifold"] and topology["orientable"]
            and topology["connected_components"]==components
            and topology["euler_characteristic"]==2*components
            and all(isfinite(x) for p in asset.vertices for x in p)):
        raise ValueError("Invalid developmental component geometry")
    return asset,report,dict(topology=topology,stage=stage,branches=len(nodes),tips=len(terminal),
                             intersection_free_verified=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recipe",type=Path)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    try:
        if args.recipe.stat().st_size>16384:
            raise ValueError("Recipe exceeds 16 KiB")
        p=plan(json.loads(args.recipe.read_text()))
        print("Age  Branches  Available  Spent  Unused  Next")
        for s in p["stages"]:
            print(f"{s['age']:3} {s['branches']:9} {s['allocation']:10} {s['spent']:6} {s['unused']:7} {s['next_allocation']:5}")
        print(f"Branches={p['branches']} tips={p['tips']} vertices={p['vertices']} faces={p['faces']} "
              f"spent={p['spent']} unused={p['unused']} stops={p['stop_reasons']}")
        if args.output:
            with args.output.open("x") as f:
                json.dump(p,f,indent=2)
                f.write("\n")
    except (OSError,ValueError,TypeError,KeyError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    main()
