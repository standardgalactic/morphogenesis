"""Deterministic, faceted mineral-inspired assemblies."""

from dataclasses import dataclass, field
from math import cos, sin, tau, sqrt, isfinite
from random import Random


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def unit(a):
    length = sqrt(dot(a,a))
    if not isfinite(length) or length==0:
        raise ValueError("Invalid axis")
    return tuple(x/length for x in a)


def place(vertices,base,axis,roll=0):
    w = unit(axis)
    reference = (0,0,1) if abs(w[2])<0.95 else (1,0,0)
    u = unit(cross(reference,w))
    v = cross(w,u)
    c,s = cos(roll),sin(roll)
    return [tuple(base[i]+(c*x-s*y)*u[i]+(s*x+c*y)*v[i]+z*w[i]
                  for i in range(3)) for x,y,z in vertices]


@dataclass
class Mineral:
    vertices: list = field(default_factory=list)
    faces: list = field(default_factory=list)
    materials: list = field(default_factory=list)
    components: int = 0

    def add(self,vertices,faces,materials):
        if len(faces)!=len(materials):
            raise ValueError("Material count mismatch")
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.faces.extend(tuple(offset+i for i in face) for face in faces)
        self.materials.extend(materials)
        self.components += 1


def crystal(radius=0.3,length=1.5,termination=0.28,sides=6,split=True):
    """Prism with alternating termination heights and a pointed cap."""
    if not (isfinite(radius) and isfinite(length) and isfinite(termination) and
            0<radius<=3 and 0<termination<=length*0.5 and length<=10 and
            type(sides) is int and 3<=sides<=12):
        raise ValueError("Invalid crystal parameters")
    vertices = []
    rings = 3 if split else 2
    for k in range(rings):
        for j in range(sides):
            a = tau*j/sides
            if k==0:
                z=0
            elif k==1 and split:
                z=(length-termination)*0.58
            else:
                z=length-termination*(1+0.16*(-1)**j)
            vertices.append((radius*cos(a),radius*sin(a),z))
    tip = len(vertices)
    vertices.append((radius*0.10,0,length))
    faces = [tuple(reversed(range(sides)))]
    bands = ["base"]
    for k in range(rings-1):
        for j in range(sides):
            q=(j+1)%sides
            faces.append((k*sides+j,k*sides+q,(k+1)*sides+q,(k+1)*sides+j))
            bands.append("base" if k==0 and split else "body")
    for j in range(sides):
        faces.append(((rings-1)*sides+j,(rings-1)*sides+(j+1)%sides,tip))
        bands.append("tip")
    return vertices,faces,bands


def rock(seed=0):
    rng=Random(seed)
    # A closed low-poly matrix with irregular triangular upper facets.
    vertices=[]
    n=12
    for k,(radius,z) in enumerate(((0.78,0.0),(1.02,0.16),(0.78,0.38))):
        for j in range(n):
            a=tau*j/n
            r=radius*rng.uniform(0.87,1.13)
            vertices.append((r*cos(a),r*sin(a),z+(rng.uniform(-0.08,0.08) if k else 0)))
    vertices.append((0,0,0.40))
    faces=[tuple(reversed(range(n)))]
    for k in range(2):
        for j in range(n):
            q=(j+1)%n
            a,b,c,d=k*n+j,k*n+q,(k+1)*n+q,(k+1)*n+j
            faces.extend(((a,b,c),(a,c,d)))
    for j in range(n):
        faces.append((2*n+j,2*n+(j+1)%n,3*n))
    return vertices,faces,[
        "matrix_light" if rng.random()<0.3 else "matrix" for _ in faces]


def cluster(seed,palette,count=19):
    if type(count) is not int or not 1<=count<=64:
        raise ValueError("Crystal count outside budget")
    rng=Random(seed)
    asset=Mineral()
    asset.add(*rock(seed))
    for i in range(count):
        if i==0:
            base=(0.02,-0.06,0.23)
            axis=(0.05,-0.10,1)
            radius,length=0.36,2.35
        else:
            a=tau*i*0.38196601125
            spread=0.68*sqrt(i/(count-1))
            base=(spread*cos(a),spread*sin(a),0.20+rng.uniform(-0.02,0.07))
            tilt=0.2+0.8*spread
            axis=(tilt*cos(a)+rng.uniform(-0.12,0.12),
                  tilt*sin(a)+rng.uniform(-0.12,0.12),1)
            radius=rng.uniform(0.14,0.28)
            length=rng.uniform(0.75,1.85)*(1.04-0.24*spread)
        v,f,bands=crystal(radius,length,min(0.48,length*0.32))
        asset.add(place(v,base,axis,rng.uniform(0,tau)),f,
                  [palette+"_"+band for band in bands])
    return asset


def hopper(size=1,height=0.65,steps=5):
    """Square terraced recess with connected ring walls and floor."""
    if not (isfinite(size) and isfinite(height) and 0.1<=size<=3 and
            0.1<=height<=3 and type(steps) is int and 2<=steps<=9):
        raise ValueError("Invalid hopper dimensions")
    rings=[(size*0.94,0),(size,height)]
    labels=["metal_0"]
    for k in range(steps):
        r=size*(1-0.85*(k+1)/steps)
        z=height*(1-0.80*k/steps)
        rings.extend(((r,z),(r,height*(1-0.80*(k+1)/steps))))
        labels.extend((f"metal_{k%5}",f"metal_{(k+1)%5}"))
    vertices=[(r*x,r*y,z) for r,z in rings for x,y in ((-1,-1),(1,-1),(1,1),(-1,1))]
    faces=[(3,2,1,0)]
    materials=["metal_0"]
    for k,label in enumerate(labels):
        for j in range(4):
            q=(j+1)%4
            faces.append((k*4+j,k*4+q,(k+1)*4+q,(k+1)*4+j))
            materials.append(label)
    faces.append(tuple(range(len(vertices)-4,len(vertices))))
    materials.append("metal_3")
    return vertices,faces,materials


def bismuth():
    asset=Mineral()
    for size,height,base,axis,roll in (
        (0.78,0.64,(0,0,0),(0,0,1),0.10),
        (0.47,0.44,(-0.73,0.25,0.05),(-0.38,0.02,1),0.53),
        (0.52,0.56,(0.68,0.48,0.04),(0.25,0.18,1),-0.20),
        (0.34,0.38,(0.22,-0.72,0.08),(0.12,-0.32,1),0.61),
        (0.30,0.36,(-0.53,-0.65,0.07),(-0.17,-0.16,1),-0.28),
    ):
        v,f,m=hopper(size,height,6)
        asset.add(place(v,base,axis,roll),f,m)
    return asset


def dendrite(depth=3):
    if type(depth) is not int or not 1<=depth<=4:
        raise ValueError("Branch depth outside budget")
    asset=Mineral()

    def branch(base,angle,length,width,level):
        axis=(cos(angle),sin(angle),0.12)
        v,f,_=crystal(width,length,min(width*1.5,length*0.4),sides=4,split=False)
        asset.add(place(v,base,axis,0.3),f,["silver"]*len(f))
        if level:
            w=unit(axis)
            for t in (0.46,0.83):
                start=tuple(base[i]+w[i]*length*t for i in range(3))
                for sign in (-1,1):
                    branch(start,angle+sign*0.95,length*0.46,width*0.59,level-1)

    for i in range(5):
        branch((0,0,0.18),tau*i/5,1.22,0.075,depth)
    return asset


MINERALS={
    "amethyst_cluster":lambda:cluster(17,"amethyst",23),
    "quartz_cluster":lambda:cluster(32,"quartz",15),
    "bismuth_steps":bismuth,
    "silver_dendrite":lambda:dendrite(2),
}
