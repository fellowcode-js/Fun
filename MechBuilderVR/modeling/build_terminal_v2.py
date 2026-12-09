"""Hangar ops terminal v2 -> assets/lobby/lobby_terminal.glb

Origin on the floor under the main screen; the player stands on the +Z side. The terminal panel
(LobbyLayout.TERMINAL_*) floats at y 1.30, z -0.064, 1.16 x 0.66 m, so the main bezel frames that
rectangle from just behind it. SDK space, metres.

    python3 modeling/build_terminal_v2.py
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from hskit import Kit, R_euler  # noqa: E402
from build_cockpit_v2 import MATS, screen  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "lobby", "lobby_terminal.glb")
SCREEN_Y, SCREEN_Z, W, H = 1.30, -0.064, 1.16, 0.66


def build():
    k = Kit(MATS)
    # ---- plinth with hazard edge ----------------------------------------------------------------
    k.box((0, 0.04, 0.12), (1.9, 0.08, 1.15), "gunmetal", 0.012)
    for i in range(20):
        x = -0.9 + i * 0.095
        k.box((x, 0.083, 0.685), (0.095, 0.006, 0.04), "hazard_yellow" if i % 2 == 0 else "hazard_black", 0.0)
    k.box((0, 0.086, 0.70), (1.86, 0.006, 0.01), "glow_hot", 0.0, occlude=False)

    # ---- console body: slanted desk toward the player --------------------------------------------
    k.box((0, 0.48, 0.02), (1.3, 0.8, 0.42), "paint_secondary", 0.02)
    desk = R_euler(rx=18)  # top tilts up toward the player
    k.box((0, 0.93, 0.20), (1.36, 0.07, 0.56), "paint_secondary", 0.018, desk)
    k.box((0, 0.968, 0.20), (1.22, 0.006, 0.46), "deskmat", 0.002, desk)
    # holo keypad + trackball + switches
    for i in range(4):
        for j in range(10):
            x = -0.36 + j * 0.08
            c = np.array([0, 0.93, 0.20]) + desk @ np.array([x, 0.041, -0.16 + i * 0.065])
            k.box(c, (0.06, 0.012, 0.05), "rubber", 0.004, desk)
            if (i + j) % 3 == 0:
                k.box(c + desk @ np.array([0, 0.007, 0]), (0.03, 0.002, 0.012), "glow_cyan", 0.0, desk, False)
    for sx in (-1, 1):
        c = np.array([0, 0.93, 0.20]) + desk @ np.array([sx * 0.5, 0.045, 0.1])
        k.cyl(c, 0.045, 0.03, "gunmetal", seg=20, R=desk)
        k.cyl(c + desk @ np.array([0, 0.02, 0]), 0.03, 0.02, "glow_hot" if sx < 0 else "screen_ui", seg=20, R=desk)
    k.box((0, 0.88, 0.50), (1.38, 0.04, 0.05), "paint_primary", 0.01)          # front lip
    k.box((0, 0.855, 0.528), (1.2, 0.008, 0.006), "glow_cyan", 0.0, occlude=False)
    # kick panel with vents
    for i in range(6):
        k.box((0, 0.22 + i * 0.07, 0.235), (1.0, 0.025, 0.01), "rubber", 0.003)
    for sx in (-1, 1):
        k.box((sx * 0.6, 0.48, 0.23), (0.08, 0.78, 0.02), "paint_primary", 0.008)

    # ---- main screen bezel around the panel rectangle --------------------------------------------
    cz = SCREEN_Z - 0.05
    fw, fh = W + 0.14, H + 0.14
    k.box((0, SCREEN_Y + fh / 2 - 0.035, cz), (fw, 0.07, 0.08), "gunmetal", 0.012)
    k.box((0, SCREEN_Y - fh / 2 + 0.035, cz), (fw, 0.07, 0.08), "gunmetal", 0.012)
    for sx in (-1, 1):
        k.box((sx * (fw / 2 - 0.035), SCREEN_Y, cz), (0.07, fh, 0.08), "gunmetal", 0.012)
        k.box((sx * (fw / 2 + 0.01), SCREEN_Y, cz + 0.01), (0.02, fh * 0.8, 0.05), "paint_primary", 0.006)
    k.box((0, SCREEN_Y, cz - 0.03), (W + 0.02, H + 0.02, 0.02), "screen_dark", 0.0)   # backing behind the panel
    k.box((0, SCREEN_Y - fh / 2 + 0.07, SCREEN_Z - 0.004), (W * 0.9, 0.006, 0.006), "glow_cyan", 0.0, occlude=False)
    # neck from body to screen
    k.box((0, 0.98, -0.16), (0.36, 0.3, 0.16), "gunmetal", 0.015)
    k.box((0, SCREEN_Y, cz - 0.09), (1.0, 0.6, 0.1), "paint_secondary", 0.02)
    # header light bar
    k.box((0, SCREEN_Y + fh / 2 + 0.06, cz - 0.01), (fw * 0.8, 0.08, 0.1), "paint_secondary", 0.015)
    k.box((0, SCREEN_Y + fh / 2 + 0.06, cz + 0.042), (fw * 0.7, 0.03, 0.004), "glow_hot", 0.0, occlude=False)
    for sx in (-1, 1):
        k.cyl((sx * 0.42, SCREEN_Y + fh / 2 + 0.06, cz + 0.045), 0.022, 0.01, "glow_red" if sx < 0 else "glow_green", axis="z", seg=16)

    # ---- wing screens -----------------------------------------------------------------------------
    for sx in (-1, 1):
        R = R_euler(ry=180 - sx * 28)  # screen faces (local -Z) turn in toward the player
        c = np.array([sx * 0.98, 1.18, 0.05])
        k.box(c + R @ np.array([0, 0, 0.03]), (0.36, 0.5, 0.05), "paint_secondary", 0.012, R)
        screen(k, c, 0.3, 0.42, R, content=0 if sx < 0 else 2)
        k.box(c + np.array([0, -0.43, 0]), (0.06, 0.4, 0.06), "gunmetal", 0.01)
        k.box(c + np.array([0, -0.6, 0]), (0.18, 0.04, 0.18), "gunmetal", 0.01)
        k.box((sx * 0.98, 0.33, 0.05), (0.22, 0.5, 0.22), "paint_secondary", 0.015)
        k.box((sx * 0.98, 0.33, 0.162), (0.16, 0.36, 0.006), "rubber", 0.003)

    # ---- sensor mast + cable conduits ------------------------------------------------------------
    k.cyl((0.5, 1.98, -0.13), 0.016, 0.36, "steel", seg=12)
    k.cyl((0.5, 1.815, -0.13), 0.035, 0.03, "gunmetal", seg=16)
    k.cyl((0.5, 2.17, -0.13), 0.045, 0.02, "gunmetal", seg=16)
    k.cyl((0.5, 2.19, -0.13), 0.012, 0.03, "glow_red", seg=10)
    for sx in (-1, 1):
        k.tube((sx * 0.3, 0.9, -0.22), (sx * 0.34, 0.08, -0.4), 0.025, "rubber")
        k.tube((sx * 0.45, 1.05, -0.23), (sx * 0.52, 0.08, -0.38), 0.018, "paint_accent")
    k.box((0, 0.12, -0.42), (1.0, 0.1, 0.18), "gunmetal", 0.012)
    return k


if __name__ == "__main__":
    k = build(); k.sub_edge = 0.5; k.sub_depth = 1
    print("lobby_terminal tris", k.build(OUT, "lobby_terminal"))
