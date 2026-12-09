"""Desert map: heightfield terrain, mesas, props (rocks, cacti, ruins, outpost, pads), sky texture, layout json, height grid."""
import sys, os, json, math, random
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *
from production3d.mesh import Mesh
from PIL import Image, ImageDraw, ImageFilter

OUT = "/home/claude/mechvr/out/map"
os.makedirs(OUT, exist_ok=True)
SAND   = M("sand",      (0.86, 0.70, 0.45), 0.0, 0.97)
SAND2  = M("sand_dark", (0.74, 0.55, 0.33), 0.0, 0.97)
ROCKR  = M("rock_red",  (0.56, 0.29, 0.19), 0.0, 0.92)
ROCKT  = M("rock_tan",  (0.74, 0.60, 0.42), 0.0, 0.92)
ROCKD  = M("rock_dark", (0.32, 0.22, 0.17), 0.0, 0.92)
CACT   = M("cactus",    (0.24, 0.44, 0.22), 0.0, 0.80)
RUST   = M("rust",      (0.45, 0.25, 0.14), 0.6, 0.75)
CONC   = M("concrete",  (0.62, 0.60, 0.56), 0.0, 0.9)
PADM   = M("pad",       (0.18, 0.19, 0.21), 0.3, 0.7)
PADL   = M("pad_light", (0.98, 0.80, 0.10), 0.0, 0.6, emis=(0.5, 0.4, 0.05))

SIZE = 400.0   # terrain extent (m) -> +-200
N = 129
FLAT_R, DUNE_R = 55.0, 100.0   # flat arena radius, dunes fully grown by this radius

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def height(x, z):
    r = np.sqrt(x * x + z * z)
    mask = smooth(FLAT_R, DUNE_R, r)
    d = 0
    for k, (ax, az, amp, ph) in enumerate([(0.045, 0.020, 3.4, 0.0), (-0.020, 0.060, 2.2, 1.3), (0.11, -0.07, 0.8, 2.1), (0.25, 0.18, 0.18, 0.7)]):
        w = ax * x + az * z + ph
        d = d + amp * (1 - np.abs(np.sin(w + 0.6 * np.sin(0.37 * w + k))))      # sharp dune crests
    far = smooth(DUNE_R, 190, r) * 9.0 * (0.6 + 0.4 * np.sin(0.04 * x + 0.05 * z))
    return mask * (d * 1.6) + far * mask

def terrain():
    xs = np.linspace(-SIZE / 2, SIZE / 2, N)
    V, F, H = [], [], np.zeros((N, N))
    for j, zz in enumerate(xs):
        for i, xx in enumerate(xs):
            h = float(height(xx, zz)); H[j, i] = h
            V.append((float(xx), h, float(zz)))
    for j in range(N - 1):
        for i in range(N - 1):
            a, b, c, d = j * N + i, j * N + i + 1, (j + 1) * N + i + 1, (j + 1) * N + i
            F.append((a, d, c, b))          # CCW seen from above (+Y)
    m = Mesh(V, F, [0] * len(F), [SAND])
    # vertex colours: darker sand in dune troughs, red tint far out
    cols = []
    for (x, y, z) in V:
        t = float(np.clip(y / 8.0, 0, 1)); r = math.hypot(x, z)
        base = np.array(SAND.color[:3]) * (0.82 + 0.28 * t)
        base = base * (1 - 0.25 * smooth(120, 200, r)) + np.array([0.55, 0.32, 0.2]) * 0.25 * smooth(120, 200, r)
        cols.append((*[float(v) for v in base], 1.0))
    m.colors = cols
    m.shading = "smooth"
    return m, H

def rock(seed, r=1.0, mat=ROCKR, squash=0.7, detail=2):
    rnd = np.random.RandomState(seed)
    m = prims.ico_sphere(r, detail)
    V = []
    for (x, y, z) in m.verts:
        n = 1 + 0.28 * math.sin(3.1 * x + seed) * math.cos(2.7 * z + seed * 0.7) + 0.12 * rnd.randn()
        V.append((x * n, y * n * squash, z * n))
    m = Mesh(V, m.faces, [0] * len(m.faces), [mat]); m.shading = "auto"; m.smooth_angle = 50
    # flatten the base
    m = Mesh([(x, max(y, -0.35 * r * squash), z) for x, y, z in m.verts], m.faces, [0] * len(m.faces), [mat]); m.shading = "auto"; m.smooth_angle = 50
    return m

def strata_mesa(seed, w, d, h, layers=5):
    """Mesa: stacked slightly-offset polygon slabs in alternating rock colours."""
    rnd = np.random.RandomState(seed)
    parts = []
    k = 11
    base_pts = []
    for i in range(k):
        a = 2 * math.pi * i / k
        rr = 1 + 0.25 * rnd.randn() * 0.5
        base_pts.append((math.cos(a) * w / 2 * rr, math.sin(a) * d / 2 * rr))
    y = 0.0
    mats = [ROCKR, ROCKT, ROCKD, ROCKR, ROCKT, ROCKD]
    for L in range(layers):
        lh = h / layers * (0.8 + 0.4 * rnd.rand())
        shrink = 1.0 - 0.07 * L - (0.05 if L == layers - 1 else 0)
        pts = [(x * shrink, z * shrink) for x, z in base_pts]
        slab = prims.extrude_polygon(pts, lh).rotate("x", 90)   # extrude along Z then stand up
        if slab.volume() < 0: slab = slab.flip()
        b = slab.bounds(); cy = (b[0][1] + b[1][1]) / 2
        slab = slab.translate(0, y + lh / 2 - cy, 0)
        slab = Mesh(slab.verts, slab.faces, [0] * len(slab.faces), [mats[L % len(mats)]]); slab.shading = "auto"; slab.smooth_angle = 40
        parts.append(slab); y += lh
    return parts

def cactus(seed):
    rnd = random.Random(seed)
    sp = []
    H = 2.2 + rnd.random() * 1.6
    sp.append((cyl((0, 0, 0), (0, H, 0), 0.20, 0.17, 14), CACT)); sp.append((sph(0.17, (0, H, 0), 12), CACT))
    for side in (-1, 1):
        if rnd.random() < 0.8:
            y0 = H * (0.35 + 0.25 * rnd.random()); L = 0.5 + 0.5 * rnd.random()
            sp.append((tube_path([(0.1 * side, y0, 0), (0.55 * side, y0 + 0.05, 0), (0.7 * side, y0 + 0.35, 0), (0.7 * side, y0 + L + 0.5, 0)], 0.10, 10), CACT))
    return sp

def build_meshes():
    out = {}
    terr, H = terrain()
    out["desert_terrain"] = [(terr, None)]
    for s in range(4):
        out[f"rock_{s}"] = [(rock(s * 7 + 1, 1.0, [ROCKR, ROCKT, ROCKD, ROCKR][s], 0.75), None)]
    out["rock_big"] = [(rock(41, 3.2, ROCKR, 0.9, 3), None)]
    for s in range(3):
        out[f"cactus_{s}"] = [(m, mat) for m, mat in cactus(s + 5)]
    # mesas (fixed, merged into the terrain-mesh set)
    out["mesa_a"] = [(m, None) for m in strata_mesa(3, 70, 50, 38)]
    out["mesa_b"] = [(m, None) for m in strata_mesa(8, 40, 40, 26)]
    out["mesa_c"] = [(m, None) for m in strata_mesa(12, 110, 60, 52, 7)]
    # ruins
    r = []
    for x, z, hh in [(-3, 0, 5), (3, 0, 4), (0, -5, 3), (-6, -3, 2)]:
        r.append((box((0.9, hh, 0.9), (x, hh / 2, z), 0.04, 1), ROCKT))
        r.append((box((1.1, 0.25, 1.1), (x, hh + 0.12, z), 0.03, 1), ROCKT))
    r.append((box((7.5, 0.6, 1.2), (0, 5.2, 0), 0.05, 1), ROCKT))
    r.append((box((4, 0.4, 3), (4.5, 0.2, 4), 0.03, 1), ROCKT))
    r.append((box((0.5, 3.0, 0.5), (-5, 1.5, 5), 0.04, 1), ROCKD))
    out["ruins"] = r
    # outpost: landing pad, hangar shed, antenna tower, tanks
    o = []
    o.append((cyl((0, 0, 0), (0, 0.4, 0), 9.0, 9.0, 40), PADM))
    o.append((prims.torus(8.2, 0.12, 48, 6).translate(0, 0.41, 0), PADL))
    for a in range(4):
        r_ = math.radians(a * 90 + 45)
        o.append((box((1.6, 0.06, 0.4), (6.0 * math.cos(r_), 0.42, 6.0 * math.sin(r_)), 0.01, 1), PADL))
    o.append((box((14, 0.5, 9), (-18, 0.25, 0), 0.05, 1), CONC))
    o.append((box((12, 6, 8), (-18, 3.5, 0), 0.1, 1), CONC)); o.append((box((12.4, 0.4, 8.4), (-18, 6.7, 0), 0.05, 1), RUST))
    o.append((box((8, 5, 0.4), (-12.1, 3.0, 0), 0.05, 1), PADM))      # open hangar door
    o.append((cyl((-26, 0, 6), (-26, 14, 6), 0.35, 0.25, 12), RUST))
    for k_ in range(3):
        o.append((box((3, 0.2, 0.2), (-26, 4 + 3.5 * k_, 6), 0.02, 1), RUST))
    o.append((cyl((-24, 0, -7), (-24, 4.5, -7), 2.2, 2.2, 24), RUST)); o.append((sph(2.2, (-24, 4.5, -7), 18), RUST))
    o.append((cyl((-29, 0, -6), (-29, 3.5, -6), 1.6, 1.6, 24), RUST))
    out["outpost"] = o
    # spawn pad
    out["spawn_pad"] = [(cyl((0, 0, 0), (0, 0.15, 0), 3.2, 3.2, 32), PADM), (prims.torus(2.9, 0.07, 32, 6).translate(0, 0.16, 0), PADL),
                        (box((0.5, 0.04, 1.6), (0, 0.17, -1.2), 0.005, 1), PADL)]
    return out, H

def layout(H):
    rnd = random.Random(11)
    inst = []
    def hy(x, z): return float(height(x, z))
    def add(t, x, z, yaw=0.0, s=1.0, y=None): inst.append(dict(t=t, x=round(x, 2), z=round(z, 2), y=round(hy(x, z) if y is None else y, 2), yaw=round(yaw, 1), s=round(s, 2)))
    add("outpost", 0, 0, 0, 1, 0)
    # rocks + cacti scattered, kept off the outpost
    for _ in range(140):
        a = rnd.uniform(0, 2 * math.pi); r = rnd.uniform(14, 190)
        x, z = r * math.cos(a), r * math.sin(a)
        if abs(x + 18) < 12 and abs(z) < 8: continue
        k = rnd.random()
        if k < 0.55: add(f"rock_{rnd.randrange(4)}", x, z, rnd.uniform(0, 360), rnd.uniform(0.6, 2.6))
        elif k < 0.60 and r > 25: add("rock_big", x, z, rnd.uniform(0, 360), rnd.uniform(0.8, 1.6))
        else: add(f"cactus_{rnd.randrange(3)}", x, z, rnd.uniform(0, 360), rnd.uniform(0.7, 1.4))
    # mesas around the horizon
    for i, t in enumerate(["mesa_a", "mesa_c", "mesa_b", "mesa_a", "mesa_c", "mesa_b", "mesa_a", "mesa_b"]):
        a = 2 * math.pi * i / 8 + 0.3; r = 210 + 25 * (i % 3)
        add(t, r * math.cos(a), r * math.sin(a), math.degrees(a) + 90, 1.0, hy(r * math.cos(a), r * math.sin(a)) - 2)
    add("mesa_b", 90, -70, 20, 0.8); add("mesa_a", -110, 90, 200, 0.7)
    add("ruins", 38, 22, 25, 1.0); add("ruins", -52, -40, 140, 0.9)
    spawns = []
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2; x, z = 38 * math.cos(a), 38 * math.sin(a)
        add("spawn_pad", x, z, 0, 1.0, 0.0); spawns.append(dict(x=round(x, 2), z=round(z, 2), yawToCentre=round(math.degrees(math.atan2(-x, -z)), 1)))
    return inst, spawns

def sky():
    W, Hh = 2048, 1024
    img = Image.new("RGB", (W, Hh)); px = img.load()
    for y in range(Hh):
        t = y / (Hh - 1)           # 0 top .. 1 bottom
        if t < 0.5:
            u = t / 0.5; c = [int(a + (b - a) * u ** 0.8) for a, b in zip((38, 92, 170), (236, 200, 150))]
        else:
            u = (t - 0.5) / 0.5; c = [int(a + (b - a) * u) for a, b in zip((236, 200, 150), (206, 158, 104))]
        for x in range(W): px[x, y] = tuple(c)
    d = ImageDraw.Draw(img, "RGBA")
    sx, sy = int(W * 0.30), int(Hh * 0.30)
    for r, a in [(260, 18), (170, 30), (100, 60), (52, 140), (30, 255)]:
        d.ellipse((sx - r, sy - r, sx + r, sy + r), fill=(255, 238, 200, a))
    rnd = random.Random(4)
    for _ in range(26):
        cx, cy = rnd.randrange(W), rnd.randrange(int(Hh * 0.12), int(Hh * 0.42)); wd = rnd.randrange(120, 360)
        for k in range(7): d.ellipse((cx + rnd.randrange(-wd // 2, wd // 2), cy + rnd.randrange(-14, 14), cx + wd // 2 + rnd.randrange(wd // 2), cy + 24 + rnd.randrange(22)), fill=(255, 248, 236, 40))
    img = img.filter(ImageFilter.GaussianBlur(3))
    img.save(f"{OUT}/skydome_desert.jpg", quality=90)

if __name__ == "__main__":
    meshes, H = build_meshes()
    for name, items in meshes.items():
        sc = Scene(name)
        merged = []
        for m, mat in items:
            if mat is not None: m = part(m, mat)
            merged.append(m)
        mm = merged[0].merge(*merged[1:]) if len(merged) > 1 else merged[0]
        if name != "desert_terrain": mm.shading = "auto"; mm.smooth_angle = 40
        sc.add(mm, name); sc.export(f"{OUT}/{name}.glb")
        print(name, mm.tri_count)
    inst, spawns = layout(H)
    json.dump(dict(instances=inst, spawns=spawns), open(f"{OUT}/desert_layout.json", "w"))
    json.dump(dict(size=SIZE, n=N, h=[round(float(v), 2) for v in H.flatten()]), open(f"{OUT}/desert_height.json", "w"))
    sky()
    print(len(inst), "instances", len(spawns), "spawns")
