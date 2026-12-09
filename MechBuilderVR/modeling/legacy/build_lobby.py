"""Hangar lobby: shell, computer terminal, roster board frame, props. Metres, glTF space (front = -Z). Hangar x in [-14,14], z in [-20,20], height 11."""
import sys, os
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *
from production3d import detail

OUT = "/home/claude/mechvr/out/lobby"
os.makedirs(OUT, exist_ok=True)
WALL  = M("wall",     (0.30, 0.32, 0.35), 0.5, 0.65)
WALL2 = M("wall_light", (0.52, 0.54, 0.57), 0.4, 0.7)
FLOOR = M("floor",    (0.16, 0.17, 0.19), 0.6, 0.55)
FLOORL= M("floor_line", (0.98, 0.80, 0.10), 0.0, 0.6)
LIGHT = M("lamp",     (1.0, 0.95, 0.85), 0.0, 0.3, emis=(1.0, 0.93, 0.80))
SCR   = M("screen",   (0.10, 0.60, 0.80), 0.0, 0.2, emis=(0.08, 0.50, 0.70))
SCRBG = M("screen_dark", (0.02, 0.05, 0.07), 0.0, 0.2)
ORG   = M("hangar_orange", (0.97, 0.44, 0.06), 0.15, 0.5)

def spec(n): return PartSpec(n, n, "lobby")

def shell():
    s = spec("lobby_hangar")
    X, Z, H = 14.0, 20.0, 11.0
    # floor with inset panels and hazard markings
    fl = box((2 * X, 0.4, 2 * Z), (0, -0.2, 0), 0.02, 1)
    s.add(fl, FLOOR)
    for x in np.arange(-12, 13, 4):
        s.add(box((0.12, 0.02, 2 * Z - 1), (x, 0.005, 0), 0.002, 1), DARK)
    for z in np.arange(-18, 19, 4):
        s.add(box((2 * X - 1, 0.02, 0.12), (0, 0.006, z), 0.002, 1), DARK)
    s.add(box((6, 0.02, 0.3), (0, 0.012, -8), 0.002, 1), FLOORL)
    # central garage pad (octagonal raised platform + ring lights)
    s.add(cyl((0, 0, -8), (0, 0.25, -8), 6.5, 6.5, 8), DARK)
    s.add(cyl((0, 0.25, -8), (0, 0.28, -8), 6.2, 6.2, 8), IRON)
    s.add(prims.torus(5.6, 0.10, 48, 6).translate(0, 0.31, -8), GLOWH)
    s.add(prims.torus(3.2, 0.06, 40, 6).translate(0, 0.30, -8), GLOWC)
    # walls: ribbed panels
    for sx in (-1, 1):
        s.add(box((0.5, H, 2 * Z), (sx * (X + 0.25), H / 2, 0), 0.03, 1), WALL)
        for z in np.arange(-18, 19, 3):
            s.add(box((0.5, H, 0.35), (sx * (X - 0.25), H / 2, z), 0.02, 1), WALL2)
            s.add(box((0.12, 3.0, 0.22), (sx * (X - 0.55), 1.8, z + 1.5), 0.01, 1), DARK)
        # window band
        s.add(box((0.2, 1.6, 2 * Z - 4), (sx * (X - 0.22), 7.2, 0), 0.01, 1), SCRBG)
        s.add(box((0.14, 0.12, 2 * Z - 4), (sx * (X - 0.3), 6.4, 0), 0.01, 1), ORG)
        s.add(box((0.14, 0.12, 2 * Z - 4), (sx * (X - 0.3), 8.0, 0), 0.01, 1), ORG)
    # back wall (+Z) with bay doors; front (-Z) is the big open doorway
    s.add(box((2 * X, H, 0.5), (0, H / 2, Z + 0.25), 0.03, 1), WALL)
    for x in np.arange(-12, 13, 4):
        s.add(box((0.4, H, 0.2), (x, H / 2, Z - 0.1), 0.02, 1), WALL2)
    for x in (-9, 0, 9):
        s.add(box((6.4, 5.5, 0.3), (x, 2.75, Z - 0.2), 0.03, 1), DARK)
        s.add(box((6.0, 0.15, 0.32), (x, 5.0, Z - 0.22), 0.01, 1), ORG)
        for k in range(5):
            s.add(box((5.8, 0.06, 0.33), (x, 0.8 + k * 0.85, Z - 0.22), 0.005, 1), IRON)
    # front: doorway frame (opening 16 x 8)
    for sx in (-1, 1):
        s.add(box((6.0, H, 0.6), (sx * 11, H / 2, -Z - 0.3), 0.03, 1), WALL)
    s.add(box((2 * X, H - 8.0, 0.6), (0, 8.0 + (H - 8.0) / 2, -Z - 0.3), 0.03, 1), WALL)
    s.add(box((16.4, 0.4, 0.8), (0, 8.2, -Z - 0.3), 0.02, 1), ORG)
    for sx in (-1, 1):
        s.add(box((0.4, 8.0, 0.8), (sx * 8.2, 4.0, -Z - 0.3), 0.02, 1), ORG)
    # ceiling + trusses + light panels
    s.add(box((2 * X, 0.4, 2 * Z), (0, H + 0.2, 0), 0.02, 1), WALL)
    for z in np.arange(-16, 17, 8):
        s.add(box((2 * X, 0.6, 0.5), (0, H - 0.3, z), 0.02, 1), DARK)
        for x in np.linspace(-X + 1, X - 1, 8):
            s.add(obox((x, H - 0.55, z), (x + 1.7, H - 0.05, z), 0.18, 0.18, 0.02, 1), IRON)
        for x in (-8, 0, 8):
            s.add(box((3.0, 0.06, 0.8), (x, H - 0.62, z), 0.01, 1), LIGHT)
    # overhead crane rail + gantry over the pad
    for sx in (-1, 1):
        s.add(box((0.5, 0.6, 2 * Z - 2), (sx * 9, H - 1.4, 0), 0.02, 1), ORG)
    s.add(box((18, 0.7, 0.8), (0, H - 1.5, -8), 0.02, 1), ORG)
    s.add(box((1.2, 1.2, 1.2), (0, H - 2.4, -8), 0.03, 1), DARK)
    s.add(cyl((0, H - 3.0, -8), (0, H - 6.0, -8), 0.03, 0.03, 8), IRON)
    s.add(box((0.5, 0.5, 0.5), (0, H - 6.2, -8), 0.03, 1), IRON)
    # wall lockers and crates
    for i in range(5):
        s.add(box((1.0, 2.2, 0.7), (-X + 1.4 + i * 1.1, 1.1, Z - 1.0), 0.03, 1), WALL2)
        s.add(box((0.06, 0.8, 0.02), (-X + 1.4 + i * 1.1 + 0.3, 1.5, Z - 1.37), 0.004, 1), GLOWC)
    for (x, z, w, h, d) in [(11, 16, 2, 1.6, 2), (11, 13.6, 1.4, 1.0, 1.4), (-11, -17, 2.2, 1.5, 2.2), (9, -17, 1.6, 1.0, 1.6)]:
        s.add(box((w, h, d), (x, h / 2, z), 0.04, 1), ORG)
        s.add(box((w + 0.04, 0.08, d + 0.04), (x, h * 0.5, z), 0.01, 1), DARK)
    return s

def terminal():
    """Computer desk. Origin on the floor at the centre of the desk; the screen faces -Z; the player stands at -Z."""
    s = spec("lobby_terminal")
    plated(s, box((1.7, 0.08, 0.8), (0, 0.76, 0), 0.02, 1), SECONDARY, min_area=0.1, groove=0.006, depth=0.004, rivets=False)
    for sx in (-1, 1):
        s.add(box((0.08, 0.75, 0.7), (sx * 0.78, 0.375, 0), 0.015, 1), DARK)
    s.add(box((1.6, 0.5, 0.05), (0, 0.45, 0.33), 0.01, 1), DARK)
    # monitor on an arm, tilted back a little
    s.add(cyl((0, 0.80, 0.18), (0, 1.10, 0.20), 0.035, 0.03, 14), IRON)
    s.add(box((1.24, 0.74, 0.07), (0, 1.30, 0.14), 0.025, 2), DARK)
    s.add(box((1.16, 0.66, 0.012), (0, 1.30, 0.099), 0.004, 1), SCR)
    for i in range(7):
        s.add(box((0.88 - 0.1 * (i % 3), 0.010, 0.004), (-0.1 + 0.05 * (i % 3) - 0.05, 1.54 - i * 0.075, 0.092), 0.001, 1), GLOWC)
    for sx in (-1, 1):
        s.add(box((0.45, 0.50, 0.07), (sx * 0.84, 1.24, 0.08), 0.02, 2), DARK)
        s.add(box((0.39, 0.44, 0.012), (sx * 0.84, 1.24, 0.04), 0.004, 1), SCR)
    # keyboard + mouse + status lamp
    s.add(box((0.5, 0.025, 0.17), (0, 0.81, -0.22), 0.008, 1), BLACK)
    for r in range(3):
        s.add(box((0.46, 0.004, 0.03), (0, 0.826, -0.28 + r * 0.05), 0.001, 1), IRON)
    s.add(box((0.07, 0.025, 0.11), (0.42, 0.81, -0.2), 0.012, 1), BLACK)
    s.add(sph(0.02, (-0.72, 0.84, -0.2), 8), GLOWH)
    # stool
    s.add(cyl((0, 0.0, -0.95), (0, 0.5, -0.95), 0.05, 0.05, 12), IRON)
    s.add(cyl((0, 0.5, -0.95), (0, 0.56, -0.95), 0.22, 0.22, 20), SECONDARY)
    for a in range(4):
        r = math.radians(a * 90 + 45)
        s.add(obox((0, 0.04, -0.95), (0.22 * math.cos(r), 0.01, -0.95 + 0.22 * math.sin(r)), 0.04, 0.02, 0.005, 1), IRON)
    return s

def board():
    """Wall display frame (roster board). Origin at the centre of the screen, faces -Z, 3.2 x 1.8 m."""
    s = spec("lobby_board")
    s.add(box((3.4, 2.0, 0.12), (0, 0, 0.06), 0.03, 2), DARK)
    s.add(box((3.2, 1.8, 0.01), (0, 0, -0.005), 0.004, 1), SCRBG)
    for sx in (-1, 1):
        s.add(box((0.08, 2.1, 0.16), (sx * 1.74, 0, 0.06), 0.02, 1), ORG)
    s.add(box((3.4, 0.08, 0.16), (0, 1.04, 0.06), 0.02, 1), ORG)
    s.add(box((3.4, 0.08, 0.16), (0, -1.04, 0.06), 0.02, 1), ORG)
    return s

def ship(sp):
    m = sp.mesh(ao=True)
    sc = Scene(sp.id); sc.add(m, sp.id); sc.export(f"{OUT}/{sp.id}.glb")
    print(sp.id, sp.tris())
    return sp

if __name__ == "__main__":
    import mech_lib
    for sp in (shell(), terminal(), board()):
        ship(sp)
    t = terminal(); preview_mesh(t.mesh(ao=False), "pv_terminal.png", size=480, views=("iso_back", "right"))
    h = shell(); preview_mesh(h.mesh(ao=False), "pv_hangar.png", size=700, views=("iso", "iso_back"))
