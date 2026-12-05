"""Torsos v2. Origin = hip joint centre, SDK space (front +Z). The pilot's eye is at (0, 1.55, -0.1); the
cockpit interior (assets/fx/cockpit_interior.glb) fills x +-0.85, y 0.19..2.13, z -0.9..0.95 around the
eye, so the shell stays outside that box and adds a slanted glass canopy where the windscreen is.
Head/roof/brow sockets are raised where the old roof was lower than the interior roof (scout, raider).
"""
import numpy as np

from mkit import M
from hskit import R_euler

ARM_X = dict(scout=1.42, frame=1.62, fortress=1.92, raider=1.52, hauler=1.82)
HEAD_Y = dict(scout=2.3, frame=2.3, fortress=2.5, raider=2.3, hauler=2.4)   # roof top == head socket height
INNER = 0.9                                                                  # shell starts outside the cockpit wall


def torso(style):
    ax = ARM_X[style]; top = HEAD_Y[style]
    k = M()
    W = ax - 0.28
    outer = W + 0.18
    cx = (INNER + outer) / 2; hx = (outer - INNER) / 2

    # ---- pelvis + hip ring -------------------------------------------------------------------------
    k.cyl((0, 0.04, 0), 0.8, 0.1, "steel", seg=28, bevel=0.02)
    k.loft([(0.06, 0, 0, 0.7, 0.72, 0.28), (0.12, 0, 0, W * 0.92, 0.98, 0.25), (0.2, 0, 0, W * 0.92, 0.98, 0.2)], "paint_secondary")
    k.light((0, 0.14, 0.99), (W * 0.9, 0.03, 0.02), "glow_cyan")

    with k.mirror():
        # ---- side shell: sculpted, bulges at the chest, stays outside the cockpit wall -------------
        k.loft([(0.2, cx, 0.0, hx * 0.8, 0.84, 0.3), (0.55, cx + 0.02, 0.0, hx * 0.95, 0.98, 0.36), (1.35, cx + 0.03, 0.0, hx, 1.0, 0.32),
                (1.85, cx + 0.0, -0.05, hx * 0.92, 0.88, 0.3), (top - 0.1, cx - 0.1, -0.1, hx * 0.7, 0.7, 0.24)], "paint_primary")
        k.slab((cx - 0.02, 0.45, 0.78), (hx * 1.9, 0.5, 0.3), "paint_secondary", 0.06, rx=-14)           # lower front quarter plate
        k.slab((cx + 0.02, 1.62, 0.9), (hx * 1.6, 0.55, 0.12), "paint_secondary", 0.04, rx=-24)          # chest flank plate
        k.slab((outer + 0.02, 1.15, 0.05), (0.07, 1.25, 1.2), "paint_secondary", 0.03)                  # applique plate
        k.slab((outer + 0.06, 1.15, 0.05), (0.03, 0.34, 0.8), "paint_accent", 0.01, occlude=False)      # stripe
        k.vent((outer + 0.05, 0.62, 0.55), 0.42, 0.34, 5, "rubber", R_euler(ry=90), 0.03)
        k.rivets([(outer + 0.06, 0.6 + 1.1 * i, -0.4 + 0.9 * j) for i in range(2) for j in range(2)], (1, 0, 0), 0.03)
        # shoulder housing (sticks out past the shell so the arm joint reads) + cap
        k.joint((ax - 0.2, 1.33, 0.0), 0.42, 0.4, "gunmetal", "x")
        # pauldron: layered plates over the shoulder joint
        k.loft([(1.7, ax - 0.12, 0.0, 0.34, 0.62, 0.22), (1.95, ax - 0.2, 0.0, 0.4, 0.58, 0.22), (2.12, ax - 0.3, 0.0, 0.3, 0.42, 0.18)], "paint_primary")
        k.slab((ax - 0.12, 1.84, 0.0), (0.76, 0.05, 1.05), "paint_accent", 0.01, occlude=False)
        k.slab((ax + 0.12, 1.56, 0.0), (0.12, 0.32, 0.9), "paint_secondary", 0.03)
        k.piston((ax - 0.45, 0.95, 0.3), (ax - 0.3, 1.5, 0.55), 0.05)

    # ---- roof ---------------------------------------------------------------------------------------
    k.loft([(2.12, 0, -0.1, W * 0.98, 0.78, 0.2), (top - 0.04, 0, -0.1, W * 0.9, 0.7, 0.24), (top, 0, -0.12, W * 0.72, 0.55, 0.22)], "paint_primary")
    k.slab((0, top + 0.03, -0.3), (0.85, 0.09, 0.8), "paint_secondary", 0.03)
    k.stripes((0, top + 0.085, -0.3), (0.75, 0.06), 6, R_euler(rx=90))
    k.slab((0, top - 0.05, 0.62), (W * 1.7, 0.09, 0.3), "paint_secondary", 0.03)                          # header brow

    # ---- rear reactor block + backpack plate (back socket at z -1.19) --------------------------------
    rb = 1.19
    k.loft([(0.25, 0, -1.04, W * 0.8, 0.16, 0.08), (1.1, 0, -1.04, W * 0.88, 0.16, 0.1), (top - 0.1, 0, -1.0, W * 0.78, 0.14, 0.1)], "paint_secondary")
    k.slab((0, 1.5, -rb + 0.03), (1.15, 1.05, 0.07), "gunmetal", 0.025, occlude=False)
    k.rivets([(sx * 0.5, 1.5 + sy * 0.4, -rb - 0.01) for sx in (-1, 1) for sy in (-1, 1)], (0, 0, -1), 0.03)
    for sx in (-1, 1):
        k.vent((sx * 0.75, 0.62, -rb - 0.02), 0.45, 0.5, 6, "rubber", R_euler(ry=180), 0.03)
        k.tube((sx * 0.35, top - 0.05, -0.85), (sx * 0.35, top + 0.34, -0.9), 0.07, "steel")
        k.cyl((sx * 0.35, top + 0.36, -0.9), 0.1, 0.06, "glow_hot", seg=14, bevel=0.01, occlude=False)

    # ---- front: chin armour + canopy ----------------------------------------------------------------
    k.loft([(0.1, 0, 1.12, W * 0.78, 0.17, 0.1), (0.7, 0, 1.08, W * 0.9, 0.17, 0.1), (1.32, 0, 1.0, W * 0.92, 0.17, 0.1)], "paint_primary")
    k.slab((0, 0.7, 1.26), (W * 1.1, 0.55, 0.05), "paint_secondary", 0.02, rx=-6)
    k.light((0, 0.2, 1.27), (W * 0.9, 0.04, 0.02), "glow_cyan")
    gl_len = float(np.hypot(0.72, 0.33)); ang = float(np.degrees(np.arctan2(0.33, 0.72)))
    k.slab((0, 1.76, 0.8), (1.6, gl_len, 0.03), "glass", 0.0, rx=-(90 - ang), occlude=False)
    for sx in (-1, 1):
        k.prism((sx * 0.8, 1.38, 0.97), (sx * 0.76, 2.12, 0.62), 0.1, 0.1, 0.1, 0.1, "paint_primary", 0.01)
    k.prism((0, 1.38, 1.0), (0, 1.4, 1.0), 1.62, 0.1, 1.62, 0.1, "paint_primary", 0.015)

    # ---- style --------------------------------------------------------------------------------------
    if style == "scout":
        k.slab((0, top + 0.12, 0.2), (0.5, 0.2, 0.45), "paint_secondary", 0.05, rx=10)
        k.light((0, top + 0.14, 0.45), (0.36, 0.05, 0.02), "glow_green")
        with k.mirror():
            k.prism((outer + 0.02, 1.0, -0.4), (outer + 0.16, 2.0, -1.0), 0.05, 0.5, 0.04, 0.5, "paint_accent", 0.01, side=(0, 0, 1))
    if style == "frame":
        with k.mirror():
            k.slab((outer + 0.25, 0.5, 0.4), (0.4, 0.55, 0.55), "gunmetal", 0.05)
            k.vent((outer + 0.46, 0.5, 0.4), 0.42, 0.4, 4, "steel", R_euler(ry=90), 0.02)
    if style == "fortress":
        k.slab((0, 0.95, 1.2), (W * 1.5, 0.95, 0.2), "paint_primary", 0.07, rx=-6)
        k.stripes((0, 0.95, 1.31), (W * 1.3, 0.22), 8, R_euler(rx=-6))
        with k.mirror():
            k.loft([(1.9, ax - 0.25, 0.0, 0.45, 0.7, 0.2), (2.1, ax - 0.3, 0.0, 0.42, 0.62, 0.2)], "paint_secondary")
            k.slab((outer + 0.12, 1.2, 0.0), (0.2, 1.6, 1.1), "paint_primary", 0.05)
            k.rivets([(outer + 0.23, 0.7 + i * 0.5, j * 0.4) for i in range(3) for j in (-1, 1)], (1, 0, 0), 0.035)
    if style == "raider":
        k.loft([(0.3, 0, 1.05, W * 0.8, 0.3, 0.12), (1.35, 0, 1.3, W * 0.3, 0.12, 0.05)], "paint_primary")
        with k.mirror():
            k.prism((outer - 0.1, 0.9, -0.6), (outer + 0.1, 2.2, -1.25), 0.45, 0.1, 0.25, 0.06, "paint_secondary", 0.02, side=(0, 0, 1))
            k.slab((outer + 0.17, 1.0, 0.72), (0.25, 0.4, 0.5), "gunmetal", 0.04)
            k.vent((outer + 0.3, 1.0, 0.72), 0.34, 0.32, 5, "rubber", R_euler(ry=90), 0.02)
    if style == "hauler":
        with k.mirror():
            k.slab((outer + 0.4, 1.25, -0.1), (0.7, 1.4, 1.5), "paint_secondary", 0.06)
            k.slab((outer + 0.4, 1.97, -0.1), (0.72, 0.08, 1.52), "paint_accent", 0.02)
            k.stripes((outer + 0.77, 1.25, -0.1), (1.3, 0.14), 6, R_euler(ry=90))
        k.cyl((0, 0.95, -1.6), 0.42, 1.2, "steel", axis="x", seg=22, bevel=0.03)
        k.cyl((0, 0.95, -1.6), 0.34, 1.25, "paint_primary", axis="x", seg=22, bevel=0.03)

    return k, dict(head_y=top)


def build_all(out_dir, ao=True):
    import os
    res = {}
    for style in ARM_X:
        k, meta = torso(style)
        k.sub_edge = 0.45; k.sub_depth = 2
        res[style] = k.build_part(os.path.join(out_dir, f"torso_{style}.glb"), f"torso_{style}", ao=ao, voxel=0.045, ao_scale=2.0)
    return res
