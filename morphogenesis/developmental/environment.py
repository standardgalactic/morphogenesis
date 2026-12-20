"""Deterministic local fields and conservative obstacle admission for development."""
from collections import Counter
from math import cos,sin,sqrt,tau,radians,isfinite
from random import Random
import re

from .grammar import plan,MAX_VERTICES,MAX_FACES
from morphogenesis.geometry.branching import Branch,add,sub,scale,dot,unit,frame,branch_mesh,SIDES,STEPS
from morphogenesis.geometry.phyllotaxis import BotanicalAsset,ellipsoid
from morphogenesis.topology.analysis import analyze_topology


def norm(v):
    return sqrt(dot(v,v))


def validate_environment(env):
    if not isinstance(env,dict) or set(env)!={"name","lights","obstacles","tip_spacing"}:
        raise ValueError("Expected name, lights, obstacles and tip_spacing")
    if not isinstance(env["name"],str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}",env["name"]):
        raise ValueError("Invalid environment name")
    def scalar(x,lo,hi):
        return type(x) in (float,int) and isfinite(x) and lo<=x<=hi
    if not scalar(env["tip_spacing"],0,.5):
        raise ValueError("tip_spacing outside [0,.5]")
    for collection,key,lo,hi in (("lights","strength",0,4),("obstacles","radius",.01,4)):
        if not isinstance(env[collection],list) or len(env[collection])>8:
            raise ValueError("At most eight lights or obstacles")
        for item in env[collection]:
            if not isinstance(item,dict) or set(item)!={"position",key}:
                raise ValueError("Invalid environmental element")
            p=item["position"]
            if not isinstance(p,list) or len(p)!=3 or not all(scalar(x,-20,20) for x in p) or not scalar(item[key],lo,hi):
                raise ValueError("Invalid environmental position or magnitude")


def field(position,lights):
    """Softened directional attraction; this is not optical irradiance."""
    result=(0.,0.,0.)
    for lamp in lights:
        d=sub(lamp["position"],position)
        result=add(result,scale(d,lamp["strength"]/(1+dot(d,d))**1.5))
    return result


def segment_distance(p,a,b):
    d=sub(b,a)
    denominator=dot(d,d)
    t=min(1.,max(0.,dot(sub(p,a),d)/denominator)) if denominator else 0.
    return norm(sub(p,add(a,scale(d,t))))


def branch_clearance(branch,obstacles):
    """Lower bound on surface clearance using capsules of maximum tube radius."""
    points=branch.points
    # Match the backward extension used by branch_mesh at parent joints.
    if branch.parent is not None:
        tangent=unit(sub(points[1],points[0]))
        points=(sub(points[0],scale(tangent,branch.radius*.55)),)+points[1:]
    return min((segment_distance(o["position"],a,b)-o["radius"]-max(branch.radius,branch.tip_radius)
                for o in obstacles for a,b in zip(points,points[1:])),default=None)


def bud_geometry(branch):
    t=unit(sub(branch.points[-1],branch.points[-2]))
    r=max(.045,2.5*branch.tip_radius)
    return add(branch.points[-1],scale(t,.65*r)),t,r


def bud_clearance(branch,obstacles):
    center,_,r=bud_geometry(branch)
    return min((norm(sub(center,o["position"]))-o["radius"]-1.55*r for o in obstacles),default=None)


def develop(recipe,env):
    """Plan admitted branches, retaining rejected subtree allocations exactly once."""
    validate_environment(env)
    potential=plan(recipe)
    nodes=potential["nodes"]
    rng=Random(recipe["geometry_seed"])
    phases={}
    bends={}
    # Random draws are independent of admission: pruning does not shift sibling phases.
    for n in nodes:
        parent=n["parent"]
        if parent is not None and parent not in phases:
            phases[parent]=rng.uniform(0,tau)
        bends[n["id"]]=rng.uniform(0,tau)
    accepted={}
    lengths={}
    rejected={}
    clearances=[]
    stages={}
    rules=recipe["rules"]
    for n in nodes:
        i,parent,age=n["id"],n["parent"],n["age"]
        if parent is not None and parent not in accepted:
            continue
        s=stages.setdefault(age,dict(age=age,allocation=0,spent=0,unused=0,rejected_resource=0,next_allocation=0,accepted=0,rejected=0))
        s["allocation"]+=n["allocation"]
        if parent is None:
            start=(0.,0.,0.)
            direction=(0.,0.,1.)
            length,radius=1.2,.14
        else:
            b=accepted[parent]
            p=nodes[parent]
            rule=rules[p["state"]]
            forward=unit(sub(b.points[-1],b.points[-2]))
            u,v=frame(forward)
            phase=phases[parent]+tau*p["children"].index(i)/len(p["children"])
            angle=radians(rule["spread"])*(.5 if n["state"]=="axis" else 1.)
            lateral=add(scale(u,cos(phase)),scale(v,sin(phase)))
            direction=unit(add(add(scale(forward,cos(angle)),scale(lateral,sin(angle))),(0.,0.,rule["tropism"])))
            start=b.points[-1]
            light=field(start,env["lights"])
            biased=add(direction,light)
            if norm(light)>0 and norm(biased)>1e-9:
                direction=unit(biased)
            length=lengths[parent]*rule["decay"]
            radius=.95*b.tip_radius/sqrt(len(p["children"]))
        u,v=frame(direction)
        bend=add(scale(u,cos(bends[i])),scale(v,sin(bends[i])))
        points=tuple(add(start,scale(add(scale(direction,k/STEPS),scale(bend,.10*(k/STEPS)**2)),length)) for k in range(STEPS+1))
        branch=Branch(parent,age,points,radius,radius*(.55 if n["stop"] else .83))
        clearance=branch_clearance(branch,env["obstacles"])
        reason=None
        if clearance is not None and clearance<1e-8:
            reason="obstacle"
        elif env["tip_spacing"] and any(j!=parent and norm(sub(points[-1],b.points[-1]))<env["tip_spacing"] for j,b in accepted.items()):
            reason="spacing"
        if reason:
            if parent is None:
                raise ValueError("Environment obstructs the root")
            rejected[i]={"id":i,"parent":parent,"age":age,"reason":reason,"allocation":n["allocation"]}
            s["rejected"]+=1
            s["rejected_resource"]+=n["allocation"]
            continue
        accepted[i]=branch
        lengths[i]=length
        if clearance is not None:
            clearances.append(clearance)
        s["accepted"]+=1
        s["spent"]+=n["cost"]
        s["unused"]+=n["unused"]
        s["next_allocation"]+=sum(nodes[c]["allocation"] for c in n["children"])
    terminal=[i for i in accepted if not any(c in accepted for c in nodes[i]["children"])]
    buds=[]
    for i in terminal:
        clearance=bud_clearance(accepted[i],env["obstacles"])
        if clearance is None or clearance>=1e-8:
            buds.append(i)
            if clearance is not None:
                clearances.append(clearance)
    rows=list(stages.values())
    for j,s in enumerate(rows):
        if s["allocation"]!=s["spent"]+s["unused"]+s["rejected_resource"]+s["next_allocation"]:
            raise RuntimeError("Stage ledger discrepancy")
        if s["next_allocation"]!=(rows[j+1]["allocation"] if j+1<len(rows) else 0):
            raise RuntimeError("Stage transfer discrepancy")
    spent=sum(s["spent"] for s in rows)
    unused=sum(s["unused"] for s in rows)
    retired=sum(s["rejected_resource"] for s in rows)
    if spent+unused+retired!=recipe["resource"]:
        raise RuntimeError("Resource ledger discrepancy")
    vertex_count=len(accepted)*(STEPS+1)*SIDES+72*len(buds)
    face_count=len(accepted)*(STEPS*SIDES+2)+80*len(buds)
    centroid=tuple(sum(b.points[-1][k] for b in accepted.values())/len(accepted) for k in range(3))
    report=dict(environment=env["name"],potential_branches=len(nodes),branches=len(accepted),
                terminal_branches=len(terminal),buds=len(buds),suppressed_buds=len(terminal)-len(buds),
                blocked_productions=len(rejected),pruned_branches=len(nodes)-len(accepted),
                rejected=list(rejected.values()),rejection_reasons=dict(Counter(r["reason"] for r in rejected.values())),
                spent=spent,unused=unused,rejected_resource=retired,stages=rows,
                tip_centroid=centroid,min_obstacle_clearance=min(clearances,default=None),
                vertices=vertex_count,faces=face_count,intersection_free_verified=False)
    return accepted,buds,report


def build_conditioned(recipe,env,max_vertices=MAX_VERTICES,max_faces=MAX_FACES):
    accepted,buds,report=develop(recipe,env)
    if report["vertices"]>max_vertices or report["faces"]>max_faces:
        raise ValueError("Predicted environmental mesh exceeds budget")
    nodes=plan(recipe)["nodes"]
    v,f=branch_mesh(list(accepted.values()))
    colors=[nodes[i]["state"] for i in accepted for _ in range(STEPS*SIDES+2)]
    asset=BotanicalAsset(v,f,colors,len(accepted)+len(buds))
    stride=(STEPS+1)*SIDES
    asset.component_ranges=[(j*stride,(j+1)*stride,nodes[i]["state"]) for j,i in enumerate(accepted)]
    for i in buds:
        center,t,r=bud_geometry(accepted[i])
        u,w=frame(t)
        raw,faces=ellipsoid((0,0,0),(r,r,1.55*r),segments=10,levels=8)
        verts=[add(center,add(add(scale(u,x),scale(w,y)),scale(t,z))) for x,y,z in raw]
        asset.append(verts,faces,"flower" if nodes[i]["state"]=="tip" else "bud")
    if (len(asset.vertices),len(asset.faces))!=(report["vertices"],report["faces"]):
        raise RuntimeError("Mesh prediction discrepancy")
    top=analyze_topology(asset.vertices,asset.faces)
    components=len(accepted)+len(buds)
    if not (top["closed"] and top["manifold"] and top["orientable"] and top["connected_components"]==components
            and top["euler_characteristic"]==2*components):
        raise ValueError("Invalid environmental component topology")
    report["topology"]=top
    return asset,report
