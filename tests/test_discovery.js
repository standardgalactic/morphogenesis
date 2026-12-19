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
    pointerLockElement: null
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
        {source:"entrance",destination:"alpha"},
        {source:"entrance",destination:"beta"}
    ]},
    wayfinding:{signs:[]},
    discovery:scene.discovery,
    spawn:{position:[0,0], yaw:0, eye_height:1.65},
    statistics:{rooms:3,documents:2}
};
globalThis.MorphCollision = {};
require("../viewer/wayfinding.js");
globalThis.MorphInspection = {createPicker:()=>()=>({identifier:"a",distance:1})};
require("../viewer/viewer.js");

const listNode = element("documents");
listNode.value = "a";
listNode.listeners.change();
element("directory-related-list").children[0].listeners.click();
assert.equal(listNode.value, "b");
assert.match(element("details").textContent, /Room: Beta/);
assert.match(element("route").textContent, /Entrance → Beta/);

element("view").listeners.keydown({key:"Enter",preventDefault(){}});
assert.equal(element("book-inspector").open,true);
assert.equal(element("inspection-title").textContent,"A");
element("inspection-related-list").children[0].listeners.click();
assert.equal(element("book-inspector").open,false);
assert.equal(listNode.value,"b");
assert.match(element("route").textContent,/Beta/);
console.log("Viewer controller discovery handoff passed (mock DOM and WebGL).");
