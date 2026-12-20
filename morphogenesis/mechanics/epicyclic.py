"""Fixed-ring planetary transmission with ideal gear phases and ratios."""
from dataclasses import dataclass
from fractions import Fraction
from math import atan, cos, hypot, isfinite, lcm, pi, radians, sin, sqrt, tau
from .gears import Gear, gear_mesh
from .assembly import base_plate, cylinder


@dataclass(frozen=True)
class Planetary:
    sun: int = 24
    planet: int = 24
    planets: int = 3
    module: float = .10
    width: float = .30

    def __post_init__(self):
        if type(self.planets) is not int or not 2<=self.planets<=4:
            raise ValueError("Expected 2–4 equally spaced planets")
        self.sun_gear
        self.planet_gear
        if self.ring>96:
            raise ValueError("Internal ring tooth budget: at most 96")
        if (self.sun+self.ring)%self.planets:
            raise ValueError("Equal spacing requires (sun + ring) divisible by planet count")
        if 2*self.orbit*sin(pi/self.planets)<=2*self.planet_gear.outer:
            raise ValueError("Planet outside circles intersect")
        # Validate the internal tooth template before proceeding.
        ring_profile(self)

    @property
    def ring(self):
        return self.sun+2*self.planet

    @property
    def sun_gear(self):
        return Gear(teeth=self.sun,module=self.module,width=self.width,flank_samples=6)

    @property
    def planet_gear(self):
        return Gear(teeth=self.planet,module=self.module,width=self.width,flank_samples=6)

    @property
    def orbit(self):
        return self.module*(self.sun+self.planet)/2

    @property
    def carrier_ratio(self):
        return Fraction(self.sun,self.sun+self.ring)

    @property
    def planet_ratio(self):
        return self.carrier_ratio-Fraction(self.sun,self.planet)*(1-self.carrier_ratio)

    @property
    def ring_phase(self):
        return ((self.planet-2)*pi/self.ring)%(tau/self.ring)


def ring_profile(spec):
    """Sample an inward-pointing involute tooth with explicit root transition.

    Angular half-thickness increases from inward tip to outward root.
    The ring is an illustrative conjugate-profile approximation.
    """
    n,m=spec.ring,spec.module
    pitch=n*m/2
    base=pitch*cos(radians(20))
    tip,root=pitch-m,pitch+1.25*m
    step=tau/n
    if tip<=base:
        raise ValueError("Internal tip below base circle")
    def inv(r):
        t=sqrt((r/base)**2-1)
        return t-atan(t)
    def half(r):
        return (pi/2-.05)*m/(2*pitch)+inv(r)-inv(pitch)
    if not 0<half(tip)<half(root)<step/2:
        raise ValueError("Invalid internal tooth thickness")
    radii=[root+(tip-root)*i/8 for i in range(9)]
    flank=[(-half(r),r) for r in radii]
    h=half(tip)
    sector=[(-step/2,root),((-step/2+flank[0][0])/2,root),*flank,
            (-h/2,tip),(0.,tip),(h/2,tip),
            *((-a,r) for a,r in reversed(flank)),
            ((step/2-flank[0][0])/2,root)]
    return tuple((k*step+a,r) for k in range(n) for a,r in sector)


def ring_mesh(spec):
    profile=ring_profile(spec)
    outside=spec.ring*spec.module/2+3.4*spec.module
    n=len(profile)
    vertices=[(r*cos(a),r*sin(a),z)
              for outer,z in ((True,-spec.width/2),(True,spec.width/2),
                              (False,-spec.width/2),(False,spec.width/2))
              for a,r0 in profile for r in (outside if outer else r0,)]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+j,n+i),(n+i,n+j,3*n+j,3*n+i),
                      (2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j)))
    return vertices,faces


@dataclass(frozen=True)
class PlanetPose:
    azimuth: float
    center: tuple
    angle: float


@dataclass(frozen=True)
class Pose:
    sun: float
    ring: float
    carrier: float
    planets: tuple


def pose(spec,turns):
    if not isfinite(turns) or abs(turns)>1e6:
        raise ValueError("Unsupported driver time")
    sun=tau*turns
    carrier=float(spec.carrier_ratio)*sun
    planets=[]
    for i in range(spec.planets):
        phi=tau*i/spec.planets
        az=phi+carrier
        phase=phi+pi+(spec.sun*phi-pi)/spec.planet
        angle=phase+float(spec.planet_ratio)*sun
        planets.append(PlanetPose(az,(spec.orbit*cos(az),spec.orbit*sin(az)),angle))
    return Pose(sun,spec.ring_phase,carrier,tuple(planets))


def phase_residuals(spec,p):
    """Return signed nearest-period residuals in radians of tooth phase."""
    return tuple((
        ((spec.sun*(q.azimuth-p.sun)+spec.planet*(q.azimuth+pi-q.angle))%tau)-pi,
        ((spec.ring*(q.azimuth-p.ring)-spec.planet*(q.azimuth-q.angle))%tau)-pi
    ) for q in p.planets)


def animation_plan(spec,fps=24,frames_per_turn=24):
    if type(fps) is not int or not 12<=fps<=60:
        raise ValueError("FPS must be 12–60")
    if type(frames_per_turn) is not int or not 12<=frames_per_turn<=60:
        raise ValueError("Frames per sun turn must be 12–60")
    turns=lcm(spec.carrier_ratio.denominator,spec.planet_ratio.denominator)
    count=turns*frames_per_turn+1
    if count>241:
        raise ValueError(f"Full material cycle needs {count} keys; budget is 241")
    return dict(driver_turns=turns,frames_per_turn=frames_per_turn,fps=fps,
                frame_start=1,frame_end=count,duration_seconds=(count-1)/fps)


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    index: int | None
    z: float
    finish: str


def parts(spec):
    model=[Part("ring","ring",None,0.,"gear1"),
           Part("sun","sun",None,0.,"gear0"),
           Part("carrier_hub","hub",None,-spec.width*.9,"base")]
    for i in range(spec.planets):
        model.extend((Part(f"planet_{i+1}","planet",i,0.,"gear2"),
                      Part(f"arm_{i+1}","arm",i,-spec.width*.9,"base"),
                      Part(f"pin_{i+1}","pin",i,-spec.width*.25,"shaft")))
    return tuple(model)


def mesh_for(part,spec):
    if part.kind=="ring":
        return ring_mesh(spec)
    if part.kind=="sun":
        return gear_mesh(spec.sun_gear)
    if part.kind=="planet":
        return gear_mesh(spec.planet_gear)
    if part.kind=="hub":
        return cylinder(max(spec.sun_gear.bore*1.3,2*spec.module),spec.width*.55,sides=48)
    if part.kind=="pin":
        return cylinder(spec.planet_gear.bore*.88,spec.width*1.6,sides=48)
    if part.kind=="arm":
        v,f=base_plate(spec.orbit+spec.module*2,spec.planet_gear.bore*1.6,spec.width*.55)
        return [(x+spec.orbit/2,y,z) for x,y,z in v],f
    raise ValueError("Unknown part")


def transform(part,p):
    if part.kind=="ring":
        return (0.,0.,part.z),p.ring
    if part.kind=="sun":
        return (0.,0.,part.z),p.sun
    if part.kind=="hub":
        return (0.,0.,part.z),p.carrier
    q=p.planets[part.index]
    if part.kind=="arm":
        return (0.,0.,part.z),q.azimuth
    return (*q.center,part.z),q.angle if part.kind=="planet" else p.carrier


def animation_targets(part):
    return {"ring":(),"sun":("rotation",),"hub":("rotation",),"arm":("rotation",),
            "planet":("translation","rotation"),"pin":("translation","rotation")}[part.kind]


def orbit_residual(spec,p):
    return max(abs(hypot(*q.center)-spec.orbit) for q in p.planets)
