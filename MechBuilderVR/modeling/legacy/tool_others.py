from tlib import *
from tlib import _align_y
from production3d import csg

def pistol_grip(P, y0=-0.125, y1=0.075, r0=0.0255, r1=0.0285, collar=ORANGE):
    """Shared rubber pistol grip with finger grooves + steel base ring."""
    core = cyl((0, y0, 0), (0, y1, 0), r0 - 0.004, r1 - 0.004, 20)
    P["grip_core"] = part(core, GUNMETAL)
    ribs = merge(*[rcyl((0, y, 0), (0, y + 0.017, 0), r0 + 0.002 + (y - y0) * 0.012, 0.004, 20) for y in np.arange(y0 + 0.004, y1 - 0.012, 0.0215)])
    P["grip_rubber"] = part(ribs, RUBBER)

def welder():
    P = {}
    pistol_grip(P)
    # main housing (orange) with chamfered body
    body = merge(box((0.075, 0.075, 0.150), (0, 0.112, 0.012), 0.016, 3),
                 box((0.060, 0.050, 0.050), (0, 0.075, 0.075), 0.01, 2))
    P["body_orange"] = part(body, ORANGE)
    # rear power cap + cable gland
    rear = merge(rcyl((0, 0.112, 0.082), (0, 0.112, 0.118), 0.030, 0.008), cyl((0, 0.112, 0.118), (0, 0.112, 0.135), 0.014, 0.014, 16))
    P["rear_gunmetal"] = part(rear, GUNMETAL)
    # barrel: steel tube with gunmetal collars, brass nozzle, glowing arc
    barrel = merge(cyl((0, 0.115, -0.058), (0, 0.115, -0.185), 0.019, 0.019, 24),
                   rcyl((0, 0.115, -0.060), (0, 0.115, -0.080), 0.030, 0.006),
                   rcyl((0, 0.115, -0.120), (0, 0.115, -0.132), 0.025, 0.004))
    P["barrel_steel"] = part(barrel, STEEL)
    nozzle = merge(cyl((0, 0.115, -0.185), (0, 0.115, -0.215), 0.026, 0.021, 24),
                   cyl((0, 0.115, -0.215), (0, 0.115, -0.262), 0.021, 0.0105, 24))
    P["nozzle_brass"] = part(nozzle, BRASS)
    P["arc_glow"] = part(merge(sph(0.0095, (0, 0.115, -0.272), 14), cyl((0, 0.115, -0.262), (0, 0.115, -0.268), 0.0075, 0.0075, 12)), ARC)
    P["gas_ring_glow"] = part(prims.torus(0.0305, 0.0035, 28, 8).rotate("x", 90).translate(0, 0.115, -0.0705), CYAN)
    # trigger
    trig = merge(box((0.018, 0.045, 0.014), (0, 0.020, -0.040), 0.005, 2), box((0.012, 0.014, 0.030), (0, 0.040, -0.028), 0.004, 2))
    P["trigger_steel"] = part(trig, STEEL)
    # heat shield guard in front of the knuckles
    shield = rcyl((0, 0.064, -0.040), (0, 0.067, -0.040), 0.001, 0.0005, 4)  # placeholder tiny
    guard = prims.rounded_cylinder(0.058, 0.007, 0.0025, 32, 2).rotate("x", 90).translate(0, 0.050, -0.092)
    P["guard_gunmetal"] = part(guard.scale(1.0, 0.82, 1.0).translate(0, 0.0, 0), GUNMETAL)
    # gas hose from the back of the grip
    hose = tube_path([(0, -0.118, 0.026), (0, -0.150, 0.075), (0, -0.115, 0.145), (0, -0.04, 0.18), (0, 0.03, 0.17)], 0.0085, 10)
    P["hose_rubber"] = part(hose, RUBBER)
    P["hose_clamp"] = part(merge(rcyl((0, -0.112, 0.020), (0, -0.126, 0.020), 0.015, 0.003, 16)), BRASS)
    # status panel glow on top
    P["panel_glow"] = part(box((0.030, 0.003, 0.050), (0, 0.1515, 0.020), 0.001, 1), HOT)
    return P

def impact_driver():
    P = {}
    pistol_grip(P, -0.130, 0.065)
    # battery pack
    P["battery_gunmetal"] = part(merge(box((0.064, 0.048, 0.105), (0, -0.152, 0.012), 0.012, 3),
                                       box((0.050, 0.014, 0.080), (0, -0.131, 0.012), 0.004, 2)), GUNMETAL)
    P["battery_glow"] = part(merge(box((0.046, 0.006, 0.060), (0, -0.168, 0.012), 0.002, 1)), CYAN)
    # motor housing: orange capsule-ish body + rear cap
    motor = merge(rcyl((0, 0.105, -0.045), (0, 0.105, 0.115), 0.040, 0.014, 28), box((0.062, 0.050, 0.070), (0, 0.075, 0.02), 0.012, 2))
    P["motor_orange"] = part(motor, ORANGE)
    P["rear_cap"] = part(rcyl((0, 0.105, 0.108), (0, 0.105, 0.128), 0.034, 0.008, 24), GUNMETAL)
    # gear head + anvil + chuck + bit
    P["gearhead_gunmetal"] = part(merge(rcyl((0, 0.105, -0.048), (0, 0.105, -0.108), 0.034, 0.008, 24),
                                        rcyl((0, 0.105, -0.108), (0, 0.105, -0.122), 0.028, 0.005, 24)), GUNMETAL)
    chuck = merge(detail.knurled_cylinder(0.0215, 0.040, 24, 0.0016).transform(_align_y((0, 0, -1))).translate(0, 0.105, -0.142),
                  cyl((0, 0.105, -0.122), (0, 0.105, -0.128), 0.024, 0.024, 20))
    P["chuck_steel"] = part(chuck, STEEL)
    bit = merge(cyl((0, 0.105, -0.162), (0, 0.105, -0.225), 0.0075, 0.0075, 6), cyl((0, 0.105, -0.225), (0, 0.105, -0.232), 0.0075, 0.005, 6))
    P["bit_gunmetal"] = part(bit, GUNMETAL)
    # vents on both sides
    vents = []
    for sx in (-1, 1):
        for i in range(5):
            vents.append(box((0.003, 0.020, 0.008), (sx * 0.0412, 0.105, -0.002 + i * 0.016), 0.001, 1))
    P["vents_dark"] = part(merge(*vents), RUBBER)
    # LED ring + trigger + FWD/REV switch
    P["led_glow"] = part(prims.torus(0.0235, 0.0030, 28, 8).rotate("x", 90).translate(0, 0.105, -0.1225), CYAN)
    P["trigger_steel"] = part(merge(box((0.018, 0.044, 0.016), (0, 0.018, -0.042), 0.005, 2), box((0.012, 0.014, 0.030), (0, 0.040, -0.030), 0.004, 2)), STEEL)
    P["bolts_steel"] = part(merge(*[hexnut((sx * 0.040, 0.075, z), (sx, 0, 0), 0.0075, 0.005) for sx in (-1, 1) for z in (-0.010, 0.050)]), STEEL)
    return P

def paint_sprayer():
    P = {}
    pistol_grip(P, -0.125, 0.065)
    body = merge(box((0.052, 0.062, 0.115), (0, 0.098, 0.005), 0.014, 3), box((0.040, 0.042, 0.060), (0, 0.078, 0.062), 0.010, 2))
    P["body_yellow"] = part(body, YELLOW)
    # paint canister on top: steel cup, glass window glow, cap
    P["canister_steel"] = part(merge(rcyl((0, 0.138, 0.000), (0, 0.158, 0.000), 0.036, 0.007, 28), rcyl((0, 0.222, 0.000), (0, 0.240, 0.000), 0.0375, 0.007, 28),
                                     cyl((0, 0.158, 0.000), (0, 0.222, 0.000), 0.034, 0.034, 28)), STEEL)
    P["canister_glow"] = part(cyl((0, 0.160, 0.000), (0, 0.220, 0.000), 0.0352, 0.0352, 28), M("paint_glow", (0.15, 0.9, 0.6), 0.0, 0.35, emis=(0.12, 0.8, 0.5)))
    ribs = merge(*[box((0.003, 0.064, 0.012), (0.0355 * math.cos(a), 0.19, 0.0355 * math.sin(a)), 0.001, 1).rotate("y", -math.degrees(a)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)])
    P["canister_ribs"] = part(ribs, GUNMETAL)
    # barrel + fan nozzle
    P["barrel_steel"] = part(merge(cyl((0, 0.098, -0.052), (0, 0.098, -0.142), 0.017, 0.017, 24), rcyl((0, 0.098, -0.056), (0, 0.098, -0.072), 0.026, 0.005, 24)), STEEL)
    P["nozzle_gunmetal"] = part(merge(cyl((0, 0.098, -0.142), (0, 0.098, -0.172), 0.024, 0.016, 24), box((0.046, 0.007, 0.012), (0, 0.098, -0.176), 0.002, 1)), GUNMETAL)
    P["spray_glow"] = part(prims.torus(0.0265, 0.0030, 28, 8).rotate("x", 90).translate(0, 0.098, -0.150), CYAN)
    P["tip_glow"] = part(box((0.038, 0.003, 0.004), (0, 0.098, -0.1825), 0.001, 1), M("tip_glow", (0.5, 1.0, 0.8), 0.0, 0.3, emis=(0.45, 1.0, 0.75)))
    # pressure knob + dial
    P["knob_orange"] = part(merge(rcyl((0.026, 0.100, 0.050), (0.040, 0.100, 0.050), 0.016, 0.004, 20)), ORANGE)
    P["trigger_steel"] = part(merge(box((0.016, 0.044, 0.014), (0, 0.020, -0.040), 0.005, 2), box((0.012, 0.014, 0.030), (0, 0.040, -0.028), 0.004, 2)), STEEL)
    hose = tube_path([(0, -0.120, 0.024), (0, -0.152, 0.072), (0, -0.120, 0.140), (0, -0.045, 0.172), (0, 0.040, 0.170)], 0.0085, 10)
    P["hose_rubber"] = part(hose, RUBBER)
    return P

def plasma_cutter():
    P = {}
    pistol_grip(P, -0.125, 0.065)
    P["body_gunmetal"] = part(merge(box((0.056, 0.060, 0.120), (0, 0.098, 0.040), 0.014, 3)), GUNMETAL)
    P["shell_orange"] = part(merge(box((0.062, 0.030, 0.105), (0, 0.126, 0.044), 0.012, 3), box((0.062, 0.014, 0.070), (0, 0.066, 0.060), 0.006, 2)), ORANGE)
    # long barrel with finned heatsink
    P["barrel_steel"] = part(merge(cyl((0, 0.098, -0.020), (0, 0.098, -0.250), 0.0175, 0.0155, 24),
                                   *[rcyl((0, 0.098, -0.030 - i * 0.022), (0, 0.098, -0.040 - i * 0.022), 0.027 - i * 0.0012, 0.003, 24) for i in range(6)]), STEEL)
    P["cup_gunmetal"] = part(merge(cyl((0, 0.098, -0.250), (0, 0.098, -0.292), 0.026, 0.016, 24), rcyl((0, 0.098, -0.292), (0, 0.098, -0.302), 0.016, 0.004, 20)), GUNMETAL)
    P["plasma_glow"] = part(merge(cyl((0, 0.098, -0.302), (0, 0.098, -0.345), 0.0105, 0.0016, 16), sph(0.0105, (0, 0.098, -0.3025), 14)), PURPLE)
    P["ring_glow"] = part(merge(prims.torus(0.0265, 0.0032, 28, 8).rotate("x", 90).translate(0, 0.098, -0.2495), prims.torus(0.0275, 0.0032, 28, 8).rotate("x", 90).translate(0, 0.098, -0.034)), PURPLE)
    P["rear_steel"] = part(merge(rcyl((0, 0.098, 0.096), (0, 0.098, 0.122), 0.029, 0.007, 24), cyl((0, 0.098, 0.122), (0, 0.098, 0.150), 0.016, 0.016, 16)), STEEL)
    P["trigger_steel"] = part(merge(box((0.018, 0.045, 0.014), (0, 0.020, -0.040), 0.005, 2), box((0.012, 0.014, 0.030), (0, 0.040, -0.028), 0.004, 2)), STEEL)
    cable = tube_path([(0, 0.098, 0.150), (0, 0.100, 0.200), (0, 0.040, 0.250), (0, -0.06, 0.24), (0, -0.10, 0.20)], 0.0105, 10)
    P["cable_rubber"] = part(cable, RUBBER)
    P["panel_glow"] = part(box((0.032, 0.003, 0.050), (0, 0.1415, 0.044), 0.001, 1), HOT)
    return P

def wrench():
    P = {}
    # forged bar along Y, flat in the X/Y plane, thin in Z (so the open end faces forward when swung)
    bar = box((0.036, 0.300, 0.016), (0, 0.025, 0), 0.006, 3)
    # open-end head (top)
    head = box((0.100, 0.082, 0.026), (0, 0.205, 0), 0.012, 3)
    hole = prims.cylinder(0.030, 0.1, 6).rotate("x", 90).translate(0, 0.215, 0)   # hex pocket (axis Z)
    slot = box((0.0283, 0.060, 0.1), (0, 0.2475, 0), 0.0, 1)
    head = csg.subtract(head, hole)
    head = csg.subtract(head, slot)
    # ring end (bottom)
    ring = box((0.082, 0.082, 0.026), (0, -0.150, 0), 0.012, 3)
    ring = csg.subtract(ring, prims.cylinder(0.0213, 0.1, 12).rotate("x", 90).translate(0, -0.150, 0))
    P["forged_steel"] = part(merge(bar, head, ring), STEEL)
    # tough rubber/orange grip sleeve
    sleeve = merge(*[rcyl((0, y, 0), (0, y + 0.017, 0), 0.0, 0.0, 4) for y in []]) if False else None
    grip = box((0.044, 0.150, 0.026), (0, -0.015, 0), 0.010, 3)
    P["grip_orange"] = part(grip, ORANGE)
    ribs = merge(*[box((0.047, 0.006, 0.029), (0, -0.075 + i * 0.020, 0), 0.002, 1) for i in range(8)])
    P["grip_ribs"] = part(ribs, RUBBER)
    P["rivets"] = part(merge(*[cyl((0, y, 0.0125), (0, y, 0.0185), 0.0045, 0.0035, 10) for y in (0.205, -0.150)] ), BRASS)
    P["torque_glow"] = part(merge(box((0.012, 0.050, 0.004), (0, 0.125, 0.0105), 0.001, 1), box((0.012, 0.050, 0.004), (0, 0.125, -0.0105), 0.001, 1)), CYAN)
    return P

TOOLS = {"welder": welder, "impact_driver": impact_driver, "paint_sprayer": paint_sprayer, "plasma_cutter": plasma_cutter, "wrench": wrench}

if __name__ == "__main__":
    import sys
    for n in (sys.argv[1:] or TOOLS):
        P = TOOLS[n]()
        print(n, sum(m.tri_count for m in P.values()), "tris", len(P), "parts")
        preview(P, f"pv_{n}.png")
