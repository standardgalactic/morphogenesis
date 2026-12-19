"""Benchmark semantic manifests and intellectual navigation."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.spatial.semantic_entities import (
    SemanticEntity,
)

from morphogenesis.spatial.semantic_registry import (
    SemanticRegistry,
)

from morphogenesis.spatial.semantic_bindings import (
    SpatialBinding,
    SpatialBindings,
)

from morphogenesis.spatial.semantic_manifest import (
    SemanticManifest,
)

from morphogenesis.spatial.semantic_catalogue import (
    mathematical_semantic_library,
)

from morphogenesis.spatial.semantic_analysis import (
    search_entities,
    analyze_semantic_coverage,
)

from morphogenesis.spatial.semantic_navigation import (
    navigate_to_entity,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)


def synthetic_registry(count):
    registry = SemanticRegistry()

    rooms = tuple(
        f"gallery_{index:02d}"
        for index in range(10)
    )

    bindings = SpatialBindings(
        registry, rooms
    )

    for index in range(count):
        category = f"category_{index % 10:02d}"

        entity = SemanticEntity.from_source(
            "benchmark",
            f"document_{index:06d}",
            f"Research Document {index:06d}",
            "document",
            categories=(category,),
            tags=("research",),
        )

        registry.add(entity)

        bindings.add(SpatialBinding(
            entity.identifier,
            rooms[index % len(rooms)],
        ))

    return SemanticManifest(registry, bindings)


def main():
    output = ROOT / "manifests" / "semantics"
    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()

    print(
        "Constructing mathematical semantic library...",
        flush=True,
    )

    t0 = perf_counter()

    manifest, realization, identifiers = (
        mathematical_semantic_library()
    )

    coverage = analyze_semantic_coverage(
        manifest
    )

    if coverage["represented_entities"] != 8:
        raise RuntimeError(
            "Unexpected semantic coverage"
        )

    navigation_reports = []

    for name, agent in AGENT_PROFILES.items():
        navigation = build_navigation_graph(
            realization.assembly, agent
        )

        destination = navigate_to_entity(
            manifest,
            navigation,
            "entrance",
            identifiers["curvature"],
        )

        navigation_reports.append({
            "agent": name,
            "destination": destination,
        })

        print(
            f"  {name}: "
            f"reachable={destination is not None}",
            flush=True,
        )

    search_results = search_entities(
        manifest.registry,
        "geometry",
    )

    library_report = {
        "coverage": coverage,
        "search_results": search_results,
        "navigation": navigation_reports,
        "fingerprint": manifest.manifest()[
            "fingerprint"
        ],
        "total_seconds": perf_counter() - t0,
    }

    (output / "mathematical_library.json").write_text(
        manifest.to_json(),
        encoding="utf-8",
    )

    (output / "library_analysis.json").write_text(
        json.dumps(library_report, indent=2) + "\n",
        encoding="utf-8",
    )

    reports = []

    for count in (100, 1000, 5000):
        print(
            f"Benchmarking {count} semantic entities...",
            flush=True,
        )

        t0 = perf_counter()

        synthetic = synthetic_registry(count)

        t1 = perf_counter()

        coverage = analyze_semantic_coverage(
            synthetic
        )

        results = search_entities(
            synthetic.registry,
            "research",
            category="category_00",
            limit=count,
        )

        t2 = perf_counter()

        serialized = synthetic.to_json()

        t3 = perf_counter()

        restored = SemanticManifest.from_json(
            serialized
        )

        t4 = perf_counter()

        if restored.to_json() != serialized:
            raise RuntimeError(
                "Semantic round-trip mismatch"
            )

        if coverage["coverage_ratio"] != 1.0:
            raise RuntimeError(
                "Synthetic coverage mismatch"
            )

        if len(results) != count // 10:
            raise RuntimeError(
                "Semantic retrieval mismatch"
            )

        report = {
            "entities": count,
            "bindings": coverage["bindings"],
            "search_matches": len(results),
            "coverage_ratio": coverage["coverage_ratio"],
            "serialized_bytes": len(
                serialized.encode("utf-8")
            ),
            "construction_seconds": t1 - t0,
            "analysis_seconds": t2 - t1,
            "serialization_seconds": t3 - t2,
            "restoration_seconds": t4 - t3,
            "total_seconds": perf_counter() - t0,
        }

        reports.append(report)

        print(
            f"  entities={count} "
            f"bindings={report['bindings']} "
            f"matches={report['search_matches']} "
            f"bytes={report['serialized_bytes']} "
            f"time={report['total_seconds']:.6f}s",
            flush=True,
        )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "library": library_report,
            "scaling": reports,
            "total_seconds": elapsed,
        }, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
