"""Periodic cellular shells with individually enclosed aperture walls."""

from dataclasses import dataclass
from math import cos, sin, pi, tau, isfinite


@dataclass(frozen=True)
class Lantern:
    radius: float = 0.75
    height: float = 2.1
    wall: float = 0.055
    columns: int = 16
    rows: int = 5
    aperture: str = "hexagon"
    opening: float = 0.39
    turns: float = 0.0
    bulge: float = 0.0
    band: float = 0.10

    def __post_init__(self):
        if not all(isfinite(x) for x in (self.radius,self.height,self.wall,
                                        self.opening,self.turns,self.bulge,self.band)):
            raise ValueError("Nonfinite dimensions")
        if not (0 < self.wall < self.radius <= 3 and
                0.5 <= self.height <= 5 and 0 <= self.bulge <= 1 and
                0.1 <= self.opening <= 0.44 and abs(self.turns) <= 0.6 and
                0.04 <= self.band <= 0.2):
            raise ValueError("Invalid lantern dimensions")
        if (type(self.columns) is not int or not 8 <= self.columns <= 32 or
                type(self.rows) is not int or not 2 <= self.rows <= 12 or
                self.columns*self.rows > 256):
            raise ValueError("Cell budget exceeded")
        if self.aperture not in ("hexagon","diamond","round","square"):
            raise ValueError("Unknown aperture")
        if abs(self.turns)*self.columns/self.rows > 1.5:
            raise ValueError("Twist too large per row")


# Six subdivisions on each side of a parameter-space tile.
S = 6
PERIMETER = ([(i,0) for i in range(S)] +
             [(S,i) for i in range(S)] +
             [(S-i,S) for i in range(S)] +
             [(0,S-i) for i in range(S)])


def opening_points(shape, radius):
    """Twenty-four samples in counterclockwise order around each aperture."""
    if shape == "round":
        return [(radius*cos(-3*pi/4+tau*j/24), radius*sin(-3*pi/4+tau*j/24))
                for j in range(24)]
    sides = 6 if shape == "hexagon" else 4
    start = -5*pi/6 if sides == 6 else (-pi if shape == "diamond" else -3*pi/4)
    corners = [(radius*cos(start+tau*j/sides), radius*sin(start+tau*j/sides))
               for j in range(sides)]
    if shape == "square":
        corners = [(x*2**0.5,y*2**0.5) for x,y in corners]
    points = []
    for a,b in zip(corners,corners[1:]+corners[:1]):
        for j in range(24//sides):
            t = j/(24//sides)
            points.append(((1-t)*a[0]+t*b[0],(1-t)*a[1]+t*b[1]))
    if shape == "diamond":
        points = points[3:]+points[:3]
    return points


def lantern_mesh(spec):
    """Map a perforated periodic parameter grid onto a thick cylindrical shell.

    The wall offset is radial. The top and bottom are open; the band rims
    and aperture walls join the inner and outer sheets into a closed mesh.
    """
    n = spec.columns*S
    m = spec.rows*S
    params = []
    faces = []
    grid = {}

    def vertex(u,v):
        params.append((u,v))
        return len(params)-1

    def shared(i,j):
        key = (i%n,j)
        if key not in grid:
            v = (0 if j == -1 else 1 if j == m+1 else
                 spec.band+(1-2*spec.band)*j/m)
            grid[key] = vertex((i%n)/n,v)
        return grid[key]

    points = opening_points(spec.aperture,spec.opening)
    for row in range(spec.rows):
        for col in range(spec.columns):
            outer = [shared(col*S+i,row*S+j) for i,j in PERIMETER]
            inner = [vertex((col+0.5+x)/spec.columns,
                            spec.band+(1-2*spec.band)*(row+0.5+y)/spec.rows)
                     for x,y in points]
            for j in range(24):
                q = (j+1)%24
                faces.append((outer[j],outer[q],inner[q],inner[j]))

    for lower,upper in ((-1,0),(m,m+1)):
        for i in range(n):
            faces.append((shared(i,lower),shared(i+1,lower),
                          shared(i+1,upper),shared(i,upper)))

    # Find oriented boundary edges on the outer sheet.
    edges = {}
    for face in faces:
        for a,b in zip(face,face[1:]+face[:1]):
            key = tuple(sorted((a,b)))
            if key in edges:
                if edges[key] != (b,a):
                    raise RuntimeError("Inconsistent sheet orientation")
                del edges[key]
            else:
                edges[key] = (a,b)

    vertices = []
    for inset in (0,spec.wall):
        for u,v in params:
            angle = tau*(u+spec.turns*v)
            r = spec.radius+spec.bulge*sin(pi*v)**2-inset
            vertices.append((r*cos(angle),r*sin(angle),spec.height*v))
    count = len(params)
    inner_faces = [tuple(i+count for i in reversed(f)) for f in faces]
    walls = [(b,a,a+count,b+count) for a,b in edges.values()]
    return vertices, faces+inner_faces+walls


LANTERNS = {
    "honeycomb": Lantern(turns=5/(2*16*0.8)),
    "helical_diamond": Lantern(columns=12,rows=6,aperture="diamond",
                             turns=0.35,opening=0.43,bulge=0.14),
    "orbital": Lantern(radius=0.52,height=1.65,columns=12,rows=5,
                       aperture="round",opening=0.39,bulge=0.32),
    "square_grid": Lantern(radius=0.65,height=1.85,columns=16,rows=5,
                           aperture="square",opening=0.36),
}
