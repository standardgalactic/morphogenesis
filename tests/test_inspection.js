"use strict";

const assert = require("node:assert/strict");

require("../viewer/inspection.js");
require("../viewer/scene.js");

const scene = globalThis.MORPHOGENESIS_SCENE;
const {createPicker} = globalThis.MorphInspection;

const pick = createPicker(scene);

for (const book of scene.books) {
    const shelf = scene.wayfinding.signs.find(s =>
        s.kind === "shelf" &&
        s.room === book.room &&
        s.furnishing === book.furnishing
    );

    assert(shelf.context);

    const center = [0,1,2].map(i =>
        (book.bounds[i]+book.bounds[i+3])/2
    );

    const origin = center.map(
        (v,i) => v+1.2*shelf.normal[i]
    );

    origin[2] = scene.spawn.eye_height;

    const ray = center.map((v,i) => v-origin[i]);

    assert.equal(
        pick(origin,ray)?.identifier,
        book.identifier
    );

    assert.equal(pick(origin,ray,0.4),null);
    assert.equal(pick(origin,ray.map(v => -v)),null);
}

const surface = (y, entity) => ({
    entity,
    vertices: [[-1,y,0],[1,y,0],[1,y,2],[-1,y,2]],
    triangles: [[0,1,2],[0,2,3]]
});

const visible = createPicker({
    meshes:[surface(2,"document")]
});

const occluded = createPicker({
    meshes:[surface(2,"document"),surface(1,null)]
});

assert.equal(
    visible([0,0,1],[0,1,0]).identifier,
    "document"
);

assert.equal(
    occluded([0,0,1],[0,1,0]),
    null
);

const start = performance.now();

for (let i=0; i<1000; i++) {
    pick(
        scene.spawn.position.map((v,j) =>
            j===2 ? scene.spawn.eye_height : v
        ),
        [Math.sin(i),Math.cos(i),0]
    );
}

console.log(
    "1000 sample-library rays:",
    (performance.now()-start).toFixed(2),
    "ms"
);

console.log("All book inspection tests passed.");
