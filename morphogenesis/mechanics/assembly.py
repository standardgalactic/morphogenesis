"""Reference gearbox parts, interfaces and placement.

All dimensions are model units. The rotating parts are ideal rigid links,
not detailed fastener, bearing, or press-fit engineering designs.
"""
from dataclasses import dataclass
from math import cos, sin, tau
from .gears import Gear, gear_mesh
from .kinematics import train


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    rotor: int | None
    moving: bool
    position: tuple
    dimensions: tuple


def cylinder(radius, height, sides=64):
    if not (0 < radius and 0 < height and 8 <= sides <= 96):
        raise ValueError("Invalid cylinder dimensions")
    vertices=[(radius*cos(tau*i/sides),radius*sin(tau*i/sides),z)
              for z in (-height/2,height/2) for i in range(sides)]
    faces=[(i,(i+1)%sides,sides+(i+1)%sides,sides+i) for i in range(sides)]
    faces.extend((tuple(reversed(range(sides))),tuple(range(sides,2*sides))))
    return vertices,faces


def annulus(outer, inner, height, sides=64):
    if not (0 < inner < outer and 0 < height and 8 <= sides <= 96):
        raise ValueError("Invalid annular dimensions")
    vertices=[(r*cos(tau*i/sides),r*sin(tau*i/sides),z)
              for r,z in ((outer,-height/2),(outer,height/2),
                          (inner,-height/2),(inner,height/2))
              for i in range(sides)]
    faces=[]
    n=sides
    for i in range(n):
        j=(i+1)%n
        faces.extend(((i,j,n+j,n+i),(n+i,n+j,3*n+j,3*n+i),
                      (2*n+i,3*n+i,3*n+j,2*n+j),(i,2*n+i,2*n+j,j)))
    return vertices,faces


def base_plate(length,width,height):
    if min(length,width,height)<=0:
        raise ValueError("Invalid base dimensions")
    x,y=length/2,width/2
    c=min(.16,x/4,y/4)
    outline=[(-x+c,-y),(x-c,-y),(x,-y+c),(x,y-c),
             (x-c,y),(-x+c,y),(-x,y-c),(-x,-y+c)]
    vertices=[(a,b,z) for z in (-height/2,height/2) for a,b in outline]
    faces=[(i,(i+1)%8,8+(i+1)%8,8+i) for i in range(8)]
    faces.extend((tuple(reversed(range(8))),tuple(range(8,16))))
    return vertices,faces


def assembly(counts=(20,40)):
    if not 2<=len(counts)<=3:
        raise ValueError("Supported assemblies have two or three gears")
    rotors=train(Gear(teeth=n,width=.36) for n in counts)
    lo=rotors[0].x-rotors[0].gear.outer-.25
    hi=rotors[-1].x+rotors[-1].gear.outer+.25
    width=2*(max(r.gear.outer for r in rotors)+.25)
    parts=[Part("bedplate","base",None,False,((lo+hi)/2,0,-1.10),(hi-lo,width,.20))]
    interfaces=[]
    for i,r in enumerate(rotors):
        g=r.gear
        name=f"axis_{i+1}"
        shaft=g.bore*.93
        bush=shaft+.018
        housing=g.bore+.23
        spacer=g.bore+.12
        collar=g.bore+.15
        if not shaft < bush < housing < g.root or max(spacer,collar)>=g.root:
            raise ValueError("Radial component envelopes incompatible")
        # The bushing is supported by the bedplate. The shaft ends just
        # above the plate; the spacer begins clear of the bushing face.
        specs=(
            ("housing",False,-.70,(housing,bush,.60)),
            ("shaft",True,-.22,(shaft,1.44)),
            ("spacer",True,-.28,(spacer,g.bore,.20)),
            ("gear",True,0.,()),
            ("collar",True,.25,(collar,g.bore,.14)),
        )
        for kind,moving,z,dims in specs:
            parts.append(Part(f"{name}_{kind}",kind,i,moving,(r.x,0,z),dims))
        interfaces.append({
            "axis":i,"gear":f"{name}_gear","shaft":f"{name}_shaft",
            "support":f"{name}_housing","axis_x":r.x,
            "shaft_radius":shaft,"gear_bore":g.bore,"housing_bore":bush,
            "shaft_gear_radial_clearance":g.bore-shaft,
            "shaft_housing_radial_clearance":bush-shaft,
            "axial_housing_spacer_gap":.02,
            "connection":"ideal shared rotor; shaft key and fasteners not modeled",
        })
    return rotors,tuple(parts),tuple(interfaces)


def mesh_for(part,rotors):
    if part.kind=="gear":
        return gear_mesh(rotors[part.rotor].gear)
    if part.kind=="base":
        return base_plate(*part.dimensions)
    if part.kind=="shaft":
        return cylinder(*part.dimensions)
    return annulus(*part.dimensions)


def exploded_position(part):
    """Separate parts for inspection; not a physical disassembly trajectory."""
    dx,dy,dz={
        "base":(0,0,-.90),
        "housing":(0,0,-.40),
        "shaft":(0,0,-.10),
        "spacer":(0,0,.50),
        "gear":(0,0,1.35),
        "collar":(0,0,2.20),
    }[part.kind]
    x,y,z=part.position
    if part.kind=="shaft":
        dy=-(2*part.dimensions[0]+.60)
    return x+dx,y+dy,z+dz


def part_angle(part,rotors,driver_turns):
    if not part.moving:
        return 0.
    # The tooth phase belongs to the gear. Round axisymmetric hardware
    # follows rotation relative to its initial (zero) material phase.
    r=rotors[part.rotor]
    return r.angle(driver_turns) if part.kind=="gear" else r.angle(driver_turns)-r.phase
