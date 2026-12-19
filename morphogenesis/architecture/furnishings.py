"""Geometric and semantic furnishing primitives."""

from dataclasses import dataclass, asdict
from math import isfinite

from morphogenesis.spatial.routing import Rectangle
from morphogenesis.geometry.solid_boundary import (
    Box,
    extract_boundary,
)


@dataclass(frozen=True)
class Furnishing:
    name: str
    kind: str
    width: float
    depth: float
    height: float
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    content: str = ""

    def __post_init__(self):
        if not self.name or not self.kind:
            raise ValueError(
                "Furnishing requires a name and kind"
            )

        if not all(
            isfinite(v) and v > 0
            for v in (
                self.width,
                self.depth,
                self.height,
            )
        ):
            raise ValueError(
                "Furnishing dimensions must be positive"
            )

        if not all(
            isfinite(v)
            for v in (self.x, self.y, self.z)
        ):
            raise ValueError(
                "Furnishing position must be finite"
            )

    @property
    def footprint(self):
        return Rectangle(
            self.x - self.width / 2,
            self.y - self.depth / 2,
            self.x + self.width / 2,
            self.y + self.depth / 2,
        )

    @property
    def volume(self):
        return self.width * self.depth * self.height

    @property
    def bounds(self):
        rect = self.footprint

        return Box(
            rect.xmin,
            rect.ymin,
            self.z,
            rect.xmax,
            rect.ymax,
            self.z + self.height,
        )

    def mesh(self):
        result = extract_boundary([self.bounds])

        return result["vertices"], result["faces"]

    def manifest(self):
        return {
            **asdict(self),
            "volume": self.volume,
            "footprint_area": self.width * self.depth,
        }


FURNISHING_TEMPLATES = {
    "bookshelf": (1.2, 0.4, 2.0),
    "display_panel": (1.4, 0.2, 1.8),
    "pedestal": (0.6, 0.6, 1.0),
    "cabinet": (1.0, 0.5, 1.2),
    "table": (1.4, 0.8, 0.75),
    "directory_board": (1.0, 0.25, 1.6),
    "exhibit_stand": (0.8, 0.8, 1.1),
    "partition": (2.0, 0.15, 2.2),
}


def make_furnishing(
    kind,
    name,
    x=0.0,
    y=0.0,
    z=0.0,
    content="",
):
    if kind not in FURNISHING_TEMPLATES:
        raise ValueError(
            f"Unknown furnishing kind: {kind}"
        )

    width, depth, height = FURNISHING_TEMPLATES[kind]

    return Furnishing(
        name=name,
        kind=kind,
        width=width,
        depth=depth,
        height=height,
        x=x,
        y=y,
        z=z,
        content=content,
    )
