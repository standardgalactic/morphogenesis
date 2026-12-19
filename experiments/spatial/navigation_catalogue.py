"""Benchmark agent-relative architectural navigability."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)

from morphogenesis.spatial.navigation_analysis import (
    analyze_navigation,
)

from morphogenesis.spatial.navigation_paths import (
    shortest_navigation_path,
    alternative_navigation_path,
)

from morphogenesis.architecture.cyclic_forms import (
    rectangular_gallery,
    double_gallery,
)

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
)

from morphogenesis.spatial.realization import realize_tree


def realized(generator):
    return realize_tree(
        generator(), "entrance"
    ).assembly


CATALOGUE = {
    "linear_index": (
        lambda: realized(linear_index),
        "entrance",
        "conclusions",
    ),
    "disciplinary_library": (
        lambda: realized(disciplinary_library),
        "entrance",
        "physics",
    ),
    "mathematical_archive": (
        lambda: realized(mathematical_archive),
        "entrance",
        "curvature",
    ),
    "rectangular_gallery": (
        rectangular_gallery,
        "entrance",
        "northeast",
    ),
    "double_gallery": (
        double_gallery,
        "southwest",
        "northeast",
    ),
}


def main():
    output = ROOT / "manifests" / "navigation"
    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()
    reports = []

    for name, configuration in CATALOGUE.items():
        generator, entrance, destination = configuration

        print(f"Analyzing {name}...", flush=True)

        assembly = generator()
        environment_reports = []

        for agent_name, agent in AGENT_PROFILES.items():
            t0 = perf_counter()

            graph = build_navigation_graph(
                assembly, agent
            )

            t1 = perf_counter()

            analysis = analyze_navigation(
                graph, entrance
            )

            t2 = perf_counter()

            primary = shortest_navigation_path(
                graph, entrance, destination
            )

            alternative = alternative_navigation_path(
                graph, entrance, destination
            )

            t3 = perf_counter()

            report = {
                "environment": name,
                "agent": agent.manifest(),
                "analysis": analysis,
                "primary_path": (
                    primary.manifest()
                    if primary is not None
                    else None
                ),
                "alternative_path": (
                    alternative.manifest()
                    if alternative is not None
                    else None
                ),
                "graph_seconds": t1 - t0,
                "analysis_seconds": t2 - t1,
                "path_seconds": t3 - t2,
                "total_seconds": t3 - t0,
            }

            reports.append(report)
            environment_reports.append({
                **report,
                "graph": graph.manifest(),
            })

            print(
                f"  {agent_name}: "
                f"reachable={analysis['reachable_count']}"
                f"/{analysis['total_rooms']} "
                f"cycles={analysis['cycle_rank']} "
                f"bridges={len(analysis['bridges'])} "
                f"articulations="
                f"{len(analysis['articulation_points'])} "
                f"alternative={alternative is not None} "
                f"time={report['total_seconds']:.6f}s",
                flush=True,
            )

        (output / f"{name}.json").write_text(
            json.dumps(environment_reports, indent=2)
            + "\n"
        )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "analyses": reports,
            "total_analyses": len(reports),
            "total_seconds": elapsed,
        }, indent=2) + "\n"
    )

    print(
        f"Total: {len(reports)} analyses "
        f"in {elapsed:.6f}s",
        flush=True,
    )


if __name__ == "__main__":
    main()
