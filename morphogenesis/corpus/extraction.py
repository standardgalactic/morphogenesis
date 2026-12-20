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



# Title pages often contain typesetting instructions rather than words.
# Keep this separate from abstract extraction, where mathematical TeX may
# carry information that should not be removed.
_TITLE_DISCARD = {
    "vspace": 1, "hspace": 1, "rule": 2, "color": 1,
    "fontsize": 2, "setlength": 2, "addtolength": 2,
}
_TITLE_WRAPPERS = {
    "textbf", "textit", "emph", "textsc", "textrm", "texttt",
    "textsf", "textnormal", "mbox", "underline", "MakeUppercase",
    "MakeLowercase",
}
_TITLE_DECLARATIONS = {
    "tiny", "scriptsize", "footnotesize", "small", "normalsize",
    "large", "Large", "LARGE", "huge", "Huge", "bfseries",
    "itshape", "scshape", "rmfamily", "sffamily", "ttfamily",
    "normalfont", "selectfont", "centering", "raggedright",
    "raggedleft", "noindent", "protect",
}
_TITLE_BREAKS = {"newline", "linebreak", "par", "quad", "qquad",
                 "enspace", "hfill", "vfill", "medskip", "bigskip", "smallskip"}
_LENGTH_BRACKET = re.compile(
    r"\[\s*[+-]?(?:\d+(?:\.\d*)?|\.\d+)\s*"
    r"(?:pt|pc|in|bp|cm|mm|dd|cc|sp|em|ex)\s*\]"
)


def plain_tex_title(text):
    """Remove common decorative title-page TeX without executing macros.

    Unknown commands and their immediately following braced arguments are
    retained, rather than silently deleting possible mathematical content.
    """
    def skip_space(i):
        while i < len(text) and text[i].isspace():
            i += 1
        return i

    def group(i):
        i = skip_space(i)
        if i >= len(text) or text[i] != "{":
            return None, i
        value = balanced_group(text, i)
        end = i + len(value) + 2
        if end > len(text) or text[end - 1] != "}":
            return None, i
        return value, end

    def optional(i):
        j = skip_space(i)
        if j < len(text) and text[j] == "[":
            end = text.find("]", j + 1)
            if end >= 0:
                return end + 1
        return i

    out = []
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "\\":
            match = re.match(r"\\([A-Za-z]+\*?|.)", text[i:], re.S)
            if not match:
                out.append(ch)
                i += 1
                continue
            name = match.group(1)
            end = i + len(match.group(0))
            base = name.rstrip("*")
            if name == "\\":
                i = optional(end)
                out.append(" ")
                continue
            if name in ("&", "%", "_", "#", "$", "{", "}"):
                out.append(name)
                i = end
                continue
            if name in (" ", ",", ";", ":", "!", "-"):
                out.append(" ")
                i = end
                continue
            if base in _TITLE_DISCARD or base in ("textcolor", "texorpdfstring"):
                j = optional(end)
                args = []
                count = _TITLE_DISCARD.get(base, 2)
                for _ in range(count):
                    value, new = group(j)
                    if value is None:
                        break
                    args.append(value)
                    j = new
                if len(args) == count:
                    if base in ("textcolor", "texorpdfstring"):
                        # Process the retained argument in the same scanner,
                        # without recursively expanding unknown macros.
                        text = text[:i] + args[-1] + text[j:]
                        continue
                    i = j
                    out.append(" ")
                    continue
            if base in _TITLE_WRAPPERS or base in _TITLE_DECLARATIONS or base in _TITLE_BREAKS:
                i = optional(end) if base in _TITLE_BREAKS else end
                if base not in _TITLE_WRAPPERS:
                    out.append(" ")
                continue
            # Unknown TeX command: preserve any immediately following groups.
            j = end
            while True:
                value, new = group(j)
                if value is None:
                    break
                j = new
            out.append(text[i:j])
            i = j
            continue
        length = _LENGTH_BRACKET.match(text, i)
        if length:
            i = length.end()
            out.append(" ")
            continue
        if ch in "{}":
            i += 1
            continue
        out.append(" " if ch == "~" else ch)
        i += 1
    return compact("".join(out))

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
            result["title"] = plain_tex_title(title)

    abstract = re.search(
        r"\\begin\s*\{abstract\}(.*?)\\end\s*\{abstract\}",
        text,
        re.S,
    )

    if abstract:
        result["abstract"] = plain_tex(abstract.group(1))

    return result
