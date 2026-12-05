"""Tiny SDF modelling kit + GLB writer used by build_glove.py and build_cockpit_v2.py.

Everything is authored in Spatial SDK space (x right, y up, z forward, metres). write_glb converts
to glTF (the SDK keeps glTF Z and flips X, so glTF x = -x) and names the root "__sdk_facing" so
fix_orientation.py leaves the file alone.
"""
import json
import struct

import numpy as np
from skimage import measure


# ---- distance functions ------------------------------------------------------------------------
def capsule(p, a, b, ra, rb=None):
    rb = ra if rb is None else rb
    a = np.asarray(a, float); b = np.asarray(b, float)
    pa = p - a; ba = b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0.0, 1.0)
    r = ra + (rb - ra) * h
    return np.linalg.norm(pa - h[:, None] * ba, axis=1) - r


def rbox(p, c, half, r, rot=None):
    q = p - np.asarray(c, float)
    if rot is not None:
        q = q @ rot  # rot: columns are the box axes in world space
    d = np.abs(q) - (np.asarray(half, float) - r)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(axis=1), 0) - r


def cyl(p, c, axis, radius, half_h, r=0.002):
    axis = np.asarray(axis, float); axis /= np.linalg.norm(axis)
    q = p - np.asarray(c, float)
    h = q @ axis
    rad = np.linalg.norm(q - h[:, None] * axis, axis=1)
    d = np.stack([rad - (radius - r), np.abs(h) - (half_h - r)], 1)
    return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(axis=1), 0) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def rot_x(deg):
    t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_y(deg):
    t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_z(deg):
    t = np.radians(deg); c, s = np.cos(t), np.sin(t)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


# ---- meshing ------------------------------------------------------------------------------------
def polygonize(field, lo, hi, step):
    """field(points Nx3) -> (dist N, material id N). Returns verts, normals, faces, face material."""
    lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    axes = [lo[i] + np.arange(n[i]) * step for i in range(3)]
    g = np.stack(np.meshgrid(*axes, indexing="ij"), -1).reshape(-1, 3)
    d = np.empty(len(g))
    for i in range(0, len(g), 400_000):
        d[i:i + 400_000] = field(g[i:i + 400_000])[0]
    vol = d.reshape(n)
    v, f, _, _ = measure.marching_cubes(vol, 0.0, spacing=(step,) * 3)
    v = v + lo
    f = f[:, ::-1]  # skimage winds inward for this sign convention; make outward
    # normals from the field gradient (smooth shading), material from the closest part
    e = step * 0.5
    grad = np.stack([field(v + o)[0] - field(v - o)[0] for o in np.eye(3) * e], 1)
    nrm = grad / np.maximum(np.linalg.norm(grad, axis=1, keepdims=True), 1e-9)
    mat_v = field(v)[1]
    cen = v[f].mean(axis=1)
    mat_f = field(cen)[1]
    # make sure faces point along the outward normal
    fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    if (np.einsum("ij,ij->i", fn, nrm[f].mean(axis=1)) < 0).mean() > 0.5:
        f = f[:, ::-1]
    return v, nrm, f, mat_f


def split_by_material(v, nrm, f, mat_f, field=None, keep=1.0):
    """One (verts, normals, faces) per material. keep < 1 decimates each part (quadric); normals
    are then re-read from the field gradient so shading stays smooth."""
    out = {}
    for m in np.unique(mat_f):
        ff = f[mat_f == m]
        used, inv = np.unique(ff.ravel(), return_inverse=True)
        pv, pn, pf = v[used], nrm[used], inv.reshape(-1, 3)
        if keep < 1.0 and len(pf) > 200:
            import fast_simplification
            pv, pf = fast_simplification.simplify(pv.astype(np.float32), pf.astype(np.int64), 1.0 - keep)
            pv = pv.astype(float)
            if field is not None:
                e = 1e-4
                g = np.stack([field(pv + o)[0] - field(pv - o)[0] for o in np.eye(3) * e], 1)
                pn = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        out[int(m)] = (pv, pn, pf)
    return out


# ---- GLB writer ---------------------------------------------------------------------------------
def write_glb(path, prims, materials, name="model"):
    """prims: list of (verts, normals, faces, material_index) in SDK space.
    materials: list of dicts {name, color(rgba), metal, rough, emissive(rgb, optional)}"""
    bin_ = bytearray(); views = []; accs = []; meshes_p = []

    def add(arr, target, comp, typ, minmax=False):
        nonlocal bin_
        while len(bin_) % 4: bin_ += b"\0"
        off = len(bin_); b = arr.tobytes(); bin_ += b
        views.append({"buffer": 0, "byteOffset": off, "byteLength": len(b), "target": target})
        a = {"bufferView": len(views) - 1, "componentType": comp, "count": int(arr.shape[0]), "type": typ}
        if minmax:
            a["min"] = arr.min(axis=0).tolist(); a["max"] = arr.max(axis=0).tolist()
        accs.append(a)
        return len(accs) - 1

    tri_total = 0
    for prim in prims:
        v, n, f, mi = prim[:4]
        col = prim[4] if len(prim) > 4 else None
        uv = prim[5] if len(prim) > 5 else None
        tan = prim[6] if len(prim) > 6 else None
        if len(f) == 0:
            continue
        v = np.asarray(v, np.float32).copy(); n = np.asarray(n, np.float32).copy()
        v[:, 0] *= -1; n[:, 0] *= -1                 # SDK -> glTF (x mirrored)
        f = np.asarray(f, np.uint32)[:, ::-1].copy()  # mirroring flips winding
        pa = add(v, 34962, 5126, "VEC3", True)
        na = add(n, 34962, 5126, "VEC3")
        extra = {}
        if col is not None:
            extra["COLOR_0"] = add(np.asarray(col, np.float32), 34962, 5126, "VEC3")
        if uv is not None:
            extra["TEXCOORD_0"] = add(np.asarray(uv, np.float32), 34962, 5126, "VEC2")
        if tan is not None:
            t = np.asarray(tan, np.float32).copy()
            t[:, 0] *= -1; t[:, 3] *= -1                  # mirrored x flips the tangent frame's handedness
            extra["TANGENT"] = add(t, 34962, 5126, "VEC4")
        ia = add(f.reshape(-1), 34963, 5125, "SCALAR")
        meshes_p.append({"attributes": {"POSITION": pa, "NORMAL": na, **extra}, "indices": ia, "material": mi})
        tri_total += len(f)
    images = []; textures = []; tex_index = {}

    def texture(kind, size, slot, fmt="png"):
        key = (kind, size, slot, fmt)
        if key not in tex_index:
            import texgen
            png = texgen.cached_set(kind, size, fmt)[slot]
            nonlocal bin_
            while len(bin_) % 4: bin_ += b"\0"
            off = len(bin_); bin_ += png
            views.append({"buffer": 0, "byteOffset": off, "byteLength": len(png)})
            images.append({"bufferView": len(views) - 1, "mimeType": "image/png" if fmt == "png" else "image/jpeg"})
            textures.append({"source": len(images) - 1, "sampler": 0})
            tex_index[key] = len(textures) - 1
        return tex_index[key]

    mats = []
    for m in materials:
        mm = {"name": m["name"], "pbrMetallicRoughness": {
            "baseColorFactor": list(m["color"]), "metallicFactor": m.get("metal", 0.0),
            "roughnessFactor": m.get("rough", 0.6)}}
        if m.get("tex"):
            ts = m.get("tex_size", 512); ff = m.get("tex_fmt", "png")
            pbr = mm["pbrMetallicRoughness"]
            pbr["baseColorTexture"] = {"index": texture(m["tex"], ts, "base", ff)}
            pbr["metallicRoughnessTexture"] = {"index": texture(m["tex"], ts, "orm", ff)}
            mm["normalTexture"] = {"index": texture(m["tex"], ts, "normal", ff), "scale": m.get("bump", 1.0)}
            mm["occlusionTexture"] = {"index": texture(m["tex"], ts, "orm", ff)}
            # the ORM map carries the variation; factors of 1 let it through
            pbr["metallicFactor"] = 1.0 if m.get("metal", 0) > 0.05 else 0.0
            pbr["roughnessFactor"] = 1.0
        if m.get("blend"):
            mm["alphaMode"] = "BLEND"
        if m.get("double"):
            mm["doubleSided"] = True
        if m.get("unlit"):
            mm.setdefault("extensions", {})["KHR_materials_unlit"] = {}
        if "emissive" in m:
            mm["emissiveFactor"] = list(m["emissive"])
            if max(m["emissive"]) > 1:
                mm.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {"emissiveStrength": max(m["emissive"])}
                mm["emissiveFactor"] = [c / max(m["emissive"]) for c in m["emissive"]]
        mats.append(mm)
    doc = {"asset": {"version": "2.0", "generator": "MechBuilderVR sdfkit"},
           "scene": 0, "scenes": [{"nodes": [1]}],
           "nodes": [{"name": name, "mesh": 0}, {"name": "__sdk_facing", "children": [0]}],
           "meshes": [{"name": name, "primitives": meshes_p}], "materials": mats,
           "buffers": [{"byteLength": 0}], "bufferViews": views, "accessors": accs}
    if textures:
        doc["images"] = images; doc["textures"] = textures
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    used = sorted({k for m in mats for k in m.get("extensions", {})})
    if used:
        doc["extensionsUsed"] = used
    while len(bin_) % 4: bin_ += b"\0"
    doc["buffers"][0]["byteLength"] = len(bin_)
    js = json.dumps(doc, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    total = 12 + 8 + len(js) + 8 + len(bin_)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(js), 0x4E4F534A)); fh.write(js)
        fh.write(struct.pack("<II", len(bin_), 0x004E4942)); fh.write(bin_)
    return tri_total
