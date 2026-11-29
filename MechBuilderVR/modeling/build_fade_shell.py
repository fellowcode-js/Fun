"""assets/fx/fade_shell.glb: a small black sphere facing inward, put around the head to fade the view."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from sdfkit import write_glb

R, NU, NV = 0.25, 32, 16
v, n = [], []
for i in range(NV + 1):
    th = np.pi * i / NV
    for j in range(NU + 1):
        ph = 2 * np.pi * j / NU
        d = np.array([np.sin(th) * np.cos(ph), np.cos(th), np.sin(th) * np.sin(ph)])
        v.append(d * R); n.append(-d)
f = []
for i in range(NV):
    for j in range(NU):
        a = i * (NU + 1) + j; b = a + NU + 1
        f += [[a, a + 1, b], [a + 1, b + 1, b]]  # wound to face the centre
out = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "fx", "fade_shell.glb")
print(write_glb(out, [(np.array(v), np.array(n), np.array(f), 0)],
                [dict(name="fade", color=(0, 0, 0, 1), rough=1.0, blend=True, unlit=True, double=True)], "fade_shell"))
