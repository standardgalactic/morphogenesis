"""Bounded scalar-field extraction by a conforming tetrahedral grid."""

from dataclasses import dataclass
from itertools import permutations
from math import sin, cos, tau, sqrt, isfinite


def gyroid(x,y,z):
    return sin(x)*cos(y)+sin(y)*cos(z)+sin(z)*cos(x)


def schwarz_p(x,y,z):
    return cos(x)+cos(y)+cos(z)


def diamond(x,y,z):
    return (sin(x)*sin(y)*sin(z)+sin(x)*cos(y)*cos(z)
            +cos(x)*sin(y)*cos(z)+cos(x)*cos(y)*sin(z))


FIELDS={"gyroid":gyroid,"schwarz_p":schwarz_p,"diamond":diamond}


@dataclass(frozen=True)
class ImplicitForm:
    field: str = "gyroid"
    clip: str = "sphere"
    radius: float = 1.4
    period: float = 1.55
    band: float = 0.60
    resolution: int = 28

    def __post_init__(self):
        if self.field not in FIELDS or self.clip not in ("sphere","cube"):
            raise ValueError("Invalid field or clipping shape")
        if not all(isfinite(v) for v in (self.radius,self.period,self.band)):
            raise ValueError("Nonfinite implicit parameters")
        if not (0.5<=self.radius<=3 and 0.8<=self.period<=4 and
                0.25<=self.band<=0.9 and type(self.resolution) is int
                and 12<=self.resolution<=36):
            raise ValueError("Implicit-form budget exceeded")
        if 2.24*self.radius/self.resolution > self.period/8:
            raise ValueError("Use at least eight samples per period")

    def value(self,x,y,z):
        k=tau/self.period
        # A small deterministic phase offset avoids symmetry-aligned grid vertices.
        f=FIELDS[self.field](k*x+0.17,k*y+0.31,k*z+0.47)
        distance=(sqrt(x*x+y*y+z*z) if self.clip=="sphere"
                  else max(abs(x),abs(y),abs(z)))
        return max(abs(f)-self.band,distance-self.radius)


# All six tetrahedra of a cube share the lower-to-upper body diagonal.
# Using one triangulation everywhere also agrees across shared cube faces.
TETRA=tuple((0,1<<a,(1<<a)|(1<<b),7)
            for a,b,c in permutations(range(3)))


def _dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def _sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def _cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def extract_isosurface(field,resolution=28,extent=1.6):
    """Extract the zero boundary of the negative phase, with outward winding.

    The scalar field must be positive on every sampled domain boundary.
    Vertices on shared tetrahedral edges are interpolated and cached by
    grid point indices. No external marching-cubes library is required.
    """
    if (type(resolution) is not int or not 8<=resolution<=36 or
            not isfinite(extent) or not 0<extent<=10):
        raise ValueError("Grid budget exceeded")
    n=resolution+1
    step=2*extent/resolution
    axis=[-extent+step*i for i in range(n)]
    points=[]
    values=[]
    for i,x in enumerate(axis):
        for j,y in enumerate(axis):
            for k,z in enumerate(axis):
                value=field(x,y,z)
                if not isfinite(value):
                    raise ValueError("Nonfinite scalar field")
                # A single deterministic sign convention avoids duplicate
                # intersections at vertices lying exactly on the isosurface.
                if abs(value)<1e-9:
                    value=1e-9
                if (i in (0,resolution) or j in (0,resolution)
                        or k in (0,resolution)) and value<=0:
                    raise ValueError("Field intersects extraction boundary")
                points.append((x,y,z))
                values.append(value)
    vertices=[]
    faces=[]
    edge_cache={}

    def intersection(a,b):
        key=(min(a,b),max(a,b))
        if key not in edge_cache:
            a,b=key
            t=values[a]/(values[a]-values[b])
            p,q=points[a],points[b]
            edge_cache[key]=len(vertices)
            vertices.append(tuple(x+t*(y-x) for x,y in zip(p,q)))
        return edge_cache[key]

    def emit(poly,inside,outside):
        # The piecewise-linear tetrahedral field increases toward outside.
        # The vector from its negative to positive vertex centroid therefore
        # provides a reliable reference for orientation of the cut polygon.
        direction=tuple(sum(points[i][j] for i in outside)/len(outside)
                        -sum(points[i][j] for i in inside)/len(inside)
                        for j in range(3))
        p,q,r=(vertices[i] for i in poly[:3])
        if _dot(_cross(_sub(q,p),_sub(r,p)),direction)<0:
            poly=poly[::-1]
        for i in range(1,len(poly)-1):
            faces.append((poly[0],poly[i],poly[i+1]))

    offsets=tuple((i&1)*n*n+((i>>1)&1)*n+((i>>2)&1) for i in range(8))
    for i in range(resolution):
        for j in range(resolution):
            for k in range(resolution):
                base=(i*n+j)*n+k
                cube=tuple(base+o for o in offsets)
                signs=tuple(values[a]<0 for a in cube)
                if all(signs) or not any(signs):
                    continue
                for tet in TETRA:
                    inside=[cube[a] for a in tet if signs[a]]
                    outside=[cube[a] for a in tet if not signs[a]]
                    if not inside or not outside:
                        continue
                    if len(inside)==1:
                        poly=[intersection(inside[0],b) for b in outside]
                    elif len(outside)==1:
                        poly=[intersection(a,outside[0]) for a in inside]
                    else:
                        a,b=inside
                        c,d=outside
                        poly=[intersection(a,c),intersection(a,d),
                              intersection(b,d),intersection(b,c)]
                    emit(poly,inside,outside)
    if not faces:
        raise ValueError("No isosurface detected")
    return vertices,faces


def implicit_mesh(spec):
    return extract_isosurface(spec.value,spec.resolution,1.12*spec.radius)


IMPLICIT_FORMS={
    "gyroid_orb":ImplicitForm(),
    "schwarz_orb":ImplicitForm(field="schwarz_p",band=0.65),
    "diamond_orb":ImplicitForm(field="diamond",band=0.47),
    "gyroid_cube":ImplicitForm(clip="cube",band=0.62),
}
