"""Reference external spur gears with sampled involute flanks.

This is a geometric model, not a cutter specification or contact solver.
"""
from dataclasses import dataclass
from math import atan, cos, sin, sqrt, pi, tau, radians, isfinite


@dataclass(frozen=True)
class Gear:
    teeth: int = 24
    module: float = .12
    pressure_angle: float = 20.
    width: float = .36
    bore_ratio: float = .32
    backlash_ratio: float = .05
    flank_samples: int = 10

    def __post_init__(self):
        if type(self.teeth) is not int or not 18 <= self.teeth <= 96:
            raise ValueError("Supported tooth count: 18–96")
        if type(self.flank_samples) is not int or not 3 <= self.flank_samples <= 20:
            raise ValueError("Supported flank samples: 3–20")
        for name, lo, hi in (
            ("module", .02, 1.), ("pressure_angle", 20., 25.),
            ("width", .02, 5.), ("bore_ratio", .05, .75),
            ("backlash_ratio", 0., .20),
        ):
            value = getattr(self, name)
            if not isfinite(value) or not lo <= value <= hi:
                raise ValueError(f"{name} must lie in [{lo}, {hi}]")
        if self.bore >= self.root:
            raise ValueError("Bore intersects the root circle")
        if self.half_angle(self.outer) <= 0:
            raise ValueError("Tooth tip has non-positive angular width")
        if self.root_half_angle >= self.step/2:
            raise ValueError("No positive root-space width")

    @property
    def pitch(self):
        return self.module*self.teeth/2

    @property
    def base(self):
        return self.pitch*cos(radians(self.pressure_angle))

    @property
    def root(self):
        return self.pitch-1.25*self.module

    @property
    def outer(self):
        return self.pitch+self.module

    @property
    def bore(self):
        return self.pitch*self.bore_ratio

    @property
    def step(self):
        return tau/self.teeth

    @property
    def pitch_thickness(self):
        return self.module*(pi/2-self.backlash_ratio)

    def involute_parameter(self, radius):
        if radius < self.base:
            raise ValueError("Involute undefined below base circle")
        return sqrt(max(0., (radius/self.base)**2-1))

    def half_angle(self, radius):
        t = self.involute_parameter(radius)
        tp = self.involute_parameter(self.pitch)
        return self.pitch_thickness/(2*self.pitch)+(tp-atan(tp))-(t-atan(t))

    @property
    def flank_start(self):
        return max(self.base, self.root)

    @property
    def root_half_angle(self):
        h = self.half_angle(self.flank_start)
        # Below the base circle, a short sloping transition approximates
        # the root flank, rather than extrapolating an involute.
        if self.root < self.base:
            h += .12*(self.step/2-h)
        return h


def tooth_profile(g):
    """One tooth sector as strictly increasing (angle, radius) samples.

    Starts at the preceding root-space center; excludes the next center.
    """
    end = -g.root_half_angle
    left = [(-g.step/2, g.root), ((-g.step/2+end)/2, g.root), (end, g.root)]
    if g.root < g.base:
        left.append((-g.half_angle(g.base), g.base))
    t0 = g.involute_parameter(g.flank_start)
    t1 = g.involute_parameter(g.outer)
    for i in range(1, g.flank_samples+1):
        t = t0+(t1-t0)*i/g.flank_samples
        r = g.base*sqrt(1+t*t)
        left.append((-g.half_angle(r), r))
    h = g.half_angle(g.outer)
    tip = [(-h+2*h*i/4, g.outer) for i in range(1, 4)]
    return tuple(left+tip+[(-a, r) for a, r in reversed(left[1:])])


def profile(g):
    sector = tooth_profile(g)
    return tuple((k*g.step+a, r) for k in range(g.teeth) for a, r in sector)


def gear_mesh(g):
    """Extrude the outer polygon and a concentric polygonal through-bore."""
    ring = profile(g)
    n = len(ring)
    vertices = []
    for inner, z in ((False, -g.width/2), (False, g.width/2),
                     (True, -g.width/2), (True, g.width/2)):
        for a, r in ring:
            r = g.bore if inner else r
            vertices.append((r*cos(a), r*sin(a), z))
    faces = []
    for i in range(n):
        j = (i+1)%n
        faces.extend((
            (i, j, n+j, n+i),                 # outer wall
            (n+i, n+j, 3*n+j, 3*n+i),         # upper annulus
            (2*n+i, 3*n+i, 3*n+j, 2*n+j),     # bore wall
            (i, 2*n+i, 2*n+j, j),             # lower annulus
        ))
    return vertices, faces


def pair_layout(first, second):
    if abs(first.module-second.module) > 1e-12:
        raise ValueError("Mating gears require the same module")
    if abs(first.pressure_angle-second.pressure_angle) > 1e-12:
        raise ValueError("Mating gears require the same pressure angle")
    return {
        "center_distance": first.pitch+second.pitch,
        "rotation_ratio": -first.teeth/second.teeth,
        "first_phase": 0.,
        "second_phase": pi-second.step/2,
        "model": "reference external gear placement; contact not certified",
    }
