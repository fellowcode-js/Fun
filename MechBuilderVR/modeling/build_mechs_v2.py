"""Generate every mech part (65) into assets/parts and patch assets/parts/parts.json.

    python3 modeling/build_mechs_v2.py [--no-ao] [id ...]

Authoring is in SDK space (front +Z). parts.json keeps the game's old convention (glTF, front -Z), so
every Z written there is negated. Names, descriptions and stats are untouched.
"""
import json, os, sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)
import mech_torso, mech_legs, mech_gear  # noqa: E402

ASSETS = os.path.join(HERE, "..", "app", "src", "main", "assets")
PARTS = os.path.join(ASSETS, "parts")


def zf(v):
    return [round(float(v[0]), 3), round(float(v[1]), 3), round(-float(v[2]), 3)]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    ao = "--no-ao" not in sys.argv
    pj_path = os.path.join(PARTS, "parts.json")
    data = json.load(open(pj_path))
    by_id = {p["id"]: p for p in data["parts"]}
    tris = {}
    want = lambda pid: not args or pid in args

    for style in mech_torso.ARM_X:
        pid = f"torso_{style}"
        if not want(pid): continue
        k, meta = mech_torso.torso(style)
        k.sub_edge = 0.45; k.sub_depth = 2
        tris[pid] = k.build_part(os.path.join(PARTS, pid + ".glb"), pid, ao=ao, voxel=0.045, ao_scale=2.0)
        hy = mech_torso.HEAD_Y[style]
        p = by_id[pid]
        old_head = [s for s in p["sockets"] if s["name"] == "head"][0]["pos"][1]
        dy = hy - old_head
        for s in p["sockets"]:
            if s["name"] in ("head", "acc_roof"):
                s["pos"][1] = round(hy + (0.01 if s["name"] == "acc_roof" else 0.0), 3)
            elif s["name"].startswith("acc_brow"):
                s["pos"][1] = round(hy - 0.2, 3)
        p["meta"]["height"] = round(p["meta"].get("height", 2.0) + max(dy, 0), 3)

    for pid, fn in mech_legs.LEGS.items():
        if not want(pid): continue
        k = mech_legs.M(); fn(k)
        k.sub_edge = 0.45; k.sub_depth = 2
        tris[pid] = k.build_part(os.path.join(PARTS, pid + ".glb"), pid, ao=ao, voxel=0.05, ao_scale=2.0)
        h = mech_legs.HIP_H[pid.split("_", 1)[1]]
        for sk in by_id[pid]["sockets"]:
            if sk["name"] == "hip": sk["pos"] = [0.0, h, 0.0]
        by_id[pid]["meta"]["height"] = h

    ids = mech_gear.ARMS + mech_gear.HEADS + mech_gear.WEAPONS + mech_gear.SHOULDERS + mech_gear.BACKS + mech_gear.ACCS
    for pid in ids:
        if not want(pid): continue
        k, meta = mech_gear.make(pid)
        k.sub_edge = 0.3; k.sub_depth = 2
        n = k.build_part(os.path.join(PARTS, pid + ".glb"), pid, ao=ao, voxel=0.03, ao_scale=1.0)
        tris[pid] = n
        p = by_id[pid]
        if "hand" in meta:
            for s in p["sockets"]:
                if s["name"] == "hand": s["pos"] = zf(meta["hand"])
        if meta.get("muzzle") is not None and p["meta"].get("fire", "none") != "none":
            p["meta"]["muzzle"] = zf(meta["muzzle"])
        for key in ("muzzleL", "muzzleR"):
            if key in meta: p["meta"][key] = zf(meta[key])
        if "flame" in meta:
            p["meta"]["flame"] = [zf(f) for f in meta["flame"]]

    for pid, n in tris.items():
        by_id[pid]["tris"] = n
    json.dump(data, open(pj_path, "w"), indent=1)
    print(f"built {len(tris)} parts, {sum(tris.values())} triangles")


if __name__ == "__main__":
    main()
