"""Ideal eccentric disk and inline translating roller-follower model."""
from dataclasses import dataclass
from math import cos, hypot, isfinite, sin, sqrt, tau
from .assembly import base_plate, cylinder
from .reciprocation import animation_plan


@dataclass(frozen=True)
class EccentricCam:
    radius: float = .85
    eccentricity: float = .25
    roller_radius: float = .24

    def __post_init__(self):
        if not all(isfinite(v) for v in (self.radius,self.eccentricity,self.roller_radius)):
            raise ValueError("Non-finite dimensions")
        if not .35 <= self.radius <= 2:
            raise ValueError("Cam radius must be in [.35, 2]")
        if not .10 <= self.eccentricity/self.radius <= .45:
            raise ValueError("Eccentricity/cam radius must be in [.10, .45]")
        if not .20 <= self.roller_radius/self.radius <= .40:
            raise ValueError("Roller/cam radius must be in [.20, .40]")

    @property
    def separation(self):
        return self.radius+self.roller_radius

    @property
    def stroke(self):
        return 2*self.eccentricity

    @property
    def travel(self):
        return self.separation-self.eccentricity,self.separation+self.eccentricity


@dataclass(frozen=True)
class CamPose:
    angle: float
    center: tuple
    follower: float
    derivative: float
    contact: tuple


def pose(spec, turns):
    """Upper intersection of the follower axis and the expanded cam circle."""
    if not isfinite(turns) or abs(turns)>1e6:
        raise ValueError("Unsupported crank time")
    theta=tau*turns
    x,y=spec.eccentricity*cos(theta),spec.eccentricity*sin(theta)
    d=sqrt(spec.separation**2-x*x)
    follower=y+d
    # Unit vector from cam center toward roller center.
    nx,ny=-x/spec.separation,d/spec.separation
    return CamPose(theta,(x,y),follower,
                   x+x*y/d,(x+spec.radius*nx,y+spec.radius*ny))


def contact_residual(spec,angle,follower):
    x,y=spec.eccentricity*cos(angle),spec.eccentricity*sin(angle)
    return hypot(x,follower-y)-spec.separation


def interpolation_report(spec,plan):
    n=plan["frames_per_turn"]
    samples=[pose(spec,i/n) for i in range(n+1)]
    keys=[abs(contact_residual(spec,p.angle,p.follower)) for p in samples]
    mids=[contact_residual(spec,(a.angle+b.angle)/2,(a.follower+b.follower)/2)
          for a,b in zip(samples,samples[1:])]
    return dict(key_contact_residual=max(keys),midpoint_max_gap=max(0.,*mids),
                midpoint_max_penetration=max(0.,*(-v for v in mids)),
                sampled_intervals=n)


@dataclass(frozen=True)
class CamPart:
    name: str
    kind: str
    position: tuple
    dimensions: tuple
    finish: str
    motion: str = "fixed"


def parts(spec):
    r,e=spec.radius,spec.eccentricity
    lo,hi=spec.travel
    a,b=-r-e-.22*r,hi+1.94*r
    guide_lo,guide_hi=r+e+.18*r,hi+1.8*r
    g=(guide_lo+guide_hi)/2
    length=guide_hi-guide_lo
    return (
        CamPart("bedplate","box",(0,(a+b)/2,-.60*r),(2*(r+e+.22*r),b-a,.20*r),"base"),
        CamPart("main_bearing","cylinder",(0,0,-.30*r),(.31*r,.40*r),"housing"),
        CamPart("cam","eccentric",(0,0,0),(r,.34*r),"gear0","cam"),
        CamPart("shaft_cap","cylinder",(0,0,.23*r),(.19*r,.16*r),"shaft"),
        CamPart("roller","cylinder",(0,hi,0),(spec.roller_radius,.34*r),"gear1","follower"),
        CamPart("roller_pin","cylinder",(0,hi,.28*r),(.12*r,.30*r),"collar","follower"),
        CamPart("follower_stem","stem",(0,hi,.29*r),(.36*r,1.80*r,.21*r),"gear2","follower"),
        CamPart("guide_bed","box",(0,g,-.1575*r),(.44*r,length,.685*r),"base"),
        CamPart("guide_left","box",(-.31*r,g,-.04*r),(.18*r,length,.92*r),"housing"),
        CamPart("guide_right","box",(.31*r,g,-.04*r),(.18*r,length,.92*r),"housing"),
    )


def mesh_for(part,spec):
    if part.kind in ("cylinder","eccentric"):
        vertices,faces=cylinder(*part.dimensions,sides=64)
        if part.kind=="eccentric":
            vertices=[(x+spec.eccentricity,y,z) for x,y,z in vertices]
    else:
        vertices,faces=base_plate(*part.dimensions)
        if part.kind=="stem":
            # Local origin at roller center; stem runs along +Y.
            vertices=[(x,y+.78*spec.radius,z) for x,y,z in vertices]
    return vertices,faces


def transform(part,p):
    x,y,z=part.position
    angle=0.
    if part.motion=="cam":
        angle=p.angle
    elif part.motion=="follower":
        y=p.follower
    return (x,y,z),angle


def animation_targets(part):
    return {"fixed":(),"cam":("rotation",),"follower":("translation",)}[part.motion]
