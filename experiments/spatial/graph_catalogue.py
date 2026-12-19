import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]

sys.path.insert(0,str(ROOT))

from morphogenesis.spatial.catalogue import (
    GRAPH_CATALOGUE,
)

from morphogenesis.spatial.analysis import (
    analyze_graph,
)

from morphogenesis.spatial.planning import (
    plan_tree,
)


def main():
    output = ROOT / "manifests" / "graphs"
    output.mkdir(parents=True,exist_ok=True)

    catalogue = []

    print(
        f"{'Graph':<26}"
        f"{'Nodes':>8}"
        f"{'Edges':>8}"
        f"{'Cycles':>8}"
        f"{'Tree':>8}"
        f"{'Seconds':>12}"
    )

    start = perf_counter()

    for name,generator in GRAPH_CATALOGUE.items():
        t = perf_counter()

        graph = generator()
        report = analyze_graph(graph)

        manifest = {
            "name": name,
            "graph": graph.manifest(),
            "analysis": report,
        }

        if report["tree"]:
            plan = plan_tree(
                graph,
                "entrance",
            )

            manifest["construction_plan"] = (
                plan.manifest()
            )

        else:
            manifest["construction_plan"] = None

        path = output / f"{name}.json"

        path.write_text(
            json.dumps(manifest,indent=2)
        )

        elapsed = perf_counter()-t

        catalogue.append({
            "name": name,
            "analysis": report,
            "seconds": elapsed,
        })

        print(
            f"{name:<26}"
            f"{report['vertices']:8}"
            f"{report['edges']:8}"
            f"{report['cycle_rank']:8}"
            f"{str(report['tree']):>8}"
            f"{elapsed:12.6f}",
            flush=True,
        )

    (output / "catalogue.json").write_text(
        json.dumps(catalogue,indent=2)
    )

    print(
        "Total:",
        perf_counter()-start,
    )


if __name__ == "__main__":
    main()
