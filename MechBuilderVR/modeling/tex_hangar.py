"""Bake and export the hangar sections with AO + baked lamp light, plus the terminal and board."""
import sys, os, time
sys.path.insert(0, "/home/claude/mechvr/build")
import texkit, build_hangar as B
OUT = "/home/claude/mechvr/out/lobby"; TEX = OUT + "/tex"
secs = B.all_sections()
sizes = {"hangar_floor": 1024, "hangar_walls": 1024, "hangar_roof": 1024, "hangar_pad": 1024, "hangar_gantry": 1024, "hangar_props": 1024, "hangar_spares": 512}
only = set(sys.argv[1:])
for name, sp in secs.items():
    if only and name not in only: continue
    t = time.time()
    m = sp.mesh(ao=False)
    mt = texkit.tintable(m, name, TEX, size=sizes.get(name, 1024), ao_dist=1.2 if name != "hangar_spares" else 0.35, lights=B.LIGHTS, ambient=0.6, grime=0.7)
    n = texkit.export(mt, name, f"{OUT}/{name}.glb")
    print(name, m.tri_count, f"{n // 1024}KB", f"{time.time() - t:.0f}s", flush=True)
print("HANGAR DONE")
