from dataclasses import dataclass
from math import isfinite

from morphogenesis.architecture.entities import (
    Room,
    Portal,
)

from morphogenesis.architecture.rooms import (
    realize_room,
)


@dataclass(frozen=True)
class Corridor:
    name: str
    length: float = 4.0
    width: float = 1.2
    height: float = 2.2
    thickness: float = 0.2

    def __post_init__(self):
        values = (
            self.length,
            self.width,
            self.height,
            self.thickness,
        )

        if not self.name:
            raise ValueError("Corridor requires a name")

        if not all(map(isfinite,values)):
            raise ValueError("Nonfinite dimensions")

        if min(values) <= 0:
            raise ValueError("Invalid corridor dimensions")

    def envelope(self):
        # The corridor has no end walls.
        return Room(
            name=self.name,
            width=self.width,
            depth=self.length,
            height=self.height,
            thickness=self.thickness,
        )

    def mesh(self):
        w = self.width/2
        h = self.height
        t = self.thickness
        l = self.length/2

        outer = (
            (-w-t,-t),
            (w+t,-t),
            (w+t,h+t),
            (-w-t,h+t),
        )

        inner = (
            (-w,0),
            (w,0),
            (w,h),
            (-w,h),
        )

        vertices = []

        for profile in (outer,inner):
            for y in (-l,l):
                for x,z in profile:
                    vertices.append((x,y,z))

        faces = []

        for i in range(4):
            j = (i+1)%4

            faces.append((
                i,i+4,j+4,j,
            ))

            faces.append((
                i+8,j+8,j+12,i+12,
            ))

            faces.append((
                i,j,j+8,i+8,
            ))

            faces.append((
                i+4,i+12,j+12,j+4,
            ))

        return vertices,faces

    def material_volume(self):
        w = self.width
        h = self.height
        t = self.thickness

        return self.length * (
            (w+2*t)*(h+2*t)-w*h
        )

    def endpoint(self,end):
        if end == "start":
            return (0,-self.length/2,0)

        if end == "finish":
            return (0,self.length/2,0)

        raise ValueError("Invalid corridor endpoint")
