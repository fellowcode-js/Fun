from hs import *
from v3_legs import pv
import parts_gear, parts_extra
from production3d import prims

def old_specs():
    d = {}
    for sp in parts_gear.weapons() + [p for p in parts_extra.extras() if p.category == "weapon"]:
        d[sp.id] = sp
    return d

def newp(old):
    sp = P(old.id, old.name, old.category, sockets=old.sockets, stats=old.stats, desc=old.desc, meta=old.meta)
    return sp

def grip_block(sp, z0=0.0, z1=-0.5, w=0.30, h=0.30, mat=SECONDARY):
    """Receiver mounted at the wrist: dark inner chassis + bolted-on armour plates + lugs."""
    zc = (z0 + z1) / 2; d = abs(z1 - z0)
    sp.add(taper_blk(0, 0, zc, w, d, w * 0.92, d * 0.96, h), mat, 0.02, seg=2)
    sp.add(taper_blk(0, 0.0, zc + 0.02, w * 1.04, d * 0.28, w * 1.0, d * 0.28, h * 0.6), DARK, 0.014)
    for sx in (-1, 1):
        sp.add(box((0.02, 0.045, d * 0.62), (sx * (w / 2 + 0.003), h * 0.22, zc), 0.0), ACCENT, 0.004)
        sp.add(box((0.02, 0.03, d * 0.40), (sx * (w / 2 + 0.003), -h * 0.2, zc + d * 0.1), 0.0), DARK, 0.004)

def barrel_set(sp, z0, z1, r, xs=(0,), y=0.0, brake=True, shroud=None):
    for x in xs:
        sp.add(cylx((x, y, z0), (x, y, z1), r, r, 20), DARK)
        sp.add(cylx((x, y, z0 - 0.02), (x, y, z0 - 0.08), r * 1.25, r * 1.25, 20), IRON)
        if brake:
            sp.add(cylx((x, y, z1), (x, y, z1 - 0.10), r * 1.4, r * 1.4, 20), IRON)
            sp.add(cylx((x, y, z1 - 0.10), (x, y, z1 - 0.104), r * 0.7, r * 0.7, 16), BLACK)
            for k in range(3):
                sp.add(cylx((x, y, z1 - 0.02 - k * 0.03), (x, y, z1 - 0.035 - k * 0.03), r * 1.52, r * 1.52, 20), DARK)

def ribs(sp, z0, z1, n, w, h, mat=IRON, y=0.0):
    for z in np.linspace(z0, z1, n):
        sp.add(box((w, h, 0.03), (0, y, z), 0.0), mat, 0.006)

def build_weapons():
    old = old_specs(); out = []
    def W(pid):
        sp = newp(old[pid]); out.append(sp); return sp

    sp = W("wpn_autocannon")
    grip_block(sp, 0.12, -0.78, 0.36, 0.36, PRIMARY)
    sp.add(taper_blk(0, 0.27, -0.40, 0.26, 0.60, 0.22, 0.52, 0.12), SECONDARY, 0.014)
    sp.add(taper_blk(0, -0.30, -0.15, 0.18, 0.32, 0.16, 0.28, 0.30), DARK, 0.016)   # drum magazine
    sp.add(cylx((-0.10, -0.24, -0.05), (0.10, -0.24, -0.05), 0.18, 0.18, 28), DARK)
    sp.add(cylx((0.10, -0.24, -0.05), (0.13, -0.24, -0.05), 0.10, 0.10, 20), IRON)
    barrel_set(sp, -0.78, -1.52, 0.042, xs=(-0.085, 0.085), y=0.03)
    sp.add(cylx((0, 0.03, -0.80), (0, 0.03, -1.14), 0.17, 0.17, 24), IRON)
    sp.add(cylx((0, 0.03, -0.84), (0, 0.03, -0.88), 0.185, 0.185, 24), DARK)
    for z in (-0.96, -1.06): sp.add(cylx((0, 0.03, z), (0, 0.03, z - 0.03), 0.185, 0.185, 24), DARK)
    lamp(sp, (0, 0.34, -0.60), (0.10, 0.02, 0.28), GLOWH)

    sp = W("wpn_railgun")
    grip_block(sp, 0.12, -0.90, 0.34, 0.32, SECONDARY)
    sp.add(taper_blk(0, 0.22, -0.30, 0.22, 0.46, 0.18, 0.40, 0.18), DARK, 0.016)
    sp.add(cylx((0, 0.22, -0.15), (0, 0.22, -0.52), 0.08, 0.08, 20), GLOWH)
    for sx in (-1, 1):
        sp.add(box((0.09, 0.14, 1.50), (sx * 0.095, 0.0, -1.55), 0.0), IRON, 0.012)
        sp.add(box((0.03, 0.06, 1.46), (sx * 0.145, 0.0, -1.55), 0.0), GLOWC)
    for z in np.linspace(-1.0, -2.1, 6):
        sp.add(taper_blk(0, 0, z, 0.42, 0.07, 0.40, 0.07, 0.24), PRIMARY, 0.012)
    sp.add(taper_blk(0, 0, -2.18, 0.30, 0.10, 0.20, 0.10, 0.18), DARK, 0.01)

    sp = W("wpn_missile")
    grip_block(sp, 0.12, -0.92, 0.66, 0.46, PRIMARY)
    for i in range(3):
        for j in range(2):
            x = (i - 1) * 0.19; y = 0.02 + j * 0.2
            sp.add(cylx((x, y, -0.78), (x, y, -0.93), 0.082, 0.082, 20), DARK)
            sp.add(cylx((x, y, -0.93), (x, y, -0.945), 0.092, 0.092, 20), IRON)
            sp.add(cylx((x, y, -0.945), (x, y, -0.95), 0.06, 0.06, 16), GLOWR)
    sp.add(taper_blk(0, 0.37, -0.40, 0.54, 0.74, 0.46, 0.66, 0.06), SECONDARY, 0.01)
    sp.add(taper_blk(0, -0.20, -0.1, 0.22, 0.24, 0.20, 0.22, 0.22), DARK, 0.016)

    sp = W("wpn_flamer")
    grip_block(sp, 0.12, -0.60, 0.32, 0.32, SECONDARY)
    sp.add(cylx((0, 0.0, -0.55), (0, 0.0, -1.10), 0.095, 0.055, 22), IRON)
    sp.add(cylx((0, 0.0, -1.10), (0, 0.0, -1.16), 0.075, 0.075, 22), DARK)
    sp.add(sph(0.034, (0, 0.0, -1.165), 10), GLOWH)
    sp.add(cylx((0, 0.27, -0.05), (0, 0.27, -0.55), 0.13, 0.13, 26), PRIMARY)
    sp.add(cylx((0, 0.27, -0.55), (0, 0.27, -0.58), 0.08, 0.08, 14), GLOWH)
    for z in (-0.15, -0.30, -0.45): sp.add(cylx((0, 0.27, z), (0, 0.27, z - 0.025), 0.14, 0.14, 26), DARK)
    cable(sp, [(0, 0.2, -0.5), (0.1, 0.08, -0.62), (0, 0.02, -0.72)], 0.02)

    sp = W("wpn_blade")
    sp.add(taper_blk(0, 0, -0.14, 0.32, 0.30, 0.30, 0.28, 0.30), SECONDARY, 0.02)
    sp.add(cylx((0, 0, -0.28), (0, 0, -0.38), 0.12, 0.12, 20), DARK)
    sp.add(prism([(-0.36, -0.24), (-0.36, 0.24), (-0.50, 0.30), (-0.50, -0.30)], -0.18, 0.18), IRON, 0.012)   # crossguard
    sp.add(prism([(-0.50, -0.08), (-1.74, -0.05), (-1.92, 0.0), (-1.74, 0.07), (-0.50, 0.10)], -0.035, 0.035), M("blade_steel", (0.82, 0.84, 0.88), 1.0, 0.18), 0.006, seg=1)
    sp.add(prism([(-0.50, 0.095), (-1.74, 0.065), (-1.92, 0.0), (-1.74, -0.04), (-0.50, -0.06)], -0.012, 0.012), GLOWH)   # hot edge strip
    sp.add(prism([(-0.50, 0.06), (-1.0, 0.055), (-1.0, 0.08), (-0.5, 0.09)], -0.045, 0.045), DARK, 0.006)

    sp = W("wpn_shield")
    sp.add(front_ext([(-0.62, -0.70), (0.62, -0.70), (0.74, -0.30), (0.74, 0.50), (0.0, 0.86), (-0.74, 0.50), (-0.74, -0.30)], -0.16, -0.34, 0.0), PRIMARY, 0.03, seg=2)
    sp.add(front_ext([(-0.50, -0.56), (0.50, -0.56), (0.60, -0.26), (0.60, 0.42), (0.0, 0.72), (-0.60, 0.42), (-0.60, -0.26)], -0.34, -0.40, 0.0), SECONDARY, 0.014)
    sp.add(front_ext([(-0.06, -0.40), (0.06, -0.40), (0.06, 0.50), (-0.06, 0.50)], -0.40, -0.43, 0.0), ACCENT, 0.006)
    sp.add(front_ext([(-0.46, 0.05), (0.46, 0.05), (0.46, 0.10), (-0.46, 0.10)], -0.40, -0.43, 0.0), ACCENT, 0.006)
    sp.add(cylx((0, 0.05, -0.43), (0, 0.05, -0.47), 0.12, 0.12, 24), IRON)
    sp.add(cylx((0, 0.05, -0.47), (0, 0.05, -0.475), 0.07, 0.07, 20), GLOWC)
    for sx in (-1, 1): sp.add(bolts([(sx * 0.50, y, -0.40) for y in (-0.5, 0.0, 0.4)], (0, 0, -1), 0.03, 0.02), IRON)
    sp.add(taper_blk(0, 0, -0.06, 0.24, 0.18, 0.2, 0.16, 0.24), DARK, 0.012)
    sp.add(taper_blk(0, 0, -0.18, 0.12, 0.2, 0.12, 0.2, 0.16), IRON, 0.01)

    sp = W("wpn_gatling")
    grip_block(sp, 0.12, -0.62, 0.40, 0.40, PRIMARY)
    sp.add(taper_blk(0, 0.30, -0.25, 0.22, 0.50, 0.18, 0.44, 0.14), DARK, 0.014)
    sp.add(taper_blk(0, -0.30, -0.05, 0.22, 0.34, 0.20, 0.30, 0.30), DARK, 0.016)
    for k in range(6):
        a = 2 * math.pi * k / 6
        sp.add(cylx((0.115 * math.cos(a), 0.115 * math.sin(a), -0.60), (0.115 * math.cos(a), 0.115 * math.sin(a), -1.66), 0.032, 0.032, 14), DARK)
    for z in (-0.74, -1.12, -1.60):
        sp.add(cylx((0, 0, z), (0, 0, z - 0.06), 0.185, 0.185, 28), IRON)
    sp.add(cylx((0, 0, -0.64), (0, 0, -1.58), 0.07, 0.07, 14), DARK)
    sp.add(cylx((0, 0, -1.66), (0, 0, -1.70), 0.19, 0.19, 28), DARK)
    sp.add(cylx((0, 0, -1.70), (0, 0, -1.702), 0.11, 0.11, 20), BLACK)
    lamp(sp, (0, 0.38, -0.30), (0.10, 0.02, 0.30), GLOWH)

    sp = W("wpn_plasma")
    grip_block(sp, 0.12, -0.74, 0.40, 0.38, SECONDARY)
    sp.add(taper_blk(0, 0.28, -0.30, 0.26, 0.52, 0.20, 0.44, 0.14), PRIMARY, 0.016)
    sp.add(cylx((0, 0.22, -0.10), (0, 0.22, -0.42), 0.08, 0.08, 18), GLOWC)
    for k in range(5):
        z = -0.80 - k * 0.15
        sp.add(prims.torus(0.12, 0.028, 26, 10).rotate("x", 90).translate(0, 0, z), GLOWC)
        sp.add(cylx((0, 0, z + 0.03), (0, 0, z - 0.03), 0.145, 0.145, 22), DARK)
    sp.add(cylx((0, 0, -0.74), (0, 0, -1.58), 0.075, 0.075, 18), IRON)
    sp.add(cylx((0, 0, -1.58), (0, 0, -1.74), 0.19, 0.12, 26), IRON)
    sp.add(cylx((0, 0, -1.74), (0, 0, -1.745), 0.11, 0.11, 22), M("plasma_core", (0.7, 0.9, 1.0), 0, 0.2, emis=(0.5, 0.9, 1.0)))

    sp = W("wpn_scatter")
    grip_block(sp, 0.12, -0.66, 0.52, 0.42, PRIMARY)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.10, 0.04, -0.60), (sx * 0.10, 0.04, -1.20), 0.092, 0.105, 22), DARK)
        sp.add(cylx((sx * 0.10, 0.04, -1.20), (sx * 0.10, 0.04, -1.24), 0.125, 0.125, 22), IRON)
        sp.add(cylx((sx * 0.10, 0.04, -1.24), (sx * 0.10, 0.04, -1.245), 0.085, 0.085, 18), BLACK)
        for z in (-0.78, -0.98): sp.add(cylx((sx * 0.10, 0.04, z), (sx * 0.10, 0.04, z - 0.04), 0.115, 0.115, 22), IRON)
    sp.add(taper_blk(0, 0.30, -0.45, 0.42, 0.72, 0.36, 0.62, 0.10), SECONDARY, 0.016)
    sp.add(taper_blk(0, -0.28, -0.1, 0.30, 0.30, 0.26, 0.26, 0.26), DARK, 0.016)
    lamp(sp, (0, 0.36, -0.52), (0.28, 0.02, 0.06), GLOWH)

    sp = W("wpn_laser")
    grip_block(sp, 0.12, -0.70, 0.34, 0.32, SECONDARY)
    sp.add(taper_blk(0, 0.26, -0.28, 0.20, 0.48, 0.16, 0.42, 0.14), PRIMARY, 0.014)
    sp.add(cylx((0, 0, -0.70), (0, 0, -1.70), 0.05, 0.05, 16), IRON)
    for k in range(9):
        z = -0.78 - k * 0.095
        sp.add(cylx((0, 0, z), (0, 0, z - 0.04), 0.14 - k * 0.006, 0.14 - k * 0.006, 22), DARK)
    sp.add(cylx((0, 0, -1.70), (0, 0, -1.78), 0.10, 0.07, 20), IRON)
    sp.add(cylx((0, 0, -1.78), (0, 0, -1.785), 0.055, 0.055, 16), M("laser_core", (1, 0.4, 0.3), 0, 0.2, emis=(1, 0.3, 0.2)))
    sp.add(box((0.10, 0.10, 0.30), (0, 0.30, -0.28), 0.0), GLOWR, 0.01)
    sp.add(prism([(-0.55, 0.0), (-0.55, 0.10), (-0.90, 0.10), (-0.90, 0.0)], -0.05, 0.05).translate(0, 0.17, 0), DARK, 0.01)

    sp = W("wpn_grenade")
    grip_block(sp, 0.12, -0.74, 0.38, 0.36, SECONDARY)
    sp.add(cylx((0, 0.04, -0.60), (0, 0.04, -1.10), 0.15, 0.17, 26), DARK)
    sp.add(cylx((0, 0.04, -1.10), (0, 0.04, -1.14), 0.2, 0.2, 26), IRON)
    sp.add(cylx((0, 0.04, -1.14), (0, 0.04, -1.145), 0.14, 0.14, 24), BLACK)
    for k in range(6):
        a = 2 * math.pi * k / 6
        sp.add(cylx((0.28 * 0 + 0.095 * math.cos(a), 0.04 + 0.095 * math.sin(a), -0.62), (0.095 * math.cos(a), 0.04 + 0.095 * math.sin(a), -1.10), 0.045, 0.045, 12), M("shell_brass", (0.8, 0.6, 0.2), 1.0, 0.3))
    sp.add(taper_blk(0, 0.30, -0.35, 0.28, 0.60, 0.22, 0.5, 0.10), PRIMARY, 0.014)
    sp.add(taper_blk(0, -0.24, -0.1, 0.2, 0.2, 0.18, 0.18, 0.2), DARK, 0.014)

    sp = W("wpn_piledriver")
    grip_block(sp, 0.12, -0.80, 0.44, 0.44, PRIMARY)
    sp.add(taper_blk(0, 0.32, -0.40, 0.30, 0.66, 0.24, 0.5, 0.14), SECONDARY, 0.016)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.20, 0.0, -0.40), (sx * 0.20, 0.0, -1.10), 0.045, 0.045, 14), IRON)
        sp.add(cylx((sx * 0.20, 0.0, -0.40), (sx * 0.20, 0.0, -0.85), 0.07, 0.07, 14), DARK)
    sp.add(cylx((0, 0, -0.78), (0, 0, -1.25), 0.15, 0.15, 24), DARK)
    sp.add(cylx((0, 0, -1.25), (0, 0, -1.60), 0.11, 0.05, 20), IRON)
    sp.add(cylx((0, 0, -1.60), (0, 0, -1.72), 0.05, 0.0, 16), M("pile_steel", (0.82, 0.84, 0.88), 1.0, 0.2))
    for z in (-1.30, -1.40, -1.50): sp.add(cylx((0, 0, z), (0, 0, z - 0.03), 0.12 - (z + 1.3) * -0.1 * 0.3, 0.12 - (z + 1.3) * -0.1 * 0.3, 20), GLOWH)

    sp = W("wpn_tesla")
    grip_block(sp, 0.12, -0.62, 0.36, 0.34, SECONDARY)
    sp.add(taper_blk(0, 0.26, -0.26, 0.22, 0.44, 0.18, 0.38, 0.14), DARK, 0.014)
    sp.add(cylx((0, 0, -0.62), (0, 0, -1.10), 0.055, 0.055, 14), IRON)
    sp.add(prims.spring(0.13, 0.022, 5.5, 0.075, 8, 18).rotate("x", 90).translate(0, 0, -0.62), M("tesla_coil", (1.0, 0.8, 0.2), 1.0, 0.25, emis=(0.6, 0.45, 0.05)))
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.20, 0.0, -0.92), (sx * 0.20, 0.0, -1.14), 0.02, 0.02, 8), IRON)
        sp.add(sph(0.045, (sx * 0.20, 0.0, -1.14), 10), GLOWC)
    sp.add(sph(0.08, (0, 0, -1.12), 14), M("arc_core", (0.8, 0.95, 1), 0, 0.2, emis=(0.7, 0.9, 1.0)))
    return out

def weapons_v3():
    return build_weapons()

if __name__ == "__main__":
    import sys
    ws = weapons_v3()
    sheet = []
    for sp in ws:
        print(sp.id, sp.tris())
        if len(sys.argv) < 2 or sys.argv[1] in sp.id:
            pv(sp, f"/tmp/v3_{sp.id}.png", size=340, views=("iso", "right"))
