"""Benchmark bounded corpus compilation and realization."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.corpus.records import CorpusRecord

from morphogenesis.corpus.index import (
    CorpusIndex,
    read_corpus,
)

from morphogenesis.corpus.compiler import compile_corpus

from morphogenesis.corpus.realization import realize_corpus

from morphogenesis.spatial.analysis import analyze_graph

from morphogenesis.spatial.semantic_analysis import (
    analyze_semantic_coverage,
)

from morphogenesis.spatial.semantic_manifest import (
    SemanticManifest,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)

from morphogenesis.spatial.semantic_navigation import (
    navigate_to_entity,
)


def synthetic_corpus(count, collections=10):
    return CorpusIndex(
        CorpusRecord(
            key=f"document_{index:06d}",
            title=f"Research Document {index:06d}",
            collection=(
                f"Collection {index % collections:02d}"
            ),
            tags=("research",),
        )
        for index in range(count)
    )


def main():
    output = ROOT / "manifests" / "corpus"
    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()
    reports = []

    for count in (100, 1000, 5000):
        print(
            f"Compiling {count} corpus records...",
            flush=True,
        )

        t0 = perf_counter()

        index = synthetic_corpus(count)

        t1 = perf_counter()

        compiled = compile_corpus(
            index,
            namespace="benchmark",
        )

        t2 = perf_counter()

        coverage = analyze_semantic_coverage(
            compiled.semantics
        )

        topology = analyze_graph(compiled.graph)

        serialized = compiled.semantics.to_json()

        restored = SemanticManifest.from_json(
            serialized
        )

        if restored.to_json() != serialized:
            raise RuntimeError(
                "Corpus manifest round-trip mismatch"
            )

        if coverage["coverage_ratio"] != 1.0:
            raise RuntimeError(
                "Incomplete corpus representation"
            )

        if not topology["tree"]:
            raise RuntimeError(
                "Invalid corpus organization"
            )

        report = {
            **compiled.prediction,
            "semantic_entities": coverage["entities"],
            "semantic_bindings": coverage["bindings"],
            "semantic_coverage": coverage["coverage_ratio"],
            "maximum_degree": topology["maximum_degree"],
            "serialized_bytes": len(
                serialized.encode("utf-8")
            ),
            "index_seconds": t1 - t0,
            "compilation_seconds": t2 - t1,
            "total_seconds": perf_counter() - t0,
        }

        reports.append(report)

        print(
            f"  documents={count} "
            f"rooms={report['rooms']} "
            f"shelves={report['shelves']} "
            f"coverage={report['semantic_coverage']:.0%} "
            f"time={report['total_seconds']:.6f}s",
            flush=True,
        )

    print(
        "Realizing curated research corpus...",
        flush=True,
    )

    t0 = perf_counter()

    index = read_corpus(
        ROOT / "examples/corpus/research.json"
    )

    compiled = compile_corpus(
        index,
        namespace="flyxion",
    )

    agent = AGENT_PROFILES["pedestrian"]

    realized = realize_corpus(
        compiled,
        agent=agent,
    )

    vertices, faces = realized.mesh()

    navigation = build_navigation_graph(
        realized.realization.assembly,
        agent,
    )

    destinations = {}

    for key, identifier in sorted(
        compiled.document_identifiers.items()
    ):
        destination = navigate_to_entity(
            compiled.semantics,
            navigation,
            "entrance",
            identifier,
        )

        if destination is None:
            raise RuntimeError(
                f"Unreachable document: {key}"
            )

        destinations[key] = destination

    physical_report = {
        **compiled.prediction,
        "vertices": len(vertices),
        "faces": len(faces),
        "furnished_rooms": len(
            realized.furnished_rooms
        ),
        "reachable_documents": len(destinations),
        "destinations": destinations,
        "total_seconds": perf_counter() - t0,
    }

    (output / "research_library.json").write_text(
        json.dumps(
            realized.manifest(),
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    (output / "research_analysis.json").write_text(
        json.dumps(physical_report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(
        f"  rooms={physical_report['rooms']} "
        f"shelves={physical_report['shelves']} "
        f"vertices={len(vertices)} "
        f"faces={len(faces)} "
        f"reachable={len(destinations)} "
        f"time={physical_report['total_seconds']:.6f}s",
        flush=True,
    )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "scaling": reports,
            "physical_realization": physical_report,
            "total_seconds": elapsed,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
