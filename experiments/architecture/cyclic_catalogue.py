"""Benchmark architectural environments with circulation cycles."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.architecture.cyclic_forms import (
    CYCLIC_ENVIRONMENTS,
)


def main():
    output = ROOT / "manifests" / "cyclic"
    output.mkdir(parents=True, exist_ok=True)

    reports = []
    started = perf_counter()

    for name, generator in CYCLIC_ENVIRONMENTS.items():
        print(f"Constructing {name}...", flush=True)

        t0 = perf_counter()

        assembly = generator()
        t1 = perf_counter()

        vertices, faces = assembly.mesh()
        t2 = perf_counter()

        manifest = assembly.manifest()

        (output / f"{name}.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )

        t3 = perf_counter()

        report = {
            "name": name,
            "rooms": len(assembly.rooms),
            "corridors": len(assembly.corridors),
            "vertices": len(vertices),
            "faces": len(faces),
            **assembly.connectivity(),
            "mesh_vertices": len(vertices),
            "mesh_faces": len(faces),
            "construction_seconds": t1 - t0,
            "mesh_seconds": t2 - t1,
            "serialization_seconds": t3 - t2,
            "total_seconds": t3 - t0,
        }

        # Distinguish graph vertices from mesh vertices.

        report["graph_vertices"] = report.pop("vertices")
        report["graph_edges"] = report.pop("edges")

        reports.append(report)

        print(
            f"  rooms={report['rooms']} "
            f"corridors={report['corridors']} "
            f"cycles={report['cycle_rank']} "
            f"mesh_vertices={report['mesh_vertices']} "
            f"mesh_faces={report['mesh_faces']} "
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
