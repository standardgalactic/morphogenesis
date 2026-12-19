from math import log


def observed_order(error_coarse, error_fine, ratio=2):
    if min(error_coarse, error_fine) <= 0:
        raise ValueError("Errors must be positive")

    if ratio <= 1:
        raise ValueError("Refinement ratio must exceed one")

    return log(error_coarse / error_fine) / log(ratio)


def richardson(coarse, fine, order=2, ratio=2):
    if order <= 0:
        raise ValueError("Order must be positive")

    if ratio <= 1:
        raise ValueError("Refinement ratio must exceed one")

    factor = ratio**order

    return (factor * fine - coarse) / (factor - 1)


def extrapolation_table(values, order=2, ratio=2):
    if not values:
        raise ValueError("At least one value required")

    table = [list(values)]

    while len(table[-1]) > 1:
        previous = table[-1]
        current_order = order * len(table)

        current = [
            richardson(
                previous[i],
                previous[i + 1],
                order=current_order,
                ratio=ratio,
            )
            for i in range(len(previous) - 1)
        ]

        table.append(current)

    return table
