"""Benchmark bounded obstacle-aware corridor construction."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.spatial.routing import Rectangle

from morphogenesis.architecture.routed_construction import (
    construct_routed_corridor,
)

from morphogenesis.topology.analysis import analyze_topology


CATALOGUE = {
    "straight_passage": (
        (0, 0),
        (20, 0),
        (),
    ),
    "orthogonal_passage": (
        (0, 0),
        (20, 12),
        (),
    ),
    "obstacle_detour": (
        (0, 0),
        (20, 0),
        (
            Rectangle(7, -4, 13, 4),
        ),
    ),
    "multiple_obstacles": (
        (0, 0),
        (40, 0),
        (
            Rectangle(6, -5, 10, 5),
            Rectangle(16, -8, 20, 2),
            Rectangle(26, -2, 30, 8),
        ),
    ),
}


def main():
    output = ROOT / "manifests" / "routing"
    output.mkdir(parents=True, exist_ok=True)

    reports = []
    started = perf_counter()

    for name, configuration in CATALOGUE.items():
        start, finish, obstacles = configuration

        print(f"Routing {name}...", flush=True)

        t0 = perf_counter()

        route, corridor = construct_routed_corridor(
            name,
            start,
            finish,
            obstacles=obstacles,
        )

        t1 = perf_counter()

        vertices, faces = corridor.mesh()

        t2 = perf_counter()

        topology = analyze_topology(vertices, faces)

        t3 = perf_counter()

        if not (
            topology["manifold"]
            and topology["closed"]
            and topology["orientable"]
            and topology["genus"] == 1
        ):
            raise RuntimeError(
                f"Invalid corridor topology: {name}"
            )

        report = {
            "name": name,
            "route": route.manifest(),
            "corridor": corridor.manifest(),
            "obstacles": [
                {
                    "xmin": r.xmin,
                    "ymin": r.ymin,
                    "xmax": r.xmax,
                    "ymax": r.ymax,
                }
                for r in obstacles
            ],
            "topology": topology,
            "routing_seconds": t1 - t0,
            "mesh_seconds": t2 - t1,
            "validation_seconds": t3 - t2,
            "total_seconds": t3 - t0,
        }

        reports.append(report)

        (output / f"{name}.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )

        print(
            f"  length={route.length:.3f} "
            f"bends={route.bends} "
            f"candidates={route.candidate_nodes} "
            f"expanded={route.expanded_states} "
            f"vertices={len(vertices)} "
            f"faces={len(faces)} "
            f"genus={topology['genus']} "
            f"time={report['total_seconds']:.6f}s",
            flush=True,
        )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "environments": reports,
            "total_seconds": elapsed,
        }, indent=2) + "\n"
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
