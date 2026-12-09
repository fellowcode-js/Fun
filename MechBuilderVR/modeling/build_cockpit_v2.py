"""Cockpit interior v2 -> assets/fx/cockpit_interior.glb

Origin = the pilot's eye point (MechAssembler.seatLocal). +Z forward, +Y up, metres, SDK space.
The desk top sits at y = -0.50 because that is where cockpit controls are placed (mech/Controls.kt),
spanning x -0.52..0.52, z 0.22..0.78. paint_* materials take the mech's paint scheme at runtime.

    python3 modeling/build_cockpit_v2.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from hskit import Kit, R_euler  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "fx", "cockpit_interior.glb")

MATS = [
    # painted armour: near-white textures so the mech's paint (baseColorFactor) shows through
    dict(name="paint_primary", color=(0.97, 0.44, 0.06, 1), metal=0.3, rough=0.5, tex="panel_paint", tile=0.7),
    dict(name="paint_secondary", color=(0.17, 0.19, 0.23, 1), metal=0.3, rough=0.55, tex="panel_paint", tile=0.7),
    dict(name="paint_accent", color=(0.98, 0.80, 0.10, 1), metal=0.3, rough=0.5, tex="panel_paint", tile=0.5),
    dict(name="gunmetal", color=(0.12, 0.13, 0.15, 1), metal=0.8, rough=0.45, tex="gunmetal", tile=0.45),
    dict(name="steel", color=(0.62, 0.64, 0.68, 1), metal=0.9, rough=0.35, tex="gunmetal", tile=0.3),
    dict(name="rubber", color=(0.06, 0.06, 0.065, 1), metal=0.0, rough=0.9, tex="rubber", tile=0.25),
    dict(name="cushion", color=(0.13, 0.10, 0.09, 1), metal=0.0, rough=0.7, tex="cushion", tile=0.32),
    dict(name="grating", color=(0.30, 0.31, 0.33, 1), metal=0.8, rough=0.5, tex="grating", tile=0.36),
    dict(name="hazard_black", color=(0.04, 0.04, 0.04, 1), metal=0.2, rough=0.6, tex="panel_paint", tile=0.4),
    dict(name="hazard_yellow", color=(0.95, 0.72, 0.05, 1), metal=0.2, rough=0.55, tex="panel_paint", tile=0.4),
    dict(name="deskmat", color=(0.09, 0.095, 0.105, 1), metal=0.7, rough=0.55, noao=True, tex="diamond_plate", tile=0.34, bump=0.7),
    dict(name="guide", color=(0.15, 0.3, 0.35, 1), metal=0.0, rough=0.5, emissive=(0.05, 0.16, 0.2)),
    dict(name="screen_dark", color=(0.01, 0.025, 0.035, 1), metal=0.0, rough=0.15),
    dict(name="glow_cyan", color=(0.3, 0.95, 1.0, 1), emissive=(0.6, 2.4, 2.8)),
    dict(name="glow_hot", color=(1.0, 0.55, 0.15, 1), emissive=(2.6, 1.2, 0.3)),
    dict(name="glow_red", color=(1.0, 0.15, 0.1, 1), emissive=(2.6, 0.3, 0.2)),
    dict(name="glow_green", color=(0.3, 1.0, 0.4, 1), emissive=(0.5, 2.4, 0.7)),
    dict(name="screen_ui", color=(0.35, 0.9, 1.0, 1), emissive=(0.35, 1.0, 1.2)),
]

DESK_Y = -0.50
FLOOR_Y = -1.30
ROOF_Y = 0.52


def screen(k, c, w, h, R, content=0):
    """A bezelled monitor whose face points along R's +Z (toward the pilot when R faces back)."""
    k.box(c, (w + 0.04, h + 0.04, 0.035), "gunmetal", 0.008, R)
    off = R @ np.array([0, 0, -0.019])
    k.box(np.add(c, off), (w, h, 0.004), "screen_dark", 0.0, R, occlude=False)
    face = np.add(c, R @ np.array([0, 0, -0.0215]))
    rng = np.random.default_rng(content)
    if content % 3 == 0:  # bar graph
        for i in range(7):
            bh = h * (0.15 + 0.6 * rng.random())
            k.box(np.add(face, R @ np.array([-w * 0.38 + i * w * 0.125, -h * 0.4 + bh / 2, 0])), (w * 0.07, bh, 0.002), "screen_ui", 0.0, R, False)
    elif content % 3 == 1:  # radar rings
        for rr in (0.18, 0.32, 0.45):
            seg = 28
            for j in range(seg):
                a0 = 2 * np.pi * j / seg; a1 = 2 * np.pi * (j + 0.6) / seg
                p0 = np.array([np.cos(a0), np.sin(a0), 0]) * rr * min(w, h); p1 = np.array([np.cos(a1), np.sin(a1), 0]) * rr * min(w, h)
                m = (p0 + p1) / 2; L = np.linalg.norm(p1 - p0)
                ang = np.degrees(np.arctan2(p1[1] - p0[1], p1[0] - p0[0]))
                k.box(np.add(face, R @ m), (L, 0.003, 0.002), "screen_ui", 0.0, R @ R_euler(rz=ang), False)
        k.box(face, (0.012, 0.012, 0.002), "glow_hot", 0.0, R, False)
    else:  # text lines
        for i in range(6):
            lw = w * (0.35 + 0.5 * rng.random())
            k.box(np.add(face, R @ np.array([-w * 0.42 + lw / 2, h * 0.36 - i * h * 0.14, 0])), (lw, h * 0.045, 0.002), "screen_ui", 0.0, R, False)
    # top status strip
    k.box(np.add(face, R @ np.array([0, h * 0.47, 0])), (w * 0.96, h * 0.03, 0.002), "glow_hot" if content % 2 else "screen_ui", 0.0, R, False)


def build():
    k = Kit(MATS)

    # ---- floor: frame + grating ------------------------------------------------------------------
    k.box((0, FLOOR_Y - 0.03, 0.1), (1.62, 0.06, 1.9), "gunmetal", 0.01)
    k.box((0, FLOOR_Y + 0.006, 0.1), (1.36, 0.012, 1.8), "grating", 0.003)
    for z in (-0.6, 0.0, 0.6):  # cross beams under the grating
        k.box((0, FLOOR_Y + 0.016, z), (1.4, 0.02, 0.05), "gunmetal", 0.005)
    for x in (-0.72, 0.72):
        k.box((x, FLOOR_Y + 0.02, 0.1), (0.08, 0.05, 1.86), "paint_secondary", 0.008)
        k.box((x * 0.94, FLOOR_Y + 0.05, 0.1), (0.012, 0.01, 1.8), "glow_cyan", 0.0, occlude=False)
    # pedals
    for x in (-0.16, 0.16):
        k.box((x, FLOOR_Y + 0.07, 0.62), (0.11, 0.025, 0.24), "rubber", 0.006, R_euler(rx=-28))
        k.box((x, FLOOR_Y + 0.03, 0.55), (0.06, 0.05, 0.1), "steel", 0.006)

    # ---- seat: bucket seat with bolsters, winged backrest, rounded headrest ---------------------------
    k.box((0, -0.81, -0.12), (0.44, 0.08, 0.46), "cushion", 0.035)                       # pan
    for sx in (-1, 1):                                                                   # thigh bolsters
        k.wedge((sx * 0.235, -0.765, -0.12), (0.07, 0.12, 0.46), "cushion", 0.6, 0.0, 0.02)
    k.box((0, -0.875, -0.14), (0.54, 0.05, 0.54), "paint_primary", 0.012)               # shell under the pan
    k.box((0, -0.86, 0.12), (0.5, 0.06, 0.04), "paint_primary", 0.012)                   # front lip
    k.cyl((0, -1.06, -0.16), 0.055, 0.34, "steel", seg=20)                                # post
    k.cyl((0, -1.06, -0.16), 0.075, 0.08, "rubber", seg=20)                               # gaiter
    k.box((0, FLOOR_Y + 0.03, -0.16), (0.46, 0.05, 0.46), "gunmetal", 0.012)
    for sx in (-1, 1):
        k.box((sx * 0.2, FLOOR_Y + 0.06, -0.16), (0.04, 0.02, 0.4), "steel", 0.004)       # rails
    sb = R_euler(rx=-14)
    k.box((0, -0.42, -0.42), (0.34, 0.66, 0.08), "cushion", 0.035, sb)                    # back centre
    for sx in (-1, 1):                                                                    # back wings, angled in
        wing = sb @ R_euler(ry=sx * 22)
        k.box((sx * 0.205, -0.42, -0.40), (0.11, 0.64, 0.09), "cushion", 0.03, wing)
    k.box((0, -0.40, -0.495), (0.58, 0.76, 0.05), "paint_primary", 0.015, sb)            # shell
    for sx in (-1, 1):
        k.box((sx * 0.3, -0.40, -0.47), (0.03, 0.74, 0.1), "paint_primary", 0.01, sb @ R_euler(ry=sx * 22))
    k.cyl((0, 0.08, -0.40), 0.11, 0.28, "cushion", axis="x", seg=20, bevel=0.03)         # headrest roll
    k.box((0, 0.08, -0.48), (0.3, 0.2, 0.04), "paint_primary", 0.01, R_euler(rx=-8))
    for sx in (-1, 1):                                                                    # harness slots + straps
        k.box((sx * 0.11, -0.06, -0.455), (0.07, 0.025, 0.06), "gunmetal", 0.006, sb)
        k.box((sx * 0.11, -0.22, -0.385), (0.05, 0.3, 0.008), "hazard_yellow", 0.003, sb)

    # ---- armrest consoles ---------------------------------------------------------------------------
    for sx in (-1, 1):
        x = sx * 0.43
        k.box((x, -0.62, -0.02), (0.18, 0.14, 0.56), "paint_secondary", 0.015)
        k.box((x, -0.545, -0.02), (0.16, 0.012, 0.52), "gunmetal", 0.004)
        k.box((x, -0.90, -0.02), (0.14, 0.62, 0.42), "gunmetal", 0.01)
        for i in range(3):
            for j in range(2):
                col = ["glow_green", "glow_hot", "glow_red"][i]
                k.box((x - 0.035 + j * 0.07, -0.533, -0.18 + i * 0.07), (0.04, 0.012, 0.04), "rubber", 0.004)
                k.box((x - 0.035 + j * 0.07, -0.526, -0.18 + i * 0.07), (0.022, 0.004, 0.022), col, 0.0, occlude=False)
        k.box((x + sx * 0.088, -0.56, -0.02), (0.006, 0.02, 0.5), "glow_cyan", 0.0, occlude=False)
        k.cyl((x, -0.53, 0.14), 0.026, 0.02, "steel", seg=18)            # dial
        k.cyl((x, -0.515, 0.14), 0.018, 0.02, "rubber", seg=18)

    # ---- main desk (controls go on top, y = -0.50) --------------------------------------------------
    k.box((0, DESK_Y - 0.025, 0.50), (1.06, 0.05, 0.58), "paint_secondary", 0.012)
    k.box((0, DESK_Y - 0.0025, 0.50), (0.98, 0.006, 0.50), "deskmat", 0.002)        # work surface inset
    k.box((0, DESK_Y - 0.035, 0.205), (1.06, 0.03, 0.02), "paint_accent", 0.006)      # front lip
    k.box((0, DESK_Y - 0.054, 0.215), (0.9, 0.006, 0.006), "glow_cyan", 0.0, occlude=False)
    # grid marks on the work surface (control placement guides)
    for i in range(1, 6):
        k.box((-0.49 + i * 0.163, DESK_Y + 0.0006, 0.50), (0.003, 0.001, 0.48), "guide", 0.0, occlude=False)
    # desk body down to the floor, with knee space
    for sx in (-1, 1):
        k.box((sx * 0.46, (DESK_Y + FLOOR_Y) / 2, 0.52), (0.12, DESK_Y - FLOOR_Y - 0.06, 0.5), "gunmetal", 0.012)
        for i in range(4):
            k.box((sx * 0.402, -0.72 - i * 0.1, 0.52), (0.006, 0.05, 0.38), "rubber", 0.002)
    k.box((0, -0.62, 0.74), (0.82, 0.2, 0.06), "gunmetal", 0.01)

    # ---- dash: angled instrument wall beyond the desk ------------------------------------------------
    tilt = R_euler(rx=32)  # screen faces (local -Z) point back at the pilot and up
    k.box((0, -0.34, 0.83), (1.12, 0.34, 0.08), "paint_secondary", 0.015, tilt)
    screen(k, (0.0, -0.33, 0.80), 0.36, 0.22, tilt, content=1)
    screen(k, (-0.34, -0.34, 0.80), 0.24, 0.17, tilt @ R_euler(ry=-12), content=0)
    screen(k, (0.34, -0.34, 0.80), 0.24, 0.17, tilt @ R_euler(ry=12), content=2)
    for i in range(8):  # button row under the screens
        x = -0.35 + i * 0.1
        k.box((x, -0.47, 0.775), (0.05, 0.03, 0.02), "rubber", 0.004, tilt)
        k.box((x, -0.47, 0.763), (0.03, 0.016, 0.004), ["glow_cyan", "glow_hot", "glow_green", "glow_cyan"][i % 4], 0.0, tilt, False)
    # hazard sill
    for i in range(14):
        k.box((-0.585 + i * 0.09, -0.155, 0.89), (0.09, 0.03, 0.03), "hazard_yellow" if i % 2 == 0 else "hazard_black", 0.0)

    # ---- canopy frame: front window stays open --------------------------------------------------------
    k.box((0, -0.15, 0.91), (1.5, 0.06, 0.1), "paint_primary", 0.012)                   # sill
    k.box((0, ROOF_Y - 0.05, 0.62), (1.5, 0.08, 0.12), "paint_primary", 0.012)          # header
    for sx in (-1, 1):
        # A-pillars from sill corner up to the header, leaning back
        p0 = np.array([sx * 0.72, -0.15, 0.91]); p1 = np.array([sx * 0.70, ROOF_Y - 0.05, 0.62])
        d = p1 - p0; L = np.linalg.norm(d); ang = np.degrees(np.arctan2(d[2], d[1]))
        k.box((p0 + p1) / 2, (0.08, L, 0.1), "paint_primary", 0.012, R_euler(rx=ang))
        k.bolts([(p0 + p1) / 2 + np.array([-sx * 0.041, (L * 0.3) * np.cos(np.radians(ang)), 0]) * 1.0], (-sx, 0, 0))
        # side window frames
        k.box((sx * 0.78, 0.02, 0.2), (0.06, 0.06, 1.1), "paint_secondary", 0.01)
        k.box((sx * 0.78, ROOF_Y - 0.05, 0.1), (0.06, 0.06, 1.1), "paint_secondary", 0.01)
        for z in (-0.3, 0.25):
            k.box((sx * 0.78, (0.02 + ROOF_Y) / 2, z), (0.05, ROOF_Y - 0.02, 0.05), "paint_secondary", 0.008)

    # ---- side walls ---------------------------------------------------------------------------------
    for sx in (-1, 1):
        x = sx * 0.8
        k.box((x, (FLOOR_Y + 0.0) / 2, 0.15), (0.06, -FLOOR_Y, 1.75), "paint_secondary", 0.012)
        for i in range(6):  # ribs
            z = -0.6 + i * 0.3
            k.box((x - sx * 0.04, (FLOOR_Y + 0.0) / 2, z), (0.04, -FLOOR_Y - 0.04, 0.05), "gunmetal", 0.008)
        # pipes along the wall
        k.tube((x - sx * 0.07, -0.06, -0.7), (x - sx * 0.07, -0.06, 0.85), 0.018, "steel")
        k.tube((x - sx * 0.085, -0.10, -0.7), (x - sx * 0.085, -0.10, 0.85), 0.011, "paint_accent")
        # inset panels, vents and a stencil plate break up the wall
        for i, z in enumerate((-0.45, -0.15, 0.4)):
            k.box((x - sx * 0.036, -0.62, z), (0.012, 0.42, 0.24), "gunmetal", 0.006)
            for j in range(5):
                k.box((x - sx * 0.044, -0.74 + j * 0.05, z), (0.006, 0.018, 0.18), "rubber", 0.002)
            k.bolts([(x - sx * 0.043, -0.62 + dy, z + dz) for dy in (-0.19, 0.19) for dz in (-0.1, 0.1)], (-sx, 0, 0))
        k.box((x - sx * 0.036, -0.32, 0.62), (0.008, 0.05, 0.2), "hazard_yellow", 0.003)
        k.tube((x - sx * 0.07, -1.05, -0.7), (x - sx * 0.07, -1.05, 0.85), 0.025, "rubber")
        # wall screen
        R = R_euler(ry=sx * 90)  # face points into the cabin
        screen(k, (x - sx * 0.065, -0.28, -0.02), 0.26, 0.15, R, content=3 + (sx > 0))
        # light strip
        k.box((x - sx * 0.045, 0.0, 0.15), (0.008, 0.012, 1.5), "glow_cyan", 0.0, occlude=False)

    # ---- roof + overhead panel ------------------------------------------------------------------------
    k.box((0, ROOF_Y + 0.03, 0.0), (1.62, 0.06, 1.3), "paint_secondary", 0.012)
    for i in range(5):
        k.box((0, ROOF_Y - 0.005, -0.5 + i * 0.25), (1.5, 0.025, 0.04), "gunmetal", 0.006)
    ov = R_euler(rx=28)
    k.box((0, ROOF_Y - 0.08, 0.30), (0.62, 0.07, 0.28), "gunmetal", 0.012, ov)
    for i in range(6):
        x = -0.24 + i * 0.096
        k.box((x, ROOF_Y - 0.125, 0.30), (0.03, 0.018, 0.05), "steel", 0.004, ov @ R_euler(rx=20 if i % 2 else -20))
        k.box((x, ROOF_Y - 0.118, 0.395), (0.016, 0.004, 0.016), "glow_red" if i == 0 else "glow_green", 0.0, ov, False)
    k.box((0, ROOF_Y - 0.01, -0.25), (0.5, 0.012, 0.08), "glow_hot", 0.0, occlude=False)      # dome light

    # ---- rear bulkhead -------------------------------------------------------------------------------
    k.box((0, (FLOOR_Y + ROOF_Y) / 2, -0.78), (1.62, ROOF_Y - FLOOR_Y, 0.06), "paint_secondary", 0.012)
    for sx in (-1, 1):
        k.box((sx * 0.55, -0.3, -0.73), (0.32, 0.5, 0.05), "gunmetal", 0.01)
        for i in range(5):
            k.box((sx * 0.55, -0.48 + i * 0.09, -0.70), (0.26, 0.02, 0.02), "rubber", 0.004)
        k.box((sx * 0.55, 0.05, -0.705), (0.2, 0.06, 0.01), "hazard_yellow", 0.004)
    k.cyl((0, 0.32, -0.72), 0.06, 0.04, "glow_cyan", axis="z", seg=24)

    return k


if __name__ == "__main__":
    k = build()
    k.sub_edge = 0.5; k.sub_depth = 1
    tris = k.build(OUT, "cockpit_interior")
    print("cockpit_interior tris", tris)
