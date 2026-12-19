"""Command-line interface for curated corpus compilation."""

import argparse
import json

from pathlib import Path

from .index import read_corpus
from .allocation import AllocationPolicy
from .compiler import compile_corpus
from .realization import realize_corpus


def main():
    parser = argparse.ArgumentParser(
        description="Compile curated intellectual corpora"
    )

    parser.add_argument("index")
    parser.add_argument(
        "--namespace", default="corpus"
    )
    parser.add_argument(
        "--documents-per-room",
        type=int,
        default=200,
    )
    parser.add_argument(
        "--documents-per-shelf",
        type=int,
        default=20,
    )
    parser.add_argument(
        "--output",
        default="manifests/corpus/compiled.json",
    )
    parser.add_argument(
        "--allow-unresolved",
        action="store_true",
    )
    parser.add_argument(
        "--realize",
        action="store_true",
    )

    parser.add_argument("--semantic-order", action="store_true")
    args = parser.parse_args()

    index = read_corpus(
        args.index,
        strict_references=not args.allow_unresolved,
    )

    policy = AllocationPolicy(
        documents_per_room=args.documents_per_room,
        documents_per_shelf=args.documents_per_shelf,
    )

    compiled = compile_corpus(
        index,
        namespace=args.namespace,
        semantic_order=args.semantic_order,
        policy=policy,
    )

    print(
        json.dumps(compiled.prediction, indent=2),
        flush=True,
    )

    if args.realize:
        from morphogenesis.spatial.admissibility import (
            AGENT_PROFILES,
        )

        result = realize_corpus(
            compiled,
            agent=AGENT_PROFILES["pedestrian"],
        ).manifest()
    else:
        result = compiled.manifest()

    result["corpus_diagnostics"] = {
        "unresolved_references": [
            list(pair)
            for pair in index.unresolved_references
        ],
    }

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    output.write_text(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False,
        ) + "\n",
        encoding="utf-8",
    )

    print(f"Written: {output}")


if __name__ == "__main__":
    main()
