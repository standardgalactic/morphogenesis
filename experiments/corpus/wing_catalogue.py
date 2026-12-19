"""Bounded end-to-end benchmarks for multiscale cartography."""

import json
import sys
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.index import CorpusIndex
from morphogenesis.corpus.records import CorpusRecord, CorpusError
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.corpus.wings import wing_policy
from morphogenesis.spatial.admissibility import AGENT_PROFILES
from morphogenesis.viewer.scene import build_scene


def synthetic(count, collections):
    return CorpusIndex(
        CorpusRecord(
            f"doc_{i:04d}", f"Geometry and curvature {i}",
            f"Collection {i % collections:02d}",
            abstract=f"Surface invariants in domain {i % 3}",
            references=(f"doc_{(i+1) % count:04d}",),
        )
        for i in range(count)
    )


def main():
    baseline = []
    start = perf_counter()
    cases = [
        (21, 6, 12, 6),
        (100, 6, 12, 6),
        (200, 6, 12, 6),
        (20, 20, 12, 6),
        (30, 1, 1, 1),
    ]
    for number, (documents, collections, room_capacity, shelf_capacity) in enumerate(cases, 1):
        print(f"[{number}/{len(cases)}] Realizing {documents} records in {collections} collections...", flush=True)
        t = perf_counter()
        compiled = compile_corpus(
            synthetic(documents, collections),
            layout="wings", lexical_order=True,
            policy=wing_policy(room_capacity, shelf_capacity),
        )
        realized = realize_corpus(compiled, agent=AGENT_PROFILES["pedestrian"])
        scene = build_scene(realized)
        stats = scene["statistics"]
        result = {
            "collections": collections,
            "room_capacity": room_capacity,
            "shelf_capacity": shelf_capacity,
            **stats,
            "mean_hops_before": compiled.cartography["before_mean_hops"],
            "mean_hops_after": compiled.cartography["after_mean_hops"],
            "swap_evaluations": compiled.cartography["swap_evaluations"],
        }
        baseline.append(result)
        print(
            f"  rooms={stats['rooms']} galleries={stats['galleries']} "
            f"reading_rooms={stats['reading_rooms']} shelves={stats['furnishings']} "
            f"books={stats['books']} triangles={stats['triangles']} "
            f"time={perf_counter()-t:.6f}s", flush=True,
        )
    try:
        compile_corpus(synthetic(21, 21), layout="wings")
    except CorpusError as error:
        print(f"Correctly rejected oversized layout: {error}", flush=True)
    else:
        raise AssertionError("Oversized wing layout was not rejected")
    output = Path("manifests/corpus/wing-baseline.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(baseline, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(f"Total: {perf_counter()-start:.6f}s\nWritten: {output}", flush=True)


if __name__ == "__main__":
    main()
