"""Small, non-executing metadata extractors for curated source files."""

import csv
import json
import re


def compact(text):
    return " ".join(text.split())


def scalar(value):
    value = value.strip()

    if value.startswith('"') and value.endswith('"'):
        try:
            decoded = json.loads(value)
            if isinstance(decoded, str):
                return decoded
        except ValueError:
            pass

    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'")

    return value


def terms(value):
    if value.startswith("[") and value.endswith("]"):
        return [
            scalar(v) for v in next(csv.reader([value[1:-1]]))
            if v.strip()
        ]

    return [scalar(v) for v in value.split(";") if v.strip()]


def frontmatter(lines):
    """Recognize a restricted subset of YAML-like front matter."""
    if not lines or lines[0].strip() != "---":
        return {}, lines

    end = next(
        (i for i in range(1, len(lines)) if lines[i].strip() == "---"),
        None,
    )

    if end is None:
        return {}, lines

    fields = {}
    i = 1

    while i < end:
        match = re.match(r"^(title|abstract|tags|categories):\s*(.*)$", lines[i])

        if not match:
            i += 1
            continue

        key, value = match.groups()
        value = value.strip()
        i += 1

        if value in ("|", ">") or not value:
            block = []

            while i < end and (
                lines[i].startswith((" ", "\t")) or
                not lines[i].strip()
            ):
                block.append(lines[i].strip())
                i += 1

            if key in ("tags", "categories"):
                fields[key] = [
                    scalar(line[2:].strip())
                    for line in block
                    if line.startswith("- ")
                ]
            else:
                fields[key] = compact(" ".join(block))

        elif key in ("tags", "categories"):
            fields[key] = terms(value)
        else:
            fields[key] = scalar(value)

    return fields, lines[end+1:]


def markdown_metadata(text):
    metadata, lines = frontmatter(text.splitlines())
    inside_fence = None
    abstract_level = None
    summary = []
    headers = []

    for line in lines:
        fence = re.match(r"^\s*(`{3,}|~{3,})", line)

        if fence:
            marker = fence.group(1)

            if inside_fence is None:
                inside_fence = marker
            elif marker[0] == inside_fence[0] and len(marker) >= len(inside_fence):
                inside_fence = None

            continue

        if inside_fence is not None:
            continue

        heading = re.match(r"^\s*(#{1,6})\s+(.+?)\s*$", line)

        if heading:
            level = len(heading.group(1))
            label = heading.group(2).rstrip("#").strip()

            if level == 1:
                headers.append(label)

            if abstract_level is not None and level <= abstract_level:
                break

            if label.casefold() in ("abstract", "summary"):
                abstract_level = level
                continue

        if abstract_level is not None:
            summary.append(line)

    if not metadata.get("title") and headers:
        metadata["title"] = headers[0]

    if not metadata.get("abstract") and summary:
        metadata["abstract"] = compact(" ".join(summary))

    return metadata


def strip_tex_comments(text):
    lines = []

    for line in text.splitlines():
        for match in re.finditer("%", line):
            i = match.start()
            j = i - 1

            while j >= 0 and line[j] == "\\":
                j -= 1

            if (i - j - 1) % 2 == 0:
                line = line[:i]
                break

        lines.append(line)

    return "\n".join(lines)


def balanced_group(text, start):
    depth = 0
    i = start

    while i < len(text):
        char = text[i]

        if char == "\\":
            i += 2
            continue

        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1

            if depth == 0:
                return text[start+1:i]

        i += 1

    return ""


def plain_tex(text):
    for _ in range(3):
        text = re.sub(
            r"\\(?:textbf|textit|emph|textsc|textrm|texttt)\s*\{([^{}]*)\}",
            r"\1",
            text,
        )

    for escaped, literal in (
        (r"\&", "&"), (r"\%", "%"), (r"\_", "_"), (r"\#", "#"),
    ):
        text = text.replace(escaped, literal)

    return compact(text.replace(r"\\", " "))


def latex_metadata(text):
    text = strip_tex_comments(text)
    result = {}

    match = re.search(
        r"\\title\s*(?:\[[^\]\n]*\]\s*)?\{",
        text,
    )

    if match:
        title = balanced_group(text, match.end()-1)

        if title:
            result["title"] = plain_tex(title)

    abstract = re.search(
        r"\\begin\s*\{abstract\}(.*?)\\end\s*\{abstract\}",
        text,
        re.S,
    )

    if abstract:
        result["abstract"] = plain_tex(abstract.group(1))

    return result
