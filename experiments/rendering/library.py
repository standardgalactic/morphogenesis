"""Build a lit corpus environment, optionally rendering one bounded preview."""

import argparse
import json
import sys

from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from morphogenesis.corpus.index import read_corpus
from morphogenesis.corpus.compiler import compile_corpus
from morphogenesis.corpus.realization import realize_corpus
from morphogenesis.viewer.scene import build_scene
from morphogenesis.rendering.plan import build_photometric_plan
from morphogenesis.backends.blender import save_blend
from morphogenesis.backends.photometric import realize_photometric_scene

import bpy


parser = argparse.ArgumentParser()

parser.add_argument("--index", default="examples/corpus/research.json")
parser.add_argument("--namespace", default="flyxion")
parser.add_argument("--room", default="entrance")
parser.add_argument("--render", action="store_true")
parser.add_argument("--semantic-order", action="store_true")

parser.add_argument("--width", type=int, default=320)
parser.add_argument("--height", type=int, default=200)
parser.add_argument("--samples", type=int, default=4)
parser.add_argument("--threads", type=int, default=4)

args = parser.parse_args(
    sys.argv[sys.argv.index("--") + 1:]
    if "--" in sys.argv else []
)

if not (
    32 <= args.width <= 1280
    and 32 <= args.height <= 720
    and 1 <= args.samples <= 64
    and 1 <= args.threads <= 16
):
    parser.error(
        "Preview resolution, sample or thread budget exceeded"
    )

start = perf_counter()

print("Compiling and realizing corpus...", flush=True)

compiled = compile_corpus(
    read_corpus(ROOT / args.index),
    namespace=args.namespace,
    semantic_order=args.semantic_order,
)

realized = realize_corpus(compiled)
scene = build_scene(realized)

print("Planning lighting and cameras...", flush=True)

plan = build_photometric_plan(realized, scene)

matches = [
    c for c in plan["cameras"]
    if args.room in (c["room"], c["title"])
]

if len(matches) != 1:
    parser.error(
        "Choose exactly one room: " + ", ".join(
            c["title"] for c in plan["cameras"]
        )
    )

camera = matches[0]

print(json.dumps(plan["statistics"], indent=2), flush=True)

print("Creating Blender scene...", flush=True)

cameras = realize_photometric_scene(scene, plan)

world = bpy.context.scene
world.camera = cameras[camera["room"]]

world.render.engine = "CYCLES"
world.cycles.device = "CPU"
world.cycles.samples = args.samples
world.cycles.use_denoising = False

world.cycles.max_bounces = 4
world.cycles.diffuse_bounces = 2

world.render.resolution_x = args.width
world.render.resolution_y = args.height
world.render.resolution_percentage = 100

world.render.threads_mode = "FIXED"
world.render.threads = args.threads

world.render.image_settings.file_format = "PNG"

world.world.use_nodes = True

world.world.node_tree.nodes["Background"].inputs[
    "Strength"
].default_value = 0.1

assets = ROOT / "assets" / "photometry"
renders = ROOT / "renders" / "photometry"
manifests = ROOT / "manifests" / "photometry"

for directory in (assets, renders, manifests):
    directory.mkdir(parents=True, exist_ok=True)

name = camera["room"]

world.render.filepath = str(
    renders / f"{name}-{args.width}x{args.height}-s{args.samples}.png"
)

(manifests / "plan.json").write_text(
    json.dumps(plan, indent=2) + "\n"
)

save_blend(assets / f"{name}.blend")

print(
    f"Scene prepared in {perf_counter()-start:.3f}s",
    flush=True,
)

if args.render:
    print(
        f"Rendering ONE image: {args.width}x{args.height}, "
        f"{args.samples} CPU samples, {args.threads} threads",
        flush=True,
    )

    tick = perf_counter()

    bpy.ops.render.render(write_still=True)

    print(
        f"Render completed in {perf_counter()-tick:.3f}s",
        flush=True,
    )

print(
    f"Total elapsed: {perf_counter()-start:.3f}s",
    flush=True,
)
