"""assets/fx/vignette.glb: stacked black annuli (stepped soft edge) facing the eye, 0.15 m in front of the head.
Inner radii step from 0.13 to 0.30 m; scaled at runtime to narrow the view while moving."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from sdfkit import write_glb

LAYERS = 8
Z = 0.15
mats, prims = [], []
for k in range(LAYERS):
    a = 0.13 + 0.17 * k / (LAYERS - 1)             # inner radius
    alpha = 0.13 if k < LAYERS - 1 else 0.95       # the last ring is the near-solid outer mask
    r_in = a if k < LAYERS - 1 else 0.33
    r_out = 0.7
    seg = 48
    v, f = [], []
    for j in range(seg):
        t0, t1 = 2 * np.pi * j / seg, 2 * np.pi * (j + 1) / seg
        base = len(v)
        for t, r in ((t0, r_in), (t1, r_in), (t1, r_out), (t0, r_out)):
            v.append((np.cos(t) * r, np.sin(t) * r, Z + k * 0.0004))
        f += [(base, base + 1, base + 2), (base, base + 2, base + 3)]
    v = np.array(v); n = np.tile([0, 0, -1.0], (len(v), 1))
    mats.append(dict(name=f"v{k}", color=(0, 0, 0, alpha), rough=1.0, blend=True, unlit=True, double=True))
    prims.append((v, n, np.array(f), k))
out = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "fx", "vignette.glb")
print("vignette tris", write_glb(out, prims, mats, "vignette"))
