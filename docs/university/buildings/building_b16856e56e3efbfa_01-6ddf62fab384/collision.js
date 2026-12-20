"use strict";

(() => {
    const EPS = 1e-8;

    function overlaps(a, b) {
        return (
            a[0] < b[2] - EPS &&
            a[2] > b[0] + EPS &&
            a[1] < b[3] - EPS &&
            a[3] > b[1] + EPS
        );
    }

    function contains(box, x, y) {
        return (
            x >= box[0] - EPS &&
            x <= box[2] + EPS &&
            y >= box[1] - EPS &&
            y <= box[3] + EPS
        );
    }

    function covered(rect, boxes) {
        const local = boxes.filter(b => overlaps(rect, b));

        const xs = [rect[0], rect[2]];
        const ys = [rect[1], rect[3]];

        for (const b of local) {
            for (const x of [b[0], b[2]]) {
                if (x > rect[0] && x < rect[2]) xs.push(x);
            }
            for (const y of [b[1], b[3]]) {
                if (y > rect[1] && y < rect[3]) ys.push(y);
            }
        }

        xs.sort((a, b) => a - b);
        ys.sort((a, b) => a - b);

        for (let i = 0; i < xs.length - 1; i++) {
            for (let j = 0; j < ys.length - 1; j++) {
                if (
                    xs[i + 1] - xs[i] <= EPS ||
                    ys[j + 1] - ys[j] <= EPS
                ) continue;

                const x = (xs[i] + xs[i + 1]) / 2;
                const y = (ys[j] + ys[j + 1]) / 2;

                if (!local.some(b => contains(b, x, y))) {
                    return false;
                }
            }
        }

        return true;
    }

    function canSweep(collision, a, b) {
        const r = collision.radius;

        const swept = [
            Math.min(a[0], b[0]) - r,
            Math.min(a[1], b[1]) - r,
            Math.max(a[0], b[0]) + r,
            Math.max(a[1], b[1]) + r
        ];

        return (
            !collision.obstacles.some(o => overlaps(swept, o)) &&
            covered(swept, collision.walkable)
        );
    }

    globalThis.MorphCollision = {
        contains,
        covered,
        overlaps,
        canSweep
    };
})();
