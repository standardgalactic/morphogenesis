"use strict";

const assert = require("node:assert/strict");
require("../viewer/wayfinding.js");

const {route, routePlan, target} = globalThis.MorphWayfinding;
const edge = (source,destination,distance,corridor) => ({source,destination,distance,corridor});
const navigation = {edges:[
    edge("a","c",30,"ac"),
    edge("a","b",8,"ab"),
    edge("b","c",8,"bc"),
    edge("c","d",10,"cd")
]};

assert.deepEqual(route(navigation,"a","c"),["a","c"]);
const metric = routePlan(navigation,"a","c","distance");
assert.deepEqual(metric.path,["a","b","c"]);
assert.deepEqual(metric.corridors,["ab","bc"]);
assert.equal(metric.distance,16);
assert.equal(metric.hops,2);
assert.equal(routePlan(navigation,"a","c","hops").distance,30);
assert.deepEqual(route(navigation,"c","a","distance"),["c","b","a"]);
assert.equal(routePlan(navigation,"a","a","distance").distance,0);
assert.equal(routePlan(navigation,"a","missing","distance"),null);
assert.equal(routePlan(navigation,"a","c","invalid"),null);
assert.equal(routePlan(navigation,"a","c","distance"),metric);
assert(Object.isFrozen(metric.path));

const noMetric = {edges:[edge("a","b",undefined,"ab")]};
assert.equal(routePlan(noMetric,"a","b","distance"),null);
assert.equal(routePlan(noMetric,"a","b","hops").distance,null);

const tied = {edges:[
    edge("a","c",20,"ac"), edge("a","b",10,"ab"),
    edge("b","c",10,"bc"),
    edge("a","d",10,"ad"), edge("d","c",10,"dc")
]};
assert.deepEqual(route(tied,"a","c","distance"),["a","c"]);
const equalHops = {edges:[
    edge("a","b",8,"ab"),edge("b","c",8,"bc"),
    edge("a","d",8,"ad"),edge("d","c",8,"dc")
]};
assert.deepEqual(route(equalHops,"a","c","distance"),["a","b","c"]);
assert.deepEqual(route({edges:[...equalHops.edges].reverse()},"a","c","distance"),
                 ["a","b","c"]);

const scene = {
    navigation,
    rooms:[{name:"a",title:"Alpha"},{name:"b",title:"Beta"},{name:"c",title:"Gamma"}],
    wayfinding:{
        portals:[
            {room:"a",destination:"b",sign:"ab",position:[1,0,1]},
            {room:"a",destination:"c",sign:"ac",position:[0,1,1]}
        ],
        signs:[
            {id:"ab",label:"Beta"},
            {id:"ac",label:"Gamma",semantic:true}
        ]
    }
};
assert.equal(target(scene,{room:"c"},"a","a",null,null,"distance").sign,"ab");
const hopTarget = target(scene,{room:"c"},"a","a",null,null,"hops");
assert.equal(hopTarget.sign,"ac");
assert.match(hopTarget.label,/Semantic connection/);
console.log("All metric wayfinding tests passed.");
