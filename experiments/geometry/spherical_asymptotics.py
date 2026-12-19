import mpmath as mp


mp.mp.dps = 80


def area(n):
    h = mp.pi / n
    s = mp.sin(h / 2)

    total = mp.fsum(
        mp.sin((i + mp.mpf("0.5")) * h)
        * mp.sqrt(
            1 - s**2
            * mp.cos((i + mp.mpf("0.5")) * h)**2
        )
        for i in range(n)
    )

    return 4 * n * s * mp.sin(h) * total


C2 = 5 * mp.pi**2 / 24

print("Candidate C2:", mp.nstr(C2, 40))
print()

print(
    f"{'Resolution':>12}"
    f"{'C2 estimate':>30}"
    f"{'C4 estimate':>30}"
)

for n in (16, 32, 64, 128, 256, 512, 1024, 2048):
    error = 1 - area(n) / (4 * mp.pi)

    c2 = n**2 * error
    c4 = n**4 * (error - C2 / n**2)

    print(
        f"{n:12}"
        f"{mp.nstr(c2, 24):>30}"
        f"{mp.nstr(c4, 24):>30}"
    )

print()
print("Normalized fourth-order coefficient:")
print(mp.nstr(c4 / mp.pi**4, 40))

C4 = -79 * mp.pi**4 / 5760
C6 = 361 * mp.pi**6 / 322560

print()
print("Analytic C4:", mp.nstr(C4, 40))
print("Analytic C6:", mp.nstr(C6, 40))
print()

print(
    f"{'Resolution':>12}"
    f"{'C6 estimate':>30}"
    f"{'Relative error':>24}"
)

for n in (16, 32, 64, 128, 256, 512, 1024, 2048):
    error = 1 - area(n) / (4 * mp.pi)

    c6 = n**6 * (
        error
        - C2 / n**2
        - C4 / n**4
    )

    relative_error = abs(c6 - C6) / abs(C6)

    print(
        f"{n:12}"
        f"{mp.nstr(c6, 24):>30}"
        f"{mp.nstr(relative_error, 12):>24}"
    )
