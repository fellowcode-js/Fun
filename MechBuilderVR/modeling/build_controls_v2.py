"""Cockpit controls + hand tools v2 -> assets/controls/*.glb and assets/models/tool_*.glb

Same footprints, pivots and travel as the old models (CockpitControls.pose depends on them):
button cap sinks along -y; switch lever pivots at y .026; lever stick at y .04; stick grip at y .045;
slider knob slides +-0.10 in x; dial turns about y; pedal pivots at its heel (z -0.09).
Tools: grip at the origin, handle along +Y, tip along +Z (SDK space).
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from mkit import M, PLAIN
from hskit import R_euler

ASSETS = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets")
COLORS = ["red", "green", "blue", "yellow", "white"]


def mk():
    k = M(PLAIN); k.sub_edge = 0.03; k.sub_depth = 2; k.thin = 0.0015
    return k


def out(k, rel, name):
    return k.build_part(os.path.join(ASSETS, rel), name, ao=True, voxel=0.004, ao_scale=0.05)


def bolts4(k, hx, hz, y, r=0.0035):
    for sx in (-1, 1):
        for sz in (-1, 1):
            k.cyl((sx * hx, y, sz * hz), r, 0.004, "steel", seg=6, bevel=0.001, occlude=False)


def build():
    res = {}
    # ---- button -------------------------------------------------------------------------------------
    k = mk()
    k.cyl((0, 0.012, 0), 0.034, 0.024, "gunmetal", seg=8, bevel=0.003)
    k.cyl((0, 0.028, 0), 0.027, 0.012, "steel", seg=24, bevel=0.003)
    k.cyl((0, 0.0075, 0), 0.036, 0.015, "gunmetal", seg=8, bevel=0.002)
    res["ctl_button_base"] = out(k, "controls/ctl_button_base.glb", "ctl_button_base")
    for c in COLORS:
        k = mk()
        k.cyl((0, 0.038, 0), 0.021, 0.02, "ctl_" + c, seg=24, bevel=0.004)
        k.cyl((0, 0.048, 0), 0.016, 0.003, "g_" + c, seg=20, bevel=0.0008, occlude=False)
        out(k, f"controls/ctl_button_cap_{c}.glb", "cap_" + c)
    # ---- switch -------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.012, 0), (0.06, 0.024, 0.06), "gunmetal", 0.004)
    k.cyl((0, 0.03, 0), 0.02, 0.028, "steel", seg=16, bevel=0.003)
    k.cyl((0, 0.036, 0), 0.012, 0.016, "gunmetal", seg=12, bevel=0.002)
    bolts4(k, 0.024, 0.024, 0.0245)
    out(k, "controls/ctl_switch_base.glb", "ctl_switch_base")
    k = mk()
    k.tube((0, 0.028, 0), (0, 0.078, 0), 0.006, "steel")
    k.sphere((0, 0.082, 0), 0.0105, "ctl_red", seg=10)
    out(k, "controls/ctl_switch_lever.glb", "ctl_switch_lever")
    # ---- lever --------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.01, 0), (0.14, 0.02, 0.18), "gunmetal", 0.004)
    k.slab((0, 0.034, 0), (0.07, 0.028, 0.15), "steel", 0.004)
    k.slab((0, 0.049, 0), (0.016, 0.004, 0.13), "rubber", 0.001, occlude=False)           # slot
    for i in range(5):
        k.light((0.045, 0.021, -0.07 + i * 0.035), (0.012, 0.004, 0.008), "glow_cyan")
        k.light((-0.045, 0.021, -0.07 + i * 0.035), (0.012, 0.004, 0.008), "glow_cyan")
    bolts4(k, 0.058, 0.075, 0.021)
    out(k, "controls/ctl_lever_base.glb", "ctl_lever_base")
    k = mk()
    k.tube((0, 0.04, 0), (0, 0.17, 0), 0.012, "steel")
    k.cyl((0, 0.19, 0), 0.02, 0.07, "ctl_yellow", seg=16, bevel=0.01)
    k.cyl((0, 0.2, 0), 0.0165, 0.012, "rubber", seg=16, bevel=0.002, occlude=False)
    k.cyl((0, 0.222, 0), 0.012, 0.006, "g_yellow", seg=12, bevel=0.001, occlude=False)
    out(k, "controls/ctl_lever_stick.glb", "ctl_lever_stick")
    # ---- dial ---------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.008, 0), (0.08, 0.016, 0.08), "gunmetal", 0.004)
    k.cyl((0, 0.019, 0), 0.034, 0.008, "steel", seg=28, bevel=0.002)
    for i in range(12):
        a = np.radians(-135 + 270 * i / 11)
        k.light((np.sin(a) * 0.033, 0.0235, np.cos(a) * 0.033), (0.004, 0.003, 0.008), "glow_cyan", R_euler(ry=np.degrees(a)))
    out(k, "controls/ctl_dial_base.glb", "ctl_dial_base")
    k = mk()
    k.cyl((0, 0.035, 0), 0.024, 0.03, "steel", seg=24, bevel=0.003)
    for i in range(16):
        a = 2 * np.pi * i / 16
        k.slab((np.cos(a) * 0.0245, 0.035, np.sin(a) * 0.0245), (0.004, 0.026, 0.006), "rubber", 0.001, ry=-np.degrees(a), occlude=False)
    k.cyl((0, 0.05, 0), 0.02, 0.004, "gunmetal", seg=20, bevel=0.001, occlude=False)
    k.light((0, 0.0525, 0.01), (0.004, 0.002, 0.016), "g_red")
    out(k, "controls/ctl_dial_knob.glb", "ctl_dial_knob")
    # ---- slider -------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.006, 0), (0.26, 0.012, 0.07), "gunmetal", 0.003)
    k.slab((0, 0.0135, 0), (0.22, 0.003, 0.014), "rubber", 0.001, occlude=False)
    for i in range(9):
        k.light((-0.1 + i * 0.025, 0.013, 0.027), (0.003, 0.003, 0.01), "glow_cyan" if i % 4 == 0 else "steel")
    bolts4(k, 0.12, 0.028, 0.0125)
    out(k, "controls/ctl_slider_base.glb", "ctl_slider_base")
    k = mk()
    k.slab((0, 0.027, 0), (0.02, 0.026, 0.034), "ctl_blue", 0.005)
    k.light((0, 0.0405, 0), (0.014, 0.003, 0.004), "g_white")
    out(k, "controls/ctl_slider_knob.glb", "ctl_slider_knob")
    # ---- stick --------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.008, 0), (0.13, 0.016, 0.13), "gunmetal", 0.004)
    k.cyl((0, 0.03, 0), 0.044, 0.03, "steel", seg=24, bevel=0.003)
    k.cyl((0, 0.046, 0), 0.032, 0.012, "rubber", seg=24, bevel=0.003)
    bolts4(k, 0.054, 0.054, 0.017)
    out(k, "controls/ctl_stick_base.glb", "ctl_stick_base")
    k = mk()
    k.tube((0, 0.045, 0), (0, 0.12, 0), 0.014, "steel")
    k.slab((0, 0.19, 0.004), (0.045, 0.14, 0.055), "paint_secondary", 0.014)
    k.cyl((0, 0.262, 0.006), 0.022, 0.012, "gunmetal", seg=14, bevel=0.003)
    k.cyl((0, 0.268, 0.006), 0.012, 0.006, "g_yellow", seg=10, bevel=0.001, occlude=False)           # hat
    k.cyl((0.0, 0.215, 0.036), 0.011, 0.012, "g_red", seg=12, bevel=0.002, axis="z", occlude=False)   # trigger button
    out(k, "controls/ctl_stick_grip.glb", "ctl_stick_grip")
    # ---- pedal --------------------------------------------------------------------------------------
    k = mk()
    k.slab((0, 0.012, -0.03), (0.16, 0.024, 0.2), "gunmetal", 0.005, rx=0)
    k.slab((0, 0.03, -0.11), (0.14, 0.04, 0.05), "steel", 0.006)
    k.cyl((0, 0.03, -0.09), 0.012, 0.15, "steel", axis="x", seg=12, bevel=0.002)
    out(k, "controls/ctl_pedal_base.glb", "ctl_pedal_base")
    k = mk()
    k.slab((0, 0.05, 0.015), (0.14, 0.02, 0.21), "steel", 0.006, rx=-8)
    for i in range(6):
        k.slab((0, 0.0635, -0.05 + i * 0.03), (0.12, 0.007, 0.012), "rubber", 0.002, rx=-8, occlude=False)
    out(k, "controls/ctl_pedal_plate.glb", "ctl_pedal_plate")
    # ---- screen (bar fills in code) -----------------------------------------------------------------
    k = mk()
    k.slab((0, 0.008, 0), (0.2, 0.016, 0.14), "gunmetal", 0.005)
    k.slab((0, 0.0165, 0), (0.18, 0.003, 0.11), "screen_dark", 0.001, occlude=False)
    k.slab((0, 0.0185, 0), (0.17, 0.0015, 0.02), "rubber", 0.0005, occlude=False)      # gauge track
    for i in range(11):
        k.light((-0.085 + i * 0.017, 0.0188, 0.04), (0.002, 0.0015, 0.014), "glow_cyan")
    k.light((0, 0.0188, -0.045), (0.14, 0.0015, 0.004), "glow_cyan")
    k.light((0, 0.0188, -0.052), (0.1, 0.0015, 0.003), "glow_cyan")
    out(k, "controls/ctl_screen.glb", "ctl_screen")
    # ---- lamp ---------------------------------------------------------------------------------------
    k = mk()
    k.cyl((0, 0.008, 0), 0.02, 0.016, "gunmetal", seg=16, bevel=0.003)
    k.cyl((0, 0.0165, 0), 0.016, 0.003, "steel", seg=16, bevel=0.001, occlude=False)
    out(k, "controls/ctl_lamp_base.glb", "ctl_lamp_base")
    for c in COLORS:
        k = mk()
        k.sphere((0, 0.008, 0), 0.0145, "g_" + c, squash=(1, 1.9, 1), cut=0.0, seg=12, occlude=False)
        out(k, f"controls/ctl_lamp_glow_{c}.glb", "lamp_" + c)

    if "--tools" not in sys.argv:   # the older tool models are better; only rebuild them on request
        return res
    # ===================================================== tools
    def grip(k, y0=-0.12, y1=0.05, r=0.028):
        k.tube((0, y0, 0), (0, y1, 0), r, "rubber")
        for y in np.linspace(y0 + 0.02, y1 - 0.02, 5):
            k.cyl((0, y, 0), r * 1.1, 0.008, "gunmetal", seg=12, bevel=0.001, occlude=False)
        k.cyl((0, y0 - 0.005, 0), r * 1.2, 0.015, "steel", seg=12, bevel=0.003)

    k = mk(); grip(k, -0.19, 0.12)                                    # hammer
    k.tube((0, 0.12, 0), (0, 0.3, 0), 0.016, "steel")
    k.slab((0, 0.31, 0.0), (0.09, 0.09, 0.26), "gunmetal", 0.012)
    k.slab((0, 0.31, 0.13), (0.1, 0.1, 0.012), "orange", 0.004)
    k.slab((0, 0.31, -0.13), (0.1, 0.1, 0.012), "orange", 0.004)
    k.light((0.046, 0.31, 0.0), (0.004, 0.03, 0.14), "glow_cyan")
    out(k, "models/tool_hammer.glb", "tool_hammer")

    k = mk(); grip(k, -0.17, 0.05)                                    # welder
    k.slab((0, 0.1, 0.07), (0.07, 0.11, 0.21), "orange", 0.012)
    k.tube((0, 0.1, 0.17), (0, 0.1, 0.28), 0.018, "steel")
    k.cyl((0, 0.1, 0.285), 0.026, 0.02, "gunmetal", axis="z", seg=12, bevel=0.003)
    k.cyl((0, 0.1, 0.298), 0.012, 0.01, "glow_cyan", axis="z", seg=10, bevel=0.001, occlude=False)
    k.cable([(0, -0.17, -0.02), (0.02, -0.19, -0.1), (0.03, -0.05, -0.2)], 0.012)
    out(k, "models/tool_welder.glb", "tool_welder")

    k = mk(); grip(k, -0.2, 0.1)                                      # wrench
    k.slab((0, 0.14, 0), (0.04, 0.2, 0.034), "steel", 0.008)
    k.slab((0, 0.25, 0.0), (0.1, 0.06, 0.034), "steel", 0.01)
    k.slab((0, 0.272, 0.0), (0.05, 0.04, 0.036), "screen_dark", 0.0, occlude=False)
    k.slab((0, 0.04, 0.0), (0.045, 0.016, 0.04), "orange", 0.004)
    out(k, "models/tool_wrench.glb", "tool_wrench")

    k = mk(); grip(k, -0.17, 0.04)                                    # impact driver
    k.slab((0, 0.09, 0.05), (0.075, 0.1, 0.19), "orange", 0.014)
    k.cyl((0, 0.09, 0.2), 0.026, 0.07, "gunmetal", axis="z", seg=14, bevel=0.004)
    k.cyl((0, 0.09, 0.235), 0.012, 0.02, "steel", axis="z", seg=8, bevel=0.002)
    k.slab((0, -0.02, 0.0), (0.06, 0.016, 0.1), "gunmetal", 0.004, rx=-12)
    out(k, "models/tool_impact_driver.glb", "tool_impact_driver")

    k = mk(); grip(k, -0.17, 0.05)                                    # paint sprayer
    k.slab((0, 0.1, 0.0), (0.06, 0.07, 0.15), "gunmetal", 0.012)
    k.cyl((0, 0.17, -0.02), 0.045, 0.14, "paint_primary", seg=18, bevel=0.012)
    k.cyl((0, 0.245, -0.02), 0.03, 0.02, "steel", seg=14, bevel=0.003)
    k.tube((0, 0.1, 0.07), (0, 0.1, 0.17), 0.016, "steel")
    k.cyl((0, 0.1, 0.178), 0.024, 0.02, "gunmetal", axis="z", seg=12, bevel=0.003)
    out(k, "models/tool_paint_sprayer.glb", "tool_paint_sprayer")

    k = mk(); grip(k, -0.13, 0.06)                                    # plasma cutter
    k.slab((0, 0.11, 0.06), (0.065, 0.09, 0.26), "gunmetal", 0.012)
    k.slab((0, 0.159, 0.05), (0.05, 0.012, 0.2), "orange", 0.003, occlude=False)
    k.tube((0, 0.11, 0.18), (0, 0.11, 0.28), 0.014, "steel")
    k.cyl((0, 0.11, 0.285), 0.022, 0.025, "steel", axis="z", seg=12, bevel=0.003)
    k.cyl((0, 0.11, 0.302), 0.012, 0.012, "glow_cyan", axis="z", seg=10, bevel=0.001, occlude=False)
    for z in (-0.04, 0.0, 0.04):
        k.light((0.034, 0.11, z), (0.003, 0.05, 0.01), "glow_cyan")
    out(k, "models/tool_plasma_cutter.glb", "tool_plasma_cutter")
    return res


if __name__ == "__main__":
    build(); print("controls rebuilt (tools: pass --tools to overwrite them)")
