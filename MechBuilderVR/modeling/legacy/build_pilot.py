"""Pilot avatar v3: helmet (no face), armoured flight suit, segmented limbs. Metres. Front is -Z (glTF). Y up."""
import sys, os
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *
from v3_legs import pv

OUT = "/home/claude/mechvr/out/pilot"
os.makedirs(OUT, exist_ok=True)

SUIT   = M("suit_main",   (0.55, 0.50, 0.38), 0.0, 0.80)
SUITT  = M("suit_trim",   (0.16, 0.17, 0.19), 0.0, 0.70)
HELM   = M("helmet_main", (0.92, 0.92, 0.90), 0.10, 0.35)
HELMT  = M("helmet_trim", (0.97, 0.44, 0.06), 0.15, 0.45)
VISOR  = M("visor",       (0.05, 0.09, 0.12), 0.9, 0.06)
VGLOW  = M("visor_glow",  (0.10, 0.85, 1.0), 0.0, 0.3, emis=(0.10, 0.85, 1.0))
LEATH  = M("leather",     (0.22, 0.15, 0.10), 0.0, 0.85)

def ship_one(name, sp):
    m = sp.mesh(ao=True)
    sc = Scene(name); sc.add(m, name); sc.export(f"{OUT}/{name}.glb")
    return m

def helmet():
    sp = P("pilot_helmet", "Helmet", "pilot")
    sp.add(prims.superellipsoid(0.152, 0.170, 0.190, 0.80, 0.80, 40, 20).translate(0, 0.03, 0.065), HELM)       # shell
    # visor: tinted wrap-around shield, plus a bright rim
    sp.add(prims.superellipsoid(0.160, 0.074, 0.180, 0.55, 0.80, 40, 12).translate(0, 0.02, 0.046), VISOR)
    sp.add(prism([(-0.150, 0.092), (-0.180, 0.060), (-0.182, 0.040), (-0.152, 0.065)], -0.118, 0.118), HELMT, 0.003)   # visor brow rim
    sp.add(box((0.15, 0.006, 0.012), (0, 0.096, -0.158), 0.0), VGLOW)
    # chin guard and breather
    sp.add(prism([(-0.108, -0.085), (-0.178, -0.040), (-0.190, 0.00), (-0.150, 0.010), (-0.048, -0.064), (0.020, -0.100)], -0.082, 0.082), HELMT, 0.006, seg=1)
    sp.add(cylx((0, -0.060, -0.165), (0, -0.060, -0.225), 0.048, 0.042, 22), SUITT)
    sp.add(cylx((0, -0.060, -0.225), (0, -0.060, -0.236), 0.030, 0.030, 18), IRON)
    for k in range(3): sp.add(box((0.04, 0.006, 0.004), (0, -0.075 + k * 0.014, -0.238), 0.0), BLACK)
    # dorsal crest and side rails
    sp.add(prism([(-0.10, 0.168), (0.00, 0.205), (0.12, 0.200), (0.20, 0.130), (0.04, 0.150)], -0.012, 0.012), HELMT, 0.004)
    for sx in (-1, 1):
        sp.add(prism([(-0.14, 0.136), (-0.02, 0.172), (0.16, 0.150), (0.20, 0.110), (0.04, 0.128), (-0.12, 0.112)], sx * 0.118 - 0.012, sx * 0.118 + 0.012), HELMT, 0.004)
        # ear cups with comm rings
        sp.add(cylx((sx * 0.146, 0.0, 0.07), (sx * 0.190, 0.0, 0.07), 0.066, 0.062, 26), SUITT)
        sp.add(cylx((sx * 0.190, 0.0, 0.07), (sx * 0.198, 0.0, 0.07), 0.044, 0.044, 22), HELMT)
        sp.add(cylx((sx * 0.198, 0.0, 0.07), (sx * 0.200, 0.0, 0.07), 0.018, 0.018, 12), VGLOW)
        # cheek plates + brow lamps
        sp.add(taper_blk(sx * 0.118, -0.012, -0.108, 0.030, 0.090, 0.024, 0.072, 0.090), HELMT, 0.004)
        sp.add(cylx((sx * 0.07, 0.090, -0.168), (sx * 0.07, 0.090, -0.188), 0.021, 0.025, 14), IRON)
        sp.add(cylx((sx * 0.07, 0.090, -0.188), (sx * 0.07, 0.090, -0.190), 0.017, 0.017, 12), GLOWH)
        sp.add(tube_path([(sx * 0.04, -0.09, -0.15), (sx * 0.11, -0.17, -0.10), (sx * 0.16, -0.24, 0.0), (sx * 0.15, -0.30, 0.06)], 0.012, 8), BLACK)
    sp.add(cylx((0.105, 0.07, 0.20), (0.115, 0.26, 0.23), 0.006, 0.004, 8), IRON)
    sp.add(sph(0.010, (0.115, 0.26, 0.23), 8), GLOWR)
    sp.add(prism([(0.17, 0.10), (0.26, 0.07), (0.26, -0.06), (0.17, -0.09)], -0.07, 0.07), SUITT, 0.006)
    sp.add(box((0.10, 0.012, 0.014), (0, 0.00, 0.262), 0.0), GLOWH)
    sp.add(cylx((0, -0.115, 0.08), (0, -0.175, 0.08), 0.094, 0.094, 26), SUITT)
    sp.add(prims.torus(0.094, 0.013, 30, 8).translate(0, -0.128, 0.08), HELMT)
    return sp

def torso():
    """Origin at the base of the neck, centred. Chest extends down ~0.55 m."""
    sp = P("pilot_torso", "Torso", "pilot")
    sp.add(loft([(-0.54, 0, 0.0, 0.40, 0.22), (-0.26, 0, 0.0, 0.43, 0.25), (-0.05, 0, 0.0, 0.45, 0.24)]), SUIT, 0.014, seg=2)
    # chest armour: three layered plates
    sp.add(front_ext([(-0.17, -0.40), (-0.20, -0.14), (-0.15, -0.065), (0.15, -0.065), (0.20, -0.14), (0.17, -0.40)], -0.118, -0.150, 0.0), SUITT, 0.008, seg=1)
    sp.add(front_ext([(-0.13, -0.33), (-0.15, -0.14), (-0.11, -0.09), (0.11, -0.09), (0.15, -0.14), (0.13, -0.33)], -0.150, -0.162, 0.0), HELMT, 0.005, seg=1)
    sp.add(box((0.012, 0.22, 0.004), (0, -0.21, -0.164), 0.0), SUITT, 0.002)
    sp.add(box((0.05, 0.012, 0.012), (0.06, -0.285, -0.165), 0.0), VGLOW)
    sp.add(box((0.05, 0.012, 0.012), (-0.06, -0.285, -0.165), 0.0), GLOWH)
    # abdomen plates and belt
    for k in range(3):
        sp.add(front_ext([(-0.16 + k * 0.01, -0.42 - k * 0.04), (0.16 - k * 0.01, -0.42 - k * 0.04), (0.15 - k * 0.01, -0.45 - k * 0.04), (-0.15 + k * 0.01, -0.45 - k * 0.04)], -0.118, -0.134, 0.0), SUITT, 0.004)
    sp.add(box((0.48, 0.06, 0.26), (0, -0.55, 0.005), 0.0), LEATH, 0.012)
    sp.add(box((0.07, 0.05, 0.02), (0, -0.55, -0.135), 0.0), IRON, 0.004)
    for sx in (-1, 1):
        sp.add(box((0.09, 0.10, 0.055), (sx * 0.16, -0.58, -0.12), 0.0), SUITT, 0.008)
        sp.add(box((0.08, 0.016, 0.058), (sx * 0.16, -0.535, -0.12), 0.0), HELMT, 0.004)
        sp.add(limb((sx * 0.13, -0.02, -0.12), (sx * 0.065, -0.46, -0.14), [(0, 0.045, 0.012), (1, 0.045, 0.012)]), LEATH, 0.003)
        sp.add(limb((sx * 0.13, -0.02, 0.12), (sx * 0.065, -0.46, 0.14), [(0, 0.045, 0.012), (1, 0.045, 0.012)]), LEATH, 0.003)
        sp.add(box((0.034, 0.042, 0.02), (sx * 0.07, -0.38, -0.150), 0.0), IRON, 0.004)
        # pauldrons
        sp.add(prism([(-0.11, -0.01), (-0.125, -0.06), (0.0, -0.095), (0.125, -0.06), (0.11, -0.01), (0.0, 0.03)], sx * 0.205 - 0.045 if sx > 0 else -0.25, sx * 0.205 + 0.045 if sx > 0 else -0.16), HELMT, 0.008, seg=1)
        sp.add(sph(0.024, (sx * 0.215, -0.085, 0), 10), IRON)
    sp.add(cylx((0, -0.03, 0), (0, 0.01, 0), 0.100, 0.090, 26), SUITT)
    # life support pack
    sp.add(taper_blk(0, -0.24, 0.16, 0.34, 0.12, 0.30, 0.10, 0.36), SUITT, 0.012, seg=1)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.085, -0.40, 0.215), (sx * 0.085, -0.05, 0.215), 0.050, 0.050, 20), IRON)
        sp.add(cylx((sx * 0.085, -0.05, 0.215), (sx * 0.085, -0.035, 0.215), 0.032, 0.032, 14), HELMT)
        sp.add(sph(0.050, (sx * 0.085, -0.40, 0.215), 14), IRON)
    sp.add(box((0.20, 0.02, 0.012), (0, -0.16, 0.222), 0.0), GLOWH)
    sp.add(tube_path([(0.085, -0.05, 0.22), (0.12, 0.0, 0.18), (0.06, 0.02, 0.12)], 0.012, 8), BLACK)
    return sp

def legs():
    """Origin at the centre of the hips; standing pose; feet at y = -0.92."""
    sp = P("pilot_legs", "Legs", "pilot")
    sp.add(taper_blk(0, -0.04, 0, 0.36, 0.22, 0.34, 0.2, 0.12), SUIT, 0.014)
    sp.add(box((0.37, 0.025, 0.23), (0, -0.095, 0), 0.0), LEATH, 0.004)
    for sx in (-1, 1):
        x = sx * 0.095
        sp.add(limb((x, -0.04, 0), (x * 1.05, -0.46, -0.01), [(0, 0.15, 0.16), (0.5, 0.14, 0.15), (1, 0.115, 0.125)]), SUIT, 0.012, seg=1)
        sp.add(limb((x * 1.1, -0.10, -0.085), (x * 1.1, -0.40, -0.085), [(0, 0.12, 0.03), (0.5, 0.125, 0.03), (1, 0.10, 0.03)]), SUITT, 0.006)    # thigh plate
        sp.add(prism([(-0.075, -0.40), (-0.105, -0.46), (-0.075, -0.53), (0.04, -0.46)], x - 0.062, x + 0.062), HELMT, 0.008, seg=1)             # knee armour
        sp.add(limb((x * 1.05, -0.47, -0.01), (x * 1.1, -0.84, 0.01), [(0, 0.115, 0.115), (0.4, 0.125, 0.125), (1, 0.09, 0.09)]), SUIT, 0.012, seg=1)
        sp.add(limb((x * 1.1, -0.50, -0.075), (x * 1.1, -0.76, -0.07), [(0, 0.095, 0.03), (1, 0.085, 0.03)]), SUITT, 0.006)                      # shin guard
        sp.add(prism([(-0.17, -0.92), (-0.175, -0.88), (-0.07, -0.82), (0.07, -0.78), (0.10, -0.92)], x * 1.1 - 0.066, x * 1.1 + 0.066), SUITT, 0.012, seg=1)
        sp.add(box((0.134, 0.032, 0.28), (x * 1.1, -0.912, -0.035), 0.0), BLACK, 0.01)
        sp.add(box((0.10, 0.014, 0.034), (x * 1.1, -0.835, -0.125), 0.0), HELMT, 0.004)
        for k in range(4): sp.add(box((0.13, 0.008, 0.012), (x * 1.1, -0.897, -0.12 + k * 0.05), 0.0), DARK)
    return sp

def arm_segment(name, length, r0, r1, bracer=False):
    """Origin at the joint, hangs down -Y."""
    sp = P(name, name, "pilot")
    sp.add(cylx((0, 0, 0), (0, -length, 0), r0, r1, 20), SUIT)
    sp.add(sph(r0 * 1.02, (0, 0, 0), 14), SUIT)
    sp.add(prims.torus(r0 * 1.0, 0.007, 22, 6).translate(0, -0.03, 0), SUITT)
    if bracer:
        sp.add(box((r1 * 2.7, length * 0.55, r1 * 2.7), (0, -length * 0.62, -0.004), 0.0), SUITT, 0.008)
        sp.add(box((r1 * 1.6, length * 0.28, 0.004), (0, -length * 0.60, -r1 * 1.35 - 0.003), 0.0), VGLOW)
        sp.add(prims.torus(r1 * 1.1, 0.009, 22, 6).translate(0, -length * 0.95, 0), HELMT)
    else:
        sp.add(prism([(-r0 * 1.3, -0.01), (-r0 * 1.35, -length * 0.40), (r0 * 1.3, -length * 0.40), (r0 * 1.3, -0.01)], -r0 * 1.1, r0 * 1.1), HELMT, 0.006)
        sp.add(prims.torus(r0 * 1.05, 0.008, 22, 6).translate(0, -length * 0.46, 0), SUITT)
    return sp

if __name__ == "__main__":
    pieces = [helmet(), torso(), legs(), arm_segment("pilot_arm_upper", 0.30, 0.050, 0.043), arm_segment("pilot_arm_lower", 0.28, 0.043, 0.036, True)]
    for sp in pieces:
        m = ship_one(sp.id, sp); print(sp.id, sp.tris())
    full = [helmet().mesh(ao=False).translate(0, 1.62, 0), torso().mesh(ao=False).translate(0, 1.44, 0), legs().mesh(ao=False).translate(0, 0.92, 0)]
    for sx in (-1, 1):
        full.append(arm_segment("a", 0.30, 0.05, 0.043).mesh(ao=False).translate(sx * 0.27, 1.38, 0))
        full.append(arm_segment("b", 0.28, 0.043, 0.036, True).mesh(ao=False).translate(sx * 0.27, 1.08, 0))
    from asm_test import colorize_c
    m = full[0].merge(*full[1:])
    render.contact_sheet(colorize_c(m), "/home/claude/mechvr/out/screens/v3_pilot.png", size=520, views=("iso_back", "front", "right"), shadows=True)
