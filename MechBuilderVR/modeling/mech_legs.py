"""Legs v2. Origin = ground under the hip, hip socket at (0, h, 0); front +Z. Right leg authored, mirrored."""
import numpy as np

from mkit import M
from hskit import R_euler

HIP_H = dict(biped=2.75, heavy=2.45, tracks=1.0, quad=2.1, strider=3.1, hover=1.1)


def _hip_collar(k, h, w, d=0.62):
    k.cyl((0, h - 0.06, 0), 0.74, 0.1, "steel", seg=28, bevel=0.02)
    k.loft([(h - 0.14, 0, 0, w, d, 0.2), (h - 0.38, 0, 0, w * 0.9, d * 0.95, 0.2)], "paint_secondary")
    k.light((0, h - 0.24, d + 0.01), (w * 0.8, 0.03, 0.02), "glow_cyan")


def _foot(k, x, w, heel, toe, hgt=0.3, toes=3, rubber=True):
    L = toe - heel; cz = (toe + heel) / 2
    k.loft([(0.0, x, cz, w / 2, L / 2, 0.14), (hgt * 0.6, x, cz + 0.05, w / 2 * 0.98, L / 2 * 0.95, 0.12), (hgt, x, cz + 0.12, w / 2 * 0.8, L / 2 * 0.72, 0.1)], "paint_secondary")
    k.slab((x, 0.03, cz), (w * 0.96, 0.07, L * 0.98), "rubber", 0.02)
    for i in range(toes):
        tx = x + (i - (toes - 1) / 2) * (w / (toes + 0.6))
        k.prism((tx, 0.12, toe - 0.05), (tx, 0.05, toe + 0.2), 0.13, 0.12, 0.1, 0.07, "gunmetal", 0.015)
    k.slab((x, hgt + 0.01, cz + 0.2), (w * 0.5, 0.03, L * 0.35), "paint_accent", 0.01, occlude=False)


def biped(k, heavy=False):
    h = HIP_H["heavy" if heavy else "biped"]
    hx = 0.95 if heavy else 0.62
    tw = 0.62 if heavy else 0.5
    _hip_collar(k, h, hx + 0.3)
    with k.mirror():
        k.joint((hx, h - 0.32, 0.0), 0.3 if not heavy else 0.38, tw + 0.06, "gunmetal", "x")
        knee = (hx, h * 0.52 if not heavy else h * 0.48, 0.5 if not heavy else 0.38)
        ank = (hx, 0.45, -0.22 if not heavy else -0.1)
        k.prism((hx, h - 0.32, 0.0), knee, tw, 0.5, tw * 0.9, 0.44, "paint_primary", 0.05)                   # thigh
        k.slab((hx, (h + knee[1]) / 2 - 0.1, 0.33), (tw * 0.8, 0.75, 0.07), "paint_secondary", 0.02, rx=22)   # thigh plate
        k.joint(knee, 0.24 if not heavy else 0.32, tw + 0.06, "gunmetal", "x")
        k.loft([(knee[1] - 0.28, hx, knee[2] + 0.3, tw * 0.55, 0.16, 0.1), (knee[1] + 0.05, hx, knee[2] + 0.36, tw * 0.6, 0.2, 0.12), (knee[1] + 0.3, hx, knee[2] + 0.28, tw * 0.5, 0.16, 0.1)], "paint_primary")
        k.slab((hx + tw / 2 + 0.03, (h + knee[1]) / 2 - 0.15, 0.2), (0.07, 0.7, 0.4), "paint_secondary", 0.02, rx=18)   # outer thigh plate
        k.slab((hx - tw / 2 - 0.03, (h + knee[1]) / 2 - 0.15, 0.2), (0.07, 0.7, 0.4), "paint_secondary", 0.02, rx=18)
        k.prism(knee, ank, tw * 0.85, 0.46, tw * 0.62, 0.36, "paint_primary", 0.05)                           # shin
        k.slab((hx, (knee[1] + ank[1]) / 2 + 0.05, (knee[2] + ank[2]) / 2 + 0.23), (tw * 0.6, 0.6, 0.06), "paint_secondary", 0.02, rx=-14)
        k.piston((hx + 0.1, h - 0.45, -0.28), (hx + 0.1, knee[1] - 0.2, -0.3), 0.05)                                  # calf piston
        k.piston((hx - 0.12, knee[1] + 0.4, 0.0), (hx - 0.12, knee[1] + 0.05, knee[2] + 0.05), 0.04)
        k.joint(ank, 0.19 if not heavy else 0.25, tw * 0.7, "gunmetal", "x")
        _foot(k, hx, tw + (0.4 if heavy else 0.1), -0.55, 0.95 if not heavy else 1.0, 0.3, 3)
        k.cable([(hx + 0.2, h - 0.5, 0.15), (hx + 0.26, knee[1] + 0.4, 0.28), (hx + 0.24, knee[1] - 0.2, 0.3), (hx + 0.2, ank[1] + 0.1, 0.1)], 0.025)


def strider(k):
    h = HIP_H["strider"]; hx = 0.52
    _hip_collar(k, h, hx + 0.25, 0.5)
    with k.mirror():
        k.joint((hx, h - 0.3, 0), 0.3, 0.44, "gunmetal", "x")
        knee = (hx, 1.75, 0.65); ank = (hx, 0.55, -0.5)
        k.prism((hx, h - 0.3, 0.0), knee, 0.38, 0.36, 0.3, 0.3, "paint_primary", 0.04)
        k.joint(knee, 0.24, 0.42, "gunmetal", "x")
        k.prism(knee, ank, 0.3, 0.3, 0.2, 0.22, "paint_primary", 0.04)
        k.slab((hx, 1.1, 0.14), (0.26, 0.7, 0.05), "paint_secondary", 0.02, rx=-30)
        k.tube((hx + 0.12, 2.6, -0.1), (hx + 0.12, 1.1, -0.45), 0.07, "steel")
        k.piston((hx - 0.16, 2.45, 0.12), (hx - 0.16, 1.85, 0.6), 0.04)
        k.joint(ank, 0.18, 0.3, "gunmetal", "x")
        k.prism(ank, (hx, 0.2, 0.55), 0.22, 0.2, 0.22, 0.14, "paint_secondary", 0.03)
        _foot(k, hx, 0.42, -0.35, 0.85, 0.22, 3)
        k.cable([(hx + 0.2, h - 0.4, 0.1), (hx + 0.26, 1.6, 0.4), (hx + 0.2, 0.7, -0.2)], 0.02)


def tracks(k):
    h = HIP_H["tracks"]
    _hip_collar(k, h, 1.0, 0.7)
    k.loft([(0.45, 0, 0, 1.1, 1.0, 0.3), (h - 0.14, 0, 0, 1.0, 0.9, 0.25)], "paint_secondary")          # chassis
    k.slab((0, 0.7, 1.02), (1.5, 0.5, 0.06), "paint_primary", 0.02, rx=-10)
    with k.mirror():
        tx = 1.1
        L = 3.0; r = 0.5
        # belt: stadium hull + tread blocks
        pts = []
        for ang in np.linspace(-np.pi / 2, np.pi / 2, 9):
            for sgn in (-1, 1):
                for dx in (-0.4, 0.4):
                    pts.append((tx + dx, 0.5 + r * np.cos(ang), sgn * (L / 2 - r) + sgn * r * np.sin(ang) * 1.0))
        k.hull(np.array(pts), "rubber")
        for i in range(30):
            a = 2 * np.pi * i / 30
            # perimeter of the stadium
            per = 2 * (L - 2 * r) + 2 * np.pi * r
            s = per * i / 30
            if s < L - 2 * r:   y, z, rot = 0.0, -(L / 2 - r) + s, 0
            elif s < L - 2 * r + np.pi * r: t = (s - (L - 2 * r)) / r; y, z, rot = r - r * np.cos(t), (L / 2 - r) + r * np.sin(t), np.degrees(t)
            elif s < 2 * (L - 2 * r) + np.pi * r: u = s - (L - 2 * r) - np.pi * r; y, z, rot = 2 * r, (L / 2 - r) - u, 180
            else: t = (s - 2 * (L - 2 * r) - np.pi * r) / r; y, z, rot = r + r * np.cos(t), -(L / 2 - r) - r * np.sin(t), 180 + np.degrees(t)
            k.slab((tx, y + 0.02, z), (0.86, 0.1, 0.26), "gunmetal", 0.015, rx=rot, occlude=False)
        for z in (-1.0, -0.4, 0.2, 0.8):
            k.cyl((tx + 0.43, 0.5, z), 0.3, 0.06, "steel", axis="x", seg=18, bevel=0.01)
            k.cyl((tx + 0.47, 0.5, z), 0.1, 0.05, "glow_cyan", axis="x", seg=12, bevel=0.005, occlude=False)
        k.cyl((tx + 0.43, 0.5, 1.0), 0.42, 0.06, "paint_accent", axis="x", seg=22, bevel=0.01)
        k.slab((tx + 0.05, 1.0, 0.0), (0.95, 0.12, 2.4), "paint_primary", 0.04)                         # fender
        k.slab((tx + 0.45, 0.82, 0.0), (0.05, 0.5, 2.2), "paint_secondary", 0.02)                      # skirt


def quad(k):
    h = HIP_H["quad"]
    _hip_collar(k, h, 1.05, 0.9)
    k.loft([(h - 0.4, 0, 0, 1.2, 1.1, 0.35), (h - 0.2, 0, 0, 1.05, 1.0, 0.3)], "paint_secondary")
    for sz in (-1, 1):
        with k.mirror():
            hip = (1.05, h - 0.3, sz * 0.9)
            knee = (1.9, 1.9, sz * 1.25)
            foot = (2.3, 0.15, sz * 1.55)
            k.joint(hip, 0.3, 0.4, "gunmetal", "z")
            k.prism(hip, knee, 0.44, 0.4, 0.36, 0.34, "paint_primary", 0.04, side=(0, 0, 1))
            k.joint(knee, 0.27, 0.42, "gunmetal", "z")
            k.prism(knee, foot, 0.34, 0.3, 0.2, 0.2, "paint_primary", 0.04, side=(0, 0, 1))
            k.piston((hip[0] + 0.2, hip[1] + 0.1, hip[2]), (knee[0] - 0.1, knee[1] - 0.25, knee[2] - sz * 0.1), 0.045)
            k.cyl((foot[0], 0.1, foot[2]), 0.3, 0.2, "paint_secondary", seg=16, bevel=0.03)
            k.cyl((foot[0], 0.015, foot[2]), 0.34, 0.05, "rubber", seg=16, bevel=0.01)


def hover(k):
    h = HIP_H["hover"]
    _hip_collar(k, h, 1.0, 0.8)
    k.loft([(0.45, 0, 0, 1.35, 1.35, 0.55), (0.78, 0, 0, 1.5, 1.5, 0.6), (h - 0.14, 0, 0, 1.05, 1.0, 0.4)], "paint_secondary")
    k.cyl((0, 0.45, 0), 1.2, 0.08, "glow_cyan", seg=32, bevel=0.01, occlude=False)
    for sx in (-1, 1):
        for sz in (-1, 1):
            p = (sx * 1.25, 0.55, sz * 1.25)
            k.loft([(0.3, p[0], p[2], 0.42, 0.42, 0.18), (0.75, p[0], p[2], 0.35, 0.35, 0.14)], "paint_primary")
            k.cyl((p[0], 0.28, p[2]), 0.36, 0.06, "gunmetal", seg=20, bevel=0.01)
            k.cyl((p[0], 0.2, p[2]), 0.3, 0.05, "glow_cyan", seg=20, bevel=0.005, occlude=False)
            k.tube((p[0] * 0.6, 0.75, p[2] * 0.6), (p[0], 0.7, p[2]), 0.07, "steel")
    k.stripes((0, 0.7, 1.52), (1.4, 0.16), 8, R_euler(rx=0))


LEGS = dict(legs_biped=lambda k: biped(k), legs_heavy=lambda k: biped(k, True), legs_tracks=tracks, legs_quad=quad,
            legs_strider=strider, legs_hover=hover)


def build_all(out_dir, ao=True, only=None):
    import os
    res = {}
    for name, fn in LEGS.items():
        if only and name not in only:
            continue
        k = M(); fn(k)
        k.sub_edge = 0.45; k.sub_depth = 2
        res[name] = k.build_part(os.path.join(out_dir, name + ".glb"), name, ao=ao, voxel=0.05, ao_scale=2.0)
    return res
