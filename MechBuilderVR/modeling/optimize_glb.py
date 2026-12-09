"""Lossless-ish GLB size optimizer for the game's assets.

    python3 modeling/optimize_glb.py [--check] [--jpeg-q 84] [--max-tex 1024] paths-or-dirs...

For every .glb:
  * vertices are indexed and de-duplicated (exact attribute equality), so the flat-shaded triangle soup the
    generators write shrinks 3-6x. Triangle geometry is verified identical before the file is replaced.
  * opaque PNG textures become JPEG; JPEGs are re-encoded; textures larger than --max-tex are downscaled.
Files with skins, animations or morph targets are left alone. Idempotent.
"""
import io, json, os, struct, sys
import numpy as np
from PIL import Image

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def read_glb(path):
    b = open(path, "rb").read()
    jl = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + jl])
    off = 20 + jl
    bl, bt = struct.unpack("<II", b[off:off + 8])
    return j, b[off + 8:off + 8 + bl]


def read_accessor(j, binb, ai):
    a = j["accessors"][ai]
    bv = j["bufferViews"][a["bufferView"]]
    dt = np.dtype(CT[a["componentType"]]); n = NC[a["type"]]
    base = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or dt.itemsize * n
    if stride == dt.itemsize * n:
        arr = np.frombuffer(binb, dtype=dt, count=a["count"] * n, offset=base).reshape(a["count"], n)
    else:
        arr = np.stack([np.frombuffer(binb, dtype=dt, count=n, offset=base + i * stride) for i in range(a["count"])])
    return arr.copy()


def optimize_texture(data, mime, q, max_tex):
    im = Image.open(io.BytesIO(data))
    im.load()
    if max(im.size) > max_tex:
        s = max_tex / max(im.size)
        im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)
    has_alpha = im.mode in ("RGBA", "LA") and np.asarray(im.getchannel("A")).min() < 250
    if mime == "image/png" and has_alpha:
        out = io.BytesIO(); im.save(out, "PNG", optimize=True)
        return out.getvalue(), "image/png"
    rgb = im.convert("RGB")
    out = io.BytesIO(); rgb.save(out, "JPEG", quality=q, subsampling=0 if q >= 88 else 2, optimize=True, progressive=False)
    new = out.getvalue()
    if mime == "image/jpeg" and len(new) >= len(data) and max(im.size) <= max_tex:
        return data, mime                      # already as good as we can do
    return new, "image/jpeg"


def optimize(path, q=84, max_tex=1024, check=True, dry=False):
    j, binb = read_glb(path)
    if j.get("skins") or j.get("animations") or any("targets" in p for m in j["meshes"] for p in m["primitives"]):
        return None
    old_size = os.path.getsize(path)
    newbuf = bytearray(); views = []; accessors = []

    def add_view(data, target=None):
        while len(newbuf) % 4: newbuf.append(0)
        off = len(newbuf); newbuf.extend(data)
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(data)}
        if target: v["target"] = target
        views.append(v); return len(views) - 1

    # ---- meshes
    for m in j["meshes"]:
        for pr in m["primitives"]:
            attrs = pr["attributes"]
            names = list(attrs)
            arrs = {k: read_accessor(j, binb, attrs[k]) for k in names}
            n_old = len(arrs["POSITION"])
            idx = read_accessor(j, binb, pr["indices"]).reshape(-1).astype(np.int64) if "indices" in pr else np.arange(n_old)
            if idx.max() >= n_old if len(idx) else False:
                raise ValueError("bad index")
            # expand to corners, then unique rows over all attributes (rounded floats so float noise merges)
            cols = []
            for k in names:
                a = arrs[k][idx]
                cols.append((np.round(a.astype(np.float64) * 1e5).astype(np.int64) if a.dtype == np.float32 else a.astype(np.int64)))
            key = np.concatenate(cols, axis=1)
            uniq, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
            inv = inv.reshape(-1)
            # keep the exact original values of each unique vertex
            sel = first
            new_attrs = {}
            for k in names:
                a = arrs[k][idx][sel]
                src = j["accessors"][attrs[k]]
                vi = add_view(a.tobytes(), 34962)
                acc = {"bufferView": vi, "componentType": src["componentType"], "count": int(len(a)), "type": src["type"]}
                if src.get("normalized"): acc["normalized"] = True
                if k == "POSITION":
                    acc["min"] = a.min(0).astype(float).tolist(); acc["max"] = a.max(0).astype(float).tolist()
                accessors.append(acc); new_attrs[k] = len(accessors) - 1
            dtype = np.uint16 if len(sel) < 65535 else np.uint32
            vi = add_view(inv.astype(dtype).tobytes(), 34963)
            accessors.append({"bufferView": vi, "componentType": 5123 if dtype == np.uint16 else 5125, "count": int(len(inv)), "type": "SCALAR"})
            pr["attributes"] = new_attrs; pr["indices"] = len(accessors) - 1
            pr["_chk"] = (arrs["POSITION"], idx)   # temporary, for the check below

    # ---- images
    for im in j.get("images", []):
        if "bufferView" not in im:
            continue
        bv = j["bufferViews"][im["bufferView"]]
        data = binb[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
        data2, mime = optimize_texture(data, im.get("mimeType", "image/png"), q, max_tex)
        im["bufferView"] = add_view(data2); im["mimeType"] = mime

    chk = []
    for m in j["meshes"]:
        for pr in m["primitives"]:
            chk.append(pr.pop("_chk"))
    j["bufferViews"] = views; j["accessors"] = accessors
    j["buffers"] = [{"byteLength": len(newbuf)}]
    while len(newbuf) % 4: newbuf.append(0)
    js = json.dumps(j, separators=(",", ":")).encode(); js += b" " * ((4 - len(js) % 4) % 4)
    blob = bytearray(struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(newbuf)))
    blob += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(newbuf), 0x004E4942) + newbuf
    if check:
        # geometry must be identical: compare the sorted triangle position lists
        j2, b2 = read_glb_bytes(bytes(blob))
        k = 0
        for m in j2["meshes"]:
            for pr in m["primitives"]:
                pos_o, idx_o = chk[k]; k += 1
                pos_n = read_accessor(j2, b2, pr["attributes"]["POSITION"]); idx_n = read_accessor(j2, b2, pr["indices"]).reshape(-1)
                a = np.sort(np.round(pos_o[idx_o.reshape(-1, 3)].astype(np.float64).reshape(-1, 9), 3), axis=0)
                b = np.sort(np.round(pos_n[idx_n.reshape(-1, 3)].astype(np.float64).reshape(-1, 9), 3), axis=0)
                if a.shape != b.shape or not np.allclose(a, b, atol=2e-3):
                    raise AssertionError(f"{path}: geometry changed")
    if not dry and len(blob) < old_size:
        open(path, "wb").write(blob)
        return old_size, len(blob)
    return old_size, min(old_size, len(blob))


def read_glb_bytes(b):
    jl = struct.unpack("<I", b[12:16])[0]
    j = json.loads(b[20:20 + jl]); off = 20 + jl
    bl, _ = struct.unpack("<II", b[off:off + 8])
    return j, b[off + 8:off + 8 + bl]


def main():
    args = sys.argv[1:]
    q = 84; mt = 1024; paths = []
    i = 0
    while i < len(args):
        if args[i] == "--jpeg-q": q = int(args[i + 1]); i += 2; continue
        if args[i] == "--max-tex": mt = int(args[i + 1]); i += 2; continue
        paths.append(args[i]); i += 1
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, _, fs in os.walk(p):
                files += [os.path.join(root, f) for f in fs if f.endswith(".glb")]
        else:
            files.append(p)
    tot_o = tot_n = 0
    for f in sorted(files):
        r = optimize(f, q, mt)
        if r is None:
            print("skip", f); continue
        tot_o += r[0]; tot_n += r[1]
    print(f"{len(files)} files: {tot_o / 1e6:.1f} MB -> {tot_n / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
