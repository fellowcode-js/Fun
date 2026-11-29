"""Screenshots of the v3 desert map: districts close up, with the textured terrain tiles and props."""
import sys, os, json, math
sys.path.insert(0, "/home/claude/mechvr/build")
import numpy as np
from PIL import Image
from shots_final import pv, merged_render, mech, O, S, T, RAIDER, BRUISER, WARLORD
from mech_lib import box
import map3_plan as MP
import build_terrain3 as BT
from production3d.mesh import Mesh

LAY = json.load(open(f"{O}/map/desert_layout.json"))

def terrain(cx, cz, R):
    out = []
    for key, rect, n in BT.tiles():
        x0, x1, z0, z1 = rect
        if x1 < cx - R or x0 > cx + R or z1 < cz - R or z0 > cz + R: continue
        png = f"{T}/terrain_{key[0]}{key[1]}.png"
        if not os.path.exists(png): Image.open(f"{O}/map/terrain_{key[0]}{key[1]}.jpg").save(png)
        m = BT.tile_mesh(key, rect, png)
        keep = [fi for fi, f in enumerate(m.faces) if all(abs(m.verts[v][0] - cx) < R and abs(m.verts[v][2] - cz) < R for v in f)]
        if not keep: continue
        t = Mesh(m.verts, [m.faces[i] for i in keep], [0] * len(keep), m.materials)
        t.uvs = [m.uvs[i] for i in keep]; t.shading = "smooth"
        out.append(t)
    return out

_cache = {}
def _raw(g):
    from production3d import formats
    m = formats.read_glb(g); m.shading = "auto"; m.smooth_angle = 30; return m
def props(cx, cz, R, skip_small=False):
    ms = []
    for i in LAY["instances"]:
        if abs(i["x"] - cx) > R or abs(i["z"] - cz) > R:
            if i["t"] != "rail_line": continue
        if skip_small and i["t"].startswith(("rock_", "cactus_")) and i["t"] != "rock_big": continue
        if i["t"] not in _cache:
            g = f"{O}/map/{i['t']}.glb"
            _cache[i["t"]] = (pv(g, f"{O}/map/tex") or _raw(g)) if os.path.exists(g) else None
        m = _cache[i["t"]]
        if m is None: continue
        s = i.get("s", 1.0); mm = m.scale(s, s, s) if s != 1 else m
        if i.get("yaw"): mm = mm.rotate("y", i["yaw"])
        mm = mm.translate(i["x"], i["y"], i["z"])
        if i["t"] == "rail_line":   # huge single mesh: crop it to the view
            keep = [fi for fi, f in enumerate(mm.faces) if all(abs(mm.verts[v][0] - cx) < R and abs(mm.verts[v][2] - cz) < R for v in f)]
            if not keep: continue
            c = Mesh(mm.verts, [mm.faces[k] for k in keep], [mm.mats[k] for k in keep], mm.materials)
            if mm.uvs: c.uvs = [mm.uvs[k] for k in keep]
            if getattr(mm, "cnormals", None): c.cnormals = [mm.cnormals[k] for k in keep]
            c.shading = mm.shading; mm = c
        ms.append(mm)
    return ms

def mechs_at(lst):
    out = []
    for sel, x, z, yaw in lst:
        out += mech(sel, (x, float(MP.height(x, z)), z), yaw)
    return out

def shot(name, cx, cz, R, view, frame=None, mechs=(), skip_small=False, size=1500):
    ms = terrain(cx, cz, R) + props(cx, cz, R, skip_small) + mechs_at(mechs)
    fr = frame or (2 * R * 0.85, 10, 2 * R * 0.85)
    y = float(MP.height(cx, cz))
    merged_render(ms, f"{S}/v5_{name}.png", view=view, size=size, shadows=False, frame_mesh=box(fr, (cx, y + fr[1] / 2, cz)))
    print("shot", name, flush=True)

if __name__ == "__main__":
    what = set(sys.argv[1:])
    D = MP.D
    def want(k): return not what or k in what
    if want("refinery"):
        x, z = D["refinery"]; shot("refinery", x, z - 5, 62, (0.55, 0.45, 0.7), frame=(90, 30, 90), mechs=[(RAIDER, x + 6, z + 36, 200), (WARLORD, x - 18, z + 30, 160)])
    if want("town"):
        x, z = D["town"]; shot("town", x, z, 58, (-0.75, 0.32, 0.45), frame=(80, 14, 50), mechs=[(BRUISER, x - 10, z + 2, 90), (RAIDER, x + 22, z - 3, -80)])
    if want("bridge"):
        bx, bz, byaw = MP.bridge_pose(); shot("bridge", bx, bz, 70, (0.35, 0.5, -0.8), frame=(110, 30, 90))
    if want("radar"):
        x, z = D["radar"]; shot("radar", x, z, 62, (0.7, 0.42, 0.55), frame=(100, 30, 100), mechs=[(WARLORD, x + 16, z - 10, -120)])
    if want("crash"):
        x, z = D["crash"]; shot("crash", x + 10, z + 5, 55, (0.45, 0.5, 0.75), frame=(80, 18, 80), mechs=[(RAIDER, x + 40, z + 30, 230)])
    if want("railyard"):
        x, z = D["railyard"]; shot("railyard", x, z - 5, 70, (0.35, 0.38, 0.85), frame=(110, 16, 60), mechs=[(BRUISER, x + 10, z + 18, 180)])
    if want("saltflat"):
        x, z = D["saltflat"]; shot("saltflat", x, z, 95, (0.6, 0.38, -0.7), frame=(170, 40, 150))
    if want("overview"):
        shot("overview", 0, 0, 430, (0.4, 0.75, 0.55), frame=(860, 20, 860), skip_small=True, size=1600)
    print("v5 shots done")
