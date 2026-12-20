"use strict";

globalThis.MorphCampus = (() => {
    function validHref(href) {
        return typeof href === "string" &&
            /^\.\.\/buildings\/building_[0-9a-f]{16}_[0-9]{2}-[0-9a-f]{12}\/index\.html$/.test(href);
    }
    function nearest(campus, x, y) {
        let best = null, distance = Infinity;
        for (const entrance of campus?.entrances || []) {
            const d = Math.hypot(x-entrance.position[0], y-entrance.position[1]);
            if (d <= entrance.radius && d < distance) {
                best = entrance;
                distance = d;
            }
        }
        return best;
    }
    const validId = id => typeof id === "string" && /^building_[0-9a-f]{16}_[0-9]{2}$/.test(id);
    const returnHref = id => validId(id) ? "../../outdoors/index.html?from=" + id : null;

    function restoreOutside(scene, search) {
        const id = new URLSearchParams(search).get("from");
        if (!validId(id)) return false;
        const e = scene.campus?.entrances.find(e => e.identifier === id && validHref(e.href));
        if (!e) return false;
        scene.spawn.position = [...e.position, 0];
        scene.spawn.yaw = e.position[0] < 0 ? Math.PI/2 : -Math.PI/2;
        return true;
    }

    function installReturn(scene, id) {
        const href = returnHref(id);
        if (!href || scene.campus || scene.campusExit) return false;
        const room = scene.rooms.find(r => r.name === "entrance");
        if (!room) return false;
        const [xmin,ymin,xmax] = room.bounds;
        const [x,y] = scene.spawn.position;
        if (x < xmin + 1.2 || x > xmax - 1.2) return false;
        const position = [x,ymin+1.1];
        if (!globalThis.MorphCollision.canSweep(scene.collision,[x,y],position)) return false;
        scene.campusExit = {position,radius:1.25,href};
        // The south wall bounds the entrance room. Mount a visible door
        // panel and sign just inside it, without altering collision geometry.
        const face = ymin+.025;
        scene.meshes.push({
            name:"campus_exit_door",kind:"architecture",color:[.16,.25,.23],
            vertices:[[x-1,face,.02],[x+1,face,.02],[x+1,face,2.35],[x-1,face,2.35]],
            triangles:[[0,2,1],[0,3,2]]
        });
        scene.wayfinding.signs.push({
            id:"campus_exit",kind:"portal",room:"entrance",label:"EXIT TO CAMPUS",
            position:[x,face+.01,2.65],normal:[0,1,0],
            quad:[[x+1,face+.01,2.43],[x-1,face+.01,2.43],
                  [x-1,face+.01,2.87],[x+1,face+.01,2.87]]
        });
        return true;
    }

    function exitNear(scene,x,y) {
        const e = scene.campusExit;
        return !!e && Math.hypot(x-e.position[0],y-e.position[1]) <= e.radius;
    }
    return {validHref, nearest, returnHref, restoreOutside, installReturn, exitNear};
})();
