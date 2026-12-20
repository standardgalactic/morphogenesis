"""Golden-angle botanical assemblies from closed parametric components."""

from dataclasses import dataclass, field
from math import cos, sin, sqrt, pi, tau, isfinite


GOLDEN_ANGLE = pi*(3-sqrt(5))
MAX_ORGANS = 512


def spiral_angles(count, divergence=GOLDEN_ANGLE):
    if type(count) is not int or not 1 <= count <= MAX_ORGANS:
        raise ValueError("Organ count outside budget")
    if not isfinite(divergence) or not 0 < divergence < tau:
        raise ValueError("Invalid angular divergence")
    return tuple((i*divergence)%tau for i in range(count))


@dataclass
class BotanicalAsset:
    vertices: list
    faces: list
    materials: list
    organs: int = 0
    component_ranges: list = field(default_factory=list)

    def append(self, vertices, faces, material):
        offset = len(self.vertices)
        self.vertices.extend(vertices)
        self.component_ranges.append((offset,len(self.vertices),material))
        self.faces.extend(tuple(offset+i for i in f) for f in faces)
        self.materials.extend([material]*len(faces))


def spindle(rings, start, end):
    """Close a series of consistently oriented cross sections with point caps."""
    n = len(rings[0])
    vertices = [v for ring in rings for v in ring]+[start,end]
    faces = []
    for k in range(len(rings)-1):
        for j in range(n):
            q = (j+1)%n
            faces.append((k*n+j,k*n+q,(k+1)*n+q,(k+1)*n+j))
    root,tip = len(vertices)-2,len(vertices)-1
    last = (len(rings)-1)*n
    for j in range(n):
        q = (j+1)%n
        faces.append((root,q,j))
        faces.append((tip,last+j,last+q))
    return vertices,faces


def ellipsoid(center,radii,angle=0,segments=12,levels=10):
    x,y,z = center
    a,b,c = radii
    ca,sa = cos(angle),sin(angle)
    rings = []
    for i in range(1,levels):
        t = pi*i/levels
        ring = []
        for j in range(segments):
            phi = tau*j/segments
            u,v = a*sin(t)*cos(phi),b*sin(t)*sin(phi)
            ring.append((x+ca*u-sa*v,y+sa*u+ca*v,z-c*cos(t)))
        rings.append(ring)
    return spindle(rings,(x,y,z-c),(x,y,z+c))


def leaf(angle,r,z,length,rise,bend,width,thickness,levels=12,sides=10):
    """A thick tapered leaf swept along a curved radial centerline.

    Width and thickness are half dimensions. The local cross-section follows
    the tangent, with a transverse ridge and a pointed closed tip.
    """
    ca,sa = cos(angle),sin(angle)

    def center(t):
        return r+length*t, z+rise*t+bend*t*t

    rings = []
    for i in range(1,levels):
        t = i/levels
        radius,height = center(t)
        dz = rise+2*bend*t
        speed = sqrt(length*length+dz*dz)
        nr,nz = -dz/speed,length/speed
        w = width*sin(pi*t)**0.85*(1.25-0.5*t)
        h = thickness*sin(pi*t)**0.8*(1.3-0.6*t)
        ring = []
        for j in range(sides):
            p = tau*j/sides
            lateral = w*cos(p)
            normal = h*sin(p)
            rr = radius+nr*normal
            ring.append((rr*ca-lateral*sa,rr*sa+lateral*ca,height+nz*normal))
        rings.append(ring)
    rr,zz = center(1)
    return spindle(rings,(r*ca,r*sa,z),(rr*ca,rr*sa,zz))


def succulent(count=52, divergence=GOLDEN_ANGLE):
    angles = spiral_angles(count,divergence)
    asset = BotanicalAsset([],[],[],count)
    asset.append(*ellipsoid((0,0,0.19),(0.35,0.35,0.19)), "stem")
    for i,angle in enumerate(angles):
        t = i/max(1,count-1)
        # Older leaves extend outward; young leaves stand near the center.
        length = 1.48*(1-t)**0.8+0.12
        rr = 0.08+0.28*(1-t)
        z = 0.19+0.35*t
        width = 0.30*(1-t)**0.65+0.065
        asset.append(*leaf(angle,rr,z,length,0.23+0.22*t,0.32+0.1*t,
                           width,0.13*(1-t)+0.035),
                     "jade" if t<0.52 else "lime" if t<0.85 else "young")
    return asset


def pinecone(count=96, divergence=GOLDEN_ANGLE):
    angles = spiral_angles(count,divergence)
    asset = BotanicalAsset([],[],[],count)
    asset.append(*ellipsoid((0,0,1.03),(0.68,0.68,1.03),segments=32,levels=20),"wood")
    for i,angle in enumerate(angles):
        t = (i+0.5)/count
        # A tapered envelope follows the ellipsoidal central axis.
        radius = 0.68*sin(pi*t)**0.75
        scale = 0.52+0.48*sin(pi*t)
        z = 0.13+1.76*t
        asset.append(*leaf(angle,radius*0.78,z,0.30*scale,0.34*scale,0.06*scale,
                           0.19*scale,0.095*scale),
                     "scale_dark" if i%5==0 else "scale")
    return asset


def seedhead(count=240, divergence=GOLDEN_ANGLE):
    angles = spiral_angles(count,divergence)
    asset = BotanicalAsset([],[],[],count)
    radius = 1.15
    asset.append(*ellipsoid((0,0,0.23),(radius,radius,0.23),segments=48,levels=16),
                 "receptacle")
    size = 1.65*radius/sqrt(count)
    for i,angle in enumerate(angles):
        r = (radius-size)*sqrt((i+0.5)/count)
        z = 0.23+0.23*sqrt(1-(r/radius)**2)
        asset.append(*ellipsoid((r*cos(angle),r*sin(angle),z),
                                (size*0.57,size*0.39,size*0.53),
                                angle,segments=10,levels=8),
                     "seed_dark" if i%7==0 else "seed")
    # A ring of golden ray florets extends beyond the seed disk.
    petals = 34
    for i in range(petals):
        angle = tau*i/petals
        asset.append(*leaf(angle,0.98,0.26,0.72,0.14,-0.20,0.16,0.04),
                     "petal")
    asset.organs += petals
    return asset


def spherical_bud(count=144, divergence=GOLDEN_ANGLE):
    angles = spiral_angles(count,divergence)
    asset = BotanicalAsset([],[],[],count)
    asset.append(*ellipsoid((0,0,0.98),(0.73,0.73,0.96),segments=32,levels=20),
                 "green_core")
    for i,angle in enumerate(angles):
        # Uniform equal-area samples of the supporting sphere.
        h = 1-2*(i+0.5)/count
        r = 0.73*sqrt(1-h*h)
        z = 0.98+0.96*h
        # Radially elongated bracts; near the poles they rise/fall instead.
        asset.append(*leaf(angle,r*0.91,z-0.07,0.13+0.12*sqrt(1-h*h),
                           0.12+0.14*h,0.09,0.12,0.07),
                     "bract_light" if i%4==0 else "bract")
    return asset


BOTANICAL = {
    "jade_rosette": succulent,
    "pinecone": pinecone,
    "sunflower": seedhead,
    "spherical_bud": spherical_bud,
}
