"""Evaluate bounded semantic cycle closure on the synthetic corpus."""
from pathlib import Path
from time import perf_counter
import json
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.spatial.admissibility import AGENT_PROFILES


def main():
    compiled = compile_corpus(
        read_corpus("examples/corpus/cartography.json"), lexical_order=True,
    )
    reports = []
    for count in (0, 1, 2, 3):
        print(f"Trying up to {count} semantic connections...", flush=True)
        start = perf_counter()
        result = realize_corpus(
            compiled, agent=AGENT_PROFILES["pedestrian"],
            semantic_connections=True, max_shortcuts=count,
        )
        report = result.connectivity
        reports.append({"requested":count, **report})
        print(f"  cycles={report['cycles_added']} "
              f"hops={report['after_mean_hops']:.6f} "
              f"attempted={report['attempted_pairs']} "
              f"time={perf_counter()-start:.6f}s", flush=True)
    path = Path("manifests/corpus/connectivity-catalogue.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(reports, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    main()
