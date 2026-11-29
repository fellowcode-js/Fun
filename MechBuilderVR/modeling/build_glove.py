"""Pilot gloves with poseable fingers: assets/models/glove_{l,r}_i{0..3}_g{0..3}.glb

Hand frame (SDK space): the controller handle runs along +Y through the origin, +Z forward, the
right palm wraps it from the +X side. HandSystem places this frame on the controller (see
VrConfig.HAND_*). i = index curl level (trigger), g = middle/ring/pinky curl level (grip).

    python3 modeling/build_glove.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from hskit import box_uv  # noqa: E402
from sdfkit import capsule, rbox, cyl, smin, rot_y, polygonize, split_by_material, write_glb  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "models")
INDEX_LEVELS = [0.0, 0.33, 0.66, 1.0]
GRIP_LEVELS = [0.3, 0.53, 0.77, 1.0]

MATS = [
    dict(name="glove", color=(0.11, 0.115, 0.13, 1), metal=0.0, rough=0.8, tex="fabric", tex_size=128, tile=0.03),
    dict(name="plate", color=(0.42, 0.44, 0.48, 1), metal=0.85, rough=0.35, tex="gunmetal", tex_size=128, tile=0.08),
    dict(name="accent", color=(0.98, 0.45, 0.06, 1), metal=0.2, rough=0.5),
    dict(name="pad", color=(0.05, 0.05, 0.055, 1), metal=0.0, rough=0.9),
    dict(name="glow", color=(0.2, 0.9, 1.0, 1), metal=0.0, rough=0.4, emissive=(0.25, 1.6, 2.2)),
]
GLOVE, PLATE, ACCENT, PAD, GLOW = range(5)

# finger: knuckle y, segment lengths, base radius
FINGERS = {
    "index": (0.030, (0.044, 0.026, 0.021), 0.0098),
    "middle": (0.010, (0.048, 0.029, 0.022), 0.0102),
    "ring": (-0.010, (0.045, 0.027, 0.021), 0.0096),
    "pinky": (-0.029, (0.036, 0.021, 0.018), 0.0086),
}
KNUCKLE_X, KNUCKLE_Z = 0.028, 0.018
WRIST = np.array([0.036, -0.012, -0.078])


def finger_chain(y, lengths, curl, droop):
    p = np.array([KNUCKLE_X, y, KNUCKLE_Z])
    pts = [p]
    ang = 0.0
    bends = (8 + 80 * curl, 14 + 92 * curl, 10 + 62 * curl)
    for L, b in zip(lengths, bends):
        ang += b
        d = rot_y(-ang) @ np.array([0, 0, 1.0])
        d[1] -= droop
        d /= np.linalg.norm(d)
        p = p + d * L
        pts.append(p)
    return pts


def hand_field(index_curl, grip_curl):
    knuckle_mid = np.array([KNUCKLE_X, 0.0, KNUCKLE_Z])
    length_ax = knuckle_mid - WRIST; length_ax /= np.linalg.norm(length_ax)
    up = np.array([0, 1.0, 0]); up -= length_ax * (up @ length_ax); up /= np.linalg.norm(up)
    out_ax = np.cross(up, length_ax)  # points away from the handle (back of the hand)
    if out_ax[0] < 0:
        out_ax = -out_ax
    R = np.stack([out_ax, up, length_ax], 1)
    palm_c = (knuckle_mid + WRIST) / 2 + out_ax * 0.004

    chains = {}
    for name, (y, lens, r) in FINGERS.items():
        c = index_curl if name == "index" else grip_curl
        droop = {"index": -0.02, "middle": 0.0, "ring": 0.04, "pinky": 0.09}[name]
        chains[name] = (finger_chain(y, lens, c, droop), r)

    thumb = [np.array([0.030, 0.022, -0.040]), np.array([0.020, 0.044, -0.014]),
             np.array([0.008, 0.056, 0.008]), np.array([-0.002, 0.060, 0.028])]

    def field(p):
        parts = []
        d = rbox(p, palm_c, (0.017, 0.040, 0.050), 0.012, R)
        for name, (pts, r) in chains.items():
            for k in range(3):
                r0 = r * (1.0 - 0.1 * k); r1 = r * (0.9 - 0.1 * k)
                seg_d = capsule(p, pts[k], pts[k + 1], r0, r1)
                d = smin(d, seg_d, 0.006) if k == 0 else np.minimum(d, seg_d)
        for k in range(3):
            d = smin(d, capsule(p, thumb[k], thumb[k + 1], 0.012 - 0.0012 * k, 0.0105 - 0.0012 * k), 0.008)
        # wrist into cuff
        cuff_end = WRIST - length_ax * 0.05
        d = smin(d, capsule(p, WRIST, cuff_end, 0.025, 0.026), 0.012)  # rounded end, no open tube
        parts.append((d, GLOVE))
        # gauntlet cuff + accent band + status light
        parts.append((cyl(p, WRIST - length_ax * 0.035, length_ax, 0.0295, 0.014, 0.004), PAD))
        parts.append((cyl(p, WRIST - length_ax * 0.017, length_ax, 0.0305, 0.0035, 0.0015), ACCENT))
        parts.append((rbox(p, WRIST - length_ax * 0.035 + out_ax * 0.029, (0.003, 0.005, 0.009), 0.002, R), GLOW))
        # back-of-hand armour plate and knuckle guard
        parts.append((rbox(p, palm_c + out_ax * 0.0145 - length_ax * 0.006, (0.003, 0.03, 0.032), 0.0028, R), PLATE))
        kg = knuckle_mid + out_ax * 0.012 - length_ax * 0.002
        parts.append((capsule(p, kg + up * 0.036, kg - up * 0.034, 0.0075), PLATE))
        # armour on the first finger segments
        for name, (pts, r) in chains.items():
            a, b = pts[0], pts[1]
            seg = b - a; segl = np.linalg.norm(seg)
            side = np.cross(seg / segl, up); side = side if side @ out_ax > 0 else -side
            m = (a + b) / 2 + side * (r * 0.55) + (b - a) * 0.08
            parts.append((capsule(p, m - seg * 0.28, m + seg * 0.28, r * 0.62), PLATE))
        d_all = np.stack([q[0] for q in parts], 1)
        ids = np.array([q[1] for q in parts])
        best = d_all.argmin(1)
        return d_all.min(1), ids[best]

    return field


def build(side, ii, gi):
    f = hand_field(INDEX_LEVELS[ii], GRIP_LEVELS[gi])
    v, n, faces, mat_f = polygonize(f, (-0.06, -0.09, -0.175), (0.08, 0.095, 0.15), 0.0024)
    prims = [(pv, pn, pf, m) for m, (pv, pn, pf) in split_by_material(v, n, faces, mat_f, f, keep=0.2).items()]
    if side == "l":  # mirror the right glove
        prims = [(pv * [-1, 1, 1], pn * [-1, 1, 1], pf[:, ::-1], m) for pv, pn, pf, m in prims]
    out = []
    for pv, pn, pf, m in prims:
        if MATS[m].get("tex"):
            uv, tan = box_uv(pv, pn, MATS[m]["tile"])
            out.append((pv, pn, pf, m, None, uv, tan))
        else:
            out.append((pv, pn, pf, m))
    prims = out
    name = f"glove_{side}_i{ii}_g{gi}"
    tris = write_glb(os.path.join(OUT, name + ".glb"), prims, MATS, name)
    return name, tris


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for side in ("r", "l"):
        for ii in range(len(INDEX_LEVELS)):
            for gi in range(len(GRIP_LEVELS)):
                print(*build(side, ii, gi), flush=True)
