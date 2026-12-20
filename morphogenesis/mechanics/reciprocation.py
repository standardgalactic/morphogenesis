"""Ideal, inline slider-crank kinematics and illustrative rigid components."""
from dataclasses import dataclass
from math import atan2, cos, hypot, isfinite, sin, sqrt, tau
from .assembly import base_plate, cylinder


@dataclass(frozen=True)
class SliderCrank:
    radius: float = .8
    rod_length: float = 2.4

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.radius,self.rod_length)):
            raise ValueError("Non-finite dimensions")
        # A conservative envelope for the reference parts, not a universal
        # slider-crank feasibility constraint.
        if not .25 <= self.radius <= 2 or not 2.8 <= self.rod_length/self.radius <= 6:
            raise ValueError("Require .25 <= crank radius <= 2 and 2.8 <= rod/radius <= 6")

    @property
    def stroke(self):
        return 2*self.radius

    @property
    def travel(self):
        return self.rod_length-self.radius,self.rod_length+self.radius


@dataclass(frozen=True)
class Pose:
    angle: float
    crankpin: tuple
    slider: float
    rod_angle: float
    slider_derivative: float


def pose(spec, turns):
    """Positive square-root assembly branch; derivative wrt crank radians."""
    if not isfinite(turns) or abs(turns)>1e6:
        raise ValueError("Unsupported crank time")
    theta=tau*turns
    x,y=spec.radius*cos(theta),spec.radius*sin(theta)
    d=sqrt(spec.rod_length**2-y*y)
    slider=x+d
    derivative=-y-x*y/d
    return Pose(theta,(x,y),slider,atan2(-y,d),derivative)


def animation_plan(frames_per_turn=60, fps=30):
    if type(frames_per_turn) is not int or not 24<=frames_per_turn<=120:
        raise ValueError("Frames per turn must be an integer in [24,120]")
    if type(fps) is not int or not 12<=fps<=60:
        raise ValueError("FPS must be an integer in [12,60]")
    return dict(frames_per_turn=frames_per_turn,fps=fps,frame_start=1,
                frame_end=frames_per_turn+1,duration_seconds=frames_per_turn/fps)


def joint_error(spec, pin, slider, rod_angle):
    """Residual between the rigid rod's far endpoint and the slider joint."""
    x,y=pin
    return hypot(x+spec.rod_length*cos(rod_angle)-slider,
                 y+spec.rod_length*sin(rod_angle))


def interpolation_report(spec, plan):
    """Sample linear translation/angle interpolation at interval midpoints."""
    n=plan["frames_per_turn"]
    poses=[pose(spec,i/n) for i in range(n+1)]
    exact=max(joint_error(spec,p.crankpin,p.slider,p.rod_angle) for p in poses)
    gaps=[]
    for a,b in zip(poses,poses[1:]):
        pin=tuple((x+y)/2 for x,y in zip(a.crankpin,b.crankpin))
        gaps.append(joint_error(spec,pin,(a.slider+b.slider)/2,
                                (a.rod_angle+b.rod_angle)/2))
    return dict(key_joint_residual=exact,midpoint_joint_residual=max(gaps),
                sampled_intervals=n)


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    position: tuple
    dimensions: tuple
    finish: str
    motion: str = "fixed"


def parts(spec):
    r,L=spec.radius,spec.rod_length
    lo,hi=spec.travel
    a,b=-1.35*r,hi+.65*r
    rail_lo,rail_hi=lo-.55*r,hi+.55*r
    return (
        Part("bedplate","box",((a+b)/2,0,-.68*r),(b-a,2.7*r,.20*r),"base"),
        Part("main_bearing","cylinder",(0,0,-.32*r),(.32*r,.52*r),"housing"),
        Part("crankwheel","cylinder",(0,0,.0),(1.16*r,.28*r),"gear0","wheel"),
        Part("crankpin","cylinder",(r,0,.39*r),(.17*r,.60*r),"shaft","pin"),
        Part("connecting_rod","rod",(r,0,.43*r),(L+.40*r,.38*r,.20*r),"gear1","rod"),
        Part("slider","box",(hi,0,.39*r),(.78*r,.73*r,.32*r),"gear2","slider"),
        Part("slider_pin","cylinder",(hi,0,.60*r),(.16*r,.28*r),"collar","slider"),
        Part("guide_bed","box",((rail_lo+rail_hi)/2,0,-.175*r),
             (rail_hi-rail_lo,.79*r,.81*r),"base"),
        Part("guide_left","box",((rail_lo+rail_hi)/2,-.52*r,-.08*r),
             (rail_hi-rail_lo,.25*r,1.0*r),"housing"),
        Part("guide_right","box",((rail_lo+rail_hi)/2,.52*r,-.08*r),
             (rail_hi-rail_lo,.25*r,1.0*r),"housing"),
    )


def mesh_for(part,spec):
    if part.kind=="cylinder":
        return cylinder(*part.dimensions,sides=48)
    vertices,faces=base_plate(*part.dimensions)
    if part.kind=="rod":
        # Local origin at the crankpin, far joint at x=L.
        vertices=[(x+spec.rod_length/2,y,z) for x,y,z in vertices]
    return vertices,faces


def transform(part,p):
    x,y,z=part.position
    angle=0.
    if part.motion=="wheel":
        angle=p.angle
    elif part.motion in ("pin","rod"):
        x,y=p.crankpin
        if part.motion=="rod":
            angle=p.rod_angle
    elif part.motion=="slider":
        x=p.slider
    return (x,y,z),angle


def animation_targets(part):
    return {"fixed":(), "wheel":("rotation",), "pin":("translation",),
            "rod":("translation","rotation"), "slider":("translation",)}[part.motion]
