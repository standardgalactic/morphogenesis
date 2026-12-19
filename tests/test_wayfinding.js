"use strict";

const assert = require("node:assert/strict");

require("../viewer/wayfinding.js");
require("../viewer/scene.js");

const scene = globalThis.MORPHOGENESIS_SCENE;
const w = globalThis.MorphWayfinding;

for (const doc of scene.documents) {
    const path = w.route(scene.navigation, "entrance", doc.room);

    assert(path);
    assert.equal(path.at(-1), doc.room);

    const initial = w.target(scene, doc, "entrance", "entrance");

    const portal = scene.wayfinding.portals.find(p =>
        p.room === "entrance" && p.destination === path[1]);

    assert.deepEqual(initial.position, portal.position);

    const final = w.target(scene, doc, doc.room, doc.room);

    const book = scene.books.find(
        b => b.identifier === doc.identifier
    );

    assert.deepEqual(
        final.position,
        [0,1,2].map(i => (book.bounds[i] + book.bounds[i+3]) / 2)
    );

    const edge = scene.navigation.edges.find(e =>
        [e.source, e.destination].includes("entrance") &&
        [e.source, e.destination].includes(path[1]));

    const corridor = w.target(
        scene, doc, null, "entrance", edge.corridor
    );

    const destinationPortal = scene.wayfinding.portals.find(p =>
        p.room === path[1] && p.destination === "entrance");

    assert.deepEqual(
        corridor.position,
        destinationPortal.position
    );

    const returning = w.target(
        scene, doc, null, doc.room, edge.corridor
    );

    assert.deepEqual(
        returning.position,
        destinationPortal.position
    );
}

const north = {position: [0, 5, 1], label: "North"};
const east = {position: [5, 0, 1], label: "East"};

assert.match(w.guidance(north, 0, 0, 0), /^Ahead/);
assert.match(w.guidance(east, 0, 0, 0), /^Turn right 90/);
assert.match(w.guidance(east, 0, 0, Math.PI), /^Turn left 90/);

console.log("All wayfinding tests passed.");
