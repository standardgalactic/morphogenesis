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
    return {validHref, nearest};
})();
