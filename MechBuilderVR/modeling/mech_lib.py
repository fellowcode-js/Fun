"""Mech part helpers. Metres. Mech frame: Y up, front is -Z, left is -X (glTF). Parts are X-symmetric."""
import sys, math, json
sys.path.insert(0, "/home/claude/mechvr/build")
from tlib import *
from tlib import _align_y

# paintable layers (names matter: the game recolours these by name) ---------------------------------
PRIMARY   = M("paint_primary",   (0.97, 0.44, 0.06), 0.15, 0.50)
SECONDARY = M("paint_secondary", (0.20, 0.23, 0.28), 0.25, 0.55)
ACCENT    = M("paint_accent",    (0.98, 0.80, 0.10), 0.15, 0.50)
# fixed materials
IRON   = M("steel",    (0.60, 0.62, 0.66), 0.75, 0.38)
DARK   = M("gunmetal", (0.12, 0.13, 0.15), 0.70, 0.45)
BLACK  = M("rubber",   (0.04, 0.04, 0.05), 0.00, 0.90)
GLOWC  = M("glow_cyan",(0.10, 0.85, 1.00), 0.0, 0.3, emis=(0.10, 0.85, 1.0))
GLOWH  = M("glow_hot", (1.00, 0.45, 0.10), 0.0, 0.3, emis=(1.0, 0.45, 0.10))
GLOWR  = M("glow_red", (1.00, 0.12, 0.10), 0.0, 0.3, emis=(1.0, 0.12, 0.10))
GLASS  = M("glass",    (0.10, 0.22, 0.28), 0.0, 0.12)

def obox(p0, p1, w, d, r=0.02, seg=2):
    """Rounded box of width w, depth d running from p0 to p1."""
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    m = prims.rounded_box(w, L, d, min(r, w * 0.45, d * 0.45, L * 0.45), seg)
    m = m.transform(_align_y(p1 - p0))
    return m.translate(*((p0 + p1) / 2))

def vents(center, n, slot, gap, axis="z", mat=BLACK):
    """Row of slots, stacked in Y. slot=(sx,sy,sz)."""
    out = []
    for i in range(n):
        y = center[1] + (i - (n - 1) / 2) * gap
        out.append(box(slot, (center[0], y, center[2]), 0.002, 1))
    return merge(*out)

def bolts(points, axis, r=0.022, h=0.016):
    return merge(*[hexnut(p, axis, r, h) for p in points])

def stripe(pos, size, n=4):
    """Hazard stripe: alternating blocks along X."""
    out = []
    step = size[0] / n
    for i in range(0, n, 2):
        out.append(box((step, size[1], size[2]), (pos[0] - size[0] / 2 + step * (i + .5), pos[1], pos[2]), 0.002, 1))
    return merge(*out)

class PartSpec:
    def __init__(self, pid, name, category, sockets=None, stats=None, desc="", meta=None):
        self.id, self.name, self.category = pid, name, category
        self.sockets = sockets or []
        self.stats = stats or {}
        self.desc = desc
        self.meta = meta or {}
        self.pieces = []

    def add(self, mesh, mat):
        self.pieces.append(part(mesh, mat))
        return self

    def mesh(self, ao=True):
        m = self.pieces[0].merge(*self.pieces[1:])
        m.shading = "auto"; m.smooth_angle = 38.0
        if ao:
            from production3d import bake
            m = bake.bake_ao(m, samples=12, max_dist=0.6, strength=0.55, floor=0.45)
        return m

    def tris(self):
        return sum(p.tri_count for p in self.pieces)

def socket(name, pos, accepts, rot=(0, 0, 0), label=None):
    return {"name": name, "pos": [round(float(x), 4) for x in pos], "rot": list(rot), "accepts": accepts, "label": label or name}

def colorize(m):
    """Vertex-colour a multi-material mesh by material so renders look like the game asset."""
    c = m.copy()
    cols = [(0.7, 0.7, 0.7, 1.0)] * len(c.verts)
    cols = list(cols)
    for fi, f in enumerate(c.faces):
        mat = c.materials[c.mats[fi]]
        col = mat.color[:3]
        if any(e > 0 for e in mat.emissive):
            col = tuple(min(1, x * 1.2 + 0.15) for x in mat.emissive)
        for vi in f:
            cols[vi] = (*col, 1.0)
    c.colors = cols
    return c

def preview_mesh(m, path, size=420, views=("iso", "front", "right", "top", "iso_back")):
    full = colorize(m)
    full.shading = "auto"; full.smooth_angle = 38.0
    return render.contact_sheet(full, path, size=size, views=views, shadows=True)

def side_ext(zy, x0, x1, bevel=0.03, seg=1):
    """Extrude a side profile [(z, y), ...] between x0 and x1 (front is -z). Chamfered edges."""
    pts = [(-z, y) for z, y in zy]
    m = prims.extrude_polygon(pts, abs(x1 - x0))
    m = m.rotate("y", 90).translate((x0 + x1) / 2, 0, 0)
    if m.volume() < 0:
        m = m.flip()
    if bevel > 0:
        try:
            m = ops.chamfer(m, width=bevel, angle=25, segments=seg)
        except Exception:
            pass
    return m

def front_ext(xy, z0, z1, bevel=0.03, seg=1):
    """Extrude a front-view profile [(x, y), ...] between z0 and z1."""
    m = prims.extrude_polygon(list(xy), abs(z1 - z0)).translate(0, 0, (z0 + z1) / 2)
    if m.volume() < 0:
        m = m.flip()
    if bevel > 0:
        try:
            m = ops.chamfer(m, width=bevel, angle=25, segments=seg)
        except Exception:
            pass
    return m


# ---------------------------------------------------------------------------------------- detail kit (v2)
from production3d import detail as _detail

def big_faces(m, min_area=0.04, max_area=9.0):
    return [i for i in range(len(m.faces)) if min_area <= m.face_area(i) <= max_area and len(m.faces[i]) >= 4]

def armorize(m, min_area=0.04, groove=0.009, depth=0.008, margin=None, rivets=True, rivet_r=0.014):
    """Panel-line the big flat faces of an armour hull and (optionally) rivet the panel corners.
    Returns (plated_mesh, rivet_mesh_or_None). Add them with the same material."""
    fs = big_faces(m, min_area)
    if not fs:
        return m, None
    try:
        out = _detail.panel_grooves(m, fs, groove, depth, margin if margin is not None else max(0.03, groove * 4))
    except Exception:
        return m, None
    riv = None
    if rivets:
        try:
            riv = _detail.fasteners_on_faces(m, fs, _detail.rivet(rivet_r, rivet_r * 0.5, 8), margin=max(0.035, groove * 6), lift=0.0)
        except Exception:
            riv = None
    return out, riv

def plated(sp, m, mat, rivet_mat=None, **kw):
    """Add an armour hull to a PartSpec with panel grooves + rivets."""
    out, riv = armorize(m, **kw)
    sp.add(out, mat)
    if riv is not None:
        sp.add(riv, rivet_mat or IRON)
    return sp
