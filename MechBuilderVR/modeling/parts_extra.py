from mech_lib import *
from parts_limbs import joint, piston, make_arm, make_head, make_biped, foot
from parts_gear import make_weapon, make_sh, make_back, make_acc, barrel
from parts_torso import make_torso

def ring(sp, z, r, mat=IRON, y=0.0, x=0.0, t=0.012):
    sp.add(prims.torus(r, t, 24, 6).rotate("x", 90).translate(x, y, z), mat)

# ---------------------------------------------------------------------------------------------- weapons
def new_weapons():
    out = []
    # Gatling: six barrels around a core, motor housing
    sp = make_weapon("wpn_gatling", "Rotary Cannon", dict(mass=4.2, damage=7, rate=22.0, heat=2, power=-18, range=100), "Spools up and shreds. Hot and hungry.")
    sp.meta = {"muzzle": [0, 0, -1.7], "fire": "gun", "spin": True}
    plated(sp, box((0.40, 0.40, 0.7), (0, 0, -0.30), 0.05, 1), PRIMARY, min_area=0.05)
    sp.add(cyl((0, 0, -0.65), (0, 0, -1.55), 0.075, 0.075, 18), DARK)
    for i in range(6):
        a = i * math.pi / 3
        x, y = 0.115 * math.cos(a), 0.115 * math.sin(a)
        sp.add(cyl((x, y, -0.65), (x, y, -1.70), 0.032, 0.030, 12), DARK)
        sp.add(cyl((x, y, -1.70), (x, y, -1.72), 0.038, 0.038, 12), IRON)
    for z in (-0.78, -1.15, -1.55):
        ring(sp, z, 0.16, IRON, t=0.02)
    sp.add(box((0.22, 0.22, 0.32), (0, 0.28, -0.20), 0.04, 2), SECONDARY)
    sp.add(vents((0.201, 0.0, -0.3), 4, (0.01, 0.035, 0.4), 0.075, axis="x"), BLACK) if False else None
    sp.add(box((0.14, 0.4, 0.22), (0, -0.30, -0.12), 0.03, 1), DARK)
    sp.add(stripe((0, 0.0, -0.62), (0.3, 0.04, 0.02), 3), ACCENT)
    out.append(sp)
    # Plasma cannon: fat barrel with glowing coils and a flared muzzle
    sp = make_weapon("wpn_plasma", "Plasma Cannon", dict(mass=5.0, damage=48, rate=1.6, heat=22, power=-45, range=180), "Superheated bolts that splash.")
    sp.meta = {"muzzle": [0, 0, -1.7], "fire": "plasma"}
    plated(sp, box((0.42, 0.42, 0.8), (0, 0, -0.32), 0.06, 1), SECONDARY, min_area=0.05)
    sp.add(cyl((0, 0, -0.7), (0, 0, -1.5), 0.13, 0.11, 22), DARK)
    for z in np.linspace(-0.82, -1.38, 5):
        sp.add(prims.torus(0.145, 0.03, 24, 8).rotate("x", 90).translate(0, 0, z), PURPLE if False else GLOWC)
    sp.add(cyl((0, 0, -1.5), (0, 0, -1.78), 0.11, 0.21, 24), IRON)
    sp.add(cyl((0, 0, -1.78), (0, 0, -1.785), 0.18, 0.18, 24), GLOWC)
    sp.add(cyl((0, 0.30, -0.2), (0, 0.30, -0.62), 0.09, 0.09, 18), PRIMARY)
    sp.add(sph(0.12, (0, 0, -0.1), 16), GLOWC)
    out.append(sp)
    # Scatter gun: wide slab barrels, heat vents
    sp = make_weapon("wpn_scatter", "Scatter Cannon", dict(mass=3.4, damage=9, rate=1.8, heat=8, power=-10, range=45), "Pellet blast. Devastating up close.")
    sp.meta = {"muzzle": [0, 0, -1.2], "fire": "scatter", "pellets": 9}
    plated(sp, box((0.50, 0.34, 0.55), (0, 0, -0.22), 0.05, 1), PRIMARY, min_area=0.05)
    for dx in (-0.13, 0.13):
        sp.add(cyl((dx, 0.0, -0.45), (dx, 0.0, -1.15), 0.09, 0.10, 18), DARK)
        sp.add(cyl((dx, 0.0, -1.15), (dx, 0.0, -1.19), 0.11, 0.11, 18), IRON)
        sp.add(cyl((dx, 0.0, -1.19), (dx, 0.0, -1.192), 0.08, 0.08, 16), BLACK)
    sp.add(box((0.5, 0.06, 0.5), (0, 0.19, -0.7), 0.01, 1), SECONDARY)
    sp.add(vents((0, 0.23, -0.6), 4, (0.4, 0.012, 0.05), 0.09, axis="y"), BLACK) if False else None
    out.append(sp)
    # Laser: long slim emitter with lens + cooling fins
    sp = make_weapon("wpn_laser", "Beam Laser", dict(mass=3.0, damage=11, rate=10.0, heat=5, power=-30, range=220), "Continuous beam, no ammo, runs hot.")
    sp.meta = {"muzzle": [0, 0, -1.7], "fire": "beam"}
    plated(sp, box((0.30, 0.34, 0.60), (0, 0, -0.25), 0.05, 1), SECONDARY, min_area=0.05)
    sp.add(cyl((0, 0, -0.55), (0, 0, -1.6), 0.06, 0.05, 18), IRON)
    for z in np.linspace(-0.7, -1.4, 8):
        sp.add(box((0.22, 0.22, 0.025), (0, 0, z), 0.004, 1), DARK)
    sp.add(cyl((0, 0, -1.6), (0, 0, -1.72), 0.075, 0.095, 20), DARK)
    sp.add(cyl((0, 0, -1.72), (0, 0, -1.725), 0.07, 0.07, 20), GLOWR)
    sp.add(box((0.1, 0.12, 0.3), (0, 0.23, -0.15), 0.02, 1), PRIMARY)
    out.append(sp)
    # Grenade launcher: revolver drum
    sp = make_weapon("wpn_grenade", "Grenade Launcher", dict(mass=3.8, damage=38, rate=2.2, heat=9, power=-9, range=110), "Lobs arcing explosive shells.")
    sp.meta = {"muzzle": [0, 0.05, -1.1], "fire": "grenade"}
    plated(sp, box((0.34, 0.30, 0.5), (0, 0, -0.15), 0.05, 1), SECONDARY, min_area=0.05)
    sp.add(cyl((0.0, 0.0, -0.58), (0.0, 0.0, -0.84), 0.20, 0.20, 28), PRIMARY)
    for i in range(6):
        a = i * math.pi / 3
        sp.add(cyl((0.12 * math.cos(a), 0.12 * math.sin(a), -0.57), (0.12 * math.cos(a), 0.12 * math.sin(a), -0.85), 0.045, 0.045, 12), BLACK)
    sp.add(cyl((0, 0.05, -0.85), (0, 0.05, -1.1), 0.075, 0.08, 18), DARK)
    sp.add(cyl((0, 0.05, -1.1), (0, 0.05, -1.14), 0.1, 0.1, 18), IRON)
    out.append(sp)
    # Pile driver: melee ram with an exposed piston and a spike
    sp = make_weapon("wpn_piledriver", "Pile Driver", dict(mass=6.5, damage=110, rate=0.8, heat=8, power=-16, range=5), "Crushing melee spike. Close the gap.")
    sp.meta = {"muzzle": [0, 0, -1.7], "fire": "melee"}
    plated(sp, box((0.46, 0.46, 0.7), (0, 0, -0.3), 0.06, 1), PRIMARY, min_area=0.05)
    sp.add(cyl((0, 0, -0.65), (0, 0, -1.2), 0.17, 0.15, 22), DARK)
    sp.add(cyl((0, 0, -1.2), (0, 0, -1.55), 0.10, 0.10, 18), IRON)
    sp.add(cyl((0, 0, -1.55), (0, 0, -1.95), 0.10, 0.008, 18), IRON)
    for sx in (-1, 1):
        piston(sp, (sx * 0.28, 0.12, -0.2), (sx * 0.20, 0.12, -1.1), 0.04)
    sp.add(stripe((0, 0.0, -0.66), (0.4, 0.04, 0.02), 4), ACCENT)
    out.append(sp)
    # Tesla arc: coil with exposed prongs
    sp = make_weapon("wpn_tesla", "Arc Caster", dict(mass=3.2, damage=22, rate=4.0, heat=12, power=-35, range=40), "Chains lightning between nearby targets.")
    sp.meta = {"muzzle": [0, 0, -1.1], "fire": "arc"}
    plated(sp, box((0.34, 0.34, 0.5), (0, 0, -0.2), 0.05, 1), SECONDARY, min_area=0.05)
    sp.add(cyl((0, 0, -0.45), (0, 0, -0.95), 0.07, 0.07, 16), IRON)
    for z in np.linspace(-0.5, -0.9, 6):
        sp.add(prims.torus(0.11, 0.022, 20, 6).rotate("x", 90).translate(0, 0, z), BRASS if False else GLOWH)
    for a in range(4):
        r = math.radians(a * 90 + 45)
        sp.add(tube_path([(0.06 * math.cos(r), 0.06 * math.sin(r), -0.9), (0.16 * math.cos(r), 0.16 * math.sin(r), -1.05), (0.07 * math.cos(r), 0.07 * math.sin(r), -1.25)], 0.012, 8), IRON)
    sp.add(sph(0.07, (0, 0, -1.2), 14), GLOWC)
    out.append(sp)
    return out

# ---------------------------------------------------------------------------------------------- torsos
def new_torsos():
    out = []
    t = make_torso("torso_raider", "Raider Cab", 1.9, 2.2, 1.45, style="scout",
                   stats=dict(mass=3.8, armor=190, power=210, heatCap=130, sensor=1.3), desc="Low, fast, aggressive. Mid reactor.")
    out.append(t)
    t = make_torso("torso_hauler", "Hauler Cab", 2.5, 2.8, 1.8, style="fortress",
                   stats=dict(mass=7.5, armor=420, power=380, heatCap=300, sensor=0.9), desc="Huge reactor and cooling. Built to carry loads.")
    out.append(t)
    return out

# ---------------------------------------------------------------------------------------------- legs
def make_strider():
    """Digitigrade (reverse-joint) legs: thigh forward, shin back, long foot."""
    Hh = 2.6
    sp = PartSpec("legs_strider", "Strider Legs", "legs", stats=dict(mass=9.0, speed=72, capacity=34, armor=70, power=-14), desc="Bird-like legs. Fast and agile, light loads.")
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    plated(sp, box((1.9, 0.26, 1.0), (0, Hh - 0.13, 0), 0.05, 1), SECONDARY, min_area=0.05)
    for s in (-1, 1):
        x = s * 0.62
        hip = np.array([x, Hh - 0.12, 0.0]); knee = np.array([x, Hh * 0.55, -0.55]); ank = np.array([x, 0.55, 0.35]); toe = np.array([x, 0.12, -0.45])
        joint(sp, hip, 0.24, 0.2)
        plated(sp, obox(hip, knee, 0.42, 0.50, 0.07, 1), PRIMARY, min_area=0.05)
        joint(sp, knee, 0.2, 0.2)
        plated(sp, obox(knee, ank, 0.30, 0.36, 0.06, 1), PRIMARY, min_area=0.04)
        piston(sp, (x, Hh - 0.45, 0.25), (x, Hh * 0.55 - 0.1, 0.20), 0.06)
        joint(sp, ank, 0.17, 0.2)
        sp.add(obox(ank, toe + np.array([0, 0.1, 0]), 0.22, 0.2, 0.05, 1), SECONDARY)
        # three toes
        for dx in (-0.16, 0.0, 0.16):
            sp.add(obox(toe + np.array([0, 0.12, 0.1]), toe + np.array([dx, 0.0, -0.45]), 0.12, 0.10, 0.03, 1), SECONDARY)
        sp.add(box((0.30, 0.06, 0.40), (x, 0.03, 0.35), 0.01, 1), BLACK)   # heel
    return sp

def make_hover():
    Hh = 1.1
    sp = PartSpec("legs_hover", "Hover Skirt", "legs", stats=dict(mass=12.0, speed=85, capacity=60, armor=90, power=-40), desc="Glides on thrust. Very fast, power hungry.")
    sp.sockets = [socket("hip", (0, Hh, 0), ["torso"], label="Torso")]
    sp.meta = {"height": Hh}
    plated(sp, side_ext([(-1.6, 0.35), (-1.9, 0.6), (-1.4, 1.1), (1.4, 1.1), (1.9, 0.6), (1.6, 0.35)], -1.4, 1.4, 0.06, 1), PRIMARY, min_area=0.1)
    plated(sp, box((2.6, 0.18, 2.8), (0, 0.5, 0), 0.05, 1), SECONDARY, min_area=0.1)
    for sx in (-1, 1):
        for sz in (-1, 1):
            c = (sx * 1.0, 0.0, sz * 1.0)
            sp.add(cyl((c[0], 0.28, c[2]), (c[0], 0.62, c[2]), 0.56, 0.62, 28), DARK)
            sp.add(cyl((c[0], 0.20, c[2]), (c[0], 0.30, c[2]), 0.50, 0.50, 28), IRON)
            sp.add(cyl((c[0], 0.19, c[2]), (c[0], 0.20, c[2]), 0.42, 0.42, 28), GLOWC)
            sp.add(prims.torus(0.56, 0.05, 28, 8).translate(c[0], 0.30, c[2]), PRIMARY)
    sp.add(stripe((0, 0.82, -1.9), (1.8, 0.07, 0.02), 6), ACCENT)
    return sp

# ---------------------------------------------------------------------------------------------- arms
def new_arms():
    out = []
    # Claw arm: standard arm with a big hand pincer below the wrist
    sp = make_arm("arm_claw", "Claw Arm", 0.2, 0.2, 1.25, dict(mass=3.4, armor=120, power=-8, aim=0.9, grip=1), "Armoured arm with a built-in pincer.", pistons=True)
    el = np.array([0, -0.72 * 1.25, -0.06]); wr = np.array([0, -1.18 * 1.25, -0.52 * 1.25])
    for dx in (-1, 1):
        sp.add(obox(wr + np.array([dx * 0.10, -0.12, -0.14]), wr + np.array([dx * 0.22, -0.08, -0.62]), 0.10, 0.10, 0.02, 1), IRON)
        sp.add(obox(wr + np.array([dx * 0.22, -0.08, -0.62]), wr + np.array([dx * 0.07, -0.05, -0.85]), 0.09, 0.08, 0.02, 1), IRON)
    out.append(sp)
    # Piston arm: very thick, short
    sp = make_arm("arm_piston", "Piston Arm", 0.8, 0.9, 1.1, dict(mass=5.6, armor=210, power=-14, aim=0.7), "Slab armour and giant pistons. Slow to aim, hard to kill.")
    out.append(sp)
    return out

# ---------------------------------------------------------------------------------------------- heads
def new_heads():
    out = []
    sp = make_head("head_cyclops", "Cyclops", dict(mass=0.7, armor=40, power=-10, sensor=1.3), "One big eye in a rounded armour hood.")
    plated(sp, side_ext([(-0.35, 0.10), (-0.38, 0.30), (-0.18, 0.50), (0.28, 0.52), (0.34, 0.10)], -0.28, 0.28, 0.04, 1), PRIMARY, min_area=0.04)
    sp.add(cyl((0, 0.30, -0.36), (0, 0.30, -0.44), 0.14, 0.16, 22), DARK)
    sp.add(cyl((0, 0.30, -0.44), (0, 0.30, -0.445), 0.11, 0.11, 22), GLOWR)
    sp.add(prims.torus(0.16, 0.015, 24, 6).translate(0, 0.30, -0.44).rotate("x", 0), IRON) if False else None
    for sx in (-1, 1):
        sp.add(box((0.05, 0.30, 0.32), (sx * 0.30, 0.30, 0.0), 0.02, 1), SECONDARY)
    out.append(sp)
    sp = make_head("head_antler", "Antler Array", dict(mass=0.6, armor=25, power=-16, sensor=1.7), "Branching sensor masts. Superb range.")
    plated(sp, box((0.5, 0.2, 0.4), (0, 0.20, 0), 0.04, 1), PRIMARY, min_area=0.04)
    for sx in (-1, 1):
        sp.add(tube_path([(sx * 0.15, 0.28, 0), (sx * 0.3, 0.55, -0.05), (sx * 0.5, 0.82, -0.1), (sx * 0.62, 1.1, -0.1)], 0.018, 8), IRON)
        sp.add(tube_path([(sx * 0.3, 0.55, -0.05), (sx * 0.55, 0.62, -0.12)], 0.014, 8), IRON)
        sp.add(sph(0.03, (sx * 0.62, 1.1, -0.1), 8), GLOWR)
        sp.add(sph(0.03, (sx * 0.55, 0.62, -0.12), 8), GLOWC)
    sp.add(cyl((0, 0.24, -0.20), (0, 0.24, -0.26), 0.10, 0.10, 18), GLOWC)
    out.append(sp)
    sp = make_head("head_bubble", "Bubble Dome", dict(mass=0.9, armor=18, power=-6, sensor=1.0), "A glass bubble with a rotating sensor inside.")
    sp.add(prims.superellipsoid(0.34, 0.26, 0.34, 1.0, 1.0, 28, 14).translate(0, 0.28, 0), GLASS if False else SECONDARY)
    sp.add(prims.torus(0.34, 0.03, 28, 8).translate(0, 0.12, 0), PRIMARY)
    sp.add(cyl((0, 0.15, 0), (0, 0.30, 0), 0.06, 0.05, 12), IRON)
    sp.add(box((0.2, 0.08, 0.12), (0, 0.34, -0.04), 0.02, 1), DARK)
    sp.add(sph(0.05, (0, 0.34, -0.12), 10), GLOWC)
    out.append(sp)
    return out

# ---------------------------------------------------------------------------------------------- shoulders
def new_shoulders():
    out = []
    sp = make_sh("sh_disc", "Round Shield", dict(mass=2.4, armor=140, power=0), "A big round plate that covers the arm joint.")
    plated(sp, side_ext([(-0.5, 0.0), (-0.55, 0.3), (-0.3, 0.6), (0.3, 0.6), (0.55, 0.3), (0.5, 0.0)], -0.12, 0.12, 0.03, 1), PRIMARY, min_area=0.04)
    sp.add(cyl((0.13, 0.30, 0.0), (0.24, 0.30, 0.0), 0.28, 0.28, 32), SECONDARY)
    sp.add(cyl((0.24, 0.30, 0.0), (0.26, 0.30, 0.0), 0.12, 0.12, 24), ACCENT)
    out.append(sp)
    sp = make_sh("sh_cannon", "Shoulder Cannon", dict(mass=3.0, armor=30, power=-14, damage=26, rate=3.0, heat=7, range=150), "A fixed cannon over the shoulder.")
    sp.meta = {"mountsWeapon": True, "muzzle": [0, 0.5, -1.0], "fire": "gun"}
    sp.add(box((0.36, 0.14, 0.5), (0, 0.07, 0), 0.03, 1), SECONDARY)
    plated(sp, box((0.30, 0.28, 0.7), (0, 0.32, -0.1), 0.05, 1), PRIMARY, min_area=0.04)
    sp.add(cyl((0, 0.36, -0.45), (0, 0.36, -1.0), 0.06, 0.06, 16), DARK)
    sp.add(cyl((0, 0.36, -1.0), (0, 0.36, -1.04), 0.08, 0.08, 16), IRON)
    out.append(sp)
    sp = make_sh("sh_rack", "Rocket Rack 12", dict(mass=3.6, armor=30, power=-8, damage=30, rate=2.0, heat=12, range=240), "Twelve small rockets, fired in salvos.")
    sp.meta = {"mountsWeapon": True, "muzzle": [0, 0.5, -0.8], "fire": "missile"}
    sp.add(box((0.5, 0.14, 0.7), (0, 0.07, 0), 0.03, 1), SECONDARY)
    plated(sp, box((0.52, 0.44, 0.8), (0, 0.38, -0.05), 0.05, 1), PRIMARY, min_area=0.05)
    for i in range(4):
        for j in range(3):
            x = -0.18 + i * 0.12; y = 0.24 + j * 0.14
            sp.add(cyl((x, y, -0.45), (x, y, -0.48), 0.045, 0.045, 12), DARK)
            sp.add(cyl((x, y, -0.48), (x, y, -0.481), 0.032, 0.032, 10), GLOWR)
    out.append(sp)
    return out

# ---------------------------------------------------------------------------------------------- backs
def new_backs():
    out = []
    sp = make_back("back_wings", "Stabiliser Wings", dict(mass=1.8, power=-6, jump=0.5, armor=20), "Big fins. Better glide after jumps.")
    sp.add(box((0.6, 0.5, 0.2), (0, 0.1, 0.1), 0.04, 1), SECONDARY)
    for sx in (-1, 1):
        plated(sp, box((0.9, 0.04, 0.55), (sx * 0.85, 0.38, 0.3), 0.01, 1), PRIMARY, min_area=0.05, rivets=False)
        sp.add(box((0.9, 0.03, 0.06), (sx * 0.85, 0.40, 0.06), 0.005, 1), ACCENT)
        sp.add(cyl((sx * 0.25, 0.1, 0.2), (sx * 0.25, -0.2, 0.34), 0.08, 0.10, 16), DARK)
        sp.add(cyl((sx * 0.25, -0.2, 0.34), (sx * 0.25, -0.21, 0.345), 0.07, 0.07, 16), GLOWH)
    out.append(sp)
    sp = make_back("back_artillery", "Twin Mortars", dict(mass=4.4, power=-12, damage=55, rate=0.7, heat=16, range=320), "Back-mounted artillery tubes.")
    sp.meta = {"muzzleL": [-0.3, 0.9, -0.2], "muzzleR": [0.3, 0.9, -0.2], "fire": "mortar"}
    sp.add(box((0.8, 0.4, 0.3), (0, -0.1, 0.15), 0.04, 1), SECONDARY)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.28, -0.1, 0.25), (sx * 0.28, 0.95, 0.05), 0.15, 0.13, 22), PRIMARY)
        sp.add(cyl((sx * 0.28, 0.95, 0.05), (sx * 0.28, 0.99, 0.045), 0.17, 0.17, 22), IRON)
        sp.add(cyl((sx * 0.28, 0.99, 0.045), (sx * 0.28, 0.992, 0.045), 0.11, 0.11, 18), BLACK)
        ring(sp, 0.0, 0.17, IRON, t=0.015) if False else None
    out.append(sp)
    sp = make_back("back_cargo", "Cargo Rack", dict(mass=2.2, power=0, capacity=18, armor=40), "Boxes of kit. Adds leg capacity.")
    for i, (w, h, d, x, y) in enumerate([(0.5, 0.4, 0.4, -0.2, 0.0), (0.45, 0.5, 0.4, 0.25, 0.1), (0.8, 0.28, 0.4, 0.0, 0.52)]):
        plated(sp, box((w, h, d), (x, y, 0.25), 0.04, 1), PRIMARY if i != 1 else SECONDARY, min_area=0.05)
    sp.add(box((0.9, 0.04, 0.04), (0, 0.32, 0.46), 0.005, 1), ACCENT)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.42, -0.3, 0.1), (sx * 0.42, 0.7, 0.1), 0.02, 0.02, 8), IRON)
    out.append(sp)
    return out

# ---------------------------------------------------------------------------------------------- accessories
def new_accs():
    out = []
    sp = make_acc("acc_dish", "Comms Dish", dict(mass=0.5, sensor=0.2, power=-3), "Parabolic dish. Squad radio range.")
    sp.add(cyl((0, 0, 0), (0, 0.25, 0), 0.04, 0.04, 10), IRON)
    sp.add(prims.lathe([(0, 0), (0.3, 0.1), (0.34, 0.15), (0.31, 0.16), (0, 0.05)], 28).rotate("x", -70).translate(0, 0.38, 0), SECONDARY)
    sp.add(cyl((0, 0.38, 0), (0, 0.36, -0.22), 0.012, 0.012, 8), IRON)
    sp.add(sph(0.028, (0, 0.36, -0.23), 8), GLOWR)
    out.append(sp)
    sp = make_acc("acc_shieldgen", "Shield Emitter", dict(mass=0.8, power=-8, shield=40), "Small deflector emitter.")
    sp.add(cyl((0, 0, 0), (0, 0.12, 0), 0.14, 0.12, 20), DARK)
    sp.add(prims.torus(0.12, 0.025, 24, 8).translate(0, 0.16, 0), GLOWC)
    sp.add(sph(0.08, (0, 0.2, 0), 14), GLOWC)
    out.append(sp)
    sp = make_acc("acc_gunpod", "Mini Turret", dict(mass=1.0, power=-4, damage=4, rate=10.0, heat=1, range=60), "Tiny auto-turret.")
    sp.meta = {"muzzle": [0, 0.3, -0.4], "fire": "gun"}
    sp.add(cyl((0, 0, 0), (0, 0.1, 0), 0.12, 0.10, 16), DARK)
    sp.add(box((0.2, 0.16, 0.22), (0, 0.22, 0), 0.03, 1), PRIMARY)
    for dx in (-0.04, 0.04):
        sp.add(cyl((dx, 0.25, -0.1), (dx, 0.25, -0.42), 0.017, 0.015, 8), DARK)
    out.append(sp)
    return out

def extras():
    return new_weapons() + new_torsos() + [make_strider(), make_hover()] + new_arms() + new_heads() + new_shoulders() + new_backs() + new_accs()

if __name__ == "__main__":
    from PIL import Image, ImageDraw
    ex = extras()
    for sp in ex:
        print(sp.id, sp.tris())
        preview_mesh(sp.mesh(ao=False), f"pv_{sp.id}.png", size=300, views=("iso",))
    cols = 6; rows = (len(ex) + cols - 1) // cols
    G = Image.new("RGB", (cols * 300, rows * 300), (228, 232, 238)); d = ImageDraw.Draw(G)
    for i, sp in enumerate(ex):
        G.paste(Image.open(f"pv_{sp.id}.png").crop((0, 0, 300, 300)), ((i % cols) * 300, (i // cols) * 300)); d.text(((i % cols) * 300 + 6, (i // cols) * 300 + 16), sp.id, fill=(20, 20, 20))
    G.save("/home/claude/mechvr/out/screens/new_parts_sheet.png"); print(G.size)
