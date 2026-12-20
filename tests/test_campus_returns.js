"use strict";
const assert = require("node:assert/strict");
require("../viewer/collision.js");
require("../viewer/campus.js");
const c = globalThis.MorphCampus;
const id = "building_0123456789abcdef_01";
const href = "../buildings/" + id + "-abcdef012345/index.html";
const interior = {
    spawn:{position:[0,0,0],yaw:0},
    rooms:[{name:"entrance",bounds:[-4,-4,4,4]}],
    collision:{radius:.35,walkable:[[-4,-4,4,4]],obstacles:[]},
    meshes:[],wayfinding:{signs:[]}
};
assert(c.installReturn(interior,id));
assert.equal(interior.meshes.length,1);
assert.equal(interior.wayfinding.signs[0].label,"EXIT TO CAMPUS");
assert(!c.exitNear(interior,0,0));
assert(c.exitNear(interior,0,-3));
assert(!c.installReturn(interior,id)); // no duplicate portal
assert.equal(interior.campusExit.href,"../../outdoors/index.html?from="+id);
const exterior = {spawn:{position:[0,-9,0],yaw:0},campus:{entrances:[
    {identifier:id,position:[-2.9,0],href},
    {identifier:"building_1123456789abcdef_01",position:[2.9,20],href:null}
]}};
assert(!c.restoreOutside(exterior,"?from=bad"));
assert(!c.restoreOutside(exterior,"?from=building_1123456789abcdef_01"));
assert(c.restoreOutside(exterior,"?from="+id));
assert.deepEqual(exterior.spawn.position,[-2.9,0,0]);
assert.equal(exterior.spawn.yaw,Math.PI/2);
assert.equal(c.returnHref("https://example.org"),null);
const blocked = {spawn:{position:[0,0,0]},rooms:interior.rooms,
    collision:{radius:.35,walkable:[[-4,-4,4,4]],obstacles:[[-1,-2,1,-1]]},
    meshes:[],wayfinding:{signs:[]}};
assert(!c.installReturn(blocked,id));
assert.equal(blocked.meshes.length,0);
console.log("Campus return doorway, collision and arrival tests passed");
