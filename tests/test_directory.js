"use strict";
const assert = require("node:assert/strict");
require("../viewer/directory.js");
const documents = Array.from({length: 205}, (_, i) => ({
    identifier: "id" + i, title: "Shared title", room: i % 2 ? "a" : "b",
    furnishing: "shelf_0001", description: i === 204 ? "Géométrie projective" : "",
    tags: ["algebra"]
}));
const scene = {
    documents,
    rooms: [{name:"a", title:"First room"}, {name:"b", title:"Second room"}],
    wing_plan: {galleries: [{name:"gallery_0001", wings:[
        {collection:"Physics", rooms:["a"], side:"west"},
        {collection:"Logic", rooms:["b"], side:"east"}
    ]}]}
};
const directory = MorphDirectory.build(scene);
assert.deepEqual(directory.wings.map(w => w.count), [102,103]);
assert.deepEqual([0,100,200].flatMap(offset => directory.page({offset}).items), documents);
assert.equal(directory.page({reveal:"id204"}).start, 200);
assert.equal(directory.page({offset:500}).items.length, 5);
assert.equal(directory.page({collection:"Physics"}).total,102);
assert.equal(directory.page({scope:"room", room:"a", collection:"Logic"}).total,0);
assert.equal(directory.page({scope:"shelf", room:"a", shelf:"shelf_0001"}).total,102);
assert.equal(directory.page({scope:"shelf", room:"a"}).total,0);
assert.equal(directory.page({query:"second algebra"}).total,103);
assert.deepEqual(directory.page({query:"projective GEOMETRIE logic"}).items,[documents[204]]);
assert.equal(directory.page({query:"missing",offset:200}).start,0);
const tree = MorphDirectory.build({...scene, wing_plan:undefined});
assert.equal(tree.wings.length,0);
assert.equal(tree.page({query:"geometrie"}).total,1);
console.log("Directory checks passed.");
