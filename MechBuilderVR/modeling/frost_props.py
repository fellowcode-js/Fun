"""Frost Rift props (SDK space, origin on the ground). Each builder returns (kit, colliders) where colliders is a list of
(dx, dzg, radius, top) circles in the prop's local layout space (x right, zg = -z)."""
import numpy as np

from mkit import M, MATS
from hskit import R_euler

PM = MATS + [
    dict(name="screen_dark", color=(0.02, 0.03, 0.04, 1), metal=0.0, rough=0.3),
    dict(name="snow", color=(0.93, 0.96, 1.0, 1), metal=0.0, rough=0.8, tex="snow", tex_size=256, tex_fmt="jpg", tile=3.0),
    dict(name="rock", color=(0.78, 0.76, 0.75, 1), metal=0.0, rough=0.9, tex="rock", tex_size=256, tex_fmt="jpg", tile=3.0, bump=1.2),
    dict(name="ice", color=(0.72, 0.88, 1.0, 1), metal=0.05, rough=0.15, tex="ice", tex_size=256, tex_fmt="jpg", tile=3.0),
    dict(name="pine", color=(0.1, 0.24, 0.16, 1), metal=0.0, rough=0.95),
    dict(name="bark", color=(0.2, 0.13, 0.09, 1), metal=0.0, rough=0.95),
    dict(name="concrete", color=(0.55, 0.57, 0.6, 1), metal=0.0, rough=0.85, tex="panel_paint", tex_size=256, tex_fmt="jpg", tile=3.0),
    dict(name="c_red", color=(0.52, 0.12, 0.1, 1), metal=0.2, rough=0.55, tex="panel_paint", tex_size=256, tex_fmt="jpg", tile=1.6),
    dict(name="c_blue", color=(0.1, 0.24, 0.48, 1), metal=0.2, rough=0.55, tex="panel_paint", tex_size=256, tex_fmt="jpg", tile=1.6),
    dict(name="c_green", color=(0.12, 0.34, 0.22, 1), metal=0.2, rough=0.55, tex="panel_paint", tex_size=256, tex_fmt="jpg", tile=1.6),
    dict(name="c_orange", color=(0.85, 0.36, 0.06, 1), metal=0.2, rough=0.55, tex="panel_paint", tex_size=256, tex_fmt="jpg", tile=1.6),
    dict(name="burnt", color=(0.12, 0.1, 0.09, 1), metal=0.4, rough=0.8, tex="gunmetal", tex_size=256, tex_fmt="jpg", tile=2.0),
]


def K():
    import functools
    k = M(PM); k.sub_edge = 1.2; k.sub_depth = 2; k.thin = 0.02
    k.tube = functools.partial(k.tube, seg=6)      # lattice and poles: 6 sides is plenty at this distance
    return k


def blob(k, r, seed, mat="rock", squash=(1, 0.8, 1), n=26, cut=-0.25):
    rng = np.random.default_rng(seed)
    pts = []
    for _ in range(n):
        v = rng.normal(size=3); v /= np.linalg.norm(v)
        rr = r * (0.72 + 0.4 * rng.random())
        pts.append(v * rr * np.asarray(squash))
    p = np.array(pts); p[:, 1] = np.maximum(p[:, 1], cut * r)
    p[:, 1] -= cut * r  # sit on the ground
    k.hull(p, mat)
    return k


def rock(i):
    r = [2.2, 3.6, 5.6, 9.0][i]
    k = K(); k.tile_hint = 3
    blob(k, r, 100 + i, squash=(1.1, 0.85 if i < 3 else 1.1, 1.0))
    if i >= 1:
        k.hull(np.array([(np.cos(a) * r * 0.55, r * 0.78 + 0.05, np.sin(a) * r * 0.5) for a in np.linspace(0, 6.28, 8, endpoint=False)] +
                        [(0, r * 0.95, 0)]), "snow")   # snow cap
    return k, [(0, 0, r * 0.85, r * 0.9)]


def spire(i):
    k = K(); rng = np.random.default_rng(40 + i)
    n = 4 + i
    for j in range(n):
        a = rng.random() * 6.28; d = (0.3 + rng.random() * 1.4) * (0 if j == 0 else 1)
        h = (9 + 6 * rng.random()) * (1.0 if j == 0 else 0.6 + 0.3 * rng.random()); w = 1.2 + rng.random() * 1.2
        base = np.array([np.cos(a) * d, 0, np.sin(a) * d])
        tilt = np.array([np.cos(a), 0, np.sin(a)]) * (0.12 + 0.18 * rng.random())
        top = base + np.array([0, h, 0]) + tilt * h
        k.prism(base, top, w, w * 0.8, 0.12, 0.1, "ice", 0.05, side=(1, 0, 0))
    k.hull(np.array([(np.cos(a) * 2.6, 0, np.sin(a) * 2.6) for a in np.linspace(0, 6.28, 9, endpoint=False)] + [(0, 0.9, 0)]), "snow")
    return k, [(0, 0, 2.4, 10)]


def pine(i):
    h = [9.0, 13.0][i]
    k = K()
    k.cyl((0, 1.6, 0), 0.4, 3.2, "bark", seg=8, bevel=0.03)
    layers = 4 + i
    for j in range(layers):
        t = j / (layers - 1)
        y0 = 2.2 + t * (h - 4.5); rad = (3.3 - 2.2 * t) * (1 + 0.15 * i)
        cone = [(np.cos(a) * rad, y0, np.sin(a) * rad) for a in np.linspace(0, 6.28, 9, endpoint=False)] + [(0, y0 + 2.8 + 0.4 * i, 0)]
        k.hull(np.array(cone), "pine")
        cap = [(np.cos(a) * rad * 0.62, y0 + 1.15, np.sin(a) * rad * 0.62) for a in np.linspace(0, 6.28, 9, endpoint=False)] + [(0, y0 + 2.84 + 0.4 * i, 0)]
        k.hull(np.array(cap), "snow", occlude=False)
    return k, [(0, 0, 0.8, h - 1)]


def drift():
    k = K()
    pts = [(np.cos(a) * 5.0, 0, np.sin(a) * 2.3) for a in np.linspace(0, 6.28, 12, endpoint=False)] + [(-0.5, 1.1, 0.1), (1.2, 0.9, -0.2)]
    k.hull(np.array(pts), "snow")
    return k, []


def pad(r, glow_r, name):
    k = K(); k.thin = 0.01
    k.cyl((0, 0.15, 0), r, 0.3, "concrete", seg=36, bevel=0.06)
    k.cyl((0, 0.32, 0), r * 0.82, 0.04, "gunmetal", seg=36, bevel=0.005, occlude=False)
    k.cyl((0, 0.35, 0), glow_r, 0.04, "glow_cyan", seg=36, bevel=0.003, occlude=False)
    k.cyl((0, 0.38, 0), glow_r - 0.35, 0.04, "gunmetal", seg=36, bevel=0.003, occlude=False)
    for i in range(8):
        a = i * np.pi / 4
        k.slab((np.cos(a) * r * 0.9, 0.32, np.sin(a) * r * 0.9), (0.9, 0.04, 0.4), "hazard_yellow" if i % 2 == 0 else "hazard_black", 0.005, ry=-np.degrees(a) + 0, occlude=False)
    return k, []


def spawn_pad(): return pad(5.5, 3.6, "spawn")
def pickup_pad(): return pad(1.8, 1.1, "pickup")


def barrier():
    k = K()
    k.prism((0, 0.0, 0), (0, 1.25, 0), 1.0, 4.0, 0.45, 4.0, "concrete", 0.08, side=(1, 0, 0))
    k.stripes((0.0, 0.9, 2.02), (0.4, 0.35), 4, np.eye(3))
    return k, [(-1.4, 0, 1.0, 1.25), (0, 0, 1.0, 1.25), (1.4, 0, 1.0, 1.25)]


def container_stack(variant):
    k = K()
    cols = ["c_red", "c_blue", "c_green", "c_orange"]
    def box(x, y, z, mat, ry=0):
        k.slab((x, y + 1.3, z), (6.0, 2.6, 2.5), mat, 0.05, ry=ry)
        for i in range(-2, 3):
            k.slab((x, y + 1.3, z + (1.26 if ry == 0 else 0)), (0.12, 2.4, 0.04), "gunmetal", 0.01, ry=ry, occlude=False) if i == 0 else None
        k.slab((x, y + 2.64, z), (6.1, 0.06, 2.6), "snow", 0.02, ry=ry, occlude=False)
    box(0, 0, -1.4, cols[variant % 4]); box(0.6, 0, 1.4, cols[(variant + 1) % 4])
    if variant % 2 == 0:
        box(0.2, 2.6, 0, cols[(variant + 2) % 4], ry=6)
    return k, [(-2, -1.4, 2.0, 2.7), (2, -1.4, 2.0, 2.7), (-2, 1.4, 2.0, 2.7), (2.6, 1.4, 2.0, 2.7)]


def pylon():
    k = K()
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.tube((sx * 1.6, 0, sz * 1.6), (sx * 0.45, 14, sz * 0.45), 0.14, "steel")
    for y in (3.5, 7.5, 11.0):
        w = 1.6 - (y / 14) * 1.15
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            k.tube((a[0] * w, y, a[1] * w), (b[0] * w, y, b[1] * w), 0.08, "steel")
        k.tube((-w, y, -w), (w, y + 3.5 - y * 0.0, w) if False else (w, y, w), 0.05, "steel")
    k.slab((0, 13.6, 0), (5.2, 0.14, 0.14), "steel", 0.02); k.slab((0, 11.9, 0), (3.8, 0.14, 0.14), "steel", 0.02)
    for x in (-2.5, 2.5, -1.8, 1.8):
        k.tube((x, 13.6 if abs(x) > 2 else 11.9, 0), (x, (13.6 if abs(x) > 2 else 11.9) - 0.7, 0), 0.07, "gunmetal")
    return k, [(0, 0, 1.7, 14)]


def tower():
    k = K()
    H = 24.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.tube((sx * 2.4, 0, sz * 2.4), (sx * 0.6, H, sz * 0.6), 0.18, "steel")
    for t in np.linspace(0.12, 0.92, 8):
        y = t * H; w = 2.4 - 1.8 * t
        ys = y + H * 0.1
        w2 = 2.4 - 1.8 * (ys / H)
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            k.tube((a[0] * w, y, a[1] * w), (b[0] * w, y, b[1] * w), 0.07, "steel")
        k.tube((-w, y, -w), (w2, ys, -w2), 0.05, "steel"); k.tube((w, y, w), (-w2, ys, w2), 0.05, "steel")
    k.slab((0, H + 0.2, 0), (2.0, 0.5, 2.0), "gunmetal", 0.05)
    k.tube((0, H + 0.4, 0), (0, H + 6, 0), 0.08, "steel")
    k.cyl((0, H + 6.1, 0), 0.22, 0.4, "glow_red", seg=10, bevel=0.01, occlude=False)
    k.cyl((1.2, H - 4, 0), 1.0, 0.18, "paint_secondary", axis="z", seg=20, bevel=0.02, R=R_euler(ry=90))
    k.slab((0, 0.6, 0), (6.2, 1.2, 6.2), "concrete", 0.1)
    return k, [(0, 0, 3.2, 24)]


def outpost():
    k = K()
    # landing pad
    k.cyl((0, 0.18, 12), 14.5, 0.36, "concrete", seg=40, bevel=0.1)
    k.cyl((0, 0.40, 12), 11.5, 0.05, "gunmetal", seg=40, bevel=0.01, occlude=False)
    k.cyl((0, 0.43, 12), 9.0, 0.05, "glow_hot", seg=40, bevel=0.005, occlude=False)
    k.cyl((0, 0.47, 12), 8.5, 0.05, "gunmetal", seg=40, bevel=0.005, occlude=False)
    k.slab((0, 0.52, 12), (1.2, 0.05, 6.5), "paint_accent", 0.01, occlude=False); k.slab((0, 0.52, 12), (5.0, 0.05, 1.2), "paint_accent", 0.01, occlude=False)
    # main hall at the back
    k.slab((0, 3.2, -14), (22, 6.4, 10), "concrete", 0.2)
    k.slab((0, 6.6, -14), (23.5, 0.5, 11.5), "paint_secondary", 0.1)
    k.slab((0, 7.0, -14), (22, 0.5, 10.5), "snow", 0.1, occlude=False)
    k.slab((0, 4.2, -8.85), (16, 1.3, 0.12), "glass", 0.0, occlude=False)
    k.light((0, 4.2, -8.8), (15.6, 0.08, 0.04), "glow_cyan")
    for sx in (-1, 1):
        k.slab((sx * 8, 2.0, -8.85), (3.2, 3.6, 0.2), "c_orange", 0.05)
        k.stripes((sx * 8, 3.7, -8.74), (3.0, 0.25), 6)
    # barracks
    for sx in (-1, 1):
        k.slab((sx * 20, 2.2, -2), (6.0, 4.4, 11), "paint_secondary", 0.12)
        k.slab((sx * 20, 4.6, -2), (6.6, 0.4, 11.8), "snow", 0.1, occlude=False)
        k.light((sx * 16.95, 2.6, -2), (0.05, 0.5, 8), "glow_green" if sx > 0 else "glow_hot")
    # mast and flood lights
    k.tube((10, 0, -6), (10, 16, -6), 0.22, "steel"); k.cyl((10, 16.1, -6), 0.3, 0.4, "glow_red", seg=10, bevel=0.01, occlude=False)
    for a in range(4):
        ang = np.pi / 2 * a + 0.4
        x, z = np.cos(ang) * 16.5, 12 + np.sin(ang) * 16.5
        k.tube((x, 0, z), (x, 7.5, z), 0.14, "steel")
        k.slab((x, 7.6, z), (1.0, 0.4, 0.6), "gunmetal", 0.05); k.light((x, 7.35, z), (0.8, 0.05, 0.4), "glow_hot")
    # fuel tanks
    for sx in (-1, 1):
        k.cyl((sx * 8, 2.0, 2), 2.0, 4.0, "steel", seg=18, bevel=0.1); k.cyl((sx * 8, 4.05, 2), 1.6, 0.2, "gunmetal", seg=18, bevel=0.02)
    cols = [(x, -14, 5.5, 7) for x in (-8, -4, 0, 4, 8)] + [(sx * 20, z, 3.6, 4.6) for sx in (-1, 1) for z in (-5, -2, 1)]
    cols += [(10, 6, 0.6, 16)] + [(sx * 8, -2, 2.2, 4.2) for sx in (-1, 1)]
    return k, cols


def hangar():
    k = K()
    k.slab((0, 4.2, 0), (30, 8.4, 16), "concrete", 0.25)
    k.hull(np.array([(-15.6, 8.3, -8.6), (15.6, 8.3, -8.6), (15.6, 8.3, 8.6), (-15.6, 8.3, 8.6), (-13, 11.2, -4), (13, 11.2, -4), (13, 11.2, 4), (-13, 11.2, 4)]), "paint_secondary")
    k.slab((0, 11.35, 0), (26, 0.3, 8.4), "snow", 0.1, occlude=False)
    k.slab((0, 3.6, 8.1), (14, 7.2, 0.4), "screen_dark", 0.05)                 # open doorway
    k.slab((0, 7.5, 8.15), (15, 0.6, 0.5), "paint_accent", 0.05)
    k.stripes((0, 0.4, 8.5), (14, 0.5), 14)
    for sx in (-1, 1):
        k.light((sx * 7.6, 3.6, 8.4), (0.15, 6.6, 0.06), "glow_hot")
    return k, [(x, 0, 8.2, 11) for x in (-11, -5.5, 0, 5.5, 11)]


def wreck():
    k = K()
    R = R_euler(rx=9, rz=-6)
    k.cyl((0, 3.4, 0), 3.2, 18, "burnt", axis="z", seg=16, bevel=0.1, R=R)
    k.cyl((0, 3.5, 2.5), 3.25, 2.6, "paint_secondary", axis="z", seg=16, bevel=0.05, R=R)
    k.hull(np.array([(-3, 1.4, -9), (3, 1.4, -9), (2.2, 5.2, -9.2), (-2.2, 5.2, -9.2), (0, 3.4, -13.5)]), "burnt")   # broken nose
    k.slab((-6.5, 2.4, 1.5), (7, 0.35, 4.5), "burnt", 0.05, rx=14, rz=-18)       # wing
    k.slab((6.5, 2.6, 2.0), (6, 0.35, 3.8), "burnt", 0.05, rx=-8, rz=12)
    k.slab((0, 6.2, 6.5), (0.4, 3.6, 3.4), "burnt", 0.05, rx=-10)                  # tail fin
    k.light((0, 3.3, -9.5), (1.4, 0.3, 0.05), "glow_red")
    for z in (-3, 3):
        k.prism((0.6, 5.4, z), (3.8, 3.4, z + 1.0), 0.2, 0.3, 0.1, 0.2, "steel", 0.02)
    k.slab((0, 0.35, -2), (14, 0.5, 7), "snow", 0.1, occlude=False)
    return k, [(0, -6, 3.4, 6.5), (0, 0, 3.4, 6.5), (0, 6, 3.4, 6)]


def dish():
    k = K()
    k.slab((0, 1.6, 0), (6, 3.2, 6), "paint_secondary", 0.15)
    k.slab((0, 3.3, 0), (6.4, 0.3, 6.4), "snow", 0.05, occlude=False)
    k.tube((0, 3.2, 0), (0, 5.6, 0), 0.35, "steel")
    k.cyl((0, 7.2, 0.6), 3.6, 0.35, "concrete", axis="z", seg=28, bevel=0.05, R=R_euler(rx=-35))
    k.cyl((0, 7.2, 0.6), 1.2, 0.5, "glow_cyan", axis="z", seg=16, bevel=0.01, R=R_euler(rx=-35), occlude=False)
    k.tube((0, 7.2, 0.6), (0, 8.9, 2.4), 0.07, "steel")
    k.sphere((0, 9.0, 2.5), 0.28, "glow_red", seg=8, occlude=False)
    return k, [(0, 0, 3.8, 4)]


BUILDERS = {
    "frost_rock_0": lambda: rock(0), "frost_rock_1": lambda: rock(1), "frost_rock_2": lambda: rock(2), "frost_rock_3": lambda: rock(3),
    "frost_spire_0": lambda: spire(0), "frost_spire_1": lambda: spire(1),
    "frost_pine_0": lambda: pine(0), "frost_pine_1": lambda: pine(1),
    "frost_drift": drift, "frost_spawn_pad": spawn_pad, "frost_pickup_pad": pickup_pad, "frost_barrier": barrier,
    "frost_containers_0": lambda: container_stack(0), "frost_containers_1": lambda: container_stack(1),
    "frost_pylon": pylon, "frost_tower": tower, "frost_outpost": outpost, "frost_hangar": hangar, "frost_wreck": wreck, "frost_dish": dish,
}


def build_all(out_dir, ao=True):
    import os
    colliders = {}
    tris = {}
    for name, fn in BUILDERS.items():
        k, cols = fn()
        big = name in ("frost_outpost", "frost_hangar", "frost_tower", "frost_wreck")
        tris[name] = k.build_part(os.path.join(out_dir, name + ".glb"), name, ao=ao, voxel=0.25 if big else 0.12, ao_scale=4.0 if big else 2.5)
        colliders[name] = cols
    return colliders, tris
