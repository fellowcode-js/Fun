"""Writes two example custom parts (what the in-game Workshop saves) and renders them on a mech."""
import sys, json
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *
import build_mech as b
import build_prims as bp

OUT = "/home/claude/mechvr/project/MechBuilderVR/app/src/main/assets/starter_parts"
V = lambda *a: [float(x) for x in a]
def S(t, layer, pos, rot, size): return dict(t=t, l=layer, p=V(*pos), r=V(*rot), s=V(*size))

lance = dict(id="custom_example_lance", name="Gauss Lance", category="weapon", fire="rail", shapes=[
    S("box", "secondary", (0, 0, 0.35), (0, 0, 0), (0.30, 0.30, 0.70)),
    S("cylinder", "dark", (0, 0, 1.25), (90, 0, 0), (0.12, 1.6, 0.12)),
    S("cylinder", "steel", (0, 0, 2.10), (90, 0, 0), (0.17, 0.12, 0.17)),
    S("box", "glow_cyan", (0.09, 0, 1.3), (0, 0, 0), (0.025, 0.05, 1.3)),
    S("box", "glow_cyan", (-0.09, 0, 1.3), (0, 0, 0), (0.025, 0.05, 1.3)),
    S("torus", "accent", (0, 0, 0.85), (90, 0, 0), (0.36, 0.36, 0.36)),
    S("torus", "accent", (0, 0, 1.35), (90, 0, 0), (0.30, 0.30, 0.30)),
    S("wedge", "primary", (0, 0.2, 0.30), (0, 0, 0), (0.22, 0.14, 0.5)),
])
crown = dict(id="custom_example_crown", name="Radar Crown", category="accessory", fire="gun", shapes=[
    S("cylinder", "dark", (0, 0.05, 0), (0, 0, 0), (0.28, 0.10, 0.28)),
    S("cylinder", "steel", (0, 0.35, 0), (0, 0, 0), (0.05, 0.6, 0.05)),
    S("dome", "primary", (0, 0.62, 0), (180, 0, 0), (0.7, 0.35, 0.7)),
    S("sphere", "glow_red", (0, 0.68, 0), (0, 0, 0), (0.07, 0.07, 0.07)),
    S("torus", "accent", (0, 0.5, 0), (0, 0, 0), (0.5, 0.5, 0.5)),
    S("box", "secondary", (0.0, 0.2, 0), (0, 0, 0), (0.22, 0.14, 0.22)),
])
for d in (lance, crown):
    json.dump(d, open(f"{OUT}/{d['id']}.json", "w"), indent=1)

# ---- preview: rebuild the shapes the way the game places them (Z flipped for the glTF-front-is--Z preview frame)
SH = {k: bp.centre(v) for k, v in bp.shapes().items()}
for k in ("pyramid", "capsule"):
    ext = np.array(SH[k].bounds()[1]) - np.array(SH[k].bounds()[0]); SH[k] = SH[k].scale(*(1 / ext))
LAY = bp.LAYERS
def custom_mesh(d):
    parts = []
    for sh in d["shapes"]:
        m = SH[sh["t"]].copy()
        m = m.scale(*sh["s"])
        for ax, ang in zip("xyz", sh["r"]):
            if ang: m = m.rotate(ax, ang)
        m = m.translate(sh["p"][0], sh["p"][1], -sh["p"][2])
        parts.append(part(m, LAY[sh["l"]]))
    return parts

class Fake(PartSpec): pass
def fake(d):
    sp = Fake(d["id"], d["name"], d["category"])
    for p in custom_mesh(d): sp.pieces.append(p)
    return sp
if __name__ == "__main__":
    import numpy as np
    lance_sp, crown_sp = fake(lance), fake(crown)
    for sp in (lance_sp, crown_sp):
        preview_mesh(sp.mesh(ao=False), f"/home/claude/mechvr/build/pv_{sp.id}.png", size=420, views=("iso", "right"))
    print("ok", lance_sp.tris(), crown_sp.tris())
