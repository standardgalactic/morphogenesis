"""Bounded lexical affinities inferred from titles and abstracts."""

import argparse
from collections import Counter
from itertools import combinations
import json
from math import fsum, log, sqrt
from pathlib import Path
import re
import tempfile
from time import perf_counter

from .index import read_corpus
from .records import CorpusError


STOPWORDS = frozenset("""
the a an and or of in to for is are was were be been
being that this these those with by from as at it its
on which their can may not we our such through between
into than more also both each has have had but what
paper essay article study approach framework
""".split())


def tokenize(text):
    text = re.sub(r"\\[a-zA-Z]+", " ", text)
    return [
        word
        for word in re.findall(r"[a-z]{3,}", text.lower())
        if word not in STOPWORDS
    ]


def analyze_affinity(
    index,
    max_records=200,
    max_chars=1_000_000,
    max_pair_work=5_000_000,
):
    """Compute all positive TF-IDF cosines, never adding references."""
    limits = (
        (max_records, 200),
        (max_chars, 1_000_000),
        (max_pair_work, 5_000_000),
    )
    if any(type(v) is not int or not 1 <= v <= cap for v, cap in limits):
        raise CorpusError("Invalid lexical affinity budget")

    records = index.records
    n = len(records)

    if n > max_records:
        raise CorpusError("Lexical affinity record budget exceeded")

    chars = sum(len(r.title) + len(r.abstract) for r in records)
    if chars > max_chars:
        raise CorpusError("Lexical affinity character budget exceeded")

    documents = [
        Counter(tokenize(r.title) * 3 + tokenize(r.abstract))
        for r in records
    ]

    df = Counter(term for document in documents for term in document)

    # Each cosine iterates only over the smaller sparse vector.
    pair_work = sum(
        min(len(a), len(b)) for a, b in combinations(documents, 2)
    )

    if pair_work > max_pair_work:
        raise CorpusError("Lexical affinity pair work budget exceeded")

    vectors = [
        {
            term: (1 + log(count)) * (1 + log((n + 1) / (df[term] + 1)))
            for term, count in document.items()
        }
        for document in documents
    ]

    norms = [
        sqrt(fsum(value * value for value in vector.values()))
        for vector in vectors
    ]

    pairs = []

    for i, j in combinations(range(n), 2):
        if not norms[i] or not norms[j]:
            continue

        a, b = vectors[i], vectors[j]
        if len(a) > len(b):
            a, b = b, a

        dot = fsum(v * b.get(k, 0) for k, v in a.items())
        if dot <= 0:
            continue

        pairs.append({
            "documents": [records[i].key, records[j].key],
            "similarity": min(1.0, dot / (norms[i] * norms[j])),
            "cross_collection": records[i].collection != records[j].collection,
        })

    pairs.sort(key=lambda p: (-p["similarity"], p["documents"]))

    return {
        "schema_version": 1,
        "metric": "tfidf_cosine",
        "evidence": "inferred_title_abstract",
        "title_weight": 3,
        "documents": n,
        "abstracts": sum(bool(r.abstract.strip()) for r in records),
        "characters": chars,
        "vocabulary": len(df),
        "candidate_pairs": n * (n - 1) // 2,
        "pair_work": pair_work,
        "positive_pairs": len(pairs),
        "cross_collection_pairs": sum(p["cross_collection"] for p in pairs),
        "relationships": pairs,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("index")
    parser.add_argument("--output", default="manifests/corpus/affinity.json")
    args = parser.parse_args()

    start = perf_counter()
    print("Computing bounded lexical affinities...", flush=True)

    try:
        output = Path(args.output).resolve()
        if output == Path(args.index).resolve():
            raise CorpusError("Affinity output would overwrite its input")
        index = read_corpus(args.index, max_records=200)
        report = analyze_affinity(index)
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=output.parent,
                delete=False, suffix=".tmp",
            ) as stream:
                temporary = Path(stream.name)
                json.dump(report, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
            temporary.replace(output)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Affinity rejected: {exc}\n")

    print(json.dumps(
        {k: v for k, v in report.items() if k != "relationships"},
        indent=2,
    ))
    print("\nStrongest cross-collection affinities")
    shown = 0
    for pair in report["relationships"]:
        if not pair["cross_collection"]:
            continue

        a, b = (index.get(key) for key in pair["documents"])
        print(f'{pair["similarity"]:.4f}  {a.title} / {b.title}')
        shown += 1
        if shown == 15:
            break

    print(f"Written: {output}")
    print(f"Elapsed: {perf_counter()-start:.6f}s")


if __name__ == "__main__":
    main()
