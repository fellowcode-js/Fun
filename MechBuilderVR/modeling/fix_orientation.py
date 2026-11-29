"""Make every .glb under app/src/main/assets face the way the game code expects.

The models are authored front = -Z (glTF) and the Kotlin code was written assuming the Spatial SDK
flips Z on import. It does not: the SDK keeps glTF Z (Vector3.Forward is +Z), so every model showed
up turned 180 degrees (hands pointing back at the wearer, cockpit interior facing the wrong way).

This wraps each file's scene roots in one node rotated 180 degrees about Y. A rotation, not a
mirror, so winding, normals, tangents and textures stay valid. Idempotent: files already wrapped
(root node named "__sdk_facing") are skipped.

    python3 modeling/fix_orientation.py [assets_dir]
"""
import json
import pathlib
import struct
import sys

TAG = "__sdk_facing"


def fix(path: pathlib.Path) -> bool:
    data = path.read_bytes()
    magic, version, _ = struct.unpack_from("<III", data, 0)
    if magic != 0x46546C67:
        raise ValueError(f"{path}: not a GLB")
    jlen, jtype = struct.unpack_from("<II", data, 12)
    assert jtype == 0x4E4F534A
    doc = json.loads(data[20:20 + jlen])
    rest = data[20 + jlen:]  # BIN chunk (header included), unchanged

    nodes = doc.setdefault("nodes", [])
    scenes = doc.get("scenes") or [{"nodes": list(range(len(nodes)))}]
    changed = False
    for sc in scenes:
        roots = sc.get("nodes", [])
        if len(roots) == 1 and nodes[roots[0]].get("name") == TAG:
            continue
        nodes.append({"name": TAG, "rotation": [0.0, 1.0, 0.0, 0.0], "children": roots})
        sc["nodes"] = [len(nodes) - 1]
        changed = True
    if not changed:
        return False
    doc["scenes"] = scenes
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    out = struct.pack("<III", magic, version, 12 + 8 + len(js) + len(rest))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + rest
    path.write_bytes(out)
    return True


if __name__ == "__main__":
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "app/src/main/assets")
    files = sorted(root.rglob("*.glb"))
    n = sum(fix(f) for f in files)
    print(f"{n} of {len(files)} files wrapped")
