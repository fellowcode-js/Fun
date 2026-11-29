"""Desert terrain v2: the same dunes, now with UVs and a 4096 px baked texture.

The texture carries everything the engine cannot do at runtime: sun shadows from every prop and mesa (and the dunes
themselves), contact darkening around props, plus the sand itself (colour variation, crest/trough tint, ripples, wind
streaks, pebbles, scorch under the wreck, packed sand around pads). UVs are denser in the arena: the inner 200 m get
80 % of the texture (about 6 cm per pixel).

The sun direction here must match SUN_X/Y/Z in GameSystem.kt (Spatial SDK flips Z, so z is negated here).
"""
import sys, os, math, json, pickle, random
sys.path.insert(0, "/home/claude/mechvr/build")
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import build_map as BM
from mech_lib import M, Scene
from production3d.mesh import Mesh, Material

OUT = "/home/claude/mechvr/out/map"
TEXN = 4096
SUN = np.array([0.55, 0.72, -0.42]); SUN = SUN / np.linalg.norm(SUN)   # toward the sun, glTF space

# piecewise-linear UV mapping: [-200,-100] -> [0, .1], [-100, 100] -> [.1, .9], [100, 200] -> [.9, 1]
KX = np.array([-200.0, -100.0, 100.0, 200.0]); KU = np.array([0.0, 0.1, 0.9, 1.0])
def g(x): return np.interp(x, KX, KU)
def ginv(u): return np.interp(u, KU, KX)

def terrain_mesh(tex_path):
    N, S = BM.N, BM.SIZE
    xs = np.linspace(-S / 2, S / 2, N)
    V = []
    for zz in xs:
        for xx in xs:
            V.append((float(xx), float(BM.height(xx, zz)), float(zz)))
    F, UV = [], []
    for j in range(N - 1):
        for i in range(N - 1):
            a, b, c, d = j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i
            F.append((a, d, c, b))
            UV.append(tuple((float(g(V[k][0])), float(g(V[k][2]))) for k in (a, d, c, b)))
    mat = Material("sand", (1, 1, 1, 1), 0.0, 0.95, (0, 0, 0), tex_path)
    m = Mesh(V, F, [0] * len(F), [mat]); m.uvs = UV; m.shading = "smooth"
    return m

def world_grid(n):
    """World x, z for every texel of an n x n texture (row 0 = v 1)."""
    u = (np.arange(n) + 0.5) / n
    x = ginv(u)
    z = ginv(1.0 - u)          # row r -> v = 1 - r/n -> z
    return np.meshgrid(x, z)   # X[r, c], Z[r, c]

def to_px(x, z, n):
    return g(x) * n, (1.0 - g(z)) * n

def instance_meshes():
    lay = json.load(open(f"{OUT}/desert_layout.json"))
    base = {}
    meshes, H = BM.build_meshes()
    for name, items in meshes.items():
        if name == "desert_terrain": continue
        ms = [BM.part(m, mat) if mat is not None else m for m, mat in items]
        base[name] = ms[0].merge(*ms[1:]) if len(ms) > 1 else ms[0]
    v2 = pickle.load(open("/tmp/map_v2_meshes.pkl", "rb"))
    base.update(v2)
    out = []
    for i in lay["instances"]:
        m = base.get(i["t"])
        if m is None or i["t"].startswith("pickup"): continue
        s = i.get("s", 1.0)
        mm = m.scale(s, s, s) if s != 1 else m
        if i.get("yaw"): mm = mm.rotate("y", i["yaw"])
        out.append((i, mm.translate(i["x"], i["y"], i["z"])))
    return out, lay

def shadow_mask(insts, n):
    """Project every prop triangle along the sun onto the ground under it and fill it: 1 = in shadow."""
    img = Image.new("L", (n, n), 0)
    dr = ImageDraw.Draw(img)
    for inst, m in insts:
        base_y = float(BM.height(inst["x"], inst["z"]))
        V = np.array(m.verts, float)
        t = (V[:, 1] - base_y) / SUN[1]
        P = V - SUN[None, :] * t[:, None]          # shadow point on the plane y = base_y
        px, py = to_px(P[:, 0], P[:, 2], n)
        low = V[:, 1] < base_y + 0.6
        for f in m.faces:
            if len(f) < 3 or all(low[k] for k in f): continue  # flat things on the ground (pads, decals) cast nothing
            pts = [(float(px[k]), float(py[k])) for k in f]
            dr.polygon(pts, fill=255)
    return np.asarray(img, np.float32) / 255.0

def dune_shadow(X, Z, steps=48, step=2.0):
    """Self-shadowing of the dunes and far hills: march toward the sun over the height field."""
    h0 = BM.height(X, Z)
    lit = np.ones_like(X)
    d = SUN[[0, 2]] / np.linalg.norm(SUN[[0, 2]])
    slope = SUN[1] / np.linalg.norm(SUN[[0, 2]])
    for k in range(1, steps + 1):
        dx = d[0] * step * k; dz = d[1] * step * k
        hk = BM.height(X + dx, Z + dz)
        ray = h0 + slope * step * k
        lit = np.minimum(lit, np.clip((ray - hk) * 1.5 + 1.0, 0, 1))
    return 1.0 - lit

def footprint_ao(lay, X, Z):
    """Darken sand close to the base of solid props (contact occlusion), from the collision circles."""
    ao = np.ones_like(X)
    for (x, z, r, top) in lay.get("colliders", []):
        d = np.sqrt((X - x) ** 2 + (Z - z) ** 2) - r
        ao *= 1.0 - 0.35 * np.clip(1.0 - d / 2.2, 0, 1) ** 2
    return ao

def fbm(X, Z, scales, seed):
    rng = np.random.RandomState(seed)
    acc = np.zeros_like(X); amp = 1.0; tot = 0
    for s in scales:
        a = rng.uniform(0, 6.28, 3); k = 2 * np.pi / s
        acc += amp * (np.sin(X * k * math.cos(a[0]) + Z * k * math.sin(a[0]) + a[1]) * np.sin(X * k * math.cos(a[2]) * 0.7 - Z * k * math.sin(a[2]) * 0.9 + a[0]))
        tot += amp; amp *= 0.55
    return acc / tot

def sand_albedo(X, Z, lay):
    h = BM.height(X, Z)
    r = np.sqrt(X * X + Z * Z)
    base = np.array([0.84, 0.68, 0.45])
    trough = np.array([0.74, 0.56, 0.36]); crest = np.array([0.92, 0.80, 0.58]); far = np.array([0.70, 0.46, 0.30])
    t = np.clip(h / 7.0, 0, 1)[..., None]
    col = trough * (1 - t) + crest * t
    col = col * 0.55 + base * 0.45
    big = fbm(X, Z, [61.0, 23.0, 9.0], 3)[..., None]
    col = col * (1.0 + 0.06 * big)
    # ripples: fine bands across the wind, warped by noise
    warp = fbm(X, Z, [7.0, 3.1], 5) * 0.9
    rip = np.sin((X * 0.83 + Z * 0.55) * (2 * np.pi / 0.42) + warp * 6.0)
    col = col * (1.0 + 0.035 * rip[..., None] * np.clip(1 - r / 160, 0.2, 1)[..., None])
    # wind streaks
    st = fbm(X * 0.25, Z * 2.2, [14.0, 6.0], 9)
    col = col * (1.0 - 0.04 * np.clip(st, 0, 1)[..., None])
    # red far desert
    fr = np.clip((r - 110) / 80, 0, 1)[..., None]
    col = col * (1 - 0.35 * fr) + far * 0.35 * fr
    # packed, darker sand around the outpost and spawn pads (traffic)
    for s in lay["spawns"]:
        d = np.sqrt((X - s["x"]) ** 2 + (Z - s["z"]) ** 2)
        col = col * (1 - 0.10 * np.clip(1 - (d - 3.2) / 5.0, 0, 1)[..., None])
    d0 = np.sqrt(X * X + Z * Z)
    col = col * (1 - 0.12 * np.clip(1 - (d0 - 9) / 14, 0, 1)[..., None])
    # tracks from the pads to the middle: faint darker lanes
    for s in lay["spawns"]:
        ax, az = s["x"], s["z"]; L = math.hypot(ax, az)
        ux, uz = -ax / L, -az / L
        along = (X - ax) * ux + (Z - az) * uz
        across = np.abs((X - ax) * uz - (Z - az) * ux)
        lane = np.clip(1 - np.abs(across - 1.4) / 0.5, 0, 1) * ((along > 2) & (along < L - 10))
        col = col * (1 - 0.07 * lane[..., None])
    # scorch around the fallen mech
    for i in lay["instances"]:
        if i["t"] == "wreck":
            d = np.sqrt((X - i["x"]) ** 2 + (Z - i["z"]) ** 2)
            sc = np.clip(1 - d / 11.0, 0, 1) ** 1.5 * (0.75 + 0.25 * fbm(X, Z, [2.3, 0.9], 11)[...])
            col = col * (1 - 0.55 * sc[..., None])
    # pebbles
    rng = np.random.RandomState(4)
    peb = rng.rand(*X.shape) > 0.9975
    col[peb] *= 0.55
    return np.clip(col, 0, 1)

def bake(n=TEXN):
    insts, lay = instance_meshes()
    print("props", len(insts), flush=True)
    sh = shadow_mask(insts, n)
    sh = np.asarray(Image.fromarray((sh * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    print("prop shadows", flush=True)
    out = np.zeros((n, n, 3), np.float32)
    band = 512
    for r0 in range(0, n, band):   # process in bands to keep memory sane
        X, Z = world_grid(n)
        X, Z = X[r0:r0 + band], Z[r0:r0 + band]
        col = sand_albedo(X, Z, lay)
        ds = dune_shadow(X, Z)
        ao = footprint_ao(lay, X, Z)
        shadow = np.maximum(sh[r0:r0 + band], ds)
        col = col * (1 - 0.46 * shadow)[..., None] * ao[..., None]
        out[r0:r0 + band] = col
        print("band", r0, flush=True)
    path = f"{OUT}/desert_terrain_albedo.jpg"
    Image.fromarray((out * 255).astype(np.uint8)).save(path, quality=86)
    return path

if __name__ == "__main__":
    p = bake(int(sys.argv[1]) if len(sys.argv) > 1 else TEXN)
    m = terrain_mesh(p)
    sc = Scene("desert_terrain"); sc.add(m, "desert_terrain"); sc.export(f"{OUT}/desert_terrain.glb")
    print("terrain", os.path.getsize(f"{OUT}/desert_terrain.glb") // 1024, "KB")
