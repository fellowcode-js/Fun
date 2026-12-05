"""Mech modelling helpers on top of hskit.Kit. SDK space: x right, y up, z forward (front = +Z).

Parts are authored on the right side (+x) where it matters and mirrored with `with m.mirror():`.
All lengths are metres; a mech is about 4.7 m tall in the default build.
"""
import numpy as np

from hskit import Kit, R_euler
import hskit

TEX = dict(tex_size=256, tex_fmt="jpg")

MATS = [
    dict(name="paint_primary", color=(0.97, 0.44, 0.06, 1), metal=0.3, rough=0.5, tex="panel_paint", tile=1.1, **TEX),
    dict(name="paint_secondary", color=(0.20, 0.23, 0.28, 1), metal=0.3, rough=0.55, tex="panel_paint", tile=1.1, **TEX),
    dict(name="paint_accent", color=(0.98, 0.80, 0.10, 1), metal=0.3, rough=0.5, tex="panel_paint", tile=0.8, **TEX),
    dict(name="gunmetal", color=(0.2, 0.21, 0.24, 1), metal=0.8, rough=0.45, tex="gunmetal", tile=0.7, **TEX),
    dict(name="steel", color=(0.66, 0.68, 0.72, 1), metal=0.95, rough=0.32, tex="gunmetal", tile=0.5, **TEX),
    dict(name="rubber", color=(0.07, 0.07, 0.08, 1), metal=0.0, rough=0.9, tex="gunmetal", tile=0.5, **TEX),
    dict(name="hazard_black", color=(0.04, 0.04, 0.04, 1), metal=0.2, rough=0.6),
    dict(name="hazard_yellow", color=(0.95, 0.72, 0.05, 1), metal=0.2, rough=0.55),
    dict(name="glass", color=(0.30, 0.55, 0.65, 0.28), metal=0.0, rough=0.08, blend=True, double=True, noao=True),
    dict(name="glow_cyan", color=(0.3, 0.95, 1.0, 1), emissive=(0.6, 2.4, 2.8)),
    dict(name="glow_hot", color=(1.0, 0.55, 0.15, 1), emissive=(2.6, 1.2, 0.3)),
    dict(name="glow_red", color=(1.0, 0.15, 0.1, 1), emissive=(2.6, 0.3, 0.2)),
    dict(name="glow_green", color=(0.3, 1.0, 0.4, 1), emissive=(0.5, 2.4, 0.7)),
]


PLAIN = [{k: v for k, v in m.items() if k not in ("tex", "tile", "tex_size", "tex_fmt")} for m in MATS] + [
    dict(name="ctl_red", color=(0.9, 0.12, 0.1, 1), metal=0.0, rough=0.35),
    dict(name="ctl_green", color=(0.15, 0.8, 0.25, 1), metal=0.0, rough=0.35),
    dict(name="ctl_blue", color=(0.15, 0.45, 0.95, 1), metal=0.0, rough=0.35),
    dict(name="ctl_yellow", color=(0.98, 0.8, 0.1, 1), metal=0.0, rough=0.35),
    dict(name="ctl_white", color=(0.92, 0.92, 0.92, 1), metal=0.0, rough=0.35),
    dict(name="g_red", color=(0.9, 0.12, 0.1, 1), emissive=(2.4, 0.3, 0.25)),
    dict(name="g_green", color=(0.15, 0.8, 0.25, 1), emissive=(0.4, 2.0, 0.6)),
    dict(name="g_blue", color=(0.15, 0.45, 0.95, 1), emissive=(0.4, 1.1, 2.4)),
    dict(name="g_yellow", color=(0.98, 0.8, 0.1, 1), emissive=(2.4, 1.9, 0.2)),
    dict(name="g_white", color=(0.92, 0.92, 0.92, 1), emissive=(2.2, 2.2, 2.2)),
    dict(name="orange", color=(0.9, 0.38, 0.06, 1), metal=0.3, rough=0.45),
    dict(name="screen_dark", color=(0.01, 0.025, 0.035, 1), metal=0.0, rough=0.15),
]


class M(Kit):
    def __init__(self, mats=None):
        super().__init__(mats or MATS)
        self._mirror_from = None

    # ---- mirroring ---------------------------------------------------------------------------------
    def mirror(self):
        outer = self

        class _Ctx:
            def __enter__(self_):
                self_.start = len(outer.parts)
            def __exit__(self_, *a):
                for pts, mi, occ in list(outer.parts[self_.start:]):
                    q = pts.copy(); q[:, 0] *= -1
                    outer.parts.append((q, mi, occ))
        return _Ctx()

    def scale(self, s):
        """Scale every part about the origin (used to size up heads and weapons)."""
        self.parts = [(pts * np.asarray(s, float), mi, occ) for pts, mi, occ in self.parts]

    # ---- shapes ------------------------------------------------------------------------------------
    def prism(self, p0, p1, w0, d0, w1, d1, mat, bevel=0.02, side=(1, 0, 0)):
        """Tapered box from p0 to p1. w = width along `side`, d = depth across it. Chamfered ends."""
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        a = p1 - p0; L = np.linalg.norm(a); a /= L
        s = np.asarray(side, float); s = s - a * (s @ a)
        if np.linalg.norm(s) < 1e-6:
            s = np.array([0, 0, 1.0]) - a * a[2]
        s /= np.linalg.norm(s)
        t = np.cross(a, s)
        b = min(bevel, L * 0.3, w0 * 0.4, w1 * 0.4, d0 * 0.4, d1 * 0.4)
        pts = []
        for (c, w, d) in ((p0, w0, d0), (p1, w1, d1)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    pts.append(c + s * sx * w / 2 + t * sy * d / 2)
        # chamfer: rings pulled in at the very ends
        ends = []
        for (c, w, d, dirn) in ((p0, w0, d0, 1), (p1, w1, d1, -1)):
            for sx in (-1, 1):
                for sy in (-1, 1):
                    ends.append(c + a * b * dirn + s * sx * w / 2 + t * sy * d / 2)
                    ends.append(c + s * sx * (w / 2 - b) + t * sy * (d / 2 - b))
        return self.hull(np.array(pts + ends), mat)

    def loft(self, rings, mat, occlude=True):
        """Hull through chamfered rectangular rings: (y, cx, cz, hx, hz, ch) each. Sculpted armour bodies."""
        pts = []
        for (y, cx, cz, hx, hz, ch) in rings:
            ch = min(ch, hx * 0.95, hz * 0.95)
            for sx in (-1, 1):
                for sz in (-1, 1):
                    pts.append((cx + sx * hx, y, cz + sz * (hz - ch)))
                    pts.append((cx + sx * (hx - ch), y, cz + sz * hz))
        return self.hull(np.array(pts), mat, occlude=occlude)

    def slab(self, c, size, mat, bevel=0.02, rx=0.0, ry=0.0, rz=0.0, occlude=True):
        return self.box(c, size, mat, bevel, R_euler(rx, ry, rz) if (rx or ry or rz) else None, occlude)

    def sphere(self, c, r, mat, squash=(1, 1, 1), seg=14, cut=None, occlude=True):
        pts = []
        for i in range(1, seg):
            th = np.pi * i / seg
            for j in range(seg * 2):
                ph = np.pi * j / seg
                pts.append((r * squash[0] * np.sin(th) * np.cos(ph), r * squash[1] * np.cos(th), r * squash[2] * np.sin(th) * np.sin(ph)))
        pts += [(0, r * squash[1], 0), (0, -r * squash[1], 0)]
        p = np.array(pts)
        if cut is not None:  # flatten everything below y = cut * r
            p[:, 1] = np.maximum(p[:, 1], cut * r * squash[1])
        return self.hull(p, mat, c, None, occlude)

    def joint(self, c, r, w, mat="gunmetal", axis="x", cap=True):
        """A hinge: a drum with a steel cap and a small glow ring on the outer face."""
        self.cyl(c, r, w, mat, axis, 20, 0.02)
        if cap:
            sign = 1 if c[0] >= 0 else -1
            off = {"x": (sign * (w / 2 + 0.006), 0, 0), "y": (0, w / 2 + 0.006, 0), "z": (0, 0, w / 2 + 0.006)}[axis]
            self.cyl(np.add(c, off), r * 0.62, 0.014, "steel", axis, 16, 0.004, occlude=False)
            self.cyl(np.add(c, np.multiply(off, 1.5)), r * 0.28, 0.012, "glow_cyan", axis, 12, 0.002, occlude=False)

    def piston(self, p0, p1, r=0.045, mat="steel", sleeve=0.55):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        mid = p0 + (p1 - p0) * sleeve
        self.tube(p0, mid, r * 1.5, "gunmetal")
        self.tube(mid, p1, r * 0.75, mat)

    def vent(self, c, w, h, n=5, mat="rubber", R=None, depth=0.03):
        R = np.eye(3) if R is None else R
        for i in range(n):
            y = (i - (n - 1) / 2) * h / n
            self.box(np.add(c, R @ np.array([0, y, 0])), (w, h / n * 0.45, depth), mat, 0.004, R, occlude=False)

    def light(self, c, size, mat="glow_cyan", R=None):
        self.box(c, size, mat, 0.003, R, occlude=False)

    def cable(self, pts, r=0.025, mat="rubber"):
        for a, b in zip(pts[:-1], pts[1:]):
            self.tube(a, b, r, mat, seg=8)

    def rivets(self, pts, normal, r=0.022):
        self.bolts(pts, normal, "steel", r)

    def stripes(self, c, size, n=4, R=None):
        """Hazard stripes across a face of `size` (x, y); lying in the local XY plane facing +Z of R."""
        R = np.eye(3) if R is None else R
        w = size[0] / n
        for i in range(n):
            col = "hazard_yellow" if i % 2 == 0 else "hazard_black"
            self.box(np.add(c, R @ np.array([(i - (n - 1) / 2) * w, 0, 0])), (w, size[1], 0.012), col, 0.002, R, occlude=False)

    def build_part(self, path, name, ao=True, voxel=0.04, ao_scale=2.0):
        """Writes the GLB. Returns the triangle count."""
        self._ao_scale = ao_scale
        return self.build(path, name, ao=ao, voxel=voxel)
