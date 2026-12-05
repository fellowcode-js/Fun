"""Assemble a mech from parts.json the way MechAssembler does, and write a spec for the offline viewer.

    python3 modeling/preview_mech.py out.json [cam_azimuth_deg] [parts k=v ...]
e.g. python3 modeling/preview_mech.py spec.json 35 torso=torso_frame legs=legs_biped
"""
import json, math, os, sys

ASSETS = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets")
DEFAULT = dict(torso="torso_frame", legs="legs_biped", arm_l="arm_std", arm_r="arm_std", head="head_visor",
               sh_l="sh_plate", sh_r="sh_plate", back="back_thrust", w_l="wpn_autocannon", w_r="wpn_missile", roof="acc_antenna")


def load():
    return {p["id"]: p for p in json.load(open(os.path.join(ASSETS, "parts", "parts.json")))["parts"]}


def sock(p, name):
    for s in p["sockets"]:
        if s["name"] == name:
            return s["pos"]
    return None


def assemble(choice, parts=None):
    parts = parts or load()
    ch = dict(DEFAULT); ch.update(choice)
    objs = []

    def put(pid, origin, mirror=False):
        # glTF-space origin -> SDK space (z flipped) -> viewer (x negated)
        x, y, z = origin
        objs.append({"url": "/assets/" + parts[pid]["model"], "pos": [x, y, -z]})

    legs = parts[ch["legs"]]; hip = sock(legs, "hip")
    put(ch["legs"], (0, 0, 0))
    torso = parts[ch["torso"]]
    put(ch["torso"], tuple(hip))
    at = lambda n: tuple(a + b for a, b in zip(hip, sock(torso, n)))
    for side in "lr":
        a = parts[ch["arm_" + side]]
        ap = at("arm_" + side)
        put(ch["arm_" + side], ap)
        if ch.get("w_" + side):
            h = sock(a, "hand")
            put(ch["w_" + side], tuple(a_ + b for a_, b in zip(ap, h)))
        if ch.get("sh_" + side):
            put(ch["sh_" + side], at("shoulder_" + side))
    if ch.get("back"): put(ch["back"], at("back"))
    if ch.get("head"): put(ch["head"], at("head"))
    if ch.get("roof"): put(ch["roof"], at("acc_roof"))
    return objs, hip, torso


def main():
    out = sys.argv[1]
    az = float(sys.argv[2]) if len(sys.argv) > 2 else 35
    choice = dict(a.split("=") for a in sys.argv[3:])
    objs, hip, torso = assemble(choice)
    # shadow-ish ground
    r = 11.0; a = math.radians(az)
    cam = [math.sin(a) * r, 3.6, math.cos(a) * r]
    json.dump({"w": 1400, "h": 900, "objects": objs, "cam": cam, "target": [0, 2.7, 0], "fov": 38, "floor": True, "bg": "#7d93ab", "shadows": True}, open(out, "w"))


if __name__ == "__main__":
    main()
