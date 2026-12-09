"""Outpost v2 at the centre of the desert map: landing pad, command building, comms tower, fuel tanks.
Keeps the footprint of v1 so the collision circles still fit: building x -24..-12, z -4..4; tanks (-24,-7) and
(-29,-6); tower (-26, 6); pad radius 9 at the origin, top at y 0.4. glTF space."""
import sys, math, random
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *
from build_map_v2 import (CONC, CONCD, RUST, STEEL, GUN, RUB, HAZ, SANDB, GLASSD, GLOW_R, GLOW_Y, GLOW_C, CONT, sandbag)

PADC  = M("pad_concrete", (0.46, 0.45, 0.43), 0.0, 0.85)
WALLB = M("prefab_wall",  (0.58, 0.55, 0.47), 0.2, 0.7)
ROOF  = M("prefab_roof",  (0.30, 0.31, 0.30), 0.5, 0.6)
LAMPW = M("lamp_white",   (1.0, 0.95, 0.85), 0.0, 0.3, emis=(1.0, 0.94, 0.80))
TANK  = M("tank_white",   (0.82, 0.82, 0.80), 0.4, 0.5)

def pad(sp):
    sp.add(cyl((0, 0, 0), (0, 0.32, 0), 9.2, 9.0, 8), PADC, 0.05, seg=1) if False else sp.add(taper_blk(0, 0.16, 0, 1, 1, 1, 1, 0.32).scale(1, 1, 1), PADC, 0.01) if False else None
    # octagonal slab
    k = 8; R0, R1 = 9.2, 8.9
    ring0 = [(R0 * math.cos(2 * math.pi * i / k + math.pi / 8), R0 * math.sin(2 * math.pi * i / k + math.pi / 8)) for i in range(k)]
    sp.add(prims.extrude_polygon([(x, z) for x, z in ring0], 0.36).rotate("x", 90).translate(0, 0.36, 0) if False else cyl((0, 0, 0), (0, 0.36, 0), R0, R1, 8), PADC, 0.06, seg=1)
    sp.add(cyl((0, 0.36, 0), (0, 0.4, 0), 8.6, 8.6, 8), CONCD, 0.02)
    # markings: yellow ring, H, corner arrows
    sp.add(prims.torus(6.6, 0.18, 64, 4).scale(1, 0.15, 1).translate(0, 0.405, 0), HAZ)
    for sx in (-1, 1):
        sp.add(blk(sx * 1.6 - 0.35, sx * 1.6 + 0.35, 0.4, 0.42, -2.4, 2.4), HAZ, None)
    sp.add(blk(-1.6, 1.6, 0.4, 0.42, -0.35, 0.35), HAZ, None)
    # perimeter lights and tie-downs
    for i in range(16):
        a = 2 * math.pi * i / 16
        x, z = 8.2 * math.cos(a), 8.2 * math.sin(a)
        sp.add(cyl((x, 0.4, z), (x, 0.47, z), 0.16, 0.13, 10), GUN)
        sp.add(sph(0.1, (x, 0.48, z), 8).scale(1, 0.7, 1).translate(0, 0.48 * 0.3, 0) if False else sph(0.09, (x, 0.5, z), 8), GLOW_Y if i % 2 else GLOW_C)
    # skirt with hazard band
    for i in range(32):
        a0 = 2 * math.pi * i / 32; a1 = 2 * math.pi * (i + 1) / 32
        r = R0 + 0.02
        x0, z0, x1, z1 = r * math.cos(a0), r * math.sin(a0), r * math.cos(a1), r * math.sin(a1)
        q = hexa([(x0, 0.05, z0), (x1, 0.05, z1), (x1 * 1.01, 0.05, z1 * 1.01), (x0 * 1.01, 0.05, z0 * 1.01),
                  (x0, 0.28, z0), (x1, 0.28, z1), (x1 * 1.01, 0.28, z1 * 1.01), (x0 * 1.01, 0.28, z0 * 1.01)])
        sp.add(q, HAZ if i % 2 == 0 else RUB, None)

def building(sp):
    cx, cz = -18.0, 0.0
    W, D, H = 12.0, 8.0, 6.0   # along x, along z
    x0, x1, z0, z1 = cx - W / 2, cx + W / 2, cz - D / 2, cz + D / 2
    # plinth
    sp.add(blk(x0 - 0.8, x1 + 0.8, 0, 0.45, z0 - 0.8, z1 + 0.8), CONC, 0.04, seg=1)
    # walls: corrugated prefab panels
    sp.add(blk(x0, x1, 0.45, H, z0, z1), WALLB, 0.04, seg=1)
    for side in (-1, 1):
        zz = cz + side * D / 2
        for k in range(int(W / 0.45)):
            x = x0 + 0.25 + k * 0.45
            sp.add(blk(x - 0.08, x + 0.08, 0.6, H - 0.2, min(zz, zz + side * 0.07), max(zz, zz + side * 0.07)), WALLB, 0.01)
        # window strip
        sp.add(blk(x0 + 1.0, x0 + 7.0, 3.6, 4.6, min(zz, zz + side * 0.1), max(zz, zz + side * 0.1)), GLASSD, 0.01)
        for k in range(7):
            x = x0 + 1.0 + k
            sp.add(blk(x - 0.05, x + 0.05, 3.55, 4.65, min(zz, zz + side * 0.14), max(zz, zz + side * 0.14)), GUN, 0.005)
    # back wall ribs (-x)
    for k in range(int(D / 0.45)):
        z = z0 + 0.25 + k * 0.45
        sp.add(blk(x0 - 0.07, x0, 0.6, H - 0.2, z - 0.08, z + 0.08), WALLB, 0.01)
    # front (+x, faces the pad): big vehicle door half open, framed in hazard stripes
    sp.add(blk(x1, x1 + 0.12, 0.45, 4.8, -3.0, 3.0), GUN, 0.02)
    for k in range(10):
        y = 3.0 + k * 0.18
        sp.add(blk(x1 + 0.12, x1 + 0.17, y, y + 0.12, -2.9, 2.9), STEEL, None)
    sp.add(blk(x1 + 0.05, x1 + 0.1, 0.45, 2.9, -2.9, 2.9), GLASSD, None)    # dark opening below the door
    for sz in (-1, 1):
        sp.add(blk(x1, x1 + 0.3, 0.45, 5.0, sz * 3.0 - 0.3 if sz > 0 else -3.3, sz * 3.3 if sz > 0 else -3.0), HAZ, 0.02)
    sp.add(blk(x1, x1 + 0.3, 4.8, 5.2, -3.3, 3.3), HAZ, 0.02)
    # roof: slight slope, overhang, gutter
    sp.add(taper_blk(cx, H + 0.3, cz, W + 1.0, D + 1.0, W + 0.8, D + 0.4, 0.6), ROOF, 0.04, seg=1)
    # roof gear: two AC units, satellite dish, mast, floodlights toward the pad
    for (ax, az) in ((cx - 3.5, cz - 1.5), (cx - 1.0, cz - 1.5)):
        sp.add(blk(ax - 0.8, ax + 0.8, H + 0.6, H + 1.6, az - 0.6, az + 0.6), STEEL, 0.03)
        sp.add(cyl((ax, H + 1.6, az), (ax, H + 1.66, az), 0.45, 0.45, 18), GUN)
        for k in range(5):
            sp.add(blk(ax - 0.81, ax - 0.79, H + 0.75 + k * 0.16, H + 0.8 + k * 0.16, az - 0.5, az + 0.5), RUB, None)
    dx, dz = cx + 2.5, cz + 1.8
    sp.add(cyl((dx, H + 0.6, dz), (dx, H + 1.8, dz), 0.1, 0.1, 10), GUN)
    dish = prims.uv_sphere(1.1, 24, 12) if hasattr(prims, "uv_sphere") else sph(1.1, (0, 0, 0), 20)
    dish = Mesh([(x, min(y, -0.35) * 0.5, z) for x, y, z in dish.verts], dish.faces)
    sp.add(dish.rotate("x", -35).rotate("y", 50).translate(dx, H + 2.3, dz), TANK)
    sp.add(cyl((dx, H + 2.1, dz), (dx + 0.5, H + 2.8, dz - 0.4), 0.03, 0.03, 6), STEEL)
    sp.add(cyl((cx - 5.0, H + 0.6, cz + 3.0), (cx - 5.0, H + 7.5, cz + 3.0), 0.09, 0.04, 8), STEEL)
    sp.add(sph(0.16, (cx - 5.0, H + 7.6, cz + 3.0), 10), GLOW_R)
    for sz in (-1, 1):
        sp.add(blk(x1 - 0.6, x1 - 0.2, H + 0.6, H + 1.0, sz * 2.4 - 0.25, sz * 2.4 + 0.25), GUN, 0.02)
        sp.add(blk(x1 - 0.2, x1 - 0.17, H + 0.65, H + 0.95, sz * 2.4 - 0.2, sz * 2.4 + 0.2), LAMPW, None)
    # side door with stairs and rail (+z side)
    sp.add(blk(cx + 2.0, cx + 3.2, 0.45, 2.7, z1, z1 + 0.08), GUN, 0.01)
    for k in range(3):
        sp.add(blk(cx + 1.8, cx + 3.4, 0.0, 0.45 - k * 0.15, z1 + 0.8 + k * 0.4, z1 + 1.2 + k * 0.4), CONC, 0.02)
    sp.add(blk(cx + 2.0, cx + 3.2, 2.7, 2.85, z1, z1 + 0.6), ROOF, 0.01)
    sp.add(sph(0.1, (cx + 2.6, 2.6, z1 + 0.12), 8), GLOW_Y)
    # sandbag nest by the front corner
    for row in range(2):
        for i in range(7):
            a = math.radians(-60 + i * 20)
            sandbag(sp, x1 + 2.0 + 1.8 * math.cos(a), row * 0.3, z0 - 0.8 + 1.8 * math.sin(a), -math.degrees(a))
    # stencil band
    sp.add(blk(x0 + 0.4, x0 + 3.6, 1.0, 1.25, z0 - 0.12, z0 - 0.08), HAZ, 0.005)

def tower(sp):
    x, z = -26.0, 6.0
    H = 14.0
    for sx in (-1, 1):
        for sz in (-1, 1):
            sp.add(limb((x + sx * 1.1, 0, z + sz * 1.1), (x + sx * 0.35, H, z + sz * 0.35), [(0, 0.12, 0.12), (1, 0.09, 0.09)]), RUST, 0.01)
    for k in range(6):
        t0, t1 = k / 6, (k + 1) / 6
        w0, w1 = 1.1 - 0.75 * t0, 1.1 - 0.75 * t1
        for (a, b) in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            sp.add(limb((x + a[0] * w0, t0 * H, z + a[1] * w0), (x + b[0] * w1, t1 * H, z + b[1] * w1), [(0, 0.05, 0.05), (1, 0.05, 0.05)]), RUST, 0.006)
            sp.add(limb((x + a[0] * w1, t1 * H, z + a[1] * w1), (x + b[0] * w1, t1 * H, z + b[1] * w1), [(0, 0.06, 0.06), (1, 0.06, 0.06)]), RUST, 0.006)
    sp.add(blk(x - 1.0, x + 1.0, H - 0.1, H + 0.1, z - 1.0, z + 1.0), GUN, 0.02)
    for d in (0, 120, 240):
        a = math.radians(d)
        sp.add(blk(-0.35, 0.35, -0.5, 0.5, -0.08, 0.08).rotate("y", -d).translate(x + 0.6 * math.cos(a), H + 0.8, z + 0.6 * math.sin(a)), STEEL, 0.02)
    sp.add(cyl((x, H, z), (x, H + 3.0, z), 0.06, 0.03, 8), STEEL)
    sp.add(sph(0.18, (x, H + 3.05, z), 10), GLOW_R)
    sp.add(blk(x - 1.6, x + 1.6, 0, 0.4, z - 1.6, z + 1.6), CONC, 0.03)

def tanks(sp):
    for (x, z, r, h) in ((-24.0, -7.0, 2.1, 4.4), (-29.0, -6.0, 1.5, 3.4)):
        sp.add(blk(x - r - 0.4, x + r + 0.4, 0, 0.35, z - r - 0.4, z + r + 0.4), CONC, 0.03)
        sp.add(cyl((x, 0.35, z), (x, 0.35 + h, z), r, r, 28), TANK)
        top = sph(r, (0, 0, 0), 24)
        top = Mesh([(vx, max(vy, 0.0) * 0.35, vz) for vx, vy, vz in top.verts], top.faces)
        sp.add(top.translate(x, 0.35 + h, z), TANK)
        for y in (0.35 + h * 0.25, 0.35 + h * 0.75):
            sp.add(cyl((x, y - 0.06, z), (x, y + 0.06, z), r + 0.03, r + 0.03, 28), RUST)
        sp.add(cyl((x, 0.35 + h * 0.48, z), (x, 0.35 + h * 0.56, z), r + 0.02, r + 0.02, 28), HAZ)
        # ladder
        for lz in (z + r * 0.25, z - r * 0.25):
            sp.add(blk(x + r + 0.08, x + r + 0.12, 0.35, 0.35 + h + 0.4, lz - 0.02, lz + 0.02), STEEL, None)
        for k in range(int(h / 0.32)):
            y = 0.6 + k * 0.32
            sp.add(blk(x + r + 0.08, x + r + 0.12, y, y + 0.03, z - r * 0.25, z + r * 0.25), STEEL, None)
    # pipes from the tanks into the building
    sp.add(tube_path([(-22.0, 0.8, -6.0), (-20.5, 0.8, -5.0), (-20.5, 1.6, -4.1)], 0.12, 10), RUST)
    sp.add(tube_path([(-27.6, 0.6, -5.2), (-25.5, 0.6, -4.6), (-24.0, 0.9, -4.1)], 0.09, 10), RUST)

def outpost():
    sp = P("outpost", "Outpost", "prop")
    pad(sp); building(sp); tower(sp); tanks(sp)
    return sp

if __name__ == "__main__":
    import build_map_v2 as BV, pickle, os
    sp = outpost()
    print("tris", sp.tris())
    m = BV.export(sp, "outpost", 2.5)
    d = pickle.load(open("/tmp/map_v2_meshes.pkl", "rb")) if os.path.exists("/tmp/map_v2_meshes.pkl") else {}
    d["outpost"] = m
    pickle.dump(d, open("/tmp/map_v2_meshes.pkl", "wb"))
    from production3d import render
    render.contact_sheet(BV.colorize_c(m), "/tmp/pv_outpost.png", size=520, views=("iso", "iso_back"), shadows=True)
