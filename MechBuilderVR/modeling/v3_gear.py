from hs import *
from v3_legs import pv
import parts_gear, parts_extra
from production3d import prims

def old_specs():
    d = {}
    for sp in parts_gear.shoulders() + parts_gear.backs() + parts_gear.accessories() + [p for p in parts_extra.extras() if p.category in ("shoulder", "back", "accessory")]:
        d[sp.id] = sp
    return d

def tube_rack(sp, cx, cy, z0, z1, cols, rows, r, pitch, mat=DARK, glow=GLOWR):
    for i in range(cols):
        for j in range(rows):
            x = cx + (i - (cols - 1) / 2) * pitch; y = cy + (j - (rows - 1) / 2) * pitch
            sp.add(cylx((x, y, z0), (x, y, z1), r, r, 16), mat)
            sp.add(cylx((x, y, z1), (x, y, z1 - 0.012), r * 1.1, r * 1.1, 16), IRON)
            sp.add(cylx((x, y, z1 - 0.012), (x, y, z1 - 0.016), r * 0.72, r * 0.72, 14), glow)

def build_gear():
    old = old_specs(); out = []
    def G(pid):
        o = old[pid]; sp = P(o.id, o.name, o.category, sockets=o.sockets, stats=o.stats, desc=o.desc, meta=o.meta); out.append(sp); return sp

    # ---------------- shoulders (origin on the pauldron top, +Y up)
    sp = G("sh_plate")
    sp.add(prism([(-0.46, 0.0), (-0.40, 0.20), (-0.10, 0.38), (0.30, 0.34), (0.46, 0.0)], -0.30, 0.30), PRIMARY, 0.02, seg=2)
    sp.add(prism([(-0.38, 0.22), (-0.10, 0.40), (0.28, 0.36), (0.30, 0.30), (-0.08, 0.34), (-0.36, 0.17)], -0.20, 0.20), SECONDARY, 0.012)
    sp.add(prism([(-0.44, 0.02), (-0.44, 0.12), (0.44, 0.12), (0.44, 0.02)], -0.32, 0.32), DARK, 0.01)
    sp.add(box((0.06, 0.03, 0.60), (0, 0.375, 0.0), 0.0), ACCENT, 0.005)
    sp.add(bolts([(x, 0.18, z) for x in (-0.18, 0.18) for z in (-0.3, 0.2)], (0, 1, 0), 0.026, 0.02), IRON)

    sp = G("sh_spike")
    sp.add(prism([(-0.40, 0.0), (-0.36, 0.18), (0.0, 0.26), (0.40, 0.16), (0.40, 0.0)], -0.32, 0.32), PRIMARY, 0.02, seg=2)
    for k, (z, h) in enumerate(((-0.26, 0.62), (0.0, 0.80), (0.24, 0.58))):
        sp.add(cylx((0, 0.22, z), (0, 0.30, z), 0.10, 0.10, 14), IRON)
        sp.add(cylx((0, 0.30, z), (0, 0.22 + h, z), 0.08, 0.0, 14), M("spike_steel", (0.75, 0.77, 0.80), 1.0, 0.25))
    sp.add(prism([(-0.42, 0.02), (-0.42, 0.10), (0.42, 0.10), (0.42, 0.02)], -0.34, 0.34), DARK, 0.01)

    sp = G("sh_pod")
    sp.add(taper_blk(0, 0.12, -0.05, 0.50, 0.78, 0.46, 0.72, 0.24), SECONDARY, 0.02, seg=2)
    sp.add(taper_blk(0, 0.34, -0.12, 0.46, 0.70, 0.40, 0.60, 0.24), PRIMARY, 0.02, seg=2)
    tube_rack(sp, 0, 0.36, -0.24, -0.50, 2, 2, 0.085, 0.19)
    sp.add(prism([(-0.30, 0.46), (0.28, 0.46), (0.30, 0.50), (-0.28, 0.50)], -0.04, 0.04), ACCENT, 0.004)

    sp = G("sh_shield")
    sp.add(taper_blk(0, 0.16, 0, 0.42, 0.44, 0.34, 0.36, 0.30), SECONDARY, 0.02)
    sp.add(cylx((0, 0.30, 0), (0, 0.52, 0), 0.19, 0.11, 24), IRON)
    sp.add(prims.torus(0.16, 0.022, 28, 8).translate(0, 0.44, 0), GLOWC)
    sp.add(sph(0.08, (0, 0.58, 0), 14), M("shield_core", (0.4, 0.9, 1.0), 0, 0.2, emis=(0.3, 0.8, 1.0)))
    sp.add(prims.torus(0.20, 0.012, 28, 6).rotate("x", 90).translate(0, 0.58, 0), GLOWC)

    sp = G("sh_disc")
    sp.add(prism([(-0.52, 0.0), (-0.40, 0.46), (0.0, 0.60), (0.40, 0.46), (0.52, 0.0)], 0.0, 0.14).translate(0.04, 0, 0), PRIMARY, 0.02, seg=2)
    sp.add(cylx((0.14, 0.28, 0), (0.26, 0.28, 0), 0.34, 0.34, 36), DARK)
    sp.add(cylx((0.26, 0.28, 0), (0.28, 0.28, 0), 0.26, 0.26, 36), IRON)
    sp.add(cylx((0.28, 0.28, 0), (0.30, 0.28, 0), 0.10, 0.10, 24), ACCENT)
    sp.add(bolts([(0.285, 0.28 + 0.2 * math.sin(a), 0.2 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], (1, 0, 0), 0.02, 0.016), DARK)

    sp = G("sh_cannon")
    sp.add(taper_blk(0, 0.12, 0.0, 0.36, 0.44, 0.32, 0.38, 0.26), SECONDARY, 0.02)
    sp.add(taper_blk(0, 0.30, -0.10, 0.34, 0.60, 0.30, 0.52, 0.16), PRIMARY, 0.016)
    sp.add(cylx((0, 0.34, -0.30), (0, 0.34, -1.00), 0.060, 0.060, 18), DARK)
    sp.add(cylx((0, 0.34, -1.00), (0, 0.34, -1.10), 0.085, 0.085, 18), IRON)
    sp.add(cylx((0, 0.34, -1.10), (0, 0.34, -1.104), 0.045, 0.045, 14), BLACK)
    sp.add(cylx((0, 0.34, -0.40), (0, 0.34, -0.72), 0.095, 0.095, 18), IRON)

    sp = G("sh_rack")
    sp.add(taper_blk(0, 0.12, 0.0, 0.54, 0.72, 0.50, 0.66, 0.24), SECONDARY, 0.02, seg=2)
    sp.add(taper_blk(0, 0.38, -0.02, 0.52, 0.62, 0.46, 0.56, 0.28), PRIMARY, 0.02, seg=2)
    tube_rack(sp, 0, 0.38, -0.30, -0.48, 3, 2, 0.075, 0.16)
    sp.add(prism([(-0.30, 0.54), (0.28, 0.54), (0.30, 0.58), (-0.28, 0.58)], -0.04, 0.04), ACCENT, 0.004)

    # ---------------- backpacks (origin on the mount, extends +Z behind the cab)
    sp = G("back_thrust")
    sp.add(taper_blk(0, 0.1, 0.30, 0.78, 0.50, 0.70, 0.44, 0.52), SECONDARY, 0.02, seg=2)
    for sx in (-1, 1):
        x = sx * 0.36
        sp.add(cylx((x, 0.0, 0.34), (x, -0.40, 0.46), 0.22, 0.28, 26), DARK)
        sp.add(cylx((x, -0.40, 0.46), (x, -0.46, 0.47), 0.30, 0.30, 26), IRON)
        sp.add(cylx((x, -0.46, 0.47), (x, -0.50, 0.475), 0.22, 0.22, 26), M("thrust_glow", (1.0, 0.55, 0.15), 0, 0.3, emis=(1.0, 0.55, 0.15)))
        sp.add(taper_blk(x, 0.28, 0.34, 0.34, 0.30, 0.30, 0.26, 0.40), PRIMARY, 0.016)
    sp.add(box((0.26, 0.4, 0.16), (0, 0.18, 0.58), 0.0), DARK, 0.014)
    lamp(sp, (0, 0.34, 0.66), (0.20, 0.03, 0.02), GLOWH)

    sp = G("back_battery")
    for k, x in enumerate((-0.22, 0.0, 0.22)):
        sp.add(cylx((x, -0.34, 0.26), (x, 0.52, 0.26), 0.095, 0.095, 18), M("cell_casing", (0.2, 0.24, 0.28), 0.8, 0.35))
        sp.add(cylx((x, 0.52, 0.26), (x, 0.56, 0.26), 0.10, 0.10, 18), IRON)
        sp.add(cylx((x, -0.20, 0.26), (x, 0.40, 0.26), 0.105, 0.105, 18), GLOWC)
    sp.add(taper_blk(0, 0.10, 0.30, 0.72, 0.46, 0.66, 0.40, 0.90), SECONDARY, 0.02, seg=2)
    sp.add(taper_blk(0, 0.10, 0.52, 0.64, 0.10, 0.60, 0.10, 0.80), PRIMARY, 0.014)
    lamp(sp, (0, 0.10, 0.58), (0.50, 0.50, 0.012), GLOWC)
    sp.add(taper_blk(0, 0.10, 0.52, 0.64, 0.04, 0.60, 0.04, 0.80), DARK, 0.01)

    sp = G("back_radiator")
    sp.add(taper_blk(0, 0.12, 0.28, 0.88, 0.14, 0.84, 0.12, 0.88), SECONDARY, 0.016)
    for k in range(9):
        y = -0.28 + k * 0.1
        sp.add(box((0.82, 0.04, 0.34), (0, y, 0.38), 0.0), IRON, 0.008)
    sp.add(taper_blk(0, 0.12, 0.10, 0.20, 0.20, 0.18, 0.16, 0.92), DARK, 0.014)
    lamp(sp, (0, 0.48, 0.58), (0.7, 0.02, 0.02), GLOWH)

    sp = G("back_rockets")
    sp.add(taper_blk(0, 0.18, 0.18, 0.84, 0.52, 0.76, 0.46, 0.50), SECONDARY, 0.02, seg=2)
    for sx in (-1, 1):
        sp.add(taper_blk(sx * 0.28, 0.44, 0.10, 0.34, 0.56, 0.30, 0.50, 0.26), PRIMARY, 0.016)
        tube_rack(sp, sx * 0.28, 0.45, -0.18, -0.56, 1, 2, 0.085, 0.19, glow=GLOWR)
    sp.add(taper_blk(0, 0.10, 0.50, 0.4, 0.2, 0.34, 0.16, 0.5), DARK, 0.014)

    sp = G("back_wings")
    sp.add(taper_blk(0, 0.10, 0.28, 0.60, 0.40, 0.50, 0.34, 0.44), SECONDARY, 0.02)
    for sx in (-1, 1):
        sp.add(prism([(0.0, 0.26), (0.58, 0.40), (0.62, 0.30), (0.24, 0.10), (0.10, 0.0)], sx * 0.30, sx * 1.30), PRIMARY, 0.014, seg=1)
        sp.add(prism([(0.02, 0.28), (0.40, 0.38), (0.40, 0.34), (0.06, 0.24)], sx * 0.50, sx * 1.20), ACCENT, 0.006)
        sp.add(cylx((sx * 0.30, 0.06, 0.04), (sx * 0.60, 0.06, 0.04), 0.07, 0.07, 14), IRON)
        for k in range(3):
            x0 = sx * (0.6 + 0.2 * k)
            sp.add(cylx((x0, 0.16, 0.62), (x0, 0.16, 0.72), 0.045, 0.06, 12), M("thrust_glow", (1.0, 0.55, 0.15), 0, 0.3, emis=(1.0, 0.55, 0.15)))
    sp.add(vents((0, 0.12, 0.50), 3, (0.30, 0.04, 0.03), 0.10), BLACK)

    sp = G("back_artillery")
    sp.add(taper_blk(0, 0.0, 0.18, 0.84, 0.56, 0.76, 0.46, 0.40), SECONDARY, 0.02, seg=2)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.28, 0.2, 0.16), (sx * 0.28, 1.00, -0.16), 0.115, 0.115, 22), PRIMARY)
        sp.add(cylx((sx * 0.28, 0.2, 0.16), (sx * 0.28, 0.5, 0.06), 0.155, 0.155, 22), DARK)
        sp.add(cylx((sx * 0.28, 1.00, -0.16), (sx * 0.28, 1.08, -0.19), 0.15, 0.15, 22), IRON)
        sp.add(cylx((sx * 0.28, 1.08, -0.19), (sx * 0.28, 1.082, -0.1905), 0.09, 0.09, 18), BLACK)
        sp.add(cylx((sx * 0.28, 0.60, -0.0), (sx * 0.28, 0.74, -0.05), 0.135, 0.135, 22), IRON)
    sp.add(taper_blk(0, 0.34, 0.36, 0.30, 0.20, 0.26, 0.16, 0.5), DARK, 0.014)

    sp = G("back_cargo")
    sp.add(taper_blk(0, 0.14, 0.26, 0.92, 0.48, 0.88, 0.44, 0.46), SECONDARY, 0.02, seg=2)
    sp.add(taper_blk(0, 0.52, 0.26, 0.80, 0.44, 0.76, 0.40, 0.30), PRIMARY, 0.02, seg=2)
    sp.add(box((0.92, 0.05, 0.03), (0, 0.34, 0.50), 0.0), ACCENT, 0.006)
    for sx in (-1, 1):
        sp.add(box((0.05, 0.9, 0.05), (sx * 0.42, 0.20, 0.52), 0.0), IRON, 0.008)
    sp.add(bolts([(x, y, 0.5) for x in (-0.34, 0.34) for y in (0.0, 0.5)], (0, 0, 1), 0.03, 0.02), IRON)

    # ---------------- accessories (origin on the mount, +Y up)
    sp = G("acc_antenna")
    sp.add(cylx((0, 0, 0), (0, 0.10, 0), 0.07, 0.05, 14), DARK)
    sp.add(cylx((0, 0.10, 0), (0, 1.10, 0), 0.016, 0.006, 8), IRON)
    sp.add(cylx((0, 0.40, 0), (0, 0.44, 0), 0.04, 0.04, 12), DARK)
    sp.add(sph(0.026, (0, 1.12, 0), 8), GLOWR)
    sp.add(tube_path([(0.05, 0.10, 0), (0.15, 0.5, 0), (0.06, 0.9, 0)], 0.008, 6), IRON)

    sp = G("acc_searchlight")
    sp.add(cylx((0, 0, 0), (0, 0.12, 0), 0.10, 0.08, 16), DARK)
    sp.add(cylx((0, 0.22, 0.0), (0, 0.22, -0.18), 0.12, 0.14, 24), IRON)
    sp.add(cylx((0, 0.22, -0.18), (0, 0.22, -0.195), 0.10, 0.10, 24), M("lamp_white", (1.0, 0.95, 0.8), 0, 0.2, emis=(1.0, 0.95, 0.7)))
    sp.add(cylx((0, 0.22, 0.0), (0, 0.22, 0.06), 0.09, 0.09, 18), DARK)
    sp.add(taper_blk(0, 0.12, 0, 0.06, 0.10, 0.05, 0.08, 0.20), IRON, 0.008)

    sp = G("acc_lightbar")
    sp.add(taper_blk(0, 0.04, 0, 0.72, 0.12, 0.66, 0.10, 0.08), DARK, 0.012)
    for k in range(6):
        sp.add(box((0.09, 0.06, 0.10), (-0.28 + k * 0.112, 0.10, 0), 0.0), M("lamp_amber", (1.0, 0.7, 0.1), 0, 0.2, emis=(1.0, 0.6, 0.05)) if k % 2 == 0 else GLOWR, 0.008)

    sp = G("acc_smoke")
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.08, 0.0, 0), (sx * 0.08, 0.30, 0), 0.07, 0.07, 14), SECONDARY)
        sp.add(cylx((sx * 0.08, 0.30, 0), (sx * 0.08, 0.34, 0), 0.075, 0.075, 14), IRON)
        sp.add(cylx((sx * 0.08, 0.34, 0), (sx * 0.08, 0.342, 0), 0.04, 0.04, 12), BLACK)
    sp.add(taper_blk(0, 0.04, 0, 0.36, 0.20, 0.32, 0.18, 0.08), DARK, 0.01)

    sp = G("acc_plate")
    sp.add(prism([(-0.40, 0.0), (-0.34, 0.60), (-0.10, 0.64), (0.30, 0.50), (0.32, 0.0)], -0.04, 0.04).translate(0.0, 0, 0).rotate("y", 0), PRIMARY, 0.014, seg=1)
    sp.add(prism([(-0.30, 0.06), (-0.28, 0.54), (-0.10, 0.58), (0.22, 0.46)], 0.04, 0.06), SECONDARY, 0.008)
    sp.add(box((0.05, 0.04, 0.5), (0.0, 0.3, 0.0), 0.0), ACCENT, 0.005)

    sp = G("acc_sensor")
    sp.add(taper_blk(0, 0.10, 0, 0.26, 0.26, 0.22, 0.22, 0.20), SECONDARY, 0.014)
    sp.add(cylx((0, 0.20, 0), (0, 0.30, 0), 0.10, 0.08, 18), IRON)
    sp.add(prims.lathe([(0, 0.30), (0.09, 0.30), (0.08, 0.36), (0, 0.38)], 18), GLOWC)
    sp.add(cylx((0, 0.14, -0.12), (0, 0.14, -0.17), 0.05, 0.05, 12), GLOWR)

    sp = G("acc_ammo")
    sp.add(taper_blk(0, 0.14, 0, 0.40, 0.40, 0.38, 0.38, 0.28), SECONDARY, 0.016)
    sp.add(taper_blk(0, 0.31, 0, 0.36, 0.36, 0.32, 0.32, 0.06), PRIMARY, 0.01)
    sp.add(box((0.18, 0.04, 0.02), (0, 0.18, -0.20), 0.0), ACCENT, 0.004)
    for k in range(5):
        sp.add(cylx((-0.12 + k * 0.06, 0.34, 0.02), (-0.12 + k * 0.06, 0.40, 0.02), 0.022, 0.018, 8), M("shell_brass", (0.8, 0.6, 0.2), 1.0, 0.3))

    sp = G("acc_banner")
    sp.add(cylx((0, 0, 0), (0, 1.35, 0), 0.02, 0.012, 8), IRON)
    sp.add(sph(0.03, (0, 1.37, 0), 8), IRON)
    sp.add(prism([(0.0, 1.30), (0.0, 0.84), (0.44, 0.86), (0.34, 1.07), (0.46, 1.28)], -0.01, 0.01).translate(0, 0, 0).rotate("y", 90).translate(0.0, 0, 0), PRIMARY, 0.004)
    sp.add(cylx((0, 0.0, 0), (0, 0.06, 0), 0.05, 0.05, 12), DARK)

    sp = G("acc_dish")
    sp.add(cylx((0, 0, 0), (0, 0.28, 0), 0.05, 0.04, 12), IRON)
    sp.add(taper_blk(0, 0.14, 0, 0.16, 0.14, 0.14, 0.12, 0.12), DARK, 0.01)
    sp.add(prims.lathe([(0, 0), (0.30, 0.10), (0.34, 0.14), (0.31, 0.15), (0, 0.04)], 32).rotate("x", -70).translate(0, 0.52, -0.06), SECONDARY)
    sp.add(cylx((0, 0.52, 0), (0, 0.52, -0.22), 0.014, 0.014, 8), IRON)
    sp.add(sph(0.03, (0, 0.52, -0.23), 8), GLOWR)
    sp.add(cylx((0, 0.28, 0.0), (0, 0.50, 0.04), 0.03, 0.03, 8), IRON)

    sp = G("acc_shieldgen")
    sp.add(cylx((0, 0, 0), (0, 0.14, 0), 0.14, 0.12, 20), DARK)
    sp.add(prims.torus(0.12, 0.022, 24, 8).translate(0, 0.20, 0), GLOWC)
    sp.add(sph(0.065, (0, 0.24, 0), 12), M("shield_core", (0.4, 0.9, 1.0), 0, 0.2, emis=(0.3, 0.8, 1.0)))
    sp.add(prims.torus(0.12, 0.01, 24, 6).rotate("x", 90).translate(0, 0.24, 0), GLOWC)

    sp = G("acc_gunpod")
    sp.add(cylx((0, 0, 0), (0, 0.12, 0), 0.16, 0.12, 20), DARK)
    sp.add(taper_blk(0, 0.22, -0.04, 0.26, 0.30, 0.24, 0.26, 0.20), PRIMARY, 0.018)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.06, 0.22, -0.16), (sx * 0.06, 0.22, -0.42), 0.026, 0.026, 12), DARK)
        sp.add(cylx((sx * 0.06, 0.22, -0.42), (sx * 0.06, 0.22, -0.46), 0.035, 0.035, 12), IRON)
    sp.add(box((0.10, 0.04, 0.10), (0, 0.36, 0.0), 0.0), GLOWR, 0.008)
    return out

def gear_v3():
    return build_gear()

if __name__ == "__main__":
    import sys
    from PIL import Image
    gs = gear_v3()
    for sp in gs:
        print(sp.id, sp.tris())
        pv(sp, f"/tmp/v3_{sp.id}.png", size=300, views=("iso",))
    ims = [Image.open(f"/tmp/v3_{sp.id}.png").convert("RGB") for sp in gs]
    w, h = ims[0].size; cols = 6; rows = (len(ims) + cols - 1) // cols
    S = Image.new("RGB", (w * cols, h * rows), (255, 255, 255))
    for k, im in enumerate(ims): S.paste(im, ((k % cols) * w, (k // cols) * h))
    S.save("/tmp/gear_sheet.png"); print(S.size)
