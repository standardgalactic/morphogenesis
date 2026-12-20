"""Bounded, seeded search over declarative mechanism recipes (no Blender)."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
from hashlib import sha256
import json
from pathlib import Path
import random
from time import monotonic

from .composition import REGISTRY, compile_graph, compile_scene
from .gears import profile
from .epicyclic import ring_profile
from .morphology import spatial_metrics


GEOMETRY_KINDS = tuple(sorted(set(REGISTRY)-{"ratio"}))
ALL_KINDS = tuple(sorted(REGISTRY))


@dataclass(frozen=True)
class Options:
    seed: int = 42
    count: int = 6
    min_stations: int = 2
    max_stations: int = 5
    max_keys: int = 241
    max_parts: int = 120
    max_vertices: int = 100000
    max_faces: int = 100000
    fps: int = 24
    frames_per_turn: int = 36
    kinds: tuple = ALL_KINDS

    def __post_init__(self):
        for name, lo, hi in (
            ("seed",0,2147483647),("count",1,32),("min_stations",1,8),
            ("max_stations",1,8),("max_keys",2,241),("max_parts",1,120),
            ("max_vertices",16,100000),("max_faces",10,100000),
            ("fps",12,60),("frames_per_turn",24,120),
        ):
            value=getattr(self,name)
            if type(value) is not int or not lo<=value<=hi:
                raise ValueError(f"{name} must be in [{lo}, {hi}]")
        if self.min_stations>self.max_stations:
            raise ValueError("min_stations exceeds max_stations")
        if self.frames_per_turn+1>self.max_keys:
            raise ValueError("No complete drive turn fits the key budget")
        if (not isinstance(self.kinds,tuple) or not self.kinds
                or any(k not in ALL_KINDS for k in self.kinds)
                or not any(k in GEOMETRY_KINDS for k in self.kinds)):
            raise ValueError("Select at least one supported geometric kind")
        # Canonical order ensures reordering --kinds does not change a seed.
        object.__setattr__(self,"kinds",tuple(sorted(set(self.kinds))))


def parameters(rng,kind):
    """Constrained, discrete design families; no arbitrary code generation."""
    if kind=="ratio":
        return {"ratio":rng.choice(("1/2","2","-1","-1/2","3/2","2/3"))}
    if kind=="gear_train":
        return {"teeth":list(rng.choice(((20,20),(24,24),(24,36),(24,48),
                   (36,24),(48,24),(24,36,24),(24,48,24),(36,36,36))))}
    if kind=="planetary":
        teeth=rng.choice((18,20,24,28,30))
        planets=rng.choice(tuple(p for p in (2,3,4) if 4*teeth%p==0))
        return dict(sun=teeth,planet=teeth,planets=planets,
                    module=rng.choice((.08,.10,.12)),width=rng.choice((.24,.30,.36)))
    if kind=="geneva":
        return dict(slots=rng.choice((4,5,6)),center_distance=rng.choice((1.2,1.6,2.,2.4,3.)))
    if kind=="slider_crank":
        r=rng.choice((.5,.65,.8,1.,1.25))
        return dict(radius=r,rod_length=round(r*rng.choice((3.,3.5,4.,4.5,5.)),4))
    if kind=="eccentric_cam":
        r=rng.choice((.5,.7,.85,1.,1.2))
        return dict(radius=r,eccentricity=round(r*rng.choice((.15,.2,.3,.4)),4),
                    roller_radius=round(r*rng.choice((.24,.28,.32,.36)),4))
    if kind=="orrery":
        return dict(scale=rng.choice((.65,.8,1.,1.25,1.5)),reverse=rng.choice((False,True)))
    raise ValueError(f"No parameter family for {kind}")


def propose(rng,options):
    """Construct an acyclic graph; only rotational outputs become sources."""
    entries=[]
    sources=["drive"]
    count=rng.randint(options.min_stations,options.max_stations)
    forced=None
    visible=tuple(k for k in options.kinds if k in GEOMETRY_KINDS)
    for i in range(count):
        # A ratio has no geometry; ensure it feeds a subsequent visible station.
        kind=rng.choice(visible if i==count-1 or forced else options.kinds)
        source=forced or (rng.choice(sources[1:]) if len(sources)>1 and rng.random()<.7 else "drive")
        name=f"s{i+1:02d}_{kind}"
        entries.append(dict(id=name,kind=kind,source=source,parameters=parameters(rng,kind)))
        if REGISTRY[kind].output_kind=="rotation":
            sources.append(name)
        forced=name if kind=="ratio" else None
    return dict(version=1,name="candidate",fps=options.fps,
                frames_per_turn=options.frames_per_turn,stations=entries)


def geometry_bound(stations,plan):
    """Conservative counts before allocating any three-dimensional meshes.

    Gear and internal-ring counts follow their 2D contour lengths. All
    other reference components currently fit within 512 vertices/faces.
    Check the bound against actual meshes during full validation.
    """
    parts=vertices=faces=poses=tracks=0
    for station in stations:
        a,s=station.adapter,station.spec
        for p in a.parts(s):
            bound=512
            if station.kind=="gear_train" and p.kind=="gear":
                bound=4*len(profile(s[0][p.rotor].gear))
            elif station.kind=="planetary":
                if p.kind=="ring":
                    bound=4*len(ring_profile(s))
                elif p.kind in ("sun","planet"):
                    bound=4*len(profile(s.sun_gear if p.kind=="sun" else s.planet_gear))
            parts+=1
            vertices+=bound
            faces+=bound
            channels=a.tracks(p)
            tracks+=len(channels)
            poses+=plan["keys"] if channels else 1
    return dict(parts=parts,vertices=vertices,faces=faces,pose_records=poses,channels=tracks)


def fingerprint(recipe):
    data={k:v for k,v in recipe.items() if k!="name"}
    return sha256(json.dumps(data,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def enforce_budget(options,plan,bound):
    for name,actual,limit in (
        ("keys",plan["keys"],options.max_keys),("parts",bound["parts"],options.max_parts),
        ("vertices",bound["vertices"],options.max_vertices),("faces",bound["faces"],options.max_faces),
    ):
        if actual>limit:
            raise ValueError(f"{name} estimate {actual} exceeds budget {limit}")


def assess(recipe,options,plan_only=False):
    stations,plan=compile_graph(recipe)
    bound=geometry_bound(stations,plan)
    enforce_budget(options,plan,bound)
    result=dict(plan=plan,geometry_upper_bound=bound,validation="planned")
    if not plan_only:
        scene=compile_scene(recipe)
        actual=scene["totals"]
        if any(actual[k]>bound[k] for k in actual):
            raise RuntimeError("Geometry exceeded predicted upper bound; update estimator")
        enforce_budget(options,plan,actual)
        result.update(validation="mesh_and_motion",geometry=actual,
                      spatial=spatial_metrics(scene),
                      midpoint_translation_error=scene["midpoint_translation_error"],
                      midpoint_angle_error=scene["midpoint_angle_error"],
                      physical_connections_verified=False)
    return result


def search(options,*,plan_only=False,max_attempts=None,seconds=None,progress=None,checkpoint=None):
    """Return deterministic candidates within explicit search limits.

    A wall-clock limit is checked between attempts; it can truncate the
    deterministic sequence, but cannot change recipes already accepted.
    """
    if max_attempts is None:
        max_attempts=min(256,8*options.count)
    if type(max_attempts) is not int or not 1<=max_attempts<=256:
        raise ValueError("max_attempts must be in [1,256]")
    if seconds is not None and not 0<seconds<=120:
        raise ValueError("seconds must be in (0,120]")
    rng=random.Random(options.seed)
    start=monotonic()
    accepted=[]
    rejected=Counter()
    seen=set()
    attempts=0
    status="attempt_budget"
    while attempts<max_attempts:
        if seconds is not None and monotonic()-start>=seconds:
            status="time_budget"
            break
        attempts+=1
        recipe=propose(rng,options)
        digest=fingerprint(recipe)
        recipe["name"]=f"machine_{options.seed}_{len(accepted)+1:03d}"
        reason=None
        if digest in seen:
            reason="duplicate recipe"
        else:
            seen.add(digest)
            try:
                report=assess(recipe,options,plan_only)
            except ValueError as exc:
                reason=str(exc)
        if reason is not None:
            rejected[reason]+=1
        else:
            accepted.append(dict(recipe=recipe,sha256=digest,**report))
        elapsed=monotonic()-start
        if progress is not None:
            progress(attempts,len(accepted),options.count,elapsed,reason,
                     accepted[-1] if reason is None else None)
        if checkpoint is not None:
            checkpoint(accepted,rejected,attempts,"running")
        if len(accepted)==options.count:
            status="complete"
            break
    result=dict(version=1,options=asdict(options),plan_only=plan_only,
                status=status,attempts=attempts,accepted=accepted,rejected=dict(rejected),
                physical_connections_verified=False)
    return result


def write_json(path,value):
    # Each checkpoint is atomic on the destination filesystem.
    temp=path.with_suffix(path.suffix+".tmp")
    temp.write_text(json.dumps(value,indent=2,allow_nan=False)+"\n")
    temp.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name,default in (("seed",42),("count",6),("min-stations",2),("max-stations",5),
                         ("max-keys",241),("max-parts",120),("max-vertices",100000),
                         ("max-faces",100000),("fps",24),("frames-per-turn",36)):
        parser.add_argument("--"+name,type=int,default=default)
    parser.add_argument("--kinds",nargs="+",choices=ALL_KINDS,default=ALL_KINDS)
    parser.add_argument("--plan-only",action="store_true")
    parser.add_argument("--max-attempts",type=int)
    parser.add_argument("--time-budget",type=float,default=20.,help="Soft seconds limit between attempts")
    parser.add_argument("--output",type=Path,help="New directory for recipes and catalogue")
    args=parser.parse_args()
    opts={k:getattr(args,k) for k in Options.__dataclass_fields__}
    opts["kinds"]=tuple(opts["kinds"])
    try:
        options=Options(**opts)
        cap=args.max_attempts if args.max_attempts is not None else min(256,8*options.count)
        if not 1<=cap<=256 or not 0<args.time_budget<=120:
            raise ValueError("Attempt/time budget out of range")
        path=args.output or Path("manifests/mechanics/generated")/f"seed-{options.seed}"
        path.mkdir(parents=True,exist_ok=False)
        print(f"Seed {options.seed}; target {options.count}; up to {cap} attempts; "
              f"{args.time_budget:g}s soft time budget; {'plan only' if args.plan_only else 'mesh validation'}",flush=True)
        written=set()
        def checkpoint(accepted,rejected,attempts,status):
            for entry in accepted:
                recipe=entry["recipe"]
                name=recipe["name"]
                if name not in written:
                    write_json(path/f"{name}.json",recipe)
                    written.add(name)
            catalogue=dict(version=1,options=asdict(options),plan_only=args.plan_only,
                           status=status,attempts=attempts,accepted=accepted,rejected=dict(rejected),
                           physical_connections_verified=False)
            write_json(path/"catalogue.json",catalogue)
        def progress(attempt,done,target,elapsed,reason,entry):
            eta=f"{elapsed/done*(target-done):.1f}s" if done else "pending"
            if reason:
                print(f"Attempt {attempt}/{cap}: rejected ({reason}); {done}/{target} accepted; "
                      f"elapsed={elapsed:.2f}s ETA={eta}",flush=True)
            else:
                print(f"[{done}/{target}] {entry['recipe']['name']} "
                      f"keys={entry['plan']['keys']} parts={entry['geometry_upper_bound']['parts']} "
                      f"attempt={attempt}/{cap} elapsed={elapsed:.2f}s ETA={eta}",flush=True)
        checkpoint([],{},0,"running")
        result=search(options,plan_only=args.plan_only,max_attempts=cap,
                      seconds=args.time_budget,progress=progress,checkpoint=checkpoint)
        write_json(path/"catalogue.json",result)
        print(f"{result['status']}: {len(result['accepted'])}/{options.count} recipes in "
              f"{result['attempts']} attempts; {path/'catalogue.json'}",flush=True)
        return 0 if result["status"]=="complete" else 2
    except (OSError,ValueError) as exc:
        parser.exit(1,f"Rejected: {exc}\n")


if __name__=="__main__":
    raise SystemExit(main())
