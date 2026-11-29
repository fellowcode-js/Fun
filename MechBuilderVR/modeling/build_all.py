import os, sys, json, time
sys.path.insert(0, "/home/claude/mechvr/build")
from tlib import *
import tool_hammer, tool_others
from hand_lib import make_hand, orient

OUT = "/home/claude/mechvr/out"
SHOTS = "/home/claude/mechvr/out/screens"
os.makedirs(SHOTS, exist_ok=True)
report = {}

tools = {"hammer": tool_hammer.build, **tool_others.TOOLS}
for name, fn in tools.items():
    P = fn()
    glb, tris = ship(f"tool_{name}", P, OUT)
    preview(P, f"{SHOTS}/tool_{name}.png", size=440)
    lo = np.min([np.array(m.bounds()[0]) for m in P.values()], 0); hi = np.max([np.array(m.bounds()[1]) for m in P.values()], 0)
    report[f"tool_{name}"] = {"tris": tris, "parts": len(P), "size_m": [round(float(x), 3) for x in (hi - lo)]}
    print(name, tris, report[f"tool_{name}"]["size_m"], flush=True)

poses = {"open": dict(curl=16, spread=9, fist=0.0, thumb_out=8), "grip": dict(curl=70, spread=0, fist=0.95, thumb_out=-15)}
for side in ("l", "r"):
    for pname, kw in poses.items():
        h, cuff, band = make_hand(side, target=7500, **kw)
        P = {"glove": orient(h, side), "cuff": orient(cuff, side), "band": orient(band, side)}
        nm = f"hand_{side}_{pname}"
        glb, tris = ship(nm, P, OUT)
        preview(P, f"{SHOTS}/{nm}.png", size=440, views=("iso", "front", "right", "top", "iso_back"))
        report[nm] = {"tris": tris, "parts": 3}
        print(nm, tris, flush=True)
json.dump(report, open(f"{OUT}/model_report.json", "w"), indent=1)
