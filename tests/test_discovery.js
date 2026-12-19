"use strict";

const assert = require("node:assert/strict");
require("../viewer/discovery.js");
const {related, evidenceLabel, render} = globalThis.MorphDiscovery;

const documents = new Map([
    ["a", {identifier:"a", title:"A", room:"alpha"}],
    ["b", {identifier:"b", title:"B", room:"beta"}]
]);

const scene = {
    discovery: {neighbors: {a: [
        {identifier:"b", lexical_similarity:0.303, references:false, referenced_by:false},
        {identifier:"missing", references:true},
        {identifier:"a", lexical_similarity:1}
    ]}}
};

const entries = related(scene,"a",documents);
assert.equal(entries.length,1);
assert.equal(entries[0].document.title,"B");
assert.deepEqual(related({},"a",documents),[]);
assert.deepEqual(related(scene,"missing",documents),[]);
assert.equal(evidenceLabel(entries[0]),"Lexical affinity 0.303");
assert.equal(evidenceLabel({references:true, lexical_similarity:null}),"References");
assert.equal(evidenceLabel({referenced_by:true, lexical_similarity:0.25}),
             "Referenced by · Lexical affinity 0.250");

// Lightweight DOM fixture: rendering must use text, not markup, and
// clicking a rendered button must deliver its exact destination identifier.
class Element {
    constructor() {
        this.children = [];
        this.dataset = {};
        this.ownerDocument = fixture;
        this.listeners = {};
    }
    append(...items) { this.children.push(...items); }
    appendChild(item) { this.append(item); }
    replaceChildren() { this.children = []; }
    addEventListener(event, callback) { this.listeners[event] = callback; }
}
const fixture = {createElement: () => new Element()};
const list = new Element();
const navigated = [];
assert.equal(render(list, entries, name => name.toUpperCase(), id => navigated.push(id)),1);
assert.equal(list.children[0].children[0].textContent,"B");
assert.equal(list.children[0].children[1].textContent,"BETA · Lexical affinity 0.303");
list.children[0].listeners.click();
assert.deepEqual(navigated,["b"]);
assert.equal(render(list, [], x=>x, ()=>{}),0);
assert.deepEqual(list.children,[]);
console.log("All relational discovery tests passed.");

// Exercise the real viewer controller with a stubbed WebGL context and
// DOM, including both the directory and the in-world book inspector.
const gl = new Proxy({}, {
    get: (_, key) => key === "getShaderParameter" || key === "getProgramParameter"
        ? () => true
        : () => ({})
});
const elements = new Map();
const element = id => {
    if (!elements.has(id)) {
        const node = new Element();
        node.style = {};
        node.value = "";
        node.open = false;
        node.focus = () => {};
        node.getContext = () => gl;
        node.querySelector = () => element(id + "-list");
        node.showModal = () => { node.open = true; };
        node.close = () => {
            node.open = false;
            node.listeners.close?.();
        };
        elements.set(id,node);
    }
    return elements.get(id);
};
const globalDocument = {
    getElementById: element,
    createElement: fixture.createElement,
    addEventListener() {},
    pointerLockElement: null,
    exitPointerLock() { this.pointerLockElement = null; }
};
globalThis.document = globalDocument;
globalThis.window = {addEventListener() {}};
globalThis.requestAnimationFrame = () => {};
globalThis.MORPHOGENESIS_SCENE = {
    meshes: [],
    books: [],
    rooms: [
        {name:"entrance", title:"Entrance"},
        {name:"alpha", title:"Alpha"},
        {name:"beta", title:"Beta"}
    ],
    documents: [
        {...documents.get("a"), furnishing:"shelf", categories:[], tags:[], description:"A summary"},
        {...documents.get("b"), furnishing:"shelf", categories:[], tags:[]}
    ],
    navigation: {edges:[
        {source:"entrance",destination:"alpha",distance:12.4,corridor:"a"},
        {source:"entrance",destination:"beta",distance:30.0,corridor:"b"},
        {source:"alpha",destination:"beta",distance:4.0,corridor:"c"}
    ]},
    wayfinding:{signs:[]},
    discovery:scene.discovery,
    semantic_connectivity:{accepted:[{corridor:"b"}]},
    spawn:{position:[0,0], yaw:0, eye_height:1.65},
    statistics:{rooms:3,documents:2}
};
globalThis.MorphCollision = {};
require("../viewer/wayfinding.js");
require("../viewer/inspection.js");
const {screenRay, createPicker} = globalThis.MorphInspection;
assert.deepEqual(screenRay(0,0,0,0,2), [0,1,0]);
assert.deepEqual(screenRay(0,0,0.725,0,2), [1,1,0]);
assert.equal(screenRay(0,0,0,0,0),null);
assert(screenRay(0,0,0,0.5,2)[2] > 0);

// An off-center mouse ray can hit a book missed by the crosshair.
const offCenter = createPicker({meshes:[{
    entity:"off-center",
    vertices:[[1.5,2,0],[2.5,2,0],[2.5,2,2],[1.5,2,2]],
    triangles:[[0,1,2],[0,2,3]]
}]});
assert.equal(offCenter([0,0,1],screenRay(0,0,0,0,2)),null);
assert.equal(offCenter([0,0,1],screenRay(0,0,0.725,0,2)).identifier,"off-center");

let ray = null, hit = true, locks = 0;
MorphInspection.createPicker = () => (_, direction) => {
    ray = direction;
    return hit ? {identifier:"a",distance:1} : null;
};
const canvas = element("view");
canvas.width = 800;
canvas.height = 400;
canvas.getBoundingClientRect = () => ({left:10,top:20,width:800,height:400});
canvas.requestPointerLock = () => { locks++; globalDocument.pointerLockElement = canvas; };
require("../viewer/viewer.js");

const listNode = element("documents");
listNode.value = "a";
listNode.listeners.change();
element("directory-related-list").children[0].listeners.click();
assert.equal(listNode.value, "b");
assert.match(element("details").textContent, /Room: Beta/);
assert.match(element("route").textContent, /Entrance → Alpha → Beta/);
assert.match(element("route-metrics").textContent, /2 passages · ~16.4 m/);
element("route-mode").value = "hops";
element("route-mode").listeners.change();
assert.match(element("route").textContent, /Entrance → Beta/);
assert.match(element("route-metrics").textContent, /1 passage · ~30.0 m .*1 semantic connection/);

element("view").listeners.keydown({key:"Enter",preventDefault(){}});
assert.equal(element("book-inspector").open,true);
assert.equal(element("inspection-title").textContent,"A");
element("inspection-related-list").children[0].listeners.click();
assert.equal(element("book-inspector").open,false);
assert.equal(listNode.value,"b");
assert.match(element("route").textContent,/Beta/);
console.log("Viewer controller discovery handoff passed (mock DOM and WebGL).");


const dialog = element("book-inspector");

// Directory selection offers the same abstract without walking.
assert.equal(element("inspect-selected").disabled,false);
element("inspect-selected").listeners.click();
assert.equal(dialog.open,true);
assert.equal(element("inspection-title").textContent,"B");
dialog.close();

// A free mouse click uses the screen position and does not capture the cursor.
canvas.listeners.click({clientX:700,clientY:220});
assert.equal(dialog.open,true);
assert.equal(element("inspection-title").textContent,"A");
assert(ray[0] > 0);
assert.equal(locks,0);
dialog.close();

// Empty space captures the mouse; captured clicks use the crosshair.
hit = false;
canvas.listeners.click({clientX:410,clientY:220});
assert.equal(locks,1);
assert.equal(dialog.open,false);
assert.equal(globalDocument.pointerLockElement,canvas);
canvas.listeners.click({clientX:700,clientY:220});
assert.equal(locks,1);
assert.deepEqual(ray,[0,1,0]);
hit = true;
canvas.listeners.click({clientX:700,clientY:220});
assert.equal(dialog.open,true);
assert.deepEqual(ray,[0,1,0]);
assert.equal(globalDocument.pointerLockElement,null);
dialog.close();
console.log("Mouse inspection, pointer capture and directory abstract checks passed.");
