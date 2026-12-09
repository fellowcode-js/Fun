"""Shared helpers for the mech-tool models. Units: metres. Grip origin at (0,0,0), handle along +Y, tool tip toward -Z."""
import sys, math
sys.path.insert(0, "/home/claude/kit/production-3d-kit")
import numpy as np
from production3d import prims, detail, render, formats, vec, ops, decimate
from production3d.mesh import Mesh, Material
from production3d.assemble import Scene

def M(name, rgb, metal=0.0, rough=0.6, emis=(0, 0, 0)):
    return Material(name, (*rgb, 1.0), metallic=metal, roughness=rough, emissive=emis)

STEEL   = M("steel",   (0.66, 0.68, 0.72), 1.0, 0.32)
GUNMETAL= M("gunmetal",(0.16, 0.17, 0.20), 0.9, 0.42)
ORANGE  = M("paint_orange", (0.97, 0.44, 0.06), 0.15, 0.48)
YELLOW  = M("paint_yellow", (0.98, 0.80, 0.10), 0.15, 0.50)
RUBBER  = M("rubber",  (0.05, 0.05, 0.06), 0.0, 0.92)
BRASS   = M("brass",   (0.82, 0.58, 0.22), 1.0, 0.30)
CYAN    = M("glow_cyan", (0.10, 0.85, 1.0), 0.0, 0.3, emis=(0.1, 0.85, 1.0))
HOT     = M("glow_hot",  (1.0, 0.55, 0.15), 0.0, 0.3, emis=(1.0, 0.55, 0.15))
ARC     = M("glow_arc",  (0.75, 0.9, 1.0), 0.0, 0.3, emis=(0.75, 0.9, 1.0))
PURPLE  = M("glow_plasma", (0.62, 0.32, 1.0), 0.0, 0.3, emis=(0.62, 0.32, 1.0))
LENS    = M("glass_tint", (0.2, 0.3, 0.35), 0.0, 0.1)

def _align_y(d):
    """4x4 rotation taking +Y to unit vector d."""
    d = np.array(d, float); d /= np.linalg.norm(d)
    y = np.array([0, 1.0, 0])
    v = np.cross(y, d); c = float(np.dot(y, d))
    if np.linalg.norm(v) < 1e-9:
        R = np.eye(3) if c > 0 else np.diag([1, -1, -1.0])
    else:
        vx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
        R = np.eye(3) + vx + vx @ vx * (1 / (1 + c))
    T = np.eye(4); T[:3, :3] = R
    return T.tolist()

def cyl(p0, p1, r0, r1=None, seg=20):
    """Cylinder / cone from p0 (radius r0) to p1 (radius r1)."""
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    m = prims.cylinder(r0, L, seg, radius_top=r1) if r1 is not None else prims.cylinder(r0, L, seg)
    # cylinder is centred, base (radius r0) at -Y
    m = m.transform(_align_y(p1 - p0))
    mid = (p0 + p1) / 2
    return m.translate(*mid)

def box(size, pos=(0, 0, 0), r=0.004, seg=2):
    return prims.rounded_box(size[0], size[1], size[2], r, seg).translate(*pos)

def sph(r, pos, seg=16):
    return prims.sphere(r, seg).translate(*pos)

def hexnut(pos, axis, r=0.01, h=0.007):
    m = detail.hex_nut(r, h).transform(_align_y(axis))
    return m.translate(*pos)

def merge(*ms):
    ms = [m for m in ms if m is not None]
    return ms[0].merge(*ms[1:]) if len(ms) > 1 else ms[0]

def part(mesh, mat):
    m = mesh.copy().set_material(mat)
    m.shading = "smooth"
    return m

def tube_path(pts, r, seg=10):
    from production3d import curves
    smooth = curves.catmull_rom(pts, 8)
    return prims.tube(smooth, r, seg)

def preview(parts, path, size=420, views=("iso", "front", "right", "top", "iso_back")):
    """Colour the preview by material so renders read like the game asset."""
    cm = []
    for name, m in parts.items():
        c = m.copy()
        mat = c.materials[c.mats[0]] if getattr(c, "materials", None) and c.mats else None
        col = mat.color[:3] if mat else (0.7, 0.7, 0.7)
        em = mat.emissive if mat else (0, 0, 0)
        if any(e > 0 for e in em): col = tuple(min(1, x * 1.2 + 0.15) for x in em)
        c.colors = [(*col, 1.0)] * len(c.verts)
        cm.append(c)
    full = cm[0].merge(*cm[1:])
    full.shading = "smooth"
    return render.contact_sheet(full, path, size=size, views=views, shadows=True)

def ship(name, parts, outdir="/home/claude/mechvr/out"):
    sc = Scene(name)
    for pname, m in parts.items():
        sc.add(m, f"{name}_{pname}")
    glb = f"{outdir}/{name}.glb"
    sc.export(glb)
    tris = sum(m.tri_count for m in parts.values())
    return glb, tris

def rcyl(p0, p1, r, rr=0.008, seg=24):
    """Rounded-edge cylinder between two points (filleted caps)."""
    p0 = np.array(p0, float); p1 = np.array(p1, float)
    L = float(np.linalg.norm(p1 - p0))
    m = prims.rounded_cylinder(r, L, rr, seg, 3).translate(0, -L / 2, 0)
    m = m.transform(_align_y(p1 - p0))
    return m.translate(*((p0 + p1) / 2))
