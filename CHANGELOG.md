# Changelog

Every release lists what was added and removed, where files were downloaded from, and how to make
them again.

## v1.1.1 (2026-12-27)

**Changed**: a person with a `shirt:` is a little brighter (material `emission` 0.3), so the colour is
the same in the shade.

**Added, removed, downloaded from**: nothing.

**Reproduce**: nothing to build.

**Checked**: `python3 -m pytest tests`. `m` and `f` in the 6 shirts, lit from 3 sides, 36 pictures:
SKUBA's colour rule names all 36 right. Before, orange was called brown from 2 of the 3 sides.
On the whole robot stack in simulation, "greet the person wearing an orange shirt" failed on v1.1.0 and
passed on v1.1.1 (one run each).

## v1.1.0 (2026-12-27)

**Added**
- `shirt:` for a person: `red`, `blue`, `green`, `orange`, `white`, `black` (12 textures,
  `assets/<m|f>_body_<colour>.png`), made by `tools/shirts.py`.
- `SHA256SUMS` of the source files. `tools/fetch.sh` now takes them from a fixed commit and checks them.

**Removed**: nothing.

**Downloaded from**: nothing new. The textures are recoloured from the ones of v1.0.0.

**Reproduce**: `tools/fetch.sh <dir> && tools/bake.sh <dir>`; only the shirts:
`python3 tools/shirts.py` (numpy, Pillow).

**Checked**: `python3 -m pytest tests`. In a 320x240 and a 640x480 picture of three people, SKUBA's
clothing model (not in this repo) named the shirts red, red and blue. `f` wears a blouse, `m` a polo
shirt that the same model calls a t-shirt, with low confidence (0.30).

## v1.0.0 (2026-12-27)

**Added**: two people (`m`, `f`) with 18 poses, the scene builder, the walker node, tests.

**Downloaded from**: [microsoft/Microsoft-Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)
(MIT), commit `0943055d`: `Male_Adult_01`, `Female_Adult_01` (FBX and textures) and the two
`*_walk_neutral` animations, about 85 MB. File list: `tools/fetch.sh`.
