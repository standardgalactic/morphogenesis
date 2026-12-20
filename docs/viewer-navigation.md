# Viewer Navigation

The library viewer provides keyboard and mouse navigation, a collapsible
directory, a vector floor plan and touch navigation. These are client-side
features; they do not change the architecture, collision model or document
identities.

## Canvas controls

On desktop, the Directory button hides or restores the side panel. The
Map button presents a floor plan fitted to the entire exported scene.
Keyboard shortcuts B and M work while the scene canvas has focus. The
map shows the actual room and passage rectangles (including routed
corridor parts), furniture outlines, the player position and heading,
the current room, and the existing selected-document route. It is a
read-only overview, not a teleportation interface. Movement is paused
while the map is open.

On a narrow or coarse-pointer display, the directory initially stays
closed so the canvas occupies the screen. Hold the four on-screen
arrows for forward/backward/strafe movement. Drag on the canvas to
rotate the view, and tap a nearby book or use Inspect in the crosshair.
The same collision sweep used by keyboard movement governs touch
movement. Releasing or canceling a pointer, opening the map or
inspection dialog, or leaving the window clears relevant controls.

## LaTeX titles

The acquisition extractor now handles common title-page decoration such
as font-size declarations, color and rule commands, vertical spacing,
manual line breaks, and their dimensional arguments. It retains the
title's words and known textual wrappers, without executing TeX. Unknown
commands are preserved where possible rather than guessing at mathematical
meaning. Abstract extraction is unchanged. Explicit selection titles
still take precedence over automatic extraction.

To update an already exported corpus, rerun acquisition from the
reviewed selection and regenerate the viewer scene. Alternatively,
explicitly curate an individual title in the selection JSON. Source
documents are not edited.

## Local regression checks

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_title_extraction.py -v
time timeout -k 1s 5s node tests/test_automap_touch.js
node --check viewer/viewer.js
```

The Node tests exercise map coordinates and route highlighting with a
small DOM double, as well as the touch input state. Check actual touch
gestures, sidebar scrolling and the WebGL viewport on the target device.

When copying the viewer to a local campus test directory or the Pages
library, copy the updated index.html, viewer.js, automap.js and touch.js
together. The scene remains a separate generated artifact. Review
corpus metadata before copying any newly generated scene to a public
directory.
