from hs import *
from v3_legs import pv

def make_torso(pid, name, W, D, ch, yf=0.55, style="frame", stats=None, desc=""):
    H = yf + ch
    zf, zb = -D / 2, D / 2
    cw = 0.62 * W
    sp = P(pid, name, "torso", stats=stats, desc=desc)
    sh_x = W / 2 + 0.05
    sp.sockets = [
        socket("head", (0, H + 0.02, -0.18), ["head"], label="Head"),
        socket("arm_l", (-(sh_x + 0.52), yf + 0.78, 0.0), ["arm"], label="Left arm"),
        socket("arm_r", (sh_x + 0.52, yf + 0.78, 0.0), ["arm"], label="Right arm"),
        socket("shoulder_l", (-(sh_x + 0.18), yf + 1.18, 0.05), ["shoulder"], label="Left shoulder"),
        socket("shoulder_r", (sh_x + 0.18, yf + 1.18, 0.05), ["shoulder"], label="Right shoulder"),
        socket("back", (0, yf + 0.95, zb + 0.34), ["back"], label="Backpack"),
        socket("acc_roof", (0, H + 0.03, 0.30), ["accessory"], label="Roof mount"),
        socket("acc_brow_l", (-(cw / 2 + 0.16), H - 0.14, zf + 0.10), ["accessory"], label="Left brow"),
        socket("acc_brow_r", (cw / 2 + 0.16, H - 0.14, zf + 0.10), ["accessory"], label="Right brow"),
        socket("acc_back_l", (-0.30 * W, yf + 1.32, zb + 0.20), ["accessory"], label="Left rear"),
        socket("acc_back_r", (0.30 * W, yf + 1.32, zb + 0.20), ["accessory"], label="Right rear"),
    ]
    sp.meta = {"seat": [0, yf + 1.00, 0.10], "height": H}
    sill = yf + 0.74

    # ---- waist and pelvis block
    sp.add(taper_blk(0, 0.17, 0.02, 0.60 * W, 0.66 * D, 0.82 * W, 0.84 * D, 0.34), DARK, 0.02)
    sp.add(cylx((0, 0.32, 0.0), (0, 0.44, 0.0), 0.42 * W, 0.42 * W, 32), IRON)
    sp.add(taper_blk(0, 0.48, 0.0, 0.84 * W, 0.80 * D, 1.0 * W, 0.92 * D, 0.10), SECONDARY, 0.015)
    # ---- main chest hull: sloped glacis, side cheeks, belly
    sp.add(loft([(0.52, 0, 0.02, 0.92 * W, 0.84 * D), (yf + 0.30, 0, 0.0, 1.08 * W, 0.96 * D), (sill, 0, 0.02, 1.10 * W, 0.90 * D)]), PRIMARY, 0.02, seg=2)
    sp.add(prism([(zf - 0.14, 0.60), (zf - 0.30, yf + 0.32), (zf - 0.02, sill - 0.02), (zf + 0.24, sill + 0.02), (zf + 0.22, yf + 0.10), (zf + 0.04, 0.55)], -0.30 * W, 0.30 * W), SECONDARY, 0.016, seg=2)   # front nose wedge
    for sx in (-1, 1):
        sp.add(prism([(zf + 0.28, yf + 0.50), (zf + 0.02, yf + 0.62), (zf + 0.18, sill + 0.01), (zf + 0.60, sill + 0.01)], sx * 0.34 * W - 0.10, sx * 0.34 * W + 0.10), ACCENT, 0.008)   # sill chevrons
    for sx in (-1, 1):   # side cheek vents
        sp.add(box((0.02, 0.34, 0.44 * D), (sx * (0.55 * W + 0.0), yf + 0.44, 0.10 * D), 0.003, 1), BLACK)
        for k in range(5):
            sp.add(box((0.03, 0.018, 0.42 * D), (sx * (0.55 * W + 0.005), yf + 0.30 + k * 0.07, 0.10 * D), 0.002, 1), DARK)
    lamp(sp, (0, 0.62, zf - 0.28), (0.5 * W, 0.04, 0.03), GLOWC)
    sp.add(vents((0, yf + 0.40, zf - 0.20), 4, (0.46 * W, 0.04, 0.03), 0.085), BLACK)
    # ---- canopy
    t = 0.12
    for sx in (-1, 1):
        x = sx * (cw / 2 + t / 2)
        sp.add(prism([(zf + 0.46, sill), (zf + 0.34, sill + 0.10), (zf + 0.70, H - 0.02), (zb - 0.20, H), (zb - 0.06, sill)], x - t / 2, x + t / 2), PRIMARY, 0.016, seg=1)   # side wall
        sp.add(limb((sx * (cw / 2 - 0.02), sill + 0.06, zf + 0.34), (sx * (cw / 2 - 0.02), H - 0.04, zf + 0.72), [(0, 0.13, 0.10), (1, 0.10, 0.08)]), SECONDARY, 0.01)   # A-pillar
        sp.add(sph(0.04, (sx * (cw / 2 + 0.07), H - 0.14, zf + 0.82), 10), GLOWH)
    sp.add(taper_blk(0, H - 0.04, 0.12, cw + 2 * t + 0.10, D * 0.78, cw + 2 * t, D * 0.66, 0.14, 0, 0.05), PRIMARY, 0.016, seg=2)                            # roof
    sp.add(prism([(zf - 0.04, H - 0.26), (zf + 0.50, H + 0.06), (zf + 0.50, H - 0.10), (zf - 0.06, H - 0.40)], -cw / 2 - 0.20, cw / 2 + 0.20), SECONDARY, 0.014, seg=1)  # brow visor
    sp.add(box((cw + 2 * t, 0.9, t), (0, yf + 1.15, zb - 0.12), 0.0), PRIMARY, 0.016)                                                                   # back wall
    sp.add(box((cw, 0.06, D * 0.8), (0, yf + 0.78, 0.06), 0.0), DARK, 0.01)
    # interior
    sp.add(box((0.54, 0.12, 0.54), (0, yf + 0.88, 0.22), 0.0), BLACK, 0.03, seg=2)
    sp.add(box((0.54, 0.64, 0.12), (0, yf + 1.22, 0.46), 0.0), BLACK, 0.03, seg=2)
    sp.add(box((0.32, 0.18, 0.10), (0, yf + 1.66, 0.50), 0.0), BLACK, 0.03, seg=2)
    sp.add(box((cw - 0.16, 0.20, 0.34), (0, yf + 0.86, zf + 0.62), 0.0), DARK, 0.02)
    sp.add(box((cw * 0.34, 0.012, 0.16), (-cw * 0.2, yf + 0.965, zf + 0.62), 0.0), GLOWC)
    sp.add(box((cw * 0.22, 0.012, 0.16), (cw * 0.2, yf + 0.965, zf + 0.62), 0.0), GLOWH)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.34, yf + 0.86, 0.10), (sx * 0.34, yf + 1.24, 0.02), 0.022, 0.018, 12), IRON)
        sp.add(sph(0.04, (sx * 0.34, yf + 1.26, 0.015), 12), BLACK)
    # ---- shoulder pylons and joint hubs
    for sx in (-1, 1):
        xc = sx * (sh_x + 0.10)
        sp.add(taper_blk(xc, yf + 0.78, 0.0, 0.46, 0.86 * D, 0.40, 0.74 * D, 0.94), SECONDARY, 0.02, seg=2)
        sp.add(prism([(-0.46 * D, yf + 1.20), (-0.20 * D, yf + 1.46), (0.34 * D, yf + 1.46), (0.46 * D, yf + 1.16), (0.46 * D, yf + 1.02), (-0.50 * D, yf + 1.02)], xc - 0.28, xc + 0.28), PRIMARY, 0.02, seg=2)   # pauldron
        sp.add(prism([(-0.30 * D, yf + 1.50), (0.20 * D, yf + 1.50), (0.34 * D, yf + 1.46), (-0.20 * D, yf + 1.46)], xc - 0.10, xc + 0.10), ACCENT, 0.008)
        hub0 = sx * (sh_x + 0.22); hub1 = sx * (sh_x + 0.46)
        sp.add(cylx((hub0, yf + 0.78, 0), (hub1, yf + 0.78, 0), 0.24, 0.24, 32), IRON)
        sp.add(cylx((hub1, yf + 0.78, 0), (sx * (sh_x + 0.50), yf + 0.78, 0), 0.15, 0.15, 24), DARK)
        sp.add(cylx((sx * (sh_x + 0.50), yf + 0.78, 0), (sx * (sh_x + 0.52), yf + 0.78, 0), 0.07, 0.07, 14), GLOWC)
        sp.add(bolts([(sx * (sh_x + 0.27), yf + 0.78 + 0.18 * math.sin(a), 0.18 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], (sx, 0, 0), 0.014, 0.014), DARK)
    # ---- engine block on the back
    sp.add(taper_blk(0, yf + 0.75, zb + 0.18, 0.80 * W, 0.46, 0.66 * W, 0.34, 1.20, 0, 0.0), SECONDARY, 0.02, seg=2)
    sp.add(prism([(zb - 0.10, yf + 0.20), (zb + 0.30, yf + 0.40), (zb + 0.46, yf + 0.74), (zb + 0.42, yf + 1.06), (zb + 0.06, yf + 1.22), (zb - 0.10, yf + 1.20)], -0.36 * W, 0.36 * W), PRIMARY, 0.018, seg=1)
    sp.add(vents((0, yf + 0.74, zb + 0.46), 5, (0.52 * W, 0.04, 0.03), 0.10), BLACK)
    sp.add(box((0.38 * W, 0.045, 0.04), (0, yf + 1.05, zb + 0.44), 0.0), GLOWH)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.30 * W, yf + 1.20, zb + 0.10), (sx * 0.30 * W, yf + 1.70, zb + 0.10), 0.07, 0.055, 16), DARK)
        sp.add(cylx((sx * 0.30 * W, yf + 1.70, zb + 0.10), (sx * 0.30 * W, yf + 1.74, zb + 0.10), 0.08, 0.08, 16), IRON)
        cable(sp, [(sx * 0.2 * W, yf + 1.0, zb + 0.40), (sx * 0.46 * W, yf + 1.08, zb + 0.2), (sx * (sh_x + 0.05), yf + 0.92, 0.18)], 0.022)

    # ---- style
    if style == "scout":
        sp.add(taper_blk(0, H + 0.14, 0.52, 0.34, 0.34, 0.26, 0.26, 0.30), SECONDARY, 0.02)
        sp.add(cylx((0, H + 0.26, 0.52), (0, H + 0.95, 0.52), 0.014, 0.010, 8), IRON)
        sp.add(sph(0.03, (0, H + 0.96, 0.52), 8), GLOWR)
    if style == "frame":
        sp.add(prism([(zf + 0.64, H + 0.02), (zf + 0.74, H + 0.16), (zb - 0.24, H + 0.16), (zb - 0.12, H + 0.02)], -cw * 0.34, cw * 0.34), SECONDARY, 0.014)
        for sx in (-1, 1):
            sp.add(taper_blk(sx * (0.5 * W + 0.12), yf + 0.12, zf + 0.30, 0.22, 0.50, 0.16, 0.40, 0.46), DARK, 0.016)
    if style == "fortress":
        for sx in (-1, 1):
            sp.add(taper_blk(sx * (W / 2 + 0.04), yf + 0.62, -0.02, 0.18, D * 0.80, 0.12, D * 0.66, 0.90), PRIMARY, 0.018, seg=2)   # side skirt armour
            sp.add(taper_blk(sx * (cw / 2 - 0.10), H + 0.14, -0.30, 0.62, 0.62, 0.50, 0.50, 0.22), SECONDARY, 0.02)
        sp.add(box((cw + 0.62, 0.16, 0.26), (0, H - 0.20, zf + 0.02), 0.0), SECONDARY, 0.02)
        sp.add(bolts([(x, H - 0.20, zf - 0.11) for x in np.linspace(-cw / 2, cw / 2, 5)], (0, 0, -1), 0.028, 0.02), IRON)
        sp.add(prism([(zf - 0.14, 0.24), (zf - 0.42, 0.56), (zf - 0.10, 0.92)], -W * 0.44, W * 0.44), PRIMARY, 0.02)
    return sp

def make_raider(pid, name, W, D, ch, stats, desc):
    sp = make_torso(pid, name, W, D, ch, style="scout", stats=stats, desc=desc)
    zf = -D / 2; yf = 0.55; H = yf + ch
    for sx in (-1, 1):   # swept-back crest fins
        sp.add(prism([(zf + 0.9, H + 0.02), (0.1, H + 0.55), (0.9, H + 0.62), (0.9, H + 0.02)], sx * (0.62 * W / 2 + 0.2) - 0.03, sx * (0.62 * W / 2 + 0.2) + 0.03), ACCENT, 0.008)
    return sp

def make_hauler(pid, name, W, D, ch, stats, desc):
    sp = make_torso(pid, name, W, D, ch, style="fortress", stats=stats, desc=desc)
    zb = D / 2; yf = 0.55
    for sx in (-1, 1):   # side cargo crates
        sp.add(box((0.36, 0.6, 0.5), (sx * (W / 2 + 0.28), yf + 0.18, zb - 0.3), 0.0), SECONDARY, 0.02)
        sp.add(box((0.04, 0.5, 0.4), (sx * (W / 2 + 0.47), yf + 0.18, zb - 0.3), 0.0), ACCENT, 0.008)
    return sp

def torsos_v3():
    return [
        make_torso("torso_scout", "Scout Cab", 1.7, 1.7, 1.55, style="scout", stats=dict(mass=3.0, armor=140, power=160, heatCap=100, sensor=1.2), desc="Light and fast. Small reactor, great visibility."),
        make_torso("torso_frame", "Frame Cab", 2.1, 2.0, 1.70, style="frame", stats=dict(mass=5.0, armor=300, power=260, heatCap=160, sensor=1.0), desc="The all-rounder. Decent reactor and armour."),
        make_torso("torso_fortress", "Fortress Cab", 2.7, 2.4, 1.90, style="fortress", stats=dict(mass=9.0, armor=620, power=420, heatCap=240, sensor=0.8), desc="Thick armour, big reactor, slow."),
        make_raider("torso_raider", "Raider Cab", 1.9, 1.9, 1.45, dict(mass=3.8, armor=190, power=210, heatCap=130, sensor=1.3), "Sleek raider hull with crest fins."),
        make_hauler("torso_hauler", "Hauler Cab", 2.5, 2.3, 1.80, dict(mass=7.5, armor=420, power=380, heatCap=300, sensor=0.9), "Slab-sided workhorse with side cargo."),
    ]

if __name__ == "__main__":
    import sys
    for sp in torsos_v3():
        print(sp.id, sp.tris())
        if len(sys.argv) < 2 or sys.argv[1] in sp.id:
            pv(sp, f"/tmp/v3_{sp.id}.png", size=420, views=("iso", "front", "right", "iso_back"))
