"""Deterministic semantic ordering within a fixed architectural tree."""

from collections import Counter
from itertools import combinations, islice
from math import fsum

from .records import CorpusError
from .affinity import analyze_affinity


def normalize(term):
    return " ".join(term.casefold().split())


def record_features(record):
    result = {normalize(record.collection): 1}

    for terms, weight in ((record.categories, 2), (record.tags, 3)):
        for term in terms:
            key = normalize(term)
            result[key] = max(result.get(key, 0), weight)

    return result


def weighted_jaccard(a, b):
    keys = sorted(a.keys() | b.keys())

    denominator = fsum(
        max(a.get(k, 0), b.get(k, 0))
        for k in keys
    )

    if not denominator:
        return 1.0

    return fsum(
        min(a.get(k, 0), b.get(k, 0))
        for k in keys
    ) / denominator


def tree_distance(a, b):
    """Distance between zero-based binary heap slots, including root 0."""

    if type(a) is not int or type(b) is not int or min(a,b) < 0:
        raise ValueError("Invalid tree slot")

    distance = 0

    while a != b:
        if a > b:
            a = (a - 1) // 2
        else:
            b = (b - 1) // 2

        distance += 1

    return distance


def analyze_cartography(
    index,
    allocations,
    max_rooms=128,
    max_features=128,
    max_swaps=8,
    max_evaluations=16384,
    lexical_order=False,
):
    if any(type(v) is not int for v in (
        max_rooms, max_features, max_swaps, max_evaluations
    )):
        raise CorpusError("Cartography budgets must be integers")

    if not (
        1 <= max_rooms <= 128
        and 1 <= max_features <= 128
        and 0 <= max_swaps <= 8
        and 1 <= max_evaluations <= 16384
    ):
        raise CorpusError("Invalid cartography budget")

    allocations = tuple(islice(allocations, max_rooms + 1))
    n = len(allocations)

    if n > max_rooms:
        raise CorpusError("Cartography room budget exceeded")

    terms = sum(
        1 + len(record.tags) + len(record.categories)
        for record in index.records
    )

    if terms > 100000:
        raise CorpusError("Cartography metadata budget exceeded")

    if sum(len(r.references) for r in index.records) > 50000:
        raise CorpusError("Cartography reference budget exceeded")

    names = [room.name for room in allocations]
    records = {r.key: r for r in index.records}

    locations = {}
    profiles = []
    truncated = 0

    for i, room in enumerate(allocations):
        counts = Counter()

        for key in room.document_keys:
            if key not in records or key in locations:
                raise CorpusError(
                    "Invalid cartography document allocation"
                )

            locations[key] = i
            counts.update(record_features(records[key]))

        ranked = sorted(
            counts.items(),
            key=lambda p: (-p[1], p[0]),
        )

        if len(ranked) > max_features:
            truncated += 1

        size = max(1, len(room.document_keys))

        profiles.append({
            term: weight / size
            for term, weight in ranked[:max_features]
        })

    if set(locations) != set(records):
        raise CorpusError("Incomplete cartography allocation")

    references = Counter()

    for record in index.records:
        a = locations[record.key]

        for target in record.references:
            b = locations.get(target)

            if b is not None and a != b:
                references[tuple(sorted((a, b)))] += 1

    lexical_totals = Counter()
    lexical_report = None
    if lexical_order:
        lexical_report = analyze_affinity(index)
        for pair in lexical_report["relationships"]:
            a, b = (locations[key] for key in pair["documents"])
            if a != b:
                lexical_totals[tuple(sorted((a, b)))] += pair["similarity"]

    metadata_weight = 0.375 if lexical_order else 0.75
    text_weight = 0.375 if lexical_order else 0.0

    affinity = [[0.0] * n for _ in range(n)]
    pairs = []

    distances = [
        [tree_distance(i+1, j+1) for j in range(n)]
        for i in range(n)
    ]

    for i, j in combinations(range(n), 2):
        similarity = weighted_jaccard(
            profiles[i], profiles[j]
        )

        refs = references[i, j]

        denominator = max(
            1, len(allocations[i].document_keys) * len(allocations[j].document_keys)
        )
        lexical = lexical_totals[i, j] / denominator
        weight = (
            metadata_weight * similarity
            + text_weight * lexical
            + 0.25 * bool(refs)
        )

        affinity[i][j] = affinity[j][i] = weight

        if weight > 0:
            pairs.append({
                "rooms": [names[i], names[j]],
                "similarity": similarity,
                "metadata_distance": 1 - similarity,
                **({"lexical_similarity": lexical} if lexical_order else {}),
                "references": refs,
                "affinity": weight,
            })

    total_weight = fsum(p["affinity"] for p in pairs)

    def cost(order):
        return fsum(
            affinity[order[i]][order[j]] * distances[i][j]
            for i, j in combinations(range(n), 2)
        )

    def adjacency(order):
        return fsum(
            affinity[order[i]][order[j]]
            for i, j in combinations(range(n), 2)
            if distances[i][j] == 1
        )

    order = list(range(n))

    before = cost(order)
    before_adjacency = adjacency(order)

    evaluations = 0
    accepted = 0

    for _ in range(max_swaps):
        if not total_weight:
            break

        best = None
        best_delta = -1e-10

        for i, j in combinations(range(n), 2):
            if evaluations >= max_evaluations:
                break

            evaluations += 1

            a, b = order[i], order[j]

            delta = fsum(
                (
                    affinity[a][order[k]] -
                    affinity[b][order[k]]
                )
                * (distances[j][k] - distances[i][k])
                for k in range(n)
                if k != i and k != j
            )

            if delta < best_delta:
                best_delta = delta
                best = (i, j)

        if best is None:
            break

        i, j = best

        order[i], order[j] = order[j], order[i]
        accepted += 1

        if evaluations >= max_evaluations:
            break

    after = cost(order)

    if after > before + 1e-9:
        raise RuntimeError("Cartography cost increased")

    return {
        "schema_version": 1,
        "metric": (
            "weighted_jaccard_and_tfidf_cosine" if lexical_order
            else "weighted_jaccard"
        ),
        "affinity_weights": {
            "metadata": metadata_weight,
            **({"lexical": text_weight} if lexical_order else {}),
            "references": 0.25,
        },
        **({"lexical_evidence": {
            k: v for k, v in lexical_report.items() if k != "relationships"
        }} if lexical_order else {}),
        "baseline_order": names,
        "room_order": [names[i] for i in order],
        "room_pairs": n * (n - 1) // 2,
        "positive_pairs": len(pairs),
        "reference_pairs": len(references),
        "truncated_profiles": truncated,
        "swap_evaluations": evaluations,
        "accepted_swaps": accepted,
        "before_mean_hops": (
            before / total_weight if total_weight else None
        ),
        "after_mean_hops": (
            after / total_weight if total_weight else None
        ),
        "before_adjacency": before_adjacency,
        "after_adjacency": adjacency(order),
        "relationships": sorted(
            pairs,
            key=lambda p: (-p["affinity"], p["rooms"])
        )[:64],
    }
