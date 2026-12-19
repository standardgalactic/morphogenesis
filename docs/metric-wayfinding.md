# Metric Wayfinding

Cyclic semantic connectivity introduces alternative routes. A path with
fewer passages is not necessarily the shortest estimated walk.

The navigation selector now offers two objectives. Shortest estimated
walk minimizes the sum of the existing navigation edge distances;
fewest room transitions minimizes the number of graph edges. Ties use
the other objective and a deterministic identifier order. Path planning
uses Dijkstra's algorithm over the admissible undirected navigation
graph. Plans are cached for the immutable scene, with a bounded cache.

The same objective drives the directory route and the portal, bend,
shelf and book guidance. The default is shortest estimated walk.
Displayed distances use room-center-to-room-center edge measurements,
including physical corridor lengths; they are estimates, not an
obstacle-aware exact path from the occupant's current position to the
book. In a corridor, the plan is based on the most recently visited
room. The existing directional cue reports local waypoint distance.

Portals created by semantic connectivity are marked at both ends with
gold-bordered signs bearing the destination and Semantic Connection.
The route summary also reports how many such passages the route uses.
These labels describe the origin of the connection, not a guarantee of
a shorter physical distance.

Regenerate a connected scene to obtain the semantic sign metadata:

```sh
time timeout -k 1s 5s python3 -m morphogenesis.viewer \
    manifests/corpus/expanded.json --namespace flyxion --semantic-connections
```

Older scenes still work, including scenes with no semantic links.

```sh
time timeout -k 1s 5s node tests/test_metric_wayfinding.js
time timeout -k 1s 5s node tests/test_discovery.js
time timeout -k 1s 5s python3 -m unittest discover -s tests \
    -p 'test_metric_wayfinding.py' -v
```
