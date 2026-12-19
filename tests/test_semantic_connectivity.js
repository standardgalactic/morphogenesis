"use strict";

const assert = require("node:assert/strict");
require("../viewer/collision.js");
require("../viewer/wayfinding.js");
require("../viewer/scene.js");

const scene = globalThis.MORPHOGENESIS_SCENE;
const {nextWaypoint, target, route} = globalThis.MorphWayfinding;
const {canSweep} = globalThis.MorphCollision;
const routed = scene.corridors.filter(c => c.path);

assert(routed.length > 0, "Generate the semantic connections fixture first.");

for (const corridor of routed) {
    const edge = scene.navigation.edges.find(e => e.corridor === corridor.name);
    assert(edge);
    assert.deepEqual(route(scene.navigation, edge.source, edge.destination),
                     [edge.source, edge.destination]);

    // Walk from room center through both doorways and around the bend.
    const path = [
        scene.navigation.nodes[edge.source].position.slice(0,2),
        ...corridor.path,
        scene.navigation.nodes[edge.destination].position.slice(0,2)
    ];
    for (let i=1; i<path.length; i++) {
        const a = path[i-1], b = path[i];
        const steps = Math.ceil(Math.hypot(b[0]-a[0], b[1]-a[1])/0.1);
        let previous = a;
        for (let j=1; j<=steps; j++) {
            const point = a.map((v,k) => v+(b[k]-v)*j/steps);
            assert(canSweep(scene.collision, previous, point),
                   `Blocked corridor ${corridor.name} segment ${i} step ${j}`);
            previous = point;
        }
    }

    if (corridor.path.length > 2) {
        for (const reverse of [false,true]) {
            const points = reverse ? [...corridor.path].reverse() : corridor.path;
            const source = reverse ? edge.destination : edge.source;
            const destination = reverse ? edge.source : edge.destination;
            const doc = scene.documents.find(d => d.room === destination);
            const location = points[0].map((v,i) => (v+points[1][i])/2);
            assert.deepEqual(nextWaypoint(points,location).point,points[1]);
            const cue = target(scene,doc,null,source,corridor.name,location);
            assert.deepEqual(cue.position.slice(0,2),points[1]);
            assert.match(cue.label,/Bend toward/);
            assert(nextWaypoint(points,points[1]).final);
        }
    }
}
console.log(`Verified ${routed.length} routed corridors, centerline movement and bend guidance.`);
