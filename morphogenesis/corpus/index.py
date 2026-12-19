"""Bounded JSON and TSV corpus importation."""

import csv
import io
import json

from pathlib import Path

from .records import CorpusRecord, CorpusError


class CorpusIndex:

    def __init__(
        self,
        records,
        max_records=10000,
        max_references=40000,
        strict_references=True,
    ):
        if (
            type(max_records) is not int
            or max_records < 1
            or type(max_references) is not int
            or max_references < 0
        ):
            raise CorpusError("Invalid corpus limits")

        self._records = {}
        reference_count = 0

        for record in records:
            if not isinstance(record, CorpusRecord):
                raise CorpusError("Invalid corpus record")

            if len(self._records) >= max_records:
                raise CorpusError(
                    "Corpus record budget exceeded"
                )

            if record.key in self._records:
                raise CorpusError(
                    f"Duplicate corpus key: {record.key}"
                )

            reference_count += len(record.references)

            if reference_count > max_references:
                raise CorpusError(
                    "Corpus reference budget exceeded"
                )

            self._records[record.key] = record

        self.unresolved_references = tuple(sorted(
            (record.key, target)
            for record in self._records.values()
            for target in record.references
            if target not in self._records
        ))

        if (
            strict_references
            and self.unresolved_references
        ):
            raise CorpusError(
                "Unresolved corpus references: "
                f"{self.unresolved_references[:5]}"
            )

    @property
    def records(self):
        return tuple(
            self._records[key]
            for key in sorted(self._records)
        )

    def get(self, key):
        return self._records[key]

    def collections(self):
        groups = {}

        for record in self.records:
            groups.setdefault(
                record.collection, []
            ).append(record)

        return {
            name: tuple(groups[name])
            for name in sorted(groups)
        }

    def manifest(self):
        return {
            "records": [
                record.manifest()
                for record in self.records
            ],
            "unresolved_references": [
                list(pair)
                for pair in self.unresolved_references
            ],
        }


def read_corpus(
    path,
    max_bytes=16 * 1024 * 1024,
    max_records=10000,
    max_references=40000,
    strict_references=True,
):
    if type(max_bytes) is not int or max_bytes < 1:
        raise CorpusError("Invalid file size budget")

    path = Path(path)

    if path.suffix.lower() not in (".json", ".tsv"):
        raise CorpusError(
            f"Unsupported corpus format: {path.suffix}"
        )

    with path.open("rb") as stream:
        raw = stream.read(max_bytes + 1)

    if len(raw) > max_bytes:
        raise CorpusError(
            "Corpus file size budget exceeded"
        )

    text = raw.decode("utf-8-sig")

    if path.suffix.lower() == ".json":
        rows = json.loads(text)

        if isinstance(rows, dict):
            rows = rows.get("records")

        if not isinstance(rows, list):
            raise CorpusError(
                "JSON corpus must contain a record list"
            )

        if len(rows) > max_records:
            raise CorpusError(
                "Corpus record budget exceeded"
            )

    else:
        rows = csv.DictReader(
            io.StringIO(text),
            delimiter="\t",
        )

        fields = rows.fieldnames or []

        if not {"key", "title", "collection"}.issubset(
            fields
        ):
            raise CorpusError(
                "Missing required TSV columns"
            )

        if len(fields) != len(set(fields)):
            raise CorpusError(
                "Duplicate TSV columns"
            )

    def convert():
        for row in rows:
            if not isinstance(row, dict):
                raise CorpusError(
                    "Corpus records must be objects"
                )

            if None in row or None in row.values():
                raise CorpusError(
                    "Malformed corpus record"
                )

            row = dict(row)

            if not row.get("kind"):
                row["kind"] = "document"

            try:
                yield CorpusRecord(**row)
            except (TypeError, ValueError) as error:
                raise CorpusError(
                    f"Invalid corpus record: {error}"
                ) from error

    return CorpusIndex(
        convert(),
        max_records=max_records,
        max_references=max_references,
        strict_references=strict_references,
    )
