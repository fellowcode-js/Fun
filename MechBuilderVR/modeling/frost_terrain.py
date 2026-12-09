"""Frost Rift terrain: heightfield, textured mesh chunks, sky dome and overhead map.

Layout coordinates follow the game's old map files: (x, zg) in glTF space, where the game flips the sign of z
(SDK z = -zg). The terrain mesh is written in SDK space directly (vertex z = -zg).
"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
import texgen
from sdfkit import write_glb

SIZE = 600.0
N = 163                      # samples per side (N - 1 must divide by CHUNKS)
D = SIZE / (N - 1)
HALF = SIZE / 2
CHUNKS = 3
PLAY_RADIUS = 268.0

LAKE = (-110.0, -90.0, 58.0)  # x, zg, radius
OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "map")
RES = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "res", "drawable-nodpi")


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def canyon_z(x):
    return 118.0 + 0.22 * x + 24.0 * np.sin(x / 55.0)


def heightfield():
    xs = -HALF + np.arange(N) * D
    X, Z = np.meshgrid(xs, xs)          # Z is zg; row j <-> zg
    r = np.hypot(X, Z)
    hills = (texgen.fbm(N, 3, 5, 11) - 0.5) * 30.0 + (texgen.fbm(N, 8, 4, 12) - 0.5) * 8.0
    flat = smooth(95.0, 175.0, r)
    h = hills * flat
    h += (texgen.fbm(N, 24, 2, 13) - 0.5) * 0.6 * (1 - flat)                       # tiny bumps in the basin
    rim = smooth(215.0, 300.0, r) ** 1.4 * (46.0 + 70.0 * texgen.fbm(N, 5, 5, 14))
    h += rim
    # the Rift: a winding trench with steep walls
    dist = np.abs(Z - canyon_z(X))
    cut = 11.0 * np.exp(-(dist / 20.0) ** 2) + 4.0 * np.exp(-(dist / 50.0) ** 2)
    h -= cut * smooth(60.0, 110.0, r) * (1 - smooth(255.0, 290.0, r))
    # frozen lake: a shallow bowl with a flat floor
    lx, lz, lr = LAKE
    ld = np.hypot(X - lx, Z - lz)
    bowl = smooth(lr + 18.0, lr - 6.0, ld)
    h = h * (1 - bowl) + (-2.6) * bowl
    return xs, np.maximum(h, -14.0).astype(np.float64)


def normals(h):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * D)
    gz = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * D)      # d/d zg
    n = np.stack([-gx, np.ones_like(h), gz], -1)               # SDK z = -zg flips the z component back below
    n[..., 2] *= -1
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


LIGHT = np.array([0.42, 0.78, 0.40]); LIGHT /= np.linalg.norm(LIGHT)


def sample(h, x, zg):
    fx = (x + HALF) / D; fz = (zg + HALF) / D
    i = np.clip(np.floor(fx).astype(int), 0, N - 2); j = np.clip(np.floor(fz).astype(int), 0, N - 2)
    tx = fx - i; tz = fz - j
    return (h[j, i] * (1 - tx) + h[j, i + 1] * tx) * (1 - tz) + (h[j + 1, i] * (1 - tx) + h[j + 1, i + 1] * tx) * tz


def build_mesh(h, path):
    nrm = normals(h)
    xs = -HALF + np.arange(N) * D
    X, Z = np.meshgrid(xs, xs)
    r = np.hypot(X, Z)
    lx, lz, lr = LAKE
    on_ice = (np.hypot(X - lx, Z - lz) < lr + 4.0) & (h < -1.8)
    shade = np.clip(nrm @ LIGHT, 0, 1)
    shade = 0.55 + 0.5 * shade
    # canyon floor / low ground gets cooler and darker
    ao = 1 - 0.25 * smooth(0, -14, h - smooth(60, 110, r) * 0)
    prims = []
    mats = [
        dict(name="snow", color=(1, 1, 1, 1), metal=0.0, rough=0.8, tex="snow", tex_size=512, tex_fmt="jpg", tile=7.0, bump=0.7),
        dict(name="rock", color=(1, 1, 1, 1), metal=0.0, rough=0.9, tex="rock", tex_size=512, tex_fmt="jpg", tile=6.0, bump=1.2),
        dict(name="ice", color=(1, 1, 1, 1), metal=0.0, rough=0.5, tex="ice", tex_size=512, tex_fmt="jpg", tile=9.0, bump=0.8),
    ]
    snow_c = np.array([0.94, 0.97, 1.0]); rock_c = np.array([0.78, 0.76, 0.76]); ice_c = np.array([0.8, 0.92, 1.0])
    per = (N - 1) // CHUNKS
    tri_total = 0
    for cj in range(CHUNKS):
        for ci in range(CHUNKS):
            i0, i1 = ci * per, ci * per + per
            j0, j1 = cj * per, cj * per + per
            buckets = {0: [], 1: [], 2: []}
            for j in range(j0, j1):
                for i in range(i0, i1):
                    quad = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    # two triangles; wound so the face points up in SDK space (z = -zg)
                    for tri in ((quad[0], quad[1], quad[2]), (quad[0], quad[2], quad[3])):
                        ny = np.mean([nrm[b, a, 1] for a, b in tri])
                        ice = all(on_ice[b, a] for a, b in tri)
                        m = 2 if ice else (0 if ny > 0.76 else 1)
                        buckets[m].append(tri)
            for m, tris in buckets.items():
                if not tris:
                    continue
                if m == 1:
                    # rock: per-triangle planar projection along the dominant axis (steep faces would stretch otherwise)
                    v = []; n = []; c = []; uv = []; tan = []
                    for tri in tris:
                        pts = np.array([[xs[a], h[b, a], -xs[b]] for a, b in tri])
                        nn = np.array([nrm[b, a] for a, b in tri]); fn = nn.mean(0); fn /= np.linalg.norm(fn)
                        ax = int(np.argmax(np.abs(fn)))
                        if ax == 1: u_ax, v_ax = 0, 2
                        elif ax == 0: u_ax, v_ax = 2, 1
                        else: u_ax, v_ax = 0, 1
                        t = np.zeros(3); t[u_ax] = 1
                        for (a, b), p, q in zip(tri, pts, nn):
                            v.append(p); n.append(q)
                            cc = rock_c * (shade[b, a] * 0.9) * (1 - 0.18 * (1 - q[1]))
                            c.append(cc); uv.append((p[u_ax] / 6.0, p[v_ax] / 6.0)); tan.append((*t, 1.0))
                    v = np.array(v); f = np.arange(len(v)).reshape(-1, 3)
                    prims.append((v, np.array(n), f, 1, np.array(c), np.array(uv), np.array(tan)))
                    tri_total += len(f)
                else:
                    used = {}
                    v = []; n = []; c = []; uv = []; tan = []; f = []
                    for tri in tris:
                        idx = []
                        for (a, b) in tri:
                            key = (a, b)
                            if key not in used:
                                used[key] = len(v)
                                p = (xs[a], h[b, a], -xs[b])
                                v.append(p); n.append(nrm[b, a])
                                col = (snow_c if m == 0 else ice_c) * shade[b, a] * (ao[b, a] if m == 0 else 1.0)
                                c.append(col)
                                scale = 7.0 if m == 0 else 9.0
                                uv.append((p[0] / scale, p[2] / scale)); tan.append((1, 0, 0, 1))
                            idx.append(used[key])
                        f.append(idx)
                    prims.append((np.array(v), np.array(n), np.array(f), m, np.array(c), np.array(uv), np.array(tan)))
                    tri_total += len(f)
    # one GLB per chunk keeps culling effective: write them all into a single multi-mesh file by merging primitives per chunk
    write_glb(path, prims, mats, "frost_terrain")
    return tri_total


def sky(path, w=2048, hgt=1024, seed=5):
    """Equirectangular dusk-blue sky with soft clouds, an aurora band and a low sun glow."""
    u = (np.arange(w) + 0.5) / w
    v = (np.arange(hgt) + 0.5) / hgt
    U, V = np.meshgrid(u, v)
    elev = (0.5 - V) * np.pi                       # +pi/2 straight up
    top = np.array([0.08, 0.16, 0.34]); mid = np.array([0.36, 0.55, 0.78]); hor = np.array([0.86, 0.9, 0.95])
    t = np.clip(elev / (np.pi / 2), -1, 1)
    up = np.clip(t, 0, 1)[..., None]
    col = hor * (1 - np.minimum(up * 2.2, 1)) + mid * np.minimum(up * 2.2, 1)
    col = col * (1 - np.clip(up - 0.4, 0, 1) / 0.6) + top * (np.clip(up - 0.4, 0, 1) / 0.6)
    below = (t < 0)[..., None]
    col = np.where(below, hor * 0.82, col)
    # clouds
    c = texgen.fbm(max(w, hgt), 4, 6, seed)[:hgt, :w]
    cl = np.clip((c - 0.5) * 3.2, 0, 1) * np.clip(1 - np.abs(t - 0.2) * 1.6, 0, 1) * (t > -0.02)
    col = col * (1 - cl[..., None] * 0.7) + np.array([0.96, 0.97, 1.0]) * cl[..., None] * 0.7
    # aurora ribbons high in the sky
    a = texgen.fbm(max(w, hgt), 3, 4, seed + 3)[:hgt, :w]
    ribbon = np.exp(-((t - 0.55 - (a - 0.5) * 0.25) / 0.06) ** 2) * np.clip((texgen.fbm(max(w, hgt), 6, 3, seed + 4)[:hgt, :w] - 0.35) * 3, 0, 1)
    col = col + ribbon[..., None] * np.array([0.1, 0.8, 0.45]) * 0.55 + (ribbon * np.clip(t - 0.6, 0, 1) * 4)[..., None] * np.array([0.45, 0.1, 0.6]) * 0.3
    # sun glow low on one side
    sun_az = 0.18
    d = np.abs(((U - sun_az + 0.5) % 1.0) - 0.5) * 2 * np.pi
    sd = np.hypot(d * np.cos(0.25), elev - 0.25)
    col = col + np.exp(-(sd / 0.22) ** 2)[..., None] * np.array([1.0, 0.82, 0.55]) * 0.6 + np.exp(-(sd / 0.03) ** 2)[..., None] * 0.8
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    img.save(path, quality=88)


def minimap(h, path, props=None, size=1024):
    """Hill-shaded overhead map, north up. Matches HudState.mapMe (x right, zg down)."""
    nrm = normals(h)
    shade = np.clip(nrm @ LIGHT, 0, 1)
    base = np.interp(h, [-6, 0, 12, 40, 100], [0.55, 0.85, 0.92, 0.7, 0.55])
    xs = -HALF + np.arange(N) * D
    X, Z = np.meshgrid(xs, xs)
    lx, lz, lr = LAKE
    ice = (np.hypot(X - lx, Z - lz) < lr + 4.0) & (h < -1.8)
    img = np.stack([base * (0.6 + 0.5 * shade) * 0.95, base * (0.65 + 0.5 * shade) * 1.0, base * (0.7 + 0.5 * shade) * 1.08], -1)
    img[ice] = img[ice] * np.array([0.7, 0.9, 1.15])
    rock = nrm[..., 1] < 0.76
    img[rock] = img[rock] * 0.72 + np.array([0.12, 0.11, 0.1]) * 0.28
    big = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
    # play-area ring
    from PIL import ImageDraw
    dr = ImageDraw.Draw(big)
    c = size / 2; rr = PLAY_RADIUS / SIZE * size
    dr.ellipse([c - rr, c - rr, c + rr, c + rr], outline=(255, 190, 60), width=3)
    if props:
        for (x, zg, kind) in props:
            px, py = (x + HALF) / SIZE * size, (zg + HALF) / SIZE * size
            col = {"build": (255, 140, 40), "tower": (255, 255, 255)}.get(kind)
            if col:
                dr.rectangle([px - 4, py - 4, px + 4, py + 4], fill=col, outline=(0, 0, 0))
    big.save(path, quality=88)
