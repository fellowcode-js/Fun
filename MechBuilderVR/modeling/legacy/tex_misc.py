"""Texture pass for everything else: pilot, hands, cockpit controls, lobby terminal/board, every map prop. Resumable."""
import sys, os, time, pickle
sys.path.insert(0, "/home/claude/mechvr/build")
import texkit
from mech_lib import part

O = "/home/claude/mechvr/out"
def job(name, mesh, folder, size, dist, **kw):
    path = f"{folder}/{name}.glb"
    if os.path.exists(path + ".done"): return
    t = time.time()
    try:
        mt = texkit.tintable(mesh, name, folder + "/tex", size=size, ao_dist=dist, ao_samples=8, **kw)
        n = texkit.export(mt, name, path)
        open(path + ".done", "w").write("ok")
        print(name, mesh.tri_count, f"{n // 1024}KB", f"{time.time() - t:.0f}s", flush=True)
    except Exception as e:
        print("FAILED", name, repr(e), flush=True)

which = set(sys.argv[1:]) or {"pilot", "hands", "controls", "lobby", "map"}

if "pilot" in which:
    import build_pilot as BP
    for sp in [BP.helmet(), BP.torso(), BP.legs(), BP.arm_segment("pilot_arm_upper", 0.30, 0.050, 0.043), BP.arm_segment("pilot_arm_lower", 0.28, 0.043, 0.036, True)]:
        job(sp.id, sp.mesh(ao=False), f"{O}/pilot_tex", 512, 0.06)

if "hands" in which:
    from hand_lib import make_hand, orient
    poses = {"open": dict(curl=16, spread=9, fist=0.0, thumb_out=8), "grip": dict(curl=70, spread=0, fist=0.95, thumb_out=-15)}
    import tlib
    for side in ("l", "r"):
        for pname, kw in poses.items():
            h, cuff, band = make_hand(side, target=7500, **kw)
            ms = [orient(h, side), orient(cuff, side), orient(band, side)]
            # keep the materials the hands were built with
            parts_ = [x for x in ms]
            merged = parts_[0].merge(*parts_[1:])
            job(f"hand_{side}_{pname}", merged, f"{O}/models", 512, 0.02)

if "controls" in which:
    import build_controls as BC
    for k, sp in BC.build().items():
        job(k, sp.mesh(ao=False), f"{O}/controls_tex", 256, 0.02)

if "lobby" in which:
    import build_lobby as BL
    for sp in (BL.terminal(), BL.board()):
        job(sp.id, sp.mesh(ao=False), f"{O}/lobby", 512, 0.15)

if "map" in which:
    import build_map as BM
    meshes, H = BM.build_meshes()
    v2 = pickle.load(open("/tmp/map_v2_meshes.pkl", "rb"))
    for name, items in meshes.items():
        if name in ("desert_terrain", "outpost"): continue
        ms = [part(m, mat) if mat is not None else m for m, mat in items]
        mm = ms[0].merge(*ms[1:]) if len(ms) > 1 else ms[0]
        big = name.startswith("mesa")
        job(name, mm, f"{O}/map", 1024 if big else 512, 6.0 if big else 0.6, grime=0.8)
    for name, mm in v2.items():
        small = name.startswith("pickup")
        job(name, mm, f"{O}/map", 512 if small else 1024, 0.15 if small else 1.5, grime=0.7)
print("MISC DONE", flush=True)
