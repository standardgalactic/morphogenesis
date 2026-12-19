from morphogenesis.geometry.profiles import signed_area
from morphogenesis.operators.resampling import resample_profile


def normalize_profile(profile, count):
    profile = list(profile)

    area = signed_area(profile)

    if area == 0:
        raise ValueError("Degenerate profile")

    if area < 0:
        profile.reverse()

    return resample_profile(profile, count)


def align_profile(reference, candidate):
    reference = list(reference)
    candidate = list(candidate)

    n = len(reference)

    if n < 3 or len(candidate) != n:
        raise ValueError("Profile size mismatch")

    def cost(shift):
        return sum(
            (a[0]-candidate[(i+shift)%n][0])**2
            + (a[1]-candidate[(i+shift)%n][1])**2
            for i, a in enumerate(reference)
        )

    shift = min(range(n), key=cost)

    return (
        candidate[shift:]
        + candidate[:shift]
    )


def interpolate_profiles(a, b, t):
    if len(a) != len(b):
        raise ValueError("Profile size mismatch")

    if not 0 <= t <= 1:
        raise ValueError("Invalid interpolation parameter")

    return [
        (
            (1-t)*x1 + t*x2,
            (1-t)*y1 + t*y2,
        )
        for (x1,y1), (x2,y2) in zip(a,b)
    ]
