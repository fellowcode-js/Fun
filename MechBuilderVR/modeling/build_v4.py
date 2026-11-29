"""Round 4 models: four new stock weapons, the Weapon Forge modules and the cockpit interior.
glTF space (front = -Z), metres. Every mesh gets the baked detail texture (texkit.tintable)."""
import sys, os, json, math
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *
from v3_gear import tube_rack
import texkit

PARTS = "/home/claude/mechvr/out/parts_tex"
FORGE = "/home/claude/mechvr/out/forge"
FX = "/home/claude/mechvr/out/fx"
os.makedirs(FORGE, exist_ok=True)
VIOLET = M("glow_violet", (0.75, 0.5, 1.0), 0.0, 0.3, emis=(0.7, 0.45, 1.0))

BRASS = M("brass", (0.80, 0.62, 0.26), 0.9, 0.35)

def recv(sp, z0, z1, w, h, mat=PRIMARY, y=0.0):
    """Sculpted receiver: chamfered side profile, two-tone armour plates, top rail with teeth, ejection port and bolt,
    magwell, grip, buffer tube, screws and vents. z0 = back, z1 = front (more negative)."""
    L = z0 - z1
    prof = [(z0, y - h * 0.40), (z0, y + h * 0.30), (z0 - 0.07, y + h * 0.5), (z1 + 0.10, y + h * 0.5), (z1, y + h * 0.28),
            (z1, y - h * 0.22), (z1 + 0.12, y - h * 0.5), (z0 - 0.06, y - h * 0.5)]
    sp.add(prism(prof, -w / 2, w / 2), mat, 0.014, seg=2)
    # side armour plates, slightly proud, with a lightening cut-out
    inset = [(z0 - 0.08, y - h * 0.30), (z0 - 0.08, y + h * 0.24), (z1 + 0.22, y + h * 0.24), (z1 + 0.12, y + h * 0.02), (z1 + 0.22, y - h * 0.30)]
    for sx in (-1, 1):
        x0, x1 = (w / 2 - 0.002, w / 2 + 0.018) if sx > 0 else (-w / 2 - 0.018, -w / 2 + 0.002)
        sp.add(prism(inset, x0, x1), SECONDARY if mat is PRIMARY else PRIMARY, 0.006)
        cut = [(z0 - 0.16, y - h * 0.12), (z0 - 0.16, y + h * 0.08), (z0 - 0.16 - L * 0.22, y + h * 0.08), (z0 - 0.16 - L * 0.22, y - h * 0.12)]
        xc0, xc1 = (w / 2 + 0.016, w / 2 + 0.021) if sx > 0 else (-w / 2 - 0.021, -w / 2 - 0.016)
        sp.add(prism(cut, xc0, xc1), BLACK, None)
        sp.add(box((0.006, 0.022, L * 0.5), (sx * (w / 2 + 0.02), y - h * 0.36, (z0 + z1) / 2), 0.0), ACCENT, None)   # stripe
        for (zz, yy) in ((z0 - 0.11, y + h * 0.18), (z0 - 0.11, y - h * 0.22), (z1 + 0.26, y + h * 0.18), (z1 + 0.26, y - h * 0.22)):
            sp.add(cylx((sx * (w / 2 + 0.016), yy, zz), (sx * (w / 2 + 0.024), yy, zz), 0.012, 0.012, 8), IRON)       # screws
        for k in range(4):                                                                                             # vents near the front
            zz = z1 + 0.30 + k * 0.045
            sp.add(box((0.01, h * 0.22, 0.018), (sx * (w / 2 + 0.021), y + h * 0.05, zz), 0.0), BLACK, None)
    # top rail with teeth
    rl = L * 0.62; rz = z0 - 0.06 - rl / 2
    sp.add(box((0.07, 0.022, rl), (0, y + h * 0.5 + 0.011, rz), 0.0), DARK, 0.004)
    n = int(rl / 0.045)
    for k in range(n):
        sp.add(box((0.085, 0.014, 0.022), (0, y + h * 0.5 + 0.028, rz - rl / 2 + 0.03 + k * 0.045), 0.0), IRON, None)
    # ejection port and bolt handle on the right
    sp.add(box((0.006, h * 0.22, L * 0.16), (w / 2 + 0.021, y + h * 0.2, z0 - L * 0.42), 0.0), BLACK, None)
    sp.add(cylx((w / 2 + 0.02, y + h * 0.2, z0 - L * 0.36), (w / 2 + 0.09, y + h * 0.2, z0 - L * 0.36), 0.018, 0.018, 8), IRON)
    sp.add(sph(0.026, (w / 2 + 0.095, y + h * 0.2, z0 - L * 0.36), 10), DARK)
    # magwell, trigger guard, grip
    sp.add(taper_blk(0, y - h * 0.5 - 0.035, -0.28, w * 0.58, 0.2, w * 0.62, 0.22, 0.07), DARK, 0.008)
    sp.add(box((w * 0.66, 0.012, 0.025), (0, y - h * 0.5 - 0.075, -0.39), 0.0), ACCENT, None)
    grip = [(0.03, y - h * 0.5), (-0.07, y - h * 0.5), (-0.03, y - h * 0.5 - 0.2), (0.07, y - h * 0.5 - 0.2)]
    sp.add(prism(grip, -0.042, 0.042), DARK, 0.008)
    for k in range(4): sp.add(box((0.088, 0.008, 0.07), (0, y - h * 0.5 - 0.05 - k * 0.04, 0.0 + k * 0.01), 0.0), BLACK, None)
    sp.add(limb((0, y - h * 0.5, -0.1), (0, y - h * 0.5 - 0.06, -0.02), [(0, 0.02, 0.012), (1, 0.02, 0.012)]), DARK, None)
    # buffer tube and end cap behind the receiver
    sp.add(cylx((0, y + h * 0.05, z0), (0, y + h * 0.05, z0 + 0.12), 0.045, 0.045, 14), DARK)
    sp.add(cylx((0, y + h * 0.05, z0 + 0.12), (0, y + h * 0.05, z0 + 0.15), 0.055, 0.05, 14), IRON)
    # status lamp
    sp.add(box((0.05, 0.008, 0.016), (-w * 0.22, y + h * 0.5 + 0.004, z0 - 0.05), 0.0), GLOWC, None)

# ------------------------------------------------------------------------------------------------ new stock weapons
def new_weapons():
    out = []
    sp = P("wpn_flak", "Flak Cannon", "weapon", stats=dict(mass=4.0, damage=34, rate=1.4, heat=8, power=-14, range=200),
           desc="Proximity-fused shells that burst next to a target. Great against dodgers and jump jets.",
           meta={"fire": "flak", "muzzle": [0, 0.05, -1.95]})
    recv(sp, 0.12, -0.80, 0.40, 0.40, PRIMARY)
    sp.add(cylx((0, 0.05, -0.80), (0, 0.05, -1.80), 0.075, 0.07, 20), DARK)
    sp.add(cylx((0, 0.05, -0.85), (0, 0.05, -1.55), 0.13, 0.12, 12), SECONDARY, 0.01)   # perforated jacket
    for z in np.linspace(-0.92, -1.48, 6):
        for a in range(6):
            r = math.radians(a * 60 + 30)
            sp.add(box((0.03, 0.03, 0.06), (0.125 * math.cos(r), 0.05 + 0.125 * math.sin(r), z), 0.0), BLACK)
    sp.add(cylx((0, 0.05, -1.80), (0, 0.05, -1.95), 0.11, 0.11, 8), IRON, 0.008)
    sp.add(cylx((0.22, -0.10, -0.25), (0.40, -0.10, -0.25), 0.2, 0.2, 28), DARK)          # side drum
    sp.add(cylx((0.40, -0.10, -0.25), (0.42, -0.10, -0.25), 0.12, 0.12, 20), IRON)
    lamp(sp, (0, 0.24, -0.5), (0.1, 0.02, 0.22), GLOWH)
    out.append(sp)

    sp = P("wpn_lance", "Charge Lance", "weapon", stats=dict(mass=5.2, damage=150, rate=0.6, heat=30, power=-48, range=300, charge=1.2),
           desc="Hold the trigger to charge, let go to fire a piercing beam. Full charge hits like a truck.",
           meta={"fire": "lance", "muzzle": [0, 0.02, -2.15]})
    recv(sp, 0.12, -0.9, 0.34, 0.36, SECONDARY)
    sp.add(taper_blk(0, 0.24, -0.35, 0.2, 0.5, 0.16, 0.42, 0.12), PRIMARY, 0.012)
    for sx in (-1, 1):
        sp.add(prism([(-0.9, -0.08), (-2.05, -0.03), (-2.15, 0.02), (-2.05, 0.07), (-0.9, 0.12)], sx * 0.07 - 0.03, sx * 0.07 + 0.03), IRON, 0.008)
    for k, z in enumerate(np.linspace(-1.0, -1.9, 5)):
        sp.add(prims.torus(0.15 - k * 0.012, 0.022, 28, 8).rotate("x", 90).translate(0, 0.02, z), PRIMARY if k % 2 == 0 else DARK)
        sp.add(prims.torus(0.12 - k * 0.012, 0.01, 28, 6).rotate("x", 90).translate(0, 0.02, z - 0.03), VIOLET)
    sp.add(cylx((0, 0.02, -0.92), (0, 0.02, -2.0), 0.03, 0.03, 12), VIOLET)
    out.append(sp)

    sp = P("sh_swarm", "Swarm Pod", "shoulder", stats=dict(mass=3.0, armor=40, power=-10, damage=12, rate=0.35, heat=14, range=200, pellets=6),
           desc="Six small homing rockets per salvo. Locks on with your gaze like missiles.",
           meta={"fire": "swarm", "muzzle": [0, 0.40, -0.62], "mountsWeapon": True})
    sp.add(taper_blk(0, 0.12, -0.02, 0.5, 0.74, 0.46, 0.7, 0.24), DARK, 0.016, seg=2)                 # mount
    shell = prism([(0.36, 0.22), (0.36, 0.6), (0.2, 0.68), (-0.46, 0.66), (-0.56, 0.56), (-0.56, 0.22)], -0.3, 0.3)
    sp.add(shell, PRIMARY, 0.02, seg=2)
    sp.add(prism([(-0.5, 0.26), (-0.5, 0.56), (-0.585, 0.56), (-0.585, 0.26)], -0.25, 0.25), BLACK, None)  # launch recess
    tube_rack(sp, 0, 0.41, -0.3, -0.575, 4, 3, 0.042, 0.1)
    for sx in (-1, 1):
        sp.add(prism([(0.3, 0.24), (0.3, 0.58), (-0.4, 0.58), (-0.5, 0.4), (-0.4, 0.24)], (0.3 if sx > 0 else -0.322), (0.322 if sx > 0 else -0.3)), SECONDARY, 0.006)
        for k in range(4): sp.add(box((0.008, 0.12, 0.03), (sx * 0.326, 0.42, 0.18 - k * 0.06), 0.0), BLACK, None)   # heat vents
        sp.add(cylx((sx * 0.335, 0.62, 0.2), (sx * 0.335, 0.62, -0.38), 0.018, 0.018, 8), IRON)                       # grab rail
    sp.add(taper_blk(0.12, 0.71, -0.2, 0.12, 0.16, 0.1, 0.12, 0.06), DARK, 0.006)                     # seeker
    sp.add(box((0.07, 0.03, 0.006), (0.12, 0.71, -0.282), 0.0), GLOWR, None)
    sp.add(box((0.5, 0.02, 0.012), (0, 0.6, -0.555), 0.0), ACCENT, None)
    sp.add(box((0.012, 0.3, 0.02), (-0.3, 0.42, -0.56), 0.0), HAZ if "HAZ" in globals() else ACCENT, None)
    out.append(sp)

    sp = P("back_mines", "Mine Layer", "back", stats=dict(mass=3.4, power=-6, damage=80, rate=0.5, heat=6, range=40, armor=20),
           desc="Lobs proximity mines behind cover. They arm after a second and last 45 s.",
           meta={"fire": "mine", "muzzleL": [-0.3, 0.6, -0.2], "muzzleR": [0.3, 0.6, -0.2]})
    sp.add(loft([(0.02, 0, 0.26, 0.86, 0.58), (0.32, 0, 0.26, 0.9, 0.6), (0.5, 0, 0.24, 0.72, 0.46)]), SECONDARY, 0.02, seg=2)   # hopper
    sp.add(taper_blk(0, 0.08, 0.26, 0.92, 0.62, 0.9, 0.6, 0.06), DARK, 0.01)
    sp.add(blk(-0.3, 0.3, 0.22, 0.42, 0.55, 0.565), BLACK, None)                                        # feed window
    for k in range(4):                                                                                  # mines visible in the window
        x = -0.22 + k * 0.145
        sp.add(cylx((x, 0.3, 0.52), (x, 0.3, 0.58), 0.06, 0.06, 16).rotate("z", 0), ACCENT)
        sp.add(cylx((x, 0.3, 0.58), (x, 0.3, 0.585), 0.02, 0.02, 10), GLOWR)
    for sx in (-1, 1):
        base = (sx * 0.3, 0.42, 0.18); tip = (sx * 0.3, 0.74, -0.16)
        sp.add(cylx(base, tip, 0.14, 0.13, 22), DARK)
        for t in (0.2, 0.55, 0.9):
            p = tuple(base[i] + (tip[i] - base[i]) * t for i in range(3))
            q = tuple(p[i] + (tip[i] - base[i]) * 0.06 for i in range(3))
            sp.add(cylx(p, q, 0.155, 0.155, 22), IRON)
        sp.add(cylx(tip, (sx * 0.3, 0.77, -0.19), 0.16, 0.15, 22), PRIMARY)
        sp.add(cylx((sx * 0.3, 0.77, -0.19), (sx * 0.3, 0.775, -0.195), 0.09, 0.09, 16), BLACK)
        sp.add(limb((sx * 0.3, 0.3, 0.3), (sx * 0.3, 0.52, 0.05), [(0, 0.06, 0.08), (1, 0.06, 0.08)]), DARK, 0.006)   # brace
        sp.add(box((0.012, 0.08, 0.36), (sx * 0.452, 0.3, 0.26), 0.0), HAZ if "HAZ" in globals() else ACCENT, None)
    lamp(sp, (0, 0.56, 0.05), (0.2, 0.03, 0.05), GLOWR)
    vent_slots(sp, (0, 0.55, 0.36), 5, (0.05, 0.012, 0.12), 0.03)
    out.append(sp)
    return out

# ------------------------------------------------------------------------------------------------ forge modules
def frames():
    out = {}
    def F(name): s = P("frame_" + name, name, "forge"); out[name] = s; return s
    s = F("carbine"); recv(s, 0.15, -0.78, 0.24, 0.30, PRIMARY)
    s.add(box((0.08, 0.03, 0.7), (0, 0.17, -0.3), 0.0), DARK, 0.004)                     # top rail
    for z in np.linspace(-0.05, -0.6, 8): s.add(box((0.09, 0.015, 0.02), (0, 0.19, z), 0.0), IRON)
    s.add(box((0.02, 0.07, 0.18), (0.125, 0.04, -0.3), 0.0), BLACK)                       # ejection port
    s = F("battle"); recv(s, 0.15, -0.78, 0.30, 0.36, PRIMARY)
    for sx in (-1, 1): s.add(box((0.02, 0.2, 0.5), (sx * 0.16, 0.0, -0.35), 0.0), SECONDARY, 0.006)
    s.add(cylx((0.16, 0.08, -0.2), (0.26, 0.08, -0.2), 0.03, 0.03, 10), IRON)              # bolt handle
    s = F("shotgun"); recv(s, 0.15, -0.6, 0.34, 0.34, PRIMARY)
    s.add(taper_blk(0, -0.08, -0.9, 0.22, 0.4, 0.2, 0.36, 0.14), SECONDARY, 0.012)        # pump forend
    for z in np.linspace(-0.75, -1.05, 4): s.add(box((0.24, 0.02, 0.03), (0, -0.0, z), 0.0), DARK)
    s = F("launcher"); recv(s, 0.15, -0.78, 0.44, 0.44, SECONDARY)
    s.add(taper_blk(0, 0.3, -0.3, 0.4, 0.6, 0.34, 0.52, 0.12), PRIMARY, 0.012)
    lamp(s, (0, 0.37, -0.3), (0.12, 0.02, 0.2), GLOWR)
    s = F("energy"); recv(s, 0.15, -0.78, 0.32, 0.36, SECONDARY)
    s.add(cylx((0, 0.06, -0.15), (0, 0.06, -0.62), 0.1, 0.1, 20), GLOWC)
    for z in (-0.2, -0.38, -0.56): s.add(cylx((0, 0.06, z), (0, 0.06, z - 0.04), 0.13, 0.13, 20), PRIMARY)
    s = F("coil"); recv(s, 0.15, -0.78, 0.30, 0.34, SECONDARY)
    for z in np.linspace(-0.1, -0.7, 5): s.add(prims.torus(0.16, 0.02, 24, 6).rotate("x", 90).translate(0, 0.06, z), GLOWC if z < -0.4 else PRIMARY)
    s = F("lance"); recv(s, 0.15, -0.78, 0.32, 0.34, SECONDARY)
    s.add(cylx((0, 0.06, -0.1), (0, 0.06, -0.7), 0.06, 0.06, 16), VIOLET)
    for z in (-0.25, -0.5): s.add(prims.torus(0.14, 0.022, 24, 6).rotate("x", 90).translate(0, 0.06, z), PRIMARY)
    return out

def barrels():
    out = {}
    for name, L in (("short", 0.55), ("standard", 1.0), ("long", 1.6)):
        s = P("barrel_" + name, name, "forge")
        s.add(cylx((0, 0, 0), (0, 0, -L), 0.062, 0.058, 20), DARK)
        s.add(cylx((0, 0, -0.02), (0, 0, -L * 0.62), 0.115, 0.105, 8), SECONDARY, 0.008)     # handguard
        for z in np.linspace(-0.1, -L * 0.55, max(2, int(L * 6))):
            for sx in (-1, 1): s.add(box((0.02, 0.05, 0.05), (sx * 0.108, 0, z), 0.0), BLACK)  # cooling slots
        s.add(box((0.05, 0.03, L * 0.55), (0, 0.115, -L * 0.32), 0.0), DARK, 0.004)           # top rail
        s.add(cylx((0, 0, -L * 0.62), (0, 0, -L * 0.66), 0.085, 0.085, 20), IRON)             # gas block
        s.add(cylx((0, 0, -L + 0.08), (0, 0, -L), 0.072, 0.072, 20), IRON)
        out[name] = s
    s = P("barrel_twin", "twin", "forge")
    for x in (-0.07, 0.07):
        s.add(cylx((x, 0, 0), (x, 0, -1.0), 0.055, 0.05, 16), DARK)
        s.add(cylx((x, 0, -0.92), (x, 0, -1.0), 0.066, 0.066, 16), IRON)
    for z in (-0.2, -0.55, -0.85): s.add(box((0.24, 0.1, 0.05), (0, 0, z), 0.0), SECONDARY, 0.006)
    out["twin"] = s
    return out

def mags():
    out = {}
    def ribs(sp, x0, x1, ys, z0, z1):
        for yy in ys: sp.add(box((x1 - x0 + 0.006, 0.008, abs(z1 - z0) * 0.9), ((x0 + x1) / 2, yy, (z0 + z1) / 2), 0.0), BLACK, None)
    s = P("mag_small", "small", "forge")
    s.add(taper_blk(0, -0.1, 0, 0.09, 0.14, 0.095, 0.15, 0.2), DARK, 0.008)
    ribs(s, -0.048, 0.048, (-0.06, -0.1, -0.14), -0.07, 0.07)
    s.add(taper_blk(0, -0.21, 0.0, 0.11, 0.17, 0.11, 0.17, 0.025), ACCENT, 0.004)          # floor plate
    s.add(box((0.006, 0.1, 0.02), (0.05, -0.1, -0.04), 0.0), GLOWH, None)                    # round counter
    s.add(box((0.05, 0.012, 0.1), (0, 0.005, 0.0), 0.0), BRASS, None)                       # top round
    out["small"] = s
    s = P("mag_standard", "standard", "forge")                                              # curved: three segments
    for k, (yc, rot) in enumerate(((-0.08, -4), (-0.2, -12), (-0.32, -20))):
        seg = taper_blk(0, 0, 0, 0.1, 0.16 + k * 0.01, 0.1, 0.165 + k * 0.01, 0.13).rotate("x", rot).translate(0, yc, 0.01 + k * 0.025)
        s.add(seg, DARK, 0.008)
    ribs(s, -0.053, 0.053, (-0.06, -0.12), -0.08, 0.08)
    s.add(taper_blk(0, 0, 0, 0.12, 0.2, 0.12, 0.2, 0.03).rotate("x", -22).translate(0, -0.4, 0.07), ACCENT, 0.004)
    s.add(box((0.006, 0.18, 0.018), (0.052, -0.17, -0.05), 0.0), GLOWH, None)
    s.add(box((0.05, 0.012, 0.11), (0, 0.005, 0.0), 0.0), BRASS, None)
    out["standard"] = s
    s = P("mag_drum", "drum", "forge")
    s.add(cylx((-0.085, -0.12, 0), (0.085, -0.12, 0), 0.2, 0.2, 32), DARK)
    for x in (-0.085, 0.085):
        s.add(prims.torus(0.16, 0.012, 32, 6).rotate("z", 90).translate(x, -0.12, 0), IRON)
        s.add(prims.torus(0.09, 0.01, 24, 6).rotate("z", 90).translate(x, -0.12, 0), IRON)
    s.add(cylx((0.085, -0.12, 0), (0.11, -0.12, 0), 0.06, 0.06, 18), IRON)
    s.add(box((0.02, 0.14, 0.03), (0.12, -0.12, 0), 0.0), ACCENT, 0.004)                     # wind key
    s.add(taper_blk(0, 0.0, 0, 0.1, 0.13, 0.09, 0.12, 0.16), DARK, 0.006)                   # feed neck
    s.add(cylx((-0.088, -0.12, 0), (-0.09, -0.12, 0), 0.05, 0.05, 16), GLOWH)
    out["drum"] = s
    s = P("mag_belt", "belt", "forge")
    s.add(taper_blk(0.2, -0.24, 0.05, 0.28, 0.38, 0.28, 0.38, 0.32), SECONDARY, 0.014, seg=2)
    s.add(taper_blk(0.2, -0.07, 0.05, 0.3, 0.4, 0.29, 0.39, 0.03), DARK, 0.006)             # lid
    for z in (-0.08, 0.18): s.add(cylx((0.06, -0.07, z), (0.34, -0.07, z), 0.012, 0.012, 8), IRON)  # hinge pins
    s.add(limb((0.2, -0.04, -0.06), (0.2, -0.04, 0.16), [(0, 0.03, 0.02), (1, 0.03, 0.02)]), BLACK, None)  # handle
    for sx in (0.06, 0.34): s.add(box((0.005, 0.2, 0.3), (sx - (0.003 if sx < 0.2 else -0.003), -0.25, 0.05), 0.0), ACCENT, None)
    # the belt: rounds riding up a chute into the gun
    path = [(0.1, -0.07, 0.0), (0.06, -0.03, 0.0), (0.02, 0.0, 0.0)]
    s.add(tube_path([(0.08, -0.1, 0.0), (0.04, -0.03, 0.0), (0.0, 0.0, 0.0)], 0.045, 10), DARK)
    for k in range(9):
        t = k / 8; x = 0.32 - 0.26 * t; yy = -0.07 + 0.025 * math.sin(t * 3); zz = -0.12 + 0.0 * t
        s.add(cylx((x, yy, zz - 0.0), (x, yy, zz + 0.06), 0.012, 0.012, 8).rotate("y", 0), BRASS)
    out["belt"] = s
    return out

def muzzles():
    out = {}
    s = P("muzzle_brake", "brake", "forge"); s.add(cylx((0, 0, 0), (0, 0, -0.28), 0.07, 0.07, 8), IRON, 0.006)
    for z in (-0.07, -0.14, -0.21):
        for sx in (-1, 1): s.add(box((0.02, 0.05, 0.035), (sx * 0.07, 0, z), 0.0), BLACK)
    out["brake"] = s
    s = P("muzzle_suppressor", "suppressor", "forge"); s.add(cylx((0, 0, 0), (0, 0, -0.45), 0.08, 0.08, 20), DARK)
    for z in (-0.05, -0.4): s.add(cylx((0, 0, z), (0, 0, z - 0.03), 0.085, 0.085, 20), IRON)
    for z in np.linspace(-0.1, -0.36, 7): s.add(prims.torus(0.08, 0.008, 24, 5).rotate("x", 90).translate(0, 0, z), BLACK)
    s.add(cylx((0, 0, -0.45), (0, 0, -0.46), 0.03, 0.03, 12), BLACK)
    out["suppressor"] = s
    s = P("muzzle_choke", "choke", "forge"); s.add(cylx((0, 0, 0), (0, 0, -0.25), 0.065, 0.05, 20), IRON)
    s.add(cylx((0, 0, -0.08), (0, 0, -0.12), 0.07, 0.07, 20), ACCENT); out["choke"] = s
    s = P("muzzle_amp", "amp", "forge"); s.add(cylx((0, 0, 0), (0, 0, -0.35), 0.09, 0.06, 12), PRIMARY, 0.006)
    for z in (-0.1, -0.22): s.add(prims.torus(0.09, 0.012, 20, 6).rotate("x", 90).translate(0, 0, z), GLOWC)
    out["amp"] = s
    return out

def sights():
    out = {}
    s = P("sight_scope", "scope", "forge")
    s.add(cylx((0, 0.06, 0.1), (0, 0.06, -0.3), 0.045, 0.045, 18), DARK)
    s.add(cylx((0, 0.06, -0.3), (0, 0.06, -0.36), 0.06, 0.06, 18), DARK)
    s.add(cylx((0, 0.06, -0.36), (0, 0.06, -0.365), 0.05, 0.05, 16), GLASS)
    for z in (0.0, -0.2): s.add(box((0.05, 0.06, 0.04), (0, 0.01, z), 0.0), IRON, 0.004)
    out["scope"] = s
    s = P("sight_smart", "smart", "forge")
    s.add(taper_blk(0, 0.05, -0.1, 0.14, 0.24, 0.12, 0.2, 0.1), DARK, 0.008)
    s.add(box((0.1, 0.07, 0.01), (0, 0.13, -0.18), 0.0), GLOWR)
    s.add(cylx((0.06, 0.06, -0.2), (0.06, 0.06, -0.24), 0.02, 0.02, 12), GLOWR)
    out["smart"] = s
    return out

# ------------------------------------------------------------------------------------------------ cockpit interior
def cockpit():
    """Origin = the pilot's eye point. Floor 1.2 m below, desk at lap height, frame around the view. Front is -Z."""
    s = P("cockpit_interior", "Cockpit", "fx")
    # seat
    s.add(taper_blk(0, -0.78, 0.18, 0.5, 0.5, 0.46, 0.46, 0.12), SECONDARY, 0.02, seg=2)
    s.add(taper_blk(0, -0.38, 0.45, 0.5, 0.14, 0.44, 0.12, 0.78).rotate("x", 0), SECONDARY, 0.02, seg=2)
    s.add(taper_blk(0, 0.08, 0.47, 0.3, 0.12, 0.26, 0.1, 0.2), DARK, 0.015)          # head rest
    for sx in (-1, 1):
        s.add(taper_blk(sx * 0.3, -0.62, 0.2, 0.08, 0.4, 0.08, 0.36, 0.12), DARK, 0.01)   # arm rests
        s.add(box((0.05, 0.5, 0.02), (sx * 0.13, -0.3, 0.39), 0.0), ACCENT)                   # harness straps
    s.add(blk(-0.6, 0.6, -1.25, -1.2, -0.9, 0.7), DARK, 0.01)                                  # floor
    # desk / dashboard arc in front, at lap height, with a lip and status strips
    s.add(taper_blk(0, -0.6, -0.55, 1.2, 0.5, 1.1, 0.42, 0.08), SECONDARY, 0.015, seg=2)
    s.add(taper_blk(0, -0.75, -0.55, 1.15, 0.45, 1.15, 0.45, 0.2), DARK, 0.012)
    s.add(box((1.1, 0.012, 0.03), (0, -0.555, -0.77), 0.0), GLOWC)
    s.add(prism([(-0.78, -0.56), (-0.9, -0.48), (-0.92, -0.42), (-0.8, -0.5)], -0.55, 0.55), PRIMARY, 0.01)   # front lip
    # side consoles
    for sx in (-1, 1):
        s.add(taper_blk(sx * 0.56, -0.7, -0.2, 0.24, 0.9, 0.2, 0.8, 0.36), SECONDARY, 0.015, seg=2)
        for k in range(4):
            s.add(box((0.1, 0.012, 0.05), (sx * 0.56, -0.515, -0.5 + k * 0.17), 0.0), [GLOWC, GLOWH, GLOWC, GLOWR][k])
        s.add(box((0.16, 0.01, 0.3), (sx * 0.56, -0.518, 0.12), 0.0), BLACK)
    # MFD bezel around where the cockpit display hangs (centre 0, -0.3, -0.9)
    s.add(blk(-0.5, 0.5, -0.6, -0.57, -0.92, -0.86), DARK, 0.006)
    s.add(blk(-0.5, 0.5, -0.03, 0.0, -0.92, -0.86), DARK, 0.006)
    for sx in (-1, 1): s.add(blk(sx * 0.5 - 0.03, sx * 0.5 + 0.03, -0.6, 0.0, -0.92, -0.86), DARK, 0.006)
    # tub: low side sills and a rear bulkhead, so the seat sits inside a hull rather than on a plate
    for sx in (-1, 1):
        s.add(taper_blk(sx * 0.8, -1.2, -0.2, 0.14, 1.7, 0.1, 1.6, 0.72), PRIMARY, 0.015, seg=2)        # sill
        s.add(box((0.03, 0.03, 1.5), (sx * 0.74, -0.5, -0.2), 0.0), GLOWC)                            # sill light strip
        cable(s, [(sx * 0.74, -0.95, 0.55), (sx * 0.73, -0.9, 0.0), (sx * 0.73, -0.95, -0.7)], 0.025, BLACK)
        cable(s, [(sx * 0.72, -1.05, 0.55), (sx * 0.71, -1.0, -0.1), (sx * 0.72, -1.08, -0.8)], 0.018, ACCENT)
        for z in (-0.8, -0.3, 0.2): s.add(box((0.05, 0.12, 0.05), (sx * 0.735, -0.95, z), 0.0), IRON)  # cable clamps
    s.add(taper_blk(0, -1.2, 0.72, 1.6, 0.12, 1.5, 0.1, 1.05), SECONDARY, 0.015, seg=2)           # rear bulkhead
    vent_slots(s, (0, -0.55, 0.66), 5, (0.06, 0.2, 0.02), 0.04)
    # pedals
    for sx in (-1, 1):
        s.add(box((0.12, 0.03, 0.22), (sx * 0.17, -1.12, -0.7), 0.0).rotate("x", -25).translate(0, 0, 0), DARK, 0.006)
        s.add(box((0.1, 0.012, 0.16), (sx * 0.17, -1.09, -0.72), 0.0).rotate("x", -25), BLACK)
    # side screens on the dashboard wings, angled toward the pilot
    for sx in (-1, 1):
        s.add(box((0.3, 0.22, 0.04), (0, 0, 0), 0.0).rotate("y", -sx * 35).rotate("x", -20).translate(sx * 0.66, -0.4, -0.62), DARK, 0.006)
        s.add(box((0.25, 0.17, 0.01), (0, 0, 0.025), 0.0).rotate("y", -sx * 35).rotate("x", -20).translate(sx * 0.66, -0.4, -0.62), GLOWC)
    # canopy frame: A-pillars from the sills, roof rails, rear hoop -- one connected cage, slim so the view stays clear
    for sx in (-1, 1):
        s.add(limb((sx * 0.78, -0.5, -0.95), (sx * 0.58, 0.32, -0.55), [(0, 0.05, 0.06), (1, 0.04, 0.05)]), DARK, 0.006)
        s.add(limb((sx * 0.58, 0.32, -0.55), (sx * 0.52, 0.44, 0.1), [(0, 0.04, 0.05), (1, 0.04, 0.05)]), DARK, 0.006)
        s.add(limb((sx * 0.52, 0.44, 0.1), (sx * 0.62, 0.3, 0.62), [(0, 0.04, 0.05), (1, 0.05, 0.06)]), DARK, 0.006)
        s.add(limb((sx * 0.62, 0.3, 0.62), (sx * 0.78, -0.5, 0.66), [(0, 0.05, 0.06), (1, 0.06, 0.07)]), DARK, 0.006)
        s.add(sph(0.06, (sx * 0.58, 0.32, -0.55), 10), IRON); s.add(sph(0.06, (sx * 0.52, 0.44, 0.1), 10), IRON)
    s.add(limb((-0.58, 0.32, -0.55), (0.58, 0.32, -0.55), [(0, 0.03, 0.04), (1, 0.03, 0.04)]), DARK, 0.004)   # windscreen bow
    s.add(limb((-0.62, 0.3, 0.62), (0.62, 0.3, 0.62), [(0, 0.05, 0.06), (1, 0.05, 0.06)]), DARK, 0.006)
    # overhead switch panel between the roof rails, behind the eye line
    s.add(taper_blk(0, 0.36, 0.25, 0.9, 0.5, 0.8, 0.44, 0.1), SECONDARY, 0.012, seg=2)
    for k in range(6):
        s.add(box((0.06, 0.012, 0.04), (-0.25 + k * 0.1, 0.355, 0.12), 0.0), [GLOWC, GLOWH, GLOWC, GLOWR, GLOWC, GLOWH][k])
    for k in range(5): s.add(cylx((-0.2 + k * 0.1, 0.36, 0.3), (-0.2 + k * 0.1, 0.32, 0.3), 0.015, 0.015, 8), IRON)  # toggles
    s.add(box((0.6, 0.012, 0.06), (0, 0.355, 0.42), 0.0), GLOWH)
    return s

def ship(sp, folder, dist, size=512):
    m = sp.mesh(ao=False)
    mt = texkit.tintable(m, sp.id, folder + "/tex", size=size, ao_dist=dist, ao_samples=8)
    n = texkit.export(mt, sp.id, f"{folder}/{sp.id}.glb")
    print(sp.id, m.tri_count, n // 1024, "KB", flush=True)

if __name__ == "__main__":
    what = set(sys.argv[1:]) or {"weapons", "forge", "cockpit"}
    if "weapons" in what:
        cat_path = "/home/claude/mechvr/project/MechBuilderVR/app/src/main/assets/parts/parts.json"
        cat = json.load(open(cat_path))
        ids = {p["id"] for p in cat["parts"]}
        for sp in new_weapons():
            ship(sp, PARTS, 0.35)
            entry = dict(id=sp.id, name=sp.name, category=sp.category, desc=sp.desc, sockets=sp.sockets, stats=sp.stats, meta=sp.meta, model=f"parts/{sp.id}.glb", tris=sp.tris())
            cat["parts"] = [p for p in cat["parts"] if p["id"] != sp.id] + [entry]
        json.dump(cat, open(cat_path, "w"), indent=1)
        json.dump(cat, open("/home/claude/mechvr/out/parts/parts.json", "w"), indent=1)
    if "forge" in what:
        for group in (frames(), barrels(), mags(), muzzles(), sights()):
            for sp in group.values():
                ship(sp, FORGE, 0.12, 256)
    if "cockpit" in what:
        ship(cockpit(), FX, 0.12, 1024)
