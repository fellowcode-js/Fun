import json, sys
sys.path.insert(0, "/home/claude/mechvr/build")
from mech_lib import *
from parts_torso import torsos
from parts_limbs import legs, arms, heads
from parts_gear import weapons, shoulders, backs, accessories
from parts_extra import extras

OUT = "/home/claude/mechvr/out/parts"
os.makedirs(OUT, exist_ok=True) if (os := __import__("os")) else None

def all_parts():
    old = torsos() + legs() + arms() + heads() + weapons() + shoulders() + backs() + accessories() + extras()
    from v3_registry import v3_parts
    new = {p.id: p for p in v3_parts()}
    return [new.pop(p.id, p) for p in old] + list(new.values())

def socket_pos(sp, name):
    for s in sp.sockets:
        if s["name"] == name:
            return np.array(s["pos"], float)
    raise KeyError(name)

def assemble(sel, scales=None, ao=False, extra=()):
    """sel keys: torso, legs, head, back, arm_l, arm_r, weapon_l, weapon_r, shoulder_l, shoulder_r,
    acc_roof, acc_brow_l, acc_brow_r, acc_back_l, acc_back_r. scales: key -> (x,y,z). Mech frame, feet at y=0."""
    P = {p.id: p for p in all_parts()}
    P.update({p.id: p for p in extra})
    sc = {k: np.array(v, float) for k, v in (scales or {}).items()}
    one = np.ones(3)
    meshes = []
    def put(slot, off):
        sp = P[sel[slot]]
        m = sp.mesh(ao=ao)
        s = sc.get(slot, one)
        if not np.allclose(s, one):
            m = m.scale(*s)
        return m.translate(*off)
    legs_p = P[sel["legs"]]; tor = P[sel["torso"]]
    hip = socket_pos(legs_p, "hip") * sc.get("legs", one)
    meshes.append(put("legs", (0, 0, 0)))
    meshes.append(put("torso", hip))
    ts = sc.get("torso", one)
    def at(name): return hip + socket_pos(tor, name) * ts
    for side in ("l", "r"):
        if sel.get("arm_" + side):
            ap = at("arm_" + side)
            meshes.append(put("arm_" + side, ap))
            if sel.get("weapon_" + side):
                hand = socket_pos(P[sel["arm_" + side]], "hand") * sc.get("arm_" + side, one)
                meshes.append(put("weapon_" + side, ap + hand))
        if sel.get("shoulder_" + side):
            meshes.append(put("shoulder_" + side, at("shoulder_" + side)))
    for key, sock in (("back", "back"), ("head", "head"), ("acc_roof", "acc_roof"), ("acc_brow_l", "acc_brow_l"),
                      ("acc_brow_r", "acc_brow_r"), ("acc_back_l", "acc_back_l"), ("acc_back_r", "acc_back_r")):
        if sel.get(key):
            meshes.append(put(key, at(sock)))
    return meshes[0].merge(*meshes[1:])

if __name__ == "__main__":
    parts = all_parts()
    cat = []
    for sp in parts:
        m = sp.mesh(ao=True)
        sc = Scene(sp.id); sc.add(m, sp.id); sc.export(f"{OUT}/{sp.id}.glb")
        cat.append(dict(id=sp.id, name=sp.name, category=sp.category, desc=sp.desc, sockets=sp.sockets, stats=sp.stats, meta=sp.meta, model=f"parts/{sp.id}.glb", tris=sp.tris()))
        print(sp.id, sp.tris())
    json.dump(dict(parts=cat), open(f"{OUT}/parts.json", "w"), indent=1)
    print("parts", len(cat))
