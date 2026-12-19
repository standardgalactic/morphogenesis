"use strict";

const assert = require("node:assert/strict");

require("../viewer/collision.js");
require("../viewer/scene.js");

const collision = globalThis.MorphCollision;
const scene = globalThis.MORPHOGENESIS_SCENE;

const spawn = scene.spawn.position;

assert(collision.canSweep(scene.collision, spawn, spawn));

assert(!collision.canSweep(
    scene.collision,
    spawn,
    [10000, 10000]
));

for (const edge of scene.navigation.edges) {
    const a = scene.navigation.nodes[edge.source].position;
    const b = scene.navigation.nodes[edge.destination].position;

    const corridor = scene.corridors.find(c => c.name === edge.corridor);
    const path = [a, ...(corridor?.path || []), b];
    for (let i=1; i<path.length; i++) {
        assert(
            collision.canSweep(scene.collision, path[i-1], path[i]),
            `Blocked centerline: ${edge.source} -> ${edge.destination}, segment ${i}`
        );
    }
}

for (const b of scene.collision.obstacles) {
    const center = [
        (b[0] + b[2]) / 2,
        (b[1] + b[3]) / 2
    ];

    assert(!collision.canSweep(scene.collision, center, center));
}

assert(collision.covered(
    [0, 0, 2, 1],
    [[0, 0, 1, 1], [1, 0, 2, 1]]
));

assert(!collision.covered(
    [0, 0, 2, 1],
    [[0, 0, 0.9, 1], [1.1, 0, 2, 1]]
));

console.log("All viewer collision tests passed.");
