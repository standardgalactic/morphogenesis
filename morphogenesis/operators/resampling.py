from math import hypot, isfinite


def resample_profile(profile, count=64):
    profile = list(profile)

    if len(profile) < 3 or count < 3:
        raise ValueError("Insufficient profile points")

    if any(
        len(p) != 2 or not all(map(isfinite, p))
        for p in profile
    ):
        raise ValueError("Invalid profile coordinates")

    edges = list(zip(
        profile,
        profile[1:] + profile[:1],
    ))

    lengths = [
        hypot(b[0]-a[0], b[1]-a[1])
        for a, b in edges
    ]

    if any(length <= 0 for length in lengths):
        raise ValueError("Repeated profile point")

    perimeter = sum(lengths)

    result = []
    edge = 0
    accumulated = 0.0

    for i in range(count):
        distance = perimeter*i/count

        while (
            edge < len(edges)-1
            and accumulated + lengths[edge] < distance
        ):
            accumulated += lengths[edge]
            edge += 1

        a, b = edges[edge]

        t = (
            (distance-accumulated)
            / lengths[edge]
        )

        result.append((
            a[0] + t*(b[0]-a[0]),
            a[1] + t*(b[1]-a[1]),
        ))

    return result
