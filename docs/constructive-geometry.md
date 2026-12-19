# Constructive Spatial Geometry

Author: Flyxion

Constructive geometry generates spatial configurations
through composable operations on geometric primitives.

## Operators

The initial operator library contains:

    Translation
    Rotation
    Scaling
    Affine transformation
    Mesh concatenation
    Spatial repetition
    Profile extrusion
    Surface revolution

## Architectural primitives

The initial architectural catalogue contains:

    Rectangular blocks
    Profiled columns
    Hemispherical domes
    Staircases
    Colonnades

## Composition

Mesh concatenation preserves independent components.

It is not equivalent to Boolean union, vertex welding,
or intersection resolution.

## Computational observability

Experimental asset generation reports progress,
elapsed runtime, estimated remaining runtime,
and individual asset statistics.

Development commands use bounded execution times.

## Limitations

Concave polygonal caps require improved triangulation
before differential measurements can be trusted.

The revolution operator currently requires strictly
increasing meridional heights.

The dome primitive is solid rather than hollow.

Geometric embeddedness and collision detection
remain separate validation problems.
