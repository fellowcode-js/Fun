import os, importlib
def v3_parts():
    out = []
    for mod, fn in (("v3_legs", "legs_v3"), ("v3_torso", "torsos_v3"), ("v3_arms", "arms_v3"), ("v3_arms", "heads_v3"),
                    ("v3_weapons", "weapons_v3"), ("v3_gear", "gear_v3")):
        if os.path.exists(f"/home/claude/mechvr/build/{mod}.py"):
            m = importlib.import_module(mod)
            out += getattr(m, fn)()
    return out
