# Declarative Spatial Graphs

Author: Flyxion

Spatial graphs describe architectural organization
independently of geometric realization.

## Representation

Nodes represent spatial entities.

Edges represent relationships between entities.

Nodes may possess architectural dimensions,
semantic categories and content references.

Edges may possess corridor dimensions and
relationship classifications.

## Graph analysis

The analysis subsystem determines connectivity,
connected components, vertex degrees, terminal
vertices, junctions and cycle rank.

Breadth-first traversal establishes hierarchical
depth relative to a selected root.

Shortest paths currently minimize edge count.

## Construction planning

Connected acyclic graphs can be converted into
ordered construction plans.

Every construction step introduces a previously
unconstructed entity through a connection to an
existing entity.

Construction plans constitute an intermediate
representation between declarative organization
and geometric realization.

## Serialization

Graph specifications and construction plans can
be preserved as independent JSON representations.

## Limitations

Graphs are simple and undirected.

Parallel edges and self-connections are unsupported.

Cyclic graphs can be represented and analyzed,
but cannot yet be converted into construction plans.

Graph validity does not establish geometric
realizability or physical navigability.

Content references are uninterpreted metadata.

Automatic geometric realization is implemented
in a subsequent development stage.
