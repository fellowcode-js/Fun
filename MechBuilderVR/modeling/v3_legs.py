from hs import *

def foot(sp, x, w, y0=0.0, toe=-0.85, heel=0.55, s=1):
    """Heavy two-part foot: armoured toe block, heel block, rubber sole, ankle cuff."""
    sp.add(prism([(toe, y0 + 0.04), (toe + 0.05, y0 + 0.24), (toe + 0.45, y0 + 0.40), (heel - 0.25, y0 + 0.42), (heel, y0 + 0.26), (heel, y0 + 0.04)], x - w / 2, x + w / 2), SECONDARY, 0.02)
    sp.add(prism([(toe + 0.02, y0), (toe + 0.02, y0 + 0.06), (heel - 0.02, y0 + 0.06), (heel - 0.02, y0)], x - w / 2 - 0.03, x + w / 2 + 0.03), BLACK, 0.012)
    sp.add(prism([(toe + 0.12, y0 + 0.24), (toe + 0.52, y0 + 0.43), (toe + 0.52, y0 + 0.47), (toe + 0.10, y0 + 0.30)], x - w / 2 + 0.05, x + w / 2 - 0.05), PRIMARY, 0.01)
    # toe claws
    for k in (-1, 0, 1):
        sp.add(prism([(toe - 0.18, y0), (toe - 0.18, y0 + 0.07), (toe + 0.02, y0 + 0.12), (toe + 0.02, y0)], x + k * w * 0.27 - 0.055, x + k * w * 0.27 + 0.055), DARK, 0.008)
    sp.add(prism([(heel - 0.05, y0 + 0.08), (heel + 0.14, y0 + 0.05), (heel + 0.14, y0 + 0.20), (heel - 0.05, y0 + 0.30)], x - w * 0.30, x + w * 0.30), DARK, 0.012)

def make_biped(pid, name, Hh, sx, thick, stats, desc, heavy=False):
    sp = P(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    k = thick
    # pelvis: layered hull, dark frame under armour
    sp.add(taper_blk(0, Hh - 0.20, 0.0, 2 * sx + 0.55, 1.02, 2 * sx + 0.25, 0.86, 0.26), SECONDARY, 0.02)
    sp.add(taper_blk(0, Hh - 0.40, 0.0, 2 * sx - 0.15, 0.70, 2 * sx - 0.35, 0.60, 0.20), DARK, 0.015)
    sp.add(prism([(-0.55, Hh - 0.06), (-0.40, Hh + 0.02), (0.35, Hh + 0.02), (0.45, Hh - 0.06)], -sx + 0.05, sx - 0.05), PRIMARY, 0.012)
    lamp(sp, (0, Hh - 0.20, -0.52), (0.5, 0.03, 0.02), GLOWC)
    for s in (-1, 1):
        x = s * sx
        hip = np.array([x, Hh - 0.28, 0.0]); knee = np.array([x, Hh * 0.50, -0.50 - 0.10 * k]); ank = np.array([x, 0.56, 0.34])
        joint(sp, hip, 0.28 + 0.06 * k, 0.26 + 0.05 * k)
        # thigh: frame + armour
        w = 0.36 + 0.32 * k
        sp.add(limb(hip, knee, [(0, w * 0.80, 0.44 + 0.2 * k), (0.5, w * 0.72, 0.38 + 0.2 * k), (1.0, w * 0.62, 0.34 + 0.2 * k)]), DARK, 0.01)
        d = knee - hip; L = float(np.linalg.norm(d)); u = d / L
        n = np.array([0, -u[2], u[1]]) * -1  # outward-front normal of the thigh in the YZ plane
        n = n / np.linalg.norm(n)
        for side in (-1, 1):  # side armour wings
            a0 = hip + u * L * 0.10 + np.array([side * (w * 0.40), 0, 0]); a1 = hip + u * L * 0.92 + np.array([side * (w * 0.34), 0, 0])
            sp.add(limb(a0, a1, [(0, 0.10, 0.50 + 0.2 * k), (0.5, 0.12, 0.46 + 0.2 * k), (1.0, 0.10, 0.38 + 0.2 * k)]), PRIMARY, 0.014)
        # front thigh plate (proud of the frame)
        c0 = hip + u * L * 0.08 + n * (0.24 + 0.1 * k); c1 = hip + u * L * 0.95 + n * (0.19 + 0.1 * k)
        sp.add(limb(c0, c1, [(0, w * 0.82, 0.10), (0.5, w * 0.92, 0.10), (1.0, w * 0.74, 0.10)]), PRIMARY, 0.016, seg=2)
        sp.add(limb(c0 + n * 0.05, c1 + n * 0.05, [(0.2, w * 0.18, 0.03), (0.8, w * 0.18, 0.03)]), ACCENT, 0.006)
        # knee: big cap + guard
        joint(sp, knee, 0.25 + 0.06 * k, 0.22 + 0.05 * k, cap=GLOWH)
        sp.add(prism([(knee[2] - 0.30, knee[1] + 0.28), (knee[2] - 0.52, knee[1] + 0.02), (knee[2] - 0.30, knee[1] - 0.34), (knee[2] - 0.12, knee[1] - 0.05)], x - w * 0.46, x + w * 0.46), SECONDARY, 0.02, seg=2)
        # shin: swept back, thick calf
        sp.add(limb(knee, ank, [(0, w * 0.66, 0.40 + 0.15 * k), (0.35, w * 0.78, 0.50 + 0.2 * k), (1.0, w * 0.50, 0.30 + 0.1 * k)]), DARK, 0.01)
        ud = ank - knee; Ls = float(np.linalg.norm(ud)); us = ud / Ls
        ns = np.array([0, -us[2], us[1]]) * -1; ns /= np.linalg.norm(ns)
        s0 = knee + us * Ls * 0.10 + ns * (0.26 + 0.1 * k); s1 = knee + us * Ls * 0.88 + ns * (0.17 + 0.05 * k)
        sp.add(limb(s0, s1, [(0, w * 0.74, 0.10), (0.4, w * 0.84, 0.11), (1.0, w * 0.54, 0.09)]), PRIMARY, 0.016, seg=2)
        # calf bulge (rear thruster pod)
        b0 = knee + us * Ls * 0.25 - ns * 0.26; b1 = knee + us * Ls * 0.80 - ns * 0.14
        sp.add(limb(b0, b1, [(0, w * 0.6, 0.2), (0.5, w * 0.70, 0.26), (1.0, w * 0.46, 0.16)]), SECONDARY, 0.014)
        lamp(sp, b1 - us * 0.05 + np.array([0, 0, 0.09]), (w * 0.4, 0.04, 0.02), GLOWH)
        piston(sp, hip + np.array([0, -0.45, 0.42]), knee + np.array([0, -0.12, 0.26 - 0.1 * k]), 0.07 + 0.03 * k)
        piston(sp, knee + np.array([0, 0.0, 0.30]), ank + np.array([0, 0.30, 0.28]), 0.05 + 0.02 * k)
        cable(sp, [hip + np.array([x * 0.0 + 0.15 * s, -0.2, 0.3]), (x + 0.2 * s, Hh * 0.7, 0.4), knee + np.array([0.15 * s, 0.1, 0.32]), knee + np.array([0.15 * s, -0.3, 0.3]), ank + np.array([0.1 * s, 0.4, 0.22])], 0.022)
        joint(sp, ank, 0.20 + 0.04 * k, 0.20 + 0.05 * k)
        foot(sp, x, 0.62 + 0.30 * k)
        if heavy:
            sp.add(taper_blk(x + s * (0.44 + 0.30 * k), Hh * 0.52, -0.05, 0.14, 0.9, 0.12, 0.7, 0.9), SECONDARY, 0.016)
    return sp

def legs_v3():
    return [
        make_biped("legs_biped", "Walker Legs", 2.3, 0.62, 0.0, dict(mass=8.0, speed=55, capacity=38, armor=80, power=-10), "Standard two-legged walker."),
        make_biped("legs_heavy", "Titan Legs", 2.05, 0.85, 0.5, dict(mass=16.0, speed=34, capacity=78, armor=180, power=-20), "Wide stance, carries serious weight.", heavy=True),
    ]

def pv(sp, path, size=420, views=("iso", "front", "right", "iso_back")):
    m = sp.mesh(ao=False)
    c = m.copy()
    cols = [(0.7, 0.7, 0.7, 1.0)] * len(c.verts)
    for fi, f in enumerate(c.faces):
        mat = c.materials[c.mats[fi]]
        col = mat.color[:3]
        if any(e > 0 for e in mat.emissive): col = tuple(min(1, x * 1.2 + 0.15) for x in mat.emissive)
        for vi in f: cols[vi] = (*col, 1.0)
    c.colors = cols
    c.shading = "custom"
    return render.contact_sheet(c, path, size=size, views=views, shadows=True)

if __name__ == "__main__":
    import time
    for sp in legs_v3():
        t = time.time(); print(sp.id, sp.tris(), time.time() - t)
        pv(sp, f"/tmp/v3_{sp.id}.png")


# ------------------------------------------------------------------------------------------ other leg types
def make_tracked(pid, name, stats, desc):
    Hh = 1.0
    sp = P(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    sp.add(taper_blk(0, Hh - 0.16, 0, 2.36, 2.40, 2.20, 2.20, 0.30), SECONDARY, 0.02, seg=2)
    sp.add(prism([(-1.30, Hh - 0.28), (-1.0, Hh - 0.04), (1.0, Hh - 0.04), (1.30, Hh - 0.28)], -0.95, 0.95), PRIMARY, 0.02, seg=2)
    lamp(sp, (0, Hh - 0.18, -1.12), (1.2, 0.04, 0.02), GLOWC)
    for s in (-1, 1):
        x = s * 1.12
        sp.add(prism([(-1.62, 0.30), (-1.36, 0.0), (1.36, 0.0), (1.62, 0.30), (1.46, 0.86), (-1.46, 0.86)], x - 0.34, x + 0.34), BLACK, 0.03, seg=2)
        for z in np.linspace(-1.1, 1.1, 5):
            sp.add(cylx((x - 0.37, 0.36, z), (x + 0.37, 0.36, z), 0.23, 0.23, 28), IRON)
            sp.add(cylx((x + s * 0.36, 0.36, z), (x + s * 0.42, 0.36, z), 0.13, 0.13, 20), DARK)
            sp.add(cylx((x + s * 0.42, 0.36, z), (x + s * 0.43, 0.36, z), 0.05, 0.05, 12), GLOWC)
        for z in np.linspace(-1.5, 1.5, 14):   # tread cleats
            sp.add(box((0.74, 0.05, 0.10), (x, 0.0, z), 0.0), DARK, 0.008)
        sp.add(prism([(-1.50, 0.88), (-1.24, 1.02), (1.24, 1.02), (1.50, 0.88), (1.44, 0.68), (-1.44, 0.68)], x - 0.44, x + 0.44), PRIMARY, 0.02, seg=2)
        sp.add(box((0.05, 0.12, 2.4), (x + s * 0.44, 0.92, 0.0), 0.0), ACCENT, 0.005)
        sp.add(taper_blk(x + s * 0.44, 0.52, 0.0, 0.06, 2.0, 0.05, 1.8, 0.28), SECONDARY, 0.01)
    return sp

def make_quad(pid, name, stats, desc):
    Hh = 1.8
    sp = P(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    sp.add(taper_blk(0, Hh - 0.15, 0, 2.5, 2.3, 2.2, 2.0, 0.32), SECONDARY, 0.02, seg=2)
    sp.add(taper_blk(0, Hh - 0.48, 0, 1.7, 1.6, 1.5, 1.4, 0.36), DARK, 0.02)
    sp.add(prism([(-1.0, Hh + 0.0), (-0.7, Hh + 0.10), (0.7, Hh + 0.10), (1.0, Hh + 0.0)], -0.9, 0.9), PRIMARY, 0.014)
    lamp(sp, (0, Hh - 0.20, -1.16), (1.3, 0.04, 0.02), GLOWC)
    for sx in (-1, 1):
        for sz in (-1, 1):
            hip = np.array([sx * 0.98, Hh - 0.30, sz * 0.78]); knee = np.array([sx * 1.85, Hh - 0.10, sz * 1.18]); fp = np.array([sx * 2.25, 0.20, sz * 1.48])
            joint(sp, hip, 0.24, 0.20, axis="z")
            sp.add(limb(hip, knee, [(0, 0.34, 0.40), (0.5, 0.36, 0.36), (1, 0.28, 0.30)]), DARK, 0.012)
            sp.add(limb(hip + np.array([0, 0.18, 0]), knee + np.array([0, 0.20, 0]), [(0, 0.28, 0.12), (0.5, 0.32, 0.12), (1, 0.24, 0.10)]), PRIMARY, 0.016, seg=2)
            joint(sp, knee, 0.20, 0.18, axis="z", cap=GLOWH)
            sp.add(limb(knee, fp + np.array([0, 0.14, 0]), [(0, 0.30, 0.34), (0.4, 0.34, 0.38), (1, 0.18, 0.2)]), DARK, 0.012)
            sp.add(limb(knee + np.array([0, 0.0, -sz * 0.16]), fp + np.array([0, 0.18, -sz * 0.10]), [(0, 0.24, 0.10), (0.5, 0.26, 0.10), (1, 0.16, 0.08)]), PRIMARY, 0.014, seg=2)
            sp.add(cylx(fp + np.array([0, -0.12, 0]), fp + np.array([0, 0.0, 0]), 0.30, 0.30, 24), BLACK)
            sp.add(cylx(fp, fp + np.array([0, 0.22, 0]), 0.22, 0.12, 18), IRON)
            piston(sp, hip + np.array([0, -0.32, 0]), knee + np.array([-sx * 0.12, -0.30, 0]), 0.055)
    return sp

def make_strider(pid, name, stats, desc):
    Hh = 2.6
    sp = P(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    sp.add(taper_blk(0, Hh - 0.14, 0, 1.9, 1.0, 1.7, 0.86, 0.26), SECONDARY, 0.02, seg=2)
    sp.add(prism([(-0.5, Hh - 0.02), (-0.4, Hh + 0.04), (0.4, Hh + 0.04), (0.5, Hh - 0.02)], -0.8, 0.8), PRIMARY, 0.014)
    for s in (-1, 1):
        x = s * 0.74
        hip = np.array([x, Hh - 0.26, 0.0]); knee = np.array([x, Hh * 0.52, 0.52]); ank = np.array([x, 0.42, -0.22])
        joint(sp, hip, 0.22, 0.20)
        sp.add(limb(hip, knee, [(0, 0.30, 0.30), (0.5, 0.26, 0.26), (1, 0.24, 0.24)]), DARK, 0.012)
        sp.add(limb(hip + np.array([0, 0, -0.14]), knee + np.array([0, 0, -0.12]), [(0, 0.26, 0.09), (0.5, 0.24, 0.09), (1, 0.2, 0.08)]), PRIMARY, 0.014, seg=2)
        joint(sp, knee, 0.20, 0.18, cap=GLOWH)
        sp.add(limb(knee, ank, [(0, 0.24, 0.24), (0.4, 0.22, 0.28), (1, 0.18, 0.2)]), DARK, 0.012)
        sp.add(limb(knee + np.array([0, 0, 0.14]), ank + np.array([0, 0, 0.12]), [(0, 0.20, 0.08), (0.5, 0.20, 0.09), (1, 0.16, 0.07)]), PRIMARY, 0.014, seg=2)
        piston(sp, hip + np.array([0, -0.5, 0.26]), knee + np.array([0, -0.1, 0.2]), 0.05)
        joint(sp, ank, 0.16, 0.16)
        foot(sp, x, 0.42, toe=-0.75, heel=0.32)
    return sp

def make_hover(pid, name, stats, desc):
    Hh = 1.1
    sp = P(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    sp.add(taper_blk(0, Hh - 0.20, 0, 2.6, 3.0, 2.0, 2.4, 0.34), SECONDARY, 0.025, seg=2)
    sp.add(prism([(-1.5, 0.30), (-1.1, Hh - 0.34), (1.1, Hh - 0.34), (1.5, 0.34), (1.1, 0.26), (-1.1, 0.26)], -1.30, 1.30), PRIMARY, 0.025, seg=2)
    sp.add(prism([(-1.5, 0.30), (-1.62, 0.26), (-1.1, 0.22), (-1.1, 0.26)], -1.30, 1.30), ACCENT, 0.01)
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = (sx * 1.15, 0.0, sz * 1.15)
            sp.add(cylx((c[0], 0.26, c[2]), (c[0], 0.62, c[2]), 0.52, 0.42, 32), DARK)
            sp.add(cylx((c[0], 0.20, c[2]), (c[0], 0.26, c[2]), 0.56, 0.56, 32), IRON)
            sp.add(cylx((c[0], 0.17, c[2]), (c[0], 0.20, c[2]), 0.46, 0.46, 32), M("hover_glow", (0.2, 0.8, 1.0), 0, 0.3, emis=(0.1, 0.7, 1.0)))
            sp.add(prims.torus(0.46, 0.03, 32, 8).translate(c[0], 0.46, c[2]), GLOWC)
    lamp(sp, (0, Hh - 0.24, -1.62), (1.6, 0.04, 0.03), GLOWC)
    return sp

def legs_v3():
    return [
        make_biped("legs_biped", "Walker Legs", 2.3, 0.62, 0.0, dict(mass=8.0, speed=55, capacity=38, armor=80, power=-10), "Standard two-legged walker."),
        make_biped("legs_heavy", "Titan Legs", 2.05, 0.85, 0.5, dict(mass=16.0, speed=34, capacity=78, armor=180, power=-20), "Wide stance, carries serious weight.", heavy=True),
        make_tracked("legs_tracks", "Siege Tracks", dict(mass=20.0, speed=30, capacity=95, armor=220, power=-25), "Slow tank treads, huge load capacity."),
        make_quad("legs_quad", "Spider Legs", dict(mass=14.0, speed=48, capacity=58, armor=110, power=-30), "Four-legged, stable platform."),
        make_strider("legs_strider", "Strider Legs", dict(mass=9.0, speed=72, capacity=34, armor=70, power=-14), "Tall reverse-jointed sprinter. Fast, fragile."),
        make_hover("legs_hover", "Hover Skirt", dict(mass=12.0, speed=85, capacity=60, armor=90, power=-40), "Four hover thrusters. Fast and slippery."),
    ]
