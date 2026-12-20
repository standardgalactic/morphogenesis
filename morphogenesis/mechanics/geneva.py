"""Ideal external Geneva indexing with a rounded radial slot template."""
from dataclasses import dataclass
from math import asin, atan2, cos, floor, hypot, isfinite, pi, sin, sqrt, tau
from .assembly import base_plate,cylinder


@dataclass(frozen=True)
class Geneva:
    slots: int = 4
    center_distance: float = 2.

    def __post_init__(self):
        if type(self.slots) is not int or not 4<=self.slots<=6:
            raise ValueError("Supported slot counts: 4–6")
        if not isfinite(self.center_distance) or not .8<=self.center_distance<=4:
            raise ValueError("Center distance must be in [.8, 4]")

    @property
    def sector(self):
        return tau/self.slots

    @property
    def half_index(self):
        return pi/self.slots

    @property
    def half_engagement(self):
        return pi/2-self.half_index

    @property
    def pin_orbit(self):
        return self.center_distance*sin(self.half_index)

    @property
    def wheel_radius(self):
        return self.center_distance*cos(self.half_index)

    @property
    def pin_radius(self):
        return .035*self.center_distance

    @property
    def slot_half_width(self):
        return .05*self.center_distance

    @property
    def slot_root_center(self):
        return self.center_distance-self.pin_orbit

    @property
    def dwell_fraction(self):
        return 1-self.half_engagement/pi


@dataclass(frozen=True)
class Pose:
    driver: float
    wheel: float
    pin: tuple
    engaged: bool
    slot: int
    wheel_derivative: float


def pose(spec, turns):
    """Start half a rotation before engagement; clockwise output indexing."""
    if not isfinite(turns) or abs(turns)>1e6:
        raise ValueError("Unsupported driver time")
    k=floor(turns)
    theta=tau*(turns-k)-pi
    beta=spec.half_engagement
    a,r=spec.center_distance,spec.pin_orbit
    engaged=-beta<=theta<=beta
    x,y=r*cos(theta),r*sin(theta)
    derivative=0.
    if theta < -beta:
        advance=0.
    elif theta > beta:
        advance=spec.sector
    else:
        delta=atan2(y,a-x)
        advance=delta+spec.half_index
        derivative=-(a*x-r*r)/(a*a-2*a*x+r*r)
    wheel=pi+spec.half_index-k*spec.sector-advance
    return Pose(tau*turns-pi,wheel,(x,y),engaged,k%spec.slots,derivative)


def local_pin(spec,p):
    """Driver-pin center expressed in active slot coordinates."""
    x,y=p.pin[0]-spec.center_distance,p.pin[1]
    angle=p.wheel+p.slot*spec.sector
    return x*cos(angle)+y*sin(angle),-x*sin(angle)+y*cos(angle)


def slot_outline(spec):
    """Simple concave outline with parallel slots and semicircular roots."""
    R,w,d=spec.wheel_radius,spec.slot_half_width,spec.slot_root_center
    mouth=sqrt(R*R-w*w)
    opening=asin(w/R)
    outline=[]
    for k in range(spec.slots):
        theta=k*spec.sector
        c,s=cos(theta),sin(theta)
        def add(x,y):
            outline.append((c*x-s*y,s*x+c*y))
        add(mouth,-w)
        add(d,-w)
        # Round closed end, clockwise around the concave recess.
        for j in range(1,13):
            phi=-pi/2-pi*j/12
            add(d+w*cos(phi),w*sin(phi))
        add(mouth,w)
        # Outer rim until the next slot mouth; endpoint supplied by next slot.
        for j in range(1,17):
            angle=opening+(spec.sector-2*opening)*j/17
            add(R*cos(angle),R*sin(angle))
    return tuple(outline)


def wheel_mesh(spec):
    outline=slot_outline(spec)
    n=len(outline)
    h=.16*spec.center_distance
    vertices=[(x,y,z) for z in (-h/2,h/2) for x,y in outline]
    faces=[(i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n)]
    faces.extend((tuple(reversed(range(n))),tuple(range(n,2*n))))
    return vertices,faces


def animation_plan(spec,fps=24,frames_per_turn=36):
    if type(fps) is not int or not 12<=fps<=60:
        raise ValueError("FPS must be 12–60")
    if type(frames_per_turn) is not int or not 24<=frames_per_turn<=60:
        raise ValueError("Frames per turn must be 24–60")
    keys=spec.slots*frames_per_turn+1
    if keys>241:
        raise ValueError(f"Full material cycle needs {keys} keys; budget is 241")
    return dict(driver_turns=spec.slots,fps=fps,frames_per_turn=frames_per_turn,
                frame_start=1,frame_end=keys,duration_seconds=(keys-1)/fps)


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    position: tuple
    dimensions: tuple
    finish: str
    motion: str="fixed"


def parts(spec):
    a=spec.center_distance
    left=-spec.pin_orbit-.16*a
    right=a+spec.wheel_radius+.16*a
    return (
        Part("bedplate","box",((left+right)/2,0,-.68*a),(right-left,2*spec.wheel_radius+.32*a,.16*a),"base"),
        Part("driver_bearing","cylinder",(0,0,-.40*a),(.14*a,.40*a),"housing"),
        Part("wheel_bearing","cylinder",(a,0,-.28*a),(.15*a,.64*a),"housing"),
        Part("driver_disk","cylinder",(0,0,-.12*a),(spec.pin_orbit+.07*a,.16*a),"gear0","driver"),
        Part("driver_pin","cylinder",(0,0,.055*a),(spec.pin_radius,.26*a),"shaft","pin"),
        Part("index_wheel","wheel",(a,0,.12*a),(),"gear1","wheel"),
        Part("wheel_cap","cylinder",(a,0,.24*a),(.11*a,.08*a),"collar","wheel"),
        Part("driver_cap","cylinder",(0,0,.005*a),(.09*a,.09*a),"collar","driver"),
    )


def mesh_for(part,spec):
    if part.kind=="wheel":
        return wheel_mesh(spec)
    if part.kind=="box":
        return base_plate(*part.dimensions)
    return cylinder(*part.dimensions,sides=48)


def transform(part,p):
    x,y,z=part.position
    angle=0.
    if part.motion=="driver":
        angle=p.driver
    elif part.motion=="wheel":
        angle=p.wheel
    elif part.motion=="pin":
        x,y=p.pin
    return (x,y,z),angle


def animation_targets(part):
    return {"fixed":(),"driver":("rotation",),"wheel":("rotation",),
            "pin":("translation",)}[part.motion]
