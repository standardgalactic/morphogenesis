from dataclasses import dataclass
from math import sin, cos, isfinite


@dataclass(frozen=True)
class Placement:
    translation: tuple = (0.0, 0.0, 0.0)
    yaw: float = 0.0

    def __post_init__(self):
        translation = tuple(self.translation)

        if len(translation) != 3:
            raise ValueError("Invalid translation")

        if not all(map(isfinite, translation)):
            raise ValueError("Nonfinite translation")

        if not isfinite(self.yaw):
            raise ValueError("Nonfinite rotation")

        object.__setattr__(
            self,
            "translation",
            translation,
        )

    def direction(self, vector):
        x, y, z = vector

        c = cos(self.yaw)
        s = sin(self.yaw)

        return (
            c*x-s*y,
            s*x+c*y,
            z,
        )

    def point(self, point):
        rotated = self.direction(point)

        return tuple(
            a+b
            for a,b in zip(
                rotated,
                self.translation,
            )
        )

    def mesh(self, vertices, faces):
        return (
            [self.point(v) for v in vertices],
            list(faces),
        )

    def compose(self, other):
        return Placement(
            translation=self.point(
                other.translation
            ),
            yaw=self.yaw+other.yaw,
        )
