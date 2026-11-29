"""Screenshots for the PvP / forge / cockpit round."""
import sys, os, json, math
sys.path.insert(0, "/home/claude/mechvr/build")
from PIL import Image, ImageDraw, ImageFont
from shots_final import pv, merged_render, mech, O, S, T, RAIDER
from mech_lib import box

FX = f"{O}/forge"

def forged(frame, barrel, mag, muzzle, sight, at):
    BL = {"short": 0.55, "standard": 1.0, "long": 1.6, "twin": 1.0}
    out = []
    def put(name, off):
        m = pv(f"{FX}/{name}.glb", f"{FX}/tex")
        if m is not None: out.append(m.translate(off[0] + at[0], off[1] + at[1], off[2] + at[2]))
    put(f"frame_{frame}", (0, 0, 0))
    put(f"barrel_{barrel}", (0, 0.06, -0.78))
    put(f"mag_{mag}", (0, -0.2, -0.28))
    if muzzle != "none": put(f"muzzle_{muzzle}", (0, 0.06, -0.78 - BL[barrel]))
    if sight != "iron": put(f"sight_{sight}", (0, 0.27, -0.18))
    return out

def weapons():
    ids = ["wpn_flak", "wpn_lance", "sh_swarm", "back_mines"]
    ms = []
    for k, i in enumerate(ids):
        m = pv(f"{O}/parts_tex/{i}.glb", f"{O}/parts_tex/tex")
        if m is not None: ms.append(m.translate(k * 1.5 - 2.25, 0, 0))
    merged_render(ms, f"{S}/v4_new_weapons.png", view=(0.55, 0.4, -0.75), size=1500, shadows=True, frame_mesh=box((5.4, 1.2, 2.2), (0, 0.5, -0.3)))

def forge():
    ms = []
    builds = [("carbine", "long", "drum", "brake", "scope"), ("shotgun", "short", "standard", "choke", "iron"),
              ("lance", "long", "belt", "amp", "smart"), ("launcher", "twin", "small", "none", "smart"),
              ("coil", "standard", "standard", "suppressor", "scope"), ("energy", "short", "small", "amp", "iron")]
    for k, b in enumerate(builds):
        ms += forged(*b, at=((k % 3) * 1.2 - 1.2, 0, (k // 3) * 3.0))
    merged_render(ms, f"{S}/v4_forge_builds.png", view=(0.8, 0.55, -0.45), size=1500, shadows=True, frame_mesh=box((3.4, 0.8, 5.6), (0, 0, 0.2)))

def cockpit():
    c = pv(f"{O}/fx/cockpit_interior.glb", f"{O}/fx/tex")
    merged_render([c], f"{S}/v4_cockpit_a.png", view=(0.0, 0.3, 1.0), size=1400, shadows=False, clip=("z", 0.45))
    merged_render([c], f"{S}/v4_cockpit_b.png", view=(0.75, 0.6, 0.4), size=1400, shadows=False)

def mech_new():
    sel = dict(RAIDER, weapon_l="wpn_lance", weapon_r="wpn_flak", shoulder_l="sh_swarm", shoulder_r="sh_swarm", back="back_mines")
    merged_render(mech(sel), f"{S}/v4_mech_loadout.png", view=(0.5, 0.3, -0.85), size=1400, shadows=True)

def tactical():
    """Top-down plot of the enlarged arena from the shipped layout file."""
    lay = json.load(open(f"{O}/map/desert_layout.json"))
    W = 1500; R = 250.0
    import numpy as np, build_terrain_tex as BT
    k = W / (2 * R)
    full = np.asarray(Image.open(f"{O}/map/desert_terrain_albedo.jpg").convert("RGB"))
    fh, fw = full.shape[:2]
    wx = (np.arange(W) + 0.5) / k - R
    u = np.clip((BT.g(wx) * fw).astype(int), 0, fw - 1)
    v = np.clip((BT.g(wx) * fh).astype(int), 0, fh - 1)
    inside = np.abs(wx) <= 200
    arr = full[v][:, u].copy()
    arr[~inside, :] = 0; arr[:, ~inside] = 0
    crop = Image.fromarray(arr)
    img = crop.copy(); d = ImageDraw.Draw(img, "RGBA")
    P = lambda x, z: (W / 2 + x * k, W / 2 + z * k)
    for c in lay["colliders"]:
        x, z, r = c[0], c[1], c[2]
        d.ellipse([P(x - r, z - r), P(x + r, z + r)], fill=(40, 30, 25, 110), outline=(20, 15, 10, 200), width=2)
    d.ellipse([P(-9.5, -9.5), P(9.5, 9.5)], outline=(255, 210, 60, 255), width=5)
    for s in lay["spawns"]:
        far = math.hypot(s["x"], s["z"]) > 90
        col = (90, 170, 255, 255) if far else (120, 255, 140, 255)
        x, y = P(s["x"], s["z"]); d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=col, outline=(0, 0, 0, 255), width=2)
    for p in lay["pickups"]:
        x, y = P(p["x"], p["z"]); d.rectangle([x - 7, y - 7, x + 7, y + 7], fill=(255, 120, 60, 255), outline=(0, 0, 0, 255), width=2)
    d.ellipse([P(-160, -160), P(160, 160)], outline=(255, 80, 80, 180), width=3)
    try: f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except Exception: f = None
    for txt, x, z in (("CONTAINER YARD", -80, -130), ("TRENCH", 105, -10), ("WRECK FIELD", -60, 125), ("BUNKER LINE", -215, -10), ("HILL", 12, -18)):
        d.text(P(x, z), txt, fill=(255, 255, 255, 255), font=f, stroke_width=3, stroke_fill=(0, 0, 0, 255))
    d.text((24, W - 60), "blue = PvP far pads   green = inner/Survival pads   orange = pickups   red ring = map edge 160 m", fill=(255, 255, 255, 255),
           font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 24) if f else None, stroke_width=2, stroke_fill=(0, 0, 0, 255))
    img.save(f"{S}/v4_map_tactical.png")

def zone(name, cx, cz, R, view, mechs=()):
    import build_terrain_tex as BT, build_map as BM
    from production3d.mesh import Mesh
    Image.open(f"{O}/map/desert_terrain_albedo.jpg").save(f"{T}/terr.png")
    t = BT.terrain_mesh(f"{T}/terr.png")
    keep = [fi for fi, f in enumerate(t.faces) if all(abs(t.verts[v][0] - cx) < R and abs(t.verts[v][2] - cz) < R for v in f)]
    terr = Mesh(t.verts, [t.faces[i] for i in keep], [0] * len(keep), t.materials); terr.uvs = [t.uvs[i] for i in keep]; terr.shading = "smooth"
    lay = json.load(open(f"{O}/map/desert_layout.json"))
    cache = {}; ms = [terr]
    for i in lay["instances"]:
        if abs(i["x"] - cx) > R or abs(i["z"] - cz) > R: continue
        if i["t"] not in cache: cache[i["t"]] = pv(f"{O}/map/{i['t']}.glb", f"{O}/map/tex")
        m = cache[i["t"]]
        if m is None: continue
        s = i.get("s", 1.0); mm = m.scale(s, s, s) if s != 1 else m
        if i.get("yaw"): mm = mm.rotate("y", i["yaw"])
        ms.append(mm.translate(i["x"], i["y"], i["z"]))
    for sel, x, z, yaw in mechs:
        ms += mech(sel, (x, float(BM.height(x, z)), z), yaw)
    merged_render(ms, f"{S}/v4_{name}.png", view=view, size=1500, shadows=False, frame_mesh=box((2 * R * 0.9, 8, 2 * R * 0.9), (cx, 4, cz)))

if __name__ == "__main__":
    what = set(sys.argv[1:]) or {"weapons", "forge", "cockpit", "mech", "tactical", "zone"}
    if "weapons" in what: weapons()
    if "forge" in what: forge()
    if "cockpit" in what: cockpit()
    if "mech" in what: mech_new()
    if "tactical" in what: tactical()
    if "zone" in what:
        from shots_final import WARLORD
        zone("arena_wide", 0, 0, 110, (0.45, 0.6, 0.65), [(RAIDER, 6, 14, 200), (WARLORD, -10, -12, 30)])
    print("v4 shots done")
