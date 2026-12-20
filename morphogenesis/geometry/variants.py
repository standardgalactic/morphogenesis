"""Seeded variation recipes independent of Blender or external services."""

from dataclasses import asdict, dataclass, replace
from hashlib import sha256
import json
from math import isfinite
from random import Random

from .vessels import VESSELS, Vessel, vessel_mesh
from .lanterns import LANTERNS, Lantern, lantern_mesh
from .phyllotaxis import succulent, pinecone, seedhead, spherical_bud
from .crystals import cluster, dendrite, hopper, Mineral, place

FAMILIES = ("vessel","lantern","botanical","crystal")
BOTANY = {
    "jade_rosette":(succulent,32,76),
    "pinecone":(pinecone,64,144),
    "sunflower":(seedhead,144,288),
    "spherical_bud":(spherical_bud,72,200),
}
CRYSTALS = ("amethyst_cluster","quartz_cluster","bismuth_steps","silver_dendrite")
MAX_SEED = 2**32-1


def sample_recipe(family,seed,generator=None):
    if family not in FAMILIES or type(seed) is not int or not 0<=seed<=MAX_SEED:
        raise ValueError("Invalid family or seed")
    rng=Random(seed)
    choices={"vessel":tuple(VESSELS),"lantern":tuple(LANTERNS),
             "botanical":tuple(BOTANY),"crystal":CRYSTALS}[family]
    if generator is not None and generator not in choices:
        raise ValueError("Generator does not belong to family")
    name=generator or rng.choice(choices)
    if family=="vessel":
        base=VESSELS[name]
        turns=round(base.turns*rng.uniform(0.65,1.25),4)
        spec=replace(base,
            height=round(base.height*rng.uniform(0.75,1.35),4),
            foot=round(base.foot*rng.uniform(0.85,1.2),4),
            mouth=round(base.mouth*rng.uniform(0.85,1.2),4),
            belly=round(base.belly*rng.uniform(0.6,1.35),4),
            relief=round(base.relief*rng.uniform(0.65,1.25),4),
            turns=turns,
            axial=max(base.axial,int(4*base.ribs*abs(turns))+1))
        params=asdict(spec)
    elif family=="lantern":
        base=LANTERNS[name]
        columns=rng.choice((12,16,20))
        rows=rng.randint(4,7)
        turns=rng.uniform(-0.4,0.4)
        turns=max(-1.4*rows/columns,min(1.4*rows/columns,turns))
        spec=replace(base,columns=columns,rows=rows,
                     height=round(base.height*rng.uniform(0.8,1.35),4),
                     radius=round(base.radius*rng.uniform(0.9,1.3),4),
                     bulge=round(base.bulge*rng.uniform(0.6,1.5),4),
                     turns=round(turns,4),opening=round(rng.uniform(0.31,0.43),4))
        params=asdict(spec)
    elif family=="botanical":
        _,low,high=BOTANY[name]
        params={"count":rng.randint(low,high)}
    else:
        if name.endswith("cluster"):
            params={"count":rng.randint(10,28),"seed":seed}
        elif name=="silver_dendrite":
            params={"depth":rng.randint(1,3)}
        else:
            params={"steps":rng.randint(3,8),"seed":seed}
    color=[round(rng.uniform(0.07,0.65),4) for _ in range(3)]
    return {"schema_version":1,"family":family,"generator":name,
            "seed":seed,"parameters":params,"color":color}


@dataclass
class VariantMesh:
    vertices: list
    faces: list
    materials: list
    components: int


def _integer(params,key,low,high):
    value=params.get(key)
    if type(value) is not int or not low<=value<=high:
        raise ValueError(f"Invalid {key}")
    return value


def _exact(params,keys):
    if set(params)!=set(keys):
        raise ValueError("Unexpected or missing parameters")


def _bismuth(seed,steps):
    rng=Random(seed)
    asset=Mineral()
    for i,(x,y) in enumerate(((0,0),(-0.8,0.25),(0.72,0.52),(0.25,-0.75),(-0.58,-0.65))):
        size=rng.uniform(0.65,0.88) if i==0 else rng.uniform(0.28,0.52)
        v,f,m=hopper(size,rng.uniform(0.3,0.64),steps)
        asset.add(place(v,(x,y,0),(x*0.35,y*0.35,1),rng.uniform(-0.7,0.7)),f,m)
    return asset


def construct(recipe):
    """Validate the recipe and return geometry, with per-face material labels."""
    _exact(recipe,("schema_version","family","generator","seed","parameters","color"))
    _integer(recipe,"schema_version",1,1)
    _integer(recipe,"seed",0,MAX_SEED)
    family,name,params=recipe["family"],recipe["generator"],recipe["parameters"]
    color=recipe["color"]
    if not (isinstance(params,dict) and isinstance(color,list) and len(color)==3 and
            all(type(x) in (float,int) and isfinite(x) and 0<=x<=1 for x in color)):
        raise ValueError("Invalid recipe parameters or color")
    if family=="vessel" and name in VESSELS:
        _exact(params,asdict(VESSELS[name]))
        v,f=vessel_mesh(Vessel(**params))
        return VariantMesh(v,f,["variant"]*len(f),1)
    if family=="lantern" and name in LANTERNS:
        _exact(params,asdict(LANTERNS[name]))
        v,f=lantern_mesh(Lantern(**params))
        return VariantMesh(v,f,["variant"]*len(f),1)
    if family=="botanical" and name in BOTANY:
        _exact(params,("count",))
        func,low,high=BOTANY[name]
        asset=func(_integer(params,"count",low,high))
        return VariantMesh(asset.vertices,asset.faces,asset.materials,asset.organs+1)
    if family=="crystal" and name in CRYSTALS:
        if name.endswith("cluster"):
            _exact(params,("count","seed"))
            asset=cluster(_integer(params,"seed",0,MAX_SEED),name.split("_")[0],
                          _integer(params,"count",1,64))
        elif name=="silver_dendrite":
            _exact(params,("depth",))
            asset=dendrite(_integer(params,"depth",1,3))
        else:
            _exact(params,("steps","seed"))
            asset=_bismuth(_integer(params,"seed",0,MAX_SEED),_integer(params,"steps",2,9))
        return VariantMesh(asset.vertices,asset.faces,asset.materials,asset.components)
    raise ValueError("Unknown family or generator")


def recipe_id(recipe):
    payload=json.dumps(recipe,sort_keys=True,separators=(",",":"),allow_nan=False)
    digest=sha256(payload.encode()).hexdigest()[:10]
    return f"{recipe['generator']}-{recipe['seed']}-{digest}"
