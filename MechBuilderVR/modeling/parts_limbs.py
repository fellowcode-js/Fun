from mech_lib import *

def joint(sp, pos, r, half=0.2, mat=IRON, axis="x"):
    a = np.array(pos, float); d = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis]
    sp.add(cyl(a - np.array(d) * half, a + np.array(d) * half, r, r, 22), mat)
    sp.add(cyl(a + np.array(d) * half, a + np.array(d) * (half + 0.015), r * 0.62, r * 0.62, 16), DARK)
    sp.add(cyl(a - np.array(d) * (half + 0.015), a - np.array(d) * half, r * 0.62, r * 0.62, 16), DARK)

def piston(sp, p0, p1, r):
    p0 = np.array(p0, float); p1 = np.array(p1, float); mid = p0 + (p1 - p0) * 0.55
    sp.add(cyl(p0, mid, r, r, 14), DARK)
    sp.add(cyl(mid, p1, r * 0.55, r * 0.55, 12), IRON)
    sp.add(sph(r * 1.15, p0, 10), IRON); sp.add(sph(r * 0.9, p1, 10), IRON)

# ------------------------------------------------------------------------------------------------- legs
def foot(sp, x, w, l, y0=0.0, toe=-0.55, heel=0.40):
    sp.add(side_ext([(toe, y0), (toe, y0 + 0.14), (toe + 0.3, y0 + 0.26), (heel - 0.1, y0 + 0.28), (heel, y0 + 0.10), (heel - 0.05, y0)],
                    x - w / 2, x + w / 2, 0.03), SECONDARY)
    sp.add(box((w * 0.9, 0.05, l * 0.34), (x, y0 + 0.025, toe + 0.1), 0.01, 1), BLACK)

def make_biped(pid, name, Hh, sx, thick, stats, desc, heavy=False):
    sp = PartSpec(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    plated(sp, box((2 * sx + 0.6, 0.26, 1.0), (0, Hh - 0.13, 0), 0.05, 1), SECONDARY, min_area=0.05)                   # hip plate
    sp.add(box((2 * sx - 0.2, 0.10, 0.7), (0, Hh - 0.31, 0), 0.03, 2), DARK)
    for s in (-1, 1):
        x = s * sx
        knee = np.array([x, Hh * 0.50, -0.32 - 0.1 * thick]); hip = np.array([x, Hh - 0.12, 0.0]); ank = np.array([x, 0.42, 0.28])
        joint(sp, hip, 0.24 + 0.1 * thick, 0.2 + 0.05 * thick)
        plated(sp, obox(hip, knee, 0.34 + 0.35 * thick, 0.44 + 0.3 * thick, 0.07, 1), PRIMARY, min_area=0.05)
        joint(sp, knee, 0.21 + 0.1 * thick, 0.2 + 0.05 * thick)
        plated(sp, obox(knee, ank, 0.30 + 0.34 * thick, 0.40 + 0.3 * thick, 0.07, 1), PRIMARY, min_area=0.05)
        plated(sp, side_ext([(-0.55, knee[1] + 0.20), (-0.64, knee[1]), (-0.52, knee[1] - 0.26), (-0.30, knee[1] - 0.05)], x - 0.18 - 0.1 * thick, x + 0.18 + 0.1 * thick, 0.025, 1), SECONDARY, min_area=0.02)   # knee guard
        piston(sp, (x, Hh - 0.55, 0.28), (x, knee[1] - 0.10, 0.30), 0.065 + 0.03 * thick)
        sp.add(stripe((x, Hh * 0.62, -0.58 - 0.1 * thick), (0.3 + 0.3 * thick, 0.05, 0.02), 4), ACCENT)
        joint(sp, ank, 0.17 + 0.05 * thick, 0.2 + 0.05 * thick)
        foot(sp, x, 0.5 + 0.35 * thick, 1.0)
        if heavy:
            sp.add(box((0.12, 0.7, 0.55), (x + s * (0.32 + 0.35 * thick), Hh * 0.5, -0.05), 0.04, 2), SECONDARY)   # side skirt
    return sp

def make_tracked(pid, name, stats, desc):
    Hh = 1.0
    sp = PartSpec(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    plated(sp, box((2.3, 0.30, 2.4), (0, Hh - 0.15, 0), 0.06, 1), SECONDARY, min_area=0.1)
    sp.add(side_ext([(-1.3, Hh - 0.28), (-1.0, Hh - 0.1), (1.0, Hh - 0.1), (1.3, Hh - 0.28)], -0.95, 0.95, 0.04), PRIMARY)
    for s in (-1, 1):
        x = s * 1.12
        tread = side_ext([(-1.6, 0.30), (-1.35, 0.0), (1.35, 0.0), (1.6, 0.30), (1.45, 0.85), (-1.45, 0.85)], x - 0.34, x + 0.34, 0.05)
        sp.add(tread, BLACK)
        for z in np.linspace(-1.1, 1.1, 5):
            sp.add(cyl((x - 0.37, 0.36, z), (x + 0.37, 0.36, z), 0.22, 0.22, 20), IRON)
            sp.add(cyl((x + s * 0.36, 0.36, z), (x + s * 0.40, 0.36, z), 0.11, 0.11, 14), DARK)
        sp.add(side_ext([(-1.45, 0.88), (-1.25, 1.00), (1.25, 1.00), (1.45, 0.88), (1.40, 0.70), (-1.40, 0.70)], x - 0.42, x + 0.42, 0.04), PRIMARY)   # fender
        sp.add(stripe((x, 1.0, -1.40), (0.7, 0.04, 0.02), 4), ACCENT)
        sp.add(box((0.06, 0.30, 2.0), (x + s * 0.40, 0.55, 0.0), 0.01, 1), SECONDARY)
    return sp

def make_quad(pid, name, stats, desc):
    Hh = 1.8
    sp = PartSpec(pid, name, "legs", stats=stats, desc=desc)
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    sp.add(box((2.4, 0.30, 2.2), (0, Hh - 0.15, 0), 0.06, 2), SECONDARY)
    sp.add(box((1.6, 0.34, 1.5), (0, Hh - 0.45, 0), 0.06, 2), DARK)
    for sx in (-1, 1):
        for sz in (-1, 1):
            hip = np.array([sx * 0.95, Hh - 0.30, sz * 0.78]); knee = np.array([sx * 1.75, Hh + 0.15 - 0.2, sz * 1.15]); foot_p = np.array([sx * 2.15, 0.12, sz * 1.45])
            joint(sp, hip, 0.20, 0.18, axis="z")
            sp.add(obox(hip, knee, 0.26, 0.30, 0.05, 2), PRIMARY)
            joint(sp, knee, 0.17, 0.16, axis="z")
            sp.add(obox(knee, foot_p + np.array([0, 0.12, 0]), 0.20, 0.24, 0.05, 2), SECONDARY)
            sp.add(cyl(foot_p + np.array([0, 0.0, 0]), foot_p + np.array([0, 0.22, 0]), 0.20, 0.10, 14), IRON)
            sp.add(cyl(foot_p + np.array([0, -0.12, 0]), foot_p + np.array([0, 0.02, 0]), 0.26, 0.26, 16), BLACK)
            piston(sp, hip + np.array([0, -0.3, 0]), knee + np.array([-sx * 0.1, -0.35, 0]), 0.05)
    return sp

def legs():
    return [
        make_biped("legs_biped", "Walker Legs", 2.3, 0.62, 0.0,
                   dict(mass=8.0, speed=55, capacity=38, armor=80, power=-10), "Standard two-legged walker."),
        make_biped("legs_heavy", "Titan Legs", 2.05, 0.85, 0.5,
                   dict(mass=16.0, speed=34, capacity=78, armor=180, power=-20), "Wide stance, carries serious weight.", heavy=True),
        make_tracked("legs_tracks", "Siege Tracks", dict(mass=20.0, speed=30, capacity=95, armor=220, power=-25),
                     "Slow tank treads, huge load capacity."),
        make_quad("legs_quad", "Spider Legs", dict(mass=14.0, speed=48, capacity=58, armor=110, power=-30),
                  "Four-legged, stable platform."),
    ]

# ------------------------------------------------------------------------------------------------- arms
def make_arm(pid, name, up_w, fore_w, length, stats, desc, pistons=True):
    sp = PartSpec(pid, name, "arm", stats=stats, desc=desc)
    el = np.array([0, -0.72 * length, -0.06]); wr = np.array([0, -1.18 * length, -0.52 * length])
    sp.sockets = [socket("hand", (0, wr[1] - 0.02, wr[2] - 0.17), ["weapon"], label="Weapon")]
    sp.meta = {"length": length}
    joint(sp, (0, 0, 0), 0.21 + up_w * 0.15, 0.17, mat=IRON)
    plated(sp, side_ext([(-0.30 - up_w * 0.4, 0.12), (-0.30 - up_w * 0.4, -0.25), (0.30 + up_w * 0.4, -0.25), (0.30 + up_w * 0.4, 0.22)], -0.26 - up_w * 0.2, 0.26 + up_w * 0.2, 0.04, 1), SECONDARY, min_area=0.03)   # shoulder cap
    plated(sp, obox((0, -0.05, 0), el, 0.30 + up_w * 0.5, 0.36 + up_w * 0.5, 0.06, 1), PRIMARY, min_area=0.04)
    joint(sp, el, 0.18 + up_w * 0.12, 0.2 + up_w * 0.1)
    plated(sp, obox(el + np.array([0, -0.02, 0]), wr, 0.32 + fore_w * 0.5, 0.40 + fore_w * 0.5, 0.06, 1), PRIMARY, min_area=0.04)
    sp.add(side_ext([(-0.10, el[1] + 0.20), (-0.38 - fore_w * 0.3, el[1] - 0.10), (-0.15, el[1] - 0.45)], -0.17 - fore_w * 0.2, 0.17 + fore_w * 0.2, 0.02), SECONDARY)   # elbow guard
    sp.add(stripe((0, el[1] * 0.45, -0.25 - up_w * 0.3), (0.26, 0.05, 0.02), 4), ACCENT)
    # wrist mount ring (faces forward)
    mnt = np.array([0, wr[1] - 0.02, wr[2] - 0.02])
    sp.add(cyl(mnt, mnt + np.array([0, 0, -0.14]), 0.16 + fore_w * 0.1, 0.14 + fore_w * 0.1, 22), IRON)
    sp.add(cyl(mnt + np.array([0, 0, -0.14]), mnt + np.array([0, 0, -0.17]), 0.10, 0.10, 18), DARK)
    sp.add(bolts([mnt + np.array([0.12 * math.cos(a), 0.12 * math.sin(a), -0.14]) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)], (0, 0, -1), 0.012, 0.01), DARK)
    if pistons:
        piston(sp, (0, -0.12, 0.28 + up_w * 0.2), (0, el[1] - 0.12, 0.30 + fore_w * 0.2), 0.05 + up_w * 0.05)
    return sp

def arms():
    return [
        make_arm("arm_std", "Standard Arm", 0.0, 0.0, 1.25, dict(mass=2.2, armor=70, power=-5, aim=1.0), "Balanced arm."),
        make_arm("arm_heavy", "Hydraulic Arm", 0.55, 0.6, 1.20, dict(mass=4.5, armor=160, power=-10, aim=0.8), "Armoured and strong, slightly slower to aim."),
        make_arm("arm_light", "Light Arm", -0.3, -0.25, 1.35, dict(mass=1.2, armor=35, power=-3, aim=1.3), "Fast tracking, thin armour.", pistons=False),
    ]

# ------------------------------------------------------------------------------------------------- heads
def make_head(pid, name, stats, desc):
    sp = PartSpec(pid, name, "head", stats=stats, desc=desc)
    sp.sockets = []
    sp.add(cyl((0, 0, 0), (0, 0.10, 0), 0.28, 0.24, 20), DARK)
    return sp

def heads():
    out = []
    # dome
    sp = make_head("head_dome", "Sensor Dome", dict(mass=0.5, armor=20, power=-8, sensor=1.2), "Wide-angle sensor dome.")
    dome = prims.lathe([(0, 0.10), (0.30, 0.10), (0.30, 0.16), (0.27, 0.30), (0.20, 0.42), (0.10, 0.48), (0, 0.50)], 28)
    sp.add(dome, PRIMARY)
    sp.add(prims.torus(0.30, 0.018, 28, 8).translate(0, 0.17, 0), GLOWC)
    sp.add(cyl((0.08, 0.48, 0.0), (0.08, 0.80, 0.0), 0.012, 0.01, 8), IRON)
    sp.add(sph(0.022, (0.08, 0.80, 0), 8), GLOWR)
    out.append(sp)
    # visor
    sp = make_head("head_visor", "Visor Helm", dict(mass=0.8, armor=60, power=-5, sensor=1.0), "Armoured helm with targeting slit.")
    sp.add(side_ext([(-0.40, 0.10), (-0.46, 0.30), (-0.26, 0.52), (0.30, 0.52), (0.36, 0.10)], -0.30, 0.30, 0.04), PRIMARY)
    sp.add(side_ext([(-0.42, 0.26), (-0.44, 0.34), (-0.40, 0.38), (-0.38, 0.28)], -0.24, 0.24, 0.01), GLOWR)
    sp.add(side_ext([(-0.10, 0.52), (0.0, 0.62), (0.28, 0.62), (0.30, 0.52)], -0.10, 0.10, 0.02), SECONDARY)
    sp.add(box((0.05, 0.22, 0.5), (0.31, 0.30, 0.0), 0.01, 1), ACCENT) if False else None
    for sx in (-1, 1):
        sp.add(box((0.06, 0.26, 0.3), (sx * 0.33, 0.30, 0.0), 0.02, 2), SECONDARY)
    out.append(sp)
    # twin eye
    sp = make_head("head_twin", "Twin-Eye Scanner", dict(mass=0.6, armor=35, power=-12, sensor=1.5), "Dual lenses, best long range sensors.")
    sp.add(box((0.62, 0.26, 0.46), (0, 0.26, -0.02), 0.05, 2), PRIMARY)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.18, 0.28, -0.22), (sx * 0.18, 0.28, -0.46), 0.12, 0.13, 20), IRON)
        sp.add(cyl((sx * 0.18, 0.28, -0.46), (sx * 0.18, 0.28, -0.47), 0.095, 0.095, 18), GLOWC)
    sp.add(box((0.5, 0.06, 0.5), (0, 0.42, 0.02), 0.01, 1), SECONDARY)
    out.append(sp)
    # radar
    sp = make_head("head_radar", "Radar Mast", dict(mass=0.7, armor=15, power=-18, sensor=1.8), "Rotating radar. Huge range, fragile.")
    sp.add(cyl((0, 0.10, 0), (0, 0.55, 0), 0.07, 0.05, 14), IRON)
    sp.add(box((0.36, 0.10, 0.30), (0, 0.15, 0.0), 0.03, 2), PRIMARY)
    dish = prims.lathe([(0, 0), (0.30, 0.10), (0.34, 0.14), (0.31, 0.15), (0, 0.04)], 28).rotate("x", -80).translate(0, 0.66, -0.06)
    sp.add(dish, SECONDARY)
    sp.add(cyl((0, 0.66, 0.0), (0, 0.66, -0.20), 0.015, 0.015, 8), IRON)
    sp.add(sph(0.03, (0, 0.66, -0.21), 8), GLOWR)
    out.append(sp)
    return out

if __name__ == "__main__":
    for sp in legs() + arms() + heads():
        print(sp.id, sp.tris())
        preview_mesh(sp.mesh(ao=False), f"pv_{sp.id}.png", size=360, views=("iso", "front", "right"))
