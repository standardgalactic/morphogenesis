import sys
import json

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.architecture.environments import (
    ENVIRONMENT_FORMS,
)

from morphogenesis.backends.blender import (
    clear_scene,
    create_mesh,
    save_blend,
    export_glb,
)

from morphogenesis.topology.analysis import analyze_topology


assets = ROOT / "assets" / "environments"
assets.mkdir(parents=True, exist_ok=True)

manifest = ROOT / "manifests" / "environments.json"
manifest.parent.mkdir(parents=True, exist_ok=True)

results = []
start = perf_counter()
total = len(ENVIRONMENT_FORMS)

for i, (name, generator) in enumerate(
    ENVIRONMENT_FORMS.items(), start=1
):
    item_start = perf_counter()

    print(
        f"[{i}/{total}] Generating {name}",
        flush=True,
    )

    vertices, faces = generator()

    report = analyze_topology(vertices, faces)

    if not report["manifold"]:
        raise RuntimeError(
            f"{name}: nonmanifold geometry"
        )

    clear_scene()
    obj = create_mesh(name, vertices, faces)

    blend = assets / f"{name}.blend"
    glb = assets / f"{name}.glb"

    save_blend(blend)
    export_glb(glb)

    elapsed = perf_counter() - item_start

    report.update({
        "name": name,
        "seconds": elapsed,
        "blend_bytes": blend.stat().st_size,
        "glb_bytes": glb.stat().st_size,
        "assets": {
            "blend": str(blend.relative_to(ROOT)),
            "glb": str(glb.relative_to(ROOT)),
        },
    })

    results.append(report)

    manifest.write_text(
        json.dumps(results, indent=2) + "\n"
    )

    total_elapsed = perf_counter() - start
    eta = total_elapsed / i * (total-i)

    print(
        f"[{i}/{total}] Completed {name}: "
        f"{len(vertices)} vertices, "
        f"{elapsed:.3f}s, "
        f"ETA {eta:.1f}s",
        flush=True,
    )

print(
    f"Catalogue completed in "
    f"{perf_counter()-start:.3f}s",
    flush=True,
)
