"""Screenshots of the textured assets, rendered offline the way the headset multiplies material colour by texture."""
import sys, os, glob, json
sys.path.insert(0, "/home/claude/mechvr/build")
import numpy as np
from PIL import Image
import texkit
from production3d import formats, render
from mech_lib import box
O = "/home/claude/mechvr/out"; S = f"{O}/screens"; T = "/tmp/pvtex"; os.makedirs(T, exist_ok=True)

def tex_of(glb, texdir):
    name = os.path.basename(glb)[:-4]
    return f"{texdir}/{name}_detail.jpg"

def pv(glb, texdir, xform=None, size_min=0):
    """Load a textured GLB for the offline renderer, which shades like glTF: texture (sRGB) x material colour."""
    import copy
    m = formats.read_glb(glb)
    j = tex_of(glb, texdir)
    if not os.path.exists(j):
        return None
    png = f"{T}/{os.path.basename(glb)[:-4]}.png"
    if not os.path.exists(png) or os.path.getmtime(png) < os.path.getmtime(j):
        Image.open(j).convert("RGB").save(png)
    mats = []
    for mt in m.materials:
        mt = copy.copy(mt)
        mt.name = os.path.basename(glb)[:-4] + "/" + mt.name   # merge() pools materials by name: keep each mesh's own texture
        if not any(e > 0 for e in mt.emissive):
            mt.texture = png
        mats.append(mt)
    m.materials = mats
    m.shading = "auto"; m.smooth_angle = 30
    if xform: m = xform(m)
    return m

def merged_render(meshes, path, **kw):
    # the renderer handles one texture per material; merge keeps materials separate
    ms = [m for m in meshes if m is not None]
    sc = ms[0].merge(*ms[1:]) if len(ms) > 1 else ms[0]
    return render.render(sc, path, grid=False, **kw)

def mech(sel, at=(0, 0, 0), yaw=0):
    """Assemble a mech from textured part GLBs using the same sockets as the game."""
    from build_mech import socket_pos
    from v3_registry import v3_parts
    P = {p.id: p for p in v3_parts()}
    out = []
    def put(pid, off):
        g = f"{O}/parts_tex/{pid}.glb"
        m = pv(g, f"{O}/parts_tex/tex")
        if m is None: return
        out.append(m.translate(*off))
    legs, tor = P[sel["legs"]], P[sel["torso"]]
    hip = socket_pos(legs, "hip")
    put(sel["legs"], (0, 0, 0)); put(sel["torso"], hip)
    at_ = lambda n: hip + socket_pos(tor, n)
    for side in ("l", "r"):
        if sel.get("arm_" + side):
            ap = at_("arm_" + side); put(sel["arm_" + side], ap)
            if sel.get("weapon_" + side):
                put(sel["weapon_" + side], ap + socket_pos(P[sel["arm_" + side]], "hand"))
        if sel.get("shoulder_" + side): put(sel["shoulder_" + side], at_("shoulder_" + side))
    for k in ("back", "head"):
        if sel.get(k): put(sel[k], at_(k))
    res = []
    for m in out:
        if yaw: m = m.rotate("y", yaw)
        res.append(m.translate(*at))
    return res

RAIDER = dict(torso='torso_raider', legs='legs_biped', arm_l='arm_std', arm_r='arm_std', head='head_visor', weapon_l='wpn_autocannon', weapon_r='wpn_missile', shoulder_l='sh_plate', shoulder_r='sh_plate', back='back_thrust')
BRUISER = dict(torso='torso_hauler', legs='legs_heavy', arm_l='arm_heavy', arm_r='arm_heavy', head='head_dome', weapon_l='wpn_piledriver', weapon_r='wpn_flamer', shoulder_l='sh_disc', shoulder_r='sh_disc', back='back_cargo')
WARLORD = dict(torso='torso_fortress', legs='legs_tracks', arm_l='arm_piston', arm_r='arm_piston', head='head_twin', weapon_l='wpn_gatling', weapon_r='wpn_grenade', shoulder_l='sh_cannon', shoulder_r='sh_rack', back='back_rockets')

if __name__ == "__main__":
    what = set(sys.argv[1:]) or {"mechs", "hangar", "desert", "tools", "pilot"}
    if "mechs" in what:
        ms = mech(RAIDER, (-4.5, 0, 0)) + mech(BRUISER, (0, 0, 0)) + mech(WARLORD, (5.0, 0, 0))
        merged_render(ms, f"{S}/aaa_mechs_front.png", view=(0.25, 0.25, -1.0), size=1500, shadows=True)
        merged_render(ms, f"{S}/aaa_mechs_back.png", view=(-0.6, 0.35, 0.75), size=1500, shadows=True)
    if "hangar" in what:
        ms = [pv(g, f"{O}/lobby/tex", size_min=0) for g in sorted(glob.glob(f"{O}/lobby/hangar_*.glb"))]
        ms += mech(RAIDER, (0, 0.29, -8), 0)
        merged_render(ms, f"{S}/aaa_hangar_a.png", view=(0.55, 0.8, 0.5), size=1500, clip=("y", 9.6), shadows=False)
        merged_render(ms, f"{S}/aaa_hangar_b.png", view=(-0.5, 0.45, -0.75), size=1500, clip=("y", 9.6), shadows=False)
    if "desert" in what:
        import build_terrain_tex as BT
        Image.open(f"{O}/map/desert_terrain_albedo.jpg").save(f"{T}/terr.png")
        t = BT.terrain_mesh(f"{T}/terr.png")
        R = 70
        from production3d.mesh import Mesh
        keep = [fi for fi, f in enumerate(t.faces) if all(abs(t.verts[v][0]) < R and abs(t.verts[v][2]) < R for v in f)]
        terr = Mesh(t.verts, [t.faces[i] for i in keep], [0] * len(keep), t.materials); terr.uvs = [t.uvs[i] for i in keep]; terr.shading = "smooth"
        lay = json.load(open(f"{O}/map/desert_layout.json"))
        cache = {}
        ms = [terr]
        for i in lay["instances"]:
            if abs(i["x"]) > R or abs(i["z"]) > R: continue
            if i["t"] not in cache:
                cache[i["t"]] = pv(f"{O}/map/{i['t']}.glb", f"{O}/map/tex")
            m = cache[i["t"]]
            if m is None: continue
            s = i.get("s", 1.0)
            mm = m.scale(s, s, s) if s != 1 else m
            if i.get("yaw"): mm = mm.rotate("y", i["yaw"])
            ms.append(mm.translate(i["x"], i["y"], i["z"]))
        import build_map as BM
        ms += mech(RAIDER, (18, float(BM.height(18, 6)), 6), 210) + mech(WARLORD, (-8, float(BM.height(-8, -22)), -22), 20)
        merged_render(ms, f"{S}/aaa_desert_a.png", view=(0.5, 0.42, 0.75), size=1500, shadows=False, frame_mesh=box((60, 8, 60), (0, 4, 0)))
        merged_render(ms, f"{S}/aaa_desert_b.png", view=(-0.55, 0.2, -0.8), size=1500, shadows=False, frame_mesh=box((26, 8, 26), (6, 4, -4)))
    if "tools" in what:
        ids = ["tool_hammer", "tool_welder", "tool_wrench", "tool_impact_driver", "tool_paint_sprayer", "tool_plasma_cutter"]
        ms = []
        for k, i in enumerate(ids):
            m = pv(f"{O}/models/{i}.glb", f"{O}/models/tex")
            if m is not None: ms.append(m.rotate("y", 90).translate((k % 3) * 0.45 - 0.45, 0.2, (k // 3) * 0.6))
        merged_render(ms, f"{S}/aaa_tools.png", view=(0.35, 0.45, -0.85), size=1400, shadows=True)
    if "pilot" in what:
        ms = []
        parts = [("pilot_helmet", (0, 1.62, 0)), ("pilot_torso", (0, 1.44, 0)), ("pilot_legs", (0, 0.92, 0))]
        for n, off in parts:
            m = pv(f"{O}/pilot_tex/{n}.glb", f"{O}/pilot_tex/tex")
            if m is not None: ms.append(m.translate(*off))
        for sx in (-1, 1):
            for n, off in (("pilot_arm_upper", (sx * 0.27, 1.38, 0)), ("pilot_arm_lower", (sx * 0.27, 1.08, 0))):
                m = pv(f"{O}/pilot_tex/{n}.glb", f"{O}/pilot_tex/tex")
                if m is not None: ms.append(m.translate(*off))
        if ms:
            merged_render(ms, f"{S}/aaa_pilot.png", view=(0.35, 0.15, -1.0), size=1100, shadows=True)
    print("shots done")
