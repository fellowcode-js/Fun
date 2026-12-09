"""Desert map v3 plan: a 1 km battlefield. The old arena (radius ~160 m) stays at the centre; eight districts sit around it,
linked by dirt roads. Everything here is glTF space (Y up, the game flips Z). Height is a pure numpy function so the
terrain mesh, the walking grid, the texture bake and the prop placement all agree."""
import math
import numpy as np
import build_map as BM

SIZE = 1000.0          # terrain square, metres (+-500)
NJ = 401               # walking-grid samples per side (2.5 m)
PLAY_R = 425.0         # players are held inside this radius
SPLIT = 180.0          # texture tiles: centre tile is +-SPLIT, eight tiles around it

# district centres (glTF x, z)
D = {
    "outpost":  (0.0, 0.0),
    "refinery": (235.0, -225.0),
    "town":     (330.0, 45.0),
    "saltflat": (175.0, 285.0),
    "dunes":    (35.0, 335.0),
    "canyon":   (-190.0, 262.0),
    "radar":    (-330.0, -60.0),
    "crash":    (-200.0, -275.0),
    "railyard": (15.0, -360.0),
}
NAMES = {"outpost": "Outpost", "refinery": "Refinery", "town": "Ghost Town", "saltflat": "Salt Flats", "dunes": "Dune Sea",
         "canyon": "Broken Bridge", "radar": "Radar Hill", "crash": "Crash Site", "railyard": "Rail Yard"}

CANYON = [(10, 520), (-35, 425), (-105, 335), (-195, 262), (-268, 180), (-338, 100), (-430, 62), (-520, 40)]
RAIL = [(-520, -330), (-300, -352), (-120, -362), (60, -362), (220, -372), (380, -395), (520, -410)]
ROADS = [
    [(0, -55), (8, -200), (15, -340)],                       # north to the rail yard
    [(42, -42), (150, -150), (215, -208)],                    # north-east to the refinery
    [(58, 10), (200, 30), (285, 42), (395, 48)],              # east, becomes the town's main street
    [(38, 48), (115, 175), (165, 270)],                       # south-east to the salt flats
    [(-58, -6), (-190, -30), (-285, -52)],                    # west up to the radar plateau
    [(-42, -46), (-125, -165), (-180, -250)],                 # north-west to the crash
    [(-42, 46), (-118, 150), (-170, 225)],                    # south-west to the bridge
    [(-12, 58), (10, 200), (30, 300)],                        # south into the dunes
    [(215, -208), (300, -60), (330, 30)],                     # ring road refinery -> town
    [(-285, -52), (-250, -190), (-185, -250)],                # ring road radar -> crash
]

def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def seg_dist(X, Z, poly):
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    best = np.full(np.broadcast(X, Z).shape, 1e9)
    for (ax, az), (bx, bz) in zip(poly[:-1], poly[1:]):
        dx, dz = bx - ax, bz - az; L2 = dx * dx + dz * dz
        t = np.clip(((X - ax) * dx + (Z - az) * dz) / L2, 0, 1)
        best = np.minimum(best, np.hypot(X - ax - t * dx, Z - az - t * dz))
    return best

def level(X, Z):
    """The smooth ground level the dunes ride on: the old basin rim, a slow swell, no crests."""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    r = np.hypot(X, Z)
    far = smooth(BM.DUNE_R, 190, r) * 9.0 * (0.6 + 0.4 * np.sin(0.04 * X + 0.05 * Z))
    swell = smooth(150, 260, r) * (4.0 * np.sin(0.011 * X + 1.3) * np.cos(0.009 * Z - 0.4) + 2.5 * np.sin(0.006 * (X + Z)))
    return far + smooth(BM.FLAT_R, BM.DUNE_R, r) * 5.0 + swell

def _noise(X, Z, scale, seed, octaves=3):
    """Cheap smooth value-ish noise from rotated sine products, roughly in [-1, 1]."""
    rng = np.random.RandomState(seed)
    acc = 0; amp = 1.0; tot = 0
    for o in range(octaves):
        a, b, p1, p2 = rng.uniform(0, 6.283, 4)
        k = 2 * np.pi / (scale * 0.5 ** o)
        acc = acc + amp * np.sin((X * np.cos(a) + Z * np.sin(a)) * k + p1) * np.sin((X * np.cos(b) - Z * np.sin(b)) * k * 0.77 + p2)
        tot += amp; amp *= 0.5
    return acc / tot

def _dune_profile(p):
    """Gentle windward slope, steep slip face: p in [0, 1) along the wind."""
    return np.where(p < 0.78, (p / 0.78) ** 1.35, ((1 - p) / 0.22) ** 0.8)

def dunes(X, Z):
    """Transverse dunes across the wind with sinuous crests, varying height, and a smaller cross set."""
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    r = np.hypot(X, Z)
    mask = smooth(BM.FLAT_R, BM.DUNE_R, r)
    u = 0.83 * X + 0.55 * Z; v = -0.55 * X + 0.83 * Z
    warp = 22 * np.sin(0.017 * v + 0.7) + 9 * np.sin(0.041 * v + 0.031 * u + 2.0) + 6 * _noise(X, Z, 90, 3)
    p = np.mod((u + warp) / 78.0, 1.0)
    amp = 9.0 * (0.6 + 0.4 * _noise(X, Z, 260, 5, 2)) * (0.75 + 0.25 * np.sin(0.023 * v + 0.6 * np.sin(0.011 * u)))
    main = _dune_profile(p) * amp
    u2 = 0.35 * X + 0.94 * Z
    p2 = np.mod((u2 + 10 * np.sin(0.05 * X)) / 29.0, 1.0)
    cross = _dune_profile(p2) * 1.0 * (0.6 + 0.4 * _noise(X, Z, 140, 8, 2))
    hum = 0.7 * _noise(X, Z, 45, 11, 2)
    return mask * (main + cross + hum - 5.5)

def big_dunes(X, Z):
    u = 0.83 * X + 0.55 * Z; v = -0.55 * X + 0.83 * Z
    p = np.mod((u + 30 * np.sin(0.012 * v) + 10 * _noise(X, Z, 120, 21)) / 120.0, 1.0)
    return _dune_profile(p) * 16.0 * (0.7 + 0.3 * _noise(X, Z, 300, 22, 2)) - 8.0

def mountains(X, Z):
    """Ridged noise for the hills that close the map."""
    rng = np.random.RandomState(31)
    acc = 0; amp = 1.0
    for o in range(5):
        a, ph = rng.uniform(0, 6.283, 2)
        k = 2 * np.pi / (150.0 * 0.55 ** o)
        n = np.sin((X * np.cos(a) + Z * np.sin(a)) * k + ph + 1.5 * _noise(X, Z, 200 * 0.6 ** o, 40 + o, 1))
        acc = acc + amp * (1 - np.abs(n)) ** 2
        amp *= 0.5
    return acc

# (district, flat radius, falloff, extra height)
FLATS = [("refinery", 70, 40, 0.0), ("town", 75, 35, 0.0), ("saltflat", 105, 50, -3.0), ("railyard", 60, 35, 0.0),
         ("crash", 55, 40, 0.0), ("radar", 58, 42, 17.0)]

def _lvl(name):
    x, z = D[name]; return float(level(x, z))

def height(X, Z):
    X = np.asarray(X, float); Z = np.asarray(Z, float)
    r = np.hypot(X, Z)
    h = level(X, Z) + dunes(X, Z)
    # bigger dunes in the south
    dx, dz = D["dunes"]
    w = np.exp(-((X - dx) ** 2 + (Z - dz) ** 2) / (2 * 150.0 ** 2)) * smooth(170, 240, r)
    h = h + w * big_dunes(X, Z)
    # roads: graded toward the smooth level
    for poly in ROADS:
        dd = seg_dist(X, Z, poly)
        c = (1 - smooth(5, 15, dd)) * 0.85 * smooth(60, 90, r)
        h = h * (1 - c) + (level(X, Z) - 1.0) * c
    # flat building ground for the districts (and the raised radar plateau)
    for name, R, fall, extra in FLATS:
        cx, cz = D[name]
        dd = np.hypot(X - cx, Z - cz) * (1 + 0.12 * _noise(X, Z, 70, 60 + len(name), 2))
        c = 1 - smooth(R, R + fall, dd)
        h = h * (1 - c) + (_lvl(name) + extra) * c
    # crash crater: bowl with a raised rim, off-centre from the wreck so the hull lies on the slope
    cx, cz = D["crash"]; cx += 18; cz += 6
    dd = np.hypot(X - cx, Z - cz)
    h = h - 7.5 * np.clip(1 - (dd / 34.0) ** 2, 0, 1) + 2.6 * np.exp(-((dd - 37.0) / 7.0) ** 2)
    # railway embankment
    dd = seg_dist(X, Z, RAIL)
    c = 1 - smooth(6, 20, dd)
    h = h * (1 - c) + (level(X, Z) + 0.6) * c
    # mountains closing the square
    e = smooth(405.0, 490.0, np.maximum(np.abs(X), np.abs(Z)) + 14 * _noise(X, Z, 120, 50, 2))
    h = h + e * (22.0 + 30.0 * mountains(X, Z))
    # the canyon cuts through everything, out through the mountains
    dd = seg_dist(X, Z, CANYON)
    c = 1 - smooth(13.0, 38.0, dd)
    floor = level(X, Z) - 17.0 + 1.5 * np.sin(0.05 * X)
    h = h * (1 - c) + floor * c
    return h

def bridge_pose():
    """Where the broken bridge crosses: on the SW road where it meets the canyon, square to the canyon."""
    road = ROADS[6]
    # walk the road out past its end until it meets the canyon centreline
    ax, az = road[-2]; bx, bz = road[-1]
    ux, uz = bx - ax, bz - az; L = math.hypot(ux, uz); ux, uz = ux / L, uz / L
    best = None
    for k in range(0, 400):
        x, z = bx + ux * k * 0.5, bz + uz * k * 0.5
        d = float(seg_dist(x, z, CANYON))
        if best is None or d < best[0]: best = (d, x, z)
        if d < 0.5: break
    _, x, z = best
    # canyon direction at that point
    for (px, pz), (qx, qz) in zip(CANYON[:-1], CANYON[1:]):
        if float(seg_dist(x, z, [(px, pz), (qx, qz)])) < 1.0:
            cdx, cdz = qx - px, qz - pz; break
    yaw = math.degrees(math.atan2(cdx, cdz))   # bridge deck runs along local X, so align X across the canyon
    return x, z, yaw
