"""Command-line acquisition of a deliberately selected local corpus."""

import argparse
import json
import tempfile
from pathlib import Path
from time import perf_counter

from .acquisition import acquire, load_selection
from .records import CorpusError


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(value, ensure_ascii=False, indent=2) + "\n"

    if len(payload.encode("utf-8")) > 16*1024*1024:
        raise CorpusError("Output byte budget exceeded")

    temporary = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8",
            dir=path.parent, suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(payload)

        temporary.replace(path)
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def main():
    parser = argparse.ArgumentParser(
        description="Acquire metadata from explicitly selected local files"
    )

    parser.add_argument("--root", required=True)
    parser.add_argument("--selection", required=True)
    parser.add_argument("--output", default="manifests/corpus/acquired.json")
    parser.add_argument("--report", default="manifests/corpus/acquisition-report.json")
    parser.add_argument("--max-records", type=int, default=50)
    parser.add_argument("--max-file-bytes", type=int, default=1024*1024)
    parser.add_argument("--max-total-bytes", type=int, default=8*1024*1024)

    args = parser.parse_args()

    start = perf_counter()
    print("Reading explicit selection...", flush=True)

    try:
        selection = load_selection(args.selection)

        print(f"Acquiring {len(selection)} records...", flush=True)

        index, report = acquire(
            args.root, selection,
            max_records=args.max_records,
            max_file_bytes=args.max_file_bytes,
            max_total_bytes=args.max_total_bytes,
        )

        root = Path(args.root).expanduser().resolve()
        output = Path(args.output).expanduser().resolve()
        diagnostics = Path(args.report).expanduser().resolve()

        inputs = {
            (root / entry["path"]).resolve()
            for entry in report["entries"]
        }

        inputs.add(Path(args.selection).expanduser().resolve())

        if output == diagnostics or {output, diagnostics} & inputs:
            raise CorpusError("Output would overwrite an input")

        write_json(output, [r.manifest() for r in index.records])
        write_json(diagnostics, report)

    except (CorpusError, OSError, ValueError) as exc:
        parser.exit(1, f"Acquisition rejected: {exc}\n")

    print(json.dumps(
        {k: v for k,v in report.items() if k != "entries"},
        indent=2,
    ))

    print(f"Written: {output}")
    print(f"Diagnostics: {diagnostics}")
    print(f"Elapsed: {perf_counter()-start:.6f}s")


if __name__ == "__main__":
    main()
