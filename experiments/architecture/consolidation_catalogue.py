"""Benchmark consolidated architectural boundaries."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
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

from morphogenesis.topology.surface_components import (
    analyze_surface_components,
)


def realized(generator):
    return realize_tree(
        generator(), "entrance"
    ).assembly


CATALOGUE = {
    "linear_index": (
        lambda: realized(linear_index), 0
    ),
    "disciplinary_library": (
        lambda: realized(disciplinary_library), 0
    ),
    "mathematical_archive": (
        lambda: realized(mathematical_archive), 0
    ),
    "rectangular_gallery": (
        rectangular_gallery, 1
    ),
    "double_gallery": (
        double_gallery, 2
    ),
}


def main():
    output = ROOT / "manifests" / "consolidation"
    output.mkdir(parents=True, exist_ok=True)

    reports = []
    started = perf_counter()

    for name, configuration in CATALOGUE.items():
        generator, expected_genus = configuration

        print(f"Consolidating {name}...", flush=True)

        t0 = perf_counter()

        assembly = generator()

        original_vertices, original_faces = assembly.mesh()

        t1 = perf_counter()

        result = consolidate_assembly(assembly)
        vertices, faces = result.mesh()

        t2 = perf_counter()

        components = analyze_surface_components(
            vertices, faces
        )

        t3 = perf_counter()

        genera = [c["genus"] for c in components]

        if genera != [expected_genus, expected_genus]:
            raise RuntimeError(
                f"Unexpected boundary genera: {name}: {genera}"
            )

        if not all(
            c["manifold"]
            and c["closed"]
            and c["orientable"]
            for c in components
        ):
            raise RuntimeError(
                f"Invalid boundary topology: {name}"
            )

        signed_volume = sum(
            c["signed_volume"] for c in components
        )

        volume_residual = abs(
            signed_volume
            - result.statistics["material_volume"]
        )

        if volume_residual > 1e-6:
            raise RuntimeError(
                f"Volume conservation failed: {name}"
            )

        report = {
            "name": name,
            "expected_genus": expected_genus,
            "original_vertices": len(original_vertices),
            "original_faces": len(original_faces),
            "consolidated": result.manifest(),
            "boundary_components": components,
            "volume_residual": volume_residual,
            "assembly_seconds": t1 - t0,
            "consolidation_seconds": t2 - t1,
            "validation_seconds": t3 - t2,
            "total_seconds": t3 - t0,
        }

        reports.append(report)

        (output / f"{name}.json").write_text(
            json.dumps(report, indent=2) + "\n"
        )

        print(
            f"  cells={result.statistics['candidate_cells']} "
            f"vertices={len(original_vertices)}->{len(vertices)} "
            f"faces={len(original_faces)}->{len(faces)} "
            f"components={len(components)} "
            f"genera={genera} "
            f"volume={signed_volume:.6f} "
            f"residual={volume_residual:.3e} "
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
