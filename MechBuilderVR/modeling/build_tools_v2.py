"""Hand tools v2, hard-surface: bevelled housings, weighted normals, real fasteners, and baked detail textures.
Same frame as v1 so nothing in the game moves: grip at the origin, handle along +Y, working end toward -Z. Metres."""
import sys, os, math
sys.path.insert(0, "/home/claude/mechvr/build")
from hs import *

OUT = "/home/claude/mechvr/out/models"
os.makedirs(OUT, exist_ok=True)

ORG   = M("tool_orange",  (0.96, 0.42, 0.06), 0.25, 0.45)
GM    = M("gunmetal",     (0.12, 0.13, 0.15), 0.75, 0.42)
ST    = M("steel",        (0.66, 0.68, 0.72), 0.95, 0.30)
RB    = M("rubber",       (0.05, 0.05, 0.06), 0.0, 0.85)
BRS   = M("brass",        (0.80, 0.58, 0.26), 0.95, 0.30)
CU    = M("copper",       (0.80, 0.42, 0.25), 0.95, 0.30)
CER   = M("ceramic",      (0.88, 0.86, 0.80), 0.0, 0.40)
CY    = M("glow_cyan",    (0.10, 0.85, 1.00), 0.0, 0.3, emis=(0.10, 0.85, 1.0))
HOT   = M("glow_hot",     (1.00, 0.55, 0.15), 0.0, 0.3, emis=(1.0, 0.55, 0.15))
ARC   = M("glow_arc",     (0.70, 0.90, 1.00), 0.0, 0.3, emis=(0.75, 0.92, 1.0))
GRN   = M("glow_green",   (0.25, 1.00, 0.35), 0.0, 0.3, emis=(0.25, 1.0, 0.35))
PAINT = M("paint_primary",(0.97, 0.44, 0.06), 0.15, 0.5)   # the sprayer's cup shows the current paint

def hexnut(sp, c, axis, r, h, mat=ST):
    """Hex nut whose axis is x, y or z."""
    m = cyl((0, -h / 2, 0), (0, h / 2, 0), r, r, 6)
    if axis == "x": m = m.rotate("z", 90)
    elif axis == "z": m = m.rotate("x", 90)
    sp.add(m.translate(*c), mat, r * 0.12)

def screw(sp, c, axis, r=0.0035, mat=ST):
    m = cyl((0, 0, 0), (0, r * 0.8, 0), r, r * 0.9, 10)
    if axis == "x": m = m.rotate("z", -90)
    elif axis == "-x": m = m.rotate("z", 90)
    elif axis == "z": m = m.rotate("x", 90)
    elif axis == "-z": m = m.rotate("x", -90)
    sp.add(m.translate(*c), mat)

def grip(sp, y0, y1, r0, r1, ridges=6, tilt=0.0, z=0.0):
    """Rubber pistol grip: oval core with finger ridges, steel base plate."""
    core = loft([(y0, 0, z, r0 * 2 * 0.86, r0 * 2 * 1.15), ((y0 + y1) / 2, 0, z - 0.004, r1 * 2 * 0.9, r1 * 2 * 1.2), (y1, 0, z, r1 * 2 * 0.86, r1 * 2 * 1.1)])
    sp.add(core.rotate("x", tilt), RB, 0.006, seg=2, angle=20)
    for k in range(ridges):
        t = (k + 0.5) / ridges
        y = y0 + 0.01 + t * (y1 - y0 - 0.02)
        r = r0 + (r1 - r0) * t
        ridge = taper_blk(0, y, z - r * 1.05, r * 1.6, 0.012, r * 1.5, 0.008, 0.01)
        sp.add(ridge.rotate("x", tilt), RB, 0.003)
    sp.add(taper_blk(0, y0 - 0.006, z, r0 * 2.0, r0 * 2.5, r0 * 1.9, r0 * 2.35, 0.012).rotate("x", tilt), GM, 0.003)

# ------------------------------------------------------------------------------------------------ build hammer
def hammer():
    sp = P("tool_hammer", "Build Hammer", "tool")
    # shaft: octagonal, tapered, with a rubber over-grip and steel ferrules
    sp.add(cyl((0, -0.13, 0), (0, 0.235, 0), 0.0175, 0.0155, 8), GM, 0.002)
    for k in range(8):
        y = -0.115 + k * 0.024
        sp.add(cyl((0, y, 0), (0, y + 0.019, 0), 0.0235, 0.0235, 16), RB, 0.002)
    for y, r in ((0.082, 0.026), (0.2, 0.024)):
        sp.add(cyl((0, y, 0), (0, y + 0.016, 0), r, r, 8), ORG, 0.002)
    # pommel with lanyard loop
    sp.add(taper_blk(0, -0.145, 0, 0.044, 0.044, 0.036, 0.036, 0.03), ST, 0.004, seg=2)
    sp.add(prims.torus(0.016, 0.004, 18, 8).rotate("z", 90).translate(0, -0.172, 0), ST)
    # head: chamfered core, two octagonal faces (one a striker, one a claw/spike), armour cheeks, glow window
    hy = 0.275
    core = hexa([(-0.036, hy - 0.044, -0.05), (0.036, hy - 0.044, -0.05), (0.036, hy - 0.044, 0.05), (-0.036, hy - 0.044, 0.05),
                 (-0.032, hy + 0.046, -0.044), (0.032, hy + 0.046, -0.044), (0.032, hy + 0.046, 0.044), (-0.032, hy + 0.046, 0.044)])
    sp.add(core, GM, 0.004, seg=2)
    sp.add(cyl((0, 0, 0), (0, 0.07, 0), 0.05, 0.052, 8).rotate("x", -90).translate(0, hy, -0.05), ST, 0.004, seg=2)   # striker body
    sp.add(cyl((0, 0, 0), (0, 0.012, 0), 0.052, 0.046, 8).rotate("x", -90).translate(0, hy, -0.12), ST, 0.003, seg=2)  # striking face
    sp.add(cyl((0, 0, 0), (0, 0.05, 0), 0.042, 0.026, 8).rotate("x", 90).translate(0, hy, 0.05), GM, 0.004, seg=2)   # rear taper
    sp.add(cyl((0, 0, 0), (0, 0.022, 0), 0.026, 0.006, 8).rotate("x", 90).translate(0, hy, 0.1), ST, 0.002)          # spike
    for sx in (-1, 1):
        cheek = prism([(-0.046, hy - 0.036), (-0.04, hy + 0.04), (0.04, hy + 0.04), (0.046, hy - 0.036)], sx * 0.036, sx * 0.044)
        sp.add(cheek, ORG, 0.003, seg=2)
        for (zz, yy) in ((-0.03, hy + 0.025), (0.03, hy + 0.025), (-0.03, hy - 0.022), (0.03, hy - 0.022)):
            screw(sp, (sx * 0.044, yy, zz), "x" if sx > 0 else "-x", 0.004)
        sp.add(blk(min(sx * 0.0445, sx * 0.0455), max(sx * 0.0445, sx * 0.0455), hy - 0.008, hy + 0.008, -0.02, 0.02), CY, None)
    # vents on top and the glowing power ring round the striker neck
    for k in range(4):
        z = -0.03 + k * 0.02
        sp.add(blk(-0.022, 0.022, hy + 0.046, hy + 0.05, z - 0.004, z + 0.004), RB, None)
    sp.add(prims.torus(0.051, 0.004, 32, 8).rotate("x", 90).translate(0, hy, -0.062), CY)
    sp.add(cyl((0, hy - 0.06, 0), (0, hy - 0.044, 0), 0.024, 0.03, 8), GM, 0.002)   # neck collar
    return sp

# ------------------------------------------------------------------------------------------------ arc welder
def welder():
    sp = P("tool_welder", "Arc Welder", "tool")
    grip(sp, -0.125, 0.07, 0.024, 0.027, 6, tilt=-12)
    # housing: lofted body with a chamfered top, orange shell over gunmetal frame
    sp.add(loft([(0.075, 0, 0.09, 0.064, 0.044), (0.06, 0, 0.0, 0.07, 0.07), (0.075, 0, -0.06, 0.064, 0.05)], axis="z") if False else
           hexa([(-0.034, 0.075, 0.1), (0.034, 0.075, 0.1), (0.034, 0.075, -0.07), (-0.034, 0.075, -0.07),
                 (-0.03, 0.152, 0.088), (0.03, 0.152, 0.088), (0.03, 0.152, -0.058), (-0.03, 0.152, -0.058)]), ORG, 0.006, seg=2)
    sp.add(blk(-0.036, 0.036, 0.07, 0.085, -0.075, 0.105), GM, 0.004)
    for sx in (-1, 1):
        for k in range(5):
            z = 0.06 - k * 0.018
            sp.add(blk(min(sx * 0.034, sx * 0.037), max(sx * 0.034, sx * 0.037), 0.1, 0.135, z - 0.004, z + 0.004), GM, None)
        screw(sp, (sx * 0.034, 0.142, 0.07), "x" if sx > 0 else "-x")
        screw(sp, (sx * 0.034, 0.142, -0.045), "x" if sx > 0 else "-x")
    # status display on top
    sp.add(blk(-0.018, 0.018, 0.152, 0.156, 0.0, 0.06), GM, 0.002)
    sp.add(blk(-0.014, 0.014, 0.156, 0.158, 0.006, 0.054), HOT, None)
    # rear cap and cable gland
    sp.add(cyl((0, 0, 0), (0, 0.02, 0), 0.03, 0.026, 10).rotate("x", 90).translate(0, 0.112, 0.1), GM, 0.003)
    sp.add(cyl((0, 0, 0), (0, 0.02, 0), 0.014, 0.013, 12).rotate("x", 90).translate(0, 0.112, 0.12), RB, 0.002)
    # neck: steel tube with fins, then brass gas nozzle and the arc tip
    sp.add(cylx((0, 0.115, -0.07), (0, 0.115, -0.19), 0.017, 0.017, 20), ST)
    for k in range(5):
        z = -0.09 - k * 0.018
        sp.add(cylx((0, 0.115, z), (0, 0.115, z - 0.005), 0.028, 0.028, 20), GM)
    sp.add(cylx((0, 0.115, -0.19), (0, 0.115, -0.218), 0.026, 0.022, 24), BRS)
    sp.add(cylx((0, 0.115, -0.218), (0, 0.115, -0.262), 0.022, 0.011, 24), CU)
    sp.add(cylx((0, 0.115, -0.262), (0, 0.115, -0.272), 0.006, 0.004, 10), ST)
    sp.add(sph(0.009, (0, 0.115, -0.276), 12), ARC)
    sp.add(prims.torus(0.029, 0.0035, 28, 8).rotate("x", 90).translate(0, 0.115, -0.075), CY)
    # trigger and guard
    sp.add(prism([(-0.058, 0.07), (-0.048, 0.02), (-0.036, 0.022), (-0.04, 0.066)], -0.006, 0.006), ST, 0.002)
    sp.add(prism([(-0.07, 0.075), (-0.074, 0.0), (-0.06, -0.035), (-0.048, -0.03), (-0.06, 0.0), (-0.058, 0.075)], -0.005, 0.005), GM, 0.002)
    # gas hose out of the grip base, clamped
    sp.add(tube_path([(0, -0.13, 0.015), (0, -0.16, 0.06), (0, -0.13, 0.13), (0, -0.05, 0.17), (0, 0.03, 0.165)], 0.0085, 10), RB)
    sp.add(cyl((0, -0.122, 0.012), (0, -0.136, 0.016), 0.015, 0.015, 12), BRS)
    return sp

# ------------------------------------------------------------------------------------------------ wrench
def wrench():
    sp = P("tool_wrench", "Wrench", "tool")
    # I-section handle along Y with a rubber grip wrap
    sp.add(blk(-0.014, 0.014, -0.16, 0.16, -0.009, 0.009), ST, 0.003, seg=2)
    for sz in (-1, 1):
        sp.add(blk(-0.022, 0.022, -0.15, 0.15, min(sz * 0.009, sz * 0.013), max(sz * 0.009, sz * 0.013)), ST, 0.002)
    sp.add(loft([(-0.13, 0, 0, 0.05, 0.034), (-0.02, 0, 0, 0.052, 0.036), (0.07, 0, 0, 0.048, 0.032)]), RB, 0.006, seg=2)
    for k in range(6):
        y = -0.11 + k * 0.032
        sp.add(blk(-0.027, 0.027, y, y + 0.006, -0.019, 0.019), RB, 0.002)
    sp.add(blk(-0.03, 0.03, 0.072, 0.082, -0.02, 0.02), ORG, 0.003)
    # open jaw head (adjustable): profile prism in the XY plane
    jaw = front_ext([(-0.05, 0.16), (-0.05, 0.215), (-0.032, 0.246), (-0.012, 0.246), (-0.012, 0.205), (0.012, 0.205), (0.016, 0.228),
                     (0.05, 0.228), (0.05, 0.16), (0.02, 0.15), (-0.02, 0.15)], -0.012, 0.012, 0.003)
    sp.add(jaw, ST, 0.003, seg=2)
    sp.add(blk(0.014, 0.05, 0.19, 0.228, -0.013, 0.013), GM, 0.003)       # sliding jaw
    sp.add(cylx((0.0, 0.175, -0.015), (0.0, 0.175, 0.015), 0.011, 0.011, 16).rotate("y", 90).translate(0.0, 0, 0) if False else
           cyl((0.032, 0.172, 0), (0.032, 0.172, 0), 0.0, 0.0, 3).translate(0, 0, 0) if False else cylx((-0.006, 0.175, 0), (0.042, 0.175, 0), 0.0105, 0.0105, 16).rotate("z", 0), ST)
    for k in range(9):
        x = -0.002 + k * 0.005
        sp.add(cylx((x, 0.175, 0), (x + 0.002, 0.175, 0), 0.0125, 0.0125, 16), GM)
    # box end at the bottom with a glowing torque ring
    sp.add(cyl((0, -0.16, -0.012), (0, -0.16, 0.012), 0.0, 0.0, 3) if False else cyl((0, 0, 0), (0, 0.026, 0), 0.03, 0.03, 12).rotate("x", 90).translate(0, -0.172, -0.013), ST, 0.003, seg=2)
    sp.add(cyl((0, 0, 0), (0, 0.028, 0), 0.016, 0.016, 6).rotate("x", 90).translate(0, -0.172, -0.014), GM, None)
    sp.add(prims.torus(0.024, 0.0025, 28, 6).translate(0, 0, 0).rotate("x", 90).translate(0, -0.172, 0.0135), CY)
    return sp

# ------------------------------------------------------------------------------------------------ impact driver
def impact_driver():
    sp = P("tool_impact_driver", "Impact Driver", "tool")
    grip(sp, -0.13, 0.062, 0.024, 0.026, 5, tilt=-8)
    # battery pack
    sp.add(taper_blk(0, -0.152, 0.01, 0.066, 0.11, 0.062, 0.104, 0.046), GM, 0.006, seg=2)
    sp.add(blk(-0.034, 0.034, -0.17, -0.162, -0.035, 0.055), ORG, 0.003)
    for k in range(4):
        sp.add(blk(-0.02 + k * 0.012, -0.012 + k * 0.012, -0.152, -0.146, -0.0455, -0.0445), GRN if k < 3 else GM, None)
    # motor housing (orange) with vent slots and rear cap
    sp.add(cylx((0, 0.105, -0.045), (0, 0.105, 0.105), 0.039, 0.04, 12), ORG, 0.005, seg=2)
    sp.add(blk(-0.03, 0.03, 0.058, 0.09, -0.03, 0.08), ORG, 0.006, seg=2)
    for sx in (-1, 1):
        for k in range(6):
            z = 0.03 + k * 0.012
            sp.add(blk(min(sx * 0.038, sx * 0.041), max(sx * 0.038, sx * 0.041), 0.095, 0.118, z - 0.003, z + 0.003), RB, None)
    sp.add(cylx((0, 0.105, 0.105), (0, 0.105, 0.125), 0.035, 0.03, 12), GM, 0.003)
    # gear head, chuck sleeve and hex bit
    sp.add(cylx((0, 0.105, -0.045), (0, 0.105, -0.105), 0.034, 0.03, 12), GM, 0.004)
    sp.add(cylx((0, 0.105, -0.105), (0, 0.105, -0.142), 0.019, 0.017, 20), ST)
    for k in range(4):
        z = -0.11 - k * 0.008
        sp.add(cylx((0, 0.105, z), (0, 0.105, z - 0.003), 0.021, 0.021, 20), GM)
    sp.add(cyl((0, 0, 0), (0, 0.07, 0), 0.0055, 0.0055, 6).rotate("x", -90).translate(0, 0.105, -0.142), ST, 0.001)
    sp.add(cyl((0, 0, 0), (0, 0.02, 0), 0.0055, 0.0015, 6).rotate("x", -90).translate(0, 0.105, -0.212), ST)
    # LED work light and direction switch
    sp.add(blk(-0.01, 0.01, 0.052, 0.062, -0.034, -0.026), ARC, None)
    sp.add(blk(-0.03, 0.03, 0.055, 0.067, -0.012, 0.0), GM, 0.002)
    sp.add(prism([(-0.05, 0.062), (-0.042, 0.025), (-0.032, 0.025), (-0.036, 0.062)], -0.006, 0.006), ST, 0.002)
    sp.add(prims.torus(0.036, 0.003, 28, 6).rotate("x", 90).translate(0, 0.105, -0.047), CY)
    return sp

# ------------------------------------------------------------------------------------------------ paint sprayer
def paint_sprayer():
    sp = P("tool_paint_sprayer", "Paint Sprayer", "tool")
    grip(sp, -0.125, 0.065, 0.022, 0.025, 5, tilt=-10)
    # gun body: forged-looking block with a hood
    sp.add(hexa([(-0.022, 0.06, 0.06), (0.022, 0.06, 0.06), (0.022, 0.06, -0.07), (-0.022, 0.06, -0.07),
                 (-0.019, 0.125, 0.05), (0.019, 0.125, 0.05), (0.019, 0.125, -0.06), (-0.019, 0.125, -0.06)]), GM, 0.005, seg=2)
    sp.add(blk(-0.024, 0.024, 0.098, 0.112, -0.07, 0.065), ORG, 0.003)
    # air cap and nozzle
    sp.add(cylx((0, 0.098, -0.07), (0, 0.098, -0.1), 0.017, 0.015, 20), ST)
    sp.add(cylx((0, 0.098, -0.1), (0, 0.098, -0.114), 0.023, 0.023, 8), BRS)
    for sx in (-1, 1):
        sp.add(blk(min(sx * 0.016, sx * 0.028), max(sx * 0.016, sx * 0.028), 0.09, 0.106, -0.124, -0.11), BRS, 0.002)
    sp.add(cylx((0, 0.098, -0.114), (0, 0.098, -0.122), 0.006, 0.004, 10), ST)
    # adjustment knobs at the back
    for (y, r) in ((0.112, 0.01), (0.082, 0.008)):
        sp.add(cylx((0, y, 0.06), (0, y, 0.085), r, r, 10), GM)
        sp.add(cylx((0, y, 0.085), (0, y, 0.095), r * 1.5, r * 1.5, 8), ST, 0.002)
    # gravity cup on top showing the current paint, with lid, vent and level window
    sp.add(cyl((0, 0.125, -0.02), (0, 0.142, -0.02), 0.01, 0.01, 12), ST)
    sp.add(cyl((0, 0.142, -0.02), (0, 0.15, -0.02), 0.022, 0.034, 20), ST)
    sp.add(cyl((0, 0.15, -0.02), (0, 0.225, -0.02), 0.036, 0.038, 24), CER)
    sp.add(blk(-0.012, 0.012, 0.16, 0.215, -0.0595, -0.055), PAINT, None)
    sp.add(cyl((0, 0.225, -0.02), (0, 0.235, -0.02), 0.04, 0.04, 24), GM)
    sp.add(cyl((0, 0.235, -0.02), (0, 0.243, -0.02), 0.012, 0.008, 12), ST)
    # trigger lever
    sp.add(prism([(-0.075, 0.098), (-0.072, 0.02), (-0.06, 0.012), (-0.06, 0.09)], -0.008, 0.008), ST, 0.002)
    # air hose fitting at the grip base
    sp.add(cyl((0, -0.13, 0.0), (0, -0.155, 0.0), 0.009, 0.009, 6), BRS, 0.001)
    sp.add(tube_path([(0, -0.155, 0.0), (0, -0.17, 0.04), (0, -0.14, 0.11), (0, -0.07, 0.17)], 0.0075, 10), RB)
    sp.add(prims.torus(0.0175, 0.0025, 24, 6).rotate("x", 90).translate(0, 0.098, -0.08), CY)
    return sp

# ------------------------------------------------------------------------------------------------ plasma cutter
def plasma_cutter():
    sp = P("tool_plasma_cutter", "Plasma Cutter", "tool")
    grip(sp, -0.12, 0.06, 0.023, 0.025, 5, tilt=-6)
    # long body: lofted barrel with armour shroud
    sp.add(cylx((0, 0.1, 0.12), (0, 0.1, -0.2), 0.024, 0.022, 12), GM, 0.004, seg=2)
    sp.add(loft([(0.11, 0, 0.1, 0.05, 0.034), (-0.02, 0, 0.106, 0.056, 0.042), (-0.15, 0, 0.1, 0.046, 0.034)], axis="z") if False else
           hexa([(-0.026, 0.074, 0.1), (0.026, 0.074, 0.1), (0.026, 0.074, -0.16), (-0.026, 0.074, -0.16),
                 (-0.022, 0.13, 0.085), (0.022, 0.13, 0.085), (0.022, 0.13, -0.14), (-0.022, 0.13, -0.14)]), ORG, 0.005, seg=2)
    # coolant coils
    for k in range(7):
        z = -0.04 - k * 0.016
        sp.add(prims.torus(0.03, 0.0035, 20, 6).rotate("x", 90).translate(0, 0.1, z), CU)
    # heat window with glowing coil inside
    for sx in (-1, 1):
        sp.add(blk(min(sx * 0.026, sx * 0.0275), max(sx * 0.026, sx * 0.0275), 0.09, 0.115, 0.0, 0.07), HOT, None)
        for (zz, yy) in ((0.08, 0.12), (-0.12, 0.12), (0.08, 0.084), (-0.12, 0.084)):
            screw(sp, (sx * 0.0262, yy, zz), "x" if sx > 0 else "-x", 0.003)
    # ceramic shield cup and tip
    sp.add(cylx((0, 0.1, -0.2), (0, 0.1, -0.25), 0.026, 0.018, 20), CER)
    sp.add(cylx((0, 0.1, -0.25), (0, 0.1, -0.29), 0.018, 0.009, 20), CU)
    sp.add(sph(0.008, (0, 0.1, -0.295), 12), ARC)
    sp.add(prims.torus(0.027, 0.003, 24, 6).rotate("x", 90).translate(0, 0.1, -0.198), CY)
    # front handle for the second hand
    sp.add(cyl((0, 0.074, -0.11), (0, 0.02, -0.12), 0.014, 0.016, 10), RB, 0.002)
    # rear cable
    sp.add(cylx((0, 0.1, 0.12), (0, 0.1, 0.14), 0.02, 0.016, 10), GM, 0.002)
    sp.add(tube_path([(0, 0.1, 0.14), (0, 0.08, 0.2), (0, 0.0, 0.26), (0, -0.1, 0.25)], 0.009, 10), RB)
    # trigger
    sp.add(prism([(-0.05, 0.072), (-0.044, 0.03), (-0.033, 0.03), (-0.036, 0.072)], -0.006, 0.006), ST, 0.002)
    return sp

TOOLS = [hammer, welder, wrench, impact_driver, paint_sprayer, plasma_cutter]

if __name__ == "__main__":
    import texkit
    from production3d import render
    only = set(sys.argv[1:])
    for f in TOOLS:
        sp = f()
        if only and sp.id not in only: continue
        m = sp.mesh(ao=False)
        b = m.bounds()
        print(sp.id, m.tri_count, [round(v, 3) for v in b[0]], [round(v, 3) for v in b[1]], flush=True)
        mt, pv = texkit.tintable(m, sp.id, OUT + "/tex", size=512, ao_dist=0.03, preview=f"/tmp/tex/{sp.id}_pv.png")
        texkit.export(mt, sp.id, f"{OUT}/{sp.id}.glb")
        render.contact_sheet(pv, f"/tmp/pvt_{sp.id}.png", size=420, views=("iso", "right", "iso_back"), shadows=True)
