"""Benchmark deterministic spatial graph realization."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.spatial.catalogue import (
    linear_index,
    disciplinary_library,
    mathematical_archive,
)

from morphogenesis.spatial.realization import realize_tree


CATALOGUE = {
    "linear_index": linear_index,
    "disciplinary_library": disciplinary_library,
    "mathematical_archive": mathematical_archive,
}


def main():
    output = ROOT / "manifests" / "realizations"
    output.mkdir(parents=True, exist_ok=True)

    reports = []
    started = perf_counter()

    for name, generator in CATALOGUE.items():
        print(f"Realizing {name}...", flush=True)

        graph = generator()

        t0 = perf_counter()
        result = realize_tree(graph, "entrance")
        t1 = perf_counter()

        vertices, faces = result.mesh()
        t2 = perf_counter()

        manifest = result.manifest()

        (output / f"{name}.json").write_text(
            json.dumps(manifest, indent=2) + "\n"
        )

        t3 = perf_counter()

        report = {
            "name": name,
            "rooms": len(result.assembly.rooms),
            "corridors": len(result.assembly.corridors),
            "vertices": len(vertices),
            "faces": len(faces),
            "realization_seconds": t1 - t0,
            "mesh_seconds": t2 - t1,
            "serialization_seconds": t3 - t2,
            "total_seconds": t3 - t0,
        }

        reports.append(report)

        print(
            f"  rooms={report['rooms']} "
            f"corridors={report['corridors']} "
            f"vertices={report['vertices']} "
            f"faces={report['faces']} "
            f"time={report['total_seconds']:.6f}s",
            flush=True,
        )

    elapsed = perf_counter() - started

    summary = {
        "realizations": reports,
        "total_seconds": elapsed,
    }

    (output / "catalogue.json").write_text(
        json.dumps(summary, indent=2) + "\n"
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
