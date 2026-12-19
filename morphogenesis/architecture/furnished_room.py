"""Constraint-preserving furnishing of architectural interiors."""

from math import isfinite

from .furnishing_clearance import (
    evaluate_furnishing,
)

from morphogenesis.geometry.solid_boundary import (
    extract_boundary,
)


class FurnishingError(ValueError):
    """Inadmissible furnishing placement."""


class FurnishedRoom:

    def __init__(
        self,
        room,
        portal_depth=1.2,
        portal_margin=0.15,
        max_furnishings=128,
    ):
        if (
            not isfinite(portal_depth)
            or portal_depth <= 0
            or not isfinite(portal_margin)
            or portal_margin < 0
        ):
            raise FurnishingError(
                "Invalid portal protection parameters"
            )

        if (
            type(max_furnishings) is not int
            or max_furnishings < 1
        ):
            raise FurnishingError(
                "Invalid furnishing budget"
            )

        self.room = room
        self.portal_depth = portal_depth
        self.portal_margin = portal_margin
        self.max_furnishings = max_furnishings

        self._furnishings = {}

    @property
    def furnishings(self):
        return tuple(
            self._furnishings[name]
            for name in sorted(self._furnishings)
        )

    def evaluate(self, furnishing):
        return evaluate_furnishing(
            self.room,
            furnishing,
            existing=self.furnishings,
            portal_depth=self.portal_depth,
            portal_margin=self.portal_margin,
        )

    def add(self, furnishing):
        if len(self._furnishings) >= self.max_furnishings:
            raise FurnishingError(
                "Furnishing budget exceeded"
            )

        report = self.evaluate(furnishing)

        if not report["admissible"]:
            raise FurnishingError(
                "; ".join(report["reasons"])
            )

        self._furnishings[furnishing.name] = furnishing

        return report

    def remove(self, name):
        if name not in self._furnishings:
            raise FurnishingError(
                f"Unknown furnishing: {name}"
            )

        return self._furnishings.pop(name)

    def statistics(self):
        room_volume = (
            self.room.width
            * self.room.depth
            * self.room.height
        )

        occupied_volume = sum(
            item.volume
            for item in self.furnishings
        )

        floor_area = (
            self.room.width * self.room.depth
        )

        floor_occupied = sum(
            item.width * item.depth
            for item in self.furnishings
            if item.z == 0.0
        )

        return {
            "furnishings": len(self._furnishings),
            "room_volume": room_volume,
            "occupied_volume": occupied_volume,
            "free_volume": room_volume - occupied_volume,
            "volume_occupation_ratio": (
                occupied_volume / room_volume
            ),
            "floor_area": floor_area,
            "floor_occupied": floor_occupied,
            "floor_free": floor_area - floor_occupied,
            "floor_occupation_ratio": (
                floor_occupied / floor_area
            ),
        }

    def mesh(self, max_cells=50000):
        if not self._furnishings:
            return [], []

        result = extract_boundary(
            [
                item.bounds
                for item in self.furnishings
            ],
            max_cells=max_cells,
        )

        return result["vertices"], result["faces"]

    def manifest(self):
        return {
            "room": self.room.name,
            "portal_depth": self.portal_depth,
            "portal_margin": self.portal_margin,
            "statistics": self.statistics(),
            "furnishings": [
                item.manifest()
                for item in self.furnishings
            ],
        }
