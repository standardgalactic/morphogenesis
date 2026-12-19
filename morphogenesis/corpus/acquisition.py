"""Explicit, bounded acquisition of local document metadata."""

import hashlib
import json
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

from .extraction import markdown_metadata, latex_metadata, compact
from .index import CorpusIndex
from .records import CorpusRecord, CorpusError


FIELDS = {
    "path", "key", "title", "collection", "kind", "source",
    "abstract", "categories", "tags", "references",
}

FORMATS = {".md", ".tex", ".pdf"}


def read_limited(path, limit):
    if limit < 0 or path.stat().st_size > limit:
        raise CorpusError(f"Input byte budget exceeded: {path.name}")

    with path.open("rb") as stream:
        raw = stream.read(limit + 1)

    if len(raw) > limit:
        raise CorpusError(f"Input byte budget exceeded: {path.name}")

    return raw


def load_selection(path):
    path = Path(path)

    if not path.is_file():
        raise CorpusError("Selection must be a regular JSON file")

    rows = json.loads(
        read_limited(path, 256 * 1024).decode("utf-8-sig")
    )

    if not isinstance(rows, list):
        raise CorpusError("Selection must be a JSON list")

    return rows


def selected_path(root, value):
    if not isinstance(value, str) or "\\" in value:
        raise CorpusError("Expected relative POSIX source path")

    parts = value.split("/")

    if any(p in ("", ".", "..", ".git") for p in parts):
        raise CorpusError("Absolute or inadmissible source path")

    relative = PurePosixPath(value)
    path = (root / relative).resolve(strict=True)

    if (not path.is_relative_to(root) or not path.is_file()
        or ".git" in path.relative_to(root).parts):
        raise CorpusError("Source must be a regular file inside the selected root")

    if relative.suffix.lower() not in FORMATS:
        raise CorpusError(f"Unsupported source type: {relative.suffix}")

    return relative, path


def acquire(
    root,
    selection,
    max_records=50,
    max_file_bytes=1024*1024,
    max_total_bytes=8*1024*1024,
):
    if any(type(v) is not int for v in (
        max_records, max_file_bytes, max_total_bytes
    )):
        raise CorpusError("Acquisition budgets must be integers")

    if not (
        1 <= max_records <= 200
        and 1 <= max_file_bytes <= 4*1024*1024
        and 1 <= max_total_bytes <= 16*1024*1024
    ):
        raise CorpusError("Invalid acquisition budget")

    if not isinstance(selection, list) or len(selection) > max_records:
        raise CorpusError("Acquisition record budget exceeded")

    root = Path(root).expanduser().resolve(strict=True)

    if not root.is_dir():
        raise CorpusError("Acquisition root must be a directory")

    records = []
    entries = []
    seen = set()
    total = 0

    for row in selection:
        if not isinstance(row, dict) or set(row) - FIELDS:
            raise CorpusError("Unknown or invalid selection fields")

        if not {"path", "collection"}.issubset(row):
            raise CorpusError("Selection requires path and collection")

        relative, path = selected_path(root, row["path"])

        if path in seen:
            raise CorpusError("Duplicate selected source")

        seen.add(path)

        ext = relative.suffix.lower()
        extracted = {}
        digest = None
        size = 0

        if ext != ".pdf":
            raw = read_limited(
                path, min(max_file_bytes, max_total_bytes - total)
            )

            total += len(raw)
            size = len(raw)
            digest = hashlib.sha256(raw).hexdigest()

            text = raw.decode("utf-8-sig")

            extracted = (
                markdown_metadata(text) if ext == ".md"
                else latex_metadata(text)
            )

        # Source URLs must be deliberately supplied; never inferred.
        source = row.get("source", "")

        if not isinstance(source, str):
            raise CorpusError("Source must be textual")

        if source:
            parsed = urlsplit(source)

            if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or any(c.isspace() for c in source)):
                raise CorpusError("Source URL must use HTTP(S)")

        title_origin = (
            "selection" if "title" in row
            else "extracted" if extracted.get("title")
            else "filename"
        )

        abstract_origin = (
            "selection" if "abstract" in row
            else "extracted" if extracted.get("abstract")
            else "absent"
        )

        record = CorpusRecord(
            key=row.get("key", relative.as_posix()),
            title=row.get(
                "title", extracted.get("title") or relative.stem
            ),
            collection=row["collection"],
            kind=row.get("kind", "document"),
            source=source,
            abstract=row.get("abstract", extracted.get("abstract", "")),
            tags=row.get("tags", extracted.get("tags", ())),
            categories=row.get("categories", extracted.get("categories", ())),
            references=row.get("references", ()),
        )

        records.append(record)

        entries.append({
            "key": record.key,
            "path": relative.as_posix(),
            "format": ext,
            "title_origin": title_origin,
            "abstract_origin": abstract_origin,
            "has_abstract": bool(compact(record.abstract)),
            "has_source": bool(record.source),
            "text_bytes_read": size,
            "sha256": digest,
        })

    index = CorpusIndex(records, max_records=max_records)

    return index, {
        "records": len(records),
        "text_bytes_read": total,
        "summaries": sum(bool(compact(r.abstract)) for r in records),
        "sources": sum(bool(r.source) for r in records),
        "fallback_titles": sum(e["title_origin"] == "filename" for e in entries),
        "entries": sorted(entries, key=lambda e: e["key"]),
    }
