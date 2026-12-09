"""FX meshes the game needs that the modelling kit cannot express: an unlit, alpha-blended blob shadow quad."""
import json, struct, io, os
import numpy as np
from PIL import Image

OUT = "/home/claude/mechvr/out/fx"
os.makedirs(OUT, exist_ok=True)

def radial_png(size=128, power=1.6, strength=0.62):
    y, x = np.mgrid[0:size, 0:size].astype(np.float32)
    c = (size - 1) / 2
    r = np.sqrt((x - c) ** 2 + (y - c) ** 2) / c
    a = np.clip(1 - r, 0, 1) ** power * strength
    img = np.zeros((size, size, 4), np.uint8)
    img[..., 3] = (a * 255).astype(np.uint8)  # black, alpha falloff
    b = io.BytesIO(); Image.fromarray(img, "RGBA").save(b, "PNG"); return b.getvalue()

def quad_glb(path, png, name="blob_shadow"):
    """1 x 1 m quad in the XZ plane facing +Y, centred on the origin, unlit + alpha blend."""
    pos = np.array([[-0.5, 0, -0.5], [0.5, 0, -0.5], [0.5, 0, 0.5], [-0.5, 0, 0.5]], np.float32)
    nrm = np.array([[0, 1, 0]] * 4, np.float32)
    uv = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], np.float32)
    idx = np.array([0, 2, 1, 0, 3, 2], np.uint16)  # CCW seen from +Y
    blobs = [pos.tobytes(), nrm.tobytes(), uv.tobytes(), idx.tobytes(), png]
    views, off, buf = [], 0, b""
    for i, bl in enumerate(blobs):
        pad = (4 - len(buf) % 4) % 4; buf += b"\0" * pad; off = len(buf)
        v = {"buffer": 0, "byteOffset": off, "byteLength": len(bl)}
        if i < 3: v["target"] = 34962
        elif i == 3: v["target"] = 34963
        views.append(v); buf += bl
    pad = (4 - len(buf) % 4) % 4; buf += b"\0" * pad
    gltf = {
        "asset": {"version": "2.0", "generator": "mechvr build_fx"},
        "extensionsUsed": ["KHR_materials_unlit"],
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0, "name": name}],
        "meshes": [{"name": name, "primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1, "TEXCOORD_0": 2}, "indices": 3, "material": 0}]}],
        "materials": [{"name": name, "alphaMode": "BLEND", "doubleSided": False,
                       "pbrMetallicRoughness": {"baseColorFactor": [1, 1, 1, 1], "baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 1},
                       "extensions": {"KHR_materials_unlit": {}}}],
        "textures": [{"source": 0, "sampler": 0}], "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}],
        "images": [{"bufferView": 4, "mimeType": "image/png"}],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 4, "type": "VEC3", "min": [-0.5, 0, -0.5], "max": [0.5, 0, 0.5]},
            {"bufferView": 1, "componentType": 5126, "count": 4, "type": "VEC3"},
            {"bufferView": 2, "componentType": 5126, "count": 4, "type": "VEC2"},
            {"bufferView": 3, "componentType": 5123, "count": 6, "type": "SCALAR"},
        ],
        "bufferViews": views, "buffers": [{"byteLength": len(buf)}],
    }
    js = json.dumps(gltf, separators=(",", ":")).encode()
    js += b" " * ((4 - len(js) % 4) % 4)
    out = struct.pack("<III", 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(buf))
    out += struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(buf), 0x004E4942) + buf
    open(path, "wb").write(out)

if __name__ == "__main__":
    quad_glb(f"{OUT}/blob_shadow.glb", radial_png())
    print(os.path.getsize(f"{OUT}/blob_shadow.glb"), "bytes")
