"""Export a walkable schematic campus from an existing campus manifest."""
import argparse
import json
import re
import shutil
import tempfile
from pathlib import Path
from time import perf_counter

from .planning import Building
from .__main__ import hub, viewer_files
from .returns import refresh_returns

ID = re.compile(r"building_[0-9a-f]{16}_[0-9]{2}")
REV = re.compile(r"[0-9a-f]{12}")
COLORS = [(0.75, 0.69, 0.55), (0.58, 0.68, 0.71),
          (0.71, 0.60, 0.48), (0.70, 0.72, 0.65),
          (0.64, 0.57, 0.52), (0.54, 0.65, 0.68),
          (0.70, 0.66, 0.57)]
FACES = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]


def load_plan(root):
    path = root / "campus.json"
    if path.stat().st_size > 4 * 1024 * 1024:
        raise ValueError("Campus manifest exceeds 4 MiB")
    plan = json.loads(path.read_text(encoding="utf-8"))
    if plan.get("schema_version") != 1:
        raise ValueError("Unsupported campus schema")
    buildings = [Building(**record) for record in plan["buildings"]]
    revisions = plan["revisions"]
    if not 1 <= len(buildings) <= 32:
        raise ValueError("Campus exterior supports 1–32 plots")
    ids = set()
    for i, b in enumerate(buildings):
        if (not ID.fullmatch(b.identifier) or b.identifier in ids or
                not REV.fullmatch(revisions[b.identifier])):
            raise ValueError("Invalid or duplicate building identity")
        # This exporter realizes the current planner's prescribed layout.
        if (b.x, b.y, b.width, b.depth) != (-10. if i % 2 == 0 else 10.,
                                           20. * (i // 2), 12., 16.):
            raise ValueError("Unsupported campus plot arrangement")
        ids.add(b.identifier)
    return buildings, revisions


def exterior_scene(root, buildings, revisions):
    meshes, rooms, corridors, entrances, signs, obstacles = [], [], [], [], [], []
    ground = [-21, -12, 21, max(b.y for b in buildings) + 12]

    def box(name, bounds, z0, z1, color):
        a, b, c, d = bounds
        vertices = [[x, y, z] for z in (z0, z1)
                    for x, y in ((a,b),(c,b),(c,d),(a,d))]
        meshes.append(dict(name=name, kind="architecture", color=color,
                           vertices=vertices, triangles=FACES))

    def path(name, bounds):
        corridors.append(dict(name=name, bounds=bounds))
        box(name, bounds, 0, .025, (.66,.64,.56))

    box("grounds", ground, -.15, 0, (.34,.48,.30))
    path("central_avenue", [-2, ground[1], 2, ground[3]])
    for i, b in enumerate(buildings):
        name = b.identifier
        x, y = b.x, b.y
        a, c = x-6, x+6
        bounds = [a,y-8,c,y+8]
        rooms.append(dict(name=name,title=b.title,center=[x,y,0],bounds=bounds))
        facing = 1 if x < 0 else -1
        wall = c if x < 0 else a
        # The full solid exterior is an obstacle; entrances transition to
        # independent interior scenes rather than pretending to be openings.
        obstacles.append([a-.15,y-8-.15,c+.15,y+8+.15])
        approach = wall+facing*1.1
        avenue_edge = -2 if x < 0 else 2
        path(name+"_walk", [min(avenue_edge,wall),y-1.4,max(avenue_edge,wall),y+1.4])
        box(name, bounds, 0, 5.6, COLORS[i % len(COLORS)])
        box(name+"_plinth", [a-.12,y-8.12,c+.12,y+8.12],0,.35,(.38,.40,.38))
        box(name+"_cornice", [a-.15,y-8.15,c+.15,y+8.15],5.3,5.65,(.37,.42,.41))
        box(name+"_roof", [a,y-8,c,y+8],5.65,5.85,(.24,.31,.33))

        def facade(label, lateral, z0, z1, halfwidth, color):
            lo, hi = sorted((wall,wall+facing*.035))
            box(name+label,[lo,y+lateral-halfwidth,hi,y+lateral+halfwidth],
                z0,z1,color)

        facade("_door",0,.025,2.55,1.05,(.16,.25,.23))
        for side in (-1,1):
            for distance in (2.8,5.5):
                for floor in (0,1):
                    facade(f"_window_{side}_{distance}_{floor}",side*distance,
                           .95+floor*2.6,2.35+floor*2.6,.85,(.20,.35,.43))
        face_x = wall+facing*.055
        # Text quad faces the avenue; the renderer maps the first edge
        # from left to right when viewed from the approach.
        signs.append(dict(id=name,kind="portal",room=name,label=b.title,
                          position=[face_x,y,3.125],normal=[facing,0,0],
                          quad=[[face_x,y-facing*2.5,2.70],
                                [face_x,y+facing*2.5,2.70],
                                [face_x,y+facing*2.5,3.55],
                                [face_x,y-facing*2.5,3.55]]))
        relative = f"buildings/{name}-{revisions[name]}/index.html"
        ready = (root/relative).is_file() and (root/relative).with_name("scene.js").is_file()
        entrances.append(dict(identifier=name,title=b.title,books=len(b.keys),
                              position=[approach,y],radius=1.65,
                              href="../"+relative if ready else None))
    return dict(schema_version=1,meshes=meshes,rooms=rooms,corridors=corridors,
                furnishings=[],documents=[],books=[],wayfinding=dict(signs=signs),
                campus=dict(entrances=entrances,documents=sum(len(b.keys) for b in buildings)),
                collision=dict(radius=.35,height=1.85,walkable=[ground],obstacles=obstacles),
                spawn=dict(position=[0,-9,0],yaw=0,eye_height=1.65),
                statistics=dict(rooms=len(rooms),documents=0,
                                triangles=sum(len(m["triangles"]) for m in meshes)))


def export(root):
    buildings, revisions = load_plan(root)
    scene = exterior_scene(root, buildings, revisions)
    target = root / "outdoors"
    target.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".outdoors-", dir=root) as temp:
        stage = Path(temp)
        for source in viewer_files():
            shutil.copy2(source,stage/source.name)
        (stage/"scene.js").write_text(
            "globalThis.MORPHOGENESIS_SCENE = "+json.dumps(scene,ensure_ascii=True,
                                                          separators=(",",":"))+";\n",
            encoding="utf-8")
        for file in stage.iterdir():
            file.replace(target/file.name)
    count = refresh_returns(root,scene["campus"]["entrances"])
    print(f"Installed campus return doors in {count} libraries",flush=True)
    hub(root,buildings,revisions)
    return scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",nargs="?",default="manifests/university")
    args = parser.parse_args()
    try:
        start = perf_counter()
        root = Path(args.directory).resolve()
        scene = export(root)
        entrances = scene["campus"]["entrances"]
        print(f"Buildings: {len(entrances)}; ready: {sum(bool(e['href']) for e in entrances)}")
        print(f"Triangles: {scene['statistics']['triangles']}; seconds: {perf_counter()-start:.3f}")
        print(f"Exterior: {root/'outdoors/index.html'}")
    except (ValueError, OSError, KeyError, TypeError) as exc:
        parser.exit(1,f"Exterior rejected: {exc}\n")


if __name__ == "__main__":
    main()
