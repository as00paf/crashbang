#!/usr/bin/env bash
# Exports the GT models (CB-15, CB-32) with sculta (0.6.0): Assets/Models/GT/<part>.glb, one mesh per material, with texture coordinates (uv.py) for the grain (Tools/gt_art.py).
#   bash Tools/models/build.sh [part...]              all parts, or those named; then `skate op asset.reimport . --path Assets/Models/GT/<part>.glb` for each changed file
#   bash Tools/models/build.sh preview [shape]        .work/gt_<shape>.png: a whole sled (classic, rocket, shark, retro)
# Sources: gt_classic.sculta is the shared sled; gt_shapes.sculta, read after it, has the parts of the other three. Which part goes on which sled: docs/models/gt_shapes.md.
# The parts that turn with the steering (ski, strut, steer) are exported about the steering axis: PY and PZ in the source.
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .work Assets/Models/GT
classic=Tools/models/gt_classic.sculta shapes=Tools/models/gt_shapes.sculta
if [[ ${1:-} == preview ]]; then
  shape=${2:-classic}
  # The parts of each sled, as docs/models/gt_shapes.md lists them.
  case $shape in
    classic) run=runner; keep="seat frame brake strut ski steer" ;;
    rocket) run=runner; keep="rocket_seat rocket_nose rocket_steer frame brake strut ski" ;;
    shark) run=runner; keep="shark_seat shark_nose shark_fin shark_steer frame brake strut ski" ;;
    retro) run=retro_runner; keep="retro_seat retro_pads retro_steer retro_strut retro_ski frame brake" ;;
    *) echo "no shape $shape" >&2; exit 1 ;;
  esac
  { cat $classic $shapes; echo "left = $run | move(-0.5,0,0)"; echo "right = $run | move(0.5,0,0)"
    for part in seat runner frame brake strut ski steer rocket_{nose,seat,steer} shark_{nose,fin,seat,steer} retro_{runner,ski,seat,pads,strut,steer}; do
      [[ " $keep " == *" $part "* ]] || echo "del(\"$part\")"
    done; } > .work/gt.sculta
  sculta eval --scene --render .work/gt_$shape.png --size 1400 --view quad .work/gt.sculta; exit
fi
parts=("$@")
(( $# )) || parts=(seat runner frame brake strut ski steer rocket_{nose,seat,steer} shark_{nose,fin,seat,steer} retro_{runner,ski,seat,pads,strut,steer})
for part in "${parts[@]}"; do
  src=$classic kind=${part#*_}
  [[ $part == *_* ]] && src="$classic $shapes"
  at='0,0,0' smooth=52 shade=0
  case $kind in
    strut) at='0,-PY,-PZ' ;;
    steer) at='0,-PY,-PZ' shade=0.4 ;;
    ski) at='0,-PY,-PZ' smooth=40 shade=0.6 ;;
    runner) smooth=40 shade=0.6 ;;
    seat) smooth=80 shade=0.4 ;;
    brake|nose|fin) smooth=30 ;;
  esac
  [[ $part == rocket_seat || $part == shark_seat ]] && smooth=40
  # Without --scene sculta exports the part changed last.
  { cat $src; echo "$part = $part | move($at) | smooth($smooth)"; } > .work/part.sculta
  sculta eval --out Assets/Models/GT/$part.glb .work/part.sculta > .work/part.log 2>&1 || { cat .work/part.log; exit 1; }
  python3 Tools/models/uv.py Assets/Models/GT/$part.glb $shade
done
