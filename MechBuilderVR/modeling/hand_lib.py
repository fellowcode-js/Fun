import sys, math
sys.path.insert(0, "/home/claude/kit/production-3d-kit")
import numpy as np
from production3d import anatomy, prims, csg, decimate, ops, vec
from production3d.mesh import Mesh, Material

GLOVE = Material("glove", (0.13, 0.14, 0.16, 1.0), metallic=0.0, roughness=0.82)
CUFF  = Material("cuff",  (0.96, 0.47, 0.07, 1.0), metallic=0.0, roughness=0.55)
PAD   = Material("pad",   (0.07, 0.07, 0.08, 1.0), metallic=0.0, roughness=0.9)

def _cut_wrist(m, z_cut):
    big = prims.rounded_box(0.6, 0.6, 0.3, 0.0, 1).translate(0, 0, z_cut - 0.15)
    return csg.robust_subtract(m, big)

def raw_hand(side, curl, spread, fist, thumb_out, res=150):
    f = anatomy.hand_field(curl, spread, thumb_out=thumb_out, fist=fist, nails=False)
    f.bounds = (np.array([-.135, -.095, -.11]), np.array([.115, .075, .23]))   # the stock bounds clip the thumb tip
    if side == "r":
        f = f.flip("x")
    m = f.mesh(res, project=True, name=f"hand_{side}")
    return m

def make_hand(side="l", curl=18, spread=8, fist=0.0, thumb_out=0.0, target=9000):
    m = raw_hand(side, curl, spread, fist, thumb_out)
    m = decimate.decimate(m, target_tris=target)
    m = m.set_material(GLOVE)
    # cuff: elliptical rolled band around the wrist
    cuff = prims.cylinder(1.0, 0.056, 28, rings=1).rotate("x", 90)   # axis -> Z
    cuff = cuff.scale(0.0300, 0.0232, 1.0).translate(0, 0.0, -0.066)
    cuff = cuff.set_material(PAD)
    band = prims.cylinder(1.0, 0.012, 28).rotate("x", 90).scale(0.0318, 0.0250, 1.0).translate(0, 0, -0.040)
    band = band.set_material(CUFF)
    return m, cuff, band

def orient(mesh, side, grip_shift=0.062):
    """kit frame (fingers +Z, palm -Y, thumb -X for left) -> model frame
    (fingers -Z, thumb +Y, palm +X left / -X right), grip origin near palm centre."""
    m = mesh.translate(0, 0, -grip_shift)
    if side == "l":
        R = [[0,-1,0,0],[-1,0,0,0],[0,0,-1,0],[0,0,0,1]]
    else:
        R = [[0,1,0,0],[1,0,0,0],[0,0,-1,0],[0,0,0,1]]
    return m.transform(R)
