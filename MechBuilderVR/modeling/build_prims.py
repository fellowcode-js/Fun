"""Paintable primitive shapes for the in-game part builder. Every shape fits ~1 m, centred at the origin, Y up.
Exported once per paint layer so the game can recolour them by material name."""
import sys, os
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *

OUT = "/home/claude/mechvr/out/prims"
os.makedirs(OUT, exist_ok=True)

LAYERS = {"primary": PRIMARY, "secondary": SECONDARY, "accent": ACCENT, "steel": IRON, "dark": DARK,
          "glow_cyan": GLOWC, "glow_hot": GLOWH, "glow_red": GLOWR}

def centre(m):
    b = m.bounds() if callable(getattr(m, "bounds", None)) else m.bounds
    lo, hi = np.array(b[0], float), np.array(b[1], float)
    c = (lo + hi) / 2
    return m.translate(*(-c))

def shapes():
    S = {}
    S["box"] = prims.rounded_box(1, 1, 1, 0.025, 1)
    S["cylinder"] = prims.rounded_cylinder(0.5, 1.0, 0.03, 24, 1)
    S["sphere"] = prims.sphere(0.5, 20)
    S["cone"] = prims.cone(0.5, 1.0, 24) if True else None
    S["wedge"] = prims.wedge(1, 1, 1)
    S["pyramid"] = prims.pyramid(1.0, 1.0) if True else None
    S["torus"] = prims.torus(0.40, 0.10, 28, 10)
    S["capsule"] = prims.capsule(0.3, 0.4, 16) if True else None
    S["hex"] = prims.cylinder(0.5, 1.0, 6)
    S["dome"] = prims.lathe([(0, 0), (0.5, 0), (0.49, 0.08), (0.44, 0.2), (0.34, 0.33), (0.2, 0.43), (0.08, 0.49), (0, 0.5)], 24)
    S["tube"] = prims.pipe(0.5, 0.38, 1.0, 24)
    return S

def build():
    for name, m in shapes().items():
        m = centre(m)
        b0 = m.bounds() if callable(getattr(m, "bounds", None)) else m.bounds
        ext = np.array(b0[1], float) - np.array(b0[0], float)
        if name in ("pyramid", "capsule"):
            m = m.scale(1.0 / ext[0], 1.0 / ext[1], 1.0 / ext[2])
        b = m.bounds() if callable(getattr(m, "bounds", None)) else m.bounds
        for lname, mat in LAYERS.items():
            mm = m.copy().set_material(mat)
            mm.shading = "auto"; mm.smooth_angle = 38.0
            sc = Scene(f"{name}_{lname}"); sc.add(mm, f"{name}_{lname}"); sc.export(f"{OUT}/{name}_{lname}.glb")
        print(name, mm.tri_count, [round(float(x), 2) for x in (np.array(b[1]) - np.array(b[0]))])

if __name__ == "__main__":
    build()
