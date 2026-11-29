from mech_lib import *
from parts_limbs import joint, piston

# Weapons: origin at the mount (grip point on the wrist ring), barrel points -Z.
def make_weapon(pid, name, stats, desc):
    sp = PartSpec(pid, name, "weapon", stats=stats, desc=desc)
    sp.meta = {"muzzle": [0, 0, -1.0], "fire": "gun"}
    return sp

def barrel(sp, z0, z1, r, y=0.0, x=0.0, brake=True):
    sp.add(cyl((x, y, z0), (x, y, z1), r, r, 20), DARK)
    sp.add(cyl((x, y, z1), (x, y, z1 - 0.05), r * 1.35, r * 1.35, 20), IRON)
    sp.add(cyl((x, y, z1 - 0.05), (x, y, z1 - 0.052), r * 0.75, r * 0.75, 16), BLACK)

def weapons():
    out = []
    sp = make_weapon("wpn_autocannon", "Autocannon", dict(mass=3.0, damage=14, rate=8.0, heat=3, power=-12, range=120), "Rapid-fire kinetic cannon.")
    sp.meta = {"muzzle": [0, 0.02, -1.55], "fire": "gun"}
    sp.add(box((0.34, 0.34, 0.80), (0, 0, -0.35), 0.05, 2), PRIMARY)
    sp.add(box((0.26, 0.10, 0.60), (0, 0.22, -0.35), 0.03, 2), SECONDARY)
    for dx in (-0.07, 0.07):
        barrel(sp, -0.7, -1.5, 0.045, 0.02, dx)
    sp.add(cyl((0, 0.02, -0.80), (0, 0.02, -1.20), 0.13, 0.13, 18), IRON)
    sp.add(box((0.16, 0.34, 0.28), (0, -0.22, -0.20), 0.03, 2), DARK)
    sp.add(stripe((0, 0.0, -0.76), (0.3, 0.04, 0.02), 3), ACCENT)
    sp.add(vents((0.176, 0.02, -0.40), 3, (0.02, 0.03, 0.4), 0.07, axis="x"), BLACK) if False else None
    out.append(sp)

    sp = make_weapon("wpn_railgun", "Railgun", dict(mass=4.5, damage=140, rate=0.5, heat=45, power=-60, range=400), "Slow, enormous damage at long range.")
    sp.meta = {"muzzle": [0, 0.0, -2.2], "fire": "rail"}
    sp.add(box((0.32, 0.30, 0.9), (0, 0, -0.35), 0.05, 2), SECONDARY)
    for sx in (-1, 1):
        sp.add(box((0.07, 0.10, 1.9), (sx * 0.10, 0.0, -1.25), 0.02, 1), IRON)
        sp.add(box((0.04, 0.06, 1.9), (sx * 0.13, 0.0, -1.25), 0.01, 1), GLOWC)
    for z in np.linspace(-0.9, -2.0, 5):
        sp.add(box((0.34, 0.20, 0.05), (0, 0, z), 0.01, 1), PRIMARY)
    sp.add(box((0.20, 0.20, 0.30), (0, 0.14, -0.25), 0.03, 2), DARK)
    sp.add(cyl((0, 0.18, -0.15), (0, 0.18, -0.48), 0.07, 0.07, 18), GLOWH)
    out.append(sp)

    sp = make_weapon("wpn_missile", "Missile Rack", dict(mass=3.5, damage=45, rate=1.2, heat=10, power=-8, range=250), "Six-tube guided missile pod.")
    sp.meta = {"muzzle": [0, 0.1, -1.0], "fire": "missile"}
    sp.add(box((0.62, 0.42, 0.95), (0, 0.1, -0.35), 0.05, 2), PRIMARY)
    for i in range(3):
        for j in range(2):
            x = (i - 1) * 0.19; y = 0.02 + j * 0.2
            sp.add(cyl((x, y, -0.80), (x, y, -0.86), 0.075, 0.075, 18), DARK)
            sp.add(cyl((x, y, -0.86), (x, y, -0.865), 0.055, 0.055, 14), GLOWR)
    sp.add(box((0.5, 0.06, 0.7), (0, 0.33, -0.35), 0.01, 1), SECONDARY)
    sp.add(box((0.2, 0.2, 0.2), (0, -0.15, -0.1), 0.03, 2), DARK)
    out.append(sp)

    sp = make_weapon("wpn_flamer", "Flamethrower", dict(mass=2.4, damage=9, rate=14.0, heat=-4, power=-5, range=35), "Short range, melts armour fast.")
    sp.meta = {"muzzle": [0, 0.02, -1.15], "fire": "flame"}
    sp.add(box((0.30, 0.30, 0.6), (0, 0, -0.25), 0.05, 2), SECONDARY)
    sp.add(cyl((0, 0.0, -0.55), (0, 0.0, -1.1), 0.08, 0.05, 18), IRON)
    sp.add(cyl((0, 0.0, -1.1), (0, 0.0, -1.16), 0.07, 0.07, 18), DARK)
    sp.add(sph(0.03, (0, 0.0, -1.16), 10), GLOWH)
    sp.add(cyl((0.0, 0.26, -0.1), (0.0, 0.26, -0.5), 0.12, 0.12, 20), PRIMARY)
    sp.add(cyl((0.0, 0.26, -0.5), (0.0, 0.26, -0.52), 0.06, 0.06, 12), GLOWH)
    sp.add(cyl((0.0, 0.16, -0.5), (0.0, 0.0, -0.9), 0.02, 0.02, 8), DARK)
    out.append(sp)

    sp = make_weapon("wpn_blade", "Power Blade", dict(mass=2.8, damage=70, rate=1.4, heat=6, power=-20, range=6), "Close combat plasma blade.")
    sp.meta = {"muzzle": [0, 0, -1.9], "fire": "melee"}
    sp.add(box((0.22, 0.26, 0.5), (0, 0, -0.25), 0.04, 2), SECONDARY)
    sp.add(box((0.30, 0.06, 0.10), (0, 0, -0.52), 0.02, 1), IRON)
    sp.add(side_ext([(-0.55, -0.03), (-1.80, -0.02), (-1.95, 0.0), (-1.80, 0.03), (-0.55, 0.06)], -0.05, 0.05, 0.01), GLOWC)
    sp.add(side_ext([(-0.55, -0.045), (-1.60, -0.03), (-1.60, 0.06), (-0.55, 0.08)], -0.065, 0.065, 0.01), DARK)
    out.append(sp)

    sp = make_weapon("wpn_shield", "Tower Shield", dict(mass=6.0, damage=0, rate=0, heat=0, power=0, armor=260, range=0), "Hold it up to soak fire.")
    sp.meta = {"muzzle": [0, 0, -1.0], "fire": "none"}
    sp.add(side_ext([(-0.15, -0.9), (-0.30, -0.7), (-0.30, 0.8), (-0.15, 1.1), (0.0, 0.8), (0.0, -0.7)], -0.55, 0.55, 0.04, 2), PRIMARY)
    sp.add(side_ext([(-0.31, -0.55), (-0.33, 0.0), (-0.31, 0.6), (-0.30, 0.6), (-0.30, -0.55)], -0.34, 0.34, 0.015), SECONDARY)
    sp.add(stripe((0, 0.2, -0.335), (0.55, 0.10, 0.02), 5), ACCENT)
    sp.add(box((0.22, 0.12, 0.12), (0, 0, -0.06), 0.03, 2), DARK)
    out.append(sp)
    return out

# Shoulders: origin at shoulder socket, centred on x = 0 (mirrored by game for the left side)
def make_sh(pid, name, stats, desc):
    sp = PartSpec(pid, name, "shoulder", stats=stats, desc=desc)
    sp.meta = {"mountsWeapon": False}
    return sp

def shoulders():
    out = []
    sp = make_sh("sh_plate", "Pauldron", dict(mass=1.5, armor=90, power=0), "Layered armour plate.")
    sp.add(side_ext([(-0.45, 0.0), (-0.40, 0.22), (-0.15, 0.34), (0.35, 0.30), (0.45, 0.10), (0.40, 0.0)], -0.30, 0.30, 0.05, 2), PRIMARY)
    sp.add(side_ext([(-0.35, 0.28), (-0.10, 0.40), (0.25, 0.36), (0.30, 0.30), (-0.30, 0.30)], -0.22, 0.22, 0.03, 2), SECONDARY)
    sp.add(stripe((0, 0.22, -0.43), (0.4, 0.05, 0.02), 4), ACCENT)
    out.append(sp)
    sp = make_sh("sh_spike", "Spiked Guard", dict(mass=1.9, armor=110, power=0), "Armour with ram spikes.")
    sp.add(side_ext([(-0.40, 0.0), (-0.36, 0.30), (0.0, 0.40), (0.38, 0.30), (0.40, 0.0)], -0.32, 0.32, 0.05, 2), PRIMARY)
    for x in (-0.18, 0, 0.18):
        sp.add(cyl((x, 0.36, -0.1), (x, 0.80, -0.20), 0.07, 0.008, 12), IRON)
        sp.add(cyl((x, 0.36, -0.1), (x, 0.40, -0.1), 0.085, 0.085, 14), DARK)
    out.append(sp)
    sp = make_sh("sh_pod", "Missile Pod", dict(mass=2.6, armor=40, power=-6, damage=30, rate=1.0, heat=8, range=220), "Shoulder-mounted missile launcher.")
    sp.meta = {"mountsWeapon": True, "muzzle": [0, 0.52, -0.7], "fire": "missile"}
    sp.add(box((0.5, 0.2, 0.7), (0, 0.10, 0), 0.04, 2), SECONDARY)
    sp.add(box((0.46, 0.34, 0.8), (0, 0.38, -0.05), 0.05, 2), PRIMARY)
    for i in range(2):
        for j in range(2):
            x = -0.11 + i * 0.22; y = 0.30 + j * 0.16
            sp.add(cyl((x, y, -0.45), (x, y, -0.50), 0.065, 0.065, 16), DARK)
            sp.add(cyl((x, y, -0.50), (x, y, -0.505), 0.045, 0.045, 12), GLOWR)
    out.append(sp)
    sp = make_sh("sh_shield", "Reactive Shield", dict(mass=2.2, armor=70, power=-14, shield=120), "Projects an energy shield. Needs power.")
    sp.add(box((0.3, 0.14, 0.4), (0, 0.07, 0), 0.03, 2), SECONDARY)
    sp.add(cyl((0, 0.14, 0), (0, 0.46, 0), 0.07, 0.05, 14), IRON)
    sp.add(prims.torus(0.22, 0.025, 24, 8).translate(0, 0.52, 0), GLOWC)
    sp.add(sph(0.08, (0, 0.52, 0), 12), GLOWC)
    out.append(sp)
    return out

# Backs: origin at the back socket, rear is +Z
def make_back(pid, name, stats, desc):
    sp = PartSpec(pid, name, "back", stats=stats, desc=desc)
    return sp

def backs():
    out = []
    sp = make_back("back_thrust", "Jump Jets", dict(mass=2.5, power=-15, jump=1, heat=6), "Boost jets. Lets you hop.")
    sp.meta = {"flame": [[-0.35, -0.25, 0.4], [0.35, -0.25, 0.4]]}
    sp.add(box((0.9, 0.9, 0.22), (0, 0, 0.11), 0.05, 2), SECONDARY)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.30, 0.25, 0.15), (sx * 0.30, -0.35, 0.40), 0.20, 0.26, 22), PRIMARY)
        sp.add(cyl((sx * 0.30, -0.35, 0.40), (sx * 0.30, -0.42, 0.44), 0.27, 0.22, 22), DARK)
        sp.add(cyl((sx * 0.30, -0.42, 0.44), (sx * 0.30, -0.43, 0.445), 0.16, 0.16, 18), GLOWH)
    out.append(sp)
    sp = make_back("back_battery", "Reactor Cell", dict(mass=3.5, power=180, heat=-10), "Extra power capacity.")
    sp.meta = {}
    sp.add(box((0.8, 1.0, 0.45), (0, 0.1, 0.22), 0.06, 2), PRIMARY)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.18, -0.2, 0.28), (sx * 0.18, 0.55, 0.28), 0.12, 0.12, 20), DARK)
        sp.add(cyl((sx * 0.18, -0.15, 0.28), (sx * 0.18, 0.50, 0.28), 0.085, 0.085, 18), GLOWC)
    sp.add(box((0.7, 0.05, 0.1), (0, 0.55, 0.48), 0.01, 1), ACCENT)
    out.append(sp)
    sp = make_back("back_radiator", "Heat Sink", dict(mass=1.8, power=-4, heatCap=140), "Large fins. More heat headroom.")
    sp.add(box((0.9, 0.9, 0.12), (0, 0.1, 0.06), 0.03, 2), SECONDARY)
    for i in range(7):
        sp.add(box((0.86, 0.9, 0.025), (0, 0.1, 0.16 + i * 0.065), 0.004, 1), IRON if i % 2 else DARK)
    sp.add(box((0.9, 0.06, 0.55), (0, 0.58, 0.28), 0.01, 1), PRIMARY)
    out.append(sp)
    sp = make_back("back_rockets", "Rocket Rack", dict(mass=3.2, power=-6, damage=40, rate=0.9, heat=12, range=260), "Over-shoulder rocket launcher.")
    sp.meta = {"muzzleL": [-0.28, 0.55, -0.6], "muzzleR": [0.28, 0.55, -0.6], "fire": "missile"}
    sp.add(box((0.8, 0.5, 0.2), (0, 0.0, 0.1), 0.04, 2), SECONDARY)
    for sx in (-1, 1):
        sp.add(cyl((sx * 0.28, 0.40, 0.30), (sx * 0.28, 0.55, -0.50), 0.14, 0.14, 20), PRIMARY)
        sp.add(cyl((sx * 0.28, 0.55, -0.50), (sx * 0.28, 0.555, -0.51), 0.11, 0.11, 16), GLOWR)
        sp.add(cyl((sx * 0.28, 0.28, 0.20), (sx * 0.28, 0.40, 0.30), 0.08, 0.10, 14), DARK)
    out.append(sp)
    return out

if __name__ == "__main__":
    for sp in weapons() + shoulders() + backs():
        print(sp.id, sp.tris())
        preview_mesh(sp.mesh(ao=False), f"pv_{sp.id}.png", size=360, views=("iso", "right"))


# ------------------------------------------------------------------------------------------ accessories
# Origin at the hardpoint, +Y up, -Z forward. Small bolt-ons for the torso hardpoints.
def make_acc(pid, name, stats, desc):
    return PartSpec(pid, name, "accessory", stats=stats, desc=desc)

def accessories():
    out = []
    sp = make_acc("acc_antenna", "Antenna Mast", dict(mass=0.1, sensor=0.15, power=-1), "Longer sensor range.")
    sp.add(cyl((0, 0, 0), (0, 0.10, 0), 0.07, 0.07, 14), DARK)
    sp.add(cyl((0, 0.10, 0), (0, 1.1, 0), 0.016, 0.008, 8), IRON)
    sp.add(cyl((0, 0.55, 0), (0.18, 0.62, 0), 0.008, 0.008, 6), IRON)
    sp.add(sph(0.03, (0, 1.1, 0), 8), GLOWR)
    out.append(sp)
    sp = make_acc("acc_searchlight", "Searchlight", dict(mass=0.2, power=-3), "Bright floodlight.")
    sp.add(cyl((0, 0, 0), (0, 0.12, 0), 0.07, 0.07, 14), DARK)
    sp.add(cyl((0, 0.12, 0), (0, 0.18, 0), 0.04, 0.04, 10), IRON)
    sp.add(cyl((0, 0.26, 0.02), (0, 0.26, -0.20), 0.12, 0.15, 22), PRIMARY)
    sp.add(cyl((0, 0.26, -0.20), (0, 0.26, -0.205), 0.12, 0.12, 20), GLOWH)
    out.append(sp)
    sp = make_acc("acc_lightbar", "Light Bar", dict(mass=0.2, power=-2), "Row of warning lights.")
    sp.add(box((0.7, 0.06, 0.12), (0, 0.03, 0), 0.015, 1), DARK)
    for i, x in enumerate(np.linspace(-0.28, 0.28, 5)):
        sp.add(box((0.09, 0.05, 0.09), (x, 0.08, 0), 0.01, 1), GLOWH if i % 2 else GLOWR)
    out.append(sp)
    sp = make_acc("acc_smoke", "Smoke Launcher", dict(mass=0.5, power=-1, armor=0), "Decoy canisters.")
    sp.add(box((0.34, 0.18, 0.26), (0, 0.09, 0), 0.02, 1), SECONDARY)
    for i in range(4):
        x = -0.12 + i * 0.08
        sp.add(cyl((x, 0.16, 0.0), (x, 0.30, -0.12), 0.034, 0.034, 10), DARK)
        sp.add(cyl((x, 0.30, -0.12), (x, 0.305, -0.124), 0.025, 0.025, 8), BLACK)
    out.append(sp)
    sp = make_acc("acc_plate", "Armor Slab", dict(mass=1.2, armor=60), "Bolt-on armour plate.")
    plated(sp, side_ext([(-0.30, 0.0), (-0.38, 0.30), (-0.20, 0.62), (0.28, 0.62), (0.34, 0.28), (0.28, 0.0)], -0.22, 0.22, 0.035, 1), PRIMARY, min_area=0.04)
    sp.add(stripe((0, 0.40, -0.39), (0.30, 0.05, 0.02), 3), ACCENT)
    out.append(sp)
    sp = make_acc("acc_sensor", "Sensor Pod", dict(mass=0.4, sensor=0.35, power=-4), "Short range scanner ball.")
    sp.add(cyl((0, 0, 0), (0, 0.10, 0), 0.10, 0.08, 16), DARK)
    sp.add(sph(0.14, (0, 0.24, 0), 18), SECONDARY)
    sp.add(cyl((0, 0.24, -0.10), (0, 0.24, -0.16), 0.07, 0.07, 16), GLOWC)
    out.append(sp)
    sp = make_acc("acc_ammo", "Ammo Drum", dict(mass=0.8, power=0, rate=0.0), "Looks the part.")
    sp.add(cyl((0, 0.0, 0), (0, 0.34, 0), 0.20, 0.20, 24), PRIMARY)
    sp.add(cyl((0, 0.34, 0), (0, 0.38, 0), 0.16, 0.16, 20), IRON)
    sp.add(bolts([(0.20 * math.cos(a), 0.17, 0.20 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False)], (0, 1, 0), 0.02, 0.02), IRON) if False else None
    for y in (0.08, 0.26):
        sp.add(prims.torus(0.20, 0.014, 24, 6).translate(0, y, 0), IRON)
    out.append(sp)
    sp = make_acc("acc_banner", "Banner Pole", dict(mass=0.2), "Show your colours.")
    sp.add(cyl((0, 0, 0), (0, 1.3, 0), 0.02, 0.015, 8), IRON)
    sp.add(box((0.46, 0.30, 0.012), (0.25, 1.1, 0), 0.004, 1), PRIMARY)
    sp.add(box((0.46, 0.07, 0.014), (0.25, 1.1, 0), 0.002, 1), ACCENT)
    sp.add(sph(0.03, (0, 1.32, 0), 8), IRON)
    out.append(sp)
    return out
