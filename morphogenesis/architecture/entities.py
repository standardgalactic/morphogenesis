from dataclasses import dataclass
from math import isfinite


WALLS = (
    "north",
    "south",
    "east",
    "west",
)


@dataclass(frozen=True)
class Portal:
    name: str
    wall: str
    offset: float = 0.0
    width: float = 1.2
    height: float = 2.2
    sill: float = 0.0

    def __post_init__(self):
        if not self.name:
            raise ValueError("Portal requires a name")

        if self.wall not in WALLS:
            raise ValueError("Invalid wall")

        values = (
            self.offset,
            self.width,
            self.height,
            self.sill,
        )

        if not all(map(isfinite, values)):
            raise ValueError("Nonfinite portal dimensions")

        if min(self.width, self.height) <= 0:
            raise ValueError("Invalid portal dimensions")

        if self.sill < 0:
            raise ValueError("Negative sill elevation")


@dataclass(frozen=True)
class Room:
    name: str
    width: float = 6.0
    depth: float = 6.0
    height: float = 3.0
    thickness: float = 0.2
    portals: tuple = ()

    def __post_init__(self):
        dimensions = (
            self.width,
            self.depth,
            self.height,
            self.thickness,
        )

        if not self.name:
            raise ValueError("Room requires a name")

        if not all(map(isfinite, dimensions)):
            raise ValueError("Nonfinite room dimensions")

        if min(dimensions) <= 0:
            raise ValueError("Invalid room dimensions")

        object.__setattr__(
            self,
            "portals",
            tuple(self.portals),
        )

        names = set()

        for portal in self.portals:
            if portal.name in names:
                raise ValueError("Duplicate portal name")

            names.add(portal.name)

            span = self.wall_span(portal.wall)

            if (
                abs(portal.offset)
                + portal.width/2
                >= span/2
            ):
                raise ValueError(
                    "Portal exceeds wall width"
                )

            if (
                portal.sill + portal.height
                >= self.height
            ):
                raise ValueError(
                    "Portal exceeds wall height"
                )

        for i, a in enumerate(self.portals):
            for b in self.portals[i+1:]:
                if a.wall != b.wall:
                    continue

                horizontal = (
                    abs(a.offset-b.offset)
                    < (a.width+b.width)/2
                )

                vertical = (
                    a.sill < b.sill+b.height
                    and b.sill < a.sill+a.height
                )

                if horizontal and vertical:
                    raise ValueError(
                        "Overlapping portals"
                    )

    def wall_span(self, wall):
        if wall in ("north", "south"):
            return self.width

        if wall in ("east", "west"):
            return self.depth

        raise ValueError("Invalid wall")

    def get_portal(self, name):
        for portal in self.portals:
            if portal.name == name:
                return portal

        raise KeyError(name)
