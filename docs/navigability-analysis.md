# Navigability Analysis

## Purpose

Navigability analysis distinguishes architectural
connectivity from agent-relative traversability.

An existing geometric connection is admissible only
when its dimensions satisfy the occupant's constraints.

## Agent profiles

An agent profile specifies:

- Horizontal clearance radius.
- Required vertical clearance.
- Maximum step height.
- Additional clearance margin.

The profiles are computational models and do not
constitute certified accessibility assessments.

## Admissibility

Portal and corridor widths must accommodate the
agent's diameter and horizontal clearance margins.

Vertical openings must accommodate the agent's
height and vertical clearance margin.

Portal sills and endpoint elevation differences
must not exceed the agent's step allowance.

Rejected connections retain explanatory records.

## Navigation graph

A navigation graph is derived from an existing
architectural assembly.

All rooms remain represented.

Only admissible connections become traversable edges.

Connections are weighted by estimated travel distance
between room centers through their associated portals.

## Weighted paths

Dijkstra's algorithm identifies minimum-cost paths
through admissible connections.

Path reports include distance, room sequence,
minimum width, minimum height, and maximum step.

Alternative routes are found by excluding individual
connections along the primary room sequence.

## Structural analysis

Connected components characterize accessible regions.

Articulation points identify rooms whose removal
increases the number of connected components.

Bridges identify connections whose removal
increases the number of connected components.

Independent cycle rank is:

    beta_1 = E - V + C

Accessibility ratio is the number of reachable rooms
divided by the total number of architectural rooms.

## Computational bounds

Default limits:

- 512 rooms.
- 2048 connections.
- 4096 path expansions per search.
- 128 alternative-route checks.
- 1024 structural removal checks.

The experimental catalogue has a five-second
execution limit.

## Limitations

The implementation assumes unobstructed room interiors.

Agent geometry is represented through clearance
dimensions rather than articulated body geometry.

Turning radius, dynamic obstacles, furniture,
stairs, slopes, and continuous collision-free
motion are not yet modeled.

Travel distances are graph-based estimates.

Alternative paths distinguish room sequences,
not parallel geometric connections between
the same pair of rooms.

Structural vulnerability analysis uses bounded
removal tests rather than a linear-time algorithm.

Routed corridor integration remains future work.

## Subsequent development

Recursive spatial grammars will generate larger
architectural organizations whose accessibility
and circulation properties can be evaluated
using these navigation primitives.
