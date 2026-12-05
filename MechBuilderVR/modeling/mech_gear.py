"""Arms, heads, weapons, shoulders, backpacks and accessories v2. SDK space (front +Z), origins:
 arm = shoulder joint (hand socket reported in META), weapon = grip (barrel along +Z), head = neck,
 shoulder = socket on the torso top, back = mount plate (extends toward -Z), accessory = base.
Each builder returns (kit, meta) where meta holds sockets/muzzles in SDK space (build_mechs_v2 converts).
"""
import numpy as np

from mkit import M
from hskit import R_euler


def _ret(k, **meta):
    return k, meta


# ===================================================================================== arms
def arm(style):
    k = M()
    cfg = dict(std=(0.46, 0.4, 1.25), heavy=(0.84, 0.62, 1.2), light=(0.34, 0.3, 1.35), claw=(0.5, 0.42, 1.25), piston=(0.9, 0.62, 1.1))[style]
    w, d, L = cfg
    k.sphere((0, -0.02, 0), 0.3 + (0.08 if style in ("heavy", "piston") else 0), "gunmetal", seg=12)
    k.joint((0, 0, 0), 0.2, w + 0.1, "gunmetal", "x", cap=False)
    elbow = (0, -0.88 if style != "light" else -0.95, -0.12)
    wrist = (0, -L + 0.0, 0.52)
    hand_y = {"std": -1.495, "heavy": -1.436, "light": -1.613, "claw": -1.495, "piston": -1.318}[style]
    k.prism((0, -0.12, 0.0), elbow, w, d, w * 0.88, d * 0.9, "paint_primary", 0.05)                       # upper arm
    k.slab((0, -0.45, -0.17), (w * 0.8, 0.6, 0.07), "paint_secondary", 0.02, rx=8)                          # back plate
    k.joint(elbow, 0.2 if style != "heavy" else 0.28, w + 0.06, "gunmetal", "x")
    fore_end = (0, hand_y + 0.2, 0.7)
    k.prism(elbow, fore_end, w * 0.9, d * 1.02, w * 0.7, d * 0.78, "paint_primary", 0.05)                  # forearm
    k.slab((0, -1.0, 0.18), (w * 0.7, 0.6, 0.06), "paint_secondary", 0.02, rx=-34)
    k.piston((w / 2 + 0.05, -0.1, -0.1), (w / 2 + 0.05, -0.95, 0.1), 0.04)
    k.cable([(-w / 2 - 0.04, -0.1, -0.05), (-w / 2 - 0.08, -0.85, -0.12), (-w / 2 - 0.05, -1.1, 0.3)], 0.022)
    hand = (0, hand_y, 0.82)
    if style == "claw":
        for sx in (-1, 0, 1):
            k.prism((sx * 0.14, hand_y + 0.05, 0.75), (sx * 0.17, hand_y - 0.05, 1.3), 0.1, 0.12, 0.05, 0.06, "steel", 0.01)
        k.slab((0, hand_y + 0.05, 0.72), (0.5, 0.26, 0.3), "gunmetal", 0.03)
    elif style == "piston":
        k.piston((0.3, -0.5, 0.0), (0.3, hand_y + 0.15, 0.75), 0.07)
        k.piston((-0.3, -0.5, 0.0), (-0.3, hand_y + 0.15, 0.75), 0.07)
        k.slab((0, hand_y + 0.05, 0.75), (0.7, 0.34, 0.4), "gunmetal", 0.04)
    else:
        k.slab((0, hand_y + 0.04, 0.78), (w * 0.8, 0.3, 0.4), "gunmetal", 0.04)
        k.slab((0, hand_y + 0.19, 0.78), (w * 0.84, 0.05, 0.42), "paint_accent", 0.01, occlude=False)
    k.light((w / 2 + 0.02, -0.92, -0.1), (0.015, 0.1, 0.05), "glow_cyan")
    return _ret(k, hand=hand)


# ===================================================================================== heads
def head(style):
    k = M()
    k.cyl((0, 0.06, 0), 0.26, 0.12, "steel", seg=18, bevel=0.015)
    if style == "dome":
        k.sphere((0, 0.3, 0), 0.34, "paint_primary", (1, 0.9, 1), cut=0.0)
        k.slab((0, 0.38, 0.28), (0.5, 0.1, 0.12), "glass", 0.0, rx=-8, occlude=False)
        k.light((0, 0.38, 0.31), (0.46, 0.04, 0.02), "glow_cyan")
        k.joint((0.34, 0.3, 0), 0.07, 0.06, "steel", "x", cap=False)
    elif style == "visor":
        k.loft([(0.12, 0, 0, 0.34, 0.34, 0.14), (0.45, 0, 0.02, 0.4, 0.38, 0.16), (0.68, 0, 0.0, 0.3, 0.3, 0.12)], "paint_primary")
        k.slab((0, 0.4, 0.37), (0.62, 0.14, 0.05), "glass", 0.01, rx=-6, occlude=False)
        k.light((0, 0.4, 0.4), (0.58, 0.07, 0.02), "glow_hot")
        k.slab((0, 0.66, 0.1), (0.5, 0.06, 0.4), "paint_secondary", 0.02)
    elif style == "twin":
        k.loft([(0.1, 0, 0, 0.3, 0.3, 0.1), (0.45, 0, 0.05, 0.34, 0.34, 0.12)], "paint_primary")
        for sx in (-1, 1):
            k.cyl((sx * 0.17, 0.32, 0.4), 0.11, 0.18, "gunmetal", axis="z", seg=16, bevel=0.01)
            k.cyl((sx * 0.17, 0.32, 0.5), 0.075, 0.03, "glow_red", axis="z", seg=14, bevel=0.003, occlude=False)
        k.slab((0, 0.52, 0.2), (0.5, 0.06, 0.4), "paint_secondary", 0.02)
    elif style == "radar":
        k.loft([(0.1, 0, 0, 0.3, 0.28, 0.1), (0.4, 0, 0, 0.26, 0.24, 0.1)], "paint_primary")
        k.tube((0, 0.4, 0), (0, 0.8, 0), 0.04, "steel")
        k.slab((0, 0.95, 0), (0.64, 0.36, 0.05), "steel", 0.015, rx=-65)
        k.cyl((0, 0.82, 0.05), 0.05, 0.1, "glow_cyan", axis="z", seg=10, bevel=0.005, occlude=False)
        k.cyl((0, 1.07, 0), 0.025, 0.1, "steel", seg=8, bevel=0.003)
    elif style == "cyclops":
        k.loft([(0.1, 0, 0, 0.34, 0.34, 0.14), (0.5, 0, 0.02, 0.4, 0.4, 0.16)], "paint_primary")
        k.cyl((0, 0.32, 0.4), 0.2, 0.2, "gunmetal", axis="z", seg=20, bevel=0.015)
        k.cyl((0, 0.32, 0.5), 0.13, 0.03, "glow_red", axis="z", seg=18, bevel=0.003, occlude=False)
        k.slab((0, 0.54, 0.1), (0.5, 0.08, 0.5), "paint_secondary", 0.03)
    elif style == "antler":
        k.loft([(0.1, 0, 0, 0.3, 0.3, 0.1), (0.4, 0, 0, 0.3, 0.3, 0.1)], "paint_primary")
        k.slab((0, 0.28, 0.3), (0.4, 0.1, 0.1), "gunmetal", 0.01, occlude=False)
        k.light((0, 0.28, 0.36), (0.32, 0.04, 0.02), "glow_green")
        with k.mirror():
            k.tube((0.2, 0.4, -0.05), (0.5, 0.8, -0.1), 0.03, "steel")
            k.tube((0.5, 0.8, -0.1), (0.62, 1.25, -0.12), 0.025, "steel")
            k.tube((0.45, 0.74, -0.1), (0.2, 1.0, -0.12), 0.02, "steel")
    elif style == "bubble":
        k.cyl((0, 0.14, 0), 0.34, 0.1, "paint_secondary", seg=20, bevel=0.015)
        k.sphere((0, 0.3, 0), 0.34, "glass", cut=0.0, occlude=False)
        k.sphere((0, 0.26, 0.05), 0.15, "gunmetal", seg=10)
        k.light((0, 0.3, 0.18), (0.1, 0.1, 0.02), "glow_cyan")
        k.slab((0, 0.62, 0), (0.1, 0.04, 0.1), "steel", 0.01)
    return _ret(k)


# ===================================================================================== weapons
def _receiver(k, L=0.7, w=0.34, h=0.38, z0=-0.3):
    k.slab((0, 0, z0 + L / 2), (w, h, L), "paint_secondary", 0.04)
    k.slab((0, h / 2 - 0.005, z0 + L / 2), (w * 0.8, 0.05, L * 0.9), "paint_accent", 0.01, occlude=False)
    k.slab((0, -h / 2 - 0.12, z0 + 0.12), (0.16, 0.26, 0.18), "gunmetal", 0.03, rx=-12)              # grip


def _barrel(k, z0, z1, r=0.075, mat="steel", brake=True, shroud=True):
    k.tube((0, 0.02, z0), (0, 0.02, z1), r, mat)
    if shroud:
        k.slab((0, 0.02, (z0 + z1) / 2 - 0.1), (r * 3.2, r * 3.2, (z1 - z0) * 0.45), "gunmetal", 0.015)
    if brake:
        k.cyl((0, 0.02, z1 - 0.04), r * 1.5, 0.12, "gunmetal", axis="z", seg=12, bevel=0.012)
        k.cyl((0, 0.02, z1 + 0.02), r * 1.05, 0.03, "glow_hot", axis="z", seg=10, bevel=0.002, occlude=False)


def weapon(wid):
    k = M()
    muz = None
    if wid == "wpn_autocannon":
        _receiver(k, 0.75, 0.36, 0.4); _barrel(k, 0.4, 1.55, 0.07)
        k.cyl((0.28, -0.05, 0.1), 0.17, 0.3, "steel", axis="z", seg=14, bevel=0.02)                      # drum
        k.light((-0.19, 0.05, 0.1), (0.015, 0.08, 0.2), "glow_hot"); muz = (0, 0.02, 1.6)
    elif wid == "wpn_railgun":
        _receiver(k, 0.8, 0.3, 0.36)
        for sx in (-1, 1):
            k.tube((sx * 0.1, 0.05, 0.3), (sx * 0.1, 0.05, 2.25), 0.04, "steel")
        for z in np.linspace(0.6, 2.0, 5):
            k.cyl((0, 0.05, z), 0.17, 0.07, "gunmetal", axis="z", seg=12, bevel=0.01)
            k.cyl((0, 0.05, z), 0.12, 0.075, "glow_cyan", axis="z", seg=12, bevel=0.002, occlude=False)
        muz = (0, 0.05, 2.3)
    elif wid == "wpn_missile":
        k.slab((0, 0, 0.35), (0.62, 0.62, 0.95), "paint_secondary", 0.05)
        for i in range(2):
            for j in range(3):
                k.cyl(((i - 0.5) * 0.24, (j - 1) * 0.2, 0.84), 0.085, 0.06, "gunmetal", axis="z", seg=12, bevel=0.005)
                k.cyl(((i - 0.5) * 0.24, (j - 1) * 0.2, 0.87), 0.06, 0.02, "glow_hot", axis="z", seg=10, bevel=0.002, occlude=False)
        k.stripes((0, 0.32, 0.35), (0.5, 0.05), 6, R_euler(rx=90)); muz = (0, 0.1, 0.95)
    elif wid == "wpn_flamer":
        _receiver(k, 0.55, 0.3, 0.32)
        k.cyl((0, 0.31, 0.0), 0.2, 0.7, "paint_primary", axis="z", seg=16, bevel=0.03)                    # fuel tank
        k.cyl((0, 0.31, 0.0), 0.2, 0.04, "paint_accent", axis="z", seg=16, bevel=0.005)
        k.tube((0, 0.0, 0.2), (0, 0.0, 1.1), 0.07, "gunmetal")
        k.cyl((0, 0.0, 1.1), 0.12, 0.12, "steel", axis="z", seg=12, bevel=0.01)
        k.cyl((0, 0.0, 1.17), 0.06, 0.03, "glow_hot", axis="z", seg=10, bevel=0.002, occlude=False); muz = (0, 0.0, 1.15)
    elif wid == "wpn_blade":
        k.slab((0, 0, 0.0), (0.22, 0.34, 0.5), "gunmetal", 0.04)
        k.prism((0, 0.0, 0.2), (0, 0.0, 1.9), 0.08, 0.5, 0.02, 0.2, "steel", 0.01, side=(0, 1, 0))
        k.light((0, 0.0, 1.05), (0.012, 0.5, 1.4), "glow_hot")
        muz = (0, 0, 1.9)
    elif wid == "wpn_shield":
        k.slab((0, 0.05, 0.3), (1.35, 1.5, 0.12), "paint_primary", 0.07)
        k.slab((0, 0.05, 0.37), (1.0, 1.1, 0.04), "paint_secondary", 0.03)
        k.stripes((0, 0.45, 0.4), (0.9, 0.18), 8)
        k.slab((0, 0.05, 0.1), (0.3, 0.3, 0.4), "gunmetal", 0.04)
        k.rivets([(sx * 0.55, 0.05 + sy * 0.6, 0.38) for sx in (-1, 1) for sy in (-1, 1)], (0, 0, 1), 0.04)
        k.light((0, -0.35, 0.4), (0.7, 0.04, 0.02), "glow_cyan"); muz = (0, 0, 1.0)
    elif wid == "wpn_gatling":
        _receiver(k, 0.6, 0.4, 0.42)
        for i in range(6):
            a = 2 * np.pi * i / 6
            k.tube((np.cos(a) * 0.1, np.sin(a) * 0.1 + 0.02, 0.3), (np.cos(a) * 0.1, np.sin(a) * 0.1 + 0.02, 1.7), 0.032, "steel")
        k.cyl((0, 0.02, 0.5), 0.2, 0.2, "gunmetal", axis="z", seg=16, bevel=0.015)
        k.cyl((0, 0.02, 1.3), 0.17, 0.08, "gunmetal", axis="z", seg=16, bevel=0.01)
        k.cyl((0, 0.02, 1.68), 0.2, 0.08, "gunmetal", axis="z", seg=16, bevel=0.01)
        k.slab((0.0, -0.3, 0.1), (0.4, 0.3, 0.5), "steel", 0.03); muz = (0, 0.02, 1.7)
    elif wid == "wpn_plasma":
        _receiver(k, 0.6, 0.32, 0.36)
        k.sphere((0, 0.04, 0.9), 0.3, "gunmetal", seg=14)
        k.sphere((0, 0.04, 0.9), 0.2, "glow_cyan", seg=10, occlude=False)
        for z in (0.55, 1.25):
            k.cyl((0, 0.04, z), 0.24, 0.07, "steel", axis="z", seg=16, bevel=0.01)
        k.tube((0, 0.04, 1.1), (0, 0.04, 1.7), 0.09, "gunmetal")
        k.cyl((0, 0.04, 1.72), 0.12, 0.05, "glow_cyan", axis="z", seg=12, bevel=0.003, occlude=False); muz = (0, 0.04, 1.7)
    elif wid == "wpn_scatter":
        _receiver(k, 0.7, 0.44, 0.4)
        for sx in (-1, 1):
            k.tube((sx * 0.1, 0.0, 0.3), (sx * 0.1, 0.0, 1.2), 0.1, "steel")
            k.cyl((sx * 0.1, 0.0, 1.2), 0.125, 0.06, "gunmetal", axis="z", seg=14, bevel=0.01)
        k.slab((0, 0.0, 0.8), (0.52, 0.34, 0.4), "gunmetal", 0.03)
        k.slab((0, -0.21, 0.75), (0.3, 0.1, 0.4), "paint_accent", 0.02); muz = (0, 0, 1.2)
    elif wid == "wpn_laser":
        _receiver(k, 0.6, 0.28, 0.34)
        k.tube((0, 0.03, 0.3), (0, 0.03, 1.7), 0.06, "steel")
        for z in np.linspace(0.55, 1.4, 6):
            k.slab((0, 0.03, z), (0.28, 0.28, 0.04), "gunmetal", 0.01)
        k.cyl((0, 0.03, 1.7), 0.1, 0.1, "gunmetal", axis="z", seg=14, bevel=0.01)
        k.cyl((0, 0.03, 1.76), 0.07, 0.03, "glow_red", axis="z", seg=12, bevel=0.002, occlude=False); muz = (0, 0.03, 1.75)
    elif wid == "wpn_grenade":
        _receiver(k, 0.6, 0.4, 0.42)
        k.tube((0, 0.03, 0.3), (0, 0.03, 1.1), 0.14, "steel")
        k.cyl((0, 0.03, 1.1), 0.18, 0.1, "gunmetal", axis="z", seg=16, bevel=0.012)
        k.cyl((0, -0.1, 0.15), 0.3, 0.3, "gunmetal", axis="z", seg=16, bevel=0.02)
        for a in np.linspace(0, 2 * np.pi, 6, endpoint=False):
            k.cyl((np.cos(a) * 0.2, -0.1 + np.sin(a) * 0.2, 0.32), 0.07, 0.02, "paint_accent", axis="z", seg=8, bevel=0.002, occlude=False)
        muz = (0, 0.03, 1.1)
    elif wid == "wpn_piledriver":
        _receiver(k, 0.9, 0.5, 0.5, z0=-0.3)
        k.cyl((0, 0, 0.9), 0.2, 0.9, "steel", axis="z", seg=16, bevel=0.02)
        k.prism((0, 0, 1.3), (0, 0, 1.78), 0.14, 0.14, 0.03, 0.03, "steel", 0.005)
        k.cyl((0, 0, 0.55), 0.26, 0.12, "paint_accent", axis="z", seg=16, bevel=0.01)
        k.piston((0.25, 0.2, 0.2), (0.25, 0.15, 1.0), 0.05); k.piston((-0.25, 0.2, 0.2), (-0.25, 0.15, 1.0), 0.05); muz = (0, 0, 1.75)
    elif wid == "wpn_tesla":
        _receiver(k, 0.5, 0.32, 0.34)
        k.tube((0, 0.02, 0.2), (0, 0.02, 1.05), 0.08, "gunmetal")
        for z in (0.55, 0.8, 1.05):
            k.cyl((0, 0.02, z), 0.2, 0.04, "steel", axis="z", seg=14, bevel=0.005)
        for a in np.linspace(0, 2 * np.pi, 4, endpoint=False):
            k.tube((np.cos(a) * 0.17, np.sin(a) * 0.17 + 0.02, 0.5), (np.cos(a) * 0.17, np.sin(a) * 0.17 + 0.02, 1.15), 0.02, "glow_cyan")
        k.sphere((0, 0.02, 1.15), 0.09, "glow_cyan", seg=8, occlude=False); muz = (0, 0.02, 1.15)
    elif wid == "wpn_flak":
        _receiver(k, 0.8, 0.4, 0.44)
        k.tube((0, 0.02, 0.4), (0, 0.02, 1.5), 0.1, "steel")
        k.prism((0, 0.02, 1.5), (0, 0.02, 1.95), 0.3, 0.3, 0.46, 0.46, "gunmetal", 0.02)
        k.cyl((0, 0.02, 1.95), 0.17, 0.04, "glow_hot", axis="z", seg=14, bevel=0.002, occlude=False)
        k.slab((0.3, 0.0, 0.2), (0.22, 0.35, 0.5), "gunmetal", 0.03); muz = (0, 0.02, 1.95)
    elif wid == "wpn_lance":
        _receiver(k, 0.7, 0.32, 0.36)
        k.prism((0, 0.02, 0.3), (0, 0.02, 2.15), 0.22, 0.22, 0.03, 0.03, "steel", 0.01)
        for z in np.linspace(0.5, 1.5, 4):
            k.cyl((0, 0.02, z), 0.2 - (z - 0.5) * 0.08, 0.06, "glow_cyan", axis="z", seg=14, bevel=0.003, occlude=False)
        k.cyl((0, 0.02, 0.25), 0.24, 0.12, "gunmetal", axis="z", seg=14, bevel=0.01); muz = (0, 0.02, 2.15)
    return _ret(k, muzzle=muz)


# ===================================================================================== shoulders
def shoulder(sid):
    k = M()
    meta = {}
    base = lambda w=0.6, d=0.7: k.loft([(0.0, 0, 0, w / 2, d / 2, 0.12), (0.15, 0, 0, w / 2 * 0.92, d / 2 * 0.9, 0.12)], "gunmetal")
    if sid == "sh_plate":
        k.loft([(0.0, 0, 0, 0.32, 0.45, 0.14), (0.22, 0, 0.0, 0.3, 0.42, 0.14), (0.4, 0, -0.04, 0.2, 0.3, 0.12)], "paint_primary")
        k.slab((0, 0.3, 0.1), (0.5, 0.04, 0.4), "paint_accent", 0.01, occlude=False)
    elif sid == "sh_spike":
        base(0.5, 0.6)
        k.prism((0, 0.1, 0), (0, 1.0, -0.05), 0.46, 0.5, 0.04, 0.04, "paint_primary", 0.02)
        k.slab((0, 0.15, 0), (0.6, 0.12, 0.7), "paint_secondary", 0.03)
        k.stripes((0, 0.3, 0.2), (0.3, 0.1), 4, R_euler(rx=0))
    elif sid == "sh_pod":
        base()
        k.slab((0, 0.28, -0.05), (0.5, 0.3, 0.8), "paint_secondary", 0.05)
        for i in range(2):
            for j in range(2):
                k.cyl(((i - 0.5) * 0.2, 0.28 + (j - 0.5) * 0.15, 0.36), 0.065, 0.05, "gunmetal", axis="z", seg=10, bevel=0.004)
                k.cyl(((i - 0.5) * 0.2, 0.28 + (j - 0.5) * 0.15, 0.39), 0.045, 0.02, "glow_hot", axis="z", seg=8, bevel=0.002, occlude=False)
        meta["muzzle"] = (0, 0.3, 0.42)
    elif sid == "sh_shield":
        base(0.42, 0.42)
        k.cyl((0, 0.3, 0), 0.17, 0.5, "paint_secondary", seg=16, bevel=0.02)
        for y in (0.15, 0.45, 0.72):
            k.cyl((0, y, 0), 0.2, 0.04, "steel", seg=16, bevel=0.005)
        k.sphere((0, 0.78, 0), 0.14, "glow_cyan", seg=10, occlude=False)
    elif sid == "sh_disc":
        base(0.44, 0.5)
        k.cyl((0.0, 0.33, 0), 0.5, 0.08, "paint_primary", axis="x", seg=24, bevel=0.015)
        k.cyl((0.0, 0.33, 0), 0.3, 0.1, "gunmetal", axis="x", seg=16, bevel=0.01)
        k.cyl((0.0, 0.33, 0), 0.14, 0.12, "glow_cyan", axis="x", seg=12, bevel=0.002, occlude=False)
    elif sid == "sh_cannon":
        base(0.5, 0.6)
        k.slab((0, 0.25, -0.1), (0.4, 0.34, 0.6), "paint_secondary", 0.04)
        k.tube((0, 0.38, 0.0), (0, 0.38, 1.1), 0.09, "steel")
        k.cyl((0, 0.38, 1.1), 0.13, 0.12, "gunmetal", axis="z", seg=12, bevel=0.01)
        k.cyl((0, 0.38, 1.17), 0.08, 0.03, "glow_hot", axis="z", seg=10, bevel=0.002, occlude=False)
        meta["muzzle"] = (0, 0.38, 1.15)
    elif sid == "sh_rack":
        base(0.5, 0.7)
        k.slab((0, 0.32, -0.05), (0.5, 0.44, 0.7), "paint_secondary", 0.05, rx=-12)
        for j in range(3):
            for i in range(2):
                k.cyl(((i - 0.5) * 0.2, 0.28 + j * 0.14, 0.34 + j * 0.0), 0.06, 0.05, "gunmetal", axis="z", seg=10, bevel=0.004)
        meta["muzzle"] = (0, 0.5, 0.45)
    elif sid == "sh_swarm":
        base(0.6, 0.7)
        k.slab((0, 0.35, -0.02), (0.6, 0.5, 0.72), "paint_secondary", 0.05, rx=-10)
        for i in range(3):
            for j in range(3):
                k.cyl(((i - 1) * 0.17, 0.2 + j * 0.15, 0.36), 0.045, 0.04, "gunmetal", axis="z", seg=8, bevel=0.003)
                k.cyl(((i - 1) * 0.17, 0.2 + j * 0.15, 0.385), 0.03, 0.015, "glow_red", axis="z", seg=8, bevel=0.002, occlude=False)
        meta["muzzle"] = (0, 0.4, 0.42)
    return _ret(k, **meta)


# ===================================================================================== backpacks (extend toward -Z)
def back(bid):
    k = M()
    meta = {}
    k.slab((0, 0, -0.04), (0.9, 0.8, 0.07), "gunmetal", 0.02)
    if bid == "back_thrust":
        k.slab((0, 0.1, -0.3), (0.9, 0.7, 0.45), "paint_secondary", 0.05)
        with k.mirror():
            k.cyl((0.35, -0.15, -0.5), 0.26, 0.4, "gunmetal", axis="z", seg=18, bevel=0.02)
            k.cyl((0.35, -0.15, -0.75), 0.22, 0.12, "steel", axis="z", seg=18, bevel=0.01)
            k.cyl((0.35, -0.15, -0.8), 0.15, 0.05, "glow_hot", axis="z", seg=14, bevel=0.002, occlude=False)
        meta["flame"] = [(-0.35, -0.25, -0.8), (0.35, -0.25, -0.8)]
    elif bid == "back_battery":
        k.slab((0, 0.1, -0.3), (0.72, 0.9, 0.45), "paint_secondary", 0.05)
        for i in range(3):
            k.slab((0, -0.18 + i * 0.28, -0.56), (0.55, 0.2, 0.08), "gunmetal", 0.02)
            k.light((0, -0.18 + i * 0.28, -0.605), (0.4, 0.06, 0.02), "glow_green" if i < 2 else "glow_hot")
        k.cyl((0.2, 0.62, -0.3), 0.07, 0.2, "steel", seg=10)
        k.cyl((-0.2, 0.62, -0.3), 0.07, 0.2, "steel", seg=10)
    elif bid == "back_radiator":
        for i in range(7):
            k.slab((0, 0.1, -0.1 - i * 0.07), (0.88, 0.92, 0.03), "steel" if i % 2 else "gunmetal", 0.005)
        k.slab((0, 0.1, -0.58), (0.9, 0.95, 0.06), "paint_secondary", 0.02)
        k.light((0, 0.6, -0.6), (0.7, 0.04, 0.02), "glow_cyan")
    elif bid == "back_rockets":
        k.slab((0, 0.1, -0.25), (0.9, 0.8, 0.4), "paint_secondary", 0.05)
        with k.mirror():
            k.slab((0.3, 0.55, -0.1), (0.36, 0.34, 0.9), "paint_primary", 0.04, rx=0)
            for i in range(2):
                for j in range(2):
                    k.cyl((0.3 + (i - 0.5) * 0.16, 0.55 + (j - 0.5) * 0.15, 0.37), 0.06, 0.05, "gunmetal", axis="z", seg=10, bevel=0.004)
                    k.cyl((0.3 + (i - 0.5) * 0.16, 0.55 + (j - 0.5) * 0.15, 0.4), 0.04, 0.02, "glow_hot", axis="z", seg=8, bevel=0.002, occlude=False)
        meta["muzzleL"] = (-0.3, 0.55, 0.42); meta["muzzleR"] = (0.3, 0.55, 0.42)
    elif bid == "back_wings":
        k.slab((0, 0.05, -0.12), (0.5, 0.5, 0.2), "paint_secondary", 0.04)
        with k.mirror():
            k.prism((0.25, 0.1, -0.15), (1.3, -0.05, -0.3), 0.3, 0.06, 0.1, 0.05, "paint_primary", 0.02, side=(0, 0, 1))
            k.prism((0.25, 0.25, -0.15), (1.15, 0.25, -0.3), 0.24, 0.05, 0.08, 0.04, "paint_secondary", 0.02, side=(0, 0, 1))
            k.light((1.2, 0.0, -0.3), (0.06, 0.03, 0.12), "glow_cyan")
    elif bid == "back_artillery":
        k.slab((0, 0.0, -0.2), (0.86, 0.5, 0.32), "paint_secondary", 0.05)
        with k.mirror():
            k.prism((0.3, 0.1, -0.15), (0.3, 1.1, 0.35), 0.16, 0.16, 0.16, 0.16, "steel", 0.01)
            k.cyl((0.3, 1.1, 0.35), 0.13, 0.06, "gunmetal", axis="y", seg=12, bevel=0.01)
            k.slab((0.3, 0.3, -0.1), (0.3, 0.3, 0.35), "paint_primary", 0.03)
        meta["muzzleL"] = (-0.3, 1.12, 0.35); meta["muzzleR"] = (0.3, 1.12, 0.35)
    elif bid == "back_cargo":
        k.slab((0, 0.2, -0.3), (0.9, 0.85, 0.5), "paint_primary", 0.05)
        k.stripes((0, 0.2, -0.56), (0.8, 0.12), 8, R_euler(ry=180))
        k.slab((0, 0.65, -0.3), (0.94, 0.06, 0.54), "paint_secondary", 0.02)
        k.rivets([(sx * 0.4, 0.2 + sy * 0.35, -0.57) for sx in (-1, 1) for sy in (-1, 1)], (0, 0, -1), 0.03)
    elif bid == "back_mines":
        k.slab((0, 0.1, -0.2), (0.9, 0.7, 0.32), "paint_secondary", 0.05)
        with k.mirror():
            for j in range(3):
                k.cyl((0.28, 0.0 + j * 0.28, -0.4), 0.12, 0.3, "gunmetal", axis="z", seg=14, bevel=0.01)
                k.cyl((0.28, 0.0 + j * 0.28, -0.55), 0.09, 0.04, "glow_red", axis="z", seg=12, bevel=0.002, occlude=False)
        meta["muzzleL"] = (-0.3, 0.55, -0.3); meta["muzzleR"] = (0.3, 0.55, -0.3)
    return _ret(k, **meta)


# ===================================================================================== accessories
def acc(aid):
    k = M()
    meta = {}
    k.cyl((0, 0.03, 0), 0.12, 0.06, "gunmetal", seg=14, bevel=0.01)
    if aid == "acc_antenna":
        k.tube((0, 0.05, 0), (0.05, 1.1, 0), 0.015, "steel"); k.tube((0.08, 0.05, 0), (0.12, 0.6, 0.05), 0.01, "steel")
        k.sphere((0.05, 1.13, 0), 0.03, "glow_red", seg=8, occlude=False)
    elif aid == "acc_searchlight":
        k.cyl((0, 0.1, 0), 0.07, 0.14, "steel", seg=10)
        k.cyl((0, 0.24, 0.05), 0.12, 0.24, "gunmetal", axis="z", seg=16, bevel=0.015)
        k.cyl((0, 0.24, 0.17), 0.1, 0.03, "glow_hot", axis="z", seg=14, bevel=0.002, occlude=False)
    elif aid == "acc_lightbar":
        k.slab((0, 0.08, 0), (0.7, 0.1, 0.1), "gunmetal", 0.015)
        k.light((-0.18, 0.1, 0.06), (0.26, 0.05, 0.02), "glow_red"); k.light((0.18, 0.1, 0.06), (0.26, 0.05, 0.02), "glow_cyan")
    elif aid == "acc_smoke":
        for sx in (-1, 1):
            k.cyl((sx * 0.1, 0.2, 0), 0.07, 0.3, "gunmetal", seg=12, bevel=0.01)
            k.cyl((sx * 0.1, 0.36, 0), 0.05, 0.02, "steel", seg=10)
        k.slab((0, 0.06, 0), (0.34, 0.08, 0.16), "paint_secondary", 0.02)
    elif aid == "acc_plate":
        k.slab((0, 0.34, 0), (0.1, 0.62, 0.7), "paint_primary", 0.03)
        k.rivets([(0.056, 0.15 + i * 0.35, j * 0.25) for i in range(2) for j in (-1, 1)], (1, 0, 0), 0.025)
    elif aid == "acc_sensor":
        k.tube((0, 0.05, 0), (0, 0.26, 0), 0.03, "steel")
        k.sphere((0, 0.32, 0), 0.1, "gunmetal", seg=10)
        k.cyl((0, 0.32, 0.08), 0.05, 0.03, "glow_green", axis="z", seg=10, bevel=0.002, occlude=False)
    elif aid == "acc_ammo":
        k.slab((0, 0.22, 0), (0.34, 0.34, 0.36), "paint_secondary", 0.03)
        k.stripes((0, 0.22, 0.185), (0.3, 0.06), 6)
        k.slab((0, 0.4, 0), (0.2, 0.04, 0.2), "steel", 0.01)
    elif aid == "acc_banner":
        k.tube((0, 0.05, 0), (0, 1.4, 0), 0.02, "steel")
        k.slab((0.23, 1.1, 0), (0.44, 0.5, 0.02), "paint_primary", 0.005)
        k.stripes((0.23, 1.1, 0.015), (0.4, 0.14), 6)
    elif aid == "acc_dish":
        k.tube((0, 0.05, 0), (0, 0.4, 0), 0.04, "steel")
        k.cyl((0, 0.5, 0.1), 0.3, 0.05, "paint_secondary", axis="z", seg=20, bevel=0.01, R=R_euler(rx=-20))
        k.tube((0, 0.5, 0.1), (0, 0.55, 0.3), 0.02, "steel"); k.sphere((0, 0.56, 0.32), 0.04, "glow_cyan", seg=8, occlude=False)
    elif aid == "acc_shieldgen":
        k.cyl((0, 0.15, 0), 0.12, 0.3, "gunmetal", seg=14, bevel=0.01)
        k.cyl((0, 0.34, 0), 0.1, 0.04, "steel", seg=14)
        k.sphere((0, 0.42, 0), 0.11, "glow_cyan", seg=10, occlude=False)
    elif aid == "acc_gunpod":
        k.slab((0, 0.15, 0), (0.28, 0.2, 0.4), "paint_secondary", 0.03)
        k.tube((0, 0.24, 0.1), (0, 0.24, 0.45), 0.04, "steel")
        k.cyl((0, 0.24, 0.45), 0.06, 0.05, "gunmetal", axis="z", seg=10, bevel=0.005)
        meta["muzzle"] = (0, 0.24, 0.45)
    return _ret(k, **meta)


ARMS = ["arm_std", "arm_heavy", "arm_light", "arm_claw", "arm_piston"]
HEADS = ["head_dome", "head_visor", "head_twin", "head_radar", "head_cyclops", "head_antler", "head_bubble"]
WEAPONS = ["wpn_autocannon", "wpn_railgun", "wpn_missile", "wpn_flamer", "wpn_blade", "wpn_shield", "wpn_gatling", "wpn_plasma",
           "wpn_scatter", "wpn_laser", "wpn_grenade", "wpn_piledriver", "wpn_tesla", "wpn_flak", "wpn_lance"]
SHOULDERS = ["sh_plate", "sh_spike", "sh_pod", "sh_shield", "sh_disc", "sh_cannon", "sh_rack", "sh_swarm"]
BACKS = ["back_thrust", "back_battery", "back_radiator", "back_rockets", "back_wings", "back_artillery", "back_cargo", "back_mines"]
ACCS = ["acc_antenna", "acc_searchlight", "acc_lightbar", "acc_smoke", "acc_plate", "acc_sensor", "acc_ammo", "acc_banner", "acc_dish",
        "acc_shieldgen", "acc_gunpod"]


HEAD_SCALE = 1.45
WEAPON_SCALE = 1.18


def make(pid):
    if pid.startswith("arm_"): return arm(pid[4:])
    if pid.startswith("head_"):
        k, m = head(pid[5:]); k.scale(HEAD_SCALE); return k, m
    if pid.startswith("wpn_"):
        k, m = weapon(pid); k.scale(WEAPON_SCALE)
        if m.get("muzzle") is not None: m["muzzle"] = tuple(np.asarray(m["muzzle"]) * WEAPON_SCALE)
        return k, m
    if pid.startswith("sh_"): return shoulder(pid)
    if pid.startswith("back_"): return back(pid)
    if pid.startswith("acc_"): return acc(pid)
    raise KeyError(pid)


def build_all(out_dir, ids, ao=True):
    import os
    res = {}
    for pid in ids:
        k, meta = make(pid)
        k.sub_edge = 0.3; k.sub_depth = 2
        res[pid] = (k.build_part(os.path.join(out_dir, pid + ".glb"), pid, ao=ao, voxel=0.03, ao_scale=1.0), meta)
    return res
