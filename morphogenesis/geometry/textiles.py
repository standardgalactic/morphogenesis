"""Explicit woven strands, tubular sweeps and periodic braids."""

from dataclasses import dataclass, field
from math import cos, sin, pi, tau, sqrt, floor, isfinite


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0])


def unit(v):
    length=sqrt(sum(x*x for x in v))
    if not isfinite(length) or length<1e-12:
        raise ValueError("Degenerate sweep frame")
    return tuple(x/length for x in v)


def tube(points,radius,closed=False,reference=None,sides=10):
    """Sweep a round section along sampled centers with a local reference."""
    if not (isfinite(radius) and radius>0 and 6<=sides<=24 and
            (3 if closed else 2)<=len(points)<=2048):
        raise ValueError("Invalid tube dimensions")
    if reference is None:
        reference=lambda p:(0,0,1)
    n=len(points)
    vertices=[]
    for i,p in enumerate(points):
        a=points[(i-1)%n] if closed or i else p
        b=points[(i+1)%n] if closed or i<n-1 else p
        t=unit(sub(b,a))
        u=unit(cross(reference(p),t))
        v=cross(t,u)
        for j in range(sides):
            phi=tau*j/sides
            vertices.append(tuple(p[k]+radius*(cos(phi)*u[k]+sin(phi)*v[k])
                                  for k in range(3)))
    faces=[]
    for i in range(n if closed else n-1):
        q=(i+1)%n
        for j in range(sides):
            k=(j+1)%sides
            faces.append((i*sides+j,i*sides+k,q*sides+k,q*sides+j))
    if not closed:
        faces.extend((tuple(reversed(range(sides))),
                      tuple(range((n-1)*sides,n*sides))))
    return vertices,faces


@dataclass
class Textile:
    vertices: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    strands: int = 0
    loops: int = 0

    def add(self,points,radius,material,closed=False,reference=None,sides=10):
        v,f=tube(points,radius,closed,reference,sides)
        offset=len(self.vertices)
        self.vertices.extend(v)
        self.faces.extend(tuple(offset+i for i in face) for face in f)
        self.materials.extend([material]*len(f))
        self.strands+=1
        self.loops+=int(closed)


def crossing(i,j,pattern):
    """Positive means warp above weft at integer lattice crossing."""
    if pattern=="plain":
        return 1 if (i+j)%2==0 else -1
    if pattern=="twill":
        return 1 if (i-j)%4<2 else -1
    raise ValueError("Unknown weave pattern")


def smooth_samples(values,t):
    """Half-cosine interpolation with stationary slope at each crossing."""
    if t<=0:
        return values[0]
    if t>=len(values)-1:
        return values[-1]
    i=floor(t)
    w=(1-cos(pi*(t-i)))/2
    return values[i]*(1-w)+values[i+1]*w


def weave_centers(count=12,pitch=0.25,lift=0.075,pattern="plain"):
    if (type(count) is not int or not 4<=count<=20 or
            not 0.2<=pitch<=0.5 or not 0.04<=lift<=0.15):
        raise ValueError("Weave budget exceeded")
    substeps=8
    origin=(count-1)/2
    ts=[-0.5+k/substeps for k in range(count*substeps+1)]
    warp=[]
    weft=[]
    for i in range(count):
        heights=[lift*crossing(i,j,pattern) for j in range(count)]
        warp.append([((i-origin)*pitch,(t-origin)*pitch,smooth_samples(heights,t))
                     for t in ts])
    for j in range(count):
        heights=[-lift*crossing(i,j,pattern) for i in range(count)]
        weft.append([((t-origin)*pitch,(j-origin)*pitch,smooth_samples(heights,t))
                     for t in ts])
    return warp,weft


def panel(pattern="plain",count=12):
    asset=Textile()
    warp,weft=weave_centers(count,pattern=pattern)
    for strand in warp:
        asset.add(strand,0.052,"linen")
    for strand in weft:
        asset.add(strand,0.052,"indigo" if pattern=="twill" else "ochre")
    return asset


def radial_reference(p):
    return (p[0],p[1],0)


def woven_shell(stakes=24,rows=9):
    if (type(stakes) is not int or not 12<=stakes<=32 or stakes%2 or
            type(rows) is not int or not 4<=rows<=12):
        raise ValueError("Shell weave requires even stakes and bounded rows")
    asset=Textile()
    height=1.75
    lift=0.058
    first,last=0.14,height-0.14
    spacing=(last-first)/(rows-1)
    radius=lambda z:0.74+0.19*sin(pi*z/height)
    # Each vertical stake moves radially in and out at the hoop elevations.
    for i in range(stakes):
        angle=tau*i/stakes
        heights=[lift*crossing(i,j,"plain") for j in range(rows)]
        centers=[]
        for k in range(rows*8+1):
            t=-0.5+k/8
            z=first+spacing*t
            r=radius(z)+smooth_samples(heights,t)
            centers.append((r*cos(angle),r*sin(angle),z))
        asset.add(centers,0.037,"rattan_light",reference=radial_reference)
    # Hoop radius is opposite the stake radius at the same angle and row.
    for j in range(rows):
        z=first+j*spacing
        centers=[]
        for k in range(stakes*8):
            angle=tau*k/(stakes*8)
            r=radius(z)-lift*cos(stakes*angle/2+j*pi)
            centers.append((r*cos(angle),r*sin(angle),z))
        asset.add(centers,0.037,"rattan_dark",True,radial_reference)
    # Closed decorative rings at the upper and lower ends.
    for z in (first-spacing/2,last+spacing/2):
        r=radius(z)
        centers=[(r*cos(tau*k/192),r*sin(tau*k/192),z) for k in range(192)]
        asset.add(centers,0.058,"rattan_light",True,radial_reference)
    return asset


def braid(turns=5,strands=3):
    if (type(turns) is not int or not 1<=turns<=8 or
            type(strands) is not int or not 2<=strands<=4):
        raise ValueError("Braid budget exceeded")
    asset=Textile()
    R,A=1.06,0.20
    n=turns*48
    for j in range(strands):
        centers=[]
        for k in range(n):
            t=tau*k/n
            phi=turns*t+tau*j/strands
            r=R+A*cos(phi)
            centers.append((r*cos(t),r*sin(t),A*sin(phi)))
        asset.add(centers,0.075,("copper","teal","silver","ochre")[j],
                  True,radial_reference,sides=12)
    return asset


TEXTILES={
    "plain_weave":lambda:panel("plain"),
    "twill_weave":lambda:panel("twill"),
    "woven_shell":woven_shell,
    "braided_ring":braid,
}
