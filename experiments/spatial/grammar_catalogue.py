"""Benchmark recursive spatial grammar expansion."""

import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.spatial.grammar_catalogue import (
    GRAMMAR_CATALOGUE,
)

from morphogenesis.spatial.grammar_prediction import (
    predict_expansion,
)

from morphogenesis.spatial.grammar_expansion import (
    expand_grammar,
)

from morphogenesis.spatial.analysis import analyze_graph

from morphogenesis.spatial.realization import realize_tree

from morphogenesis.architecture.consolidation import (
    consolidate_assembly,
)

from morphogenesis.topology.surface_components import (
    analyze_surface_components,
)

from morphogenesis.spatial.admissibility import (
    AGENT_PROFILES,
)

from morphogenesis.spatial.navigability import (
    build_navigation_graph,
)

from morphogenesis.spatial.navigation_analysis import (
    analyze_navigation,
)


def main():
    output = ROOT / "manifests" / "grammars"
    output.mkdir(parents=True, exist_ok=True)

    started = perf_counter()
    reports = []

    for name, configuration in GRAMMAR_CATALOGUE.items():
        generator, depth = configuration

        print(f"Expanding {name}...", flush=True)

        grammar = generator()

        t0 = perf_counter()

        prediction = predict_expansion(
            grammar, depth
        )

        t1 = perf_counter()

        expansion = expand_grammar(
            grammar, depth
        )

        t2 = perf_counter()

        topology = analyze_graph(
            expansion.graph
        )

        t3 = perf_counter()

        if not topology["tree"]:
            raise RuntimeError(
                f"Non-tree grammar expansion: {name}"
            )

        if prediction["nodes"] != len(
            expansion.graph.nodes
        ):
            raise RuntimeError(
                f"Incorrect expansion prediction: {name}"
            )

        report = {
            "name": name,
            "prediction": prediction,
            "topology": topology,
            "prediction_seconds": t1 - t0,
            "expansion_seconds": t2 - t1,
            "analysis_seconds": t3 - t2,
            "total_seconds": t3 - t0,
        }

        reports.append(report)

        (output / f"{name}.json").write_text(
            json.dumps({
                **report,
                "expansion": expansion.manifest(),
            }, indent=2) + "\n"
        )

        print(
            f"  rooms={len(expansion.graph.nodes)} "
            f"edges={len(expansion.graph.edges)} "
            f"depth={depth} "
            f"prediction_states="
            f"{prediction['prediction_states']} "
            f"time={report['total_seconds']:.6f}s",
            flush=True,
        )

    print(
        "Validating end-to-end architectural pipeline...",
        flush=True,
    )

    t0 = perf_counter()

    generator, _ = GRAMMAR_CATALOGUE[
        "recursive_sequence"
    ]

    expansion = expand_grammar(generator(), 4)

    realization = realize_tree(
        expansion.graph,
        expansion.root,
    )

    consolidated = consolidate_assembly(
        realization.assembly
    )

    components = analyze_surface_components(
        *consolidated.mesh()
    )

    navigation = build_navigation_graph(
        realization.assembly,
        AGENT_PROFILES["pedestrian"],
    )

    accessibility = analyze_navigation(
        navigation,
        expansion.root,
    )

    if [c["genus"] for c in components] != [0, 0]:
        raise RuntimeError(
            "Unexpected consolidated boundary topology"
        )

    if accessibility["accessibility_ratio"] != 1.0:
        raise RuntimeError(
            "Generated architecture is not fully accessible"
        )

    pipeline = {
        "rooms": len(realization.assembly.rooms),
        "corridors": len(realization.assembly.corridors),
        "consolidated": consolidated.manifest(),
        "boundary_components": components,
        "navigation": accessibility,
        "total_seconds": perf_counter() - t0,
    }

    (output / "pipeline.json").write_text(
        json.dumps(pipeline, indent=2) + "\n"
    )

    print(
        f"  rooms={pipeline['rooms']} "
        f"corridors={pipeline['corridors']} "
        f"genera={[c['genus'] for c in components]} "
        f"accessible={accessibility['reachable_count']} "
        f"time={pipeline['total_seconds']:.6f}s",
        flush=True,
    )

    elapsed = perf_counter() - started

    (output / "catalogue.json").write_text(
        json.dumps({
            "grammars": reports,
            "pipeline": pipeline,
            "total_seconds": elapsed,
        }, indent=2) + "\n"
    )

    print(f"Total: {elapsed:.6f}s", flush=True)


if __name__ == "__main__":
    main()
