"use strict";
const assert = require("node:assert/strict");
require("../viewer/collision.js");
require("../viewer/campus.js");
const {canSweep} = globalThis.MorphCollision;
const {nearest,validHref} = globalThis.MorphCampus;
if (process.argv[2]) {
    require(require("node:path").resolve(process.argv[2]));
    const s = globalThis.MORPHOGENESIS_SCENE;
    for (const e of s.campus.entrances) {
        const [x,y] = e.position;
        assert(canSweep(s.collision,s.spawn.position,[0,y]));
        assert(canSweep(s.collision,[0,y],[x,y]));
        assert(!canSweep(s.collision,[x,y],[x<0?-10:10,y]));
        assert.equal(nearest(s.campus,x,y),e);
        assert.equal(validHref(e.href),!!e.href);
    }
    assert.equal(nearest(s.campus,0,-9),null);
}
assert(validHref("../buildings/building_0123456789abcdef_01-abcdef012345/index.html"));
assert(!validHref("https://example.org/"));
assert(!validHref("../buildings/../../index.html"));
assert(!validHref(null));
console.log("Campus portal and collision tests passed");
