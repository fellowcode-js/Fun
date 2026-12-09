from tlib import *

def build():
    P = {}
    # --- handle: tapered composite shaft, rubber grip, pommel + wrist loop
    shaft = cyl((0, -0.13, 0), (0, 0.235, 0), 0.0185, 0.0165, 20)
    P["handle_core"] = part(shaft, GUNMETAL)
    grip = merge(*[cyl((0, y, 0), (0, y + 0.0185, 0), 0.0245, 0.0245, 20) for y in np.arange(-0.115, 0.075, 0.0245)])
    P["grip_rubber"] = part(grip, RUBBER)
    pommel = merge(cyl((0, -0.155, 0), (0, -0.13, 0), 0.027, 0.0225, 20),
                   sph(0.026, (0, -0.158, 0), 16).scale(1, .55, 1))
    pommel = merge(pommel, prims.torus(0.026, 0.0055, 20, 8).rotate("x", 90).translate(0, -0.162, -0.0) .scale(1, 1, 1))
    P["pommel_steel"] = part(pommel, STEEL)
    ring_a = cyl((0, 0.08, 0), (0, 0.092, 0), 0.0305, 0.0305, 20)
    ring_b = cyl((0, 0.205, 0), (0, 0.222, 0), 0.032, 0.032, 20)
    P["collar_orange"] = part(merge(ring_a, ring_b), ORANGE)
    # --- head: axis along Z. centre block, two striking faces, side bolts
    hy = 0.275
    core = box((0.078, 0.092, 0.115), (0, hy, 0), 0.012, 3)
    saddle = box((0.058, 0.03, 0.05), (0, hy - 0.058, 0), 0.008, 2)
    P["head_steel"] = part(merge(core, saddle), STEEL)
    # heavy end caps (striker faces) slightly larger, dark
    face_f = rcyl((0, hy, -0.050), (0, hy, -0.125), 0.052, 0.014)
    face_b = rcyl((0, hy, 0.050), (0, hy, 0.112), 0.045, 0.012)
    P["head_faces"] = part(merge(face_f, face_b), GUNMETAL)
    # glowing power core band hugging the middle of the head
    P["core_glow"] = part(box((0.084, 0.098, 0.014), (0, hy, 0.0), 0.004, 2), CYAN)
    # orange armour bands either side of the glow
    bands = merge(box((0.090, 0.104, 0.018), (0, hy, -0.026), 0.007, 2),
                  box((0.090, 0.104, 0.018), (0, hy, 0.026), 0.007, 2))
    P["bands_orange"] = part(bands, ORANGE)
    # bolts on the sides and top
    nuts = merge(hexnut((0.040, hy, -0.032), (1, 0, 0), 0.011, 0.008), hexnut((-0.040, hy, -0.032), (-1, 0, 0), 0.011, 0.008),
                 hexnut((0.040, hy, 0.032), (1, 0, 0), 0.011, 0.008), hexnut((-0.040, hy, 0.032), (-1, 0, 0), 0.011, 0.008),
                 hexnut((0, hy + 0.049, 0), (0, 1, 0), 0.016, 0.01))
    P["bolts_steel"] = part(nuts, STEEL)
    return P

if __name__ == "__main__":
    P = build()
    print(sum(m.tri_count for m in P.values()), "tris")
    preview(P, "pv_hammer.png")
