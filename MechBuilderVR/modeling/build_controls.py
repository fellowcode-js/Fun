"""Cockpit control models. Each control = a fixed base + a moving part (separate GLBs, same origin: the pivot on the panel).
Mount surface normal is +Y. Metres."""
import sys, os
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *

OUT = "/home/claude/mechvr/out/controls"
os.makedirs(OUT, exist_ok=True)

COLS = {"red": (0.90, 0.12, 0.10), "green": (0.15, 0.80, 0.25), "yellow": (0.98, 0.80, 0.10), "blue": (0.15, 0.45, 0.95), "white": (0.92, 0.92, 0.92)}
def capmat(c, glow=False):
    rgb = COLS[c]
    return M(f"ctl_{c}", rgb, 0.0, 0.35, emis=(tuple(x * 0.9 for x in rgb) if glow else (0, 0, 0)))

def base_plate(sp, w=0.07, h=0.012):
    sp.add(box((w, h, w), (0, h / 2, 0), 0.004, 1), DARK)
    for sx in (-1, 1):
        for sz in (-1, 1):
            sp.add(cyl((sx * (w / 2 - 0.007), h, sz * (w / 2 - 0.007)), (sx * (w / 2 - 0.007), h + 0.003, sz * (w / 2 - 0.007)), 0.0035, 0.0035, 8), IRON)

def S(name): return PartSpec(name, name, "control")

def build():
    out = {}
    # ---- button
    b = S("ctl_button_base"); base_plate(b, 0.07, 0.012)
    b.add(cyl((0, 0.012, 0), (0, 0.030, 0), 0.026, 0.026, 24), IRON)
    b.add(prims.torus(0.026, 0.004, 24, 6).translate(0, 0.030, 0), DARK)
    out["ctl_button_base"] = b
    for c in COLS:
        cap = S(f"ctl_button_cap_{c}")
        cap.add(cyl((0, 0.028, 0), (0, 0.046, 0), 0.021, 0.019, 24), capmat(c))
        cap.add(cyl((0, 0.046, 0), (0, 0.048, 0), 0.016, 0.016, 20), capmat(c, True))
        out[f"ctl_button_cap_{c}"] = cap
    # ---- toggle switch
    b = S("ctl_switch_base"); base_plate(b, 0.06, 0.012)
    b.add(cyl((0, 0.012, 0), (0, 0.026, 0), 0.016, 0.019, 18), IRON)
    b.add(sph(0.018, (0, 0.026, 0), 12), DARK)
    out["ctl_switch_base"] = b
    h = S("ctl_switch_lever")  # pivot at (0, 0.026, 0); lever points +Y
    h.add(cyl((0, 0.026, 0), (0, 0.075, 0), 0.007, 0.006, 12), IRON)
    h.add(sph(0.012, (0, 0.078, 0), 12), capmat("red"))
    out["ctl_switch_lever"] = h
    # ---- throttle lever
    b = S("ctl_lever_base"); base_plate(b, 0.14, 0.014)
    b.add(box((0.06, 0.03, 0.18), (0, 0.03, 0), 0.006, 1), DARK)           # slot housing
    b.add(box((0.012, 0.004, 0.15), (0, 0.046, 0), 0.001, 1), BLACK)       # slot
    for z in np.linspace(-0.065, 0.065, 5):
        b.add(box((0.05, 0.002, 0.004), (0, 0.0455, z), 0.0005, 1), GLOWC)
    out["ctl_lever_base"] = b
    h = S("ctl_lever_stick")   # pivot at (0, 0.04, 0)
    h.add(cyl((0, 0.04, 0), (0, 0.17, 0), 0.010, 0.008, 12), IRON)
    h.add(box((0.028, 0.07, 0.05), (0, 0.19, 0), 0.01, 2), capmat("yellow"))
    h.add(cyl((0, 0.04, 0), (0.0, 0.05, 0), 0.02, 0.02, 14), DARK)
    out["ctl_lever_stick"] = h
    # ---- dial
    b = S("ctl_dial_base"); base_plate(b, 0.08, 0.012)
    b.add(cyl((0, 0.012, 0), (0, 0.020, 0), 0.036, 0.036, 28), DARK)
    for a in np.linspace(-135, 135, 11):
        r = math.radians(a)
        b.add(box((0.004, 0.003, 0.009), (0.038 * math.sin(r), 0.021, -0.038 * math.cos(r)), 0.0005, 1), GLOWC if abs(a) < 136 else IRON)
    out["ctl_dial_base"] = b
    k = S("ctl_dial_knob")
    k.add(cyl((0, 0.020, 0), (0, 0.048, 0), 0.026, 0.024, 28), IRON)
    k.add(prims.torus(0.026, 0.003, 24, 6).translate(0, 0.036, 0), DARK)
    k.add(box((0.005, 0.003, 0.022), (0, 0.0485, -0.012), 0.001, 1), capmat("red", True))
    out["ctl_dial_knob"] = k
    # ---- slider (track along X)
    b = S("ctl_slider_base"); base_plate(b, 0.07, 0.012)
    b.sections = None
    b.add(box((0.26, 0.012, 0.05), (0, 0.006, 0), 0.004, 1), DARK)
    b.add(box((0.21, 0.004, 0.010), (0, 0.014, 0), 0.001, 1), BLACK)
    for x in np.linspace(-0.10, 0.10, 9):
        b.add(box((0.003, 0.002, 0.012), (x, 0.0135, -0.019), 0.0004, 1), GLOWC)
    out["ctl_slider_base"] = b
    k = S("ctl_slider_knob")
    k.add(box((0.02, 0.026, 0.034), (0, 0.027, 0), 0.006, 2), capmat("blue"))
    k.add(box((0.004, 0.004, 0.034), (0, 0.041, 0), 0.0008, 1), GLOWC)
    out["ctl_slider_knob"] = k
    # ---- joystick
    b = S("ctl_stick_base"); base_plate(b, 0.13, 0.014)
    b.add(cyl((0, 0.014, 0), (0, 0.045, 0), 0.05, 0.036, 24), DARK)
    b.add(prims.torus(0.036, 0.006, 24, 8).translate(0, 0.045, 0), IRON)
    out["ctl_stick_base"] = b
    g = S("ctl_stick_grip")    # pivot (0, 0.045, 0)
    g.add(cyl((0, 0.045, 0), (0, 0.16, 0), 0.011, 0.010, 14), IRON)
    g.add(obox((0, 0.15, 0), (0.0, 0.25, 0.0), 0.05, 0.055, 0.02, 2), SECONDARY)
    g.add(cyl((0, 0.255, 0.0), (0, 0.262, 0.0), 0.012, 0.012, 14), capmat("red", True))
    g.add(sph(0.009, (0.0, 0.21, -0.03), 10), capmat("yellow"))
    out["ctl_stick_grip"] = g
    # ---- pedal
    b = S("ctl_pedal_base"); base_plate(b, 0.16, 0.012)
    b.add(box((0.16, 0.05, 0.05), (0, 0.025, 0.11), 0.008, 1), DARK)
    out["ctl_pedal_base"] = b
    p = S("ctl_pedal_plate")   # pivot at heel (0,0.03,0.09), rises toward -Z
    p.add(side_ext([(0.09, 0.025), (-0.12, 0.05), (-0.12, 0.065), (0.09, 0.045)], -0.07, 0.07, 0.006, 1), IRON)
    for z in np.linspace(-0.09, 0.05, 5):
        p.add(box((0.12, 0.004, 0.008), (0, 0.062 - (z + 0.12) * 0.1 + 0.012, z), 0.001, 1), BLACK)
    out["ctl_pedal_plate"] = p
    # ---- screen + lamps
    s = S("ctl_screen"); 
    s.add(box((0.20, 0.014, 0.14), (0, 0.007, 0), 0.006, 2), DARK)
    s.add(box((0.17, 0.004, 0.11), (0, 0.016, 0), 0.002, 1), GLOWC)
    s.add(box((0.17, 0.003, 0.003), (0, 0.0185, -0.02), 0.0005, 1), BLACK)
    s.add(box((0.17, 0.003, 0.003), (0, 0.0185, 0.0), 0.0005, 1), BLACK)
    s.add(box((0.17, 0.003, 0.003), (0, 0.0185, 0.02), 0.0005, 1), BLACK)
    out["ctl_screen"] = s
    l = S("ctl_lamp_base"); base_plate(l, 0.04, 0.008)
    l.add(cyl((0, 0.008, 0), (0, 0.016, 0), 0.016, 0.016, 18), IRON)
    out["ctl_lamp_base"] = l
    for c in COLS:
        g = S(f"ctl_lamp_glow_{c}")
        g.add(sph(0.014, (0, 0.022, 0), 14), capmat(c, True))
        out[f"ctl_lamp_glow_{c}"] = g
    return out

if __name__ == "__main__":
    specs = build()
    for k, sp in specs.items():
        sc = Scene(k); sc.add(sp.mesh(ao=False), k); sc.export(f"{OUT}/{k}.glb")
    print(len(specs), "controls")
    from PIL import Image, ImageDraw
    groups = [("button", ["ctl_button_base", "ctl_button_cap_red"]), ("switch", ["ctl_switch_base", "ctl_switch_lever"]), ("lever", ["ctl_lever_base", "ctl_lever_stick"]),
              ("dial", ["ctl_dial_base", "ctl_dial_knob"]), ("slider", ["ctl_slider_base", "ctl_slider_knob"]), ("stick", ["ctl_stick_base", "ctl_stick_grip"]),
              ("pedal", ["ctl_pedal_base", "ctl_pedal_plate"]), ("screen", ["ctl_screen"]), ("lamp", ["ctl_lamp_base", "ctl_lamp_glow_green"])]
    G = Image.new("RGB", (5 * 320, 2 * 320), (228, 232, 238)); d = ImageDraw.Draw(G)
    for i, (n, ids) in enumerate(groups):
        m = specs[ids[0]].mesh(ao=False)
        parts = [m] + [specs[j].mesh(ao=False) for j in ids[1:]]
        full = parts[0].merge(*parts[1:]) if len(parts) > 1 else parts[0]
        preview_mesh(full, f"pvc_{n}.png", size=320, views=("iso",))
        G.paste(Image.open(f"pvc_{n}.png").crop((0, 0, 320, 320)), ((i % 5) * 320, (i // 5) * 320)); d.text(((i % 5) * 320 + 8, (i // 5) * 320 + 6), n, fill=(30, 30, 30))
    G.save("/home/claude/mechvr/out/screens/controls_sheet.png")
