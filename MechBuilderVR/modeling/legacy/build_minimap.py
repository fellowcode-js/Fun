"""Overhead map for the in-cockpit tactical view: the nine terrain tiles stitched, north (glTF -Z) up, district names."""
import sys
sys.path.insert(0, "/home/claude/mechvr/build")
from PIL import Image, ImageDraw, ImageFont, ImageEnhance
import map3_plan as MP

OUT = "/home/claude/mechvr/out/map"
W = 768
k = W / MP.SIZE
E = [-MP.SIZE / 2, -MP.SPLIT, MP.SPLIT, MP.SIZE / 2]
img = Image.new("RGB", (W, W))
for j in range(3):
    for i in range(3):
        t = Image.open(f"{OUT}/terrain_{i}{j}.jpg")
        x0, x1, z0, z1 = E[i], E[i + 1], E[j], E[j + 1]
        w = int(round((x1 - x0) * k)); h = int(round((z1 - z0) * k))
        # texture row 0 is z1; on the map north (-z) is up, so flip each tile and place by z0
        img.paste(t.resize((w, h)).transpose(Image.FLIP_TOP_BOTTOM), (int(round((x0 + MP.SIZE / 2) * k)), int(round((z0 + MP.SIZE / 2) * k))))
img = ImageEnhance.Contrast(img).enhance(1.15)
d = ImageDraw.Draw(img, "RGBA")
P = lambda x, z: ((x + MP.SIZE / 2) * k, (z + MP.SIZE / 2) * k)
r = MP.PLAY_R
d.ellipse([P(-r, -r), P(r, r)], outline=(255, 80, 60, 200), width=3)
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 17)
except Exception:
    f = None
for key, (x, z) in MP.D.items():
    name = MP.NAMES[key].upper()
    px, py = P(x, z)
    tw = d.textlength(name, font=f) if f else len(name) * 7
    d.text((px - tw / 2, py - 30), name, fill=(255, 255, 255, 255), font=f, stroke_width=3, stroke_fill=(0, 0, 0, 255))
d.text((W / 2 - 6, 6), "N", fill=(255, 225, 80, 255), font=f, stroke_width=3, stroke_fill=(0, 0, 0, 255))
img.save(f"{OUT}/minimap.jpg", quality=88)
print("minimap", img.size)
