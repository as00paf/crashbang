#!/usr/bin/env bash
# Exports the GT models (CB-15) with sculta (0.6.0): Assets/Models/GT/<part>.glb, one mesh per material, with texture coordinates (uv.py) for the grain (Tools/gt_art.py).
#   bash Tools/models/build.sh            then `skate op asset.reimport . --path Assets/Models/GT/<part>.glb` for each changed file
#   bash Tools/models/build.sh preview    .work/gt.png: the whole sled
# The parts that turn with the steering (ski, strut, steer) are exported about the steering axis: PY and PZ in the source.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .work Assets/Models/GT
src=Tools/models/gt_classic.sculta
if [[ ${1:-} == preview ]]; then
  { cat $src; echo 'left = runner | move(-0.5,0,0)'; echo 'runner = runner | move(0.5,0,0)'; } > .work/gt.sculta
  sculta eval --scene --render .work/gt.png --size 1400 --view quad .work/gt.sculta; exit
fi
for part in seat runner frame brake strut ski steer; do
  at='0,0,0'; [[ $part == s[kt]* ]] && at='0,-PY,-PZ'
  smooth=52; [[ $part == seat ]] && smooth=80; [[ $part == runner || $part == ski ]] && smooth=40; [[ $part == brake ]] && smooth=30
  # Without --scene sculta exports the part changed last.
  { cat $src; echo "$part = $part | move($at) | smooth($smooth)"; } > .work/part.sculta
  sculta eval --out Assets/Models/GT/$part.glb .work/part.sculta > .work/part.log 2>&1 || { cat .work/part.log; exit 1; }
  shade=0; [[ $part == runner || $part == ski ]] && shade=0.6; [[ $part == seat || $part == steer ]] && shade=0.4
  python3 Tools/models/uv.py Assets/Models/GT/$part.glb $shade
done
