"""Translate lexical evidence and explicit citations into navigable links."""

from morphogenesis.corpus.affinity import analyze_affinity
from morphogenesis.corpus.records import CorpusError

from math import isfinite


def build_discovery(index, compiled, max_related=6, minimum_similarity=0.05):
    """Return bounded, ranked neighbors in the scene's identifier namespace."""
    if type(max_related) is not int or not 1 <= max_related <= 12:
        raise CorpusError("Invalid related-document count")

    if (type(minimum_similarity) not in (int, float)
        or not isfinite(minimum_similarity)
        or not 0 <= minimum_similarity <= 1):
        raise CorpusError("Invalid lexical similarity threshold")

    analysis = analyze_affinity(index)
    records = index.records
    ids = compiled.document_identifiers

    if set(ids) != {r.key for r in records} or len(set(ids.values())) != len(ids):
        raise CorpusError("Discovery identifiers do not match corpus")

    neighbors = {r.key: {} for r in records}

    def entry(source, target):
        return neighbors[source].setdefault(target, {
            "identifier": ids[target],
            "lexical_similarity": None,
            "references": False,
            "referenced_by": False,
        })

    citations = 0

    for record in records:
        for target in record.references:
            if target in ids:
                entry(record.key, target)["references"] = True
                entry(target, record.key)["referenced_by"] = True
                citations += 1

    inferred_pairs = 0

    for pair in analysis["relationships"]:
        if pair["similarity"] < minimum_similarity:
            continue

        a, b = pair["documents"]
        entry(a, b)["lexical_similarity"] = pair["similarity"]
        entry(b, a)["lexical_similarity"] = pair["similarity"]
        inferred_pairs += 1

    def rank(item):
        explicit = item["references"] or item["referenced_by"]
        return (
            not explicit,
            -(item["lexical_similarity"] or 0.0),
            item["identifier"],
        )

    ranked = {
        ids[key]: sorted(entries.values(), key=rank)[:max_related]
        for key, entries in neighbors.items()
    }

    return {
        "schema_version": 1,
        "metric": analysis["metric"],
        "evidence": analysis["evidence"],
        "minimum_similarity": minimum_similarity,
        "max_related": max_related,
        "explicit_reference_edges": citations,
        "inferred_pairs": inferred_pairs,
        "displayed_links": sum(map(len, ranked.values())),
        "neighbors": ranked,
    }
