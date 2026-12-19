from math import sqrt


def golden_section(
    function,
    lower,
    upper,
    tolerance=1e-5,
    max_iterations=100,
):
    if lower >= upper:
        raise ValueError("Invalid interval")

    if tolerance <= 0:
        raise ValueError("Tolerance must be positive")

    ratio = (sqrt(5) - 1) / 2

    a, b = lower, upper

    c = b - ratio * (b - a)
    d = a + ratio * (b - a)

    fc = function(c)
    fd = function(d)

    evaluations = 2
    history = []

    for iteration in range(max_iterations):
        history.append({
            "iteration": iteration,
            "lower": a,
            "upper": b,
            "width": b - a,
            "best_energy": min(fc, fd),
        })

        if b - a <= tolerance:
            break

        if fc < fd:
            b, d, fd = d, c, fc
            c = b - ratio * (b - a)
            fc = function(c)
        else:
            a, c, fc = c, d, fd
            d = a + ratio * (b - a)
            fd = function(d)

        evaluations += 1

    x = (a + b) / 2

    return {
        "minimum": x,
        "value": function(x),
        "evaluations": evaluations + 1,
        "interval_width": b - a,
        "converged": b - a <= tolerance,
        "history": history,
    }
