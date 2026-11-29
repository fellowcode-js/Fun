"""Re-export every mech part and pilot piece with a baked detail texture (AO, dirt, edge wear). Resumable."""
import sys, os, time, json
sys.path.insert(0, "/home/claude/mechvr/build")
import texkit
from v3_registry import v3_parts
OUT = "/home/claude/mechvr/out/parts_tex"
TEX = OUT + "/tex"
only = set(sys.argv[1:])
for sp in v3_parts():
    if only and sp.id not in only: continue
    path = f"{OUT}/{sp.id}.glb"
    if os.path.exists(path) and not only: continue
    t = time.time()
    try:
        m = sp.mesh(ao=False)
        mt = texkit.tintable(m, sp.id, TEX, size=512, ao_dist=0.35, ao_samples=8)
        n = texkit.export(mt, sp.id, path)
        print(sp.id, m.tri_count, f"{n // 1024}KB", f"{time.time() - t:.0f}s", flush=True)
    except Exception as e:
        print("FAILED", sp.id, repr(e), flush=True)
print("PARTS DONE", flush=True)
