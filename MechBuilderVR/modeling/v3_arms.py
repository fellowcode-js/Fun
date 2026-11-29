from hs import *
from v3_legs import pv

# ------------------------------------------------------------------------------------------ arms
def make_arm(pid, name, up_w, fore_w, length, stats, desc, pistons=True, style="std"):
    sp = P(pid, name, "arm", stats=stats, desc=desc)
    el = np.array([0, -0.72 * length, -0.06]); wr = np.array([0, -1.18 * length, -0.52 * length])
    sp.sockets = [socket("hand", (0, wr[1] - 0.02, wr[2] - 0.17), ["weapon"], label="Weapon")]
    sp.meta = {"length": length}
    uw = 0.34 + up_w * 0.5; fw = 0.34 + fore_w * 0.5
    joint(sp, (0, 0, 0), 0.22 + up_w * 0.12, 0.20 + 0.03 * up_w)
    # shoulder cap, layered
    sp.add(prism([(-0.40 - up_w * 0.3, 0.14), (-0.46 - up_w * 0.3, -0.10), (-0.20, -0.34), (0.30, -0.30), (0.40 + up_w * 0.3, -0.06), (0.34, 0.20)], -0.27 - up_w * 0.2, 0.27 + up_w * 0.2), SECONDARY, 0.02, seg=2)
    sp.add(prism([(-0.36 - up_w * 0.3, 0.20), (-0.10, 0.28), (0.34, 0.24), (0.30, 0.20), (-0.30, 0.16)], -0.22 - up_w * 0.2, 0.22 + up_w * 0.2), PRIMARY, 0.012)
    # upper arm: dark frame with armour wings
    sp.add(limb((0, -0.10, 0), el, [(0, uw * 0.86, 0.42 + up_w * 0.3), (0.5, uw * 0.78, 0.36 + up_w * 0.3), (1, uw * 0.70, 0.34 + up_w * 0.25)]), DARK, 0.012)
    for sx in (-1, 1):
        sp.add(limb((sx * uw * 0.46, -0.12, 0.0), el + np.array([sx * uw * 0.42, 0.04, 0]), [(0, 0.10, 0.44 + up_w * 0.3), (0.5, 0.12, 0.40 + up_w * 0.3), (1, 0.10, 0.36 + up_w * 0.25)]), PRIMARY, 0.014, seg=2)
    sp.add(limb((0, -0.14, -0.25 - up_w * 0.2), el + np.array([0, 0.02, -0.22 - up_w * 0.2]), [(0, uw * 0.74, 0.09), (0.5, uw * 0.82, 0.10), (1, uw * 0.62, 0.09)]), PRIMARY, 0.016, seg=2)
    sp.add(limb((0, -0.22, -0.31 - up_w * 0.2), el + np.array([0, -0.04, -0.28 - up_w * 0.2]), [(0.1, uw * 0.20, 0.03), (0.9, uw * 0.20, 0.03)]), ACCENT, 0.005)
    # elbow
    joint(sp, el, 0.19 + up_w * 0.10, 0.20 + up_w * 0.08, cap=GLOWH)
    sp.add(prism([(el[2] - 0.12, el[1] + 0.28), (el[2] - 0.44 - fore_w * 0.2, el[1] + 0.02), (el[2] - 0.12, el[1] - 0.36), (el[2] + 0.04, el[1] - 0.05)], -0.17 - fore_w * 0.2, 0.17 + fore_w * 0.2), SECONDARY, 0.02, seg=2)
    # forearm: chunky, tapering to the wrist
    sp.add(limb(el + np.array([0, -0.02, 0]), wr, [(0, fw * 0.80, 0.44 + fore_w * 0.3), (0.45, fw * 0.96, 0.50 + fore_w * 0.3), (1, fw * 0.66, 0.36 + fore_w * 0.2)]), DARK, 0.012)
    d = wr - el; L = float(np.linalg.norm(d)); u = d / L; n = np.array([0, -u[2], u[1]]) * -1; n /= np.linalg.norm(n)
    for sx in (-1, 1):
        sp.add(limb(el + u * L * 0.12 + np.array([sx * fw * 0.50, 0, 0]), wr - u * L * 0.04 + np.array([sx * fw * 0.36, 0, 0]), [(0, 0.10, 0.52 + fore_w * 0.3), (0.5, 0.12, 0.56 + fore_w * 0.3), (1, 0.10, 0.40 + fore_w * 0.2)]), PRIMARY, 0.014, seg=2)
    sp.add(limb(el + u * L * 0.15 + n * (0.27 + fore_w * 0.1), wr - u * L * 0.1 + n * (0.18 + fore_w * 0.1), [(0, fw * 0.84, 0.09), (0.5, fw * 0.92, 0.10), (1, fw * 0.62, 0.08)]), PRIMARY, 0.016, seg=2)
    sp.add(limb(el + u * L * 0.25 + n * (0.33 + fore_w * 0.1), wr - u * L * 0.25 + n * (0.26 + fore_w * 0.1), [(0, fw * 0.16, 0.03), (1, fw * 0.16, 0.03)]), ACCENT, 0.005)
    # wrist mount ring (faces forward)
    mnt = np.array([0, wr[1] - 0.02, wr[2] - 0.02])
    sp.add(cylx(mnt, mnt + np.array([0, 0, -0.14]), 0.17 + fore_w * 0.1, 0.15 + fore_w * 0.1, 26), IRON)
    sp.add(cylx(mnt + np.array([0, 0, -0.14]), mnt + np.array([0, 0, -0.17]), 0.11, 0.11, 20), DARK)
    sp.add(cylx(mnt + np.array([0, 0, -0.17]), mnt + np.array([0, 0, -0.175]), 0.06, 0.06, 14), GLOWC)
    sp.add(bolts([mnt + np.array([0.13 * math.cos(a), 0.13 * math.sin(a), -0.14]) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)], (0, 0, -1), 0.012, 0.01), DARK)
    if pistons:
        piston(sp, (0, -0.15, 0.30 + up_w * 0.2), (0, el[1] - 0.10, 0.32 + fore_w * 0.2), 0.055 + up_w * 0.05)
        piston(sp, el + np.array([0, 0.05, 0.32]), wr + np.array([0, 0.2, 0.28]), 0.045)
    cable(sp, [(0.12, -0.2, 0.28), (0.18, el[1] * 0.5, 0.34), (0.12, el[1] - 0.1, 0.34), (0.10, wr[1] + 0.1, wr[2] + 0.35)], 0.02)
    if style == "claw":
        # armoured claw hand replaces the plain wrist ring front
        f0 = mnt + np.array([0, 0, -0.17])
        sp.add(box((0.34, 0.30, 0.18), f0 + np.array([0, 0, -0.09]), 0.0), DARK, 0.02)
        for k in (-1, 0, 1):
            sp.add(limb(f0 + np.array([k * 0.12, -0.06, -0.14]), f0 + np.array([k * 0.14, -0.20, -0.52]), [(0, 0.08, 0.10), (0.6, 0.07, 0.09), (1, 0.02, 0.03)]), IRON, 0.008)
        sp.add(limb(f0 + np.array([0, 0.14, -0.14]), f0 + np.array([0, 0.22, -0.46]), [(0, 0.10, 0.10), (1, 0.03, 0.04)]), IRON, 0.008)
    return sp

def arms_v3():
    return [
        make_arm("arm_std", "Standard Arm", 0.0, 0.0, 1.25, dict(mass=2.2, armor=70, power=-5, aim=1.0), "Balanced arm."),
        make_arm("arm_heavy", "Hydraulic Arm", 0.55, 0.6, 1.20, dict(mass=4.5, armor=160, power=-10, aim=0.8), "Armoured and strong, slightly slower to aim."),
        make_arm("arm_light", "Light Arm", -0.3, -0.25, 1.35, dict(mass=1.2, armor=35, power=-3, aim=1.3), "Fast tracking, thin armour.", pistons=False),
        make_arm("arm_claw", "Claw Arm", 0.1, 0.2, 1.25, dict(mass=3.4, armor=120, power=-8, aim=0.9, grip=1), "Grabbing arm with a vice grip.", style="claw"),
        make_arm("arm_piston", "Piston Arm", 0.7, 0.8, 1.10, dict(mass=5.6, armor=210, power=-14, aim=0.7), "Heavy industrial ram arm. Slow, brutal."),
    ]

# ------------------------------------------------------------------------------------------ heads
def base_head(sp, r=0.30):
    sp.add(cylx((0, 0, 0), (0, 0.12, 0), r, r * 0.88, 28), DARK)
    sp.add(cylx((0, 0.12, 0), (0, 0.15, 0), r * 0.9, r * 0.9, 28), IRON)

def make_head(pid, name, stats, desc):
    sp = P(pid, name, "head", stats=stats, desc=desc)
    base_head(sp)
    return sp

def heads_v3():
    out = []
    # --- sensor dome
    sp = make_head("head_dome", "Sensor Dome", dict(mass=0.5, armor=20, power=-8, sensor=1.2), "Wide-angle sensor dome.")
    sp.add(prims.lathe([(0, 0.15), (0.31, 0.15), (0.33, 0.20), (0.29, 0.34), (0.22, 0.46), (0.11, 0.52), (0, 0.54)], 36), PRIMARY)
    sp.add(prims.torus(0.30, 0.018, 36, 8).translate(0, 0.22, 0), GLOWC)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        sp.add(prism([(-0.02, 0.16), (-0.02, 0.44), (0.04, 0.50), (0.04, 0.16)], -0.03, 0.03).rotate("y", math.degrees(a)).translate(0, 0, 0), SECONDARY, 0.008)
    sp.add(cylx((0.10, 0.52, 0.0), (0.10, 0.92, 0.0), 0.014, 0.008, 8), IRON)
    sp.add(sph(0.026, (0.10, 0.92, 0), 8), GLOWR)
    out.append(sp)
    # --- visor helm
    sp = make_head("head_visor", "Visor Helm", dict(mass=0.8, armor=60, power=-5, sensor=1.0), "Armoured helm with targeting slit.")
    sp.add(prism([(-0.40, 0.15), (-0.50, 0.30), (-0.30, 0.56), (0.30, 0.56), (0.38, 0.15)], -0.30, 0.30), PRIMARY, 0.02, seg=2)
    sp.add(prism([(-0.51, 0.27), (-0.53, 0.37), (-0.46, 0.41), (-0.44, 0.29)], -0.24, 0.24), GLOWR)
    sp.add(prism([(-0.44, 0.45), (-0.30, 0.58), (-0.04, 0.58), (-0.30, 0.45)], -0.16, 0.16), ACCENT, 0.008)
    sp.add(prism([(-0.10, 0.56), (0.0, 0.70), (0.30, 0.70), (0.32, 0.56)], -0.09, 0.09), SECONDARY, 0.014)
    for sx in (-1, 1):
        sp.add(taper_blk(sx * 0.34, 0.34, 0.0, 0.08, 0.40, 0.06, 0.32, 0.30), SECONDARY, 0.014)
        sp.add(cylx((sx * 0.38, 0.34, -0.05), (sx * 0.40, 0.34, -0.05), 0.07, 0.07, 14), GLOWC)
    out.append(sp)
    # --- twin eye
    sp = make_head("head_twin", "Twin-Eye Scanner", dict(mass=0.6, armor=35, power=-12, sensor=1.5), "Dual lenses, best long range sensors.")
    sp.add(taper_blk(0, 0.30, -0.02, 0.70, 0.52, 0.60, 0.44, 0.30), PRIMARY, 0.02, seg=2)
    sp.add(taper_blk(0, 0.50, 0.04, 0.54, 0.40, 0.40, 0.30, 0.10), SECONDARY, 0.014)
    for sx in (-1, 1):
        sp.add(cylx((sx * 0.20, 0.30, -0.22), (sx * 0.20, 0.30, -0.50), 0.13, 0.14, 24), DARK)
        sp.add(cylx((sx * 0.20, 0.30, -0.50), (sx * 0.20, 0.30, -0.56), 0.16, 0.16, 24), IRON)
        sp.add(cylx((sx * 0.20, 0.30, -0.56), (sx * 0.20, 0.30, -0.57), 0.11, 0.11, 24), GLOWC)
        sp.add(cylx((sx * 0.20, 0.30, -0.57), (sx * 0.20, 0.30, -0.575), 0.04, 0.04, 14), M("glow_white", (1, 1, 1), emis=(1, 1, 1)))
        sp.add(prism([(-0.30, 0.46), (-0.58, 0.50), (-0.60, 0.54), (-0.28, 0.52)], sx * 0.20 - 0.14, sx * 0.20 + 0.14), SECONDARY, 0.008)
    out.append(sp)
    # --- radar mast
    sp = make_head("head_radar", "Radar Mast", dict(mass=0.7, armor=15, power=-18, sensor=1.8), "Rotating radar. Huge range, fragile.")
    sp.add(taper_blk(0, 0.24, 0.0, 0.42, 0.34, 0.32, 0.28, 0.20), PRIMARY, 0.016)
    sp.add(cylx((0, 0.34, 0), (0, 0.62, 0), 0.07, 0.05, 16), IRON)
    sp.add(prims.lathe([(0, 0), (0.28, 0.10), (0.36, 0.16), (0.33, 0.17), (0, 0.05)], 32).rotate("x", -75).translate(0, 0.72, -0.06), SECONDARY)
    sp.add(cylx((0, 0.72, 0.0), (0, 0.72, -0.26), 0.016, 0.016, 8), IRON)
    sp.add(sph(0.034, (0, 0.72, -0.27), 8), GLOWR)
    out.append(sp)
    # --- cyclops
    sp = make_head("head_cyclops", "Cyclops Eye", dict(mass=0.7, armor=40, power=-10, sensor=1.3), "One big lens in an armoured shell.")
    sp.add(taper_blk(0, 0.30, 0.0, 0.80, 0.70, 0.64, 0.56, 0.34), PRIMARY, 0.02, seg=2)
    sp.add(prism([(-0.35, 0.28), (-0.46, 0.34), (-0.46, 0.56), (-0.30, 0.52)], -0.32, 0.32), SECONDARY, 0.014)
    sp.add(cylx((0, 0.34, -0.40), (0, 0.34, -0.56), 0.17, 0.17, 28), IRON)
    sp.add(cylx((0, 0.34, -0.56), (0, 0.34, -0.585), 0.12, 0.12, 28), GLOWR)
    sp.add(prims.torus(0.145, 0.015, 28, 8).rotate("x", 90).translate(0, 0.34, -0.575), BLACK)
    out.append(sp)
    # --- antler
    sp = make_head("head_antler", "Antler Array", dict(mass=0.6, armor=25, power=-16, sensor=1.7), "A crown of antennas. Superb sensors, thin armour.")
    sp.add(taper_blk(0, 0.26, 0.0, 0.50, 0.44, 0.40, 0.36, 0.24), PRIMARY, 0.018)
    sp.add(cylx((0, 0.30, -0.18), (0, 0.30, -0.34), 0.07, 0.07, 16), GLOWC)
    for sx in (-1, 1):
        for k, (dx, dy, dz) in enumerate(((0.35, 0.65, -0.1), (0.6, 0.45, 0.1), (0.2, 0.9, 0.2))):
            pts = [(sx * 0.10, 0.36, 0.0), (sx * dx * 0.5, 0.36 + dy * 0.5, dz * 0.3), (sx * dx, 0.36 + dy, dz)]
            sp.add(tube_path(pts, 0.016, 6), IRON)
            sp.add(sph(0.03, pts[-1], 8), GLOWR if k == 2 else GLOWC)
    out.append(sp)
    # --- bubble canopy
    sp = make_head("head_bubble", "Bubble Pod", dict(mass=0.9, armor=18, power=-6, sensor=1.0), "A clear dome with a camera inside. Cheap and light.")
    sp.add(prims.lathe([(0, 0.15), (0.34, 0.15), (0.36, 0.22), (0.32, 0.40), (0.22, 0.54), (0.10, 0.60), (0, 0.62)], 36), M("glass_dome", (0.08, 0.16, 0.20), 0.0, 0.08))
    sp.add(prims.torus(0.35, 0.03, 36, 10).translate(0, 0.19, 0), PRIMARY)
    sp.add(taper_blk(0, 0.34, -0.06, 0.20, 0.24, 0.16, 0.2, 0.2), DARK, 0.012)
    sp.add(cylx((0, 0.36, -0.16), (0, 0.36, -0.24), 0.06, 0.06, 16), GLOWC)
    out.append(sp)
    return out

if __name__ == "__main__":
    import sys
    for sp in arms_v3() + heads_v3():
        print(sp.id, sp.tris())
        if len(sys.argv) < 2 or sys.argv[1] in sp.id:
            pv(sp, f"/tmp/v3_{sp.id}.png", size=360, views=("iso", "front", "right"))
