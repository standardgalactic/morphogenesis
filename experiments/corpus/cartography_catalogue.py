"""Bounded room-order experiments, without large physical realizations."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.corpus.index import CorpusIndex, read_corpus
from morphogenesis.corpus.records import CorpusRecord
from morphogenesis.corpus.compiler import compile_corpus


def synthetic(count):
    return CorpusIndex(
        CorpusRecord(
            key=f"document_{i:06d}",
            title=f"Synthetic document {i}",
            collection=f"Collection {i % 10:02d}",
            tags=(
                f"topic_{(i % 10) % 3}",
                f"method_{(i % 10) % 3}",
                f"detail_{i % 7}",
            ),
            references=(
                (f"document_{i+3:06d}",)
                if i+3 < count else ()
            ),
        )
        for i in range(count)
    )


def report(label, index):
    start = perf_counter()

    print(
        f"Optimizing {label} ({len(index.records)} records)...",
        flush=True,
    )

    compiled = compile_corpus(index, semantic_order=True)
    c = compiled.cartography

    result = {
        "label": label,
        "documents": len(index.records),
        "rooms": compiled.prediction["rooms"],
        "before": c["before_mean_hops"],
        "after": c["after_mean_hops"],
        "evaluations": c["swap_evaluations"],
        "swaps": c["accepted_swaps"],
    }

    print(
        f"  {result} time={perf_counter()-start:.6f}s",
        flush=True,
    )

    return result


results = [
    report(
        "controlled",
        read_corpus(ROOT / "examples/corpus/cartography.json"),
    ),
    report(
        "research",
        read_corpus(ROOT / "examples/corpus/research.json"),
    ),
]

for count in (100, 1000, 5000):
    results.append(report(f"synthetic_{count}", synthetic(count)))

output = ROOT / "results" / "cartography-baseline.json"
output.parent.mkdir(parents=True, exist_ok=True)

output.write_text(json.dumps(results, indent=2) + "\n")
