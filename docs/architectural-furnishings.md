# Architectural Furnishings

## Purpose

Architectural furnishings introduce functional and
semantic contents into generated spatial environments.

Rooms are treated as occupied spatial domains rather
than empty geometric containers.

## Furnishing primitives

The initial catalogue includes bookshelves, display
panels, pedestals, cabinets, tables, directory boards,
exhibit stands, and partitions.

Each furnishing records its dimensions, position,
semantic kind, identifier, and content reference.

Furnishings are initially represented by rectangular
occupied-volume proxies.

## Placement admissibility

A furnishing must remain within its room.

Positive-volume intersections between furnishings
are prohibited.

Protected portal regions must remain unobstructed.

Invalid placements do not modify the furnished room.

## Automatic placement

Candidate positions are generated deterministically
within the room interior.

Perimeter positions are prioritized.

The first admissible candidate is selected.

Candidate counts are checked before materialization.

## Configuration space

Agent-relative free space is computed by shrinking
the room boundary and expanding furnishing obstacles.

The effective clearance radius is:

    rho = agent.radius + agent.margin

A square clearance envelope provides a conservative
approximation of circular-agent clearance.

Elevated objects above the required agent height
do not obstruct the floor-level configuration space.

## Coordinate decomposition

Obstacle boundaries define nonuniform rectangular
configuration-space cells.

Free cells are connected through shared edges.

Zero-width passages and corner-only connections
are not considered traversable.

Connected components and their areas are measured.

## Geometric conservation

Furnishing volume is calculated analytically and
compared with the signed volume of the extracted
material boundary.

## Computational bounds

Default limits:

- 128 furnishings per room.
- 4096 candidate positions per placement.
- 20000 interior configuration-space cells.
- 50000 furnishing mesh cells.

The experimental catalogue has a five-second
execution limit.

## Limitations

Placement is greedy rather than globally optimized.

Furnishing orientations are axis-aligned.

Furnishing geometry consists of occupied-volume
proxies rather than detailed construction models.

Portal protection is conservative and independent
of furnishing elevation.

Configuration-space analysis assumes upright
translation without articulated motion.

Interior connectivity is not yet propagated into
the assembly-level navigation graph.

Arbitrary solid contacts may produce nonmanifold
furnishing boundaries.

## Subsequent development

Semantic manifests will associate furnishings
and architectural entities with persistent
document and collection identifiers.

Corpus integration will derive spatial contents
from curated intellectual organizations.
