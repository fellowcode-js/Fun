"""Desert sky v2 (equirectangular, 4096 x 2048): deep blue zenith to warm haze, a sun with glare placed where the
game's sun is, soft cloud bands, and three layers of distant mountain silhouettes fading into the haze. The horizon is
the middle row. Sun azimuth/elevation follow SUN_X/Y/Z in GameSystem.kt."""
import math, numpy as np
from PIL import Image, ImageFilter
W, H = 4096, 2048
SUN = np.array([0.55, 0.72, 0.42]); SUN /= np.linalg.norm(SUN)   # Spatial SDK space
OUT = "/home/claude/mechvr/project/MechBuilderVR/app/src/main/res/drawable-nodpi/skydome_desert.jpg"

y, x = np.mgrid[0:H, 0:W].astype(np.float32)
lat = (0.5 - y / H) * math.pi          # +pi/2 up
lon = (x / W) * 2 * math.pi - math.pi
dirs = np.stack([np.cos(lat) * np.sin(lon), np.sin(lat), np.cos(lat) * np.cos(lon)], -1)
el = np.clip(np.sin(lat), -1, 1)
zen = np.array([0.16, 0.36, 0.68]); mid = np.array([0.50, 0.66, 0.84]); hor = np.array([0.93, 0.84, 0.70]); gnd = np.array([0.78, 0.62, 0.44])
t = np.clip(el, 0, 1)[..., None]
sky = np.where(t > 0.25, mid + (zen - mid) * ((t - 0.25) / 0.75) ** 0.8, hor + (mid - hor) * (t / 0.25) ** 0.9)
below = el[..., None] < 0
sky = np.where(below, hor * 0.85 + (gnd - hor * 0.85) * np.clip(-el[..., None] * 6, 0, 1), sky)
# sun disc and glare
cosang = (dirs * SUN[None, None, :]).sum(-1)
ang = np.arccos(np.clip(cosang, -1, 1))
glare = np.exp(-ang / 0.25)[..., None] * np.array([1.0, 0.85, 0.6]) * 0.45 + np.exp(-ang / 0.05)[..., None] * np.array([1, 0.95, 0.85]) * 0.6
disc = (ang < 0.018)[..., None] * 1.0
sky = sky + glare + disc
# clouds: stretched noise in a band above the horizon
rng = np.random.RandomState(7)
def noise(sx, sy, seed):
    r = np.random.RandomState(seed).rand(sy, sx).astype(np.float32)
    return np.asarray(Image.fromarray((r * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32) / 255
n = noise(64, 32, 1) * 0.55 + noise(160, 80, 2) * 0.3 + noise(400, 200, 3) * 0.15
band = np.clip(1 - np.abs(el - 0.22) / 0.16, 0, 1)
cl = np.clip((n - 0.52) * 3.0, 0, 1) * band
sky = sky * (1 - 0.6 * cl[..., None]) + np.array([1.0, 0.97, 0.92]) * 0.6 * cl[..., None]
# mountains: three ridge lines just above the horizon, farther = paler
hor_row = H / 2
for k, (amp, base, col, seed, freq) in enumerate([(0.045, 0.004, (0.80, 0.70, 0.62), 11, 7), (0.03, 0.002, (0.70, 0.56, 0.47), 12, 11), (0.018, 0.0, (0.62, 0.46, 0.36), 13, 17)]):
    r = np.random.RandomState(seed)
    u = np.linspace(0, 2 * math.pi, W, endpoint=False)
    h = np.zeros(W)
    for o in range(5):
        f = freq * (2 ** o); a = amp / (1.8 ** o)
        h += a * np.abs(np.sin(u * f / 2 + r.uniform(0, 6.28))) * (0.6 + 0.4 * np.sin(u * f * 0.37 + r.uniform(0, 6)))
    h = base + h * (0.5 + 0.5 * np.sin(u * 2 + seed))      # some flat gaps
    top = hor_row - h * H                                  # el = h*pi roughly -> row offset
    mask = (y >= top[None, :]) & (y <= hor_row + 2)
    shade = np.array(col) * (0.92 + 0.08 * ((y - top[None, :]) / np.maximum(1, hor_row - top[None, :])))[..., None]
    sky = np.where(mask[..., None], shade, sky)
img = Image.fromarray((np.clip(sky, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
img.save(OUT, quality=88)
img.resize((1024, 512)).save("/tmp/sky_new.png")
print("ok")
