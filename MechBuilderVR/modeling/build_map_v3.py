"""Desert map v3 layout: keeps the old arena (r < 170) and adds the eight districts, roads, a railway, the canyon bridge,
landmark mesas, scatter, spawn pads, pickups and colliders. Writes out/map/desert_layout.json + desert_height.json and
the rail line model. glTF space; the game flips Z."""
import sys, os, json, math, random, pickle
sys.path.insert(0, "/home/claude/mechvr/build")
import numpy as np
import build_map as BM
import map3_plan as MP
from build_map_v2 import props as props_v2, rot_xz
from hs import *
import build_map3_props as B3

OUT = "/home/claude/mechvr/out/map"
OLD = f"{OUT}/desert_layout_v2.json"

def H(x, z): return float(MP.height(x, z))

def rail_line():
    """Both tracks as one model in world coordinates (instance at the origin)."""
    sp = P("rail_line", "Railway", "prop")
    def track(poly, step=2.4):
        pts = []
        for (ax, az), (bx, bz) in zip(poly[:-1], poly[1:]):
            L = math.hypot(bx - ax, bz - az); n = max(1, int(L / step))
            for k in range(n): t = k / n; pts.append((ax + (bx - ax) * t, az + (bz - az) * t))
        pts.append(poly[-1])
        ys = [H(x, z) for (x, z) in pts]
        for i, ((x, z), y) in enumerate(zip(pts, ys)):
            j = min(i + 1, len(pts) - 1); k = max(i - 1, 0)
            yaw = math.degrees(math.atan2(pts[j][1] - pts[k][1], pts[j][0] - pts[k][0]))
            sp.add(box((0.26, 0.16, 2.6), (0, 0, 0), 0.0).rotate("y", -yaw).translate(x, y + 0.08, z), B3.SLEEP)
        for side in (-0.72, 0.72):
            for i in range(len(pts) - 1):
                (x0, z0), (x1, z1) = pts[i], pts[i + 1]
                dx, dz = x1 - x0, z1 - z0; L = math.hypot(dx, dz); nx, nz = -dz / L, dx / L
                a = (x0 + nx * side, ys[i] + 0.27, z0 + nz * side); b = (x1 + nx * side, ys[i + 1] + 0.27, z1 + nz * side)
                sp.add(limb(a, b, [(0, 0.08, 0.14), (1, 0.08, 0.14)]), B3.RAILM, None)
        return pts
    track(MP.RAIL)
    siding = [(x, z - 7.0) for (x, z) in [(-70, -360.5), (-20, -362), (40, -362), (95, -363)]]
    track(siding)
    return sp

def along(poly, s):
    """Point and heading (deg, x-axis based) at arc length s along a polyline."""
    for (ax, az), (bx, bz) in zip(poly[:-1], poly[1:]):
        L = math.hypot(bx - ax, bz - az)
        if s <= L:
            t = s / L; return ax + (bx - ax) * t, az + (bz - az) * t, math.degrees(math.atan2(bz - az, bx - ax))
        s -= L
    (ax, az), (bx, bz) = poly[-2], poly[-1]
    return bx, bz, math.degrees(math.atan2(bz - az, bx - ax))

def layout_v3():
    old = json.load(open(OLD))
    P2 = props_v2()
    P3 = B3.props3()
    inst, placed = [], []
    def hold(x, z): return float(BM.height(x, z))
    # ---- keep the old arena, re-seated on the new ground
    far_old = {(s["x"], s["z"]) for s in old["spawns"] if s.get("far")}
    for i in old["instances"]:
        r = math.hypot(i["x"], i["z"])
        if r > 168: continue
        if i["t"] == "spawn_pad" and (i["x"], i["z"]) in far_old: continue
        if i["t"].startswith("mesa"): continue
        j = dict(i); j["y"] = round(i["y"] - hold(i["x"], i["z"]) + H(i["x"], i["z"]), 2)
        inst.append(j)
    spawns = [dict(s, zone="outpost") for s in old["spawns"] if not s.get("far")]
    cols = []
    for c in old["colliders"]:
        x, z, r, top = c
        if math.hypot(x, z) > 168: continue
        cols.append([x, z, r, round(top - hold(x, z) + H(x, z), 2)])
    # mesa colliders were absolute 40 m; the two inner mesas are gone with the old ring, keep any others that survived
    pickups = []
    for p in old["pickups"]:
        if math.hypot(p["x"], p["z"]) > 168: continue
        y = p["y"] if (p["x"], p["z"]) == (0, 0) else round(p["y"] - hold(p["x"], p["z"]) + H(p["x"], p["z"]), 2)
        pickups.append(dict(p, y=y))
    # ---- placing helpers
    def add(t, x, z, yaw=0.0, s=1.0, dy=-0.05, y=None, collide=True):
        yy = H(x, z) + dy if y is None else y
        d = dict(t=t, x=round(x, 2), z=round(z, 2), y=round(yy, 2), yaw=round(yaw, 1), s=s)
        inst.append(d); placed.append(d)
        src = P3.get(t) or (P2[t] if t in P2 else None)
        if collide and src is not None:
            _, circles, top = src
            for (lx, lz, rr) in circles:
                wx, wz = rot_xz(lx * s, lz * s, yaw)
                cols.append([round(x + wx, 2), round(z + wz, 2), round(rr * s, 2), round(yy + top * s, 2)])
        return d
    def at(name, dx, dz): cx, cz = MP.D[name]; return cx + dx, cz + dz
    def pad(name, dx, dz):
        x, z = at(name, dx, dz)
        inst.append(dict(t="spawn_pad", x=round(x, 2), z=round(z, 2), y=round(H(x, z) + 0.02, 2), yaw=0, s=1.0))
        spawns.append(dict(x=round(x, 2), z=round(z, 2), yawToCentre=round(math.degrees(math.atan2(-x, -z)), 1), far=True, zone=name))
    kinds = ["repair", "coolant", "shield"]
    def pickup(name, dx, dz, k):
        x, z = at(name, dx, dz); y = H(x, z)
        inst.append(dict(t="pickup_pad", x=round(x, 2), z=round(z, 2), y=round(y, 2), yaw=0, s=1.0))
        pickups.append(dict(x=round(x, 2), z=round(z, 2), y=round(y + 0.2, 2), kind=kinds[k % 3]))
    # ---- refinery
    for (dx, dz, t) in [(-30, -22, "tank_big"), (-30, 6, "tank_big_g"), (-6, -34, "tank_big"), (18, -34, "tank_big_g")]:
        add(t, *at("refinery", dx, dz), yaw=dx * 3)
    add("refinery_column", *at("refinery", 4, 10), yaw=20)
    add("process_unit", *at("refinery", 28, 4), yaw=0)
    add("pipe_rack", *at("refinery", -4, -12), yaw=0)
    add("pipe_rack", *at("refinery", 30, -22), yaw=90)
    add("tank_bullet", *at("refinery", -12, 26), yaw=0)
    add("tank_bullet", *at("refinery", 8, 30), yaw=10)
    add("cstack_a", *at("refinery", 44, 26), yaw=30)
    add("walls_a", *at("refinery", -46, 30), yaw=90)
    add("ctip", *at("refinery", 40, -44), yaw=60)
    add("pylon", *at("refinery", -50, -40), yaw=30)
    pad("refinery", -58, 50); pad("refinery", 60, 46)
    pickup("refinery", -14, 6, 0); pickup("refinery", 18, -10, 1)
    # ---- ghost town (main street along X at the district's z)
    north = [(-40, "house_a1"), (-24, "house_b1"), (-8, "house_a2"), (22, "house_b2"), (38, "house_a1")]
    south = [(-36, "house_b2"), (-18, "house_a2"), (10, "house_b1"), (28, "house_a1"), (44, "house_b1")]
    for dx, t in north: add(t, *at("town", dx, -14), yaw=180)
    for dx, t in south: add(t, *at("town", dx, 14), yaw=0)
    add("house_a2", *at("town", -30, -40), yaw=200)
    add("house_b2", *at("town", 14, 44), yaw=10)
    add("water_tower", *at("town", 6, -40))
    add("ctip", *at("town", 4, 1), yaw=30)
    add("walls_b", *at("town", -30, 0), yaw=90)
    add("cstack_b", *at("town", 54, 0), yaw=90)
    add("wreck", *at("town", -60, 22), yaw=150)
    pad("town", -66, -40); pad("town", 40, 66)
    pickup("town", 6, -4, 2); pickup("town", -48, 6, 0)
    # ---- salt flats: solar farm and turbines
    for row, dz in enumerate((-44, -30, -16, -2, 12)):
        for dx in (-50, -14, 22):
            if (row, dx) in ((2, -14),): continue          # a gap in the middle of the farm
            add("solar_row", *at("saltflat", dx + (row % 2) * 4, dz), yaw=0)
    for (dx, dz, yaw) in [(-78, -60, 20), (70, -52, 40), (60, 66, 10), (-70, 62, 70), (6, 80, 30)]:
        add("wind_turbine", *at("saltflat", dx, dz), yaw=yaw)
    add("bunker", *at("saltflat", 4, 44), yaw=180)
    add("walls_a", *at("saltflat", -30, 40), yaw=20)
    add("ctip", *at("saltflat", 44, 34), yaw=110)
    pad("saltflat", -96, -6); pad("saltflat", 92, 10)
    pickup("saltflat", -4, -9, 1); pickup("saltflat", 30, 50, 0)
    # ---- dune sea: a few wrecks between the big dunes
    add("wreck", *at("dunes", 0, 0), yaw=60)
    add("ctip", *at("dunes", -26, -30), yaw=10)
    add("ridge_b", *at("dunes", 34, -20), yaw=120)
    add("ridge_a", *at("dunes", -40, 26), yaw=40)
    add("bunker", *at("dunes", 30, 30), yaw=200)
    pad("dunes", -10, -60); pad("dunes", 60, 30)
    pickup("dunes", 12, -8, 2)
    # ---- canyon: the broken bridge, boulders on the floor, a bunker on the far rim
    bx, bz, byaw = MP.bridge_pose()
    by = float(MP.level(bx, bz))
    add("bridge_broken", bx, bz, yaw=byaw, y=by)
    # flip side so the hanging span sits in the canyon: deck X is across the canyon at this yaw
    for k in range(0, 900, 55):
        x, z, hd = along(MP.CANYON, k)
        if math.hypot(x - bx, z - bz) < 40 or math.hypot(x, z) > 430: continue
        off = random.Random(k).uniform(-7, 7)
        nx, nz = -math.sin(math.radians(hd)), math.cos(math.radians(hd))
        add("rock_big", x + nx * off, z + nz * off, yaw=k * 7, s=round(random.Random(k + 1).uniform(1.3, 2.4), 2), dy=-0.6)
    ux, uz = math.cos(math.radians(-byaw)), math.sin(math.radians(-byaw))
    for sgn in (-1, 1):
        cx, cz = bx + ux * sgn * 60, bz + uz * sgn * 60
        add("walls_b" if sgn < 0 else "bunker", cx, cz, yaw=byaw + (0 if sgn < 0 else 180))
    pad("canyon", 40, -60); pad("canyon", -70, 20)
    pickup("canyon", 30, -40, 1)
    # ---- radar hill
    add("radar_dish", *at("radar", -12, -8), yaw=-60, dy=0.0)
    add("radar_hut", *at("radar", 18, 16), yaw=30)
    add("pylon", *at("radar", 26, -26), yaw=10)
    add("walls_a", *at("radar", 46, 4), yaw=90)
    add("bunker", *at("radar", -30, 30), yaw=-60)
    add("cstack_a", *at("radar", 8, -40), yaw=15)
    pad("radar", 70, -50); pad("radar", 66, 56)
    pickup("radar", 0, 10, 2); pickup("radar", -36, -24, 0)
    # ---- crash site
    add("dropship_wreck", *at("crash", 10, 4), yaw=35, dy=0.4)
    add("wreck", *at("crash", -26, -24), yaw=120)
    add("ctip", *at("crash", 44, 26), yaw=80)
    add("walls_b", *at("crash", -40, 22), yaw=50)
    for k in range(6):
        a = k / 6 * 6.283 + 0.4; cx, cz = at("crash", 18 + 40 * math.cos(a), 6 + 40 * math.sin(a))
        add("rock_big", cx, cz, yaw=k * 50, s=1.2, dy=-0.4)
    pad("crash", 66, 40); pad("crash", -60, 50)
    pickup("crash", 18, 6, 1)
    # ---- rail yard: tracks, station, trains
    add("rail_line", 0, 0, y=0.0, collide=False)
    sx, sz = at("railyard", 0, 0)
    rz = float(np.interp(sx, [p[0] for p in MP.RAIL], [p[1] for p in MP.RAIL]))
    add("rail_station", sx, rz + 6.0, yaw=0, dy=-0.1)
    def train(poly, s0, cars):
        s = s0
        for t, L in cars:
            x, z, hd = along(poly, s + L / 2)
            add(t, x, z, yaw=-hd, dy=0.3)
            s += L + 1.2
    train(MP.RAIL, 470, [("locomotive", 17.0), ("boxcar_r", 14.5), ("tankcar", 13.5), ("boxcar_o", 14.5), ("boxcar_b", 14.5)])
    train(MP.RAIL, 760, [("tankcar", 13.5), ("tankcar", 13.5), ("boxcar_r", 14.5)])
    siding = [(x, z - 7.0) for (x, z) in [(-70, -360.5), (-20, -362), (40, -362), (95, -363)]]
    train(siding, 20, [("boxcar_b", 14.5), ("boxcar_o", 14.5), ("tankcar", 13.5)])
    train(MP.RAIL, 120, [("boxcar_o", 14.5), ("boxcar_r", 14.5)])
    add("cstack_b", *at("railyard", 50, 22), yaw=0)
    add("cstack_a", *at("railyard", -46, 24), yaw=10)
    add("walls_a", *at("railyard", 0, 30), yaw=0)
    pad("railyard", -60, 46); pad("railyard", 70, 44)
    pickup("railyard", -20, 16, 0); pickup("railyard", 30, 16, 2)
    # ---- landmark mesas and rock outcrops in the open ground between districts
    rnd = random.Random(77)
    def clear(x, z, need):
        if math.hypot(x, z) < 190 or math.hypot(x, z) > 400: return False
        if any(math.hypot(x - cx, z - cz) < 110 for (cx, cz) in MP.D.values()): return False
        if any(float(MP.seg_dist(x, z, r)) < need for r in MP.ROADS): return False
        if float(MP.seg_dist(x, z, MP.CANYON)) < need + 20 or float(MP.seg_dist(x, z, MP.RAIL)) < need: return False
        return all(math.hypot(x - p["x"], z - p["z"]) > need for p in placed)
    mesas = 0
    for _ in range(4000):
        if mesas >= 6: break
        a = rnd.uniform(0, 6.283); r = rnd.uniform(200, 380); x, z = r * math.cos(a), r * math.sin(a)
        if not clear(x, z, 45): continue
        t = ["mesa_a", "mesa_b", "mesa_c"][mesas % 3]; s = {"mesa_a": 0.42, "mesa_b": 0.6, "mesa_c": 0.32}[t]
        y = min(H(x + dx, z + dz) for dx in (-12, 0, 12) for dz in (-12, 0, 12)) - 1.0
        add(t, x, z, yaw=rnd.uniform(0, 360), s=s, y=y, collide=False)
        rr = {"mesa_a": 28, "mesa_b": 18, "mesa_c": 40}[t] * s
        cols.append([round(x, 2), round(z, 2), round(rr, 1), round(y + 40 * s + 6, 1)])
        mesas += 1
    # scatter: rocks and cacti, denser near the mountains, none on roads or in buildings
    n = 0
    for _ in range(20000):
        if n >= 230: break
        a = rnd.uniform(0, 6.283); r = 170 + 260 * math.sqrt(rnd.random()); x, z = r * math.cos(a), r * math.sin(a)
        if any(float(MP.seg_dist(x, z, rd)) < 9 for rd in MP.ROADS) or float(MP.seg_dist(x, z, MP.RAIL)) < 9: continue
        if any(math.hypot(x - p["x"], z - p["z"]) < 14 for p in placed if not p["t"].startswith(("rock", "cactus"))): continue
        if any(math.hypot(x - s_["x"], z - s_["z"]) < 7 for s_ in spawns): continue
        k = rnd.random()
        if k < 0.5:
            s = round(rnd.uniform(0.7, 2.6), 2); t = f"rock_{rnd.randrange(4)}"
            d = add(t, x, z, yaw=rnd.uniform(0, 360), s=s, dy=-0.15 * s, collide=False)
            if s > 1.5: cols.append([d["x"], d["z"], round(0.9 * s, 2), round(d["y"] + 0.7 * s, 2)])
        elif k < 0.58:
            s = round(rnd.uniform(0.9, 1.8), 2)
            d = add("rock_big", x, z, yaw=rnd.uniform(0, 360), s=s, dy=-0.5, collide=False)
            cols.append([d["x"], d["z"], round(2.8 * s, 2), round(d["y"] + 2.6 * s, 2)])
        else:
            if float(MP.seg_dist(x, z, MP.CANYON)) < 40: continue
            add(f"cactus_{rnd.randrange(3)}", x, z, yaw=rnd.uniform(0, 360), s=round(rnd.uniform(0.7, 1.4), 2), dy=-0.05, collide=False)
        n += 1
    # spawn pads must be clear of every collider
    for s_ in spawns:
        for c in cols:
            if math.hypot(s_["x"] - c[0], s_["z"] - c[1]) < c[2] + 4.0 and s_.get("far"):
                raise SystemExit(f"pad {s_} blocked by {c}")
    zones = [dict(id=k, name=MP.NAMES[k], x=v[0], z=v[1], r=90 if k != "outpost" else 170) for k, v in MP.D.items()]
    return dict(instances=inst, spawns=spawns, colliders=cols, pickups=pickups, zones=zones, size=MP.SIZE, playRadius=MP.PLAY_R), P3

def height_json():
    xs = np.linspace(-MP.SIZE / 2, MP.SIZE / 2, MP.NJ)
    X, Z = np.meshgrid(xs, xs)            # row = z, col = x
    Hh = MP.height(X, Z)
    json.dump(dict(size=MP.SIZE, n=MP.NJ, h=[round(float(v), 2) for v in Hh.flatten()]), open(f"{OUT}/desert_height.json", "w"), separators=(",", ":"))
    return Hh

if __name__ == "__main__":
    import shutil
    if not os.path.exists(OLD): shutil.copy(f"{OUT}/desert_layout.json", OLD)
    data, P3 = layout_v3()
    json.dump(data, open(f"{OUT}/desert_layout.json", "w"), separators=(",", ":"))
    print("layout:", len(data["instances"]), "instances,", len(data["colliders"]), "colliders,", len(data["spawns"]), "spawns,", len(data["pickups"]), "pickups")
    height_json(); print("height grid", os.path.getsize(f"{OUT}/desert_height.json") // 1024, "KB")
    rl = rail_line()
    pickle.dump({"rail_line": rl.mesh(ao=False)}, open("/tmp/map3_rail.pkl", "wb"))
    print("rail tris", rl.tris())
