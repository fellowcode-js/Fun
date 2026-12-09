#!/usr/bin/env bash
# Regenerates every generated asset, then shrinks all models (index + texture re-encode).
# Needs: python3 with numpy scipy scikit-image Pillow fast-simplification.
set -euo pipefail
cd "$(dirname "$0")/.."
A=app/src/main/assets
python3 -I modeling/build_mechs_v2.py
python3 -I modeling/build_controls_v2.py
python3 -I modeling/build_cockpit_v2.py
python3 -I modeling/build_terminal_v2.py
rm -f "$A"/models/glove_*.glb && python3 -I modeling/build_glove.py >/dev/null
python3 -I modeling/build_fade_shell.py
python3 -I modeling/build_vignette.py
python3 -I modeling/build_map_frost.py
# the desert ground texture is a soft baked-shadow map: 1024 px per chunk is indistinguishable from 2048
python3 -I modeling/optimize_glb.py --jpeg-q 78 --max-tex 1024 "$A/map/desert_terrain.glb"
find "$A" -name '*.glb' ! -name desert_terrain.glb -print0 | xargs -0 python3 -I modeling/optimize_glb.py --jpeg-q 82 --max-tex 1024
python3 -I modeling/compress_sfx.py 2>/dev/null || true
