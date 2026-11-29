"""Copy every baked, textured GLB into the Android project and report anything missing."""
import os, shutil, glob, json
A = "/home/claude/mechvr/project/MechBuilderVR/app/src/main/assets"
O = "/home/claude/mechvr/out"
plan = [
    (f"{O}/parts_tex/*.glb", f"{A}/parts"),
    (f"{O}/pilot_tex/*.glb", f"{A}/pilot"),
    (f"{O}/controls_tex/*.glb", f"{A}/controls"),
    (f"{O}/models/tool_*.glb", f"{A}/models"),
    (f"{O}/models/hand_*.glb", f"{A}/models"),
    (f"{O}/lobby/hangar_*.glb", f"{A}/lobby"),
    (f"{O}/lobby/lobby_terminal.glb", f"{A}/lobby"),
    (f"{O}/lobby/lobby_board.glb", f"{A}/lobby"),
    (f"{O}/map/*.glb", f"{A}/map"),
    (f"{O}/map/desert_layout.json", f"{A}/map"),
    (f"{O}/map/desert_height.json", f"{A}/map"),
    (f"{O}/map/minimap.jpg", f"{A}/map"),
    (f"{O}/fx/*.glb", f"{A}/fx"),
    (f"{O}/forge/*.glb", f"{A}/forge"),
]
n = 0
for pat, dst in plan:
    os.makedirs(dst, exist_ok=True)
    for f in glob.glob(pat):
        shutil.copy(f, dst); n += 1
old = f"{A}/lobby/lobby_hangar.glb"
if os.path.exists(old): os.remove(old)
# every part in the catalogue must have a model
cat = json.load(open(f"{A}/parts/parts.json"))
parts = cat if isinstance(cat, list) else cat.get("parts", cat)
missing = [p["id"] for p in parts if not os.path.exists(f"{A}/{p['model']}")]
textured = len(glob.glob(f"{O}/parts_tex/*.glb"))
print("copied", n, "files; parts textured", textured, "/", len(parts), "; missing models:", missing)
total = sum(os.path.getsize(f) for f in glob.glob(f"{A}/**/*", recursive=True) if os.path.isfile(f))
lay = json.load(open(f"{A}/map/desert_layout.json"))
missing_map = sorted({i["t"] for i in lay["instances"]} - {os.path.basename(p)[:-4] for p in glob.glob(f"{A}/map/*.glb")})
print("map models missing:", missing_map)
need = [f"forge/{k}_{i}.glb" for k, ids in (("frame", "carbine battle shotgun launcher energy coil lance"), ("barrel", "short standard long twin"), ("mag", "small standard drum belt"), ("muzzle", "brake suppressor choke amp"), ("sight", "scope smart")) for i in ids.split()] + ["fx/cockpit_interior.glb", "map/desert_terrain.glb"]
print("forge/fx missing:", [x for x in need if not os.path.exists(f"{A}/{x}")])
print("assets total", total // (1024 * 1024), "MB")
