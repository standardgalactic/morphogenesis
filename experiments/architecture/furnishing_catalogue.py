"""Benchmark furnished interiors and agent-relative free space."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.architecture.furnishing_catalogue import (
    FURNISHING_CATALOGUE,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.interior_space import (
    analyze_interior_space,
)

from morphogenesis.topology.surface_components import (
    signed_surface_volume,
)


def main():
    output = ROOT / "manifests" / "furnishings"
    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()
    reports = []

    for name, generator in FURNISHING_CATALOGUE.items():
        print(f"Furnishing {name}...", flush=True)

        t0 = perf_counter()

        room = generator()
        statistics = room.statistics()

        t1 = perf_counter()

        vertices, faces = room.mesh()

        volume = signed_surface_volume(
            vertices, faces
        )

        residual = abs(
            volume - statistics["occupied_volume"]
        )

        if residual > 1e-6:
            raise RuntimeError(
                f"Furnishing volume mismatch: {name}"
            )

        t2 = perf_counter()

        analyses = []

        print(
            f"  objects={statistics['furnishings']} "
            f"floor_occupation="
            f"{statistics['floor_occupation_ratio']:.2%} "
            f"vertices={len(vertices)} "
            f"faces={len(faces)} "
            f"volume_residual={residual:.3e}",
            flush=True,
        )

        for agent_name, agent in AGENT_PROFILES.items():
            analysis_started = perf_counter()

            analysis = analyze_interior_space(
                room, agent
            )

            analysis["seconds"] = (
                perf_counter() - analysis_started
            )

            analyses.append(analysis)

            print(
                f"  {agent_name}: "
                f"components={analysis['components']} "
                f"free={analysis['free_ratio']:.2%} "
                f"cells={analysis['candidate_cells']} "
                f"time={analysis['seconds']:.6f}s",
                flush=True,
            )

        by_agent = {
            report["agent"]: report
            for report in analyses
        }

        if name == "partitioned_chamber":
            if by_agent["pedestrian"]["components"] != 2:
                raise RuntimeError(
                    "Partition did not disconnect interior"
                )

        if name == "bottleneck_chamber":
            expected = {
                "pedestrian": 1,
                "wide_occupant": 2,
                "compact_robot": 1,
            }

            for agent_name, components in expected.items():
                if (
                    by_agent[agent_name]["components"]
                    != components
                ):
                    raise RuntimeError(
                        f"Bottleneck prediction failed: "
                        f"{agent_name}"
                    )

        report = {
            "name": name,
            "statistics": statistics,
            "vertices": len(vertices),
            "faces": len(faces),
            "volume_residual": residual,
            "interior_analyses": analyses,
            "placement_seconds": t1 - t0,
            "mesh_seconds": t2 - t1,
            "total_seconds": perf_counter() - t0,
        }

        reports.append(report)

        (output / f"{name}.json").write_text(
            json.dumps({
                **report,
                "room": room.manifest(),
            }, indent=2) + "\n"
        )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "environments": reports,
            "total_analyses": sum(
                len(r["interior_analyses"])
                for r in reports
            ),
            "total_seconds": elapsed,
        }, indent=2) + "\n"
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
