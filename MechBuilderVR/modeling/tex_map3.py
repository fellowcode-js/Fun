"""Texture pass for the map v3 props: each one gets its own baked detail texture (AO, cavity, grime, edges). Resumable."""
import sys, os, time, pickle
sys.path.insert(0, "/home/claude/mechvr/build")
import texkit
import build_map3_props as B3

O = "/home/claude/mechvr/out/map"
def job(name, mesh, size, dist, force=False, **kw):
    path = f"{O}/{name}.glb"
    if os.path.exists(path + ".v3done") and not force: return
    t = time.time()
    try:
        mt = texkit.tintable(mesh, name, O + "/tex", size=size, ao_dist=dist, ao_samples=8, **kw)
        n = texkit.export(mt, name, path)
        open(path + ".v3done", "w").write("ok")
        print(name, mesh.tri_count, f"{n // 1024}KB", f"{time.time() - t:.0f}s", flush=True)
    except Exception as e:
        print("FAILED", name, repr(e), flush=True)

if __name__ == "__main__":
    only = set(sys.argv[1:])
    big = {"tank_big", "tank_big_g", "refinery_column", "bridge_broken", "dropship_wreck", "radar_dish", "house_a1", "house_a2", "process_unit"}
    for name, (sp, _, _) in B3.props3().items():
        if only and name not in only: continue
        job(name, sp.mesh(ao=False), 1024 if name in big else 512, 1.2 if name in big else 0.6, force=bool(only), grime=0.75)
    if not only or "rail_line" in only:
        rl = pickle.load(open("/tmp/map3_rail.pkl", "rb"))["rail_line"]
        job("rail_line", rl, 1024, 0.3, force=bool(only), grime=0.6)
    if "rocks" in only:
        import build_map as BM
        from mech_lib import part
        BM.rock = B3.rock3
        for s_ in range(4):
            job(f"rock_{s_}", B3.rock3(s_ * 7 + 1, 1.0, [BM.ROCKR, BM.ROCKT, BM.ROCKD, BM.ROCKR][s_], 0.75), 512, 0.5, force=True, grime=0.6)
        job("rock_big", B3.rock3(41, 3.2, BM.ROCKR, 0.9, 3), 1024, 1.5, force=True, grime=0.6)
    print("MAP3 TEX DONE", flush=True)
