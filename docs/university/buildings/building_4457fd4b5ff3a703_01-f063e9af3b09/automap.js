"use strict";

(() => {
    const NS = "http://www.w3.org/2000/svg";

    function mapBounds(scene) {
        const boxes = [
            ...(scene.rooms || []).map(r => r.bounds),
            ...(scene.corridors || []).flatMap(c => c.parts || [c.bounds]),
        ].filter(b => Array.isArray(b) && b.length === 4 &&
            b.every(Number.isFinite) && b[2] >= b[0] && b[3] >= b[1]);
        if (!boxes.length) return [-5, -5, 10, 10];
        const xmin = Math.min(...boxes.map(b => b[0]));
        const ymin = Math.min(...boxes.map(b => b[1]));
        const xmax = Math.max(...boxes.map(b => b[2]));
        const ymax = Math.max(...boxes.map(b => b[3]));
        const pad = Math.max(1, .04*Math.max(xmax-xmin,ymax-ymin));
        // World +Y is up. SVG +Y is down.
        return [xmin-pad, -ymax-pad, xmax-xmin+2*pad, ymax-ymin+2*pad];
    }

    function playerTransform(x, y, yaw) {
        return `translate(${x} ${-y}) rotate(${yaw*180/Math.PI})`;
    }

    function create(svg, scene) {
        const bounds = mapBounds(scene);
        svg.setAttribute("viewBox", bounds.join(" "));
        svg.setAttribute("preserveAspectRatio", "xMidYMid meet");
        svg.replaceChildren();
        const elements = new Map();
        const labelSize = Math.min(1.15, Math.max(.48, Math.min(bounds[2],bounds[3])/35));
        const markerSize = Math.max(.55, Math.min(1.2, labelSize));

        function element(tag, attributes, parent=svg) {
            const node = document.createElementNS(NS,tag);
            for (const [key,value] of Object.entries(attributes)) node.setAttribute(key,value);
            parent.appendChild(node);
            return node;
        }

        function rectangle(box, klass, parent) {
            return element("rect", {
                x:box[0], y:-box[3], width:box[2]-box[0], height:box[3]-box[1],
                class:klass, "vector-effect":"non-scaling-stroke"
            }, parent);
        }

        for (const corridor of scene.corridors || []) {
            const group = element("g", {class:"map-corridor"});
            for (const box of corridor.parts || [corridor.bounds]) rectangle(box,"map-passage",group);
            elements.set(corridor.name,group);
        }
        for (const room of scene.rooms || []) {
            const group = element("g", {class:"map-room"});
            rectangle(room.bounds,"map-room-outline",group);
            elements.set(room.name,group);
            const title = element("title",{},group);
            title.textContent = room.title || room.name;
        }
        for (const item of scene.furnishings || []) rectangle(item.bounds,"map-furnishing",svg);
        // Labels drawn after all geometry. Keep the displayed label short;
        // each room's SVG title retains its full name.
        for (const room of scene.rooms || []) {
            const [a,b,c,d] = room.bounds;
            const title = room.title || room.name;
            const maxChars = Math.max(4,Math.floor((c-a)/(labelSize*.62)));
            const label = title.length > maxChars ? title.slice(0,maxChars-1)+"…" : title;
            const text = element("text",{
                x:(a+c)/2, y:-(b+d)/2, "font-size":labelSize,
                "text-anchor":"middle","dominant-baseline":"middle",class:"map-label"
            });
            text.textContent = label;
        }
        const player = element("g",{class:"map-player"});
        element("path",{
            d:`M 0 ${-markerSize} L ${markerSize*.66} ${markerSize*.7} L 0 ${markerSize*.35} L ${-markerSize*.66} ${markerSize*.7} Z`
        },player);
        let highlighted = new Set();
        let previousRoom = null;

        return function update(x,y,yaw,currentRoom,plan,destination) {
            player.setAttribute("transform",playerTransform(x,y,yaw));
            const next = new Set([...(plan?.path || []), ...(plan?.corridors || [])]);
            if (destination) next.add(destination);
            for (const name of highlighted) {
                if (!next.has(name)) elements.get(name)?.classList.remove("map-route");
            }
            for (const name of next) {
                if (!highlighted.has(name)) elements.get(name)?.classList.add("map-route");
            }
            highlighted = next;
            if (previousRoom !== currentRoom) {
                elements.get(previousRoom)?.classList.remove("map-current");
                elements.get(currentRoom)?.classList.add("map-current");
                previousRoom = currentRoom;
            }
        };
    }

    globalThis.MorphAutomap = {mapBounds,playerTransform,create};
})();
