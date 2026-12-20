"use strict";

(() => {
    function related(scene, identifier, documents) {
        const entries = scene.discovery?.neighbors?.[identifier];

        if (!Array.isArray(entries)) return [];

        return entries.slice(0, 12).flatMap(entry => {
            const target = documents.get(entry.identifier);

            if (!target || target.identifier === identifier) return [];

            return [{ ...entry, document: target }];
        });
    }

    function evidenceLabel(entry) {
        const labels = [];
        if (entry.references) labels.push("References");
        if (entry.referenced_by) labels.push("Referenced by");

        if (Number.isFinite(entry.lexical_similarity)) {
            labels.push(`Lexical affinity ${entry.lexical_similarity.toFixed(3)}`);
        }

        return labels.join(" · ");
    }

    function render(list, entries, roomTitle, navigate) {
        list.replaceChildren();

        for (const entry of entries) {
            const button = list.ownerDocument.createElement("button");
            button.type = "button";
            button.className = "related-document";
            button.dataset.relatedId = entry.identifier;

            const title = list.ownerDocument.createElement("span");
            title.textContent = entry.document.title;

            const detail = list.ownerDocument.createElement("small");
            detail.textContent = [
                roomTitle(entry.document.room),
                evidenceLabel(entry)
            ].filter(Boolean).join(" · ");

            button.append(title, detail);
            button.addEventListener("click", () => navigate(entry.identifier));
            list.appendChild(button);
        }

        return entries.length;
    }

    globalThis.MorphDiscovery = {related, evidenceLabel, render};
})();
