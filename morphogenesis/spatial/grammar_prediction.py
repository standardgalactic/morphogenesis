"""Predict recursive grammar expansion before materialization."""

from functools import lru_cache

from .grammar import GrammarError


def predict_expansion(
    grammar,
    depth,
    max_nodes=512,
    max_depth=32,
):
    """Calculate expansion size under explicit resource limits."""

    if type(depth) is not int or depth < 0:
        raise GrammarError(
            "Expansion depth must be a nonnegative integer"
        )

    if type(max_depth) is not int or max_depth < 0:
        raise GrammarError("Invalid depth budget")

    if type(max_nodes) is not int or max_nodes < 1:
        raise GrammarError("Invalid node budget")

    if depth > max_depth:
        raise GrammarError("Expansion depth budget exceeded")

    @lru_cache(maxsize=None)
    def count(symbol, remaining):
        if remaining == 0:
            return 1

        total = 1

        for production in grammar.rules[symbol].children:
            subtotal = count(
                production.symbol,
                remaining - 1,
            )

            total += production.count * subtotal

            if total > max_nodes:
                raise GrammarError(
                    f"Predicted expansion exceeds "
                    f"node budget of {max_nodes}"
                )

        return total

    nodes = count(grammar.root, depth)

    return {
        "nodes": nodes,
        "edges": nodes - 1,
        "depth_limit": depth,
        "node_budget": max_nodes,
        "prediction_states": count.cache_info().currsize,
    }
