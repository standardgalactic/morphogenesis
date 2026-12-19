"""Deterministic geometric articulation of semantic bookshelves."""

from dataclasses import dataclass
from hashlib import sha256
from itertools import islice

from morphogenesis.geometry.solid_boundary import Box, extract_boundary


PALETTE = (
    (0.25, 0.43, 0.36),
    (0.60, 0.30, 0.25),
    (0.27, 0.38, 0.57),
    (0.59, 0.47, 0.24),
    (0.42, 0.29, 0.43),
    (0.28, 0.43, 0.46),
)


@dataclass(frozen=True)
class Part:
    name: str
    kind: str
    color: tuple
    vertices: tuple
    faces: tuple
    entity: str | None = None


@dataclass(frozen=True)
class BookInstance:
    entity: str
    tier: int
    bounds: Box


@dataclass(frozen=True)
class ArticulatedShelf:
    parts: tuple
    books: tuple
    facing: int


def part(name, kind, color, boxes, entity=None):
    boundary = extract_boundary(
        boxes, max_cells=4096, max_boxes=16
    )

    return Part(
        name, kind, color,
        tuple(boundary["vertices"]),
        tuple(boundary["faces"]),
        entity,
    )


def bookshelf_facing(item):
    return 1 if item.y <= 0 else -1


def articulate_bookshelf(item, identifiers=()):
    """Fit at most 64 individually identified volumes inside a shelf."""
    if item.kind != "bookshelf":
        raise ValueError("Expected bookshelf furnishing")

    identifiers = tuple(islice(identifiers, 65))

    if len(identifiers) > 64:
        raise ValueError("Bookshelf capacity exceeded (64 books)")

    if any(not isinstance(i, str) or not i for i in identifiers):
        raise ValueError("Book identifiers must be nonempty strings")

    if len(set(identifiers)) != len(identifiers):
        raise ValueError("Duplicate book identifier")

    identifiers = sorted(identifiers)

    b = item.bounds
    t = min(0.025, item.width * 0.04,
            item.depth * 0.10, item.height * 0.025)

    left, right = b.xmin + t, b.xmax - t
    step = (item.height - t) / 4

    # Shelves in the northern half face south, and vice versa.
    facing = bookshelf_facing(item)

    if facing == 1:
        back = Box(left, b.ymin, b.zmin,
                   right, b.ymin + t, b.zmax)
        front = b.ymax
    else:
        back = Box(left, b.ymax - t, b.zmin,
                   right, b.ymax, b.zmax)
        front = b.ymin

    frame = [
        Box(b.xmin, b.ymin, b.zmin,
            left, b.ymax, b.zmax),
        Box(right, b.ymin, b.zmin,
            b.xmax, b.ymax, b.zmax),
        back,
    ]

    for tier in range(5):
        z = b.zmin + tier * step
        frame.append(Box(left, b.ymin, z,
                         right, b.ymax, z + t))

    parts = [
        part("frame", "wood", (0.43, 0.27, 0.15), frame)
    ]

    books = []
    clear_height = step - t
    inner_width = right - left
    inner_depth = item.depth - t
    cover_clearance = min(0.012, inner_depth * 0.06)

    # Begin near eye level, then populate the other compartments.
    for group, tier in enumerate((2, 1, 3, 0)):
        row = identifiers[group * 16:(group + 1) * 16]

        if not row:
            continue

        hashes = [sha256(i.encode("utf-8")).digest() for i in row]
        slot = inner_width / len(row)
        gap = min(0.006, slot * 0.10)

        widths = [
            min(
                slot * 0.85,
                inner_width * (0.023 + 0.033 * h[0] / 255)
            )
            for h in hashes
        ]

        total = sum(widths) + gap * (len(row) - 1)
        x = left + (inner_width - total) / 2
        z = b.zmin + tier * step + t

        for identifier, h, width in zip(row, hashes, widths):
            height = clear_height * (0.58 + 0.30 * h[1] / 255)
            depth = inner_depth * (0.58 + 0.25 * h[2] / 255)

            near = front - facing * cover_clearance
            far = near - facing * depth
            y0, y1 = sorted((near, far))

            bounds = Box(x, y0, z, x + width, y1, z + height)

            c = min(0.0035, width * 0.12,
                    depth * 0.08, height * 0.05)
            spine = min(0.009, depth * 0.15)

            if facing == 1:
                spine_y0, spine_y1 = y1 - spine, y1
                page_y0, page_y1 = y0 + c, y1 - spine
            else:
                spine_y0, spine_y1 = y0, y0 + spine
                page_y0, page_y1 = y0 + spine, y1 - c

            jacket = [
                Box(x, y0, z, x + c, y1, z + height),
                Box(x + width - c, y0, z,
                    x + width, y1, z + height),
                Box(x, spine_y0, z,
                    x + width, spine_y1, z + height),
            ]

            pages = Box(
                x + c, page_y0, z + c,
                x + width - c, page_y1, z + height - c,
            )

            prefix = f"book_{len(books) + 1:03d}"
            color = PALETTE[h[3] % len(PALETTE)]

            parts.append(part(
                prefix + "_jacket", "book", color,
                jacket, identifier,
            ))
            parts.append(part(
                prefix + "_pages", "paper",
                (0.86, 0.81, 0.68), [pages], identifier,
            ))

            books.append(BookInstance(identifier, tier, bounds))
            x += width + gap

    return ArticulatedShelf(tuple(parts), tuple(books), facing)
