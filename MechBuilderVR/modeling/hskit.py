"""Hard-surface kit: bevelled convex parts, flat shading, baked ambient occlusion (vertex colour).

Authoring is in Spatial SDK space (x right, y up, z forward, metres). Every part is a convex hull, so
bevelled boxes, chamfered cylinders, wedges and slanted panels are all one call. Non-convex things
are several parts. Export goes through sdfkit.write_glb (handles the SDK/glTF axis flip).
"""
import numpy as np
from scipy.spatial import ConvexHull

from sdfkit import write_glb


def R_euler(rx=0.0, ry=0.0, rz=0.0):
    """Rotation matrix from degrees, applied X then Y then Z (column vectors)."""
    a, b, c = np.radians([rx, ry, rz])
    X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return Z @ Y @ X


class Kit:
    def __init__(self, materials):
        self.materials = materials  # list of dicts (see sdfkit.write_glb)
        self.mat_index = {m["name"]: i for i, m in enumerate(materials)}
        self.parts = []  # (points Nx3 world, material index, cast_shadow)

    # ---- primitives ---------------------------------------------------------------------------
    def hull(self, pts, mat, c=(0, 0, 0), R=None, occlude=True):
        p = np.asarray(pts, float)
        if R is not None:
            p = p @ np.asarray(R).T
        p = p + np.asarray(c, float)
        ext = p.max(0) - p.min(0)
        if ext.min() < getattr(self, 'thin', 0.015):  # paper-thin trims and decals would shade the surface they sit on
            occlude = False
        self.parts.append((p, self.mat_index[mat], occlude))
        return self

    def box(self, c, size, mat, bevel=0.006, R=None, occlude=True):
        hx, hy, hz = np.asarray(size, float) / 2
        b = min(bevel, hx * 0.9, hy * 0.9, hz * 0.9)
        pts = []
        for sx in (-1, 1):
            for sy in (-1, 1):
                for sz in (-1, 1):
                    if b <= 0:
                        pts.append((sx * hx, sy * hy, sz * hz)); continue
                    pts += [(sx * (hx - b), sy * hy, sz * hz), (sx * hx, sy * (hy - b), sz * hz), (sx * hx, sy * hy, sz * (hz - b))]
        return self.hull(pts, mat, c, R, occlude)

    def wedge(self, c, size, mat, top_scale_z=0.4, shift_z=0.0, bevel=0.004, R=None):
        """A box whose top face is narrower in z (slanted front), for consoles and dashes."""
        hx, hy, hz = np.asarray(size, float) / 2
        tz = hz * top_scale_z
        pts = []
        for sx in (-1, 1):
            for sz in (-1, 1):
                pts.append((sx * hx, -hy, sz * hz))
                pts.append((sx * hx, hy, sz * tz + shift_z))
                pts.append((sx * (hx - bevel), hy + 0.0001, sz * tz + shift_z))
        return self.hull(pts, mat, c, R)

    def cyl(self, c, r, h, mat, axis="y", seg=24, bevel=0.003, r_top=None, R=None, occlude=True):
        r_top = r if r_top is None else r_top
        a = np.linspace(0, 2 * np.pi, seg, endpoint=False)
        ring = lambda rad, y: np.stack([rad * np.cos(a), np.full(seg, y), rad * np.sin(a)], 1)
        b = min(bevel, r * 0.5, h * 0.25)
        pts = np.concatenate([ring(r - b, -h / 2), ring(r, -h / 2 + b), ring(r_top, h / 2 - b), ring(r_top - b, h / 2)])
        base = {"y": np.eye(3), "x": R_euler(rz=90), "z": R_euler(rx=90)}[axis]
        RR = base if R is None else np.asarray(R) @ base
        return self.hull(pts, mat, c, RR, occlude)

    def tube(self, p0, p1, r, mat, seg=12):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        d = p1 - p0; L = np.linalg.norm(d); d /= L
        up = np.array([0, 1.0, 0]) if abs(d[1]) < 0.9 else np.array([1.0, 0, 0])
        x = np.cross(up, d); x /= np.linalg.norm(x); y = np.cross(d, x)
        R = np.stack([x, d, y], 1)  # local y along the tube
        return self.cyl((p0 + p1) / 2, r, L, mat, "y", seg, 0.0, R=R)

    def bolts(self, pts, normal, mat="steel", r=0.0045):
        n = np.asarray(normal, float); n /= np.linalg.norm(n)
        for p in pts:
            p = np.asarray(p, float)
            self.cyl(p + n * 0.0015, r, 0.004, mat, seg=6, bevel=0.0012, R=_align_y(n), occlude=False)
        return self

    # ---- export -------------------------------------------------------------------------------
    def build(self, path, name, ao=True, voxel=0.012):
        tris_by_mat = {}
        for pts, mi, _ in self.parts:
            h = ConvexHull(pts)
            cen = pts.mean(0)
            for simplex, eq in zip(h.simplices, h.equations):
                tri = pts[simplex]
                n = eq[:3]
                if np.dot(np.cross(tri[1] - tri[0], tri[2] - tri[0]), n) < 0:
                    tri = tri[[0, 2, 1]]
                tris_by_mat.setdefault(mi, []).append((tri, n))
        occ = self._occupancy(voxel) if ao else None
        if ao:  # vertex AO needs vertices: split long triangles (flat shading is unaffected)
            for mi in tris_by_mat:
                if "emissive" not in self.materials[mi] and not self.materials[mi].get("noao"):
                    tris_by_mat[mi] = _subdivide(tris_by_mat[mi], getattr(self, 'sub_edge', 0.3), depth=getattr(self, 'sub_depth', 2))
        prims = []
        total = 0
        for mi, tl in tris_by_mat.items():
            v = np.concatenate([t for t, _ in tl])
            n = np.repeat(np.array([nn for _, nn in tl]), 3, axis=0)
            f = np.arange(len(v)).reshape(-1, 3)
            emissive = "emissive" in self.materials[mi] or self.materials[mi].get("noao")
            col = np.ones((len(v), 3))
            if occ is not None and not emissive:
                col[:] = self._ao(v, n, occ)[:, None]
            m = self.materials[mi]
            if m.get("tex"):
                uv, tan = box_uv(v, n, m.get("tile", 0.5))
                prims.append((v, n, f, mi, col, uv, tan))
            else:
                prims.append((v, n, f, mi, col))
            total += len(f)
        write_glb(path, prims, self.materials, name)
        return total

    def _occupancy(self, voxel):
        allp = np.concatenate([p for p, _, o in self.parts if o] or [p for p, _, o in self.parts])
        lo = allp.min(0) - 0.05; hi = allp.max(0) + 0.05
        n = np.ceil((hi - lo) / voxel).astype(int) + 1
        grid = np.zeros(n, bool)
        for pts, _, o in self.parts:
            if not o:
                continue
            h = ConvexHull(pts)
            a = np.floor((pts.min(0) - lo) / voxel).astype(int); b = np.ceil((pts.max(0) - lo) / voxel).astype(int) + 1
            a = np.clip(a, 0, n - 1); b = np.clip(b, 0, n)
            ax = [lo[i] + np.arange(a[i], b[i]) * voxel for i in range(3)]
            g = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
            inside = np.all(g @ h.equations[:, :3].T + h.equations[:, 3] <= 1e-9, axis=-1)
            grid[a[0]:b[0], a[1]:b[1], a[2]:b[2]] |= inside
        return grid, lo, voxel

    def _ao(self, v, n, occ, rays=20):
        grid, lo, vox = occ
        rng = np.random.default_rng(3)
        dirs = rng.normal(size=(rays, 3)); dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        steps = np.array([0.025, 0.05, 0.09, 0.15, 0.24, 0.36]) * getattr(self, '_ao_scale', 1.0)
        weight = np.array([1.0, 0.9, 0.75, 0.55, 0.4, 0.3])
        shade = np.zeros(len(v)); total = np.zeros(len(v))
        for d in dirs:
            cosv = n @ d
            dd = np.where(cosv[:, None] < 0, -d, d)  # flip into the hemisphere
            w = np.abs(cosv)
            hit = np.zeros(len(v))
            for s, wt in zip(steps, weight):
                p = v + n * (vox * 2.0) + dd * s
                idx = np.floor((p - lo) / vox).astype(int)
                ok = np.all((idx >= 0) & (idx < np.array(grid.shape)), axis=1)
                occd = np.zeros(len(v), bool)
                occd[ok] = grid[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
                hit = np.maximum(hit, occd * wt)
            shade += hit * w; total += w
        ao = 1.0 - 0.8 * shade / np.maximum(total, 1e-6)
        return np.clip(ao, 0.25, 1.0) ** 1.2


def _align_y(n):
    n = np.asarray(n, float); n /= np.linalg.norm(n)
    up = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    x = np.cross(n, up); x /= np.linalg.norm(x); z = np.cross(x, n)
    return np.stack([x, n, z], 1)


def _subdivide(tris, max_edge, depth=6):
    out = []
    stack = [(t, n, 0) for t, n in tris]
    while stack:
        t, n, d = stack.pop()
        e = [np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[1]), np.linalg.norm(t[0] - t[2])]
        if max(e) <= max_edge or d >= depth:
            out.append((t, n)); continue
        a, b, c = t
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        for q in ((a, ab, ca), (ab, b, bc), (ca, bc, c), (ab, bc, ca)):
            stack.append((np.array(q), n, d + 1))
    return out


def box_uv(v, n, tile):
    """Planar projection along each vertex normal's main axis. Returns (uv Nx2, tangent Nx4)."""
    v = np.asarray(v, float); n = np.asarray(n, float)
    axis = np.abs(n).argmax(1)
    sign = np.sign(n[np.arange(len(n)), axis]); sign[sign == 0] = 1
    nax = np.zeros_like(n); nax[np.arange(len(n)), axis] = sign
    b = np.zeros_like(n); b[:, 1] = 1.0
    b[axis == 1] = [0.0, 0.0, 1.0]
    t = np.cross(b, nax)
    uv = np.stack([(v * t).sum(1), (v * b).sum(1)], 1) / tile
    tan = np.concatenate([t, np.ones((len(v), 1))], 1)
    return uv, tan
