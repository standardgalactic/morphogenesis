# Variant contact sheets

The contact sheet runner explores an existing procedural family by
rendering a bounded set of thumbnail images. It does not export
Blender or GLB assets. Each tile identifies a generator, seed and
recipe, and contains the exact command required to export the
selected variant. All images and JSON links are local.

```sh
time timeout -k 2s 30s ./scripts/blender-run experiments/assets/contact_sheet.py \
    --family vessel --generator spiral_vase --seed 400 --count 8
```

Open the generated HTML sheet in a browser. In WSL:

```sh
explorer.exe "$(wslpath -w renders/variants/sheets/latest.html)"
```

The sheet has links to the individual PNG previews and recipe files.
The Export command disclosure shows the command for generating the
full asset and one standard-resolution preview of that specific recipe.
The recipe is also editable in a text editor. An edited recipe receives
a different identifier when executed by the variant runner.

A sheet can be created from a list of existing recipes rather than
sampling a family. Pass --recipe once for each JSON file, up to twelve.
Family, generator, seed and count cannot be combined with explicit
recipe inputs.

The default budget is eight 192-pixel-square previews, each with four
CPU samples and four threads. The maximum is twelve previews, 256
pixels square, and eight samples per image. The runner checks topology
and uses the existing preview setup. The image quality is deliberately
limited at this stage; the chosen design can be rendered separately
with more samples using variants.py.

The HTML file is written before rendering starts and updated atomically
after every successful image. Running the identical command resumes
the same sheet, reusing thumbnail files with the expected PNG header,
dimensions and end marker. This is a lightweight cache check, not a
complete PNG decoder. To regenerate the images after changing
generator or rendering code, pass --refresh. The preview cache is
shared with the variant renderer by recipe identifier, size and sample
count. Refresh the browser page to see progress during a longer run.

The generated sheet, recipes and PNG images remain in the ignored
manifests and renders directories. To make a permanent gallery, copy
chosen high-resolution renders to docs/gallery as before.

Run the independent contact-sheet tests:

```sh
time timeout -k 1s 5s python3 -m unittest discover -s tests -p test_contact_sheet.py -v
```
