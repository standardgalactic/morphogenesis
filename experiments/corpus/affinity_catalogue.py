"""Bounded benchmarks for inferred document affinity."""
from pathlib import Path
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from morphogenesis.corpus.affinity import analyze_affinity
from morphogenesis.corpus.index import CorpusIndex
from morphogenesis.corpus.records import CorpusRecord


def main():
    topics = (
        "tensor metric geometry", "logical proof algebra",
        "memory history computation", "institutional collective participation",
        "cognition perceptual control", "spatial architecture corridors",
    )
    for n in (21, 50, 100, 200):
        print(f"Analyzing {n} synthetic records...", flush=True)
        index = CorpusIndex([
            CorpusRecord(
                f"doc-{i:03d}",
                topics[i % len(topics)],
                f"Topic {i % 6}",
                abstract=" ".join([
                    topics[(i + 1) % len(topics)],
                    "relational constraint",
                    *[f"term{chr(97+(i+j)%26)}{chr(97+(j//26)%26)}"
                      for j in range(48)],
                ]),
            )
            for i in range(n)
        ])
        start = perf_counter()
        report = analyze_affinity(index)
        print(
            f"  pairs={report['candidate_pairs']} "
            f"positive={report['positive_pairs']} "
            f"work={report['pair_work']} "
            f"time={perf_counter()-start:.6f}s",
            flush=True,
        )


if __name__ == "__main__":
    main()
