"""Procedural sound effects for Mech Builder VR. Pure numpy; writes 44.1 kHz mono 16-bit WAVs."""
import numpy as np, wave, os, sys
SR = 44100
OUT = "/home/claude/mechvr/out/sfx"
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def t_(d): return np.arange(int(SR * d)) / SR
def noise(d): return rng.standard_normal(int(SR * d))
def env(n, a=0.002, r=0.1, curve=3.0):
    """Attack/exp-release envelope over n samples."""
    x = np.arange(n) / SR
    e = np.minimum(1, x / max(a, 1e-4)) * np.exp(-curve * x / max(r, 1e-4))
    return e
def lp(x, fc, order=2):
    # one-pole IIR repeated (stable, cheap)
    a = np.exp(-2 * np.pi * fc / SR); y = x.copy()
    for _ in range(order):
        out = np.empty_like(y); s = 0.0
        # vectorised via lfilter-free loop in chunks
        from scipy.signal import lfilter
        y = lfilter([1 - a], [1, -a], y)
    return y
def hp(x, fc): return x - lp(x, fc, 1)
def bp(x, lo, hi): return lp(hp(x, lo), hi)
def sweep(f0, f1, d, shape="exp"):
    t = t_(d)
    f = f0 * (f1 / f0) ** (t / d) if shape == "exp" else f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(f) / SR)
def saw(f, d):
    t = t_(d); return 2 * ((t * f) % 1.0) - 1
def tanh(x, g=2.0): return np.tanh(x * g)
def norm(x, peak=0.9):
    m = np.max(np.abs(x)) + 1e-9
    return x / m * peak
def fade(x, ms=4):
    n = int(SR * ms / 1000); x = x.copy()
    x[:n] *= np.linspace(0, 1, n); x[-n:] *= np.linspace(1, 0, n); return x
def pad(*sigs):
    n = max(len(s) for s in sigs); out = np.zeros(n)
    for s in sigs: out[:len(s)] += s
    return out
def at(x, delay): return np.concatenate([np.zeros(int(SR * delay)), x])
def reverb(x, wet=0.25, tail=0.5):
    ir = noise(tail) * np.exp(-6 * t_(tail) / tail); ir[0] = 0
    from scipy.signal import fftconvolve
    y = fftconvolve(x, ir * 0.04)[: len(x) + len(ir)]
    base = np.concatenate([x, np.zeros(len(y) - len(x))])
    return base * (1 - wet * 0.5) + y * wet

def save(name, x, peak=0.9):
    x = norm(x, peak) if name.startswith("loop_") else fade(norm(x, peak))
    with wave.open(f"{OUT}/{name}.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return x

sounds = {}

def gun(d=0.38, thump=95, body=1800):
    n = noise(d)
    crack = bp(n, 1500, 9000) * env(len(n), 0.0005, 0.018, 3)
    mid = bp(noise(d), 300, body) * env(int(SR * d), 0.001, 0.07, 3)
    low = np.sin(2 * np.pi * np.cumsum(thump * np.exp(-t_(d) * 12)) / SR) * env(int(SR * d), 0.001, 0.12, 3)
    return tanh(1.2 * crack + 0.9 * mid + 1.2 * low, 1.6)

sounds["autocannon"] = gun(0.35, 90, 1600)
sounds["gatling"] = gun(0.16, 120, 2400)
sounds["gun"] = gun(0.28, 110, 2000)
# railgun: electric charge, crack, sonic boom
d = 0.9
sounds["rail"] = pad(sweep(2400, 140, 0.35) * env(int(SR * 0.35), 0.002, 0.2, 2) * 0.7,
                     at(tanh(bp(noise(0.5), 800, 12000) * env(int(SR * 0.5), 0.0005, 0.06, 3), 2), 0.05),
                     at(np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t_(0.8) * 4)) / SR) * env(int(SR * 0.8), 0.002, 0.4, 3) * 1.4, 0.04))
sounds["missile"] = pad(lp(noise(1.1), 3500) * (np.minimum(1, t_(1.1) / 0.06) * np.exp(-2.4 * t_(1.1))) * 1.0,
                        bp(noise(1.1), 200, 1200) * np.exp(-3 * t_(1.1)) * 0.6,
                        at(tanh(bp(noise(0.12), 800, 7000) * env(int(SR * 0.12), 0.0005, 0.02, 3), 2), 0.0) * 0.8)
sounds["plasma"] = pad(sweep(900, 160, 0.6) * env(int(SR * 0.6), 0.004, 0.3, 2.5),
                       sweep(1800, 320, 0.6) * env(int(SR * 0.6), 0.004, 0.25, 3) * 0.4,
                       tanh(bp(noise(0.6), 300, 3000) * env(int(SR * 0.6), 0.002, 0.12, 3), 2) * 0.5)
sounds["plasma"] *= (1 + 0.35 * np.sin(2 * np.pi * 38 * t_(0.6)))
sounds["laser"] = (saw(1300, 0.22) * 0.5 + sweep(1900, 1000, 0.22) * 0.8) * env(int(SR * 0.22), 0.003, 0.12, 3) * (1 + 0.4 * np.sin(2 * np.pi * 70 * t_(0.22)))
sounds["scatter"] = pad(gun(0.5, 70, 1200) * 1.0, tanh(bp(noise(0.5), 200, 6000) * env(int(SR * 0.5), 0.001, 0.16, 3), 2) * 0.8)
sounds["flame"] = lp(noise(0.5), 1800) * np.minimum(1, t_(0.5) / 0.05) * np.exp(-1.5 * t_(0.5)) * (1 + 0.5 * np.sin(2 * np.pi * 30 * t_(0.5)))
sounds["grenade"] = pad(np.sin(2 * np.pi * np.cumsum(140 * np.exp(-t_(0.5) * 9)) / SR) * env(int(SR * 0.5), 0.001, 0.2, 3) * 1.3,
                        bp(noise(0.5), 400, 3500) * env(int(SR * 0.5), 0.001, 0.05, 3) * 0.8,
                        at(sweep(900, 300, 0.2) * env(int(SR * 0.2), 0.002, 0.1, 3) * 0.3, 0.02))
sounds["mortar"] = pad(np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t_(0.9) * 4)) / SR) * env(int(SR * 0.9), 0.002, 0.45, 3) * 1.4,
                       lp(noise(0.9), 900) * env(int(SR * 0.9), 0.002, 0.3, 3) * 0.9,
                       at(sweep(500, 90, 0.4) * env(int(SR * 0.4), 0.002, 0.2, 3) * 0.5, 0.03))
# tesla: gated crackle
tn = hp(noise(0.5), 1500) * (rng.random(int(SR * 0.5)) > 0.994) * 1.0
tn = lp(tn * 40, 6000, 1) + bp(noise(0.5), 900, 6000) * 0.25 * (np.sin(2 * np.pi * 90 * t_(0.5)) > 0)
sounds["arc"] = tanh(tn * env(len(tn), 0.002, 0.3, 2.5), 2)
sounds["melee"] = pad(*[np.sin(2 * np.pi * f * t_(0.7)) * np.exp(-r * t_(0.7)) * a for f, r, a in ((310, 7, 1.0), (547, 9, 0.7), (823, 12, 0.5), (1211, 16, 0.4), (1789, 20, 0.25))],
                      tanh(bp(noise(0.08), 800, 8000) * env(int(SR * 0.08), 0.0003, 0.02, 3), 2) * 0.8,
                      np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t_(0.5) * 6)) / SR) * env(int(SR * 0.5), 0.002, 0.2, 3) * 1.0)
sounds["piledriver"] = pad(np.sin(2 * np.pi * np.cumsum(55 * np.exp(-t_(0.9) * 4)) / SR) * env(int(SR * 0.9), 0.002, 0.45, 3) * 1.5,
                           at(sounds["melee"][: int(SR * 0.6)] * 0.8, 0.02),
                           lp(noise(0.9), 400) * env(int(SR * 0.9), 0.001, 0.3, 3) * 0.8)
# explosions
def boom(d, low=45, rumble=500, crack=1.0):
    n = len(t_(d))
    r = lp(noise(d), rumble, 2) * np.exp(-2.6 * t_(d)) * (np.minimum(1, t_(d) / 0.01))
    k = np.sin(2 * np.pi * np.cumsum(low * np.exp(-t_(d) * 2.5)) / SR) * np.exp(-1.7 * t_(d)) * 1.4
    c = bp(noise(d), 600, 9000) * env(n, 0.0005, 0.05, 3) * crack
    debris = bp(noise(d), 2000, 7000) * (rng.random(n) > 0.9993) * 6
    debris = lp(debris, 6000, 1) * np.exp(-2 * t_(d))
    return tanh(r * 1.3 + k + c + debris * 0.5, 1.5)
sounds["explosion"] = reverb(boom(1.8, 45, 600), 0.3, 0.6)
sounds["explosion_small"] = boom(0.9, 70, 900, 1.2)
sounds["mech_death"] = pad(boom(2.4, 38, 450), at(sweep(320, 60, 1.4) * env(int(SR * 1.4), 0.01, 0.9, 2.5) * 0.4 * (1 + 0.5 * np.sin(2 * np.pi * 22 * t_(1.4))), 0.1),
                           *[at(sounds["melee"][: int(SR * 0.5)] * 0.35, 0.3 + 0.28 * i) for i in range(3)])
# impacts
sounds["hit_metal"] = pad(*[np.sin(2 * np.pi * f * t_(0.4)) * np.exp(-r * t_(0.4)) * a for f, r, a in ((880, 22, 0.7), (1530, 28, 0.5), (2410, 38, 0.35), (3300, 50, 0.2))],
                          tanh(bp(noise(0.05), 1500, 9000) * env(int(SR * 0.05), 0.0003, 0.012, 3), 2))
sounds["hit_ground"] = pad(lp(noise(0.4), 700) * env(int(SR * 0.4), 0.002, 0.12, 3), np.sin(2 * np.pi * np.cumsum(80 * np.exp(-t_(0.4) * 10)) / SR) * env(int(SR * 0.4), 0.001, 0.12, 3) * 0.9)
sounds["hitmarker"] = (np.sin(2 * np.pi * 1900 * t_(0.09)) + 0.5 * np.sin(2 * np.pi * 3800 * t_(0.09))) * env(int(SR * 0.09), 0.001, 0.03, 3)
sounds["take_damage"] = pad(sounds["hit_metal"] * 0.8, np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t_(0.5) * 6)) / SR) * env(int(SR * 0.5), 0.001, 0.18, 3) * 1.1,
                            lp(noise(0.5), 1200) * env(int(SR * 0.5), 0.002, 0.15, 3) * 0.6)
sounds["part_break"] = pad(boom(0.8, 90, 1200, 1.4), at(sounds["hit_metal"][: int(SR * 0.3)] * 0.6, 0.05), at(sounds["hit_metal"][: int(SR * 0.3)] * 0.4, 0.2))
# movement
sounds["footstep"] = pad(np.sin(2 * np.pi * np.cumsum(60 * np.exp(-t_(0.6) * 7)) / SR) * env(int(SR * 0.6), 0.002, 0.25, 3) * 1.4,
                         lp(noise(0.6), 500) * env(int(SR * 0.6), 0.001, 0.12, 3) * 0.8,
                         at(tanh(bp(noise(0.2), 600, 4000) * env(int(SR * 0.2), 0.001, 0.04, 3), 2) * 0.35, 0.03),
                         at(sounds["hit_metal"][: int(SR * 0.2)] * 0.12, 0.06))
sounds["jump"] = pad(lp(noise(1.2), 2200) * np.minimum(1, t_(1.2) / 0.15) * np.exp(-2.2 * t_(1.2)), np.sin(2 * np.pi * np.cumsum(90 + 200 * (1 - np.exp(-t_(1.2) * 5))) / SR) * env(int(SR * 1.2), 0.02, 0.6, 2) * 0.35)
sounds["land"] = pad(np.sin(2 * np.pi * np.cumsum(50 * np.exp(-t_(0.7) * 5)) / SR) * env(int(SR * 0.7), 0.002, 0.3, 3) * 1.5, lp(noise(0.7), 600) * env(int(SR * 0.7), 0.001, 0.2, 3))
# UI / cockpit
sounds["ui_click"] = (np.sin(2 * np.pi * 1200 * t_(0.05)) * env(int(SR * 0.05), 0.0005, 0.015, 3) + 0.4 * np.sin(2 * np.pi * 2400 * t_(0.05)) * env(int(SR * 0.05), 0.0005, 0.01, 3))
sounds["ui_hover"] = np.sin(2 * np.pi * 900 * t_(0.04)) * env(int(SR * 0.04), 0.001, 0.012, 3) * 0.5
sounds["switch"] = pad(tanh(bp(noise(0.06), 800, 6000) * env(int(SR * 0.06), 0.0003, 0.012, 3), 2), np.sin(2 * np.pi * 300 * t_(0.08)) * env(int(SR * 0.08), 0.0005, 0.03, 3) * 0.5)
sounds["button"] = pad(tanh(bp(noise(0.04), 1500, 8000) * env(int(SR * 0.04), 0.0003, 0.01, 3), 2) * 0.8, np.sin(2 * np.pi * 520 * t_(0.05)) * env(int(SR * 0.05), 0.0005, 0.02, 3) * 0.4)
sounds["warn"] = np.concatenate([np.sin(2 * np.pi * 980 * t_(0.12)) * env(int(SR * 0.12), 0.003, 0.1, 1.5), np.zeros(int(SR * 0.05)), np.sin(2 * np.pi * 980 * t_(0.12)) * env(int(SR * 0.12), 0.003, 0.1, 1.5)])
sounds["overheat"] = np.concatenate([saw(440, 0.18) * env(int(SR * 0.18), 0.003, 0.15, 1.5), np.zeros(int(SR * 0.04)), saw(330, 0.28) * env(int(SR * 0.28), 0.003, 0.25, 1.5)]) * 0.8
sounds["dryfire"] = pad(tanh(bp(noise(0.06), 1000, 7000) * env(int(SR * 0.06), 0.0003, 0.015, 3), 2) * 0.6, np.sin(2 * np.pi * 700 * t_(0.04)) * env(int(SR * 0.04), 0.0005, 0.01, 3) * 0.3)
sounds["power_up"] = sweep(120, 900, 0.9) * np.minimum(1, t_(0.9) / 0.5) * np.exp(-1.2 * t_(0.9)) * 0.8 + 0.2 * saw(60, 0.9) * np.exp(-2 * t_(0.9))
sounds["match_start"] = pad(*[at(np.sin(2 * np.pi * f * t_(0.3)) * env(int(SR * 0.3), 0.004, 0.2, 3), 0.18 * i) for i, f in enumerate((523, 659, 784, 1046))])
sounds["respawn"] = sweep(300, 1400, 0.7) * np.minimum(1, t_(0.7) / 0.05) * np.exp(-2.5 * t_(0.7)) * 0.8
# loops (seamless: crossfade tail into head)
def loopify(x, xf=0.25):
    n = int(SR * xf); head = x[:n] * np.linspace(0, 1, n); tail = x[-n:] * np.linspace(1, 0, n)
    y = x[:-n].copy(); y[:n] += tail * 0 + 0; y[-n:] += 0
    y = x[: len(x) - n].copy(); y[:n] = head * 1.0 + tail * 1.0 if False else y[:n]
    # classic: overlap-add the faded tail onto the faded head
    out = x[: len(x) - n].copy(); out[:n] = x[:n] * np.linspace(0, 1, n) + x[-n:] * np.linspace(1, 0, n)
    return out
w = lp(noise(10), 700) * 1.0
w = w * (0.6 + 0.4 * np.sin(2 * np.pi * 0.17 * t_(10)) + 0.2 * np.sin(2 * np.pi * 0.41 * t_(10) + 1))
w = w + 0.15 * bp(noise(10), 1200, 3500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.23 * t_(10) + 2))
sounds["loop_wind"] = loopify(w)
h = np.sin(2 * np.pi * 50 * t_(8)) * 0.5 + np.sin(2 * np.pi * 100 * t_(8)) * 0.3 + lp(noise(8), 300) * 0.4 + 0.1 * np.sin(2 * np.pi * 2.5 * t_(8)) * lp(noise(8), 900)
sounds["loop_hangar"] = loopify(h * (0.8 + 0.2 * np.sin(2 * np.pi * 0.125 * t_(8))))
r_ = np.sin(2 * np.pi * 70 * t_(4)) * 0.6 + np.sin(2 * np.pi * 140 * t_(4)) * 0.3 + np.sin(2 * np.pi * 210 * t_(4)) * 0.1
r_ = r_ * (1 + 0.15 * np.sin(2 * np.pi * 6 * t_(4))) + lp(noise(4), 500) * 0.12
sounds["loop_reactor"] = loopify(r_, 0.1)
th = lp(noise(2), 2500) * 0.9 * (1 + 0.2 * np.sin(2 * np.pi * 40 * t_(2)))
sounds["loop_thruster"] = loopify(th, 0.1)
sv = np.sin(2 * np.pi * 300 * t_(1.5)) * 0.4 + 0.3 * saw(150, 1.5) * (0.6 + 0.4 * np.sin(2 * np.pi * 4 * t_(1.5)))
sounds["loop_servo"] = lp(sv, 3000, 1)

peaks = {"loop_wind": 0.35, "loop_hangar": 0.3, "loop_reactor": 0.25, "loop_thruster": 0.5, "loop_servo": 0.35, "ui_hover": 0.4, "ui_click": 0.6, "hitmarker": 0.6, "warn": 0.6, "overheat": 0.6}
if __name__ == "__main__":
    import json
    rep = {}
    for k, v in sounds.items():
        x = save(k, v, peaks.get(k, 0.9))
        rep[k] = dict(sec=round(len(x) / SR, 3), rms=round(float(np.sqrt(np.mean(x ** 2))), 3), peak=round(float(np.max(np.abs(x))), 3))
        assert np.all(np.isfinite(x))
    json.dump(rep, open(f"{OUT}/sfx_report.json", "w"), indent=1)
    print(len(rep), "sounds"); print(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT) if f.endswith(".wav")) // 1024, "KB")
