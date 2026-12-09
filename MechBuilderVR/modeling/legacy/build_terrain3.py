"""Desert map v3 terrain: 1 km square in nine tiles (centre 360 m at 4096 px, the ring at 2048 px each), one GLB with a
mesh + texture per tile. The textures carry what the engine can't do at runtime: sun shadows of every prop and of the
terrain itself, contact darkening, and the ground itself: dunes and ripples, rock strata on steep ground, the canyon's
dry riverbed, salt-flat cracks, roads with wheel ruts, track ballast, town asphalt, refinery slabs, the crater burn.
Sun direction matches SUN_X/Y/Z in GameSystem.kt (glTF z = -SDK z)."""
import sys, os, json, math, pickle, time
sys.path.insert(0, "/home/claude/mechvr/build")
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage
from scipy.spatial import cKDTree
import build_map as BM
import map3_plan as MP
import build_map3_props as _B3
BM.rock = _B3.rock3          # the new faceted boulders, so their shadows match the models
from mech_lib import M, Scene
from production3d.mesh import Mesh, Material

OUT = "/home/claude/mechvr/out/map"
SUN = np.array([0.55, 0.72, -0.42]); SUN = SUN / np.linalg.norm(SUN)
EDGES = [-MP.SIZE / 2, -MP.SPLIT, MP.SPLIT, MP.SIZE / 2]
RES = 1.0           # field raster, metres per cell
NF = int(MP.SIZE / RES) + 1

def tiles():
    for j in range(3):
        for i in range(3):
            x0, x1, z0, z1 = EDGES[i], EDGES[i + 1], EDGES[j], EDGES[j + 1]
            yield (i, j), (x0, x1, z0, z1), (4096 if (i, j) == (1, 1) else 2048)

# ------------------------------------------------------------------------------------------------ fields (1 m raster)
def fields():
    xs = np.linspace(-MP.SIZE / 2, MP.SIZE / 2, NF)
    X, Z = np.meshgrid(xs, xs)
    t = time.time()
    Hf = MP.height(X, Z).astype(np.float32)
    L = MP.level(X, Z).astype(np.float32)
    gz, gx = np.gradient(Hf, RES)
    slope = np.hypot(gx, gz).astype(np.float32)
    lap = ndimage.laplace(ndimage.gaussian_filter(Hf, 2.0)).astype(np.float32)
    # terrain self-shadow: march toward the sun over the raster
    d = SUN[[0, 2]] / np.linalg.norm(SUN[[0, 2]]); rise = SUN[1] / np.linalg.norm(SUN[[0, 2]])
    lit = np.ones_like(Hf)
    rows, cols = np.mgrid[0:NF, 0:NF].astype(np.float32)
    for k in range(1, 90):
        step = 1.0 + k * 0.6
        dist = k * step * 0.5 + k
        cr = cols + d[0] * dist / RES; rr = rows + d[1] * dist / RES
        hk = ndimage.map_coordinates(Hf, [rr, cr], order=1, mode="nearest")
        lit = np.minimum(lit, np.clip((Hf + rise * dist - hk) * 0.8 + 1.0, 0, 1))
    tshadow = ndimage.gaussian_filter(1 - lit, 0.8).astype(np.float32)
    print("fields", round(time.time() - t, 1), "s", flush=True)
    dist_road = np.min([MP.seg_dist(X, Z, r) for r in MP.ROADS], axis=0).astype(np.float32)
    dist_rail = MP.seg_dist(X, Z, MP.RAIL).astype(np.float32)
    siding = [(x, z - 7.0) for (x, z) in [(-70, -360.5), (-20, -362), (40, -362), (95, -363)]]
    dist_rail = np.minimum(dist_rail, MP.seg_dist(X, Z, siding)).astype(np.float32)
    dist_can = MP.seg_dist(X, Z, MP.CANYON).astype(np.float32)
    return dict(h=Hf, lvl=L, slope=slope, lap=lap, tsh=tshadow, road=dist_road, rail=dist_rail, can=dist_can)

def footprint_ao(lay, res=0.5):
    n = int(MP.SIZE / res) + 1
    ao = np.ones((n, n), np.float32)
    for (x, z, r, top) in lay["colliders"]:
        R = r + 3.0
        c0 = int((x - R + MP.SIZE / 2) / res); c1 = int((x + R + MP.SIZE / 2) / res) + 1
        r0 = int((z - R + MP.SIZE / 2) / res); r1 = int((z + R + MP.SIZE / 2) / res) + 1
        c0, r0 = max(c0, 0), max(r0, 0); c1, r1 = min(c1, n), min(r1, n)
        if c1 <= c0 or r1 <= r0: continue
        xs = (np.arange(c0, c1) * res - MP.SIZE / 2)[None, :]; zs = (np.arange(r0, r1) * res - MP.SIZE / 2)[:, None]
        dd = np.sqrt((xs - x) ** 2 + (zs - z) ** 2) - r
        ao[r0:r1, c0:c1] *= 1.0 - 0.38 * np.clip(1.0 - dd / 2.6, 0, 1) ** 2
    return ao, res

def sample(arr, X, Z, res):
    c = (X + MP.SIZE / 2) / res; r = (Z + MP.SIZE / 2) / res
    return ndimage.map_coordinates(arr, [r, c], order=1, mode="nearest")

# ------------------------------------------------------------------------------------------------ prop shadows per tile
def instance_meshes(lay):
    import build_map3_props as B3
    base = {}
    meshes, _ = BM.build_meshes()
    for name, items in meshes.items():
        if name == "desert_terrain": continue
        ms = [BM.part(m, mat) if mat is not None else m for m, mat in items]
        base[name] = ms[0].merge(*ms[1:]) if len(ms) > 1 else ms[0]
    base.update(pickle.load(open("/tmp/map_v2_meshes.pkl", "rb")))
    for k, (sp, _, _) in B3.props3().items(): base[k] = sp.mesh(ao=False)
    base.update(pickle.load(open("/tmp/map3_rail.pkl", "rb")))
    out = []
    for i in lay["instances"]:
        m = base.get(i["t"])
        if m is None or i["t"].startswith("pickup"): continue
        s = i.get("s", 1.0)
        mm = m.scale(s, s, s) if s != 1 else m
        if i.get("yaw"): mm = mm.rotate("y", i["yaw"])
        out.append((i, mm.translate(i["x"], i["y"], i["z"])))
    return out

def shadow_tiles(insts):
    imgs = {}
    for key, (x0, x1, z0, z1), n in tiles():
        imgs[key] = (Image.new("L", (n, n), 0), (x0, x1, z0, z1, n))
    draws = {k: ImageDraw.Draw(v[0]) for k, v in imgs.items()}
    for inst, m in insts:
        V = np.array(m.verts, float)
        g = MP.height(V[:, 0], V[:, 2])
        low = V[:, 1] < g + 0.5
        t = (V[:, 1] - g) / SUN[1]
        Pp = V - SUN[None, :] * t[:, None]
        for _ in range(2):   # land the shadow on the terrain, not on a flat plane
            gp = MP.height(Pp[:, 0], Pp[:, 2]); t = (V[:, 1] - gp) / SUN[1]; Pp = V - SUN[None, :] * t[:, None]
        bx0, bx1, bz0, bz1 = Pp[:, 0].min(), Pp[:, 0].max(), Pp[:, 2].min(), Pp[:, 2].max()
        faces = [f for f in m.faces if len(f) >= 3 and not all(low[k] for k in f)]
        if not faces: continue
        for key, (img, (x0, x1, z0, z1, n)) in imgs.items():
            if bx1 < x0 or bx0 > x1 or bz1 < z0 or bz0 > z1: continue
            px = (Pp[:, 0] - x0) / (x1 - x0) * n
            py = (1 - (Pp[:, 2] - z0) / (z1 - z0)) * n
            dr = draws[key]
            for f in faces:
                dr.polygon([(float(px[k]), float(py[k])) for k in f], fill=255)
    out = {}
    for key, (img, (x0, x1, z0, z1, n)) in imgs.items():
        blur = n / (x1 - x0) * 0.16          # ~0.16 m penumbra
        out[key] = np.asarray(img.filter(ImageFilter.GaussianBlur(blur)), np.float32) / 255
    return out

# ------------------------------------------------------------------------------------------------ painting
def noise(X, Z, scale, seed, octaves=3):
    return MP._noise(X, Z, scale, seed, octaves)

def mix(a, b, t):
    t = np.asarray(t)[..., None]
    return a * (1 - t) + b * t

C = lambda *v: np.array(v, np.float32)
SAND_L, SAND_M, SAND_D = C(0.89, 0.75, 0.53), C(0.81, 0.64, 0.43), C(0.71, 0.53, 0.35)
SAND_RED = C(0.80, 0.55, 0.37)
ROCK_R, ROCK_T, ROCK_S = C(0.60, 0.33, 0.22), C(0.76, 0.60, 0.42), C(0.40, 0.24, 0.17)
SILT, SALT, SALT_CR = C(0.82, 0.73, 0.59), C(0.90, 0.86, 0.78), C(0.70, 0.62, 0.50)
DIRT, RUT = C(0.74, 0.64, 0.50), C(0.58, 0.48, 0.37)
BALLAST, ASPH, CONCR = C(0.50, 0.47, 0.44), C(0.31, 0.31, 0.32), C(0.64, 0.62, 0.58)
SCORCH, GRAVEL, SCRUB = C(0.22, 0.18, 0.15), C(0.66, 0.60, 0.52), C(0.36, 0.38, 0.22)

_salt_tree = None
def salt_cracks(X, Z):
    global _salt_tree
    if _salt_tree is None:
        rng = np.random.RandomState(5); cx, cz = MP.D["saltflat"]
        pts = np.stack([cx + rng.uniform(-170, 170, 12000), cz + rng.uniform(-170, 170, 12000)], -1)
        _salt_tree = cKDTree(pts)
    q = np.stack([X.ravel() + 0.8 * np.sin(Z.ravel() * 1.7), Z.ravel() + 0.8 * np.sin(X.ravel() * 1.3)], -1)
    d, _ = _salt_tree.query(q, k=2, workers=-1)
    edge = (d[:, 1] - d[:, 0]).reshape(X.shape)
    return np.clip(1 - edge / 0.18, 0, 1)

def paint(X, Z, F, ao, aores, lay):
    h = sample(F["h"], X, Z, RES); lvl = sample(F["lvl"], X, Z, RES); s = sample(F["slope"], X, Z, RES)
    lap = sample(F["lap"], X, Z, RES); tsh = sample(F["tsh"], X, Z, RES)
    droad = sample(F["road"], X, Z, RES); drail = sample(F["rail"], X, Z, RES); dcan = sample(F["can"], X, Z, RES)
    a = sample(ao, X, Z, aores)
    r = np.hypot(X, Z)
    relief = h - lvl
    # --- sand: crest light, trough darker, slow colour drift, reddish patches far out
    t = np.clip((relief + 4.0) / 9.0, 0, 1)
    col = mix(SAND_D, SAND_L, t ** 0.9)
    col = col * 0.6 + SAND_M * 0.4
    col = col * (1 + 0.10 * noise(X, Z, 90, 3)[..., None] + 0.05 * noise(X, Z, 23, 4)[..., None] + 0.03 * noise(X, Z, 6, 6, 2)[..., None])
    red = np.clip(noise(X, Z, 160, 7, 2) * 1.6 - 0.2, 0, 1) * MP.smooth(120, 260, r)
    col = mix(col, SAND_RED, 0.45 * red)
    # ripples across the wind, fading on steep ground
    warp = noise(X, Z, 7.0, 5, 2) * 0.9
    rip = np.sin((X * 0.83 + Z * 0.55) * (2 * np.pi / 0.45) + warp * 6.0)
    col = col * (1 + 0.04 * rip[..., None] * np.clip(1 - s * 2, 0, 1)[..., None])
    streak = np.clip(noise(X * 0.25, Z * 2.2, 14.0, 9, 2), 0, 1)
    col = col * (1 - 0.04 * streak[..., None])
    # cavities collect darker sand, convex crests catch the wind
    col = col * (1 - np.clip(lap * 1.8, -0.06, 0.1)[..., None])
    # desert pavement: patches of darker gravel between the dunes
    gp = MP.smooth(0.2, 0.55, noise(X, Z, 38, 50, 3)) * MP.smooth(40, 70, r) * np.clip(1 - np.abs(relief) / 4, 0, 1)
    spk = np.random.RandomState(51).rand(*X.shape).astype(np.float32)
    pave = C(0.63, 0.52, 0.40) * (0.8 + 0.4 * spk)[..., None]
    col = mix(col, pave, gp * 0.55)
    # dry bushes: one per 5 m cell at most, jittered, with a soft dark ring of debris round each
    cs = 5.0
    ci = np.floor(X / cs); cj = np.floor(Z / cs)
    hsh = lambda a, b, k: np.mod(np.sin(a * 127.1 + b * 311.7 + k * 74.7) * 43758.5453, 1.0)
    keep = hsh(ci, cj, 1) < 0.22 * (0.5 + 0.5 * noise(X, Z, 120, 14, 1) + 0.3)
    bx = (ci + 0.2 + 0.6 * hsh(ci, cj, 2)) * cs; bz = (cj + 0.2 + 0.6 * hsh(ci, cj, 3)) * cs
    br = 0.35 + 0.55 * hsh(ci, cj, 4)
    db = np.hypot(X - bx, Z - bz) * (1 + 0.1 * np.sin(np.arctan2(Z - bz, X - bx) * 7 + ci) + 0.08 * np.sin(np.arctan2(Z - bz, X - bx) * 3 + cj))
    bush = keep * (droad > 7) * (drail > 6) * MP.smooth(60, 90, r) * (s < 0.5)
    col = mix(col, SCRUB * (0.8 + 0.4 * hsh(ci, cj, 5))[..., None], bush * np.clip(1 - (db - br) / 0.12, 0, 1))
    col = col * (1 - 0.18 * bush * np.clip(1 - np.abs(db - br - 0.35) / 0.4, 0, 1))[..., None]
    # --- rock on steep ground: strata bands, dark seams, more of it in the canyon and the mountains
    rk = MP.smooth(0.42, 0.85, s)
    band = np.sin(h * 2 * np.pi / 4.2 + 1.4 * noise(X, Z, 30, 17, 2) + 0.6 * noise(X, Z, 7, 19, 1))
    rock = mix(ROCK_R, ROCK_T, band * 0.5 + 0.5)
    rock = mix(rock, ROCK_S, np.clip(1 - np.abs(band) / 0.08, 0, 1) * 0.45)
    rock = rock * (1 + 0.08 * noise(X, Z, 4, 18)[..., None])
    col = mix(col, rock, rk)
    # --- canyon floor: dry riverbed silt with cracks and pebbles
    floor = 1 - MP.smooth(9, 15, dcan)
    cr = np.minimum(np.abs(np.sin(X * 1.9 + 2 * np.sin(Z * 0.7))), np.abs(np.sin(Z * 2.3 + 2 * np.sin(X * 0.6))))
    silt = SILT * (1 - 0.25 * np.clip(1 - cr / 0.07, 0, 1))[..., None]
    col = mix(col, silt, floor * (1 - rk))
    # --- salt flat
    cx, cz = MP.D["saltflat"]
    dsalt = np.hypot(X - cx, Z - cz) * (1 + 0.15 * noise(X, Z, 40, 21, 2))
    salt_w = 1 - MP.smooth(80, 112, dsalt)
    if salt_w.max() > 0:
        crk = np.zeros_like(X)
        m = salt_w > 0.01
        if m.any(): crk[m] = salt_cracks(X[m], Z[m])
        salt = mix(SALT * (1 + 0.03 * noise(X, Z, 11, 22)[..., None]), SALT_CR, crk * 0.8)
        col = mix(col, salt, salt_w * (droad > 5))
    # --- radar plateau gravel and refinery concrete slabs, rail yard gravel
    for name, R, mat in (("radar", 56, GRAVEL), ("railyard", 40, GRAVEL)):
        x0, z0 = MP.D[name]
        w = 1 - MP.smooth(R - 14, R, np.hypot(X - x0, Z - z0) * (1 + 0.1 * noise(X, Z, 25, 30, 2)))
        spk2 = np.random.RandomState(31).rand(*X.shape).astype(np.float32)
        col = mix(col, mat * (0.86 + 0.24 * spk2 + 0.06 * noise(X, Z, 17, 32, 2))[..., None], w * 0.8)
    x0, z0 = MP.D["refinery"]
    w = (1 - MP.smooth(46, 56, np.hypot(X - x0, Z - z0)))
    joints = np.minimum(np.abs(np.mod(X - x0, 8.0) - 4.0), np.abs(np.mod(Z - z0, 8.0) - 4.0))
    slab = CONCR * (1 + 0.05 * noise(X, Z, 3, 33)[..., None]) * (1 - 0.35 * np.clip(1 - (4.0 - joints) / 0.08, 0, 1))[..., None]
    oil = np.clip(noise(X, Z, 9, 34, 2) * 2 - 1.1, 0, 1)
    slab = mix(slab, C(0.20, 0.19, 0.18), oil * 0.7)
    col = mix(col, slab, w)
    # --- roads: packed dirt with two wheel ruts; the town's main street is asphalt
    tx, tz = MP.D["town"]
    in_town = 1 - MP.smooth(60, 72, np.abs(X - tx)) * 1.0
    in_town = in_town * (np.abs(Z - tz) < 30)
    rw = 1 - MP.smooth(4.0, 6.0, droad)
    rut = np.clip(1 - np.abs(np.abs(droad - 0.0) - 1.35) / 0.35, 0, 1) * (droad < 2.2)
    road = mix(DIRT * (1 + 0.05 * noise(X, Z, 2, 35)[..., None]), RUT, rut * 0.6)
    asph = ASPH * (1 + 0.08 * noise(X, Z, 1.7, 36)[..., None])
    asph = mix(asph, C(0.20, 0.20, 0.21), np.clip(1 - np.abs(noise(X, Z, 6, 37, 2)) / 0.03, 0, 1) * 0.6)     # cracks
    line = (droad < 0.12) * (np.sin(X * 2 * np.pi / 6.0) > 0.0)
    asph = mix(asph, C(0.78, 0.70, 0.46), line * 0.7)
    road = mix(road, asph, in_town * (droad < 5.5))
    col = mix(col, road, rw * (1 - salt_w * 0.0))
    # --- railway ballast
    bw = 1 - MP.smooth(2.6, 4.2, drail)
    bal = BALLAST * (1 + 0.18 * (np.random.RandomState(3).rand(*X.shape).astype(np.float32) - 0.5))[..., None]
    col = mix(col, bal, bw)
    # --- crater burn and ejecta
    cx, cz = MP.D["crash"]; cx += 18; cz += 6
    dc = np.hypot(X - cx, Z - cz)
    ang = np.arctan2(Z - cz, X - cx)
    burn = np.clip(1 - dc / 30, 0, 1) ** 0.6 * (0.75 + 0.25 * noise(X, Z, 3, 40))
    rays = np.clip(np.sin(ang * 9 + 2 * noise(X, Z, 20, 41, 1)) * 0.5 + 0.5, 0, 1) * np.exp(-np.clip(dc - 30, 0, None) / 25) * (dc > 28)
    col = mix(col, SCORCH, np.clip(burn * 0.85 + rays * 0.35, 0, 0.9))
    for i in lay["instances"]:
        if i["t"] in ("wreck", "dropship_wreck") and abs(i["x"] - X.mean()) < 500:
            d = np.hypot(X - i["x"], Z - i["z"])
            if d.min() > 14: continue
            sc_ = np.clip(1 - d / 12.0, 0, 1) ** 1.5 * (0.75 + 0.25 * noise(X, Z, 2.3, 11))
            col = mix(col, SCORCH, 0.6 * sc_)
    # --- traffic: packed sand round pads and the outpost
    for sp_ in lay["spawns"]:
        d = np.hypot(X - sp_["x"], Z - sp_["z"])
        col = col * (1 - 0.10 * np.clip(1 - (d - 3.2) / 5.0, 0, 1)[..., None])
    col = col * (1 - 0.12 * np.clip(1 - (r - 9) / 14, 0, 1)[..., None])
    # pebbles
    peb = np.random.RandomState(4).rand(*X.shape) > 0.9975
    col[peb] *= 0.6
    # --- light: terrain self-shadow, contact AO
    return col, tsh, a

def bake_tiles(F, ao, aores, lay, sh):
    paths = {}
    for key, (x0, x1, z0, z1), n in tiles():
        t = time.time()
        out = np.zeros((n, n, 3), np.float32)
        u = (np.arange(n) + 0.5) / n
        xs = x0 + (x1 - x0) * u
        band = 256
        for r0 in range(0, n, band):
            rr = np.arange(r0, min(n, r0 + band))
            zs = z0 + (z1 - z0) * (1 - (rr + 0.5) / n)          # row 0 = v 1 = z1
            X, Z = np.meshgrid(xs, zs)
            col, tsh, a = paint(X, Z, F, ao, aores, lay)
            shadow = np.maximum(sh[key][r0:r0 + len(rr)], tsh)
            col = col * (1 - 0.5 * shadow)[..., None] * a[..., None]
            out[r0:r0 + len(rr)] = col
        p = f"{OUT}/terrain_{key[0]}{key[1]}.jpg"
        Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(p, quality=84)
        paths[key] = p
        print("tile", key, n, round(time.time() - t, 1), "s", flush=True)
    return paths

# ------------------------------------------------------------------------------------------------ mesh
def tile_mesh(key, rect, tex):
    x0, x1, z0, z1 = rect
    step = 2.5 if key == (1, 1) else 5.0
    nx = int(round((x1 - x0) / step)); nz = int(round((z1 - z0) / step))
    xs = np.linspace(x0, x1, nx + 1); zs = np.linspace(z0, z1, nz + 1)
    Xg, Zg = np.meshgrid(xs, zs)
    Hg = MP.height(Xg, Zg)
    if key == (1, 1):
        # the ring tiles are coarser: put the odd edge vertices on the coarse edge so there are no cracks
        for e in (0, -1):
            Hg[e, 1:-1:2] = 0.5 * (Hg[e, 0:-2:2] + Hg[e, 2::2])
            Hg[1:-1:2, e] = 0.5 * (Hg[0:-2:2, e] + Hg[2::2, e])
    # normals from the true height field so neighbouring tiles light the same at the seam
    e = 1.0
    nxv = -(MP.height(Xg + e, Zg) - MP.height(Xg - e, Zg)) / (2 * e)
    nzv = -(MP.height(Xg, Zg + e) - MP.height(Xg, Zg - e)) / (2 * e)
    N = np.stack([nxv, np.ones_like(nxv), nzv], -1); N /= np.linalg.norm(N, axis=-1, keepdims=True)
    V, UV, F, CN = [], [], [], []
    for j in range(nz + 1):
        for i in range(nx + 1):
            V.append((float(xs[i]), float(Hg[j, i]), float(zs[j])))
    for j in range(nz):
        for i in range(nx):
            a, b, c, d = j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i
            F.append((a, d, c, b))
            UV.append(tuple(((V[k][0] - x0) / (x1 - x0), (V[k][2] - z0) / (z1 - z0)) for k in (a, d, c, b)))
            CN.append(tuple(tuple(float(q) for q in N[k // (nx + 1), k % (nx + 1)]) for k in (a, d, c, b)))
    mat = Material(f"ground_{key[0]}{key[1]}", (1, 1, 1, 1), 0.0, 0.95, (0, 0, 0), tex)
    m = Mesh(V, F, [0] * len(F), [mat]); m.uvs = UV; m.cnormals = CN; m.shading = "custom"
    return m

if __name__ == "__main__":
    lay = json.load(open(f"{OUT}/desert_layout.json"))
    t0 = time.time()
    F = fields()
    ao, aores = footprint_ao(lay); print("ao", round(time.time() - t0, 1), flush=True)
    sh = shadow_tiles(instance_meshes(lay)); print("prop shadows", round(time.time() - t0, 1), flush=True)
    paths = bake_tiles(F, ao, aores, lay, sh)
    sc = Scene("desert_terrain"); tris = 0
    for key, rect, n in tiles():
        m = tile_mesh(key, rect, paths[key]); tris += m.tri_count
        sc.add(m, f"ground_{key[0]}{key[1]}")
    sc.export(f"{OUT}/desert_terrain.glb")
    print("terrain", os.path.getsize(f"{OUT}/desert_terrain.glb") // 1024, "KB", tris, "tris", round(time.time() - t0, 1), "s")
