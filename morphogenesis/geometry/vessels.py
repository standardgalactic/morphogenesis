"""Parametric ribbed vessels with an enclosed material boundary."""

from dataclasses import dataclass
from math import sin, cos, pi, tau, isfinite


@dataclass(frozen=True)
class Vessel:
    height: float = 2.4
    foot: float = 0.55
    mouth: float = 0.65
    belly: float = 0.48
    ribs: int = 12
    relief: float = 0.12
    turns: float = 0.0
    wall: float = 0.08
    base: float = 0.16
    radial: int = 96
    axial: int = 32

    def __post_init__(self):
        values = (self.height, self.foot, self.mouth, self.belly,
                  self.relief, self.turns, self.wall, self.base)
        if not all(isfinite(v) for v in values):
            raise ValueError("Nonfinite vessel parameter")
        if not (0 < self.base < self.height <= 10 and
                0 < self.wall < min(self.foot, self.mouth)-self.relief and
                max(self.foot, self.mouth) + self.belly + self.relief <= 5 and
                self.belly >= 0 and self.relief >= 0 and abs(self.turns) <= 2):
            raise ValueError("Invalid vessel dimensions")
        if (type(self.radial) is not int or not 24 <= self.radial <= 256 or
                type(self.axial) is not int or not 8 <= self.axial <= 96 or
                type(self.ribs) is not int or not 0 <= self.ribs <= self.radial//8):
            raise ValueError("Invalid vessel mesh budget")
        if self.ribs == 0 and self.relief != 0:
            raise ValueError("Relief requires ribs")
        if self.axial < 4 * self.ribs * abs(self.turns):
            raise ValueError("Axial sampling too coarse for twist")

    def radius(self, angle, z):
        t = z/self.height
        envelope = sin(pi*t)**2
        return (self.foot*(1-t) + self.mouth*t + self.belly*envelope +
                self.relief*envelope*cos(self.ribs*(angle-tau*self.turns*t)))


def vessel_mesh(spec):
    """Build outer wall, rim, inner wall, and triangulated base disks.

    The inner wall has constant radial thickness, not constant normal thickness.
    """
    n = spec.radial
    heights = [spec.base + (spec.height-spec.base)*i/spec.axial
               for i in range(spec.axial+1)]
    heights[-1] = spec.height
    rings = [(0.0, 0.0)] + [(z, 0.0) for z in heights]
    rings += [(z, spec.wall) for z in reversed(heights)]
    vertices = []
    faces = []
    for z, inset in rings:
        for j in range(n):
            a = tau*j/n
            r = spec.radius(a, z)-inset
            vertices.append((r*cos(a), r*sin(a), z))
    for k in range(len(rings)-1):
        for j in range(n):
            q = (j+1)%n
            faces.append((k*n+j, k*n+q, (k+1)*n+q, (k+1)*n+j))
    bottom = len(vertices)
    floor = bottom+1
    vertices += [(0.0, 0.0, 0.0), (0.0, 0.0, spec.base)]
    last = (len(rings)-1)*n
    for j in range(n):
        q = (j+1)%n
        faces.append((bottom, q, j))
        faces.append((floor, last+j, last+q))
    return vertices, faces


VESSELS = {
    "fluted_urn": Vessel(),
    "spiral_vase": Vessel(height=3, foot=0.45, mouth=0.5, belly=0.44,
                         ribs=8, relief=0.15, turns=0.75, axial=48),
    "lotus_bowl": Vessel(height=1.35, foot=0.42, mouth=1.20, belly=0.2,
                        ribs=8, relief=0.18, wall=0.07, axial=24),
    "smooth_amphora": Vessel(height=2.8, foot=0.42, mouth=0.32, belly=0.8,
                             ribs=0, relief=0.0),
    "scalloped_planter": Vessel(height=1.6, foot=0.76, mouth=1.02, belly=0.25,
                               ribs=12, relief=0.17, turns=-0.25),
}
