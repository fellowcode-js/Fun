"""Texture pipeline for the game.

Meta Spatial SDK's default shader ignores glTF vertex colours (COLOR_0), so ambient occlusion baked into vertex colours
never shows in the headset. Everything therefore gets real textures:

* tintable(): a neutral "detail" texture (ambient occlusion, cavity dirt, edge highlights, fine grime) shared by every
  material of the mesh. glTF multiplies baseColorFactor by the texture, so the game can still recolour paint layers with
  setAlbedoColor and each fixed material keeps its own colour. Used for mech parts, the pilot, tools, hands, controls.
* static(): a full colour PBR atlas (colour variation, edge wear, dirt, scratches, AO) for scenery that is never recoloured.

Albedo and ORM are written as JPEG to keep the APK small; normal maps as PNG.
"""
import sys, os, math, copy
sys.path.insert(0, "/home/claude/mechvr/build")
sys.path.insert(0, "/home/claude/kit/production-3d-kit")
import numpy as np
from PIL import Image, ImageFilter
from production3d import uv, texbake
from production3d.assemble import Scene


def _arr(f, S):
    return np.array(f.d, dtype=np.float32).reshape(S, S)


def _dilate(img, mask, it=6):
    """Bleed covered texels outward (numpy) so mip-maps do not pull black into seams."""
    out = img.copy(); cov = mask.copy()
    for _ in range(it):
        acc = np.zeros_like(out); cnt = np.zeros(cov.shape, np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sh = np.roll(np.roll(out * cov[..., None] if out.ndim == 3 else out * cov, dy, 0), dx, 1)
            c = np.roll(np.roll(cov, dy, 0), dx, 1)
            acc += sh; cnt += c
        grow = (cnt > 0) & (~cov.astype(bool))
        if out.ndim == 3:
            out[grow] = acc[grow] / cnt[grow][:, None]
        else:
            out[grow] = acc[grow] / cnt[grow]
        cov = cov | grow
    return out


def _noise(S, seed, scale):
    rng = np.random.RandomState(seed)
    n = rng.rand(max(2, S // scale), max(2, S // scale)).astype(np.float32)
    return np.array(Image.fromarray((n * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC), np.float32) / 255.0


def unwrap(mesh, size):
    return uv.auto_unwrap(mesh, texture_size=size)


def detail_map(mu, size, ao_samples=14, ao_dist=None, seed=1, grime=0.5, edges=0.5, lights=None, ambient=0.62):
    """Neutral detail map for mesh `mu` (already unwrapped): returns an RGB uint8 array."""
    bk = texbake.Baker(mu, size=size)
    S = size
    mask = np.array(bk.mask, dtype=bool).reshape(S, S)
    edge_f, cav_f = bk.edge_masks(40.0)
    if getattr(bk, "feature_edge_count", 0) == 0:
        c = _arr(bk.curvature(), S)
        edge = np.clip((c - 0.5) * 2, 0, 1); cav = np.clip((0.5 - c) * 2, 0, 1)
    else:
        edge = _arr(edge_f, S); cav = _arr(cav_f, S)
    ao = _arr(bk.ao(samples=ao_samples, max_dist=ao_dist, strength=0.85), S)
    # soften masks a touch
    def blur(a, r):
        return np.array(Image.fromarray(np.clip(a * 255, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
    edge = blur(edge, 1.0); cav = blur(cav, 1.5)
    # AO from a handful of rays per texel is grainy: smooth it inside each UV island (blur value and coverage, divide)
    m = mask.astype(np.float32)
    aob = blur(ao * m, 2.5); mb = blur(m, 2.5)
    ao = np.where(mb > 0.05, aob / np.maximum(mb, 1e-3), ao)
    n_big = _noise(S, seed, 40); n_mid = _noise(S, seed + 1, 14); n_fine = _noise(S, seed + 2, 3)
    grime_m = np.clip((n_big * 0.75 + n_mid * 0.25 - 0.5) * 2.0, 0, 1)
    grime_m = np.array(Image.fromarray((grime_m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    v = 0.42 + 0.58 * np.power(ao, 1.1)               # occlusion: deep crevices go dark, open faces stay bright
    v *= 1.0 - 0.28 * cav                              # dirt in creases
    v *= 1.0 - grime * 0.12 * grime_m                  # soft patchy grime
    v *= 0.975 + 0.025 * n_fine                        # micro variation
    v += edges * 0.24 * edge * (0.7 + 0.3 * n_mid)     # worn, lighter edges
    v = v / max(1e-3, float(np.percentile(v[mask], 75))) * 0.97  # keep open faces at full colour
    if lights:
        # baked light pools: each light adds a soft falloff around it (no shadowing; AO already darkens corners)
        px, py, pz = (_arr(f, S) for f in bk.position_map())
        (x0, y0, z0), (x1, y1, z1) = mu.bounds()
        wx = x0 + px * (x1 - x0); wy = y0 + py * (y1 - y0); wz = z0 + pz * (z1 - z0)
        L = np.zeros_like(v)
        for (lx, ly, lz, inten, rad) in lights:
            d = np.sqrt((wx - lx) ** 2 + (wy - ly) ** 2 + (wz - lz) ** 2)
            L += inten * np.clip(1 - d / rad, 0, 1) ** 2
        v = v * (ambient + (1 - ambient) * np.clip(L, 0, 1.0))
    v = np.clip(v, 0, 1.0)
    # very slight warm/cool tint keeps it from looking grey-flat
    rgb = np.stack([v * 1.0, v * 0.985, v * 0.96], -1)
    rgb = _dilate(rgb, mask, 8)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8), mask


def preview_mesh(mu, rgb, size, path):
    """A single-material copy whose texture is (material colour x detail), so the offline renderer shows the in-game look."""
    from production3d.mesh import Material
    bk = texbake.Baker(mu, size=size)
    mm = bk.material_maps()
    base = mm["rgb"]
    em = mm.get("emissive")
    col = np.stack([_arr(base[i], size) for i in range(3)], -1)
    if em is not None:
        e = np.stack([_arr(em[i], size) for i in range(3)], -1)
        col = np.where(e.sum(-1, keepdims=True) > 0.05, np.clip(e * 1.2 + 0.1, 0, 1), col)
    img = np.clip(col * (rgb.astype(np.float32) / 255), 0, 1)
    mask = np.array(bk.mask, dtype=bool).reshape(size, size)
    img = _dilate(img, mask, 8)
    Image.fromarray((img * 255).astype(np.uint8)).save(path)
    out = mu.copy()
    out.materials = [Material("preview", (1, 1, 1, 1), 0.0, 0.6, (0, 0, 0), path)]
    out.mats = [0] * len(out.faces)
    return out


def tintable(mesh, name, folder, size=512, ao_samples=14, ao_dist=None, seed=1, grime=0.5, edges=0.5, quality=88, preview=None, lights=None, ambient=0.62):
    """Unwrap, bake a neutral detail texture and put it on every material of the mesh. Returns the textured mesh.
    With preview=<jpg path>, returns (mesh, preview_mesh) for checking the look offline."""
    os.makedirs(folder, exist_ok=True)
    mu = unwrap(mesh, size)
    rgb, _ = detail_map(mu, size, ao_samples, ao_dist, seed, grime, edges, lights, ambient)
    path = os.path.join(folder, f"{name}_detail.jpg")
    Image.fromarray(rgb).save(path, quality=quality)
    out = mu.copy()
    mats = []
    for m in out.materials:
        m2 = copy.copy(m)  # materials are shared module constants: never mutate them
        m2.texture = path
        mats.append(m2)
    out.materials = mats
    if preview:
        return out, preview_mesh(mu, rgb, size, preview)
    return out


def static(mesh, name, folder, size=1024, wear=0.15, dirt=0.35, scratches=0.15, detail=0.4, quality=88, seed=1):
    """Full colour PBR atlas for scenery. Returns the textured mesh (albedo/ORM as JPEG, normal as PNG)."""
    os.makedirs(folder, exist_ok=True)
    mu = unwrap(mesh, size)
    mt, pbr = texbake.texture_mesh(mu, folder, name=name, size=size, wear=wear, dirt=dirt, scratches=scratches,
                                   detail=detail, seed=seed)
    m = mt.materials[0]
    for attr in ("texture", "orm_texture"):
        p = getattr(m, attr, None)
        if p and p.endswith(".png") and os.path.exists(p):
            j = p[:-4] + ".jpg"
            Image.open(p).convert("RGB").save(j, quality=quality)
            os.remove(p)
            setattr(m, attr, j)
    # emissive parts keep glowing: copy emissive factors from the source materials if any
    return mt


def export(mesh, name, path):
    sc = Scene(name); sc.add(mesh, name); sc.export(path)
    return os.path.getsize(path)


def preview_colors(mesh):
    """For the offline renderer: bake texture x material colour into per-corner vertex colours."""
    from production3d.mesh import Mesh
    cache = {}
    verts, faces, mats, cols = [], [], [], []
    U = mesh.uvs
    for fi, f in enumerate(mesh.faces):
        mat = mesh.materials[mesh.mats[fi]]
        img = None
        if mat.texture:
            if mat.texture not in cache:
                cache[mat.texture] = np.asarray(Image.open(mat.texture).convert("RGB"), np.float32) / 255
            img = cache[mat.texture]
        nf = []
        for k, vi in enumerate(f):
            c = np.array(mat.color[:3], np.float32) if not any(e > 0 for e in mat.emissive) else np.array(mat.emissive, np.float32) * 1.1 + 0.1
            if img is not None and U is not None:
                u, v = U[fi][k]
                H, W, _ = img.shape
                x = min(W - 1, max(0, int(u * W))); y = min(H - 1, max(0, int((1 - v) * H)))
                c = c * img[y, x]
            nf.append(len(verts)); verts.append(mesh.verts[vi]); cols.append((*np.clip(c, 0, 1).tolist(), 1.0))
        faces.append(nf); mats.append(mesh.mats[fi])
    out = Mesh(verts, faces, mats, mesh.materials)
    out.colors = cols
    if mesh.cnormals is not None:
        out.cnormals = mesh.cnormals; out.shading = "custom"
    else:
        out.shading = "flat"
    return out


def patch_glb_images(path, fn, quality=88):
    """Rewrite every embedded image of a GLB through fn(np.uint8 RGB array) -> array, keeping everything else.
    Used to re-grade baked textures without re-exporting the mesh (custom normals stay untouched)."""
    import json, struct, io
    d = open(path, "rb").read()
    jl = struct.unpack("<I", d[12:16])[0]
    js = json.loads(d[20:20 + jl])
    bstart = 20 + jl + 8
    blen = struct.unpack("<I", d[20 + jl:24 + jl])[0]
    buf = d[bstart:bstart + blen]
    views = js["bufferViews"]
    img_views = {im["bufferView"] for im in js.get("images", [])}
    new_chunks = []
    for i, v in enumerate(views):
        raw = buf[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]]
        if i in img_views:
            im = np.asarray(Image.open(io.BytesIO(raw)).convert("RGB"))
            out = Image.fromarray(fn(im).astype(np.uint8))
            b = io.BytesIO(); out.save(b, "JPEG", quality=quality); raw = b.getvalue()
            for imd in js["images"]:
                if imd["bufferView"] == i: imd["mimeType"] = "image/jpeg"
        new_chunks.append(raw)
    nb = b""
    for i, raw in enumerate(new_chunks):
        nb += b"\0" * ((4 - len(nb) % 4) % 4)
        views[i]["byteOffset"] = len(nb); views[i]["byteLength"] = len(raw)
        nb += raw
    nb += b"\0" * ((4 - len(nb) % 4) % 4)
    js["buffers"][0]["byteLength"] = len(nb)
    jb = json.dumps(js, separators=(",", ":")).encode(); jb += b" " * ((4 - len(jb) % 4) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(jb) + 8 + len(nb)) + struct.pack("<II", len(jb), 0x4E4F534A) + jb + struct.pack("<II", len(nb), 0x004E4942) + nb
    open(path, "wb").write(out)


def brighten(gain=1.45, gamma=0.9):
    def f(a):
        v = np.clip(a.astype(np.float32) / 255 * gain, 0, 1) ** gamma
        return v * 255
    return f
