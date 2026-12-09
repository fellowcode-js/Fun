"""Desert map v3 props for the eight outer districts. Every model is built piece by piece in the hard-surface kit and
later gets its own baked detail texture (AO, cavity, grime, edges). glTF space: Y up, metres, origin on the ground at
the footprint centre, front = -Z. Each function returns (spec, collider circles [(x, z, r)], top height)."""
import sys, math, random
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *
from build_map_v2 import (CONC, CONCD, RUST, STEEL, GUN, RUB, HAZ, SANDB, SCORCH, OLDP, GLASSD, CONT,
                          GLOW_G, GLOW_B, GLOW_C, GLOW_R, GLOW_Y, sandbag)

TANKW = M("tank_paint",   (0.80, 0.79, 0.74), 0.35, 0.55)
TANKG = M("tank_green",   (0.36, 0.42, 0.33), 0.35, 0.60)
PLAST = M("plaster",      (0.78, 0.68, 0.52), 0.0, 0.95)
PLAST2= M("plaster_rose", (0.74, 0.55, 0.45), 0.0, 0.95)
TRIM  = M("stone_trim",   (0.60, 0.55, 0.47), 0.0, 0.90)
WOOD  = M("old_wood",     (0.42, 0.30, 0.20), 0.0, 0.85)
CLOTH = M("awning",       (0.62, 0.20, 0.14), 0.0, 0.90)
CLOTH2= M("awning_teal",  (0.16, 0.45, 0.46), 0.0, 0.90)
PANEL = M("solar_cell",   (0.07, 0.10, 0.20), 0.6, 0.25)
ALU   = M("aluminium",    (0.75, 0.77, 0.80), 0.85, 0.35)
WHITE = M("white_paint",  (0.88, 0.88, 0.86), 0.1, 0.5)
HULL  = M("hull_grey",    (0.48, 0.50, 0.52), 0.6, 0.5)
HULL2 = M("hull_dark",    (0.24, 0.26, 0.28), 0.6, 0.5)
RAILM = M("rail_steel",   (0.38, 0.34, 0.31), 0.8, 0.45)
SLEEP = M("sleeper",      (0.30, 0.24, 0.19), 0.0, 0.9)
LOCO  = M("loco_orange",  (0.82, 0.42, 0.10), 0.4, 0.55)
GRAVEL= M("gravel",       (0.45, 0.42, 0.38), 0.0, 0.98)
ROCKR = M("rock_red_v3",  (0.56, 0.30, 0.20), 0.0, 0.92)

def ring(n, r, a0=0.0):
    return [(r * math.cos(a0 + 2 * math.pi * i / n), r * math.sin(a0 + 2 * math.pi * i / n)) for i in range(n)]

def railing_circle(sp, r, y, n=24, h=1.05, mat=HAZ, post=GUN):
    for (x, z) in ring(n, r):
        sp.add(cylx((x, y, z), (x, y + h, z), 0.04, 0.04, 6), post)
    sp.add(prims.torus(r, 0.035, n * 2, 6).translate(0, y + h, 0), mat)
    sp.add(prims.torus(r, 0.025, n * 2, 6).translate(0, y + h * 0.5, 0), mat)

def railing_line(sp, p0, p1, h=1.05, step=1.6, mat=HAZ, post=GUN):
    x0, y0, z0 = p0; x1, y1, z1 = p1
    L = math.dist(p0, p1); n = max(1, int(L / step))
    for k in range(n + 1):
        t = k / n; x, y, z = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
        sp.add(cylx((x, y, z), (x, y + h, z), 0.04, 0.04, 6), post)
    for f in (1.0, 0.5):
        sp.add(cylx((x0, y0 + h * f, z0), (x1, y1 + h * f, z1), 0.035, 0.035, 6), mat)

def ladder(sp, x, z, y0, y1, face=0.0, mat=GUN):
    """Vertical ladder; face = yaw of the wall normal in degrees."""
    a = math.radians(face); ux, uz = math.cos(a), math.sin(a)
    for s in (-0.25, 0.25):
        px, pz = x - uz * s, z + ux * s
        sp.add(cylx((px, y0, pz), (px, y1, pz), 0.03, 0.03, 6), mat)
    y = y0 + 0.3
    while y < y1:
        sp.add(cylx((x - uz * 0.25, y, z + ux * 0.25), (x + uz * 0.25, y, z - ux * 0.25), 0.02, 0.02, 5), mat)
        y += 0.35

def flange_pipe(sp, pts, r, mat=STEEL, flange=GUN):
    sp.add(tube_path(pts, r, 12), mat)
    for p in (pts[0], pts[-1]):
        sp.add(sph(r * 1.35, p, 10), flange)

# ================================================================================================ refinery
def tank_big(paint=TANKW, seed=1):
    sp = P("tank_big", "Storage tank", "prop")
    R, H = 8.0, 11.0
    sp.add(cylx((0, 0, 0), (0, 0.5, 0), R + 0.7, R + 0.6, 40), CONC, 0.05)
    sp.add(cylx((0, 0.5, 0), (0, H, 0), R, R, 48), paint)
    for y in (2.4, 4.6, 6.8, 9.0):
        sp.add(prims.torus(R + 0.02, 0.05, 64, 5).translate(0, y, 0), GUN)
    sp.add(cylx((0, 6.0, 0), (0, 7.2, 0), R + 0.03, R + 0.03, 48), [HAZ, OLDP, CLOTH2][seed % 3])   # company band
    sp.add(cylx((0, H, 0), (0, H + 1.6, 0), R + 0.1, 1.0, 48), paint)                               # cone roof
    sp.add(prims.torus(R + 0.05, 0.12, 64, 6).translate(0, H, 0), GUN)
    railing_circle(sp, R - 0.3, H + 0.08, 28, 1.0)
    sp.add(blk(-0.7, 0.7, H + 1.2, H + 1.8, -0.7, 0.7), GUN, 0.03)                                  # hatch
    sp.add(cylx((2.5, H + 0.6, 2.5), (2.5, H + 2.4, 2.5), 0.25, 0.25, 12), STEEL)                  # vent
    sp.add(cylx((2.5, H + 2.4, 2.5), (2.5, H + 2.6, 2.5), 0.4, 0.4, 12), GUN)
    # spiral stair: treads, stringer and handrail round a quarter of the tank
    n = 30
    pts_r, pts_h = [], []
    for k in range(n):
        t = k / (n - 1); a = math.radians(200 + 150 * t); y = 0.5 + (H - 0.5) * t
        ca, sa = math.cos(a), math.sin(a)
        c = (ca * (R + 0.55), y, sa * (R + 0.55))
        sp.add(box((0.9, 0.06, 0.32), (0, 0, 0), 0.0).rotate("y", -math.degrees(a)).translate(*c), GUN)
        pts_r.append((ca * (R + 1.05), y + 0.05, sa * (R + 1.05)))
        pts_h.append((ca * (R + 1.05), y + 1.05, sa * (R + 1.05)))
    sp.add(tube_path(pts_r, 0.06, 6), GUN)
    sp.add(tube_path(pts_h, 0.04, 6), HAZ)
    for k in range(0, n, 3):
        a, b = pts_r[k], pts_h[k]
        sp.add(cylx(a, b, 0.035, 0.035, 6), GUN)
    # nozzles and pipes into the ground
    for a_deg, y in ((20, 1.2), (65, 1.6)):
        a = math.radians(a_deg); ca, sa = math.cos(a), math.sin(a)
        p0 = (ca * R, y, sa * R); p1 = (ca * (R + 2.2), y, sa * (R + 2.2)); p2 = (ca * (R + 3.0), y - 0.6, sa * (R + 3.0)); p3 = (ca * (R + 3.2), -0.3, sa * (R + 3.2))
        sp.add(cylx((ca * (R - 0.1), y, sa * (R - 0.1)), (ca * (R + 0.5), y, sa * (R + 0.5)), 0.42, 0.42, 14), GUN)
        flange_pipe(sp, [p0, p1, p2, p3], 0.3)
        sp.add(cylx((p1[0], y - 0.3, p1[2]), (p1[0], y + 0.6, p1[2]), 0.16, 0.16, 10), RUST)            # valve stem
        sp.add(prims.torus(0.35, 0.05, 16, 5).translate(p1[0], y + 0.65, p1[2]), GLOW_R if a_deg == 20 else RUST)
    # level gauge strip and a lamp
    sp.add(blk(-0.12, 0.12, 1.2, 9.5, -R - 0.18, -R + 0.02), GUN, 0.01)
    sp.add(blk(-0.06, 0.06, 1.4, 6.0, -R - 0.22, -R - 0.16), GLOW_Y, None)
    sp.add(sph(0.22, (0, H + 1.9, 0), 10), GLOW_R)
    return sp, [(0, 0, R + 0.7)], H + 1.6

def tank_bullet():
    sp = P("tank_bullet", "Pressure tank", "prop")
    L, R, Y = 14.0, 1.9, 3.1
    sp.add(cylx((-L / 2, Y, 0), (L / 2, Y, 0), R, R, 32), TANKW)
    for sx in (-1, 1):
        sp.add(sph(R, (sx * L / 2, Y, 0), 24).scale(0.55, 1, 1).translate(sx * L / 2 * 0.45, 0, 0), TANKW)
    for x in (-4.8, 0.0, 4.8):
        sp.add(taper_blk(x, 0.8, 0, 0.9, 3.6, 0.7, 3.2, 1.6), CONC, 0.04)
        sp.add(loft([(1.5, x, 0, 0.6, 3.0), (2.3, x, 0, 0.5, 2.4)]), GUN, 0.02)
    for x in (-5.5, -1.8, 1.8, 5.5):
        sp.add(prims.torus(R + 0.01, 0.05, 40, 5).rotate("z", 90).translate(x, Y, 0), GUN)
    sp.add(cylx((-L / 2 - 1.0, Y, 0), (-L / 2 - 0.4, Y, 0), 0.35, 0.35, 12), GUN)
    sp.add(cylx((0, Y + R - 0.1, 0), (0, Y + R + 0.5, 0), 0.5, 0.5, 18), GUN)                         # manway
    sp.add(cylx((0, Y + R + 0.5, 0), (0, Y + R + 0.6, 0), 0.62, 0.62, 18), STEEL)
    # catwalk along the top
    sp.add(blk(-5.5, 5.5, Y + R + 0.15, Y + R + 0.25, 0.5, 1.4), GUN, 0.01)
    railing_line(sp, (-5.5, Y + R + 0.25, 1.4), (5.5, Y + R + 0.25, 1.4), 1.0, 1.4)
    ladder(sp, 5.9, 1.0, 0.0, Y + R + 0.3, 0)
    flange_pipe(sp, [(-L / 2 - 1.0, Y, 0), (-L / 2 - 2.0, Y, 0), (-L / 2 - 2.2, 0.6, 0), (-L / 2 - 2.2, -0.3, 0)], 0.3)
    sp.add(blk(-1.8, 1.8, Y - 0.5, Y + 0.4, -R - 0.02, -R + 0.04), HAZ, None)
    return sp, [(-4.8, 0, 2.2), (0, 0, 2.2), (4.8, 0, 2.2)], Y + R + 0.4

def column():
    sp = P("refinery_column", "Distillation column", "prop")
    H = 30.0
    sp.add(cylx((0, 0, 0), (0, 2.2, 0), 2.4, 2.1, 32), CONC)
    sp.add(cylx((0, 2.2, 0), (0, H, 0), 1.7, 1.5, 32), TANKW)
    sp.add(sph(1.5, (0, H, 0), 20).scale(1, 0.5, 1).translate(0, H * 0.5, 0), TANKW)
    for y in (7.0, 13.0, 19.0, 25.0):
        sp.add(prims.torus(1.62, 0.06, 40, 5).translate(0, y - 0.6, 0), GUN)
        sp.add(cylx((0, y, 0), (0, y + 0.15, 0), 3.2, 3.2, 32), GUN)                                  # platform
        railing_circle(sp, 3.1, y + 0.15, 20, 1.0)
        for (x, z) in ring(6, 3.0, 0.3):
            sp.add(cylx((x, y, z), (x * 0.55, y - 1.4, z * 0.55), 0.07, 0.07, 6), GUN)                # brackets
    for y0, y1, a in ((0.0, 7.0, 0.0), (7.15, 13.0, 1.0), (13.15, 19.0, 2.0), (19.15, 25.0, 3.0)):
        a = a * 1.4; ladder(sp, 2.6 * math.cos(a), 2.6 * math.sin(a), y0, y1 + 1.0, math.degrees(a))
    # vapour line down the side and heat exchanger at the foot
    flange_pipe(sp, [(1.4, H - 1.0, 0.6), (2.1, H - 1.5, 0.9), (2.2, 3.0, 1.0), (3.6, 1.6, 1.6), (5.6, 1.6, 2.4)], 0.32)
    sp.add(cylx((5.6, 1.6, 0.6), (5.6, 1.6, 4.6), 1.0, 1.0, 22), TANKG)
    for z in (1.2, 4.0):
        sp.add(blk(5.0, 6.2, 0.0, 1.0, z - 0.25, z + 0.25), CONC, 0.03)
    # flare stack beside it, with guy lines and the flame
    fx, fz = -6.0, 2.0
    sp.add(blk(fx - 1.2, fx + 1.2, 0, 0.6, fz - 1.2, fz + 1.2), CONC, 0.04)
    sp.add(cylx((fx, 0.6, fz), (fx, 38.0, fz), 0.55, 0.42, 16), STEEL)
    for y in range(4, 38, 6):
        sp.add(cylx((fx, y, fz), (fx, y + 0.25, fz), 0.62, 0.62, 16), HAZ if (y // 6) % 2 else CLOTH)
    sp.add(cylx((fx, 38.0, fz), (fx, 38.6, fz), 0.7, 0.55, 16), GUN)
    sp.add(cylx((fx, 38.6, fz), (fx, 41.5, fz), 0.75, 0.05, 12), GLOW_Y)                              # flame
    sp.add(cylx((fx, 38.6, fz), (fx, 40.0, fz), 0.45, 0.05, 10), M("flame_core", (1, 0.95, 0.7), 0, 0.3, emis=(1.0, 0.95, 0.7)))
    for (dx, dz) in ring(3, 10.0, 0.4):
        sp.add(cylx((fx, 30.0, fz), (fx + dx, 0.1, fz + dz), 0.03, 0.03, 4), GUN)
        sp.add(blk(fx + dx - 0.4, fx + dx + 0.4, 0, 0.4, fz + dz - 0.4, fz + dz + 0.4), CONC, 0.02)
    sp.add(sph(0.25, (0, H + 1.0, 0), 10), GLOW_R)
    return sp, [(0, 0, 3.2), (fx, fz, 1.2), (5.6, 2.6, 1.6)], H

def pipe_rack():
    sp = P("pipe_rack", "Pipe rack", "prop")
    L = 24.0
    for x in (-12, -6, 0, 6, 12):
        for z in (-2.5, 2.5):
            sp.add(blk(x - 0.18, x + 0.18, 0, 6.4, z - 0.18, z + 0.18), RUST, 0.01)
            sp.add(blk(x - 0.35, x + 0.35, 0, 0.35, z - 0.35, z + 0.35), CONC, 0.02)
        for y in (4.0, 6.0):
            sp.add(blk(x - 0.15, x + 0.15, y - 0.2, y + 0.1, -2.7, 2.7), RUST, 0.01)
        sp.add(limb((x, 0.4, -2.5), (x, 3.9, 2.5), [(0, 0.08, 0.08), (1, 0.08, 0.08)]), RUST, 0.005)  # brace
    for k, (z, r, mat) in enumerate([(-1.9, 0.32, STEEL), (-1.0, 0.22, TANKW), (-0.2, 0.36, TANKG), (0.8, 0.18, HAZ), (1.7, 0.28, STEEL)]):
        sp.add(cylx((-L / 2 - 0.5, 6.1 + r, z), (L / 2 + 0.5, 6.1 + r, z), r, r, 14), mat)
    for z, r in ((-1.4, 0.4), (0.0, 0.3), (1.4, 0.4)):
        sp.add(cylx((-L / 2 - 0.5, 4.1 + r, z), (L / 2 + 0.5, 4.1 + r, z), r, r, 14), STEEL)
        for x in (-9, -3, 3, 9):
            sp.add(cylx((x, 4.1 + r, z), (x + 0.12, 4.1 + r, z), r + 0.06, r + 0.06, 14), GUN)
    # ground-level pipes: knee-high cover in front of the rack
    for z, r in ((-4.2, 0.55), (-5.5, 0.4)):
        sp.add(cylx((-L / 2, 0.75 + (r - 0.5), z), (L / 2, 0.75 + (r - 0.5), z), r, r, 18), TANKW if r > 0.5 else STEEL)
        for x in (-10, -4, 2, 8):
            sp.add(blk(x - 0.25, x + 0.25, 0, 0.5, z - r, z + r), CONC, 0.02)
        sp.add(tube_path([(L / 2, 0.75 + (r - 0.5), z), (L / 2 + 1.2, 0.75 + (r - 0.5), z), (L / 2 + 1.6, -0.3, z)], r, 14), TANKW if r > 0.5 else STEEL)
    # valve station
    sp.add(blk(-1.0, 1.0, 0, 1.6, -7.2, -6.4), GUN, 0.03)
    sp.add(prims.torus(0.45, 0.06, 18, 5).rotate("x", 90).translate(0, 1.2, -7.25), CLOTH)
    sp.add(sph(0.12, (0.7, 1.7, -6.8), 8), GLOW_G)
    cols = [(x, z, 0.45) for x in (-12, -6, 0, 6, 12) for z in (-2.5, 2.5)] + [(x, -4.8, 1.2) for x in (-9, -3, 3, 9)]
    return sp, cols, 6.6

def process_unit():
    sp = P("process_unit", "Process unit", "prop")
    W, D, H = 14.0, 10.0, 8.0
    sp.add(blk(-W / 2 - 0.4, W / 2 + 0.4, 0, 0.4, -D / 2 - 0.4, D / 2 + 0.4), CONC, 0.04)
    sp.add(blk(-W / 2, W / 2, 0.4, H, -D / 2, D / 2), HULL, 0.06, seg=2)
    for x in [-W / 2 + 0.7 * k for k in range(1, 20)]:                                                 # cladding ribs
        sp.add(blk(x - 0.05, x + 0.05, 0.5, H - 0.2, -D / 2 - 0.06, -D / 2), HULL2, None)
        sp.add(blk(x - 0.05, x + 0.05, 0.5, H - 0.2, D / 2, D / 2 + 0.06), HULL2, None)
    sp.add(blk(-W / 2 - 0.15, W / 2 + 0.15, H, H + 0.3, -D / 2 - 0.15, D / 2 + 0.15), GUN, 0.03)
    sp.add(blk(-2.0, 2.0, 0.4, 4.6, -D / 2 - 0.15, -D / 2 + 0.02), GUN, 0.02)                          # roller door
    for k in range(12): sp.add(blk(-2.0, 2.0, 0.6 + k * 0.33, 0.64 + k * 0.33, -D / 2 - 0.2, -D / 2 - 0.15), HULL2, None)
    sp.add(blk(-2.2, 2.2, 4.6, 5.0, -D / 2 - 0.25, -D / 2 + 0.02), HAZ, 0.01)
    sp.add(blk(4.0, 5.2, 0.4, 2.6, -D / 2 - 0.1, -D / 2 + 0.02), GUN, 0.01)
    sp.add(sph(0.16, (4.6, 2.9, -D / 2 - 0.1), 8), GLOW_Y)
    # three stacks, gantry and an exchanger bank on the roof
    for i, (x, z) in enumerate([(-4.0, 1.5), (-1.0, 2.5), (2.0, 1.5)]):
        sp.add(cylx((x, H, z), (x, H + 6 + i * 1.5, z), 0.55, 0.45, 18), STEEL)
        sp.add(cylx((x, H + 5.6 + i * 1.5, z), (x, H + 6.2 + i * 1.5, z), 0.6, 0.6, 18), HAZ if i == 1 else CLOTH)
    for z in (-3.0, -1.6):
        sp.add(cylx((-5.5, H + 1.1, z), (5.5, H + 1.1, z), 0.6, 0.6, 20), TANKG)
        for x in (-4.5, 4.5): sp.add(blk(x - 0.2, x + 0.2, H, H + 0.8, z - 0.5, z + 0.5), GUN, 0.02)
    railing_line(sp, (-W / 2 + 0.2, H + 0.3, -D / 2 + 0.2), (W / 2 - 0.2, H + 0.3, -D / 2 + 0.2))
    railing_line(sp, (-W / 2 + 0.2, H + 0.3, D / 2 - 0.2), (W / 2 - 0.2, H + 0.3, D / 2 - 0.2))
    # outside stair up the side
    for k in range(16):
        y = 0.4 + k * 0.48; x = W / 2 + 0.7; z = -3.5 + k * 0.42
        sp.add(blk(x - 0.5, x + 0.5, y, y + 0.06, z - 0.18, z + 0.18), GUN, None)
    sp.add(limb((W / 2 + 1.25, 0.4, -3.6), (W / 2 + 1.25, H + 0.3, 3.3), [(0, 0.06, 0.06), (1, 0.06, 0.06)]), HAZ, None)
    for z in (-2.0, 1.8): flange_pipe(sp, [(-W / 2, 2.0, z), (-W / 2 - 1.5, 2.0, z), (-W / 2 - 1.8, -0.3, z)], 0.28)
    sp.add(blk(-W / 2 + 1.0, -W / 2 + 4.0, 5.6, 6.6, -D / 2 - 0.1, -D / 2 + 0.02), WHITE, 0.01)       # sign
    sp.add(blk(-W / 2 + 1.2, -W / 2 + 3.8, 5.9, 6.3, -D / 2 - 0.14, -D / 2 - 0.1), CLOTH, None)
    return sp, [(-4.0, -2.5, 3.6), (4.0, -2.5, 3.6), (-4.0, 2.5, 3.6), (4.0, 2.5, 3.6)], H + 0.3

# ================================================================================================ ghost town
def wall_x(sp, x0, x1, z, y0, y1, holes, mat, t=0.4, trim=TRIM):
    """Wall along X from x0..x1 at z, thickness t. holes = [(xa, xb, ya, yb)] cut as openings (built around)."""
    xs = sorted({x0, x1, *[h[0] for h in holes], *[h[1] for h in holes]})
    for a, b in zip(xs[:-1], xs[1:]):
        cut = [h for h in holes if h[0] <= a and h[1] >= b]
        if not cut:
            sp.add(blk(a, b, y0, y1, z - t / 2, z + t / 2), mat, 0.02); continue
        ys = sorted({y0, y1, *[h[2] for h in cut], *[h[3] for h in cut]})
        for c, d in zip(ys[:-1], ys[1:]):
            if any(h[2] <= c and h[3] >= d for h in cut): continue
            sp.add(blk(a, b, c, d, z - t / 2, z + t / 2), mat, 0.02)
    for (xa, xb, ya, yb) in holes:
        sp.add(blk(xa - 0.08, xb + 0.08, ya - 0.12, ya, z - t / 2 - 0.08, z + t / 2 + 0.08), trim, 0.02)   # sill
        sp.add(blk(xa - 0.1, xb + 0.1, yb, yb + 0.18, z - t / 2 - 0.03, z + t / 2 + 0.03), trim, 0.02)    # lintel

def wall_z(sp, z0, z1, x, y0, y1, holes, mat, t=0.4, trim=TRIM):
    tmp = P("tmp", "", "")
    wall_x(tmp, z0, z1, 0.0, y0, y1, holes, mat, t, trim)
    for m in tmp.pieces:
        sp.pieces.append(m.rotate("y", -90).translate(x, 0, 0))

def rubble(sp, cx, cz, r, n, seed, mats=(PLAST, TRIM, CONCD)):
    rnd = random.Random(seed)
    for k in range(n):
        a = rnd.uniform(0, 6.283); d = r * math.sqrt(rnd.random())
        s = rnd.uniform(0.25, 0.8) * (1.2 - d / r * 0.6)
        b = blk(-s, s, -s * 0.5, s * 0.5, -s * 0.7, s * 0.7).rotate("x", rnd.uniform(-30, 30)).rotate("y", rnd.uniform(0, 180)).rotate("z", rnd.uniform(-25, 25))
        sp.add(b.translate(cx + d * math.cos(a), s * 0.35 + (r - d) * 0.25, cz + d * math.sin(a)), mats[k % len(mats)], 0.03)

def rebar(sp, x, y, z, n, seed, up=True):
    rnd = random.Random(seed)
    for k in range(n):
        dx, dz = rnd.uniform(-0.4, 0.4), rnd.uniform(-0.15, 0.15)
        tip = (x + dx + rnd.uniform(-0.3, 0.3), y + (rnd.uniform(0.5, 1.2) if up else 0), z + dz + rnd.uniform(-0.3, 0.3) + (0 if up else rnd.uniform(0.6, 1.2)))
        sp.add(cylx((x + dx, y - 0.1, z + dz), tip, 0.025, 0.02, 5), RUST)

def house_a(seed=1, paint=PLAST):
    """Two storeys, broken corner (+X, +Z), balcony on the front."""
    sp = P(f"house_a{seed}", "Town house", "prop")
    W, D, F = 11.0, 8.0, 3.4
    sp.add(blk(-W / 2 - 0.3, W / 2 + 0.3, 0, 0.35, -D / 2 - 0.3, D / 2 + 0.3), CONCD, 0.03)
    win = lambda xa, y: (xa, xa + 1.3, y + 0.9, y + 2.3)
    front = [(-1.0, 1.0, 0.35, 2.6), win(-4.3, 0.35), win(2.9, 0.35), win(-4.3, F), win(-1.0, F), win(2.4, F)]
    back = [win(-3.8, 0.35), win(1.6, 0.35), win(-3.8, F)]
    side = [(-1.6, -0.3, 1.25, 2.65), (-1.6, -0.3, F + 0.9, F + 2.3)]
    wall_x(sp, -W / 2, W / 2, -D / 2, 0.35, 2 * F, front, paint)
    wall_x(sp, -W / 2, 1.2, D / 2, 0.35, 2 * F, back, paint)
    wall_x(sp, 1.2, W / 2, D / 2, 0.35, F + 0.6, [win(1.6, 0.35)], paint)                     # broken back wall
    wall_z(sp, -D / 2 + 0.2, D / 2 - 0.2, -W / 2, 0.35, 2 * F, side, paint)
    wall_z(sp, -D / 2 + 0.2, 0.8, W / 2, 0.35, 2 * F, [(-1.6, -0.3, 1.25, 2.65)], paint)
    wall_z(sp, 0.8, D / 2 - 0.2, W / 2, 0.35, F + 0.9, [], paint)
    # jagged tops along the break
    rnd = random.Random(seed)
    for k in range(6):
        x = 1.4 + k * 0.7; h = F + 0.6 + rnd.uniform(0.2, 1.8) * (1 - k / 7)
        sp.add(blk(x, x + 0.7, F + 0.6, h, D / 2 - 0.2, D / 2 + 0.2), paint, 0.03)
    rebar(sp, 3.0, F + 1.0, D / 2, 5, seed)
    # floor slab (missing over the broken corner), parapet, roof slab
    sp.add(blk(-W / 2 + 0.2, W / 2 - 0.2, F - 0.12, F + 0.12, -D / 2 + 0.2, 0.8), CONCD, 0.02)
    sp.add(blk(-W / 2 + 0.2, 1.0, F - 0.12, F + 0.12, 0.8, D / 2 - 0.2), CONCD, 0.02)
    sp.add(blk(-W / 2 - 0.1, 1.2, 2 * F, 2 * F + 0.25, -D / 2 - 0.1, D / 2 + 0.1), CONCD, 0.02)
    sp.add(blk(1.2, W / 2 + 0.1, 2 * F, 2 * F + 0.25, -D / 2 - 0.1, 0.8), CONCD, 0.02)
    sp.add(blk(-W / 2 - 0.15, W / 2 + 0.15, F - 0.25, F - 0.05, -D / 2 - 0.3, -D / 2 - 0.15), TRIM, 0.01)  # string course
    railing_line(sp, (-W / 2, 2 * F + 0.25, -D / 2), (1.0, 2 * F + 0.25, -D / 2), 0.9, 1.2, RUST, RUST)
    rebar(sp, 1.2, 2 * F + 0.2, 0.8, 4, seed + 3, up=False)
    # balcony with shutters and a hanging cloth
    sp.add(blk(-1.6, 1.6, F + 0.0, F + 0.18, -D / 2 - 1.3, -D / 2), CONCD, 0.02)
    railing_line(sp, (-1.6, F + 0.18, -D / 2 - 1.25), (1.6, F + 0.18, -D / 2 - 1.25), 1.0, 0.4, RUST, RUST)
    sp.add(blk(-1.0, 1.0, F + 0.5, F + 1.3, -D / 2 - 1.3, -D / 2 - 1.25), [CLOTH, CLOTH2][seed % 2], None)
    for xa in (-4.3, 2.9):
        for sx in (0, 1):
            x = xa - 0.7 + sx * 2.0
            sp.add(blk(x, x + 0.6, 1.25, 2.65, -D / 2 - 0.3, -D / 2 - 0.22).rotate("y", 0), WOOD, 0.01)
    sp.add(blk(-1.0, 1.0, 0.35, 2.55, -D / 2 + 0.05, -D / 2 + 0.12), WOOD, 0.01)                         # door leaf, ajar
    # AC unit, sign board, gutter pipe
    sp.add(blk(-4.0, -3.0, 5.2, 5.9, -D / 2 - 0.65, -D / 2 - 0.2), WHITE, 0.03)
    sp.add(blk(-0.7, 0.7, 2.75, 3.15, -D / 2 - 0.4, -D / 2 - 0.25), OLDP, 0.01)
    sp.add(cylx((-W / 2 + 0.25, 0.4, -D / 2 - 0.25), (-W / 2 + 0.25, 2 * F + 0.2, -D / 2 - 0.25), 0.07, 0.07, 8), RUST)
    # what fell off the corner
    rubble(sp, W / 2 + 1.2, D / 2 + 1.0, 3.2, 18, seed + 7, (paint, TRIM, CONCD))
    return sp, [(-3.0, -2.0, 3.0), (3.0, -2.0, 3.0), (-3.0, 2.0, 3.0), (3.0, 2.0, 3.0), (6.4, 5.0, 1.6)], 2 * F + 0.3

def house_b(seed=1, paint=PLAST2):
    """One-storey shop with an awning and a flat roof full of junk."""
    sp = P(f"house_b{seed}", "Town shop", "prop")
    W, D, H = 12.0, 9.0, 4.4
    sp.add(blk(-W / 2 - 0.3, W / 2 + 0.3, 0, 0.3, -D / 2 - 1.6, D / 2 + 0.3), CONCD, 0.03)
    wall_x(sp, -W / 2, W / 2, -D / 2, 0.3, H, [(-4.8, -0.4, 0.3, 3.0), (0.6, 2.0, 0.3, 2.6), (3.0, 4.8, 1.2, 2.8)], paint)
    wall_x(sp, -W / 2, W / 2, D / 2, 0.3, H, [(-2.0, -0.6, 1.3, 2.6), (2.0, 3.4, 1.3, 2.6)], paint)
    wall_z(sp, -D / 2 + 0.2, D / 2 - 0.2, -W / 2, 0.3, H, [(-1.0, 0.4, 1.3, 2.6)], paint)
    wall_z(sp, -D / 2 + 0.2, D / 2 - 0.2, W / 2, 0.3, H, [(0.6, 1.8, 0.3, 2.5)], paint)
    sp.add(blk(-W / 2 - 0.1, W / 2 + 0.1, H, H + 0.25, -D / 2 - 0.1, D / 2 + 0.1), CONCD, 0.02)
    for (a, b, c, d) in ((-W / 2, W / 2, -D / 2, -D / 2 + 0.25), (-W / 2, W / 2, D / 2 - 0.25, D / 2), (-W / 2, -W / 2 + 0.25, -D / 2, D / 2), (W / 2 - 0.25, W / 2, -D / 2, D / 2)):
        sp.add(blk(a, b, H + 0.25, H + 1.0, c, d), paint, 0.02)                                         # parapet
    sp.add(blk(-W / 2 - 0.1, W / 2 + 0.1, H + 1.0, H + 1.12, -D / 2 - 0.05, -D / 2 + 0.3), TRIM, 0.01)
    # shop sign and awning on poles
    sp.add(blk(-4.8, 1.0, 3.2, 4.1, -D / 2 - 0.35, -D / 2 - 0.2), WHITE, 0.02)
    sp.add(blk(-4.5, 0.7, 3.4, 3.9, -D / 2 - 0.4, -D / 2 - 0.34), [CLOTH, CLOTH2, HAZ][seed % 3], None)
    aw = hexa([(-5.2, 3.0, -D / 2 - 0.2), (2.4, 3.0, -D / 2 - 0.2), (2.4, 2.45, -D / 2 - 2.3), (-5.2, 2.45, -D / 2 - 2.3),
               (-5.2, 3.08, -D / 2 - 0.2), (2.4, 3.08, -D / 2 - 0.2), (2.4, 2.53, -D / 2 - 2.3), (-5.2, 2.53, -D / 2 - 2.3)])
    sp.add(aw, [CLOTH2, CLOTH][seed % 2], 0.01)
    for k in range(8): sp.add(blk(-5.2 + k * 0.95, -4.8 + k * 0.95, 2.3, 2.5, -D / 2 - 2.32, -D / 2 - 2.26), WHITE, None)
    for x in (-5.0, 2.2):
        sp.add(cylx((x, 0.3, -D / 2 - 2.2), (x, 2.5, -D / 2 - 2.2), 0.06, 0.06, 8), RUST)
    # roof junk: water tank, AC units, satellite dish, antenna
    sp.add(cylx((3.0, H + 0.25, 2.0), (3.0, H + 1.9, 2.0), 0.8, 0.8, 18), M("plastic_black", (0.08, 0.08, 0.09), 0.0, 0.6))
    sp.add(blk(2.2, 3.8, H + 0.25, H + 0.5, 1.2, 2.8), RUST, 0.01)
    for x in (-3.5, -1.8): sp.add(blk(x, x + 1.1, H + 0.25, H + 1.0, -2.5, -1.7), WHITE, 0.03)
    sp.add(sph(0.6, (-4.0, H + 1.3, 2.4), 16).scale(1, 1, 0.35).rotate("x", 35).translate(0, 0, 0), WHITE)
    sp.add(cylx((-4.0, H + 0.25, 2.6), (-4.0, H + 1.1, 2.6), 0.05, 0.05, 6), GUN)
    sp.add(cylx((0.5, H + 0.25, 3.5), (0.5, H + 5.5, 3.5), 0.05, 0.03, 6), GUN)
    for y in (H + 3.0, H + 4.0, H + 5.0): sp.add(cylx((-0.3, y, 3.5), (1.3, y, 3.5), 0.03, 0.03, 5), GUN)
    # crates and a barrel outside
    sp.add(blk(3.4, 4.4, 0.3, 1.2, -D / 2 - 1.3, -D / 2 - 0.4), WOOD, 0.03)
    sp.add(blk(3.6, 4.3, 1.2, 1.8, -D / 2 - 1.2, -D / 2 - 0.5), WOOD, 0.03)
    sp.add(cylx((5.2, 0.3, -D / 2 - 0.9), (5.2, 1.3, -D / 2 - 0.9), 0.34, 0.34, 14), CONT["blue"])
    return sp, [(-3.2, -1.5, 3.2), (3.2, -1.5, 3.2), (-3.2, 2.2, 3.0), (3.2, 2.2, 3.0)], H + 1.0

def water_tower():
    sp = P("water_tower", "Water tower", "prop")
    H = 13.0
    legs = ring(4, 3.0, math.pi / 4)
    for (x, z) in legs:
        sp.add(blk(x - 0.4, x + 0.4, 0, 0.5, z - 0.4, z + 0.4), CONC, 0.02)
        sp.add(limb((x, 0.5, z), (x * 0.75, H, z * 0.75), [(0, 0.22, 0.22), (1, 0.2, 0.2)]), RUST, 0.01)
    for y0, y1 in ((0.8, 4.6), (4.6, 8.6), (8.6, H)):
        t0, t1 = 1 - 0.25 * (y0 / H), 1 - 0.25 * (y1 / H)
        for i in range(4):
            a, b = legs[i], legs[(i + 1) % 4]
            sp.add(cylx((a[0] * t0, y0, a[1] * t0), (b[0] * t1, y1, b[1] * t1), 0.05, 0.05, 5), RUST)
            sp.add(cylx((b[0] * t0, y0, b[1] * t0), (a[0] * t1, y1, a[1] * t1), 0.05, 0.05, 5), RUST)
            sp.add(cylx((a[0] * t1, y1, a[1] * t1), (b[0] * t1, y1, b[1] * t1), 0.08, 0.08, 6), RUST)
    sp.add(cylx((0, H, 0), (0, H + 0.2, 0), 3.4, 3.4, 28), GUN)
    sp.add(cylx((0, H + 0.2, 0), (0, H + 4.4, 0), 3.0, 3.0, 32), TANKW)
    for y in (H + 1.2, H + 2.6, H + 3.8): sp.add(prims.torus(3.02, 0.05, 48, 5).translate(0, y, 0), GUN)
    sp.add(cylx((0, H + 4.4, 0), (0, H + 5.6, 0), 3.1, 0.3, 32), RUST)
    railing_circle(sp, 3.35, H + 0.2, 20, 1.0, RUST, RUST)
    ladder(sp, 3.2, 0.0, 0.0, H + 0.2, 0)
    sp.add(cylx((0, 0, 0), (0, H, 0), 0.3, 0.3, 12), STEEL)
    sp.add(blk(-2.2, 2.2, H + 2.0, H + 3.0, -3.05, -2.9), CLOTH2, None)
    return sp, [(x, z, 0.6) for (x, z) in legs] + [(0, 0, 0.5)], H + 5.6

# ================================================================================================ salt flats
def solar_row():
    sp = P("solar_row", "Solar row", "prop")
    for k in range(8):
        x = -10.5 + k * 3.0
        sp.add(cylx((x - 1.0, 0, -0.4), (x - 1.0, 1.4, -0.4), 0.08, 0.08, 8), STEEL)
        sp.add(cylx((x + 1.0, 0, -0.4), (x + 1.0, 1.4, -0.4), 0.08, 0.08, 8), STEEL)
        sp.add(cylx((x - 1.0, 0, 0.7), (x - 1.0, 2.1, 0.7), 0.08, 0.08, 8), STEEL)
        sp.add(cylx((x + 1.0, 0, 0.7), (x + 1.0, 2.1, 0.7), 0.08, 0.08, 8), STEEL)
        pan = blk(-1.42, 1.42, -0.04, 0.04, -0.95, 0.95).rotate("x", -28).translate(x, 1.8, 0.15)
        sp.add(pan, ALU, 0.01)
        for c in range(4):
            cell = blk(-1.36 + c * 0.69, -0.7 + c * 0.69, 0.04, 0.06, -0.9, 0.9).rotate("x", -28).translate(x, 1.8, 0.15)
            sp.add(cell, PANEL, None)
        if k % 3 == 1:   # broken panel
            sp.add(blk(-0.6, 0.6, 0, 0.05, -0.5, 0.5).rotate("z", 14).rotate("y", 30).translate(x + 0.3, 0.05, -1.6), PANEL, 0.01)
    sp.add(blk(12.6, 14.0, 0, 1.8, -0.6, 0.6), WHITE, 0.03)                                             # inverter
    sp.add(blk(12.5, 14.1, 1.8, 1.95, -0.7, 0.7), GUN, 0.01)
    sp.add(sph(0.08, (13.3, 1.4, -0.62), 6), GLOW_G)
    sp.add(tube_path([(12.6, 0.4, 0.0), (11.8, 0.1, 0.4), (-11.0, 0.1, 0.4)], 0.05, 6), RUB)
    return sp, [(-7.5, 0.2, 1.8), (-1.5, 0.2, 1.8), (4.5, 0.2, 1.8), (10.5, 0.2, 1.6), (13.3, 0, 0.9)], 2.4

def wind_turbine():
    sp = P("wind_turbine", "Wind turbine", "prop")
    H = 34.0
    sp.add(cylx((0, 0, 0), (0, 0.6, 0), 3.0, 2.8, 24), CONC, 0.03)
    sp.add(cylx((0, 0.6, 0), (0, H, 0), 1.6, 0.95, 28), WHITE)
    sp.add(blk(-0.5, 0.5, 0.6, 2.8, -1.62, -1.45), GUN, 0.01)
    for y in (12.0, 24.0): sp.add(prims.torus(1.6 - 0.65 * y / H + 0.02, 0.03, 36, 4).translate(0, y, 0), GUN)
    nac = loft([(-2.0, 0, 0, 1.9, 2.1), (2.8, 0, 0, 1.7, 1.9), (4.0, 0, 0, 1.2, 1.4)], axis="z")
    sp.add(nac.translate(0, H + 1.0, 0).translate(0, 0, -1.0), WHITE, 0.08, seg=2)
    sp.add(sph(0.95, (0, H + 1.0, -3.4), 18).scale(1, 1, 1.3).translate(0, 0, 0), WHITE)
    sp.add(blk(-0.25, 0.25, H + 1.95, H + 2.4, 1.0, 2.0), GUN, 0.01)
    sp.add(sph(0.12, (0, H + 2.5, 1.5), 8), GLOW_R)
    for k in range(3):
        a = math.radians(k * 120 + 15)
        blade = loft([(0.0, 0, 0, 1.4, 0.35), (4.0, 0.25, 0, 1.6, 0.3), (12.0, 0.3, 0, 0.9, 0.18), (17.0, 0.2, 0, 0.35, 0.08)])
        blade = blade.rotate("z", -math.degrees(a) + 90).translate(0, H + 1.0, -3.6)
        sp.add(blade, WHITE, 0.02)
        tip = (math.cos(a) * 16.5, H + 1.0 + math.sin(a) * 16.5, -3.6)
    return sp, [(0, 0, 2.6)], H + 18.0

# ================================================================================================ canyon bridge
def bridge_broken():
    """Origin on the canyon rim at the road; the deck runs along X across the canyon, the middle span has fallen in.
    The canyon floor is about 17 m below the rim."""
    sp = P("bridge_broken", "Broken bridge", "prop")
    W, T, FLOOR = 10.0, 1.4, -18.0
    for sx in (-1, 1):
        # abutment block buried in the rim
        sp.add(taper_blk(sx * 45.0, -3.0, 0, 6.0, W + 3, 7.0, W + 2, 6.0), CONC, 0.06, seg=2)
        # pier with a buttress foot and a cap
        px = sx * 14.0
        sp.add(taper_blk(px, (FLOOR + -0.6) / 2, 0, 3.6, W - 2.0, 2.6, W - 3.0, -FLOOR - 0.6), CONC, 0.06, seg=2)
        sp.add(taper_blk(px, FLOOR + 1.0, 0, 6.0, W + 1, 4.4, W - 1, 2.0), CONCD, 0.05)
        sp.add(blk(px - 1.8, px + 1.8, -T - 0.8, -T, -W / 2 - 0.3, W / 2 + 0.3), CONCD, 0.04)
        for zz in (-3.0, 0.0, 3.0): sp.add(blk(px - 0.5, px + 0.5, FLOOR + 2.0, -T - 0.8, zz - 0.06, zz + 0.06), RUST, None)  # stains
        # intact span from the abutment to the pier
        a, b = sorted((sx * 42.0, px))
        sp.add(blk(a, b, -T, 0, -W / 2, W / 2), CONC, 0.04)
        for zz in (-W / 2 + 1.0, W / 2 - 1.0):
            sp.add(blk(a, b, -T - 1.5, -T, zz - 0.4, zz + 0.4), CONCD, 0.03)                           # girders
        for zz in (-W / 2, W / 2):
            sp.add(blk(a, b, 0, 0.8, zz - 0.25 if zz < 0 else zz - 0.05, zz + 0.05 if zz < 0 else zz + 0.25), CONCD, 0.03)  # kerb wall
            railing_line(sp, (a, 0.8, zz), (b, 0.8, zz), 0.7, 2.5, RUST, RUST)
        for xx in (a + 6.0, b - 6.0):
            sp.add(cylx((xx, 0.8, -W / 2 + 0.2), (xx, 7.5, -W / 2 + 0.2), 0.12, 0.09, 8), GUN)
            sp.add(cylx((xx, 7.5, -W / 2 + 0.2), (xx, 7.5, -W / 2 + 2.2), 0.08, 0.08, 6), GUN)
            sp.add(blk(xx - 0.25, xx + 0.25, 7.25, 7.45, -W / 2 + 1.9, -W / 2 + 2.6), WHITE, None)
        for k in range(int((b - a) / 3)):
            x = a + 1.0 + k * 3.0
            sp.add(blk(x, x + 1.6, 0.0, 0.02, -0.12, 0.12), WHITE, None)                                # centre line
        rebar(sp, px - sx * 1.9, -0.5, 0.0, 8, 4 + sx)
    # the fallen middle: one slab hanging off the left pier into the canyon, one lying on the floor
    hang = blk(0, 13.0, -T, 0, -W / 2 + 0.4, W / 2 - 0.4).rotate("z", -52).translate(-12.2, -0.4, 0)
    sp.add(hang, CONC, 0.05)
    sp.add(blk(0, 13.0, -T - 1.5, -T, -W / 2 + 1.0, -W / 2 + 1.8).rotate("z", -52).translate(-12.2, -0.4, 0), CONCD, 0.03)
    low = blk(-6.0, 6.0, 0, T, -W / 2 + 0.2, W / 2 - 0.2).rotate("z", 9).rotate("y", 12).translate(5.0, FLOOR + 0.6, 1.0)
    sp.add(low, CONC, 0.05)
    rubble(sp, 0.0, -1.0, 7.0, 26, 31, (CONC, CONCD, ROCKR))
    for k in range(26): pass
    sp.pieces[-26:] = [m.translate(0, FLOOR, 0) for m in sp.pieces[-26:]]
    railing_line(sp, (-1.0, FLOOR + 2.6, -3.8), (10.0, FLOOR + 1.0, -2.6), 0.7, 2.5, RUST, RUST)
    cols = [(x, 0, 5.2) for x in (-38, -30, -22, 22, 30, 38)] + [(-14, 0, 2.2), (14, 0, 2.2), (5.0, 1.0, 4.0)]
    return sp, cols, 0.8

# ================================================================================================ radar hill
def lathe(profile, n=40):
    """Revolve [(r, y), ...] round the Y axis into a mesh."""
    V, F = [], []
    m = len(profile)
    for i in range(n):
        a = 2 * math.pi * i / n
        for (r, y) in profile: V.append((r * math.cos(a), y, r * math.sin(a)))
    for i in range(n):
        j = (i + 1) % n
        for k in range(m - 1):
            F.append([i * m + k, i * m + k + 1, j * m + k + 1, j * m + k])
    from production3d.mesh import Mesh
    return Mesh(V, F)

def radar_dish():
    sp = P("radar_dish", "Radar dish", "prop")
    sp.add(cylx((0, 0, 0), (0, 3.2, 0), 4.4, 4.0, 36), CONC, 0.04)
    sp.add(cylx((0, 3.2, 0), (0, 3.5, 0), 4.3, 4.3, 36), GUN)
    railing_circle(sp, 4.0, 3.5, 24, 1.0)
    sp.add(blk(-0.7, 0.7, 0.0, 2.3, -4.15, -3.9), GUN, 0.01)
    ladder(sp, 4.3, 1.5, 0.0, 3.5, 0)
    sp.add(cylx((0, 3.5, 0), (0, 7.5, 0), 1.6, 1.3, 24), STEEL)
    sp.add(cylx((0, 7.5, 0), (0, 8.2, 0), 2.0, 2.0, 24), GUN)
    for sx in (-1, 1):
        sp.add(blk(sx * 1.9 - 0.35, sx * 1.9 + 0.35, 8.2, 11.0, -0.5, 0.5), GUN, 0.03)                  # yoke
    pivot = (0, 10.6, 0); tilt = 38
    def T(m): return m.rotate("x", tilt).translate(*pivot)
    # dish: a paraboloid with thickness, facing -Z (tilted up), back ribs and the feed on struts
    R, depth = 8.5, 2.4
    prof = [(R * t, depth * t * t) for t in [k / 10 for k in range(11)]]
    inner = lathe(prof, 48).rotate("x", -90).translate(0, 0, -0.8)
    outer = lathe([(r, y - 0.18) for (r, y) in prof], 48).rotate("x", -90).translate(0, 0, -0.8)
    sp.add(T(inner.flip()), WHITE)
    sp.add(T(outer), ALU)
    sp.add(T(prims.torus(R, 0.12, 64, 6).rotate("x", 90).translate(0, 0, -0.8 - depth)), GUN)
    for k in range(8):
        a = 2 * math.pi * k / 8
        sp.add(T(cylx((0, 0, 1.0), (R * 0.95 * math.cos(a), R * 0.95 * math.sin(a), -0.8 - depth * 0.9 + 0.5), 0.1, 0.07, 6)), GUN)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.5
        sp.add(T(cylx((R * 0.6 * math.cos(a), R * 0.6 * math.sin(a), -0.8 - depth * 0.36), (0, 0, -6.4), 0.07, 0.07, 6)), GUN)
    sp.add(T(cylx((0, 0, -6.2), (0, 0, -7.2), 0.45, 0.3, 14)), GUN)
    sp.add(T(sph(0.2, (0, 0, -7.3), 8)), GLOW_R)
    sp.add(T(blk(-1.2, 1.2, -1.0, 1.0, 0.6, 2.2)), GUN, 0.04)
    sp.add(T(cylx((0, 0, -0.75), (0, 0, 1.0), 0.9, 0.9, 20)), GUN)                                          # counterweight
    return sp, [(0, 0, 4.4)], 11.5

def radar_hut():
    sp = P("radar_hut", "Radar control", "prop")
    W, D, H = 12.0, 7.0, 3.8
    sp.add(blk(-W / 2 - 0.4, W / 2 + 0.4, 0, 0.35, -D / 2 - 1.2, D / 2 + 0.4), CONCD, 0.03)
    sp.add(blk(-W / 2, W / 2, 0.35, H, -D / 2, D / 2), WHITE, 0.08, seg=2)
    for x in (-4.5, -1.5, 1.5):
        sp.add(blk(x, x + 1.8, 1.4, 2.6, -D / 2 - 0.05, -D / 2 + 0.02), GLASSD, None)
        sp.add(blk(x - 0.1, x + 1.9, 2.6, 2.75, -D / 2 - 0.15, -D / 2 + 0.02), GUN, 0.01)
    sp.add(blk(3.6, 4.8, 0.35, 2.6, -D / 2 - 0.08, -D / 2 + 0.02), GUN, 0.01)
    sp.add(blk(-W / 2 - 0.1, W / 2 + 0.1, H, H + 0.3, -D / 2 - 0.1, D / 2 + 0.1), GUN, 0.03)
    sp.add(blk(-W / 2 - 0.05, W / 2 + 0.05, 0.9, 1.1, -D / 2 - 0.06, D / 2 + 0.06), CLOTH2, None)       # stripe
    # roof: two small dishes, a lattice mast, HVAC
    for (x, z, r) in ((-3.5, 1.5, 1.0), (-0.8, 1.8, 0.7)):
        sp.add(cylx((x, H + 0.3, z), (x, H + 1.2, z), 0.08, 0.08, 6), GUN)
        d = lathe([(r * t, 0.35 * r * t * t) for t in [k / 6 for k in range(7)]], 24).rotate("x", -60).translate(x, H + 1.5, z)
        sp.add(d, WHITE)
    mx, mz = 4.0, 1.5
    for (dx, dz) in ring(3, 0.5):
        sp.add(cylx((mx + dx, H + 0.3, mz + dz), (mx + dx * 0.3, H + 12.0, mz + dz * 0.3), 0.06, 0.04, 6), GUN)
    for y in range(1, 12, 2):
        p = [(mx + dx * (1 - 0.7 * y / 12), H + 0.3 + y, mz + dz * (1 - 0.7 * y / 12)) for (dx, dz) in ring(3, 0.5)]
        for i in range(3): sp.add(cylx(p[i], p[(i + 1) % 3], 0.025, 0.025, 4), GUN)
    sp.add(sph(0.18, (mx, H + 12.2, mz), 8), GLOW_R)
    sp.add(blk(0.8, 2.6, H + 0.3, H + 1.2, -2.6, -1.2), WHITE, 0.03)
    # generator outside with exhaust and fuel drums
    sp.add(blk(W / 2 + 1.0, W / 2 + 3.4, 0, 1.8, -1.2, 1.2), TANKG, 0.04)
    sp.add(cylx((W / 2 + 3.0, 1.8, 0.6), (W / 2 + 3.0, 3.0, 0.6), 0.12, 0.12, 8), RUST)
    for k in range(3):
        sp.add(cylx((W / 2 + 1.4 + k * 0.75, 0, 2.0), (W / 2 + 1.4 + k * 0.75, 0.9, 2.0), 0.3, 0.3, 14), [CONT["red"], CONT["blue"], HAZ][k])
    # sandbag nest by the door
    for row in range(2):
        for i in range(7 - row):
            a = math.radians(-60 + (i + 0.5 * row) * 20)
            sandbag(sp, 3.0 + 3.0 * math.cos(a), row * 0.3, -D / 2 - 2.5 + 3.0 * math.sin(a) * 0.3, math.degrees(a))
    return sp, [(-3.5, 0, 3.0), (1.0, 0, 3.0), (4.5, 0, 2.6), (W / 2 + 2.2, 0, 1.4)], H + 0.3

# ================================================================================================ crash site
def dropship():
    """A crashed dropship: nose ploughed into the crater wall, tail section snapped off, one wing torn away."""
    sp = P("dropship_wreck", "Crashed dropship", "prop")
    pose = lambda m: m.rotate("x", -9).rotate("z", 7).translate(0, 0.6, 0)
    def hull(z0, z1, r0, r1, n=10):
        return cylx((0, 0, z0), (0, 0, z1), r0, r1, n).rotate("z", 180.0 / n).scale(1.18, 0.82, 1.0)
    # faceted round fuselage: nose cone, cabin, main body; armour belt and spine on top
    sp.add(pose(hull(-17.5, -13.0, 0.9, 2.7).translate(0, 3.0, 0)), HULL, 0.06)
    sp.add(pose(hull(-13.0, -4.0, 2.7, 3.1).translate(0, 3.0, 0)), HULL, 0.06)
    sp.add(pose(hull(-4.0, 5.0, 3.1, 3.2).translate(0, 3.0, 0)), HULL, 0.06)
    sp.add(pose(hull(-4.2, -3.8, 3.2, 3.2).translate(0, 3.0, 0)), HULL2, 0.02)
    sp.add(pose(hull(1.8, 2.2, 3.3, 3.3).translate(0, 3.0, 0)), HULL2, 0.02)
    sp.add(pose(taper_blk(0, 5.75, -3.0, 1.6, 13.0, 1.1, 12.0, 0.7)), HULL2, 0.04)                  # spine
    sp.add(pose(blk(-2.2, 2.2, 0.35, 1.2, -12.0, 5.0)), HULL2, 0.05)                                     # belly keel
    sp.add(pose(loft([(-15.6, 0, 4.2, 2.2, 0.9), (-12.0, 0, 5.0, 3.0, 1.1), (-9.5, 0, 5.3, 2.6, 0.5)], axis="z")), GLASSD, 0.04)  # canopy
    sp.add(pose(blk(-0.08, 0.08, 4.4, 5.6, -12.0, -11.8)), HULL2, None)                                 # canopy frame
    for z in (-8.0, -1.0):
        for sx in (-1, 1):
            sp.add(pose(blk(sx * 3.62 - 0.05, sx * 3.62 + 0.05, 1.6, 4.4, z, z + 2.6)), HULL2, 0.01)     # hatch outlines
    sp.add(pose(blk(-3.75, -3.6, 2.2, 4.0, -7.6, -5.8)), HAZ, None)
    sp.add(pose(blk(-3.78, -3.65, 4.4, 4.9, -12.0, 4.0)), OLDP, None)                                   # stripe
    sp.add(pose(blk(3.65, 3.78, 4.4, 4.9, -12.0, 4.0)), OLDP, None)
    # the snapped tail section, lying apart and rolled, with its fin
    tail = hull(0.0, 7.0, 3.1, 2.4).translate(0, 3.0, 0).merge(hull(7.0, 11.0, 2.4, 1.2).translate(0, 3.0, 0))
    roll = lambda m: m.rotate("z", -24).rotate("y", 18).translate(1.5, 0.3, 9.0)
    sp.add(roll(tail), HULL, 0.06)
    sp.add(roll(prism([(1.0, 4.6), (4.6, 4.6), (7.4, 9.6), (5.6, 9.6)], -0.25, 0.25)), HULL2, 0.05)
    sp.add(roll(cylx((0, 3.0, 11.0), (0, 3.0, 11.6), 1.0, 0.7, 12)), SCORCH)
    # torn ends with ribs and hanging cables
    for k in range(6):
        a = k / 6 * 6.283
        sp.add(pose(cylx((3.2 * math.cos(a), 3.4 + 2.6 * math.sin(a), 5.0), (3.4 * math.cos(a) * 1.05, 3.4 + 2.8 * math.sin(a), 6.2), 0.12, 0.05, 5)), RUST)
    sp.add(tube_path([(0.5, 3.0, 5.5), (0.8, 1.6, 6.8), (1.4, 0.2, 7.4)], 0.09, 8), RUB)
    sp.add(tube_path([(-1.2, 4.4, 5.5), (-1.6, 2.4, 7.0), (-2.4, 0.2, 7.8)], 0.07, 8), RUB)
    # right wing with engine pod, left wing stub and the torn wing out in the sand
    wing = hexa([(3.6, 1.6, -6.0), (14.0, 1.0, -1.0), (14.0, 1.0, 2.0), (3.6, 1.6, 3.0), (3.6, 2.3, -6.0), (14.0, 1.4, -1.0), (14.0, 1.4, 2.0), (3.6, 2.3, 3.0)])
    sp.add(pose(wing), HULL, 0.06)
    eng = cylx((11.0, 0.4, -4.0), (11.0, 0.4, 3.5), 1.6, 1.4, 24)
    sp.add(pose(eng), HULL2)
    sp.add(pose(prims.torus(1.6, 0.2, 32, 8).rotate("x", 90).translate(11.0, 0.4, -4.0)), STEEL)
    sp.add(pose(cylx((11.0, 0.4, -3.9), (11.0, 0.4, -3.4), 1.25, 1.25, 24)), GUN)
    sp.add(pose(cylx((11.0, 0.4, 3.5), (11.0, 0.4, 4.4), 1.3, 0.9, 20)), SCORCH)
    stub = hexa([(-3.6, 1.6, -5.0), (-7.0, 1.3, -2.5), (-7.0, 1.3, 1.0), (-3.6, 1.6, 2.0), (-3.6, 2.3, -5.0), (-7.0, 1.7, -2.5), (-7.0, 1.7, 1.0), (-3.6, 2.3, 2.0)])
    sp.add(pose(stub), HULL, 0.05)
    torn = hexa([(0, 0, 0), (9.0, 0, 3.5), (9.0, 0, 6.0), (0, 0, 7.0), (0, 0.5, 0), (9.0, 0.35, 3.5), (9.0, 0.35, 6.0), (0, 0.5, 7.0)])
    sp.add(torn.rotate("z", 12).rotate("y", 130).translate(-12.0, 0.2, 10.0), HULL, 0.05)
    sp.add(cylx((-18.0, 1.2, 4.0), (-14.0, 1.0, 9.0), 1.3, 1.2, 20).translate(0, 0, 0), HULL2)
    # landing gear sticking up, scattered plates, scorch and fire
    sp.add(pose(cylx((-2.0, 0.6, -3.0), (-3.4, -1.4, -3.5), 0.22, 0.2, 10)), STEEL)
    for k in range(5):                                                                                   # torn rib ends at the break
        a = k / 5 * 6.283 + 0.3
        sp.add(pose(cylx((3.0 * math.cos(a) * 1.18, 3.0 + 3.0 * math.sin(a) * 0.82, 5.0), (3.3 * math.cos(a) * 1.18, 3.0 + 3.2 * math.sin(a) * 0.82, 5.9), 0.1, 0.04, 5)), RUST)
    sp.add(cylx((5.0, 0.0, -10.0), (6.0, 3.0, -9.0), 0.25, 0.22, 10), STEEL)
    sp.add(cylx((5.4, 2.6, -9.6), (6.6, 3.4, -8.4), 0.5, 0.5, 14).translate(0, 0, 0), RUB)
    rnd = random.Random(9)
    for k in range(12):
        a = rnd.uniform(0, 6.283); r = rnd.uniform(9, 20)
        p = blk(-1.2, 1.2, -0.06, 0.06, -0.8, 0.8).rotate("x", rnd.uniform(-35, 35)).rotate("y", rnd.uniform(0, 180))
        sp.add(p.translate(r * math.cos(a), 0.3, r * math.sin(a)), [HULL, HULL2, RUST][k % 3], 0.02)
    sp.add(cylx((0, -0.05, -2.0), (0, 0.03, -2.0), 12.0, 12.0, 32), SCORCH)
    for (x, z, s) in ((2.0, 6.5, 1.0), (-4.5, 6.0, 0.7), (11.0, 5.0, 0.8)):
        sp.add(cylx((x, 0.0, z), (x, 1.6 * s, z), 0.7 * s, 0.05, 10), GLOW_Y)
    sp.add(sph(0.3, (-1.0, 6.2, -2.0), 10), GLOW_R)
    cols = [(0, -12.0, 3.0), (0, -6.0, 3.8), (0, 0.0, 3.8), (0, 4.0, 3.6), (2.5, 11.5, 3.4), (9.0, -1.0, 3.0), (-15.0, 7.0, 2.6)]
    return sp, cols, 7.0

# ================================================================================================ rail yard
def bogie(sp, x, y=0.0):
    sp.add(blk(x - 1.3, x + 1.3, y + 0.45, y + 0.85, -1.05, 1.05), GUN, 0.02)
    for dx in (-0.8, 0.8):
        for z in (-0.72, 0.72):
            sp.add(cylx((x + dx, y + 0.45, z - 0.06 if z < 0 else z), (x + dx, y + 0.45, z + 0.06 if z > 0 else z), 0.45, 0.45, 18).rotate("x", 0) if False else
                   cylx((x + dx, y + 0.45, z - 0.07), (x + dx, y + 0.45, z + 0.07), 0.45, 0.45, 18), STEEL)
    sp.add(cylx((x - 1.0, y + 0.7, -1.06), (x + 1.0, y + 0.7, -1.06), 0.12, 0.12, 8), RUST)

def boxcar(paint, seed=1):
    sp = P(f"boxcar_{seed}", "Boxcar", "prop")
    L, W, H, Y = 14.5, 3.0, 3.2, 1.2
    for x in (-5.0, 5.0): bogie(sp, x)
    sp.add(blk(-L / 2, L / 2, Y - 0.35, Y, -W / 2 + 0.1, W / 2 - 0.1), GUN, 0.02)
    sp.add(blk(-L / 2, L / 2, Y, Y + H, -W / 2, W / 2), paint, 0.05)
    for x in [-L / 2 + 0.9 * k for k in range(1, 17)]:
        for z in (-W / 2 - 0.04, W / 2 + 0.04):
            sp.add(blk(x - 0.05, x + 0.05, Y + 0.1, Y + H - 0.1, z - 0.04, z + 0.04), paint, None)
    sp.add(hexa([(-L / 2, Y + H, -W / 2), (L / 2, Y + H, -W / 2), (L / 2, Y + H, W / 2), (-L / 2, Y + H, W / 2),
                 (-L / 2, Y + H + 0.35, -0.3), (L / 2, Y + H + 0.35, -0.3), (L / 2, Y + H + 0.35, 0.3), (-L / 2, Y + H + 0.35, 0.3)]), paint, 0.03)
    for z in (-W / 2 - 0.1, W / 2 + 0.02):
        sp.add(blk(-1.8, 1.8, Y + 0.1, Y + H - 0.1, z, z + 0.08), RUST, 0.02)                         # sliding door
        sp.add(blk(-2.2, 2.2, Y + H - 0.12, Y + H, z - 0.04, z + 0.12), GUN, None)
    for sx in (-1, 1):
        sp.add(blk(sx * L / 2 - 0.1, sx * L / 2 + 0.6 * sx, Y - 0.2, Y + 0.2, -0.2, 0.2), GUN, 0.01)   # coupler
        ladder(sp, sx * (L / 2 + 0.06), -0.9, 0.3, Y + H, 0 if sx > 0 else 180)
    sp.add(blk(-6.5, -3.0, Y + 1.6, Y + 2.4, -W / 2 - 0.09, -W / 2 - 0.07), WHITE, None)                 # stencil
    return sp, [(-4.6, 0, 1.9), (0, 0, 1.9), (4.6, 0, 1.9)], Y + H + 0.35

def tanker(seed=2):
    sp = P("tankcar", "Tank car", "prop")
    L, R, Y = 13.5, 1.45, 1.2
    for x in (-4.8, 4.8): bogie(sp, x)
    sp.add(blk(-L / 2, L / 2, Y - 0.35, Y, -0.8, 0.8), GUN, 0.02)
    sp.add(cylx((-L / 2 + 0.6, Y + R, 0), (L / 2 - 0.6, Y + R, 0), R, R, 32), [TANKW, M("tank_black", (0.10, 0.10, 0.11), 0.5, 0.45)][seed % 2])
    for sx in (-1, 1):
        sp.add(sph(R, (sx * (L / 2 - 0.6), Y + R, 0), 24).scale(0.4, 1, 1).translate(sx * (L / 2 - 0.6) * 0.6, 0, 0), TANKW if seed % 2 == 0 else M("tank_black", (0.10, 0.10, 0.11), 0.5, 0.45))
    for x in (-3.0, 3.0): sp.add(prims.torus(R + 0.01, 0.06, 40, 5).rotate("z", 90).translate(x, Y + R, 0), GUN)
    sp.add(cylx((0, Y + 2 * R - 0.1, 0), (0, Y + 2 * R + 0.4, 0), 0.5, 0.5, 18), GUN)
    sp.add(blk(-1.4, 1.4, Y + 2 * R + 0.1, Y + 2 * R + 0.2, -0.9, 0.9), GUN, 0.01)
    railing_line(sp, (-1.4, Y + 2 * R + 0.2, -0.9), (1.4, Y + 2 * R + 0.2, -0.9), 0.9, 1.4, HAZ)
    sp.add(blk(-5.5, -2.0, Y + R - 0.25, Y + R + 0.25, -R - 0.02, -R + 0.1), HAZ, None)
    return sp, [(-4.4, 0, 1.7), (0, 0, 1.7), (4.4, 0, 1.7)], Y + 2 * R + 0.4

def loco():
    sp = P("locomotive", "Locomotive", "prop")
    L, W, Y = 17.0, 3.0, 1.3
    for x in (-5.6, 5.6): bogie(sp, x)
    sp.add(blk(-L / 2, L / 2, Y - 0.4, Y, -W / 2, W / 2), GUN, 0.03)
    sp.add(blk(-L / 2 + 0.2, L / 2 - 0.2, Y - 0.6, Y - 0.4, -W / 2 - 0.1, W / 2 + 0.1), HAZ, 0.01)
    sp.add(loft([(-L / 2 + 0.5, 0, Y + 1.5, 2.3, 3.0), (L / 2 - 4.5, 0, Y + 1.5, 2.3, 3.0)], axis="x").rotate("y", 0) if False else
           blk(-L / 2 + 0.5, L / 2 - 4.5, Y, Y + 3.0, -1.15, 1.15), LOCO, 0.08, seg=2)                     # long hood
    sp.add(blk(L / 2 - 4.5, L / 2 - 0.6, Y, Y + 3.9, -W / 2 + 0.05, W / 2 - 0.05), LOCO, 0.08, seg=2)  # cab
    sp.add(hexa([(L / 2 - 0.6, Y, -W / 2 + 0.05), (L / 2 + 0.3, Y, -W / 2 + 0.2), (L / 2 + 0.3, Y, W / 2 - 0.2), (L / 2 - 0.6, Y, W / 2 - 0.05),
                 (L / 2 - 0.6, Y + 2.2, -W / 2 + 0.05), (L / 2 + 0.1, Y + 2.2, -W / 2 + 0.2), (L / 2 + 0.1, Y + 2.2, W / 2 - 0.2), (L / 2 - 0.6, Y + 2.2, W / 2 - 0.05)]), LOCO, 0.06)  # nose
    for z in (-0.75, 0.75): sp.add(blk(L / 2 - 0.7, L / 2 - 0.55, Y + 2.4, Y + 3.4, z - 0.6, z + 0.6), GLASSD, None)
    for z in (-W / 2 + 0.03, W / 2 - 0.08): sp.add(blk(L / 2 - 3.8, L / 2 - 1.2, Y + 2.3, Y + 3.3, z, z + 0.05), GLASSD, None)
    sp.add(blk(L / 2 - 4.6, L / 2 - 0.5, Y + 3.9, Y + 4.1, -W / 2, W / 2), GUN, 0.02)
    for x in (-5.0, -2.0, 1.0):
        sp.add(blk(x - 1.0, x + 1.0, Y + 3.0, Y + 3.15, -0.9, 0.9), GUN, None)                        # radiator grilles
        for k in range(6): sp.add(blk(x - 0.9 + k * 0.33, x - 0.8 + k * 0.33, Y + 3.15, Y + 3.2, -0.85, 0.85), RUB, None)
    sp.add(cylx((-3.6, Y + 3.0, 0), (-3.6, Y + 3.9, 0), 0.25, 0.3, 12), GUN)
    for sx in (-1, 1):
        sp.add(blk(-L / 2 + 0.6, L / 2 - 4.6, Y + 0.8, Y + 1.0, sx * 1.16 - 0.03, sx * 1.16 + 0.03), WHITE, None)   # stripe
        sp.add(sph(0.18, (L / 2 + 0.32, Y + 1.5, sx * 0.9), 10), GLOW_Y)
    sp.add(sph(0.2, (L / 2 - 0.4, Y + 4.25, 0), 10), GLOW_Y)
    for x in range(-7, 6, 2):
        sp.add(cylx((x, Y + 0.05, -W / 2), (x, Y + 1.3, -W / 2), 0.03, 0.03, 5), HAZ)
    sp.add(cylx((-7.0, Y + 1.3, -W / 2), (5.0, Y + 1.3, -W / 2), 0.03, 0.03, 5), HAZ)
    return sp, [(-5.5, 0, 1.9), (-0.5, 0, 1.9), (4.5, 0, 1.9)], Y + 4.1

def station():
    sp = P("rail_station", "Station", "prop")
    sp.add(blk(-16.0, 16.0, 0, 1.0, -2.5, 2.5), CONC, 0.04)
    sp.add(blk(-16.0, 16.0, 1.0, 1.04, -2.5, -2.2), HAZ, None)
    for x in (-12, -6, 0, 6, 12):
        sp.add(cylx((x, 1.0, 0.8), (x, 4.6, 0.8), 0.12, 0.12, 10), GUN)
        sp.add(limb((x, 4.6, 0.8), (x, 4.3, -2.2), [(0, 0.12, 0.2), (1, 0.12, 0.14)]), GUN, 0.01)
    sp.add(hexa([(-14, 4.5, -2.6), (14, 4.5, -2.6), (14, 4.7, 1.4), (-14, 4.7, 1.4), (-14, 4.65, -2.6), (14, 4.65, -2.6), (14, 4.85, 1.4), (-14, 4.85, 1.4)]), RUST, 0.02)
    for x in (-9, -3, 3, 9):
        sp.add(blk(x - 0.8, x + 0.8, 1.0, 1.45, 1.4, 1.8), WOOD, 0.02)
        sp.add(blk(x - 0.8, x + 0.8, 1.45, 2.0, 1.8, 1.9), WOOD, 0.01)
    sp.add(blk(10.0, 16.0, 1.0, 4.4, 0.5, 5.5), PLAST, 0.05)
    sp.add(blk(9.9, 16.1, 4.4, 4.7, 0.4, 5.6), CONCD, 0.02)
    sp.add(blk(11.0, 12.6, 1.0, 3.2, 0.42, 0.52), WOOD, 0.01)
    sp.add(blk(13.2, 15.2, 2.0, 3.2, 0.42, 0.5), GLASSD, None)
    sp.add(blk(-3.0, 3.0, 3.6, 4.3, -0.05, 0.05), WHITE, 0.01)                                         # name board
    sp.add(blk(-2.8, 2.8, 3.7, 4.2, -0.08, -0.04), CLOTH2, None)
    for x in (-15.0, 15.5):
        sp.add(cylx((x, 1.0, -2.2), (x, 6.0, -2.2), 0.08, 0.06, 8), GUN)
        sp.add(sph(0.2, (x, 6.1, -2.2), 8), GLOW_Y)
    # signal post at the end
    sp.add(cylx((-18.0, 0, -3.5), (-18.0, 6.0, -3.5), 0.12, 0.1, 8), GUN)
    sp.add(blk(-18.4, -17.6, 4.6, 6.2, -3.7, -3.3), GUN, 0.03)
    sp.add(sph(0.16, (-18.0, 5.8, -3.75), 8), GLOW_R); sp.add(sph(0.16, (-18.0, 5.0, -3.75), 8), GLOW_G)
    return sp, [(x, 0, 2.6) for x in (-12, -6, 0, 6)] + [(12.0, 3.0, 3.0), (15.0, 3.0, 2.0)], 4.8

def props3():
    return {
        "tank_big": tank_big(TANKW, 1), "tank_big_g": tank_big(TANKG, 2), "tank_bullet": tank_bullet(),
        "refinery_column": column(), "pipe_rack": pipe_rack(), "process_unit": process_unit(),
        "house_a1": house_a(1, PLAST), "house_a2": house_a(2, PLAST2), "house_b1": house_b(1, PLAST2), "house_b2": house_b(2, PLAST),
        "water_tower": water_tower(), "solar_row": solar_row(), "wind_turbine": wind_turbine(),
        "bridge_broken": bridge_broken(), "radar_dish": radar_dish(), "radar_hut": radar_hut(), "dropship_wreck": dropship(),
        "boxcar_r": boxcar(CONT["red"], 1), "boxcar_b": boxcar(CONT["blue"], 2), "boxcar_o": boxcar(CONT["olive"], 3),
        "tankcar": tanker(), "locomotive": loco(), "rail_station": station(),
    }

# ================================================================================================ rocks v3
def rock3(seed, r=1.0, mat=ROCKR, squash=0.7, detail=3):
    """Sandstone boulder: soft lumps, then flat fractured facets from random plane cuts, flat base."""
    squash = min(squash, 0.72)
    import numpy as _n
    from production3d.mesh import Mesh as _Mesh
    rnd = _n.random.RandomState(seed)
    m = prims.ico_sphere(1.0, detail)
    V = _n.array(m.verts, float)
    k = rnd.uniform(1.4, 2.6, 3); ph = rnd.uniform(0, 6.28, 3)
    V = V * (1 + 0.16 * _n.sin(k[0] * V[:, 0] + ph[0]) * _n.cos(k[1] * V[:, 2] + ph[1]) + 0.08 * _n.sin(k[2] * V[:, 1] + ph[2]))[:, None]
    for _ in range(8):
        d = rnd.normal(size=3); d[1] = abs(d[1]) * 0.6 + 0.1 * rnd.rand(); d /= _n.linalg.norm(d)
        off = rnd.uniform(0.62, 0.9)
        s = V @ d; over = s > off
        V[over] -= (s[over] - off)[:, None] * d
    V[:, 0] *= rnd.uniform(0.9, 1.25); V[:, 1] *= squash; V *= r
    V[:, 1] = _n.maximum(V[:, 1], -0.32 * r * squash)
    out = _Mesh([tuple(v) for v in V], m.faces, [0] * len(m.faces), [mat])
    out.shading = "auto"; out.smooth_angle = 32
    return out
