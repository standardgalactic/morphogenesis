"""Stylized astronomical automaton with rational, prescribed orbital periods."""
from dataclasses import dataclass
from fractions import Fraction
from math import cos,hypot,isfinite,lcm,pi,sin,tau
from .assembly import annulus,base_plate,cylinder


@dataclass(frozen=True)
class Orrery:
    scale: float = 1.
    reverse: bool = False

    def __post_init__(self):
        if not isfinite(self.scale) or not .5<=self.scale<=2:
            raise ValueError("Scale must be in [.5, 2]")
        if type(self.reverse) is not bool:
            raise ValueError("reverse must be boolean")


@dataclass(frozen=True)
class Orbit:
    name: str
    radius: float
    body_radius: float
    height: float
    arm_height: float
    phase: float
    ratio: Fraction


def orbits(spec):
    s=spec.scale
    sign=-1 if spec.reverse else 1
    return (
        Orbit("inner",1.30*s,.17*s,.78*s,.16*s,.35,sign*Fraction(3,2)),
        Orbit("middle",2.28*s,.25*s,1.04*s,.34*s,2.40,sign*Fraction(1)),
        Orbit("outer",3.42*s,.30*s,1.30*s,.52*s,4.65,sign*Fraction(1,2)),
    )


def moon_radius(spec):
    return .53*spec.scale


def moon_ratio(spec):
    # Absolute ratio; relative to the middle carrier it is +/-5/2.
    return (-1 if spec.reverse else 1)*Fraction(7,2)


@dataclass(frozen=True)
class OrbitPose:
    angle: float
    center: tuple


@dataclass(frozen=True)
class Pose:
    planets: tuple
    moon_angle: float
    moon_center: tuple


def pose(spec,turns):
    if not isfinite(turns) or abs(turns)>1e6:
        raise ValueError("Unsupported driver time")
    planets=[]
    for body in orbits(spec):
        angle=body.phase+tau*float(body.ratio)*turns
        planets.append(OrbitPose(angle,(body.radius*cos(angle),body.radius*sin(angle))))
    moon_angle=1.1+tau*float(moon_ratio(spec))*turns
    x,y=planets[1].center
    r=moon_radius(spec)
    return Pose(tuple(planets),moon_angle,(x+r*cos(moon_angle),y+r*sin(moon_angle)))


def animation_plan(spec,fps=24,frames_per_turn=60):
    if type(fps) is not int or not 12<=fps<=60:
        raise ValueError("FPS must be 12–60")
    if type(frames_per_turn) is not int or not 24<=frames_per_turn<=120:
        raise ValueError("Frames per drive turn must be 24–120")
    turns=lcm(*(o.ratio.denominator for o in orbits(spec)),moon_ratio(spec).denominator)
    keys=turns*frames_per_turn+1
    if keys>241:
        raise ValueError(f"Predicted {keys} keys exceeds 241")
    return dict(driver_turns=turns,frames_per_turn=frames_per_turn,fps=fps,
                frame_start=1,frame_end=keys,duration_seconds=(keys-1)/fps)


def sphere(radius, segments=32, rings=16):
    """UV sphere with single pole vertices and outward winding."""
    if radius<=0 or not isfinite(radius) or not 8<=segments<=64 or not 4<=rings<=32:
        raise ValueError("Unsupported sphere geometry")
    vertices=[(0.,0.,radius)]
    for j in range(1,rings):
        phi=pi*j/rings
        vertices.extend((radius*sin(phi)*cos(tau*i/segments),
                         radius*sin(phi)*sin(tau*i/segments),radius*cos(phi))
                        for i in range(segments))
    south=len(vertices)
    vertices.append((0.,0.,-radius))
    f=[(0,1+i,1+(i+1)%segments) for i in range(segments)]
    for j in range(rings-2):
        a=1+j*segments
        b=a+segments
        f.extend((a+i,b+i,b+(i+1)%segments,a+(i+1)%segments) for i in range(segments))
    a=1+(rings-2)*segments
    f.extend((a+i,south,a+(i+1)%segments) for i in range(segments))
    return vertices,f


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    index: int | None
    z: float
    dimensions: tuple
    finish: str
    motion: str="fixed"


def parts(spec):
    s=spec.scale
    model=[
        Part("plinth","cylinder",None,-.24*s,(3.83*s,.24*s),"base"),
        Part("rim","annulus",None,-.105*s,(3.79*s,3.68*s,.03*s),"brass"),
        Part("central_column","cylinder",None,.32*s,(.14*s,.88*s),"brass"),
        Part("central_sun","sphere",None,1.05*s,(.43*s,),"sun"),
    ]
    for i,o in enumerate(orbits(spec)):
        model.append(Part(o.name+"_track","annulus",i,-.105*s,
                          (o.radius+.018*s,o.radius-.018*s,.03*s),"brass"))
        model.append(Part(o.name+"_hub","cylinder",i,o.arm_height,
                          (.21*s,.11*s),"brass","orbit_arm"))
        model.append(Part(o.name+"_arm","arm",i,o.arm_height,
                          (o.radius+.12*s,.15*s,.09*s),"brass","orbit_arm"))
        bottom=o.arm_height+.045*s
        top=o.height-o.body_radius+.015*s
        model.append(Part(o.name+"_stem","cylinder",i,(bottom+top)/2,
                          (.045*s,top-bottom),"steel","planet"))
        model.append(Part(o.name+"_body","sphere",i,o.height,
                          (o.body_radius,),("jade","blue","copper")[i],"planet"))
    middle=orbits(spec)[1]
    arm_z=middle.height-middle.body_radius-.025*s
    moon_z=middle.height+.03*s
    model.extend((
        Part("moon_arm","arm",1,arm_z,(moon_radius(spec)+.06*s,.085*s,.05*s),"steel","moon_arm"),
        Part("moon_stem","cylinder",1,(arm_z+.025*s+moon_z-.09*s)/2,
             (.028*s,moon_z-.09*s-arm_z-.025*s),"steel","moon"),
        Part("moon_body","sphere",1,moon_z,(.10*s,),"silver","moon"),
    ))
    return tuple(model)


def mesh_for(part,spec):
    if part.kind=="sphere":
        return sphere(*part.dimensions)
    if part.kind=="cylinder":
        return cylinder(*part.dimensions,sides=64)
    if part.kind=="annulus":
        return annulus(*part.dimensions,sides=96)
    if part.kind=="arm":
        vertices,faces=base_plate(*part.dimensions)
        radius=moon_radius(spec) if part.motion=="moon_arm" else orbits(spec)[part.index].radius
        return [(x+radius/2,y,z) for x,y,z in vertices],faces
    raise ValueError("Unknown component kind")


def transform(part,p):
    angle=0.
    x=y=0.
    if part.motion=="orbit_arm":
        angle=p.planets[part.index].angle
    elif part.motion=="planet":
        x,y=p.planets[part.index].center
    elif part.motion=="moon_arm":
        x,y=p.planets[1].center
        angle=p.moon_angle
    elif part.motion=="moon":
        x,y=p.moon_center
    return (x,y,part.z),angle


def animation_targets(part):
    return {"fixed":(),"orbit_arm":("rotation",),"planet":("translation",),
            "moon_arm":("translation","rotation"),"moon":("translation",)}[part.motion]


def radius_residuals(spec,p):
    planet=max(abs(hypot(*q.center)-o.radius) for o,q in zip(orbits(spec),p.planets))
    dx=p.moon_center[0]-p.planets[1].center[0]
    dy=p.moon_center[1]-p.planets[1].center[1]
    return planet,abs(hypot(dx,dy)-moon_radius(spec))
