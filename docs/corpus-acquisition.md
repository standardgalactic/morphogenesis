# Corpus Acquisition

Acquisition is the controlled passage from selected source documents to
the existing validated corpus format. It does not traverse repositories,
retrieve remote resources, execute TeX, infer references, or import
document bodies into the interactive scene.

## Selection

Supply a JSON array containing one object per intended book. Every object
requires a relative POSIX `path` and a `collection`. Optional fields are
`key`, `title`, `kind`, `source`, `abstract`, `categories`, `tags`, and
`references`. References are explicit keys referring to other selected
records, not automatically extracted citations. Explicit metadata takes
precedence over extracted metadata. A persistent explicit key preserves
the document identity if the source file moves; otherwise its relative
path is its key.

Markdown recognizes a restricted YAML-like header, the first level-one
heading, and Abstract or Summary sections. LaTeX recognizes simple title
commands and abstract environments, with limited removal of inline
formatting. Neither is a complete parser or macro processor. PDF entries
are reference-only: the file must exist, but no bytes are read from it.
Provide a title and abstract explicitly when necessary. A missing title
falls back to the filename stem, and an absent abstract stays empty.

The optional source field is an explicit HTTP(S) URL. No URL is fetched
or verified. Prefer one record per work, selecting TeX or Markdown as
the metadata source and supplying the PDF publication URL separately
when known.

## Run

```sh
time timeout -k 1s 5s python3 -m morphogenesis.corpus.acquire \
    --root examples/acquisition \
    --selection examples/acquisition/selection.json
```

The default limit is 50 records, 1 MiB per text source and 8 MiB total
text input. The respective hard ceilings are 200, 4 MiB and 16 MiB.
Selection JSON is limited to 256 KiB. Resolved sources must be regular files
inside the chosen root, outside .git directories; duplicates and
unresolved references are rejected. Each output is written atomically
after validation, though the two output writes are not a transaction.

Review `manifests/corpus/acquired.json` and
`manifests/corpus/acquisition-report.json` before running:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    manifests/corpus/acquired.json --namespace acquisition --semantic-order
```

The report gives extraction provenance, relative source paths,
text-byte counts and SHA-256 hashes for the text sources, not PDFs.
Real selections, extracted metadata, and scenes may contain unpublished
material; keep these local and review them before sharing. Only the
synthetic fixture and its baseline are intended to be committed.
The viewer has separate geometric limits: start with a few collections
and a small selection, expanding only after verification.

## Regression checks

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests \
    -p 'test_acquisition.py' -v
time timeout -k 1s 5s python3 experiments/corpus/acquisition_catalogue.py
```

The benchmark creates temporary synthetic text files and measures only
metadata acquisition, not the realization of hundreds of rooms.
