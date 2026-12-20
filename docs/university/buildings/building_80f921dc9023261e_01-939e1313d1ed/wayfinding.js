"use strict";

(() => {
    const routeCache = new WeakMap();

    function routePlan(navigation, source, destination, mode="hops") {
        if (!navigation || !Array.isArray(navigation.edges)
            || !source || !destination || !["hops", "distance"].includes(mode)) {
            return null;
        }

        // Exported navigation is immutable for the lifetime of a scene.
        let cache = routeCache.get(navigation);
        if (!cache) {
            cache = new Map();
            routeCache.set(navigation, cache);
        }
        const key = JSON.stringify([source, destination, mode]);
        if (cache.has(key)) return cache.get(key);

        const adjacency = new Map();
        for (const edge of navigation.edges) {
            const distance = Number.isFinite(edge.distance) && edge.distance > 0
                ? edge.distance : Infinity;
            if (mode === "distance" && !Number.isFinite(distance)) continue;

            for (const [a,b] of [[edge.source,edge.destination],[edge.destination,edge.source]]) {
                if (!adjacency.has(a)) adjacency.set(a,[]);
                adjacency.get(a).push({destination:b, distance, corridor:edge.corridor ?? null});
            }
        }

        function compare(a, b) {
            const av = mode === "distance" ? [a.distance,a.hops] : [a.hops,a.distance];
            const bv = mode === "distance" ? [b.distance,b.hops] : [b.hops,b.distance];
            for (let i=0; i<av.length; i++) {
                if (av[i] < bv[i]) return -1;
                if (av[i] > bv[i]) return 1;
            }
            // Stable tie break independent of edge insertion order.
            const ak = JSON.stringify([a.path, a.corridors]);
            const bk = JSON.stringify([b.path, b.corridors]);
            return ak < bk ? -1 : ak > bk ? 1 : 0;
        }

        const initial = {path:[source], corridors:[], distance:0, hops:0};
        const best = new Map([[source,initial]]);
        const queue = [initial];
        let result = null;

        while (queue.length) {
            queue.sort(compare);
            const state = queue.shift();
            const end = state.path.at(-1);

            if (best.get(end) !== state) continue;

            if (end === destination) {
                result = Object.freeze({
                    path:Object.freeze(state.path),
                    corridors:Object.freeze(state.corridors),
                    hops:state.hops,
                    distance:Number.isFinite(state.distance) ? state.distance : null
                });
                break;
            }

            for (const edge of adjacency.get(end) || []) {
                const candidate = {
                    path:[...state.path,edge.destination],
                    corridors:[...state.corridors,edge.corridor],
                    distance:state.distance + edge.distance,
                    hops:state.hops+1
                };

                const earlier = best.get(edge.destination);
                if (earlier && compare(candidate,earlier) >= 0) continue;

                best.set(edge.destination,candidate);
                queue.push(candidate);
            }
        }

        if (cache.size >= 512) cache.clear();
        cache.set(key,result);
        return result;
    }

    function route(navigation, source, destination, mode="hops") {
        return routePlan(navigation, source, destination, mode)?.path || null;
    }

    function nextWaypoint(points, position) {
        if (!Array.isArray(points) || points.length < 2 || !position) return null;

        let traveled = 0, bestDistance = Infinity, progress = 0;
        const ends = [];

        for (let i = 1; i < points.length; i++) {
            const a = points[i-1], b = points[i];
            const dx = b[0]-a[0], dy = b[1]-a[1];
            const length = Math.hypot(dx,dy);
            if (!length) continue;

            const t = Math.max(0, Math.min(1,
                ((position[0]-a[0])*dx + (position[1]-a[1])*dy) / (length*length)
            ));
            const distance = Math.hypot(
                position[0]-a[0]-t*dx, position[1]-a[1]-t*dy
            );
            if (distance < bestDistance) {
                bestDistance = distance;
                progress = traveled + t*length;
            }
            traveled += length;
            ends.push({point:b, distance:traveled, final:i === points.length-1});
        }

        return ends.find(end => end.distance > progress + 0.1) || ends.at(-1) || null;
    }

    function target(scene, doc, currentRoom, lastRoom, corridor, position, mode="hops") {
        if (!doc || !scene.wayfinding) return null;

        const {signs, portals} = scene.wayfinding;

        if (currentRoom === doc.room) {
            const shelf = signs.find(s => s.kind === "shelf" &&
                s.room === doc.room && s.furnishing === doc.furnishing);

            const book = (scene.books || []).find(b =>
                b.identifier === doc.identifier &&
                b.room === doc.room && b.furnishing === doc.furnishing);

            let position = shelf?.position;

            if (book) {
                const b = book.bounds;
                position = [0, 1, 2].map(i => (b[i] + b[i+3]) / 2);
            }

            if (!position) return null;

            return {
                position,
                sign: shelf?.id,
                label: book ? `Tier ${book.tier}: ${doc.title}` : shelf.label,
            };
        }

        const path = route(scene.navigation, lastRoom, doc.room, mode);

        if (!path) return null;

        let from = lastRoom;
        let to = path[1];

        if (corridor) {
            const edge = scene.navigation.edges.find(
                e => e.corridor === corridor
            );

            if (edge && [edge.source, edge.destination].includes(lastRoom)) {
                const other = edge.source === lastRoom
                    ? edge.destination : edge.source;

                from = to === other ? other : lastRoom;
                to = from === other ? lastRoom : other;
            }
        }

        const portal = portals.find(
            p => p.room === from && p.destination === to
        );

        if (!portal) return null;

        const sign = signs.find(s => s.id === portal.sign);

        // A bent corridor must guide the occupant around its corner, not
        // directly through the wall toward the destination doorway.
        if (corridor && position) {
            const passage = (scene.corridors || []).find(c => c.name === corridor);
            const edge = scene.navigation.edges.find(e => e.corridor === corridor);
            if (passage?.path && edge && [edge.source, edge.destination].includes(from)) {
                const points = from === edge.destination
                    ? passage.path : [...passage.path].reverse();
                const next = nextWaypoint(points, position);
                if (next && !next.final) {
                    return {
                        position: [...next.point, portal.position[2]],
                        label: `Bend toward ${scene.rooms.find(r => r.name === from)?.title || from}`
                    };
                }
            }
        }

        const label = corridor
            ? (scene.rooms.find(r => r.name === from)?.title || from)
            : (sign?.label || to);
        const semanticLabel = sign?.semantic ? " · Semantic connection" : "";

        return {
            position: portal.position,
            sign: portal.sign,
            label: label + semanticLabel
        };
    }

    function guidance(target, x, y, yaw) {
        if (!target) return "";

        const dx = target.position[0] - x;
        const dy = target.position[1] - y;

        const distance = Math.hypot(dx, dy);
        const delta = Math.atan2(dx, dy) - yaw;

        const angle = Math.atan2(Math.sin(delta), Math.cos(delta));
        const degrees = Math.round(Math.abs(angle) * 180 / Math.PI);

        const direction = distance < 0.8 ? "Nearby" :
            degrees <= 12 ? "Ahead" :
            `Turn ${angle < 0 ? "left" : "right"} ${degrees}°`;

        return `${direction} · ${distance.toFixed(1)} m · ${target.label}`;
    }

    function createRenderer(gl, signs) {
        if (!signs.length) return () => {};

        if (signs.length > 256) {
            throw new Error("Sign atlas capacity exceeded");
        }

        const cols = Math.min(8, signs.length);
        const rows = Math.ceil(signs.length / cols);
        const w = 256, h = 64;

        const atlas = document.createElement("canvas");

        atlas.width = cols * w;
        atlas.height = rows * h;

        const ctx = atlas.getContext("2d");
        const data = [];
        const indices = new Map();

        signs.forEach((sign, i) => {
            indices.set(sign.id, i);

            const x = (i % cols) * w;
            const y = Math.floor(i / cols) * h;

            ctx.fillStyle = "#23382d";
            ctx.fillRect(x, y, w, h);

            ctx.strokeStyle = sign.semantic ? "#e8c16e" : "#90b39b";
            ctx.lineWidth = 2;
            ctx.strokeRect(x + 3, y + 3, w - 6, h - 6);

            ctx.fillStyle = "#e4eee3";
            ctx.textAlign = "center";
            ctx.textBaseline = "middle";
            ctx.font = "600 24px monospace";

            ctx.fillText(
                (sign.context || sign.label).slice(0, 60),
                x + w / 2,
                y + (sign.kind === "shelf" || sign.semantic ? 23 : 32),
                w - 16
            );

            if (sign.kind === "shelf") {
                ctx.font = "14px monospace";

                ctx.fillText(
                    `${sign.label} · ${sign.count} docs`,
                    x + w / 2, y + 47
                );
            }

            if (sign.semantic) {
                ctx.fillStyle = "#e8c16e";
                ctx.font = "14px monospace";
                ctx.fillText("SEMANTIC CONNECTION", x + w / 2, y + 47, w-16);
            }

            const u0 = (x + 0.5) / atlas.width;
            const u1 = (x + w - 0.5) / atlas.width;

            const v0 = 1 - (y + h - 0.5) / atlas.height;
            const v1 = 1 - (y + 0.5) / atlas.height;

            const uv = [[u0,v0], [u1,v0], [u1,v1], [u0,v1]];

            for (const j of [0,1,2,0,2,3]) {
                data.push(
                    ...sign.quad[j],
                    ...uv[j],
                    ...sign.normal,
                    i
                );
            }
        });

        const texture = gl.createTexture();

        gl.activeTexture(gl.TEXTURE0);
        gl.bindTexture(gl.TEXTURE_2D, texture);
        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);

        gl.texImage2D(
            gl.TEXTURE_2D, 0, gl.RGBA,
            gl.RGBA, gl.UNSIGNED_BYTE, atlas
        );

        gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, false);

        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);

        const vertex = `
            attribute vec3 position;
            attribute vec2 uv;
            attribute vec3 normal;
            attribute float number;
            uniform vec3 eye, forward, right, up;
            uniform float aspect;
            varying vec2 texcoord;
            varying float facing, index;

            void main() {
                vec3 d = position - eye;
                float z = dot(d, forward);
                float n = 0.05;
                float f = 250.0;

                gl_Position = vec4(
                    dot(d, right) * 1.45 / aspect,
                    dot(d, up) * 1.45,
                    ((f+n)/(f-n))*z - (2.0*f*n)/(f-n),
                    z
                );

                texcoord = uv;
                facing = dot(normal, -d);
                index = number;
            }
        `;

        const fragment = `
            precision mediump float;
            uniform sampler2D atlas;
            uniform float activeSign;
            varying vec2 texcoord;
            varying float facing, index;

            void main() {
                if (facing <= 0.0) discard;

                vec3 color = texture2D(atlas, texcoord).rgb;

                if (abs(index - activeSign) < 0.1) {
                    color = mix(
                        color,
                        vec3(0.96, 0.72, 0.22),
                        0.38
                    );
                }

                gl_FragColor = vec4(color, 1.0);
            }
        `;

        const program = gl.createProgram();

        for (const [type, source] of [
            [gl.VERTEX_SHADER, vertex],
            [gl.FRAGMENT_SHADER, fragment]
        ]) {
            const shader = gl.createShader(type);

            gl.shaderSource(shader, source);
            gl.compileShader(shader);

            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
                throw new Error(gl.getShaderInfoLog(shader));
            }

            gl.attachShader(program, shader);
        }

        gl.linkProgram(program);

        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
            throw new Error(gl.getProgramInfoLog(program));
        }

        const buffer = gl.createBuffer();

        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);

        gl.bufferData(
            gl.ARRAY_BUFFER,
            new Float32Array(data),
            gl.STATIC_DRAW
        );

        const attributes = [
            ["position", 3, 0], ["uv", 2, 12],
            ["normal", 3, 20], ["number", 1, 32]
        ].map(([name,size,offset]) => [
            gl.getAttribLocation(program, name), size, offset
        ]);

        const uniforms = {};

        for (const name of [
            "eye", "forward", "right", "up",
            "aspect", "atlas", "activeSign"
        ]) {
            uniforms[name] = gl.getUniformLocation(program, name);
        }

        return (camera, activeSign) => {
            gl.useProgram(program);
            gl.bindBuffer(gl.ARRAY_BUFFER, buffer);

            for (const [loc,size,offset] of attributes) {
                gl.enableVertexAttribArray(loc);

                gl.vertexAttribPointer(
                    loc, size, gl.FLOAT, false, 36, offset
                );
            }

            for (const key of ["eye","forward","right","up"]) {
                gl.uniform3fv(uniforms[key], camera[key]);
            }

            gl.uniform1f(uniforms.aspect, camera.aspect);

            gl.uniform1f(
                uniforms.activeSign,
                indices.get(activeSign) ?? -1
            );

            gl.activeTexture(gl.TEXTURE0);
            gl.bindTexture(gl.TEXTURE_2D, texture);
            gl.uniform1i(uniforms.atlas, 0);

            gl.drawArrays(gl.TRIANGLES, 0, data.length / 9);

            for (const [loc] of attributes) {
                gl.disableVertexAttribArray(loc);
            }
        };
    }

    globalThis.MorphWayfinding = {
        route,
        routePlan,
        nextWaypoint,
        target,
        guidance,
        createRenderer
    };
})();
