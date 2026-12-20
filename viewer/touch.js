"use strict";

(() => {
    function heldKeys() {
        const pointers = new Map();
        return {
            press(id,key) { pointers.set(id,key); },
            release(id) { pointers.delete(id); },
            clear() { pointers.clear(); },
            has(key) { return [...pointers.values()].includes(key); },
        };
    }

    function dragState(x,y) {
        return {startX:x,startY:y,lastX:x,lastY:y,dragged:false};
    }

    function dragStep(state,x,y,threshold=8) {
        if (!state.dragged && Math.hypot(x-state.startX,y-state.startY)>=threshold) {
            state.dragged = true;
        }
        const delta = state.dragged ? [x-state.lastX,y-state.lastY] : [0,0];
        state.lastX=x;
        state.lastY=y;
        return delta;
    }

    globalThis.MorphTouch = {heldKeys,dragState,dragStep};
})();
