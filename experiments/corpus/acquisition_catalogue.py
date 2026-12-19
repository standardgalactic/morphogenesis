"""Measure bounded acquisition on synthetic local files."""
import sys
import tempfile
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from morphogenesis.corpus.acquisition import acquire


def main():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        for n in (10, 50, 200):
            print(f"Acquiring {n} synthetic records...", flush=True)
            rows = []
            for i in range(n):
                path = f"document-{i:04d}.md"
                (root / path).write_text(
                    f"# Document {i}\n\n## Abstract\n"
                    f"A synthetic metadata extraction example.\n",
                    encoding="utf-8",
                )
                rows.append({"path": path, "collection": f"Topic {i % 5}"})
            start = perf_counter()
            index, report = acquire(root, rows, max_records=n)
            print(
                f"  records={len(index.records)} "
                f"summaries={report['summaries']} "
                f"bytes={report['text_bytes_read']} "
                f"time={perf_counter()-start:.6f}s", flush=True
            )


if __name__ == "__main__":
    main()
