"""Hard-surface kit v3: angular armour built from hexahedra and lofts, bevelled and given weighted normals.
Mech frame: Y up, front is -Z, +X right. Metres."""
import sys, math, time
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *
from production3d import hardsurface, bevel as _bevel, csg

def hexa(p):
    """Convex-ish solid from 8 corners: p[0:4] bottom ring (-x-z,+x-z,+x+z,-x+z), p[4:8] top ring in the same order."""
    m = Mesh([tuple(map(float, q)) for q in p], [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    if m.volume() < 0:
        m = m.flip()
    return m

def blk(x0, x1, y0, y1, z0, z1):
    return hexa([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)])

def taper_blk(cx, cy, cz, w0, d0, w1, d1, h, ox=0.0, oz=0.0):
    """Block standing on y=cy-h/2: bottom w0 x d0, top w1 x d1 (top shifted by ox, oz)."""
    y0, y1 = cy - h / 2, cy + h / 2
    return hexa([(cx - w0 / 2, y0, cz - d0 / 2), (cx + w0 / 2, y0, cz - d0 / 2), (cx + w0 / 2, y0, cz + d0 / 2), (cx - w0 / 2, y0, cz + d0 / 2),
                 (cx - w1 / 2 + ox, y1, cz - d1 / 2 + oz), (cx + w1 / 2 + ox, y1, cz - d1 / 2 + oz), (cx + w1 / 2 + ox, y1, cz + d1 / 2 + oz), (cx - w1 / 2 + ox, y1, cz + d1 / 2 + oz)])

def loft(secs, axis="y"):
    """Loft rectangular sections. secs = [(t, cx, cz, w, d), ...] along Y (axis='y': t=y, centre (cx,cz), width w along X, depth d along Z).
    axis='z': t=z, centre (cx,cy) given as (t, cx, cy, w, h). axis='x': (t, cy, cz, h, d)."""
    verts, faces = [], []
    n = len(secs)
    for (t, a, b, w, d) in secs:
        if axis == "y":
            ring = [(a - w / 2, t, b - d / 2), (a + w / 2, t, b - d / 2), (a + w / 2, t, b + d / 2), (a - w / 2, t, b + d / 2)]
        elif axis == "z":
            ring = [(a - w / 2, b - d / 2, t), (a + w / 2, b - d / 2, t), (a + w / 2, b + d / 2, t), (a - w / 2, b + d / 2, t)]
        else:
            ring = [(t, a - w / 2, b - d / 2), (t, a - w / 2, b + d / 2), (t, a + w / 2, b + d / 2), (t, a + w / 2, b - d / 2)]
        verts += ring
    faces.append([0, 3, 2, 1]); faces.append([4 * (n - 1) + i for i in range(4)])
    for s in range(n - 1):
        for i in range(4):
            j = (i + 1) % 4
            faces.append([4 * s + i, 4 * s + j, 4 * (s + 1) + j, 4 * (s + 1) + i])
    m = Mesh(verts, faces)
    if m.volume() < 0:
        m = m.flip()
    return m

def prism(poly, x0, x1):
    """Side-profile prism: poly = [(z, y), ...] extruded between x0 and x1 (front is -Z)."""
    return side_ext(poly, x0, x1, 0.0)

def hard(m, width=0.012, angle=28, seg=1, power=3.0):
    """Bevel sharp edges and give hard-surface weighted normals. Falls back to the raw mesh if the bevel fails."""
    try:
        out = hardsurface.bevel_harden(m, angle=angle, width=width, segments=seg, power=power)
        return out
    except Exception as e:
        return m

def panelled(m, gap=0.006, depth=0.004, min_frac=0.06, angle=14, bevel_w=None):
    try:
        return hardsurface.panel_lines(m, gap=gap, depth=depth, angle=angle, min_area_frac=min_frac, bevel_width=bevel_w)
    except Exception:
        return m

def mir(m):
    """Mirror about X=0 (returns the mirrored copy, winding fixed)."""
    r = m.scale(-1, 1, 1)
    return r.flip() if r.volume() < 0 else r


# ---------------------------------------------------------------------------------------------- part container v3
import numpy as _np
from mech_lib import socket, PRIMARY, SECONDARY, ACCENT, IRON, DARK, BLACK, GLOWC, GLOWH, GLOWR, GLASS
from tlib import _align_y as _ay

def _smooth_cn(m, angle=40.0):
    c = m.copy()
    c.cnormals = [tuple(n) for n in m.normals("auto", angle)]
    c.shading = "custom"
    return c

class P:
    """PartSpec replacement: pieces are added in their final pose; hard pieces get bevel + weighted normals, round ones get smooth normals."""
    def __init__(self, pid, name, category, sockets=None, stats=None, desc="", meta=None):
        self.id, self.name, self.category = pid, name, category
        self.sockets = sockets or []; self.stats = stats or {}; self.desc = desc; self.meta = meta or {}
        self.pieces = []

    def add(self, m, mat, hard_w=None, angle=28, seg=1, smooth=40.0):
        """hard_w: bevel width for angular pieces (None = round piece, smooth shaded)."""
        m = m.copy().set_material(mat)
        if hard_w:
            m = hard(m, hard_w, angle, seg)
            if m.cnormals is None:
                m = _smooth_cn(m, 30)
        else:
            m = _smooth_cn(m, smooth)
        self.pieces.append(m)
        return self

    def mesh(self, ao=True):
        m = self.pieces[0].merge(*self.pieces[1:])
        m.shading = "custom"
        if ao:
            from production3d import bake
            try:
                m2 = bake.bake_ao(m, samples=10, max_dist=0.5, strength=0.5, floor=0.5)
                m2.cnormals = m.cnormals; m2.shading = "custom"
                m = m2
            except Exception as e:
                print("ao failed", e)
        return m

    def tris(self):
        return sum(p.tri_count for p in self.pieces)

def limb(p0, p1, secs, roll=0.0):
    """Loft along p0->p1. secs=[(t, w, d), ...] t in 0..1, w across X (before roll), d across the swing plane. Hard-surface caller adds it."""
    p0 = _np.array(p0, float); p1 = _np.array(p1, float)
    L = float(_np.linalg.norm(p1 - p0))
    m = loft([(t * L, 0, 0, w, d) for (t, w, d) in secs])
    if roll:
        m = m.rotate("y", roll)
    m = m.transform(_ay(p1 - p0))
    return m.translate(*p0)

def cylx(p0, p1, r0, r1=None, seg=20):
    return cyl(p0, p1, r0, r1 if r1 is not None else r0, seg)

def piston(sp, p0, p1, r, mat_sleeve=None):
    p0 = _np.array(p0, float); p1 = _np.array(p1, float); mid = p0 + (p1 - p0) * 0.55
    d = (p1 - p0) / max(1e-6, _np.linalg.norm(p1 - p0))
    sp.add(cylx(p0, mid, r, r, 14), mat_sleeve or DARK)
    sp.add(cylx(mid - d * 0.02, p1, r * 0.55, r * 0.55, 12), IRON)
    sp.add(cylx(mid - d * 0.01, mid + d * 0.05, r * 1.18, r * 1.18, 14), IRON)
    sp.add(sph(r * 1.2, p0, 10), IRON); sp.add(sph(r * 0.95, p1, 10), IRON)

def joint(sp, pos, r, half=0.2, axis="x", cap=GLOWC):
    a = _np.array(pos, float); d = _np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis], float)
    sp.add(cylx(a - d * half, a + d * half, r, r, 24), DARK)
    for s in (-1, 1):
        sp.add(cylx(a + d * s * half, a + d * s * (half + 0.03), r * 0.85, r * 0.85, 24), IRON)
        sp.add(cylx(a + d * s * (half + 0.03), a + d * s * (half + 0.045), r * 0.45, r * 0.45, 16), DARK)
        sp.add(cylx(a + d * s * (half + 0.045), a + d * s * (half + 0.05), r * 0.22, r * 0.22, 12), cap)
        # bolt ring
        ring = []
        for k in range(8):
            ang = 2 * math.pi * k / 8
            o = _np.cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (1, 0, 0)); o = o / _np.linalg.norm(o)
            o2 = _np.cross(d, o)
            ring.append(a + d * s * (half + 0.03) + (o * math.cos(ang) + o2 * math.sin(ang)) * r * 0.66)
        sp.add(merge(*[hexnut(q, d * s, r * 0.07, r * 0.07) for q in ring]), DARK)

def cable(sp, pts, r=0.02, mat=BLACK):
    sp.add(tube_path(pts, r, 8), mat)

def lamp(sp, pos, size, mat=GLOWC, axis="z"):
    sp.add(box(size, pos, 0.003, 1), mat)

def vent_slots(sp, c, n, slot, gap, mat=BLACK):
    sp.add(vents(c, n, slot, gap), mat)
