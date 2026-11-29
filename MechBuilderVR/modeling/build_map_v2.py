"""Desert map v2: hard-surface cover props for the arena (containers, blast walls, bunkers, a fallen mech, pylons, rock
ridges), pickup crates, collision circles and pickup spots. Builds on build_map.py (terrain, mesas, sky stay).
glTF space: Y up, metres. Layout/collider coordinates are glTF space; the game flips Z."""
import sys, os, json, math, random
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *
from production3d import render
import build_map as BM

OUT = "/home/claude/mechvr/out/map"
os.makedirs(OUT, exist_ok=True)

CONC  = M("concrete",      (0.64, 0.61, 0.56), 0.0, 0.90)
CONCD = M("concrete_dark", (0.42, 0.40, 0.37), 0.0, 0.92)
RUST  = M("rust",          (0.46, 0.26, 0.15), 0.55, 0.70)
STEEL = M("steel",         (0.58, 0.60, 0.63), 0.75, 0.40)
GUN   = M("gunmetal",      (0.13, 0.14, 0.16), 0.70, 0.45)
RUB   = M("rubber",        (0.05, 0.05, 0.06), 0.0, 0.90)
HAZ   = M("hazard",        (0.95, 0.70, 0.08), 0.1, 0.55)
SANDB = M("sandbag",       (0.70, 0.60, 0.42), 0.0, 0.98)
SCORCH= M("scorch",        (0.09, 0.08, 0.07), 0.0, 0.95)
OLDP  = M("faded_paint",   (0.72, 0.36, 0.12), 0.2, 0.75)
GLASSD= M("glass_dark",    (0.05, 0.08, 0.10), 0.1, 0.15)
CONT  = {"red": M("container_red", (0.55, 0.16, 0.10), 0.35, 0.60),
         "blue": M("container_blue", (0.16, 0.30, 0.44), 0.35, 0.60),
         "olive": M("container_olive", (0.33, 0.36, 0.20), 0.35, 0.60)}
GLOW_G = M("glow_green", (0.25, 1.00, 0.35), 0.0, 0.3, emis=(0.25, 1.0, 0.35))
GLOW_B = M("glow_blue",  (0.20, 0.55, 1.00), 0.0, 0.3, emis=(0.20, 0.55, 1.0))
GLOW_C = M("glow_cyan",  (0.10, 0.90, 1.00), 0.0, 0.3, emis=(0.10, 0.90, 1.0))
GLOW_R = M("glow_red",   (1.00, 0.12, 0.10), 0.0, 0.3, emis=(1.0, 0.12, 0.10))
GLOW_Y = M("glow_amber", (1.00, 0.70, 0.15), 0.0, 0.3, emis=(1.0, 0.70, 0.15))

def yrot(m, deg):
    return m.rotate("y", deg) if deg else m

# ------------------------------------------------------------------------------------------------ containers
def container(sp, paint, cx=0.0, cy=0.0, cz=0.0, yaw=0.0, dent=0.0):
    """20 ft shipping container, length along X. Corrugated walls, corner castings, door bars."""
    L, W, H = 6.06, 2.44, 2.59
    pieces = []
    t = 0.12
    # body shell (slightly inset so the ribs and frame stand proud)
    pieces.append((blk(-L / 2 + 0.1, L / 2 - 0.1, 0.12, H - 0.1, -W / 2 + 0.04, W / 2 - 0.04), paint, 0.02))
    # corrugation ribs on both long sides
    n = 22
    for i in range(n):
        x = -L / 2 + 0.32 + i * (L - 0.64) / (n - 1)
        for s in (-1, 1):
            z0 = s * (W / 2 - 0.04)
            pieces.append((taper_blk(x, H / 2 + 0.01, z0 + s * 0.03, 0.15, 0.06, 0.15, 0.06, H - 0.32), paint, 0.012))
    # roof ribs
    for i in range(9):
        x = -L / 2 + 0.5 + i * (L - 1.0) / 8
        pieces.append((blk(x - 0.1, x + 0.1, H - 0.1, H - 0.05, -W / 2 + 0.12, W / 2 - 0.12), paint, 0.01))
    # frame: corner posts, top and bottom rails
    for sx in (-1, 1):
        for sz in (-1, 1):
            x = sx * (L / 2 - t / 2); z = sz * (W / 2 - t / 2)
            pieces.append((blk(x - t / 2, x + t / 2, 0.0, H, z - t / 2, z + t / 2), GUN, 0.015))
            for y in (0.0, H - 0.16):  # corner castings
                pieces.append((blk(x - 0.09, x + 0.09, y, y + 0.16, z - 0.09, z + 0.09), STEEL, 0.012))
    for y0, y1 in ((0.0, 0.16), (H - 0.12, H)):
        for sz in (-1, 1):
            z = sz * (W / 2 - 0.06)
            pieces.append((blk(-L / 2, L / 2, y0, y1, z - 0.06, z + 0.06), GUN, 0.012))
        for sx in (-1, 1):
            x = sx * (L / 2 - 0.06)
            pieces.append((blk(x - 0.06, x + 0.06, y0, y1, -W / 2, W / 2), GUN, 0.012))
    # doors (+X end): two leaves, four locking bars with handles
    pieces.append((blk(L / 2 - 0.1, L / 2 - 0.04, 0.16, H - 0.12, -W / 2 + 0.12, -0.01), paint, 0.01))
    pieces.append((blk(L / 2 - 0.1, L / 2 - 0.04, 0.16, H - 0.12, 0.01, W / 2 - 0.12), paint, 0.01))
    for z in (-0.85, -0.35, 0.35, 0.85):
        pieces.append((cyl((L / 2 + 0.0, 0.2, z), (L / 2 + 0.0, H - 0.15, z), 0.03, 0.03, 8), STEEL, None))
        pieces.append((blk(L / 2, L / 2 + 0.1, 1.05, 1.13, z - 0.03, z + 0.22), STEEL, 0.01))
    # stencil band
    pieces.append((blk(-L / 2 + 0.6, -L / 2 + 2.2, H - 0.75, H - 0.55, -W / 2 - 0.02, -W / 2 + 0.02), HAZ, 0.005))
    for m, mat, hw in pieces:
        m = m.translate(0, 0, 0)
        if dent:
            m = m.rotate("x", dent)
        m = yrot(m, yaw).translate(cx, cy, cz)
        sp.add(m, mat, hw, seg=1) if hw else sp.add(m, mat)

def container_stack(seed):
    rnd = random.Random(seed)
    sp = P(f"cstack{seed}", "Containers", "prop")
    cols = ["red", "blue", "olive"]
    rnd.shuffle(cols)
    container(sp, CONT[cols[0]], 0, 0, -1.3, 0)
    container(sp, CONT[cols[1]], 0.6, 0, 1.35, 4)
    container(sp, CONT[cols[2]], -0.3, 2.62, 0.1, -12)
    return sp

def container_tipped():
    sp = P("ctip", "Tipped container", "prop")
    container(sp, CONT["blue"], 0, 0, 0, 0)
    # second one crashed against it at an angle
    sp2 = P("tmp", "", "prop")
    container(sp2, CONT["red"], 0, 0, 0, 0)
    for m in sp2.pieces:
        sp.pieces.append(m.rotate("z", 28).rotate("y", 35).translate(-1.2, 1.25, 2.9))
    return sp

# ------------------------------------------------------------------------------------------------ blast walls
def t_wall(sp, x, z, yaw, broken=False, lean=0.0):
    """Concrete T-wall: 3 m wide, 4.6 m tall, with a foot and a hazard band."""
    ps = []
    H = 4.6 if not broken else 2.7
    ps.append((taper_blk(0, 0.35, 0, 3.0, 1.9, 3.0, 1.7, 0.7), CONC))
    ps.append((taper_blk(0, 0.7 + H / 2, 0, 3.0, 0.42, 2.96, 0.3, H), CONC))
    ps.append((blk(-1.5, 1.5, 1.2, 1.5, -0.23, 0.23), HAZ))
    for k in range(6):  # black chevrons on the band
        xx = -1.25 + k * 0.5
        ps.append((blk(xx - 0.08, xx + 0.08, 1.2, 1.5, -0.235, 0.235), RUB))
    ps.append((blk(-1.52, 1.52, 0.7, 0.78, -0.95, 0.95), CONCD))
    # lifting loops
    if not broken:
        for xx in (-0.8, 0.8):
            ps.append((cyl((xx, 0.7 + H, 0), (xx, 0.7 + H + 0.22, 0), 0.05, 0.05, 8), RUST))
    else:
        # jagged top + rebar
        for k, (xx, hh) in enumerate([(-1.1, 0.5), (-0.4, 0.9), (0.3, 0.35), (1.0, 0.7)]):
            ps.append((taper_blk(xx, 0.7 + H + hh / 2, 0, 0.7, 0.3, 0.25, 0.18, hh, ox=0.1 * (k % 2)), CONC))
        for k in range(7):
            xx = -1.3 + k * 0.42
            ps.append((cyl((xx, 0.7 + H - 0.1, 0), (xx + 0.15 * math.sin(k * 3), 0.7 + H + 0.8 + 0.3 * (k % 3), 0.1 * math.cos(k)), 0.025, 0.02, 6), RUST))
    for m, mat in ps:
        if lean: m = m.rotate("x", lean)
        m = yrot(m, yaw).translate(x, 0, z)
        if mat is RUST:
            sp.add(m, mat)
        else:
            sp.add(m, mat, 0.03, seg=1)

def wall_run(seed):
    sp = P(f"walls{seed}", "Blast walls", "prop")
    t_wall(sp, -3.05, 0, 0)
    t_wall(sp, 0, 0, 0, broken=(seed % 2 == 0))
    t_wall(sp, 3.05, 0, 0)
    t_wall(sp, 6.4, 0.9, -28, lean=-9)
    return sp

# ------------------------------------------------------------------------------------------------ bunker
def sandbag(sp, x, y, z, yaw):
    m = sph(1.0, (0, 0, 0), 12).scale(0.42, 0.16, 0.24)
    sp.add(yrot(m, yaw).translate(x, y + 0.15, z), SANDB, smooth=60)

def bunker():
    sp = P("bunker", "Bunker", "prop")
    # main body: sloped concrete, slit facing -Z
    sp.add(loft([(0.0, 0, 0, 9.0, 7.0), (2.6, 0, 0.2, 8.4, 6.4), (3.4, 0, 0.3, 7.6, 5.8)]), CONC, 0.06, seg=2)
    sp.add(taper_blk(0, 3.7, 0.3, 9.4, 7.4, 9.0, 7.0, 0.6), CONCD, 0.05, seg=2)   # roof slab overhang
    # firing slit: dark recess + visor lip
    sp.add(blk(-3.0, 3.0, 1.75, 2.35, -3.62, -3.3), GLASSD, 0.01)
    sp.add(taper_blk(0, 2.48, -3.65, 6.8, 0.5, 6.8, 0.8, 0.2), CONCD, 0.02)
    # side door with frame
    sp.add(blk(4.3, 4.45, 0.0, 2.3, -0.6, 0.9), GUN, 0.02)
    sp.add(blk(4.25, 4.55, 2.3, 2.5, -0.8, 1.1), CONCD, 0.02)
    sp.add(blk(4.45, 4.52, 1.0, 1.1, 0.6, 0.8), STEEL, 0.005)
    # roof gear: vent, antenna, warning lamp
    sp.add(blk(1.8, 3.0, 4.0, 4.7, 1.2, 2.4), GUN, 0.03)
    for k in range(4):
        sp.add(blk(1.9, 2.9, 4.15 + k * 0.13, 4.2 + k * 0.13, 1.15, 1.2), RUB, 0.005)
    sp.add(cyl((-3.0, 4.0, 2.2), (-3.0, 8.5, 2.2), 0.08, 0.04, 8), STEEL)
    sp.add(sph(0.16, (-3.0, 8.55, 2.2), 10), GLOW_R)
    sp.add(cyl((2.6, 4.0, -2.4), (2.6, 4.35, -2.4), 0.22, 0.22, 12), GUN)
    sp.add(sph(0.2, (2.6, 4.42, -2.4), 10), GLOW_Y)
    # hazard stripes on the corners
    for sx in (-1, 1):
        sp.add(blk(sx * 4.5 - 0.06, sx * 4.5 + 0.06, 0.2, 0.6, -3.5, 3.5), HAZ, 0.01)
    # sandbag wall in front
    for row in range(3):
        n = 11 - row
        for i in range(n):
            x = -4.2 + (i + 0.5 * row) * 0.8
            sandbag(sp, x, row * 0.3, -5.0 - 0.05 * row, 3 * math.sin(i * 7))
    return sp

# ------------------------------------------------------------------------------------------------ fallen mech
def wreck():
    """A giant dead mech lying on its side: torso hull, one leg, one arm with a cannon, armour plates strewn about."""
    sp = P("wreck", "Fallen mech", "prop")
    tilt = lambda m: m.rotate("z", 72).rotate("y", 15).translate(0, 2.2, 0)
    # torso hull (hexa with chamfered front)
    hull = hexa([(-2.6, -2.0, -2.2), (2.6, -2.0, -2.2), (2.8, -2.0, 2.4), (-2.8, -2.0, 2.4),
                 (-2.2, 2.2, -1.6), (2.2, 2.2, -1.6), (2.6, 2.4, 2.2), (-2.6, 2.4, 2.2)])
    sp.add(tilt(hull), OLDP, 0.06, seg=2)
    sp.add(tilt(blk(-2.0, 2.0, -1.2, 1.6, -2.45, -2.2)), RUST, 0.04)
    sp.add(tilt(blk(-1.4, 1.4, 0.2, 1.3, -2.55, -2.35)), GLASSD, 0.02)      # smashed canopy
    sp.add(tilt(blk(-2.9, 2.9, -2.3, -1.9, -2.3, 2.5)), GUN, 0.04)          # belly plate
    sp.add(tilt(blk(-1.2, 1.2, 1.4, 2.8, 2.2, 3.4)), RUST, 0.04)            # backpack
    for k in range(5):
        sp.add(tilt(blk(-1.0 + k * 0.5, -0.8 + k * 0.5, 1.6, 2.6, 3.4, 3.55)), RUB, 0.01)
    sp.add(tilt(blk(-2.75, 2.75, 0.6, 0.85, -2.0, 2.3)), HAZ, 0.01)         # faded stripe
    # scorch over the hull
    sp.add(tilt(blk(0.4, 2.2, 1.2, 2.45, -0.8, 1.6)), SCORCH, 0.02)
    # leg lying out to +X
    sp.add(limb((3.0, 0.9, 0.6), (7.0, 1.1, 1.8), [(0, 1.5, 1.6), (0.5, 1.7, 1.8), (1, 1.2, 1.3)]), OLDP, 0.05, seg=2)
    sp.add(limb((7.2, 1.0, 1.9), (10.6, 0.8, 0.4), [(0, 1.1, 1.2), (0.6, 1.0, 1.1), (1, 0.8, 0.9)]), GUN, 0.04)
    sp.add(sph(0.85, (7.1, 1.05, 1.85), 16), STEEL)
    sp.add(taper_blk(11.2, 0.45, 0.2, 2.2, 3.0, 1.8, 2.4, 0.9), GUN, 0.04, seg=2)   # foot
    # arm and cannon reaching forward (-Z)
    sp.add(limb((-1.6, 1.6, -2.4), (-2.6, 0.9, -6.0), [(0, 1.3, 1.2), (1, 1.0, 1.0)]), OLDP, 0.05, seg=2)
    sp.add(cyl((-2.7, 0.9, -6.2), (-3.0, 0.7, -11.0), 0.38, 0.30, 16), GUN)
    sp.add(cyl((-3.0, 0.7, -11.0), (-3.05, 0.68, -11.5), 0.42, 0.42, 16), STEEL)
    sp.add(blk(-3.4, -2.0, 0.5, 1.5, -7.4, -6.0), RUST, 0.03)
    # strewn armour plates, half buried
    rnd = random.Random(3)
    for k in range(6):
        a = rnd.uniform(0, 6.28); r = rnd.uniform(4.5, 8.0)
        p = blk(-0.8, 0.8, -0.1, 0.1, -0.6, 0.6).rotate("x", rnd.uniform(-25, 25)).rotate("y", rnd.uniform(0, 180))
        sp.add(p.translate(r * math.cos(a), 0.05, r * math.sin(a)), [OLDP, RUST, GUN][k % 3], 0.02)
    # the head, knocked off and lying in front
    sp.add(taper_blk(-4.6, 0.75, 2.8, 2.0, 1.8, 1.5, 1.4, 1.5).rotate("z", 18).translate(0, 0, 0), OLDP, 0.05, seg=2)
    sp.add(blk(-5.3, -3.9, 0.9, 1.25, 1.85, 1.95).rotate("z", 18), GLOW_R, 0.01)
    # impact crater: dark scorched rim around the hull
    sp.add(cyl((0, -0.02, 0.4), (0, 0.04, 0.4), 6.5, 6.5, 24), SCORCH)
    for k in range(14):
        a = k / 14 * 6.283
        sp.add(taper_blk(6.6 * math.cos(a), 0.25, 0.4 + 6.6 * math.sin(a), 1.8, 1.2, 1.0, 0.7, 0.5).rotate("y", 0), BM.SAND2, 0.04)
    # cables spilling out
    sp.add(tube_path([(1.8, 3.0, 1.0), (2.6, 2.0, 2.2), (3.4, 0.3, 3.2), (4.6, 0.1, 3.4)], 0.07, 8), RUB)
    sp.add(tube_path([(1.4, 3.2, 0.2), (2.2, 1.4, -0.6), (3.0, 0.1, -1.6)], 0.05, 8), RUB)
    return sp

# ------------------------------------------------------------------------------------------------ pylon
def pylon():
    sp = P("pylon", "Pylon", "prop")
    H = 19.0
    base = [(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)]
    top = [(-0.6, -0.6), (0.6, -0.6), (0.6, 0.6), (-0.6, 0.6)]
    lerp = lambda a, b, t: (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
    for i in range(4):
        b, t_ = base[i], top[i]
        sp.add(limb((b[0], 0, b[1]), (t_[0], H, t_[1]), [(0, 0.22, 0.22), (1, 0.16, 0.16)]), RUST, 0.02)
    levels = [0.0, 0.2, 0.38, 0.54, 0.68, 0.8, 0.9, 1.0]
    for k in range(len(levels) - 1):
        t0, t1 = levels[k], levels[k + 1]
        for i in range(4):
            j = (i + 1) % 4
            a0 = lerp(base[i], top[i], t0); a1 = lerp(base[j], top[j], t1)
            sp.add(limb((a0[0], t0 * H, a0[1]), (a1[0], t1 * H, a1[1]), [(0, 0.09, 0.09), (1, 0.09, 0.09)]), RUST, 0.01)
            b0 = lerp(base[i], top[i], t1)
            c1 = lerp(base[j], top[j], t1)
            sp.add(limb((b0[0], t1 * H, b0[1]), (c1[0], t1 * H, c1[1]), [(0, 0.1, 0.1), (1, 0.1, 0.1)]), RUST, 0.01)
    # cross arms with insulators and lamps
    for y, w in ((H - 0.3, 5.0), (H - 3.2, 3.8)):
        sp.add(blk(-w, w, y - 0.15, y + 0.15, -0.15, 0.15), RUST, 0.02)
        for s in (-1, 1):
            for d in (0, 1):
                x = s * (w - 0.4 - d * 1.3)
                sp.add(cyl((x, y - 0.15, 0), (x, y - 0.9, 0), 0.09, 0.09, 8), GUN)
                for q in range(3):
                    sp.add(cyl((x, y - 0.3 - q * 0.2, 0), (x, y - 0.38 - q * 0.2, 0), 0.17, 0.17, 10), STEEL)
    sp.add(sph(0.3, (0, H + 0.3, 0), 10), GLOW_R)
    for s in (-1, 1):
        sp.add(sph(0.18, (s * 5.0, H - 0.1, 0), 8), GLOW_R)
    sp.add(blk(-2.6, 2.6, 0, 0.5, -2.6, 2.6), CONC, 0.05)
    return sp

# ------------------------------------------------------------------------------------------------ rock ridge
def ridge(seed, L=22.0, H=7.0):
    """Layered sandstone ridge in the same style as the horizon mesas, with fallen blocks at its foot."""
    sp = P(f"ridge{seed}", "Rock ridge", "prop")
    rnd = random.Random(seed)
    for slab in BM.strata_mesa(seed, L, 7.5, H, 4):
        sp.add(slab, slab.materials[0], 0.08, angle=35)
    # a second, lower shoulder so the outline is not a single blob
    for slab in BM.strata_mesa(seed + 50, L * 0.45, 6.0, H * 0.55, 3):
        sp.add(slab.translate(L * 0.32, 0, 2.2), slab.materials[0], 0.08, angle=35)
    for i in range(6):
        w = rnd.uniform(1.2, 2.4)
        b = taper_blk(0, w * 0.35, 0, w, w * 0.8, w * 0.8, w * 0.6, w * 0.7).rotate("y", rnd.uniform(0, 90)).rotate("z", rnd.uniform(-12, 12))
        sp.add(b.translate(rnd.uniform(-L / 2, L / 2), 0, rnd.choice((-1, 1)) * rnd.uniform(4.4, 5.6)), rnd.choice([BM.ROCKR, BM.ROCKT, BM.ROCKD]), 0.05)
    return sp

# ------------------------------------------------------------------------------------------------ pickups
def pickup(kind):
    glow = {"repair": GLOW_G, "coolant": GLOW_B, "shield": GLOW_C}[kind]
    sp = P(f"pickup_{kind}", kind, "prop")
    # armoured case, 1.3 x 0.9 x 0.9, standing on its own origin
    sp.add(taper_blk(0, 0.45, 0, 1.3, 0.9, 1.22, 0.82, 0.9), GUN, 0.035, seg=2)
    sp.add(blk(-0.68, 0.68, 0.1, 0.2, -0.48, 0.48), STEEL, 0.02)             # clamp band
    sp.add(blk(-0.68, 0.68, 0.74, 0.84, -0.48, 0.48), STEEL, 0.02)
    for sx in (-1, 1):
        for sz in (-1, 1):
            sp.add(blk(sx * 0.66 - 0.1, sx * 0.66 + 0.1, 0.0, 0.92, sz * 0.46 - 0.1, sz * 0.46 + 0.1), HAZ, 0.02)
    sp.add(blk(-0.25, 0.25, 0.92, 1.02, -0.06, 0.06), STEEL, 0.01)            # handle
    for sz in (-1, 1):  # symbol on both faces
        z = sz * 0.455
        if kind == "repair":
            sp.add(blk(-0.08, 0.08, 0.25, 0.65, z - 0.02, z + 0.02), glow, 0.005)
            sp.add(blk(-0.22, 0.22, 0.38, 0.52, z - 0.02, z + 0.02), glow, 0.005)
        elif kind == "coolant":
            for k in range(3):
                a = k * 60
                b = blk(-0.22, 0.22, -0.035, 0.035, -0.02, 0.02).rotate("z", a).translate(0, 0.45, z)
                sp.add(b, glow, 0.004)
        else:
            for k in range(6):
                a = math.radians(k * 60 + 30)
                b = blk(-0.1, 0.1, -0.025, 0.025, -0.02, 0.02).rotate("z", k * 60 + 120).translate(0.18 * math.cos(a), 0.45 + 0.18 * math.sin(a), z)
                sp.add(b, glow, 0.004)
    sp.add(blk(-0.6, 0.6, 0.92, 0.95, -0.06, 0.06).translate(0, 0, 0.3), glow, 0.004)
    return sp

def pickup_pad():
    sp = P("pickup_pad", "Pickup pad", "prop")
    sp.add(cyl((0, 0, 0), (0, 0.18, 0), 2.0, 1.9, 6), CONCD)
    sp.add(prims.torus(1.65, 0.05, 6, 6).translate(0, 0.2, 0), GLOW_Y)
    for k in range(6):
        a = math.radians(k * 60)
        sp.add(blk(-0.08, 0.08, 0.17, 0.24, -0.35, 0.35).rotate("y", -k * 60).translate(1.85 * math.cos(a), 0, 1.85 * math.sin(a)), HAZ, 0.01)
    return sp

# ------------------------------------------------------------------------------------------------ catalogue
def props():
    return {
        "cstack_a": (container_stack(1), [(-0.2, -1.3, 3.4), (0.4, 1.35, 3.4), (-2.6, 0, 1.6), (2.8, 0, 1.6)], 5.2),
        "cstack_b": (container_stack(4), [(-0.2, -1.3, 3.4), (0.4, 1.35, 3.4), (-2.6, 0, 1.6), (2.8, 0, 1.6)], 5.2),
        "ctip": (container_tipped(), [(-1.4, 0, 3.2), (1.6, 0, 3.2), (-1.2, 2.9, 2.4)], 4.2),
        "walls_a": (wall_run(1), [(-3.05, 0, 1.6), (0, 0, 1.6), (3.05, 0, 1.6), (6.4, 0.9, 1.6)], 5.3),
        "walls_b": (wall_run(2), [(-3.05, 0, 1.6), (0, 0, 1.6), (3.05, 0, 1.6), (6.4, 0.9, 1.6)], 5.3),
        "bunker": (bunker(), [(-2.4, 0, 3.6), (2.4, 0, 3.6), (0, -4.8, 2.6)], 4.2),
        "wreck": (wreck(), [(0, 0, 3.4), (5.0, 1.2, 1.4), (9.0, 1.0, 1.4), (-2.6, -6.5, 1.0)], 4.6),
        "pylon": (pylon(), [(0, 0, 2.4)], 19.0),
        "ridge_a": (ridge(5), [(-8.5, 0, 3.4), (-3, 0, 3.8), (3, 0, 3.8), (8.5, 0, 3.4)], 7.0),
        "ridge_b": (ridge(9, 26, 8.5), [(-10, 0, 3.6), (-4, 0, 4.0), (2.5, 0, 4.0), (9.5, 0, 3.6)], 8.5),
    }

PICKUPS = ["repair", "coolant", "shield"]

def rot_xz(x, z, yaw_deg):
    a = math.radians(yaw_deg)
    return x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)

def layout_v2():
    """Old layout with the clutter cleared from the arena, plus cover, colliders and pickup spots."""
    v1 = f"{OUT}/desert_layout_v1.json"
    if not os.path.exists(v1) and os.path.exists(f"{OUT}/desert_layout.json"):
        import shutil; shutil.copy(f"{OUT}/desert_layout.json", v1)
    old = json.load(open(v1)) if os.path.exists(v1) else None
    if old is None:
        meshes, H = BM.build_meshes()
        inst, spawns = BM.layout(H)
    else:
        inst, spawns = old["instances"], old["spawns"]
    # v1 never had colliders; rebuild from the original instances only (no previously added v2 props)
    v2_types = set(props().keys())
    inst = [i for i in inst if i["t"] not in v2_types]
    spawn_xz = [(s["x"], s["z"]) for s in spawns]
    def near_spawn(x, z, d=9.0): return any(math.hypot(x - a, z - b) < d for a, b in spawn_xz)
    def hy(x, z): return float(BM.height(x, z))
    # thin out small clutter inside the arena so the cover reads clearly
    inst = [i for i in inst if not (i["t"].startswith(("rock_", "cactus_")) and i["t"] != "rock_big" and math.hypot(i["x"], i["z"]) < 60 and random.Random(int(i["x"] * 100)).random() < 0.5)]
    P_ = props()
    placed = []
    def add(t, x, z, yaw):
        placed.append(dict(t=t, x=round(x, 2), z=round(z, 2), y=round(hy(x, z) - 0.05, 2), yaw=round(yaw, 1), s=1.0))
    # inner ring between spawn pads: container stacks and wall runs alternate
    for i in range(8):
        a = 2 * math.pi * i / 8 + 0.2 + math.pi / 8
        r = 26 if i % 2 == 0 else 30
        x, z = r * math.cos(a), r * math.sin(a)
        t = ["cstack_a", "walls_a", "cstack_b", "walls_b"][i % 4]
        add(t, x, z, -math.degrees(a) + 90)
    # mid ring: wreck, tipped container, bunkers
    add("wreck", 14.2, -9.4, 120)
    add("ctip", -12.0, 13.4, -40)
    add("bunker", 50, -8, 100)
    add("bunker", -46, 22, -70)
    add("bunker", 6, 52, 180)
    # outer ridges and pylons for long sightline cover
    add("ridge_a", 62, 34, 60)
    add("ridge_b", -64, -30, -25)
    add("ridge_a", 10, -66, 5)
    add("ridge_b", -20, 68, 170)
    for k, (x, z) in enumerate([(44, -44), (-40, 46), (70, 0), (-72, 6)]):
        add("pylon", x, z, 45 * k)
    # ---- v3: a bigger battlefield. Four outer combat zones in the dunes, linked by cover lanes ----
    # north container yard
    for (x, z, yaw, t) in [(-10, 96, 0, "cstack_a"), (8, 102, 90, "cstack_b"), (22, 92, 20, "ctip"), (-24, 106, 70, "walls_a"), (2, 84, 0, "walls_b")]:
        add(t, x, z, yaw)
    # east trench line
    for (x, z, yaw, t) in [(98, -24, 90, "walls_a"), (98, -12, 90, "walls_b"), (104, 2, 80, "walls_a"), (110, -36, 120, "bunker"), (86, 14, 30, "cstack_a")]:
        add(t, x, z, yaw)
    # south wreck field
    for (x, z, yaw, t) in [(-6, -100, 40, "wreck"), (20, -110, 200, "wreck"), (-26, -92, 10, "ctip"), (6, -86, 160, "walls_b"), (36, -96, 60, "pylon")]:
        add(t, x, z, yaw)
    # west bunker line
    for (x, z, yaw, t) in [(-104, 8, -90, "bunker"), (-96, 26, -60, "walls_a"), (-92, -12, -110, "walls_b"), (-112, -28, 0, "cstack_b"), (-88, 44, 30, "ridge_a")]:
        add(t, x, z, yaw)
    # lanes between zones: long ridges and wall pieces at the diagonals
    for (x, z, yaw, t) in [(72, 72, 45, "ridge_b"), (-74, 74, -45, "ridge_a"), (74, -74, 135, "ridge_a"), (-72, -76, -135, "ridge_b"),
                           (56, 56, 45, "walls_a"), (-56, 58, -45, "walls_b"), (58, -58, 135, "walls_b"), (-58, -56, -135, "walls_a")]:
        add(t, x, z, yaw)
    # drop clutter that would sit inside a new prop
    def inside(i):
        for p in placed:
            if math.hypot(i["x"] - p["x"], i["z"] - p["z"]) < 9 and i["t"].startswith(("rock_", "cactus_")): return True
        return False
    inst = [i for i in inst if not inside(i)]
    # nothing on a spawn pad or a pickup pad
    pk_xz = [(11, 17), (-11, -17), (18, 3), (-3, -20), (44, 26), (-40, -28), (0, 112), (118, -10), (6, -118), (-120, 6), (80, 80), (-82, -80)]
    inst = [i for i in inst if not (i["t"].startswith(("rock_", "cactus_")) and (near_spawn(i["x"], i["z"], 5.5) or any(math.hypot(i["x"] - a, i["z"] - b) < 4 for a, b in pk_xz)))]
    assert not any(near_spawn(p["x"], p["z"], 7.5) for p in placed if p["t"] != "pylon"), "cover on a spawn pad"
    # far spawn pads for PvP, on a ring at 132 m between the outer zones
    far = []
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.26
        x, z = 132 * math.cos(a), 132 * math.sin(a)
        def blocked(x, z):
            return any(math.hypot(x - p["x"], z - p["z"]) < 12 for p in placed) or \
                any(i["t"].startswith(("mesa", "rock_big")) and math.hypot(x - i["x"], z - i["z"]) < (34 if i["t"].startswith("mesa") else 8) * i.get("s", 1) for i in inst)
        tries = 0
        while blocked(x, z) and tries < 8:
            a += 0.07; tries += 1; x, z = 132 * math.cos(a), 132 * math.sin(a)
        far.append(dict(x=round(x, 2), z=round(z, 2), yawToCentre=round(math.degrees(math.atan2(-x, -z)), 1), far=True))
        inst.append(dict(t="spawn_pad", x=round(x, 2), z=round(z, 2), y=round(hy(x, z) + 0.02, 2), yaw=0, s=1.0))
    spawns = spawns + far
    inst += placed
    # colliders (glTF space): x, z, radius, top height above ground
    cols = []
    for p in placed:
        _, circles, top = P_[p["t"]]
        for (lx, lz, r) in circles:
            wx, wz = rot_xz(lx, lz, p["yaw"])
            cols.append([round(p["x"] + wx, 2), round(p["z"] + wz, 2), r, round(p["y"] + top, 2)])
    for i in inst:
        t, s = i["t"], i.get("s", 1.0)
        if t == "rock_big": cols.append([i["x"], i["z"], round(2.8 * s, 2), round(i["y"] + 2.6 * s, 2)])
        elif t.startswith("rock_") and s > 1.5: cols.append([i["x"], i["z"], round(0.9 * s, 2), round(i["y"] + 0.7 * s, 2)])
        elif t == "ruins":
            for (lx, lz) in [(-3, 0), (3, 0), (0, -5)]:
                wx, wz = rot_xz(lx, lz, i["yaw"]); cols.append([round(i["x"] + wx * s, 2), round(i["z"] + wz * s, 2), 1.0 * s, round(i["y"] + 4.5 * s, 2)])
        elif t == "outpost":
            for (lx, lz, r) in [(-14, -2.5, 3.0), (-14, 2.5, 3.0), (-20, -2.5, 3.0), (-20, 2.5, 3.0), (-24, -7, 2.3), (-29, -6, 1.7)]:
                cols.append([lx, lz, r, 7.0])
        elif t.startswith("mesa"):
            r = {"mesa_a": 28, "mesa_b": 18, "mesa_c": 40}[t] * s
            cols.append([i["x"], i["z"], round(r, 1), 40.0])
    # pickups: centre pad gets a shield, the rest alternate
    spots = [(0, 0, "shield"), (11, 17, "repair"), (-11, -17, "repair"), (18, 3, "coolant"), (-3, -20, "coolant"), (44, 26, "shield"), (-40, -28, "repair"),
             (0, 112, "repair"), (118, -10, "coolant"), (6, -118, "shield"), (-120, 6, "repair"), (80, 80, "coolant"), (-82, -80, "coolant")]
    pk = []
    for (x, z, k) in spots:
        y = 0.42 if (x, z) == (0, 0) else hy(x, z)
        if (x, z) != (0, 0):
            inst.append(dict(t="pickup_pad", x=x, z=z, y=round(y, 2), yaw=0, s=1.0))
        pk.append(dict(x=x, z=z, y=round(y + (0 if (x, z) == (0, 0) else 0.2), 2), kind=k))
    return dict(instances=inst, spawns=spawns, colliders=cols, pickups=pk), placed

def colorize_c(m):
    c = m.copy(); cols = [(0.7, 0.7, 0.7, 1.0)] * len(c.verts)
    for fi, f in enumerate(c.faces):
        mat = c.materials[c.mats[fi]]; col = mat.color[:3]
        if any(e > 0 for e in mat.emissive): col = tuple(min(1, x * 1.2 + 0.15) for x in mat.emissive)
        for vi in f: cols[vi] = (*col, 1.0)
    c.colors = cols; c.shading = "custom"; return c

def export(sp, name, ao_dist=2.0):
    m = sp.mesh(ao=False)
    try:
        from production3d import bake
        m2 = bake.bake_ao(m, samples=10, max_dist=ao_dist, strength=0.55, floor=0.45)
        m2.cnormals = m.cnormals; m2.shading = "custom"; m = m2
    except Exception as e:
        print("ao failed", name, e)
    sc = Scene(name); sc.add(m, name); sc.export(f"{OUT}/{name}.glb")
    return m

if __name__ == "__main__":
    import time
    only = sys.argv[1:]
    built = {}
    for name, (sp, circles, top) in props().items():
        if only and name not in only: continue
        t = time.time()
        m = export(sp, name, 2.5 if name not in ("pylon",) else 1.0)
        built[name] = m
        print(name, m.tri_count, round(time.time() - t, 1), "s")
    for k in PICKUPS:
        if only and f"pickup_{k}" not in only: continue
        built[f"pickup_{k}"] = export(pickup(k), f"pickup_{k}", 0.4)
        print("pickup", k, built[f"pickup_{k}"].tri_count)
    if not only or "pickup_pad" in only:
        built["pickup_pad"] = export(pickup_pad(), "pickup_pad", 0.6)
    if not only:
        data, placed = layout_v2()
        json.dump(data, open(f"{OUT}/desert_layout.json", "w"))
        print("layout:", len(data["instances"]), "instances,", len(data["colliders"]), "colliders,", len(data["pickups"]), "pickups")
    import pickle
    pickle.dump({k: v for k, v in built.items()}, open("/tmp/map_v2_meshes.pkl", "wb"))
