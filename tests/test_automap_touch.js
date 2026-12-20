"use strict";
const assert = require("node:assert/strict");
require("../viewer/automap.js");
require("../viewer/touch.js");
const map = globalThis.MorphAutomap;
const touch = globalThis.MorphTouch;
const scene = {rooms:[{bounds:[-4,-3,4,3]}],corridors:[{parts:[[4,0,7,2],[7,0,9,6]]}]};
assert.deepEqual(map.mapBounds(scene),[-5,-7,15,11]);
assert.equal(map.playerTransform(2,3,Math.PI/2),"translate(2 -3) rotate(90)");
assert.deepEqual(map.mapBounds({}),[-5,-5,10,10]);
const held = touch.heldKeys();
held.press(1,"w"); held.press(2,"d"); held.press(3,"w");
held.release(1);
assert(held.has("w") && held.has("d"));
held.clear();
assert(!held.has("w") && !held.has("d"));
const drag = touch.dragState(20,20);
assert.deepEqual(touch.dragStep(drag,22,21),[0,0]);
assert(!drag.dragged);
assert.deepEqual(touch.dragStep(drag,30,21),[8,0]);
assert(drag.dragged);
assert.deepEqual(touch.dragStep(drag,31,25),[1,4]);
console.log("Automap and touch state tests passed.");

// Lightweight DOM double: exercise generated outline nodes, route updates
// and current-room highlighting independently of WebGL.
class Element {
    constructor(tag) {
        this.tag=tag; this.attributes={}; this.children=[];
        const classes=new Set();
        this.classList={add:k=>classes.add(k),remove:k=>classes.delete(k),
                        contains:k=>classes.has(k)};
    }
    setAttribute(key,value) { this.attributes[key]=String(value); }
    appendChild(node) { this.children.push(node); return node; }
    replaceChildren() { this.children=[]; }
}
globalThis.document={createElementNS:(_ns,tag)=>new Element(tag)};
const svg = new Element("svg");
const update = map.create(svg,{
    rooms:[{name:"a",title:"Entrance",bounds:[0,0,5,5]},
           {name:"b",title:"Mathematics",bounds:[8,0,13,5]}],
    corridors:[{name:"link",bounds:[5,1,8,4]}],
    furnishings:[{bounds:[9,1,10,2]}],
});
const corridor=svg.children[0], a=svg.children[1], b=svg.children[2];
update(2,3,0,"a",{path:["a","b"],corridors:["link"]},"b");
assert(a.classList.contains("map-current"));
assert(b.classList.contains("map-route"));
assert(corridor.classList.contains("map-route"));
assert.equal(svg.children.at(-1).attributes.transform,"translate(2 -3) rotate(0)");
update(9,2,Math.PI/2,"b",null,null);
assert(!a.classList.contains("map-current") && b.classList.contains("map-current"));
assert(!corridor.classList.contains("map-route"));
console.log("Automap rendering-state tests passed.");
