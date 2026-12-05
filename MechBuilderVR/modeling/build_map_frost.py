"""Generate the Frost Rift map into assets/map (+ sky into res/drawable-nodpi).

    python3 modeling/build_map_frost.py

Writes frost_terrain.glb, frost_height.json, frost_layout.json, minimap_frost.jpg, the prop GLBs and
res/drawable-nodpi/skydome_frost.jpg. Layout coordinates are (x, zg); the game flips z when it loads them.
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
import frost_terrain as T
import frost_props as P

ASSETS = os.path.join(HERE, "..", "app", "src", "main", "assets", "map")
RES = T.RES


def main():
    rng = np.random.default_rng(7)
    xs, h = T.heightfield()
    nrm = T.normals(h)
    gy = lambda x, z: float(T.sample(h, np.array([x]), np.array([z]))[0])
    def flat(x, z):
        i = int(np.clip((x + T.HALF) / T.D, 0, T.N - 1)); j = int(np.clip((z + T.HALF) / T.D, 0, T.N - 1))
        return float(nrm[j, i, 1])

    os.makedirs(ASSETS, exist_ok=True)
    tris = T.build_mesh(h, os.path.join(ASSETS, "frost_terrain.glb"))
    colliders_by_prop, prop_tris = P.build_all(ASSETS)
    T.sky(os.path.join(RES, "skydome_frost.jpg"))

    inst, cols, spawns, pickups, marks = [], [], [], [], []
    taken = []       # (x, z, radius) exclusion circles

    def free(x, z, r):
        return all(np.hypot(x - a, z - b) > r + c for a, b, c in taken)

    def place(name, x, z, yaw=0.0, s=1.0, solid=True, reserve=None):
        y = gy(x, z)
        inst.append(dict(t=name, x=round(x, 2), z=round(z, 2), y=round(y, 2), yaw=round(yaw, 1), s=s))
        if solid:
            a = np.radians(yaw)
            for dx, dz, r, top in colliders_by_prop.get(name, []):
                # local (x, zg) rotated by yaw; the game yaws about +y with sign flipped, so mirror the angle
                rx = dx * np.cos(a) - dz * np.sin(a); rz = dx * np.sin(a) + dz * np.cos(a)
                cols.append([round(x + rx * s, 2), round(z + rz * s, 2), round(r * s, 2), round(y + top * s, 2)])
        if reserve:
            taken.append((x, z, reserve))

    # ---- landmarks --------------------------------------------------------------------------------------
    place("frost_outpost", 0, 0, 0, reserve=38); marks.append((0, 0, "build"))
    place("frost_hangar", 58, -52, 24, reserve=22); marks.append((58, -52, "build"))
    place("frost_tower", -132, 112, 0, reserve=10); marks.append((-132, 112, "tower"))
    place("frost_dish", -150, 130, 30, reserve=8)
    place("frost_wreck", 132, 92, -35, reserve=16)
    for k in range(6):
        place("frost_pylon", -255 + k * 30, 60 - k * 9, 90, reserve=4)

    # ---- spawn pads -------------------------------------------------------------------------------------
    def spawn(x, z, far):
        place("frost_spawn_pad", x, z, 0, solid=False, reserve=9)
        spawns.append(dict(x=round(x, 2), z=round(z, 2), far=far))

    n_far = 16
    for i in range(n_far):
        a = 2 * np.pi * i / n_far
        for tryr in (172, 160, 185, 150, 195):
            x, z = np.cos(a) * tryr, np.sin(a) * tryr
            if flat(x, z) > 0.93 and free(x, z, 10):
                break
        spawn(x, z, True)
    for i in range(8):
        a = 2 * np.pi * (i + 0.5) / 8
        spawn(np.cos(a) * 64, np.sin(a) * 64, False)

    # ---- pickups ----------------------------------------------------------------------------------------
    kinds = ["repair", "coolant", "shield"]
    tries = 0
    while len(pickups) < 24 and tries < 2000:
        tries += 1
        r = rng.uniform(40, 150); a = rng.uniform(0, 2 * np.pi)
        x, z = np.cos(a) * r, np.sin(a) * r
        if free(x, z, 6) and flat(x, z) > 0.9 and gy(x, z) > -3:
            kind = kinds[len(pickups) % 3]
            place("frost_pickup_pad", x, z, 0, solid=False, reserve=6)
            pickups.append(dict(x=round(x, 2), z=round(z, 2), y=round(gy(x, z) + 0.35, 2), kind=kind))

    # ---- scatter ----------------------------------------------------------------------------------------
    def region(cx, cz, rr):
        return lambda: (cx + rng.uniform(-rr, rr), cz + rng.uniform(-rr, rr))

    def scatter(count, name_fn, area, rmin, rmax, clear, solid=True, ok=lambda x, z: True, scale=(0.9, 1.2)):
        placed = 0; tries = 0
        while placed < count and tries < count * 40:
            tries += 1
            x, z = area()
            r = np.hypot(x, z)
            if not (rmin < r < rmax) or not free(x, z, clear) or not ok(x, z):
                continue
            nm = name_fn(); s = rng.uniform(*scale)
            place(nm, x, z, rng.uniform(0, 360), s, solid=solid, reserve=clear)
            placed += 1

    cany = lambda x, z: abs(z - T.canyon_z(x)) > 26
    on_snow = lambda x, z: flat(x, z) > 0.8 and gy(x, z) > -2.0
    whole = region(0, 0, 270)
    scatter(110, lambda: f"frost_pine_{rng.integers(0, 2)}", region(110, -120, 80), 40, 268, 3.2, ok=lambda x, z: on_snow(x, z) and cany(x, z))
    scatter(60, lambda: f"frost_pine_{rng.integers(0, 2)}", whole, 90, 260, 3.5, ok=lambda x, z: on_snow(x, z) and cany(x, z))
    scatter(110, lambda: f"frost_rock_{rng.choice([0, 0, 1, 1, 2, 3])}", whole, 42, 262, 4.0, ok=lambda x, z: np.hypot(x + 110, z + 90) > 66 and gy(x, z) > -10)
    scatter(18, lambda: f"frost_spire_{rng.integers(0, 2)}", region(-110, -90, 90), 40, 262, 6.0, ok=lambda x, z: np.hypot(x + 110, z + 90) > 62)
    scatter(10, lambda: f"frost_spire_{rng.integers(0, 2)}", whole, 150, 262, 6.0, ok=lambda x, z: abs(z - T.canyon_z(x)) < 60)
    scatter(8, lambda: f"frost_containers_{rng.integers(0, 2)}", whole, 40, 120, 6.0, ok=on_snow, scale=(1, 1))
    scatter(6, lambda: "frost_containers_1", region(132, 92, 40), 40, 262, 6.0, ok=on_snow, scale=(1, 1))
    for a in np.linspace(0, 2 * np.pi, 9, endpoint=False):           # cover lanes around the outpost
        for k in range(3):
            r = 48 + k * 5
            x, z = np.cos(a + 0.2) * r, np.sin(a + 0.2) * r
            if free(x, z, 2.5):
                place("frost_barrier", x, z, np.degrees(a) + 90, reserve=2.5)
    scatter(60, lambda: "frost_drift", whole, 30, 262, 3.0, solid=False, ok=on_snow, scale=(0.8, 1.6))

    zones = [dict(id="outpost", name="Outpost", x=0, z=0, r=60), dict(id="lake", name="Frozen Lake", x=T.LAKE[0], z=T.LAKE[1], r=65),
             dict(id="pines", name="Pine Ridge", x=110, z=-120, r=75), dict(id="rift", name="The Rift", x=0, z=round(float(T.canyon_z(0)), 1), r=70),
             dict(id="crash", name="Crash Site", x=132, z=92, r=45), dict(id="radar", name="Radar Hill", x=-132, z=112, r=50),
             dict(id="hangar", name="Hangar Row", x=58, z=-52, r=40)]

    layout = dict(instances=inst, spawns=spawns, colliders=cols, pickups=pickups, zones=zones, size=T.SIZE, playRadius=T.PLAY_RADIUS)
    json.dump(layout, open(os.path.join(ASSETS, "frost_layout.json"), "w"), separators=(",", ":"))
    json.dump(dict(size=T.SIZE, n=T.N, h=[round(float(v), 3) for v in h.ravel()]), open(os.path.join(ASSETS, "frost_height.json"), "w"), separators=(",", ":"))
    T.minimap(h, os.path.join(ASSETS, "minimap_frost.jpg"), marks)
    print(f"terrain {tris} tris, {len(inst)} instances, {len(cols)} colliders, {len(spawns)} spawns, {len(pickups)} pickups; props {sum(prop_tris.values())} tris")


if __name__ == "__main__":
    main()
