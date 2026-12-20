"use strict";

(() => {
    const scene = globalThis.MORPHOGENESIS_SCENE;
    const collision = globalThis.MorphCollision;
    const wayfinding = globalThis.MorphWayfinding;
    const inspection = globalThis.MorphInspection;
    const discovery = globalThis.MorphDiscovery;
    const $ = id => document.getElementById(id);

    if (!scene || !collision || !wayfinding || !inspection) {
        $("error").textContent = "Scene missing. Run the scene exporter.";
        return;
    }

    const campus = scene.campus || null;
    if (campus) globalThis.MorphCampus.restoreOutside(scene, window.location.search);
    else if (globalThis.MORPHOGENESIS_CAMPUS_BUILDING) {
        globalThis.MorphCampus.installReturn(scene, globalThis.MORPHOGENESIS_CAMPUS_BUILDING);
    }
    const exitAt = () => globalThis.MorphCampus.exitNear(scene, x, y);
    const entranceAt = () => globalThis.MorphCampus.nearest(campus, x, y);
    const canvas = $("view");
    const gl = canvas.getContext("webgl", { antialias: true });

    if (!gl) {
        $("error").textContent = "WebGL is unavailable in this browser.";
        return;
    }

    const vertexShader = `
        attribute vec3 position;
        attribute vec3 color;
        attribute float bookIndex;
        uniform float selectedBook;
        varying vec3 surfaceColor;

        uniform vec3 eye;
        uniform vec3 forward;
        uniform vec3 right;
        uniform vec3 up;
        uniform float aspect;

        void main() {
            vec3 d = position - eye;

            float x = dot(d, right);
            float y = dot(d, up);
            float z = dot(d, forward);

            float n = 0.05;
            float f = 250.0;
            float scale = 1.45;

            gl_Position = vec4(
                x * scale / aspect,
                y * scale,
                ((f+n)/(f-n))*z - (2.0*f*n)/(f-n),
                z
            );

            surfaceColor = color;

            if (selectedBook >= 0.0 && abs(bookIndex - selectedBook) < 0.1) {
                surfaceColor = mix(color, vec3(1.0, 0.77, 0.24), 0.63);
            }
        }
    `;

    const fragmentShader = `
        precision mediump float;
        varying vec3 surfaceColor;

        void main() {
            gl_FragColor = vec4(surfaceColor, 1.0);
        }
    `;

    function shader(type, source) {
        const result = gl.createShader(type);
        gl.shaderSource(result, source);
        gl.compileShader(result);

        if (!gl.getShaderParameter(result, gl.COMPILE_STATUS)) {
            throw new Error(gl.getShaderInfoLog(result));
        }

        return result;
    }

    const program = gl.createProgram();

    gl.attachShader(program, shader(gl.VERTEX_SHADER, vertexShader));
    gl.attachShader(program, shader(gl.FRAGMENT_SHADER, fragmentShader));
    gl.linkProgram(program);

    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
        $("error").textContent = gl.getProgramInfoLog(program);
        return;
    }

    gl.useProgram(program);

    const data = [];
    const bookIndices = new Map(
        (scene.books || []).map((b, i) => [b.identifier, i])
    );

    for (const mesh of scene.meshes) {
        for (const triangle of mesh.triangles) {
            const [a, b, c] = triangle.map(i => mesh.vertices[i]);

            const u = b.map((v, i) => v - a[i]);
            const v = c.map((v, i) => v - a[i]);

            const normal = [
                u[1]*v[2] - u[2]*v[1],
                u[2]*v[0] - u[0]*v[2],
                u[0]*v[1] - u[1]*v[0]
            ];

            const length = Math.hypot(...normal) || 1;
            const [nx, ny, nz] = normal.map(x => x / length);

            let base;

            if (mesh.color) {
                base = mesh.color;
            } else if (mesh.kind === "furnishing") {
                base = [0.64, 0.42, 0.22];
            } else if (nz > 0.5) {
                base = [0.34, 0.37, 0.34];
            } else if (nz < -0.5) {
                base = [0.61, 0.65, 0.61];
            } else {
                base = [0.70, 0.76, 0.71];
            }

            const light = 0.68 + 0.32 *
                Math.abs(0.5*nx + 0.6*ny + 0.6*nz);

            const color = base.map(x => x * light);

            for (const point of [a, b, c]) {
                data.push(...point, ...color, bookIndices.get(mesh.entity) ?? -1);
            }
        }
    }

    const buffer = gl.createBuffer();

    gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    gl.bufferData(
        gl.ARRAY_BUFFER,
        new Float32Array(data),
        gl.STATIC_DRAW
    );

    const attributes = [
        ["position", 3, 0], ["color", 3, 12], ["bookIndex", 1, 24]
    ].map(([name, size, offset]) => [
        gl.getAttribLocation(program, name), size, offset
    ]);

    function bindGeometry() {
        gl.useProgram(program);
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);

        for (const [loc, size, offset] of attributes) {
            gl.enableVertexAttribArray(loc);
            gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 28, offset);
        }
    }

    const drawSigns = wayfinding.createRenderer(
        gl, scene.wayfinding?.signs || []
    );

    const uniforms = {};

    for (const name of ["eye", "forward", "right", "up", "aspect", "selectedBook"]) {
        uniforms[name] = gl.getUniformLocation(program, name);
    }

    gl.enable(gl.DEPTH_TEST);
    gl.clearColor(...(campus ? [0.53,0.67,0.78,1] : [0.05,0.08,0.06,1]));

    let x = scene.spawn.position[0];
    let y = scene.spawn.position[1];
    let yaw = scene.spawn.yaw;
    let pitch = 0;

    let currentRoom = null;
    let lastRoom = "entrance";
    let nearbyShelf = null;
    let selected = null;

    const keys = new Set();
    const touchKeys = globalThis.MorphTouch.heldKeys();
    const touchButtons = [...document.querySelectorAll("[data-key]")];
    const sidebar = $("sidebar");
    const mapPanel = $("automap-panel");
    const mobile = window.matchMedia("(max-width: 730px), (pointer: coarse)");
    const updateMap = globalThis.MorphAutomap.create($("automap"), scene);
    let drag = null;
    let lastTouch = -Infinity;

    function clearControls() {
        keys.clear();
        touchKeys.clear();
        drag = null;
        for (const button of touchButtons) button.classList.remove("held");
    }

    function setSidebar(open) {
        sidebar.hidden = !open;
        sidebar.closest("main").classList.toggle("sidebar-closed", !open);
        $("toggle-sidebar").setAttribute("aria-expanded", String(open));
        $("toggle-sidebar").textContent = open ? "Hide directory" : "Directory";
    }

    function setMap(open) {
        clearControls();
        mapPanel.hidden = !open;
        $("toggle-map").setAttribute("aria-expanded", String(open));
        $("toggle-map").textContent = open ? "Close map" : "Map";
        if (open) {
            if (document.pointerLockElement === canvas) document.exitPointerLock();
            if (mobile.matches) setSidebar(false);
        }
        canvas.focus();
    }

    setSidebar(!campus && !mobile.matches);
    if (campus) {
        $("toggle-sidebar").hidden = true;
        $("campus-directory").hidden = false;
        $("campus-directory").addEventListener("click", () => window.location.assign("../index.html"));
        $("campus-enter").addEventListener("click", enterCampus);
        $("touch-inspect").textContent = "Enter";
        canvas.setAttribute("aria-label", "Explorable university campus");
    }

    if (scene.campusExit) {
        $("campus-enter").textContent = "Exit to campus";
        $("campus-enter").addEventListener("click", leaveCampus);
    }
    function leaveCampus() {
        if (!exitAt() || !mapPanel.hidden || dialog.open) return;
        clearControls();
        window.location.assign(scene.campusExit.href);
    }

    function enterCampus() {
        if (!campus || !mapPanel.hidden) return;
        const entrance = entranceAt();
        if (entrance && globalThis.MorphCampus.validHref(entrance.href)) {
            clearControls();
            window.location.assign(entrance.href);
        }
    }
    $("toggle-sidebar").addEventListener("click", () => {
        if (sidebar.hidden && mobile.matches && !mapPanel.hidden) setMap(false);
        setSidebar(sidebar.hidden);
        canvas.focus();
    });
    $("toggle-map").addEventListener("click", () => setMap(mapPanel.hidden));

    const pickBook = campus ? () => null : inspection.createPicker(scene);
    const dialog = $("book-inspector");

    let lastInspection = -Infinity;

    function inspectTarget(direction = inspection.screenRay(yaw, pitch, 0, 0, 1)) {
        if (!direction) return null;

        const hit = pickBook([x, y, scene.spawn.eye_height], direction);
        return hit ? documents.get(hit.identifier) : null;
    }

    function inspectClick(event) {
        if (document.pointerLockElement === canvas) return inspectTarget();

        const rect = canvas.getBoundingClientRect();
        if (!rect.width || !rect.height) return null;

        const ndcX = 2 * (event.clientX - rect.left) / rect.width - 1;
        const ndcY = 1 - 2 * (event.clientY - rect.top) / rect.height;

        // Match the aspect ratio and projection used by the current frame.
        const aspect = canvas.width / canvas.height;
        return inspectTarget(inspection.screenRay(yaw, pitch, ndcX, ndcY, aspect));
    }

    function refreshInspection(now) {
        if (now - lastInspection < 100) return;

        lastInspection = now;

        const doc = dialog.open ? null : inspectTarget();

        $("looked-at").hidden = !doc;
        $("looked-title").textContent = doc?.title || "";
    }

    function openInspection(doc = inspectTarget()) {
        if (campus) { enterCampus(); return; }
        if (exitAt() && !dialog.open && mapPanel.hidden) { leaveCampus(); return; }
        if (!doc || dialog.open) return;

        clearControls();

        if (document.pointerLockElement === canvas) {
            document.exitPointerLock();
        }

        $("inspection-title").textContent = doc.title;

        $("inspection-location").textContent =
            wingLocation(doc) + roomTitle(doc.room) + " / " +
            doc.furnishing.replaceAll("_"," ");

        $("inspection-summary").textContent =
            doc.description ||
            "No summary has been supplied for this document.";

        $("inspection-tags").textContent =
            [...doc.categories, ...doc.tags].join(" · ");

        const source = $("inspection-source");

        source.replaceChildren();

        try {
            const url = new URL(doc.source);

            if (!["http:", "https:"].includes(url.protocol)) {
                throw new Error("Unsupported source");
            }

            const link = document.createElement("a");

            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Open source document";

            source.appendChild(link);

        } catch {
            source.textContent = doc.source || "No source URL.";
        }

        renderRelated("inspection-related", doc);
        $("looked-at").hidden = true;

        dialog.showModal();
    }

    dialog.addEventListener("close", () => canvas.focus());

    const rooms = new Map(scene.rooms.map(r => [r.name, r]));
    const roomTitle = name => rooms.get(name)?.title || name;

    const documents = new Map(
        scene.documents.map(d => [d.identifier, d])
    );

    const routeMode = () => $("route-mode").value === "hops" ? "hops" : "distance";
    const semanticCorridors = new Set(
        (scene.semantic_connectivity?.accepted || []).map(link => link.corridor)
    );

    function refreshRoute() {
        const doc = documents.get(selected);
        $("route-metrics").textContent = "";

        if (!doc) {
            $("route").textContent = "No destination selected.";
            return;
        }

        if (currentRoom === doc.room) {
            $("route").textContent =
                `Destination room reached. Shelf: ${doc.furnishing}`;
            return;
        }

        const plan = wayfinding.routePlan(scene.navigation, lastRoom, doc.room, routeMode());

        if (!plan) {
            $("route").textContent = "No admissible room-level route.";
            return;
        }

        $("route").textContent =
            (currentRoom ? "" : "From last room: ") +
            plan.path.map(roomTitle).join(" → ");

        const count = plan.corridors.filter(name => semanticCorridors.has(name)).length;
        const estimate = plan.distance === null
            ? "Distance unavailable"
            : `~${plan.distance.toFixed(1)} m (room-center estimate)`;
        $("route-metrics").textContent =
            `${plan.hops} passage${plan.hops === 1 ? "" : "s"} · ${estimate}` +
            (count ? ` · ${count} semantic connection${count === 1 ? "" : "s"}` : "");
    }

    const directory = globalThis.MorphDirectory.build(scene);
    const wingSelect = $("wing");
    for (const wing of directory.wings) {
        const label = wing.collection + " (" + wing.count + ") · " +
            roomTitle(wing.gallery) + " / " + wing.side;
        wingSelect.add(new Option(label, wing.collection));
    }
    wingSelect.hidden = !directory.wings.length;
    let offset = 0;

    function refreshDirectory(reveal = null) {
        const page = directory.page({
            query: $("search").value, collection: wingSelect.value,
            scope: $("scope").value, room: currentRoom, shelf: nearbyShelf,
            offset, reveal
        });
        offset = page.start;
        const list = $("documents");
        list.replaceChildren();
        for (const doc of page.items) {
            const option = new Option(doc.title, doc.identifier);
            option.title = doc.title + " · " + roomTitle(doc.room);
            list.add(option);
        }
        list.value = selected || "";
        const end = offset + page.items.length;
        $("matches").textContent = page.total
            ? (offset + 1) + "–" + end + " of " + page.total + " matches"
            : "No matches";
        $("pages").hidden = page.total <= 100;
        $("previous").disabled = offset === 0;
        $("next").disabled = end >= page.total;
    }

    function resetDirectory() {
        offset = 0;
        refreshDirectory();
    }

    function wingLocation(doc) {
        const wing = directory.byRoom.get(doc.room);
        return wing ? roomTitle(wing.gallery) + " / " + wing.side + " wing · " : "";
    }

    function renderRelated(id, doc) {
        const section = $(id);
        if (!section || !discovery) return;

        const entries = doc
            ? discovery.related(scene, doc.identifier, documents)
            : [];
        const count = discovery.render(
            section.querySelector(".related-list"),
            entries,
            roomTitle,
            navigateRelated
        );

        section.hidden = count === 0;
    }

    function navigateRelated(identifier) {
        const doc = documents.get(identifier);
        if (!doc) return;

        // Keep the destination visible even when the old scope or query
        // would exclude it.
        $("scope").value = "all";
        $("search").value = "";
        wingSelect.value = "";
        selectDocument(identifier);
        refreshDirectory(identifier);

        if (dialog.open) dialog.close();
        canvas.focus();
    }

    function showDocument() {
        selectDocument($("documents").value || null);
    }

    function selectDocument(identifier) {
        selected = identifier;
        const doc = documents.get(selected);
        $("inspect-selected").disabled = !doc;

        if (!doc) {
            $("details").textContent = "Select a document from the directory.";
            $("source").replaceChildren();
            renderRelated("directory-related", null);
            refreshRoute();
            return;
        }

        $("details").textContent =
            `${doc.title}\nRoom: ${wingLocation(doc)}${roomTitle(doc.room)}\nShelf: ${doc.furnishing}`;

        const book = (scene.books || []).find(
            b => b.identifier === doc.identifier &&
                 b.room === doc.room && b.furnishing === doc.furnishing
        );

        if (book) $("details").textContent += `\nTier: ${book.tier} (from floor)`;

        $("details").style.whiteSpace = "pre-line";
        $("source").replaceChildren();

        try {
            const url = new URL(doc.source);
            if (!["https:", "http:"].includes(url.protocol)) {
                throw new Error("Unsupported source");
            }

            const link = document.createElement("a");
            link.href = url.href;
            link.target = "_blank";
            link.rel = "noopener noreferrer";
            link.textContent = "Open source document";

            $("source").appendChild(link);
        } catch {
            $("source").textContent = doc.source || "No source URL.";
        }

        renderRelated("directory-related", doc);
        refreshRoute();
    }

    function distanceToBox(b) {
        return Math.hypot(
            Math.max(b[0] - x, 0, x - b[2]),
            Math.max(b[1] - y, 0, y - b[3])
        );
    }

    function updateLocation() {
        const room = scene.rooms.find(
            r => collision.contains(r.bounds, x, y)
        );

        const name = room?.name || null;

        if (name) lastRoom = name;

        const candidates = scene.furnishings
            .filter(f => f.room === name)
            .sort((a, b) => distanceToBox(a.bounds) - distanceToBox(b.bounds));

        const shelf = candidates[0];
        const near = shelf && distanceToBox(shelf.bounds) < 1.5
            ? shelf.name : null;

        if (name !== currentRoom || near !== nearbyShelf) {
            currentRoom = name;
            nearbyShelf = near;
            if ($("scope").value !== "all") resetDirectory();
            refreshRoute();
        }

        $("location").textContent =
            room ? room.title + (near ? ` / ${near}` : "") : campus ? "University grounds" : "Passage";

        $("coordinates").textContent =
            `X ${x.toFixed(2)} · Y ${y.toFixed(2)}`;
    }

    function move(dx, dy) {
        if (collision.canSweep(scene.collision, [x, y], [x + dx, y])) {
            x += dx;
        }

        if (collision.canSweep(scene.collision, [x, y], [x, y + dy])) {
            y += dy;
        }
    }

    $("search").addEventListener("input", resetDirectory);
    $("scope").addEventListener("change", resetDirectory);
    wingSelect.addEventListener("change", resetDirectory);
    $("previous").addEventListener("click", () => {
        offset -= 100;
        refreshDirectory();
    });
    $("next").addEventListener("click", () => {
        offset += 100;
        refreshDirectory();
    });
    $("route-mode").addEventListener("change", refreshRoute);
    $("documents").addEventListener("change", showDocument);
    $("inspect-selected").addEventListener("click", () => {
        openInspection(documents.get(selected) || null);
    });

    $("reset").addEventListener("click", () => {
        [x, y] = scene.spawn.position;
        yaw = scene.spawn.yaw;
        pitch = 0;
        lastRoom = "entrance";
        canvas.focus();
    });

    const controls = new Set([
        "w", "a", "s", "d",
        "arrowleft", "arrowright",
        "arrowup", "arrowdown"
    ]);

    const lookAliases = {j:"arrowleft", k:"arrowdown", l:"arrowup", ";":"arrowright"};
    const controlKey = key => lookAliases[key.toLowerCase()] || key.toLowerCase();

    canvas.addEventListener("keydown", e => {
        const key = controlKey(e.key);

        if (key === "m" || key === "b") {
            e.preventDefault();
            if (!e.repeat) {
                if (key === "m") setMap(mapPanel.hidden);
                else if (!campus) {
                    if (sidebar.hidden && mobile.matches && !mapPanel.hidden) setMap(false);
                    setSidebar(sidebar.hidden);
                }
            }
            return;
        }
        if (key === "escape" && !mapPanel.hidden) {
            setMap(false);
            return;
        }
        if (!mapPanel.hidden) return;

        if (key === "enter") {
            e.preventDefault();

            if (!e.repeat) openInspection();

            return;
        }

        if (!controls.has(key)) return;

        keys.add(key);
        e.preventDefault();
    });

    window.addEventListener("keyup", e => {
        keys.delete(controlKey(e.key));
    });

    window.addEventListener("blur", clearControls);
    canvas.addEventListener("blur", () => keys.clear());
    document.addEventListener("visibilitychange", () => {
        if (document.hidden) clearControls();
    });

    for (const button of touchButtons) {
        const release = e => {
            touchKeys.release(e.pointerId);
            button.classList.toggle("held", touchKeys.has(button.dataset.key));
        };
        button.addEventListener("pointerdown", e => {
            if (dialog.open || !mapPanel.hidden) return;
            e.preventDefault();
            button.setPointerCapture(e.pointerId);
            touchKeys.press(e.pointerId, button.dataset.key);
            button.classList.add("held");
        });
        button.addEventListener("pointerup", release);
        button.addEventListener("pointercancel", release);
        button.addEventListener("lostpointercapture", release);
        // Keyboard accessibility: buttons can also be held with space/enter.
        button.addEventListener("keydown", e => {
            if (![" ", "Enter"].includes(e.key) || dialog.open || !mapPanel.hidden) return;
            e.preventDefault();
            touchKeys.press(button.dataset.key, button.dataset.key);
            button.classList.add("held");
        });
        button.addEventListener("keyup", e => {
            if ([" ", "Enter"].includes(e.key)) {
                touchKeys.release(button.dataset.key);
                button.classList.toggle("held", touchKeys.has(button.dataset.key));
            }
        });
        button.addEventListener("blur", () => {
            touchKeys.release(button.dataset.key);
            button.classList.toggle("held", touchKeys.has(button.dataset.key));
        });
    }

    $("touch-inspect").addEventListener("click", () => openInspection());
    canvas.addEventListener("pointerdown", e => {
        if (e.pointerType !== "touch" || dialog.open || !mapPanel.hidden || drag) return;
        e.preventDefault();
        lastTouch = performance.now();
        canvas.setPointerCapture(e.pointerId);
        drag = {id:e.pointerId,state:globalThis.MorphTouch.dragState(e.clientX,e.clientY)};
    });

    canvas.addEventListener("pointermove", e => {
        if (!drag || drag.id !== e.pointerId) return;
        const [dx,dy] = globalThis.MorphTouch.dragStep(drag.state,e.clientX,e.clientY);
        yaw += dx*.005;
        pitch -= dy*.005;
        pitch = Math.max(-1.3,Math.min(1.3,pitch));
    });

    canvas.addEventListener("pointerup", e => {
        if (!drag || drag.id !== e.pointerId) return;
        lastTouch = performance.now();
        const tapped = !drag.state.dragged &&
            Math.hypot(e.clientX-drag.state.startX,e.clientY-drag.state.startY)<8;
        drag = null;
        if (tapped) {
            const doc = inspectClick(e);
            if (doc) openInspection(doc);
        }
    });
    for (const name of ["pointercancel","lostpointercapture"]) {
        canvas.addEventListener(name,e => {
            if (drag?.id === e.pointerId) drag = null;
        });
    }


    canvas.addEventListener("click", event => {
        if (dialog.open || !mapPanel.hidden || event.pointerType === "touch" ||
            performance.now()-lastTouch<700) return;

        canvas.focus();
        const doc = inspectClick(event);

        if (doc) {
            openInspection(doc);
            return;
        }

        // Clicking empty space captures the mouse. Clicking a book never does.
        if (document.pointerLockElement === canvas) return;

        try {
            canvas.requestPointerLock?.()?.catch?.(() => {});
        } catch {}
    });

    document.addEventListener("mousemove", e => {
        if (document.pointerLockElement !== canvas || !mapPanel.hidden) return;

        yaw += e.movementX * 0.0025;
        pitch -= e.movementY * 0.0025;
    });

    $("statistics").textContent =
        `${scene.statistics.rooms} rooms · ` +
        `${scene.statistics.documents} documents`;

    function draw() {
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        const width = Math.max(1, Math.round(canvas.clientWidth * ratio));
        const height = Math.max(1, Math.round(canvas.clientHeight * ratio));

        if (canvas.width !== width || canvas.height !== height) {
            canvas.width = width;
            canvas.height = height;
        }

        gl.viewport(0, 0, width, height);
        gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);

        const cp = Math.cos(pitch);
        const sp = Math.sin(pitch);
        const cy = Math.cos(yaw);
        const sy = Math.sin(yaw);

        bindGeometry();

        gl.uniform1f(uniforms.selectedBook, bookIndices.get(selected) ?? -1);
        gl.uniform3f(uniforms.eye, x, y, scene.spawn.eye_height);
        gl.uniform3f(uniforms.forward, sy*cp, cy*cp, sp);
        gl.uniform3f(uniforms.right, cy, -sy, 0);
        gl.uniform3f(uniforms.up, -sy*sp, -cy*sp, cp);
        gl.uniform1f(uniforms.aspect, width / height);

        gl.drawArrays(gl.TRIANGLES, 0, data.length / 7);

        for (const [loc] of attributes) gl.disableVertexAttribArray(loc);

        const passage = scene.corridors.find(c =>
            (c.parts || [c.bounds]).some(box => collision.contains(box, x, y))
        );

        const target = wayfinding.target(
            scene, documents.get(selected), currentRoom, lastRoom, passage?.name, [x, y], routeMode()
        );

        if (campus) {
            const entrance = entranceAt();
            const button = $("campus-enter");
            const ready = entrance && globalThis.MorphCampus.validHref(entrance.href);
            button.hidden = !entrance || !mapPanel.hidden;
            button.disabled = !ready;
            $("guidance").textContent = entrance
                ? entrance.title + " · " + entrance.books + " books · " +
                  (ready ? "Enter or tap Enter building" : "Interior not built")
                : "Follow the avenue to a building entrance.";
        } else {
            const atExit = exitAt();
            if (scene.campusExit) {
                $("campus-enter").hidden = !atExit || !mapPanel.hidden || dialog.open;
                $("touch-inspect").textContent = atExit ? "Exit" : "Inspect";
            }
            $("guidance").textContent = atExit
                ? "Exit to campus · Enter or tap Exit to campus"
                : wayfinding.guidance(target, x, y, yaw);
        }

        drawSigns({
            eye: [x, y, scene.spawn.eye_height],
            forward: [sy*cp, cy*cp, sp],
            right: [cy, -sy, 0],
            up: [-sy*sp, -cy*sp, cp],
            aspect: width / height
        }, target?.sign);
    }

    let previous = performance.now();

    function frame(now) {
        const dt = Math.min(0.05, (now - previous) / 1000);
        previous = now;

        yaw += (
            Number(keys.has("arrowright")) -
            Number(keys.has("arrowleft"))
        ) * dt * 1.8;

        pitch += (
            Number(keys.has("arrowup")) -
            Number(keys.has("arrowdown"))
        ) * dt * 1.5;

        pitch = Math.max(-1.3, Math.min(1.3, pitch));

        const held = key => keys.has(key) || touchKeys.has(key);
        const forward = Number(held("w")) - Number(held("s"));
        const sideways = Number(held("d")) - Number(held("a"));

        const magnitude = Math.hypot(forward, sideways);

        if (magnitude && mapPanel.hidden && !dialog.open) {
            const speed = 2.6 * dt / magnitude;

            move(
                (Math.sin(yaw)*forward + Math.cos(yaw)*sideways) * speed,
                (Math.cos(yaw)*forward - Math.sin(yaw)*sideways) * speed
            );
        }

        updateLocation();
        if (!mapPanel.hidden) {
            const doc = documents.get(selected);
            const plan = doc ? wayfinding.routePlan(scene.navigation,lastRoom,doc.room,routeMode()) : null;
            updateMap(x,y,yaw,currentRoom,plan,doc?.room);
            $("looked-at").hidden = true;
        } else {
            refreshInspection(now);
        }
        draw();

        requestAnimationFrame(frame);
    }

    refreshDirectory();
    refreshRoute();
    canvas.focus();

    requestAnimationFrame(frame);
})();
