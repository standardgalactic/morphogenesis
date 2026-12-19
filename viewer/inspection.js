"use strict";

(() => {
    const EPS = 1e-8;

    function dot(a, b) {
        return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
    }

    function sub(a, b) {
        return [a[0]-b[0], a[1]-b[1], a[2]-b[2]];
    }

    function cross(a, b) {
        return [
            a[1]*b[2]-a[2]*b[1],
            a[2]*b[0]-a[0]*b[2],
            a[0]*b[1]-a[1]*b[0]
        ];
    }

    function rayBox(origin, direction, bounds, limit) {
        let lo = 0, hi = limit;

        for (let i = 0; i < 3; i++) {
            if (Math.abs(direction[i]) < EPS) {
                if (
                    origin[i] < bounds[i]-EPS ||
                    origin[i] > bounds[i+3]+EPS
                ) return false;

                continue;
            }

            const a = (bounds[i]-origin[i])/direction[i];
            const b = (bounds[i+3]-origin[i])/direction[i];

            lo = Math.max(lo, Math.min(a,b));
            hi = Math.min(hi, Math.max(a,b));

            if (hi < lo-EPS) return false;
        }

        return true;
    }

    function rayTriangle(origin, direction, a, b, c) {
        const ab = sub(b,a);
        const ac = sub(c,a);
        const p = cross(direction,ac);
        const det = dot(ab,p);

        if (Math.abs(det) < EPS) return Infinity;

        const offset = sub(origin,a);
        const u = dot(offset,p)/det;

        if (u < -EPS || u > 1+EPS) return Infinity;

        const q = cross(offset,ab);
        const v = dot(direction,q)/det;

        if (v < -EPS || u+v > 1+EPS) return Infinity;

        const t = dot(ac,q)/det;

        return t >= 0.05 ? t : Infinity;
    }

    function boundsOf(vertices, triangles) {
        const bounds = [
            Infinity, Infinity, Infinity,
            -Infinity, -Infinity, -Infinity
        ];

        for (const face of triangles) {
            for (const index of face) {
                const p = vertices[index];

                for (let i = 0; i < 3; i++) {
                    bounds[i] = Math.min(bounds[i],p[i]);
                    bounds[i+3] = Math.max(bounds[i+3],p[i]);
                }
            }
        }

        return bounds;
    }

    // Invert the perspective projection used by viewer.js.
    // Screen coordinates are normalized to [-1, 1], with positive Y up.
    function screenRay(yaw, pitch, ndcX, ndcY, aspect) {
        if (![yaw, pitch, ndcX, ndcY, aspect].every(Number.isFinite)
            || aspect <= 0) return null;

        const sy = Math.sin(yaw), cy = Math.cos(yaw);
        const sp = Math.sin(pitch), cp = Math.cos(pitch);
        const forward = [sy*cp, cy*cp, sp];
        const right = [cy, -sy, 0];
        const up = [-sy*sp, -cy*sp, cp];
        const sx = ndcX * aspect / 1.45;
        const syScreen = ndcY / 1.45;

        return forward.map((v, i) => v + sx*right[i] + syScreen*up[i]);
    }

    function createPicker(scene) {
        const chunks = [];

        function append(vertices, triangles, entity, normal=null) {
            for (let i = 0; i < triangles.length; i += 32) {
                const faces = triangles.slice(i,i+32);

                chunks.push({
                    vertices,
                    faces,
                    entity,
                    normal,
                    bounds: boundsOf(vertices,faces)
                });
            }
        }

        for (const mesh of scene.meshes) {
            append(
                mesh.vertices,
                mesh.triangles,
                mesh.entity || null
            );
        }

        for (const sign of scene.wayfinding?.signs || []) {
            append(
                sign.quad,
                [[0,1,2],[0,2,3]],
                null,
                sign.normal
            );
        }

        return function pick(origin, direction, reach=3.5) {
            const magnitude = Math.hypot(...direction);

            if (
                !Number.isFinite(magnitude) ||
                magnitude < EPS ||
                !Number.isFinite(reach) ||
                reach <= 0
            ) return null;

            const ray = direction.map(v => v/magnitude);

            let nearest = Math.min(reach, 10);
            let entity = null;

            for (const chunk of chunks) {
                if (chunk.normal && dot(chunk.normal,ray) >= 0) {
                    continue;
                }

                if (!rayBox(origin,ray,chunk.bounds,nearest)) {
                    continue;
                }

                for (const [a,b,c] of chunk.faces) {
                    const t = rayTriangle(
                        origin,
                        ray,
                        chunk.vertices[a],
                        chunk.vertices[b],
                        chunk.vertices[c]
                    );

                    if (t < nearest) {
                        nearest = t;
                        entity = chunk.entity;
                    }
                }
            }

            return entity
                ? {identifier:entity,distance:nearest}
                : null;
        };
    }

    globalThis.MorphInspection = {
        rayBox,
        rayTriangle,
        screenRay,
        createPicker
    };
})();
