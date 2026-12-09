"""Hangar lobby v2: a real mech maintenance hangar, built in sections so each gets its own texture.

glTF space (front = -Z, the game flips Z). Footprint x in [-14, 14], z in [-20, 20], 12 m tall.
Fixed points used by the game (glTF): mech pad centre (0, 0, -8); terminal (0, 0, 15.5); roster board centre
(0, 6.9, 19.45) on the back wall; workbench (8, 0, 4); the big doorway is the -Z wall.
"""
import sys, os, math, random
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *

OUT = "/home/claude/mechvr/out/lobby"
os.makedirs(OUT, exist_ok=True)

X, Z, H = 14.0, 20.0, 12.0
CONC   = M("concrete_floor", (0.36, 0.36, 0.37), 0.0, 0.85)
PLATE  = M("floor_plate",    (0.24, 0.25, 0.27), 0.6, 0.55)
PLATE2 = M("floor_plate_lt", (0.31, 0.32, 0.34), 0.6, 0.55)
WALLP  = M("wall_panel",     (0.40, 0.42, 0.45), 0.4, 0.65)
WALLD  = M("wall_dark",      (0.20, 0.21, 0.23), 0.5, 0.60)
BEAM   = M("beam",           (0.27, 0.29, 0.32), 0.7, 0.50)
ORANGE = M("hangar_orange",  (0.95, 0.42, 0.06), 0.2, 0.50)
YEL    = M("hazard_yellow",  (0.96, 0.74, 0.08), 0.1, 0.55)
BLK    = M("hazard_black",   (0.06, 0.06, 0.07), 0.0, 0.70)
STEELM = M("steel",          (0.62, 0.64, 0.67), 0.85, 0.35)
GUNM   = M("gunmetal",       (0.13, 0.14, 0.16), 0.70, 0.45)
RUBB   = M("rubber",         (0.05, 0.05, 0.06), 0.0, 0.90)
RED    = M("fire_red",       (0.75, 0.08, 0.06), 0.2, 0.50)
LAMP   = M("lamp",           (1.0, 0.95, 0.86), 0.0, 0.3, emis=(1.0, 0.94, 0.82))
LAMPC  = M("lamp_cyan",      (0.1, 0.85, 1.0), 0.0, 0.3, emis=(0.1, 0.85, 1.0))
LAMPO  = M("lamp_orange",    (1.0, 0.45, 0.10), 0.0, 0.3, emis=(1.0, 0.45, 0.10))
LAMPR  = M("lamp_red",       (1.0, 0.12, 0.10), 0.0, 0.3, emis=(1.0, 0.12, 0.10))
SKY    = M("window_sky",     (0.85, 0.72, 0.52), 0.0, 0.3, emis=(0.55, 0.47, 0.34))
CRATE  = M("crate_olive",    (0.32, 0.35, 0.22), 0.2, 0.7)
BLUEP  = M("paint_blue",     (0.16, 0.30, 0.44), 0.3, 0.6)

PAD = (0.0, -8.0)

# where the light comes from (for the baked lighting): hanging lamps and skylights. (x, y, z, intensity, radius)
LIGHTS = []

def hw(w=0.02):
    return w

# ------------------------------------------------------------------------------------------------ helpers
def ibeam(sp, x, z, h, w=0.5, d=0.35, axis_face="x"):
    """Vertical I-beam column: two flanges + web, with a base plate and bolts."""
    t = 0.05
    if axis_face == "x":  # flanges face +-x (column on a side wall)
        sp.add(blk(x - w / 2, x - w / 2 + t, 0, h, z - d / 2, z + d / 2), BEAM, 0.01)
        sp.add(blk(x + w / 2 - t, x + w / 2, 0, h, z - d / 2, z + d / 2), BEAM, 0.01)
        sp.add(blk(x - w / 2, x + w / 2, 0, h, z - 0.03, z + 0.03), BEAM, 0.008)
    else:
        sp.add(blk(x - d / 2, x + d / 2, 0, h, z - w / 2, z - w / 2 + t), BEAM, 0.01)
        sp.add(blk(x - d / 2, x + d / 2, 0, h, z + w / 2 - t, z + w / 2), BEAM, 0.01)
        sp.add(blk(x - 0.03, x + 0.03, 0, h, z - w / 2, z + w / 2), BEAM, 0.008)
    sp.add(blk(x - w / 2 - 0.12, x + w / 2 + 0.12, 0, 0.06, z - d / 2 - 0.12, z + d / 2 + 0.12), GUNM, 0.01)
    for sx in (-1, 1):
        for sz in (-1, 1):
            sp.add(cyl((x + sx * (w / 2 + 0.06), 0.06, z + sz * (d / 2 + 0.06)), (x + sx * (w / 2 + 0.06), 0.1, z + sz * (d / 2 + 0.06)), 0.025, 0.025, 6), STEELM)

def railing(sp, a, b, y, h=1.05, post=1.5):
    """Handrail from a to b (x, z) at floor height y: top rail, mid rail, posts, toe board."""
    ax, az = a; bx, bz = b
    L = math.hypot(bx - ax, bz - az)
    n = max(1, int(L / post))
    for i in range(n + 1):
        t = i / n
        px, pz = ax + (bx - ax) * t, az + (bz - az) * t
        sp.add(blk(px - 0.03, px + 0.03, y, y + h, pz - 0.03, pz + 0.03), YEL, 0.008)
    for yy, th in ((y + h, 0.05), (y + h * 0.5, 0.035)):
        sp.add(limb((ax, yy, az), (bx, yy, bz), [(0, th, th), (1, th, th)]), YEL, 0.008)
    sp.add(limb((ax, y + 0.08, az), (bx, y + 0.08, bz), [(0, 0.02, 0.15), (1, 0.02, 0.15)]), GUNM, 0.004)

def grate(sp, x0, x1, z0, z1, y, mat=GUNM):
    """Grated walkway deck: frame plus slats."""
    sp.add(blk(x0, x1, y - 0.08, y, z0, z0 + 0.08), mat, 0.008)
    sp.add(blk(x0, x1, y - 0.08, y, z1 - 0.08, z1), mat, 0.008)
    sp.add(blk(x0, x0 + 0.08, y - 0.08, y, z0, z1), mat, 0.008)
    sp.add(blk(x1 - 0.08, x1, y - 0.08, y, z0, z1), mat, 0.008)
    along_x = (x1 - x0) >= (z1 - z0)
    if along_x:
        n = int((z1 - z0) / 0.16)
        for i in range(1, n):
            z = z0 + i * (z1 - z0) / n
            sp.add(blk(x0 + 0.08, x1 - 0.08, y - 0.06, y - 0.01, z - 0.02, z + 0.02), mat, None)
    else:
        n = int((x1 - x0) / 0.16)
        for i in range(1, n):
            x = x0 + i * (x1 - x0) / n
            sp.add(blk(x - 0.02, x + 0.02, y - 0.06, y - 0.01, z0 + 0.08, z1 - 0.08), mat, None)
    # support beams under it
    sp.add(blk(x0, x1, y - 0.3, y - 0.08, (z0 + z1) / 2 - 0.08, (z0 + z1) / 2 + 0.08), BEAM, 0.01) if along_x else \
        sp.add(blk((x0 + x1) / 2 - 0.08, (x0 + x1) / 2 + 0.08, y - 0.3, y - 0.08, z0, z1), BEAM, 0.01)

def hazard_band(sp, x0, x1, z, y0, y1, n=None, depth=0.02):
    """Black/yellow diagonal-ish stripes on a wall face at z (facing -z), from x0 to x1."""
    w = x1 - x0
    n = n or max(2, int(w / 0.5))
    for i in range(n):
        xa = x0 + i * w / n; xb = xa + w / n
        sp.add(blk(xa, xb, y0, y1, z - depth, z), YEL if i % 2 == 0 else BLK, 0.003)

def pipe_run(sp, a, b, r, mat, brackets=3.0):
    sp.add(cylx(a, b, r, r, 14), mat)
    L = math.dist(a, b)
    n = max(1, int(L / brackets))
    for i in range(n + 1):
        t = i / n
        p = tuple(a[k] + (b[k] - a[k]) * t for k in range(3))
        sp.add(cylx(tuple(p[k] - (b[k] - a[k]) / L * 0.05 for k in range(3)), tuple(p[k] + (b[k] - a[k]) / L * 0.05 for k in range(3)), r * 1.35, r * 1.35, 14), GUNM)

def wall_lamp(sp, x, y, z, face):
    """Caged bulkhead lamp on a wall. face = +1/-1 along x for side walls, or 'z' for the back wall (facing -z)."""
    if face == "z":
        sp.add(blk(x - 0.25, x + 0.25, y - 0.15, y + 0.15, z - 0.12, z), GUNM, 0.015)
        sp.add(blk(x - 0.2, x + 0.2, y - 0.1, y + 0.1, z - 0.16, z - 0.12), LAMP, 0.005)
        LIGHTS.append((x, y, z - 0.6, 0.9, 7.0))
    else:
        sx = face
        sp.add(blk(x - 0.12 * (1 - sx) / 2 - 0.12 * (1 + sx) / 2 + (0.0 if sx < 0 else 0.0), x + 0.12, y - 0.15, y + 0.15, z - 0.25, z + 0.25) if False else
               blk(min(x, x + sx * 0.12), max(x, x + sx * 0.12), y - 0.15, y + 0.15, z - 0.25, z + 0.25), GUNM, 0.015)
        x2 = x + sx * 0.12
        sp.add(blk(min(x2, x2 + sx * 0.04), max(x2, x2 + sx * 0.04), y - 0.1, y + 0.1, z - 0.2, z + 0.2), LAMP, 0.005)
        LIGHTS.append((x + sx * 0.6, y, z, 0.9, 7.0))

# ------------------------------------------------------------------------------------------------ floor + pad
def floor():
    sp = P("hangar_floor", "Hangar floor", "lobby")
    sp.add(blk(-X - 0.6, X + 0.6, -0.4, 0.0, -Z - 1.0, Z + 0.6), CONC, 0.02)
    rnd = random.Random(2)
    # steel deck plates in a 4 m grid with a small gap; alternate shades
    for ix in range(-3, 4):
        for iz in range(-5, 5):
            x0, z0 = ix * 4.0, iz * 4.0
            cx, cz = x0, z0 + 2.0
            if abs(cx) > X - 0.5 or abs(cz) > Z - 0.5: continue
            if math.hypot(cx - PAD[0], cz - PAD[1]) < 7.5: continue  # the pad sits here
            sp.add(blk(cx - 1.96, cx + 1.96, 0.0, 0.03, cz - 1.96, cz + 1.96), PLATE if (ix + iz) % 2 else PLATE2, 0.01)
            # bolts at the plate corners
            for sx in (-1, 1):
                for sz in (-1, 1):
                    sp.add(cyl((cx + sx * 1.8, 0.03, cz + sz * 1.8), (cx + sx * 1.8, 0.045, cz + sz * 1.8), 0.035, 0.03, 6), STEELM)
    # walkway lines from the doorway to the back wall, and around the pad
    for sx in (-1, 1):
        sp.add(blk(sx * 9.6 - 0.1, sx * 9.6 + 0.1, 0.03, 0.04, -Z + 0.5, Z - 0.5), YEL, None)
    sp.add(blk(-9.6, 9.6, 0.03, 0.04, 2.4, 2.6), YEL, None)
    # drain grates
    for z in (-15.0, 0.0, 10.0):
        sp.add(blk(-0.6, 0.6, 0.0, 0.035, z - 0.25, z + 0.25), GUNM, 0.005)
        for k in range(6):
            sp.add(blk(-0.55 + k * 0.2, -0.5 + k * 0.2, 0.035, 0.04, z - 0.2, z + 0.2), RUBB, None)
    # tie-down rings
    for (x, z) in [(-6, 0), (6, 0), (-6, 8), (6, 8), (-11, -14), (11, -14)]:
        sp.add(prims.torus(0.12, 0.025, 12, 6).translate(x, 0.045, z), STEELM)
    # doorway threshold rails
    for sx in (-1, 1):
        sp.add(blk(sx * 8.0 - 0.06, sx * 8.0 + 0.06, 0.0, 0.06, -Z - 0.8, -Z + 1.5), STEELM, 0.005)
    hazard_floor = []
    for i in range(16):
        xa = -8 + i; xb = xa + 1
        sp.add(blk(xa, xb, 0.03, 0.045, -Z + 0.1, -Z + 0.6), YEL if i % 2 == 0 else BLK, None)
    return sp

def pad():
    sp = P("hangar_pad", "Mech pad", "lobby")
    cx, cz = PAD
    # octagonal platform: base, deck, rim
    sp.add(cyl((cx, 0, cz), (cx, 0.18, cz), 6.6, 6.5, 8).rotate("y", 22.5) if False else cyl((cx, 0, cz), (cx, 0.18, cz), 6.6, 6.5, 8), GUNM, 0.03)
    sp.add(cyl((cx, 0.18, cz), (cx, 0.26, cz), 6.2, 6.15, 8), STEELM, 0.02)
    # hazard chevrons on the outer rim
    for k in range(32):
        a0 = 2 * math.pi * k / 32; a1 = 2 * math.pi * (k + 1) / 32
        r0, r1 = 6.25, 6.55
        pts = [(cx + r0 * math.cos(a0), cz + r0 * math.sin(a0)), (cx + r1 * math.cos(a0), cz + r1 * math.sin(a0)),
               (cx + r1 * math.cos(a1), cz + r1 * math.sin(a1)), (cx + r0 * math.cos(a1), cz + r0 * math.sin(a1))]
        y0, y1 = 0.18, 0.2
        q = hexa([(pts[0][0], y0, pts[0][1]), (pts[1][0], y0, pts[1][1]), (pts[2][0], y0, pts[2][1]), (pts[3][0], y0, pts[3][1]),
                  (pts[0][0], y1, pts[0][1]), (pts[1][0], y1, pts[1][1]), (pts[2][0], y1, pts[2][1]), (pts[3][0], y1, pts[3][1])])
        sp.add(q, YEL if k % 2 == 0 else BLK, None)
    # light rings
    sp.add(prims.torus(5.7, 0.08, 64, 6).translate(cx, 0.27, cz), LAMPO)
    sp.add(prims.torus(3.0, 0.05, 48, 6).translate(cx, 0.27, cz), LAMPC)
    LIGHTS.append((cx, 0.8, cz, 0.6, 7.0))
    # deck panel seams (radial strips) and centre turntable
    for k in range(8):
        a = math.radians(k * 45 + 22.5)
        sp.add(limb((cx + 3.1 * math.cos(a), 0.265, cz + 3.1 * math.sin(a)), (cx + 5.6 * math.cos(a), 0.265, cz + 5.6 * math.sin(a)), [(0, 0.06, 0.01), (1, 0.06, 0.01)]), GUNM, None)
    sp.add(cyl((cx, 0.26, cz), (cx, 0.29, cz), 2.8, 2.8, 40), PLATE2, 0.01)
    # four hydraulic clamps
    for k in range(4):
        a = math.radians(k * 90 + 45)
        px, pz = cx + 4.6 * math.cos(a), cz + 4.6 * math.sin(a)
        sp.add(taper_blk(px, 0.5, pz, 1.0, 1.0, 0.7, 0.7, 0.5), GUNM, 0.03, seg=2)
        sp.add(cyl((px, 0.75, pz), (px, 1.25, pz), 0.18, 0.15, 14), STEELM)
        sp.add(taper_blk(px, 1.35, pz, 0.55, 0.55, 0.45, 0.45, 0.2), ORANGE, 0.02)
    # steps on the terminal side (+z) and the doorway side
    for side in (1, -1):
        for s_ in range(2):
            z = cz + side * (6.7 + s_ * 0.45)
            sp.add(blk(-1.6, 1.6, 0, 0.18 - s_ * 0.09, min(z, z + side * 0.45), max(z, z + side * 0.45)), PLATE2, 0.01)
    return sp

# ------------------------------------------------------------------------------------------------ walls
def walls():
    sp = P("hangar_walls", "Hangar walls", "lobby")
    # side walls: corrugated upper, plated lower, I-beam columns
    for sx in (-1, 1):
        xw = sx * X
        sp.add(blk(min(xw, xw + sx * 0.3), max(xw, xw + sx * 0.3), 0, H, -Z, Z), WALLD, 0.02)
        for iz in range(-5, 5):
            z0 = iz * 4.0; z1 = z0 + 4.0
            # lower wainscot plate
            sp.add(blk(min(xw, xw - sx * 0.08), max(xw, xw - sx * 0.08), 0.0, 2.6, z0 + 0.1, z1 - 0.1), WALLP, 0.015)
            sp.add(blk(min(xw, xw - sx * 0.1), max(xw, xw - sx * 0.1), 2.6, 2.75, z0 + 0.05, z1 - 0.05), GUNM, 0.01)
            # corrugated upper (ribs)
            for k in range(10):
                z = z0 + 0.3 + k * 0.38
                sp.add(blk(min(xw, xw - sx * 0.07), max(xw, xw - sx * 0.07), 2.75, 8.3, z - 0.07, z + 0.07), WALLP, 0.012)
            # clerestory window band (glowing sky) with mullions
            sp.add(blk(min(xw, xw - sx * 0.03), max(xw, xw - sx * 0.03), 8.5, 10.2, z0 + 0.25, z1 - 0.25), SKY, None)
            for k in range(3):
                z = z0 + 0.25 + k * (3.5 / 2)
                sp.add(blk(min(xw, xw - sx * 0.12), max(xw, xw - sx * 0.12), 8.4, 10.3, z - 0.05, z + 0.05), GUNM, 0.008)
            sp.add(blk(min(xw, xw - sx * 0.14), max(xw, xw - sx * 0.14), 8.3, 8.45, z0, z1), ORANGE, 0.01)
            sp.add(blk(min(xw, xw - sx * 0.14), max(xw, xw - sx * 0.14), 10.2, 10.35, z0, z1), ORANGE, 0.01)
            LIGHTS.append((xw - sx * 1.0, 9.3, (z0 + z1) / 2, 0.35, 9.0))
            # column at the panel boundary
            ibeam(sp, xw - sx * 0.25, z0, H, 0.5, 0.35, "x")
            # wall lamp per bay
            wall_lamp(sp, xw - sx * 0.08, 5.6, (z0 + z1) / 2, -sx)
        # pipe bundle along the wall
        for k, (yy, r, mat) in enumerate([(3.2, 0.12, ORANGE), (3.5, 0.09, GUNM), (3.75, 0.07, BLUEP)]):
            pipe_run(sp, (xw - sx * (0.35 + 0.05 * k), yy, -Z + 0.5), (xw - sx * (0.35 + 0.05 * k), yy, Z - 0.5), r, mat, 4.0)
        # fire cabinets and electrical boxes
        for z in (-12.0, 4.0):
            sp.add(blk(min(xw - sx * 0.1, xw - sx * 0.4), max(xw - sx * 0.1, xw - sx * 0.4), 1.0, 2.0, z - 0.35, z + 0.35), RED, 0.02)
            sp.add(blk(min(xw - sx * 0.4, xw - sx * 0.42), max(xw - sx * 0.4, xw - sx * 0.42), 1.1, 1.9, z - 0.28, z + 0.28), GLASS if False else GUNM, 0.005)
        for z in (-4.0, 12.0):
            sp.add(blk(min(xw - sx * 0.1, xw - sx * 0.45), max(xw - sx * 0.1, xw - sx * 0.45), 1.2, 2.3, z - 0.5, z + 0.5), GUNM, 0.02)
            sp.add(blk(min(xw - sx * 0.45, xw - sx * 0.47), max(xw - sx * 0.45, xw - sx * 0.47), 2.0, 2.1, z - 0.3, z - 0.15), LAMPC, None)
            sp.add(blk(min(xw - sx * 0.45, xw - sx * 0.47), max(xw - sx * 0.45, xw - sx * 0.47), 2.0, 2.1, z - 0.1, z + 0.05), LAMPO, None)
            sp.add(cyl((xw - sx * 0.28, 2.3, z), (xw - sx * 0.28, 3.1, z), 0.05, 0.05, 8), GUNM)

    # back wall (+Z): two big segmented bay doors, a catwalk under the roster board, stairs
    zb = Z
    sp.add(blk(-X, X, 0, H, zb, zb + 0.3), WALLD, 0.02)
    for x0 in range(-14, 14, 2):
        sp.add(blk(x0 + 0.08, x0 + 1.92, 0.0, H, zb - 0.06, zb), WALLP, 0.01)
    for bx in (-9.5, 9.5):
        sp.add(blk(bx - 3.2, bx + 3.2, 0, 5.6, zb - 0.2, zb - 0.06), BLUEP, 0.02)
        for k in range(8):
            y = 0.35 + k * 0.68
            sp.add(blk(bx - 3.15, bx + 3.15, y, y + 0.06, zb - 0.24, zb - 0.2), GUNM, None)
        for sx in (-1, 1):
            sp.add(blk(bx + sx * 3.2 - 0.18, bx + sx * 3.2 + 0.18, 0, 6.0, zb - 0.35, zb), YEL, 0.02)
        sp.add(blk(bx - 3.4, bx + 3.4, 5.6, 6.0, zb - 0.35, zb), YEL, 0.02)
        hazard_band(sp, bx - 3.2, bx + 3.2, zb - 0.24, 0.0, 0.4, 12)
        sp.add(sph(0.16, (bx + 3.7, 5.6, zb - 0.25), 10), LAMPO)
    # catwalk along the back wall
    cy = 4.2
    grate(sp, -13.6, 13.6, zb - 1.6, zb - 0.1, cy)
    railing(sp, (-13.6, zb - 1.6), (13.6, zb - 1.6), cy)
    for x in (-12, -6, 6, 12):
        sp.add(blk(x - 0.08, x + 0.08, 0, cy - 0.3, zb - 1.5, zb - 1.35), BEAM, 0.01)
    # stairs up to it on the left
    steps = 14
    for k in range(steps):
        y = (k + 1) * cy / (steps + 1)
        z = zb - 1.7 - (steps - k) * 0.32
        sp.add(blk(-13.6, -12.4, y - 0.05, y, z - 0.16, z + 0.16), GUNM, 0.005)
    sp.add(limb((-12.35, 0.9, zb - 1.7 - steps * 0.32), (-12.35, cy + 0.9, zb - 1.7), [(0, 0.05, 0.05), (1, 0.05, 0.05)]), YEL, 0.008)
    # wall lamps on the back wall, under and beside the board
    for x in (-5, 5):
        wall_lamp(sp, x, 8.6, zb - 0.06, "z")
    # big painted bay number band
    hazard_band(sp, -3.0, 3.0, zb - 0.07, 8.9, 9.2, 12, 0.01)

    # front wall (-Z): giant doorway 16 x 8.5 with a rolled-up door drum
    zf = -Z
    for sx in (-1, 1):
        sp.add(blk(min(sx * 8.4, sx * X), max(sx * 8.4, sx * X), 0, H, zf - 0.4, zf), WALLD, 0.02)
        for x0 in np.arange(8.6, X - 0.1, 1.8):
            xa = sx * x0
            sp.add(blk(min(xa, xa + sx * 1.6), max(xa, xa + sx * 1.6), 0.0, H, zf, zf + 0.06), WALLP, 0.01)
    sp.add(blk(-8.4, 8.4, 8.6, H, zf - 0.4, zf), WALLD, 0.02)
    # door frame: thick posts and header with hazard stripes
    for sx in (-1, 1):
        sp.add(blk(sx * 8.0 - 0.45, sx * 8.0 + 0.45, 0, 8.6, zf - 0.5, zf + 0.35), ORANGE, 0.03, seg=2)
        for k in range(12):
            y = k * 0.7
            sp.add(blk(sx * 8.0 - 0.46, sx * 8.0 + 0.46, y, y + 0.35, zf + 0.35, zf + 0.37), BLK, None)
        sp.add(sph(0.18, (sx * 8.0, 8.9, zf + 0.4), 10), LAMPR)
    sp.add(blk(-8.5, 8.5, 8.2, 9.0, zf - 0.5, zf + 0.35), ORANGE, 0.03, seg=2)
    sp.add(cylx((-8.0, 9.6, zf + 0.2), (8.0, 9.6, zf + 0.2), 0.6, 0.6, 24), GUNM)     # door drum
    for x in np.linspace(-7.5, 7.5, 6):
        sp.add(cylx((x - 0.05, 9.6, zf + 0.2), (x + 0.05, 9.6, zf + 0.2), 0.66, 0.66, 24), STEELM)
    return sp

# ------------------------------------------------------------------------------------------------ roof
def roof():
    sp = P("hangar_roof", "Hangar roof", "lobby")
    sp.add(blk(-X, X, H, H + 0.3, -Z, Z), WALLD, 0.02)
    # roof deck ribs
    for x in np.arange(-X + 0.5, X, 1.0):
        sp.add(blk(x - 0.06, x + 0.06, H - 0.12, H, -Z, Z), WALLP, None)
    # Warren trusses across the span every 5 m
    for z in np.arange(-17.5, 18, 5.0):
        top, bot = H - 0.35, H - 2.2
        sp.add(blk(-X, X, top - 0.18, top, z - 0.14, z + 0.14), BEAM, 0.015)
        sp.add(blk(-X, X, bot, bot + 0.18, z - 0.14, z + 0.14), BEAM, 0.015)
        n = 14
        for i in range(n):
            x0 = -X + i * (2 * X / n); x1 = x0 + 2 * X / n
            a, b = ((x0, bot + 0.09), (x1, top - 0.09)) if i % 2 == 0 else ((x0, top - 0.09), (x1, bot + 0.09))
            sp.add(limb((a[0], a[1], z), (b[0], b[1], z), [(0, 0.1, 0.1), (1, 0.1, 0.1)]), BEAM, 0.008)
        # hanging lamps between trusses
    for z in np.arange(-15.0, 16, 5.0):
        for x in (-7.0, 0.0, 7.0):
            yb = H - 3.6
            sp.add(cyl((x, H - 2.2, z), (x, yb + 0.4, z), 0.015, 0.015, 5), RUBB)
            sp.add(cyl((x, yb + 0.4, z), (x, yb + 0.15, z), 0.12, 0.45, 18), GUNM)   # shade
            sp.add(cyl((x, yb + 0.16, z), (x, yb + 0.13, z), 0.40, 0.40, 18), LAMP)  # glowing face
            LIGHTS.append((x, yb, z, 1.0, 9.0))
    # skylight strips along the ridge
    for z in np.arange(-17.5, 18, 5.0):
        sp.add(blk(-1.4, 1.4, H - 0.13, H - 0.11, z + 0.6, z + 4.4), SKY, None)
    # overhead bridge crane over the pad: runway beams along the side walls, bridge, trolley, hoist, hook
    ry = H - 2.6
    for sx in (-1, 1):
        sp.add(blk(sx * (X - 0.9) - 0.25, sx * (X - 0.9) + 0.25, ry - 0.5, ry, -Z + 0.5, Z - 0.5), ORANGE, 0.02)
    bz = PAD[1]
    sp.add(blk(-X + 0.9, X - 0.9, ry - 1.0, ry - 0.4, bz - 0.5, bz - 0.2), ORANGE, 0.03, seg=2)
    sp.add(blk(-X + 0.9, X - 0.9, ry - 1.0, ry - 0.4, bz + 0.2, bz + 0.5), ORANGE, 0.03, seg=2)
    for sx in (-1, 1):
        sp.add(blk(sx * (X - 0.9) - 0.6, sx * (X - 0.9) + 0.6, ry - 1.1, ry - 0.3, bz - 0.9, bz + 0.9), GUNM, 0.03)
    hazard_band(sp, -6.0, 6.0, bz - 0.5, ry - 1.0, ry - 0.85, 16, 0.01)
    sp.add(blk(-1.0, 1.0, ry - 1.6, ry - 0.95, bz - 0.8, bz + 0.8), GUNM, 0.03)      # trolley
    sp.add(cylx((-0.7, ry - 1.9, bz), (0.7, ry - 1.9, bz), 0.35, 0.35, 20), STEELM)   # drum
    for sx in (-0.15, 0.15):
        sp.add(cyl((sx, ry - 1.9, bz), (sx, 3.0, bz), 0.02, 0.02, 5), RUBB)          # cables
    sp.add(taper_blk(0, 2.75, bz, 0.7, 0.4, 0.6, 0.35, 0.5), YEL, 0.03)              # hook block
    sp.add(prims.torus(0.22, 0.06, 18, 8).rotate("x", 90).translate(0, 2.2, bz), STEELM)
    return sp

# ------------------------------------------------------------------------------------------------ gantry towers beside the pad
def gantry():
    sp = P("hangar_gantry", "Service gantries", "lobby")
    cx, cz = PAD
    for sx in (-1, 1):
        gx = cx + sx * 8.6
        x0, x1 = gx - 1.3, gx + 1.3
        z0, z1 = cz - 2.2, cz + 2.2
        for px in (x0, x1):
            for pz in (z0, z1):
                sp.add(blk(px - 0.12, px + 0.12, 0, 7.4, pz - 0.12, pz + 0.12), ORANGE, 0.02)
        for y in (3.2, 6.2):
            grate(sp, x0 - 0.1, x1 + 0.1, z0 - 0.1, z1 + 0.1, y)
            railing(sp, (x0, z0), (x1, z0), y)
            railing(sp, (x0, z1), (x1, z1), y)
            railing(sp, (gx + sx * 1.3, z0), (gx + sx * 1.3, z1), y)
        # cross bracing
        for (za, zb_) in ((z0, z1),):
            for px in (x0, x1):
                for (ya, yb) in ((0.3, 3.0), (3.4, 6.0)):
                    sp.add(limb((px, ya, za), (px, yb, zb_), [(0, 0.07, 0.07), (1, 0.07, 0.07)]), BEAM, 0.008)
                    sp.add(limb((px, ya, zb_), (px, yb, za), [(0, 0.07, 0.07), (1, 0.07, 0.07)]), BEAM, 0.008)
        # ladder on the outer side
        lx = gx + sx * 1.45
        for lz in (cz - 0.3, cz + 0.3):
            sp.add(blk(lx - 0.03, lx + 0.03, 0, 6.6, lz - 0.03, lz + 0.03), YEL, 0.005)
        for k in range(20):
            sp.add(blk(lx - 0.02, lx + 0.02, 0.3 + k * 0.32, 0.34 + k * 0.32, cz - 0.3, cz + 0.3), STEELM, None)
        # service arm reaching toward the mech with a hanging tool head and cable
        ax0 = gx - sx * 1.3
        sp.add(blk(min(ax0, ax0 - sx * 3.2), max(ax0, ax0 - sx * 3.2), 6.6, 6.95, cz - 0.2, cz + 0.2), GUNM, 0.02)
        sp.add(taper_blk(ax0 - sx * 3.2, 6.3, cz, 0.6, 0.6, 0.4, 0.4, 0.6), ORANGE, 0.02)
        sp.add(cyl((ax0 - sx * 3.2, 6.0, cz), (ax0 - sx * 3.2, 4.9, cz), 0.07, 0.07, 10), STEELM)
        sp.add(taper_blk(ax0 - sx * 3.2, 4.7, cz, 0.35, 0.35, 0.18, 0.18, 0.4), GUNM, 0.02)
        sp.add(tube_path([(ax0 - sx * 0.2, 6.6, cz + 0.25), (ax0 - sx * 1.6, 5.6, cz + 0.35), (ax0 - sx * 3.0, 6.1, cz + 0.25)], 0.04, 8), RUBB)
        # work lights on top, aimed at the pad
        sp.add(blk(gx - 0.3, gx + 0.3, 7.4, 7.6, cz - 0.3, cz + 0.3), GUNM, 0.02)
        sp.add(blk(min(gx - sx * 0.3, gx - sx * 0.34), max(gx - sx * 0.3, gx - sx * 0.34), 7.42, 7.58, cz - 0.25, cz + 0.25), LAMP, None)
        LIGHTS.append((gx - sx * 1.5, 7.0, cz, 1.0, 10.0))
        # power cabinet at the foot
        sp.add(blk(gx - 0.6, gx + 0.6, 0, 1.6, z1 + 0.4, z1 + 1.1), GUNM, 0.02)
        sp.add(blk(gx - 0.5, gx + 0.5, 1.2, 1.4, z1 + 0.38, z1 + 0.4), LAMPC, None)
    return sp

# ------------------------------------------------------------------------------------------------ dressing: racks, crates, barrels, carts
def barrel(sp, x, z, mat, tipped=False):
    if not tipped:
        sp.add(cyl((x, 0, z), (x, 0.9, z), 0.29, 0.29, 18), mat)
        for y in (0.2, 0.7):
            sp.add(cyl((x, y - 0.03, z), (x, y + 0.03, z), 0.305, 0.305, 18), GUNM)
        sp.add(cyl((x + 0.12, 0.9, z), (x + 0.12, 0.93, z), 0.05, 0.05, 8), GUNM)
    else:
        sp.add(cylx((x - 0.45, 0.29, z), (x + 0.45, 0.29, z), 0.29, 0.29, 18), mat)

def crate(sp, x, z, w, h, d, y=0.0, yaw=0.0, mat=CRATE):
    m = taper_blk(0, h / 2, 0, w, d, w, d, h).rotate("y", yaw).translate(x, y, z)
    sp.add(m, mat, 0.03)
    for yy in (0.15 * h, 0.85 * h):
        sp.add(taper_blk(0, yy, 0, w + 0.04, d + 0.04, w + 0.04, d + 0.04, 0.07).rotate("y", yaw).translate(x, y, z), GUNM, 0.01)

def rack(sp, x, z, length=4.0, levels=3, along_z=True):
    h = 3.2
    for k in range(int(length / 2) + 1):
        t = -length / 2 + k * 2
        for side in (-0.55, 0.55):
            px, pz = (x + side, z + t) if along_z else (x + t, z + side)
            sp.add(blk(px - 0.06, px + 0.06, 0, h, pz - 0.06, pz + 0.06), BLUEP, 0.01)
    for lv in range(levels):
        y = 0.25 + lv * 1.25
        if along_z:
            sp.add(blk(x - 0.6, x + 0.6, y, y + 0.08, z - length / 2, z + length / 2), ORANGE, 0.01)
        else:
            sp.add(blk(x - length / 2, x + length / 2, y, y + 0.08, z - 0.6, z + 0.6), ORANGE, 0.01)

def dressing():
    sp = P("hangar_props", "Hangar props", "lobby")
    rnd = random.Random(7)
    # parts racks along the left wall with crates on the shelves
    for z in (-12.0, -4.0):
        rack(sp, -12.4, z, 4.0, 3, True)
        for lv in range(3):
            y = 0.33 + lv * 1.25
            for k in range(3):
                if rnd.random() < 0.8:
                    crate(sp, -12.4, z - 1.3 + k * 1.3, 0.9, 0.7 + 0.2 * rnd.random(), 0.9, y, rnd.uniform(-8, 8), [CRATE, BLUEP, GUNM][rnd.randrange(3)])
    # barrels and crates in the corners near the doorway
    for (x, z) in [(-12.6, -17.6), (-12.0, -18.3), (-11.4, -17.5), (12.4, -17.0), (11.8, -17.8)]:
        barrel(sp, x, z, [RED, BLUEP, ORANGE][rnd.randrange(3)])
    barrel(sp, 10.8, -16.0, ORANGE, tipped=True)
    crate(sp, 12.0, -14.0, 1.6, 1.2, 1.6, 0, 10)
    crate(sp, 12.1, -14.1, 1.0, 0.8, 1.0, 1.2, -6, BLUEP)
    crate(sp, -11.6, 10.5, 2.2, 1.4, 1.6, 0, 3)
    crate(sp, -11.4, 12.7, 1.4, 1.0, 1.4, 0, -12, BLUEP)
    # tool cart near the workbench (8, 4)
    cx, cz = 11.2, 3.0
    sp.add(blk(cx - 0.45, cx + 0.45, 0.25, 0.95, cz - 0.7, cz + 0.7), RED, 0.02)
    for k in range(4):
        sp.add(blk(cx - 0.46, cx + 0.46, 0.3 + k * 0.16, 0.32 + k * 0.16, cz - 0.6, cz + 0.6), GUNM, None)
    for sx in (-1, 1):
        for sz in (-1, 1):
            sp.add(cylx((cx + sx * 0.35 - 0.04, 0.1, cz + sz * 0.6), (cx + sx * 0.35 + 0.04, 0.1, cz + sz * 0.6), 0.1, 0.1, 12), RUBB)
    # generator unit on the right wall
    gx, gz = 12.2, -6.0
    sp.add(blk(gx - 0.9, gx + 0.9, 0, 1.8, gz - 1.6, gz + 1.6), YEL, 0.03, seg=2)
    for k in range(8):
        z = gz - 1.3 + k * 0.36
        sp.add(blk(gx - 0.92, gx - 0.88, 0.5, 1.5, z - 0.08, z + 0.08), GUNM, None)
    sp.add(cyl((gx + 0.3, 1.8, gz + 1.0), (gx + 0.3, 3.0, gz + 1.0), 0.12, 0.12, 12), GUNM)
    sp.add(blk(gx - 0.92, gx - 0.9, 1.55, 1.7, gz - 0.3, gz + 0.3), LAMPC, None)
    # fuel tanks on the right wall near the back
    for z in (9.0, 11.2):
        sp.add(cyl((12.6, 0, z), (12.6, 2.6, z), 0.85, 0.85, 22), STEELM)
        sp.add(sph(0.85, (12.6, 2.6, z), 18).scale(1, 0.4, 1).translate(0, 2.6 * 0.6, 0) if False else cyl((12.6, 2.6, z), (12.6, 2.75, z), 0.7, 0.5, 22), STEELM)
        sp.add(cyl((12.6, 0.8, z), (12.6, 1.0, z), 0.87, 0.87, 22), YEL)
    # floor cable run from a gantry to the wall
    sp.add(tube_path([(9.8, 0.05, -5.0), (11.0, 0.05, -3.0), (13.0, 0.05, -2.6), (13.6, 0.4, -2.6)], 0.05, 8), RUBB)
    sp.add(tube_path([(-9.8, 0.05, -5.0), (-11.5, 0.05, -1.0), (-13.6, 0.3, 0.0)], 0.05, 8), RUBB)
    # warning cones around the pad steps
    for (x, z) in [(2.4, -1.0), (-2.4, -1.0)]:
        sp.add(cyl((x, 0, z), (x, 0.04, z), 0.22, 0.22, 4), BLK)
        sp.add(cyl((x, 0.04, z), (x, 0.7, z), 0.16, 0.03, 14), ORANGE)
        sp.add(cyl((x, 0.32, z), (x, 0.42, z), 0.11, 0.09, 14), STEELM)
    return sp

def spare_parts():
    """Real mech parts on stands along the right wall, so the hangar looks like it builds mechs."""
    from v3_registry import v3_parts
    P_ = {p.id: p for p in v3_parts()}
    sp = P("hangar_spares", "Spare parts", "lobby")
    placements = [("arm_heavy", (12.2, 1.6, 15.0), 90), ("head_twin", (12.3, 1.25, 6.4), -90), ("wpn_railgun", (12.2, 1.4, -10.5), 180),
                  ("legs_biped", (-12.0, 0.0, 3.0), 90), ("sh_rack", (-12.4, 1.3, 15.5), 90)]
    for pid, (x, y, z), yaw in placements:
        part = P_.get(pid)
        if part is None: continue
        m = part.mesh(ao=False).rotate("y", yaw).translate(x, y, z)
        sp.pieces.append(m)
        if y > 0.5:  # stand under it
            sp.add(blk(x - 0.45, x + 0.45, 0, y - 0.55, z - 0.45, z + 0.45), GUNM, 0.02)
            sp.add(blk(x - 0.6, x + 0.6, 0, 0.12, z - 0.6, z + 0.6), YEL, 0.02)
    return sp

SECTIONS = {"hangar_floor": floor, "hangar_pad": pad, "hangar_walls": walls, "hangar_roof": roof, "hangar_gantry": gantry,
            "hangar_props": dressing, "hangar_spares": spare_parts}

def all_sections():
    LIGHTS.clear()
    return {k: f() for k, f in SECTIONS.items()}

if __name__ == "__main__":
    import time
    secs = all_sections()
    for k, sp in secs.items():
        print(k, sp.tris())
    print("lights", len(LIGHTS))
