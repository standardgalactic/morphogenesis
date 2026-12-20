"""Analytic external-gear coupling along a straight line of parallel axes."""
from dataclasses import dataclass
from fractions import Fraction
from math import cos, sin, pi, tau, lcm, isfinite
from .gears import Gear, profile, pair_layout


@dataclass(frozen=True)
class Rotor:
    gear: Gear
    x: float
    phase: float
    ratio: Fraction

    def angle(self, driver_turns):
        return self.phase+tau*float(self.ratio)*driver_turns


def train(gears):
    """Return rotors with alternating ideal ratios and mesh phases."""
    gears = tuple(gears)
    if not 2 <= len(gears) <= 5:
        raise ValueError("Expected two to five gears")
    if not all(isinstance(g, Gear) for g in gears):
        raise ValueError("Every part must be a Gear")
    rotors = [Rotor(gears[0], 0., 0., Fraction(1))]
    for g in gears[1:]:
        previous = rotors[-1]
        p = pair_layout(previous.gear, g)
        # At their common centerline, the two local tooth coordinates
        # sum to one half of a tooth period, modulo a whole tooth.
        phase = (pi-g.step*(.5+previous.phase/previous.gear.step)) % g.step
        ratio = -previous.ratio*Fraction(previous.gear.teeth, g.teeth)
        rotors.append(Rotor(g, previous.x+p["center_distance"], phase, ratio))
    return tuple(rotors)


def cycle_turns(rotors):
    """Integer driver turns required for all full material rotations."""
    return lcm(*(r.ratio.denominator for r in rotors))


def animation_plan(rotors, fps=24, frames_per_turn=24, max_frames=241):
    if type(fps) is not int or not 12 <= fps <= 60:
        raise ValueError("FPS must be an integer between 12 and 60")
    if type(frames_per_turn) is not int or not 12 <= frames_per_turn <= 60:
        raise ValueError("Frames per turn must be 12–60")
    if type(max_frames) is not int or not 2 <= max_frames <= 241:
        raise ValueError("Frame budget must lie in [2, 241]")
    # Avoid more than 90 degrees of rotation between adjacent keys.
    # glTF interpolation must not take the short path around a large step.
    if max(abs(r.ratio) for r in rotors)*4 > frames_per_turn:
        raise ValueError("Too few frames per turn for the fastest gear")
    turns = cycle_turns(rotors)
    intervals = turns*frames_per_turn
    if intervals+1 > max_frames:
        raise ValueError(f"Predicted {intervals+1} keys exceeds budget {max_frames}")
    return {"driver_turns": turns, "fps": fps, "frames_per_turn": frames_per_turn,
            "frame_start": 1, "frame_end": intervals+1,
            "duration_seconds": intervals/fps}


def pose(rotors, driver_turns):
    if not isfinite(driver_turns):
        raise ValueError("Non-finite time")
    return tuple(r.angle(driver_turns) for r in rotors)


def outline(rotor, driver_turns, radial_samples=None):
    points = profile(rotor.gear) if radial_samples is None else radial_samples
    phase = rotor.angle(driver_turns)
    return tuple((rotor.x+r*cos(a+phase), r*sin(a+phase)) for a,r in points)


def _cross(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def proper_boundary_crossing(a,b):
    """Strict segment crossings of two outer polygon boundaries.

    Tangencies and coincident edges are not counted. This alone is not
    a general polygon containment or contact solver.
    """
    min_x=max(min(p[0] for p in a),min(p[0] for p in b))
    max_x=min(max(p[0] for p in a),max(p[0] for p in b))
    if min_x >= max_x:
        return False

    def edges(points):
        return [(p,q) for p,q in zip(points,points[1:]+points[:1])
                if min(p[0],q[0]) <= max_x and max(p[0],q[0]) >= min_x]

    be=edges(b)
    for p,q in edges(a):
        for r,s in be:
            if (max(p[0],q[0]) < min(r[0],s[0]) or
                max(r[0],s[0]) < min(p[0],q[0]) or
                max(p[1],q[1]) < min(r[1],s[1]) or
                max(r[1],s[1]) < min(p[1],q[1])):
                continue
            c1,c2,c3,c4=_cross(p,q,r),_cross(p,q,s),_cross(r,s,p),_cross(r,s,q)
            if c1*c2 < 0 and c3*c4 < 0:
                return True
    return False


def interference_sample(rotors, samples=24):
    """Sample one driving tooth pitch for each adjacent mesh.

    Tooth symmetry repeats the outline relative configuration every
    driving-gear tooth pitch. No guarantee is made between samples.
    """
    if type(samples) is not int or not 8 <= samples <= 96:
        raise ValueError("Interference sample budget is 8–96 per mesh")
    result = []
    for i,(a,b) in enumerate(zip(rotors,rotors[1:])):
        p,q = profile(a.gear),profile(b.gear)
        period = 1/(a.gear.teeth*abs(float(a.ratio)))
        crossing = []
        for j in range(samples):
            t=period*j/samples
            if proper_boundary_crossing(outline(a,t,p),outline(b,t,q)):
                crossing.append(j)
        result.append({"parts":[i,i+1],"samples":samples,
                       "crossing_samples":crossing,
                       "driver_turns_per_tooth_period":period})
    return result
