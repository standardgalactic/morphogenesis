"use strict";

globalThis.MorphDirectory = (() => {
    const fold = value => String(value ?? "").normalize("NFKD")
        .replace(/\p{M}/gu, "").toLowerCase();

    function build(scene) {
        const wings = [];
        const byRoom = new Map();
        for (const gallery of scene.wing_plan?.galleries || []) {
            for (const wing of gallery.wings) {
                const entry = {
                    collection: wing.collection,
                    gallery: gallery.name,
                    side: wing.side,
                    count: 0
                };
                wings.push(entry);
                for (const room of wing.rooms) byRoom.set(room, entry);
            }
        }
        const rooms = new Map(scene.rooms.map(room => [room.name, room.title]));
        const rows = scene.documents.map(doc => {
            const wing = byRoom.get(doc.room);
            if (wing) wing.count++;
            const text = fold([
                doc.title, ...(doc.categories || []), ...(doc.tags || []),
                doc.description, wing?.collection, rooms.get(doc.room)
            ].join(" "));
            return {doc, wing, text};
        });

        function page({query="", collection="", scope="all", room, shelf,
                       offset=0, reveal=null} = {}) {
            const terms = fold(query).split(/\s+/).filter(Boolean);
            const matches = rows.filter(row => {
                if (collection && row.wing?.collection !== collection) return false;
                if (scope !== "all" && (!room || row.doc.room !== room)) return false;
                if (scope === "shelf" && (!shelf || row.doc.furnishing !== shelf)) return false;
                return terms.every(term => row.text.includes(term));
            });
            const size = 100;
            const index = reveal ? matches.findIndex(row => row.doc.identifier === reveal) : -1;
            const position = index >= 0 ? index : offset;
            const start = size * Math.floor(Math.max(0, Math.min(position, matches.length-1))/size);
            return {
                start, total: matches.length,
                items: matches.slice(start, start+size).map(row => row.doc)
            };
        }
        return {wings, byRoom, page};
    }
    return {build};
})();
