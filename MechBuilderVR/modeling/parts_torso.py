from mech_lib import *

def make_torso(pid, name, W, D, ch, yf=0.55, style="frame", stats=None, desc=""):
    """W width, D depth, ch cabin height above yf. Front is -Z. Hunched chest, forward cockpit, shoulder blocks, engine hump."""
    H = yf + ch
    zf, zb = -D / 2, D / 2
    cw = 0.62 * W                       # cockpit width
    sp = PartSpec(pid, name, "torso", stats=stats, desc=desc)
    sh_x = W / 2 + 0.05                 # outer face of the chest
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

    # ---- pelvis: narrow, dark, with a hip ring
    sp.add(box((0.62 * W, 0.22, 0.70 * D), (0, 0.11, 0.02), 0.04, 2), DARK)
    sp.add(cyl((-0.36 * W, 0.10, 0), (0.36 * W, 0.10, 0), 0.13, 0.13, 20), IRON)

    # ---- chest hull: trapezoid when seen from the front (narrow hips, broad shoulders), plated
    chest = front_ext([(-0.30 * W, 0.18), (-0.50 * W, yf + 0.20), (-0.54 * W, yf + 0.74), (0.54 * W, yf + 0.74), (0.50 * W, yf + 0.20), (0.30 * W, 0.18)],
                      zf + 0.30, zb - 0.06, 0.035, 1)
    plated(sp, chest, PRIMARY, min_area=0.06)
    # prow: angled nose plate below the window
    prow = side_ext([(zf + 0.34, 0.20), (zf - 0.06, 0.52), (zf - 0.10, yf + 0.62), (zf + 0.34, yf + 0.78)], -0.40 * W, 0.40 * W, 0.03, 1)
    plated(sp, prow, SECONDARY, min_area=0.03)
    sp.add(stripe((0, 0.40, zf - 0.07), (0.60 * W, 0.07, 0.02), 6), ACCENT)
    sp.add(grille_mesh(0.34 * W, 0.17, 0.03, 6), BLACK) if False else None
    sp.add(vents((0, yf + 0.40, zf - 0.07), 4, (0.46 * W, 0.04, 0.02), 0.085), BLACK)

    # ---- cockpit canopy: raked windscreen, glass bar, roof
    t = 0.11
    prof = [(zf + 0.42, yf + 0.74), (zf + 0.30, sill + 0.08), (zf + 0.62, H - 0.02), (zb - 0.12, H), (zb - 0.06, yf + 0.74)]
    for sx in (-1, 1):
        x0, x1 = sorted((sx * cw / 2, sx * (cw / 2 + t)))
        plated(sp, side_ext(prof, x0, x1, 0.03, 1), PRIMARY, min_area=0.05)
        sp.add(obox((sx * (cw / 2 - 0.03), sill + 0.10, zf + 0.33), (sx * (cw / 2 - 0.03), H - 0.06, zf + 0.64), 0.10, 0.09, 0.02), SECONDARY)    # A-pillars
        sp.add(sph(0.035, (sx * (cw / 2 + 0.05), H - 0.12, zf + 0.78), 10), GLOWH)                                                                   # roof lamps
    roof = side_ext([(zf + 0.50, H - 0.12), (zf + 0.62, H + 0.02), (zb - 0.10, H + 0.02), (zb - 0.10, H - 0.12)], -cw / 2 - t, cw / 2 + t, 0.03, 1)
    plated(sp, roof, PRIMARY, min_area=0.05)
    sp.add(side_ext([(zf - 0.02, H - 0.22), (zf + 0.52, H + 0.06), (zf + 0.52, H - 0.10), (zf - 0.02, H - 0.34)], -cw / 2 - 0.16, cw / 2 + 0.16, 0.02), SECONDARY)   # brow visor
    sp.add(box((cw + 2 * t, 0.9, t), (0, yf + 1.15, zb - 0.12), 0.02, 1), PRIMARY)                  # back wall
    sp.add(box((cw, 0.06, D * 0.8), (0, yf + 0.78, 0.06), 0.01, 1), DARK)                           # cockpit floor
    sp.add(cyl((0, sill + 0.12, zf + 0.40), (0, H - 0.08, zf + 0.68), 0.022, 0.022, 10), SECONDARY)   # centre strut

    # ---- interior: seat, dash, sticks
    sp.add(box((0.54, 0.12, 0.54), (0, yf + 0.88, 0.22), 0.04, 2), BLACK)
    sp.add(box((0.54, 0.64, 0.12), (0, yf + 1.22, 0.46), 0.04, 2), BLACK)
    sp.add(box((0.32, 0.18, 0.10), (0, yf + 1.66, 0.50), 0.04, 2), BLACK)
    sp.add(box((cw - 0.16, 0.20, 0.34), (0, yf + 0.86, zf + 0.60), 0.04, 2), DARK)
    sp.add(box((cw * 0.34, 0.012, 0.16), (-cw * 0.2, yf + 0.965, zf + 0.60), 0.002, 1), GLOWC)
    sp.add(box((cw * 0.22, 0.012, 0.16), (cw * 0.2, yf + 0.965, zf + 0.60), 0.002, 1), GLOWH)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.34, yf + 0.86, 0.10), (sx * 0.34, yf + 1.24, 0.02), 0.022, 0.018, 12), IRON)
        sp.add(sph(0.04, (sx * 0.34, yf + 1.26, 0.015), 12), BLACK)

    # ---- big shoulder blocks (the arms hang from these) + joint hubs
    for sx in (-1, 1):
        xa, xb = (sh_x - 0.10, sh_x + 0.28) if sx > 0 else (-(sh_x + 0.28), -(sh_x - 0.10))
        blk = side_ext([(-0.42 * D, yf + 0.30), (-0.46 * D, yf + 1.00), (-0.20 * D, yf + 1.26), (0.30 * D, yf + 1.26), (0.46 * D, yf + 0.96), (0.40 * D, yf + 0.30)], xa, xb, 0.05, 1)
        plated(sp, blk, SECONDARY, min_area=0.05)
        hub0 = sx * (sh_x + 0.20); hub1 = sx * (sh_x + 0.46)
        sp.add(cyl((hub0, yf + 0.78, 0), (hub1, yf + 0.78, 0), 0.21, 0.21, 28), IRON)
        sp.add(cyl((hub1, yf + 0.78, 0), (sx * (sh_x + 0.50), yf + 0.78, 0), 0.14, 0.14, 22), DARK)
        sp.add(bolts([(sx * (sh_x + 0.26), yf + 0.78 + 0.16 * math.sin(a), 0.16 * math.cos(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], (sx, 0, 0), 0.014, 0.014), DARK)
        sp.add(stripe((sx * (sh_x + 0.28), yf + 1.04, 0), (0.02, 0.07, 0.5 * D), 5), ACCENT) if False else None
        sp.add(box((0.02, 0.10, 0.6 * D), (sx * (sh_x + 0.285), yf + 1.10, 0.04), 0.004, 1), ACCENT)

    # ---- engine hump on the back
    eng = side_ext([(zb - 0.16, yf + 0.10), (zb + 0.06, yf + 0.30), (zb + 0.34, yf + 0.70), (zb + 0.34, yf + 1.16), (zb - 0.10, yf + 1.30)], -0.40 * W, 0.40 * W, 0.04, 1)
    plated(sp, eng, SECONDARY, min_area=0.05)
    sp.add(vents((0, yf + 0.74, zb + 0.35), 5, (0.56 * W, 0.04, 0.02), 0.10), BLACK)
    sp.add(box((0.42 * W, 0.045, 0.04), (0, yf + 1.05, zb + 0.35), 0.004, 1), GLOWH)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.30 * W, yf + 1.28, zb + 0.10), (sx * 0.30 * W, yf + 1.62, zb + 0.10), 0.055, 0.045, 14), DARK)      # exhaust stacks
        sp.add(cyl((sx * 0.30 * W, yf + 1.62, zb + 0.10), (sx * 0.30 * W, yf + 1.64, zb + 0.10), 0.06, 0.06, 14), IRON)
    # cable run from engine to the arms' hubs
    for sx in (-1, 1):
        sp.add(tube_path([(sx * 0.2 * W, yf + 1.0, zb + 0.30), (sx * 0.45 * W, yf + 1.08, zb + 0.12), (sx * (sh_x + 0.05), yf + 0.92, 0.18)], 0.016, 8), BLACK)

    # ---- style extras
    if style == "scout":
        sp.add(box((0.30, 0.30, 0.30), (0, H + 0.14, 0.52), 0.05, 2), SECONDARY)
        sp.add(cyl((0, H + 0.26, 0.52), (0, H + 0.85, 0.52), 0.012, 0.010, 8), IRON)
        sp.add(sph(0.025, (0, H + 0.86, 0.52), 8), GLOWR)
        for sx in (-1, 1):
            sp.add(side_ext([(zf + 0.1, yf + 0.5), (zf - 0.14, yf + 0.7), (zf + 0.2, yf + 0.9)], sx * W / 2 - 0.02 if sx > 0 else -W / 2 - 0.10, sx * W / 2 + 0.10 if sx > 0 else -W / 2 + 0.02, 0.02), ACCENT)
    if style == "frame":
        sp.add(side_ext([(zf + 0.62, H), (zf + 0.72, H + 0.14), (zb - 0.2, H + 0.14), (zb - 0.1, H)], -cw * 0.34, cw * 0.34, 0.02), SECONDARY)
        sp.add(box((W * 0.5, 0.12, 0.05), (0, 0.16, zf + 0.08), 0.01, 1), ACCENT)
    if style == "fortress":
        for sx in (-1, 1):
            plated(sp, box((0.16, 0.85, D * 0.64), (sx * (W / 2 + 0.52), yf + 0.62, 0.0), 0.04, 1), PRIMARY, min_area=0.05)
            sp.add(box((0.58, 0.22, 0.58), (sx * (cw / 2 - 0.10), H + 0.12, -0.30), 0.05, 2), SECONDARY)
        sp.add(box((cw + 0.50, 0.15, 0.24), (0, H - 0.20, zf + 0.02), 0.04, 2), SECONDARY)
        sp.add(bolts([(x, H - 0.20, zf - 0.11) for x in np.linspace(-cw / 2, cw / 2, 5)], (0, 0, -1), 0.028, 0.02), IRON)
        sp.add(side_ext([(zf - 0.14, 0.20), (zf - 0.36, 0.55), (zf - 0.08, 0.90)], -W * 0.42, W * 0.42, 0.03, 1), PRIMARY)
    return sp

def torsos():
    return [
        make_torso("torso_scout", "Scout Cab", 1.7, 1.7, 1.55, style="scout",
                   stats=dict(mass=3.0, armor=140, power=160, heatCap=100, sensor=1.2),
                   desc="Light and fast. Small reactor, great visibility."),
        make_torso("torso_frame", "Frame Cab", 2.1, 2.0, 1.70, style="frame",
                   stats=dict(mass=5.0, armor=300, power=260, heatCap=160, sensor=1.0),
                   desc="The all-rounder. Decent reactor and armour."),
        make_torso("torso_fortress", "Fortress Cab", 2.7, 2.4, 1.90, style="fortress",
                   stats=dict(mass=9.0, armor=620, power=420, heatCap=240, sensor=0.8),
                   desc="Thick armour, big reactor, slow."),
    ]

if __name__ == "__main__":
    for t in torsos():
        print(t.id, t.tris())
        preview_mesh(t.mesh(ao=False), f"pv_{t.id}.png", size=420)
