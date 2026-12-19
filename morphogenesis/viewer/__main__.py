"""Export a curated corpus as a browser-explorable scene."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.wings import wing_policy
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.spatial.admissibility import AGENT_PROFILES

from .scene import build_scene
from .discovery import build_discovery


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("index")
    parser.add_argument("--namespace", default="corpus")
    parser.add_argument("--output", default="viewer/scene.js")
    parser.add_argument("--proxy", action="store_true")
    parser.add_argument("--semantic-order", action="store_true")
    parser.add_argument(
        "--lexical-order", action="store_true",
        help="Supplement semantic cartography with title and abstract affinities",
    )
    parser.add_argument(
        "--discover", action="store_true",
        help="Include related-document discovery without changing room ordering",
    )
    parser.add_argument(
        "--semantic-connections", action="store_true",
        help="Attempt bounded physical shortcuts between related rooms",
    )
    parser.add_argument("--max-shortcuts", type=int, choices=range(0, 4), default=2)
    parser.add_argument("--layout", choices=("tree", "wings"), default="tree")
    parser.add_argument("--room-capacity", type=int, default=None)
    parser.add_argument("--shelf-capacity", type=int, default=None)
    args = parser.parse_args()

    if args.layout == "tree" and (args.room_capacity is not None or args.shelf_capacity is not None):
        parser.error("Capacity options require --layout wings")
    policy = None
    if args.layout == "wings":
        try:
            policy = wing_policy(
                12 if args.room_capacity is None else args.room_capacity,
                6 if args.shelf_capacity is None else args.shelf_capacity,
            )
        except ValueError as error:
            parser.error(str(error))

    start = perf_counter()

    print("Compiling corpus...", flush=True)

    index = read_corpus(args.index)
    compiled = compile_corpus(
        index,
        namespace=args.namespace,
        layout=args.layout,
        policy=policy,
        semantic_order=args.semantic_order,
        lexical_order=args.lexical_order or args.semantic_connections,
    )

    if compiled.cartography is not None and (args.lexical_order or args.semantic_connections):
        report = compiled.cartography
        print(json.dumps({
            "metric": report["metric"],
            "before_mean_hops": report["before_mean_hops"],
            "after_mean_hops": report["after_mean_hops"],
            "accepted_swaps": report["accepted_swaps"],
        }, indent=2), flush=True)

    if compiled.wing_plan is not None:
        print(json.dumps({
            "layout": "wings",
            "rooms": compiled.prediction["rooms"],
            "galleries": compiled.prediction["galleries"],
            "reading_rooms": compiled.prediction["collection_rooms"],
            "shelves": compiled.prediction["shelves"],
            "collection_order": compiled.wing_plan["collection_order"],
        }, indent=2), flush=True)

    discovery = None
    if args.discover or args.lexical_order or args.semantic_connections:
        print("Indexing related documents...", flush=True)
        discovery = build_discovery(index, compiled)
        print(
            f"  inferred={discovery['inferred_pairs']} "
            f"references={discovery['explicit_reference_edges']} "
            f"links={discovery['displayed_links']}",
            flush=True,
        )

    print("Realizing architecture...", flush=True)

    realized = realize_corpus(
        compiled,
        agent=AGENT_PROFILES["pedestrian"],
        semantic_connections=args.semantic_connections,
        max_shortcuts=args.max_shortcuts,
    )
    if realized.connectivity is not None:
        print(json.dumps(realized.connectivity, indent=2), flush=True)

    print("Consolidating interactive scene...", flush=True)

    scene = build_scene(
        realized, detailed=not args.proxy, discovery=discovery,
    )

    payload = (
        "globalThis.MORPHOGENESIS_SCENE = "
        + json.dumps(scene, allow_nan=False, separators=(",", ":"))
        + ";\n"
    )

    if len(payload.encode("utf-8")) > 16 * 1024 * 1024:
        raise ValueError("Scene exceeds serialization budget")

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    temporary = output.with_suffix(".tmp")
    temporary.write_text(payload, encoding="utf-8")
    temporary.replace(output)

    print(json.dumps(scene["statistics"], indent=2))
    print(f"Bytes: {output.stat().st_size}")
    print(f"Elapsed: {perf_counter() - start:.6f}s")
    print(f"Written: {output}")


if __name__ == "__main__":
    main()
