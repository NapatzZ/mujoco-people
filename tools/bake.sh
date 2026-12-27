#!/bin/bash
# bake.sh <rocketbox dir>: rebuild assets/ (needs g++, libassimp-dev, python3-pil)
set -eu
here=$(cd "$(dirname "$0")/.." && pwd); src=$(cd "$1" && pwd); out=$here/assets; mkdir -p "$out"
bin=$(mktemp -d); trap 'rm -rf "$bin"' EXIT
g++ -O2 "$here/tools/bake.cpp" -o "$bin/bake" -lassimp
"$bin/bake" "$src/Male_Adult_01.fbx" "$src/m_walk_neutral.max.fbx" "$out" m 12
"$bin/bake" "$src/Female_Adult_01.fbx" "$src/f_walk_neutral.max.fbx" "$out" f 12
python3 -I - "$src" "$out" <<'P'
import sys
from PIL import Image
for p, k in (('m', 'm002'), ('f', 'f001')):
    for t in ('body', 'head', 'opacity'):
        Image.open(f'{sys.argv[1]}/{k}_{t}_color.tga').resize((1024, 1024), Image.LANCZOS).save(
            f'{sys.argv[2]}/{p}_{t}.png', optimize=True)
P
python3 "$here/tools/shirts.py"
