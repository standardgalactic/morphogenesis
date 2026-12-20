"""Compile a bounded declarative mechanism graph without any renderer."""
from dataclasses import dataclass
from fractions import Fraction
from math import hypot, isfinite, lcm, pi, tau
import re

from . import assembly, cams, epicyclic, geneva, orrery, reciprocation
from morphogenesis.topology.analysis import analyze_topology


@dataclass(frozen=True)
class Adapter:
    construct: object
    parts: object
    mesh: object
    pose: object
    transform: object
    tracks: object
    finish: object
    rotations: object
    output_kind: str
    output: object
    winding: object


def standard(module, constructor, rotations, output_kind, output, winding):
    return Adapter(constructor, module.parts, module.mesh_for, module.pose,
                   module.transform, module.animation_targets,
                   lambda p: p.finish, rotations, output_kind, output, winding)


def gear_spec(teeth=(24, 24)):
    if not isinstance(teeth, (list, tuple)):
        raise ValueError("teeth must be an array")
    return assembly.assembly(teeth)


def ratio_spec(ratio="1/2"):
    if type(ratio) not in (str, int) or not re.fullmatch(r"-?[0-9]{1,4}(/[0-9]{1,4})?",str(ratio)):
        raise ValueError("ratio must be a rational string or integer")
    r = Fraction(ratio)
    if not r or abs(r) > 8 or r.denominator > 96:
        raise ValueError("ratio exceeds budget")
    return r


REGISTRY = {
    "gear_train": Adapter(
        gear_spec, lambda s: s[1], lambda p,s: assembly.mesh_for(p,s[0]),
        lambda s,t: (s,t), lambda p,q: (p.position,assembly.part_angle(p,q[0][0],q[1])),
        lambda p: ("rotation",) if p.moving else (),
        lambda p: f"gear{p.rotor}" if p.kind == "gear" else p.kind,
        lambda s: tuple(r.ratio for r in s[0]), "rotation",
        lambda s,t: float(s[0][-1].ratio)*t, lambda s: s[0][-1].ratio),
    "ratio": Adapter(
        ratio_spec, lambda s: (), None, None, None, None, None,
        lambda s: (s,), "rotation", lambda s,t: float(s)*t, lambda s:s),
    "slider_crank": standard(
        reciprocation, reciprocation.SliderCrank, lambda s:(Fraction(1),),
        "translation", lambda s,t: reciprocation.pose(s,t).slider, lambda s:None),
    "eccentric_cam": standard(
        cams, cams.EccentricCam, lambda s:(Fraction(1),),
        "translation", lambda s,t: cams.pose(s,t).follower, lambda s:None),
    "geneva": standard(
        geneva, geneva.Geneva, lambda s:(Fraction(1), Fraction(-1,s.slots)),
        "rotation", lambda s,t:(geneva.pose(s,t).wheel-geneva.pose(s,0).wheel)/tau,
        lambda s:Fraction(-1,s.slots)),
    "planetary": Adapter(
        epicyclic.Planetary, epicyclic.parts, epicyclic.mesh_for,
        epicyclic.pose, epicyclic.transform, epicyclic.animation_targets,
        lambda p: {"ring":"gear0","sun":"gear1","planet":"gear2",
                   "arm":"gear0","hub":"collar","pin":"shaft"}[p.kind],
        lambda s:(Fraction(1),s.carrier_ratio,s.planet_ratio),
        "rotation", lambda s,t:float(s.carrier_ratio)*t, lambda s:s.carrier_ratio),
    "orrery": standard(
        orrery, orrery.Orrery, lambda s:tuple(o.ratio for o in orrery.orbits(s))+(orrery.moon_ratio(s),),
        "none", lambda s,t:None, lambda s:None),
}


@dataclass(frozen=True)
class Station:
    name: str
    source: str
    kind: str
    adapter: Adapter
    spec: object
    input_winding: Fraction
    output_winding: Fraction | None


def identifier(value):
    return isinstance(value,str) and re.fullmatch(r"[a-z][a-z0-9_]{0,31}",value)


def check_fields(obj, allowed, required):
    if not isinstance(obj,dict) or not required <= obj.keys() or obj.keys()-allowed:
        raise ValueError(f"Expected fields {sorted(required)}; allowed {sorted(allowed)}")


def compile_graph(recipe):
    check_fields(recipe, {"version","name","stations","fps","frames_per_turn"},
                 {"version","name","stations"})
    if type(recipe["version"]) is not int or recipe["version"] != 1 or not identifier(recipe["name"]):
        raise ValueError("Expected version 1 and a safe name")
    entries=recipe["stations"]
    if not isinstance(entries,list) or not 1<=len(entries)<=12:
        raise ValueError("Expected 1–12 stations")
    fps,n=recipe.get("fps",24),recipe.get("frames_per_turn",48)
    if type(fps) is not int or not 12<=fps<=60 or type(n) is not int or not 24<=n<=120:
        raise ValueError("FPS 12–60 and frames_per_turn 24–120 required")
    pending={}
    for e in entries:
        check_fields(e,{"id","kind","source","parameters"},{"id","kind","source"})
        name,kind,source=e["id"],e["kind"],e["source"]
        if not identifier(name) or "__" in name or name=="drive" or name in pending or not identifier(source):
            raise ValueError("Invalid or duplicate station id/source")
        if not isinstance(kind,str) or kind not in REGISTRY:
            raise ValueError(f"Unknown station kind: {kind}")
        params=e.get("parameters",{})
        if not isinstance(params,dict):
            raise ValueError("parameters must be an object")
        pending[name]=e
    for e in entries:
        if e["source"]!="drive" and e["source"] not in pending:
            raise ValueError(f"Unknown source: {e['source']}")
    resolved={}
    winding={"drive":Fraction(1)}
    period=1
    while pending:
        ready=[name for name,e in pending.items() if e["source"] in winding]
        if not ready:
            raise ValueError("Cyclic dependency")
        for name in ready:
            e=pending.pop(name)
            source=e["source"]
            w=winding[source]
            if w is None:
                raise ValueError(f"{source} does not supply rotation")
            adapter=REGISTRY[e["kind"]]
            try:
                spec=adapter.construct(**e.get("parameters",{}))
            except (TypeError, ValueError, ArithmeticError) as exc:
                raise ValueError(f"{name}: {exc}") from exc
            local=adapter.rotations(spec)
            # Conservative material closure: every input must advance by
            # an integer number of turns, as must every internal rotor.
            period=lcm(period,w.denominator,*((w*r).denominator for r in local))
            if period*n+1>241:
                raise ValueError(f"Predicted {period*n+1} keys exceeds budget 241")
            out=adapter.winding(spec)
            out=None if out is None else w*out
            winding[name]=out
            if max(abs(w*r) for r in (Fraction(1),*local))*4>n:
                raise ValueError("Average angular rate exceeds sampling budget")
            resolved[name]=Station(name,source,e["kind"],adapter,spec,w,out)
    return tuple(resolved.values()),dict(driver_turns=period,frames_per_turn=n,
                                        fps=fps,keys=period*n+1,duration_seconds=period*n/fps)


def evaluate(stations,t):
    """Rotation signals are unwrapped turns relative to the initial pose."""
    if not isfinite(t) or abs(t)>1e4:
        raise ValueError("Time outside supported range")
    values={"drive":t}
    inputs={}
    for s in stations:
        angle=values[s.source]
        inputs[s.name]=angle
        value=s.adapter.output(s.spec,angle)
        if value is not None and not isfinite(value):
            raise ValueError("Nonfinite output")
        values[s.name]=value
    return inputs,values


def _pose(s,part,t):
    location,angle=s.adapter.transform(part,s.adapter.pose(s.spec,t))
    return [*location,angle]


def _bounds(part):
    # Conservative XY disk for each rotating local mesh, over sampled
    # translations; also bounds all linear interpolation between keys.
    v=part["vertices"]
    poses=part["poses"]
    radius=max(hypot(x,y) for x,y,z in v)
    if "rotation" in part["tracks"]:
        x0=y0=-radius
        x1=y1=radius
    else:
        from math import cos,sin
        a=poses[0][3]
        xy=[(x*cos(a)-y*sin(a),x*sin(a)+y*cos(a)) for x,y,z in v]
        x0,x1=min(x for x,y in xy),max(x for x,y in xy)
        y0,y1=min(y for x,y in xy),max(y for x,y in xy)
    lo=[x0,y0,min(z for x,y,z in v)]
    hi=[x1,y1,max(z for x,y,z in v)]
    return ([min(p[i] for p in poses)+lo[i] for i in range(3)],
            [max(p[i] for p in poses)+hi[i] for i in range(3)])


def compile_scene(recipe, progress=None):
    stations,plan=compile_graph(recipe)
    n=plan["frames_per_turn"]
    keys=plan["keys"]
    evaluated=[evaluate(stations,i/n) for i in range(keys)]
    middle=[evaluate(stations,(i+.5)/n)[0] for i in range(keys-1)]
    groups=[]
    summary=[]
    count=vertices=faces=0
    max_translation=max_rotation=0.
    for s in stations:
        a=s.adapter
        parts=[]
        inputs=[k[0][s.name] for k in evaluated]
        outputs=[k[1][s.name] for k in evaluated]
        if s.output_winding is not None and abs(outputs[-1]-outputs[0]-float(s.output_winding*plan["driver_turns"]))>1e-8:
            raise ValueError(f"Output closure failed: {s.name}")
        for p in a.parts(s.spec):
            v,f=a.mesh(p,s.spec)
            count+=1
            vertices+=len(v)
            faces+=len(f)
            if count>120 or vertices>100000 or faces>100000:
                raise ValueError("Scene mesh budget exceeded")
            r=analyze_topology(v,f)
            if not (r["closed"] and r["manifold"] and r["orientable"] and r["connected_components"]==1):
                raise ValueError(f"Invalid topology: {s.name}.{p.name}")
            tracks=a.tracks(p)
            poses=[_pose(s,p,t) for t in inputs] if tracks else [_pose(s,p,inputs[0])]
            if tracks:
                start,end=poses[0],poses[-1]
                if max(abs(x-y) for x,y in zip(start[:3],end[:3]))>1e-8 or abs((end[3]-start[3])/tau-round((end[3]-start[3])/tau))>1e-8:
                    raise ValueError(f"Material closure failed: {s.name}.{p.name}")
                for i,(first,last) in enumerate(zip(poses,poses[1:])):
                    if abs(last[3]-first[3])>pi/2:
                        raise ValueError("Excessive angular step; increase sampling")
                    m=_pose(s,p,middle[i][s.name])
                    max_translation=max(max_translation, sum((m[j]-(first[j]+last[j])/2)**2 for j in range(3))**.5)
                    max_rotation=max(max_rotation,abs(m[3]-(first[3]+last[3])/2))
            parts.append(dict(name=f"{s.name}__{p.name}",finish=a.finish(p),kind=p.kind,
                              vertices=v,faces=f,poses=poses,tracks=tracks))
        info=dict(id=s.name,kind=s.kind,source=s.source,output_kind=a.output_kind,
                  input_winding=str(s.input_winding),output_winding=None if s.output_winding is None else str(s.output_winding),
                  input_turns=inputs,output_samples=outputs,parts=len(parts))
        summary.append(info)
        if parts:
            boxes=[_bounds(p) for p in parts]
            lo=[min(b[0][i] for b in boxes) for i in range(3)]
            hi=[max(b[1][i] for b in boxes) for i in range(3)]
            groups.append((info,parts,lo,hi))
        if progress is not None:
            progress(s.name,len(parts),len(summary),len(stations))
    if not groups:
        raise ValueError("At least one geometry-producing station is required")
    # Independent demonstration stations on a two-column grid;
    # translation puts the entire conservative envelope above z=0.
    width=max(hi[0]-lo[0] for _,_,lo,hi in groups)+1
    depth=max(hi[1]-lo[1] for _,_,lo,hi in groups)+1
    all_parts=[]
    for i,(info,parts,lo,hi) in enumerate(groups):
        offset=[(i%2)*width-(lo[0]+hi[0])/2,(i//2)*depth-(lo[1]+hi[1])/2,-lo[2]]
        info["bounds"]=[[lo[j]+offset[j] for j in range(3)],[hi[j]+offset[j] for j in range(3)]]
        for part in parts:
            part["poses"]=[[*(p[j]+offset[j] for j in range(3)),p[3]] for p in part["poses"]]
            all_parts.append(part)
    return dict(version=1,name=recipe["name"],plan=plan,stations=summary,parts=all_parts,
                totals=dict(parts=count,vertices=vertices,faces=faces),
                midpoint_translation_error=max_translation,midpoint_angle_error=max_rotation,
                physical_connections_verified=False)
