"""Procedural tileable PBR texture sets (base colour, normal, ORM) with numpy + Pillow.

Every set tiles seamlessly (all noise is built on a periodic lattice). Paint sets are near white so
the game's paint colour (glTF baseColorFactor, changed at runtime) tints them.

    sets = texture_set("panel_paint", 512)  # -> dict(base=PIL.Image, normal=..., orm=...)
"""
import io

import numpy as np
from PIL import Image


# ---- periodic noise ---------------------------------------------------------------------------------
def _value_noise(n, cells, rng):
    """Smooth periodic value noise on an n x n grid with cells x cells lattice."""
    lat = rng.random((cells, cells))
    x = np.arange(n) * cells / n
    i0 = np.floor(x).astype(int); f = x - i0
    f = f * f * (3 - 2 * f)
    i1 = (i0 + 1) % cells
    a = lat[np.ix_(i0, i0)]; b = lat[np.ix_(i0, i1)]; c = lat[np.ix_(i1, i0)]; d = lat[np.ix_(i1, i1)]
    fx = f[None, :]; fy = f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(n, base=4, octaves=5, seed=0, gain=0.5):
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n)); amp = 1.0; tot = 0.0; cells = base
    for _ in range(octaves):
        out += _value_noise(n, cells, rng) * amp
        tot += amp; amp *= gain; cells *= 2
        if cells > n:
            break
    return out / tot


def _blur(h, r):
    """Cheap periodic box blur (r px), repeated for a soft result."""
    for _ in range(2):
        acc = np.zeros_like(h)
        for dx in range(-r, r + 1):
            acc += np.roll(h, dx, axis=1)
        h = acc / (2 * r + 1)
        acc = np.zeros_like(h)
        for dy in range(-r, r + 1):
            acc += np.roll(h, dy, axis=0)
        h = acc / (2 * r + 1)
    return h


def normal_from_height(h, strength):
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5
    nx = -dx * strength; ny = dy * strength; nz = np.ones_like(h)
    l = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / l, ny / l, nz / l], -1)
    return ((n * 0.5 + 0.5) * 255).clip(0, 255).astype(np.uint8)


def _scratches(n, count, seed, length=(0.05, 0.25)):
    """Thin random scratches (periodic)."""
    rng = np.random.default_rng(seed)
    m = np.zeros((n, n))
    for _ in range(count):
        x0, y0 = rng.random(2) * n
        ang = rng.random() * np.pi
        L = rng.uniform(*length) * n
        t = np.linspace(0, L, int(L) + 1)
        xs = (x0 + np.cos(ang) * t).astype(int) % n
        ys = (y0 + np.sin(ang) * t).astype(int) % n
        m[ys, xs] = np.maximum(m[ys, xs], rng.uniform(0.4, 1.0))
    return m


def _grid_lines(n, cells, width):
    """Seam grooves every n/cells pixels: 1 inside the groove, 0 elsewhere."""
    u = (np.arange(n) % (n // cells))
    d = np.minimum(u, n // cells - u).astype(float)
    g = np.clip(1 - d / width, 0, 1)
    return np.maximum(g[None, :], g[:, None])


def _dots(n, pitch, radius, offset=0):
    u = (np.arange(n) + offset) % pitch - pitch / 2
    d = np.sqrt(u[None, :] ** 2 + u[:, None] ** 2)
    return np.clip(1 - d / radius, 0, 1)


def _pack(base_rgb, normal, ao, rough, metal):
    base = Image.fromarray((np.clip(base_rgb, 0, 1) * 255).astype(np.uint8), "RGB")
    nrm = Image.fromarray(normal, "RGB")
    orm = np.stack([ao, rough, metal], -1)
    orm = Image.fromarray((np.clip(orm, 0, 1) * 255).astype(np.uint8), "RGB")
    return dict(base=base, normal=nrm, orm=orm)


# ---- sets ---------------------------------------------------------------------------------------------
def texture_set(kind, n=512, seed=1):
    g = fbm(n, 4, 6, seed)
    fine = fbm(n, 32, 4, seed + 7)
    one = np.ones((n, n))

    if kind == "panel_paint":
        # painted armour plate: 2x2 panels per tile, recessed seams, rivet rows, chips and scratches
        seams = _grid_lines(n, 2, n * 0.006)
        rivets = _dots(n, n // 8, n * 0.012, offset=n // 16) * (_grid_lines(n, 2, n * 0.045) > 0.01)
        chips = (fbm(n, 16, 4, seed + 3) > 0.84) * 0.8
        chips = np.maximum(chips, _grid_lines(n, 2, n * 0.015) * (fbm(n, 24, 3, seed + 4) > 0.68))
        scr = _scratches(n, 28, seed + 5) * 0.5
        h = -seams * 1.0 + rivets * 0.8 - chips * 0.15 - scr * 0.1 + fine * 0.05
        grime = _blur(seams, 6) * 0.5 + (g - 0.5) * 0.25
        tint = np.clip(0.78 - grime * 0.45, 0.3, 0.9)
        base = np.stack([tint] * 3, -1)
        metal_col = np.array([1.0, 1.0, 1.0])  # bare steel: bright, metallic, so chips read as nicks
        bare = np.clip(chips + scr, 0, 1)[..., None]
        base = base * (1 - bare) + metal_col * bare
        rough = 0.5 + (g - 0.5) * 0.25 + seams * 0.3 - bare[..., 0] * 0.15
        metal = 0.15 + bare[..., 0] * 0.8
        ao = 1 - _blur(seams, 3) * 0.6
        return _pack(base, normal_from_height(_blur(h, 1), 3.0), ao, rough, metal)

    if kind == "gunmetal":
        # brushed dark metal with fine scratches and soft wear
        brush = _blur(np.random.default_rng(seed).random((n, n)), 1)
        brush = np.mean([np.roll(brush, k, axis=1) for k in range(24)], axis=0)
        scr = _scratches(n, 50, seed + 9, (0.02, 0.10)) * 0.5
        v = 0.85 + (brush - 0.5) * 0.25 + (g - 0.5) * 0.2 + scr * 0.4
        base = np.stack([v, v * 1.02, v * 1.06], -1)
        h = brush * 0.3 - scr * 0.3
        return _pack(base, normal_from_height(h, 2.0), one * 0.95, 0.38 + (g - 0.5) * 0.2 - scr * 0.15, one * 0.9)

    if kind == "diamond_plate":
        # treadplate: raised diagonal lozenges
        u = np.arange(n) / n * 8 * 2 * np.pi
        x = u[None, :]; y = u[:, None]
        a = np.abs(np.sin((x + y) / 2)) ; b = np.abs(np.sin((x - y) / 2))
        cell_a = (np.mod(np.floor((x + y) / np.pi), 2) == 0)
        loz = np.where(cell_a, a, b)
        h = np.clip((loz - 0.8) * 5, 0, 1)
        h = _blur(h, 1)
        scr = _scratches(n, 40, seed + 11, (0.03, 0.12)) * 0.5
        v = 0.8 + (g - 0.5) * 0.3 + h * 0.12 + scr * 0.25
        base = np.stack([v, v, v * 1.03], -1)
        return _pack(base, normal_from_height(h * 1.5, 4.0), 1 - (1 - h) * 0.15, 0.45 - h * 0.15 + (g - 0.5) * 0.2, one * 0.85)

    if kind == "rubber":
        h = fbm(n, 64, 3, seed + 2) * 0.6 + _grid_lines(n, 16, n * 0.008) * -0.6
        v = 0.9 + (g - 0.5) * 0.2
        base = np.stack([v, v, v], -1)
        return _pack(base, normal_from_height(_blur(h, 1), 2.5), one, 0.85 + (fine - 0.5) * 0.1, one * 0.0)

    if kind == "cushion":
        # quilted diamond stitching on leather
        u = np.arange(n) / n * 4 * 2 * np.pi
        x = u[None, :]; y = u[:, None]
        q = np.cos((x + y) / 2) * np.cos((x - y) / 2)
        puff = np.abs(q) ** 0.4
        stitch = (np.abs(q) < 0.05) * (np.mod(np.floor((x + y) * 6), 2) == 0)
        leather = fbm(n, 48, 4, seed + 4)
        h = puff * 1.0 + leather * 0.15 - stitch * 0.2
        v = 0.85 + (leather - 0.5) * 0.25 - (1 - puff) * 0.35 + stitch * 0.3
        base = np.stack([v, v, v], -1)
        return _pack(base, normal_from_height(_blur(h, 1), 5.0), 0.6 + puff * 0.4, 0.62 + (leather - 0.5) * 0.2, one * 0.0)

    if kind == "fabric":
        # tight woven glove fabric
        u = np.arange(n) / n * 2 * np.pi * (n // 8)
        weave = (np.sin(u)[None, :] * 0.5 + 0.5) * (np.mod(np.arange(n) // 4, 2) == 0)[:, None] + \
                (np.sin(u)[:, None] * 0.5 + 0.5) * (np.mod(np.arange(n) // 4, 2) == 1)[None, :]
        h = weave * 0.6 + fine * 0.4
        v = 0.85 + (g - 0.5) * 0.25 + (weave - 0.5) * 0.1
        base = np.stack([v, v, v], -1)
        return _pack(base, normal_from_height(_blur(h, 1), 3.0), one * 0.95, 0.78 + (fine - 0.5) * 0.1, one * 0.0)

    if kind == "grating":
        # floor grating: bars with gaps (gaps dark), bolts
        bars = (np.mod(np.arange(n), n // 12) < n // 18) * 1.0
        cross = (np.mod(np.arange(n), n // 3) < n // 40) * 1.0
        h = np.maximum(bars[None, :], cross[:, None])
        v = np.where(h > 0.5, 0.85 + (g - 0.5) * 0.3, 0.05)
        base = np.stack([v, v, v * 1.02], -1)
        return _pack(base, normal_from_height(_blur(h, 1), 6.0), 0.35 + h * 0.65, 0.5 + (g - 0.5) * 0.2, h * 0.85)

    if kind == "snow":
        # packed snow: soft drifts, fine sparkle, faint wind ripples
        rip = np.sin((np.arange(n)[None, :] * 0.35 + g * 18)) * 0.5 + 0.5
        sp = (fbm(n, 96, 2, seed + 21) > 0.78) * 0.12
        v = 0.9 + (g - 0.5) * 0.14 + (rip - 0.5) * 0.03 + sp
        base = np.stack([v * 0.97, v * 0.99, v], -1)
        h = g * 0.5 + rip * 0.12 + fine * 0.1
        return _pack(base, normal_from_height(_blur(h, 1), 2.0), one * (0.8 + g * 0.2), 0.72 + (fine - 0.5) * 0.15, one * 0.0)

    if kind == "rock":
        # cracked grey stone with ridged layers
        ridged = 1 - np.abs(2 * g - 1)
        crack = (_scratches(n, 70, seed + 13, (0.05, 0.3)) > 0.3) * 1.0
        crack = _blur(crack, 1)
        v = 0.42 + ridged * 0.28 + (fine - 0.5) * 0.18 - crack * 0.25
        base = np.stack([v * 1.02, v * 0.99, v * 0.95], -1)
        h = ridged * 0.8 + fine * 0.3 - crack * 0.4
        return _pack(base, normal_from_height(_blur(h, 1), 5.0), 0.55 + ridged * 0.45 - crack * 0.3, 0.88 - (ridged - 0.5) * 0.1, one * 0.0)

    if kind == "ice":
        crack = _blur((_scratches(n, 60, seed + 17, (0.1, 0.5)) > 0.3) * 1.0, 1)
        v = 0.78 + (g - 0.5) * 0.2 - crack * 0.2
        base = np.stack([v * 0.82, v * 0.93, v], -1)
        h = g * 0.2 - crack * 0.5
        return _pack(base, normal_from_height(_blur(h, 1), 1.6), one, 0.12 + crack * 0.4, one * 0.05)

    raise ValueError(kind)


def png_bytes(img):
    b = io.BytesIO(); img.save(b, "PNG", optimize=True); return b.getvalue()


def jpg_bytes(img, q=88):
    b = io.BytesIO(); img.save(b, "JPEG", quality=q, subsampling=0, optimize=True); return b.getvalue()


_cache = {}


def cached_set(kind, n=512, fmt="png"):
    """Encoded images for a texture set. fmt "jpg" is ~5x smaller (used for the 65 mech parts)."""
    key = (kind, n, fmt)
    if key not in _cache:
        s = texture_set(kind, n)
        enc = png_bytes if fmt == "png" else jpg_bytes
        _cache[key] = {k: enc(v) for k, v in s.items()}
    return _cache[key]
