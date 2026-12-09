"""Turns the one-shot sound effects (assets/sfx/*.wav from build_sfx.py) into Vorbis .ogg.
Loops (loop_*.wav) stay WAV: Vorbis adds a few ms of padding that would click at the loop seam.
    pip install soundfile ; python3 modeling/compress_sfx.py
"""
import glob, os
import soundfile as sf

D = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "sfx")
for f in sorted(glob.glob(os.path.join(D, "*.wav"))):
    if os.path.basename(f).startswith("loop_"):
        continue
    data, rate = sf.read(f)
    sf.write(f[:-4] + ".ogg", data, rate, format="OGG", subtype="VORBIS")
    os.remove(f)
