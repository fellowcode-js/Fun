"""Contact-sheet spec for the offline viewer. python3 sheet.py out.json az dir id1 id2 ... (files under dir)"""
import json, math, sys
out, az, d = sys.argv[1], float(sys.argv[2]), sys.argv[3]
ids = sys.argv[4:]
step = 5.2
n = len(ids)
objs = [{"url": f"/gen/{d}/{i}.glb", "pos": [(k - (n - 1) / 2) * step, 0, 0]} for k, i in enumerate(ids)]
r = max(10, step * n * 0.9); a = math.radians(az)
json.dump({"w": 1500, "h": 600 if n > 2 else 900, "objects": objs, "cam": [math.sin(a) * r, 3.2, math.cos(a) * r], "target": [0, 1.6, 0],
           "fov": 28 if n > 2 else 38, "floor": True, "bg": "#7d93ab", "shadows": True}, open(out, "w"))
