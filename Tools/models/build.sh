#!/usr/bin/env bash
# Exports the GT models (CB-15, CB-32, CB-34) with sculta (0.6.0): Assets/Models/GT/<part>.glb, one mesh per material, with texture coordinates (uv.py) for the grain (Tools/gt_art.py).
#   bash Tools/models/build.sh [part...]              all parts, or those named; then `skate op asset.reimport . --path Assets/Models/GT/<part>.glb` for each changed file
#   bash Tools/models/build.sh riders                 the riders (CB-33): Tools/models/riders/, with headless Blender; also part of a build of everything
#   bash Tools/models/build.sh rider mel [tina...]    only those kids (CB-37, CB-40, CB-41)
#   bash Tools/models/build.sh props                  what they hold on the character select: wrench, wheels, mug, sketchbook (CB-40, CB-41)
#   bash Tools/models/build.sh clips                  only the riders' clips (half a minute)
#   bash Tools/models/build.sh gear [helmet pack...]  what the garage lends to every kid: helmet, horns, crown, scarf, pack, cape (CB-39); after the kids, whose bodies it is laid on
#   bash Tools/models/build.sh preview [shape]        .work/gt_<shape>.png: a whole sled (classic, rocket, shark, retro, comet)
# Sources: gt_classic.sculta is the shared sled; gt_shapes.sculta, read after it, has the parts of the next three, gt_comet.sculta those of the fifth. Which part goes on which sled: docs/models/gt_shapes.md.
# The parts that turn with the steering (ski, strut, steer) are exported about the steering axis: PY and PZ in the source.
export PYTHONDONTWRITEBYTECODE=1 WSLENV="PYTHONDONTWRITEBYTECODE:GEAR${WSLENV:+:$WSLENV}"
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p .work Assets/Models/GT
classic=Tools/models/gt_classic.sculta shapes=Tools/models/gt_shapes.sculta comet=Tools/models/gt_comet.sculta
all="seat runner frame brake strut ski steer rocket_nose rocket_trim rocket_seat rocket_steer shark_nose shark_fin shark_seat shark_steer
  retro_runner retro_ski retro_seat retro_pads retro_bar retro_steer
  comet_runner comet_runner_r comet_ski comet_seat comet_pads comet_steer comet_grips"
blend() {                                                           # a script of the riders, in Blender
  "${BLENDER:-/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe}" --background --factory-startup --python-exit-code 1 --python "Tools/models/riders/$1.py" "${@:2}" \
    > ".work/$1.log" 2>&1 || { cat ".work/$1.log"; exit 1; }
  grep -E 'triangles|too far|came through|not closed|parted|mirrored|used|clip |turns right' ".work/$1.log"
}
riders() { blend alex; blend clips; for kid in mel tina dave gab fred coco marc ben phil props gear; do blend $kid; done; }
if [[ ${1:-} == clips || ${1:-} == props ]]; then blend $1; exit; fi
if [[ ${1:-} == gear ]]; then GEAR="${*:2}" blend gear; exit; fi
if [[ ${1:-} == riders ]]; then riders; exit; fi
if [[ ${1:-} == rider ]]; then for kid in "${@:2}"; do blend "$kid"; done; exit; fi
if [[ ${1:-} == preview ]]; then
  shape=${2:-classic}
  # The parts of each sled, as docs/models/gt_shapes.md lists them.
  case $shape in
    classic) run=runner; keep="seat frame brake strut ski steer" ;;
    rocket) run=runner; keep="rocket_seat rocket_nose rocket_steer frame brake strut ski" ;;
    shark) run=runner; keep="shark_seat shark_nose shark_fin shark_steer frame brake strut ski" ;;
    retro) run=retro_runner; keep="retro_seat retro_pads retro_steer retro_bar retro_ski frame brake strut" ;;
    comet) run=comet_runner mirrored=" | scale(-1,1,1)"; keep="comet_seat comet_pads comet_steer comet_grips comet_ski frame brake strut" ;;
    *) echo "no shape $shape" >&2; exit 1 ;;
  esac
  { cat $classic $shapes; [[ $shape == comet ]] && cat $comet; echo "left = $run${mirrored:-} | move(-0.5,0,0)"; echo "right = $run | move(0.5,0,0)"
    for part in $all; do [[ $shape != comet && $part == comet_* ]] && continue; [[ " $keep rocket_trim " == *" $part "* ]] || echo "del(\"$part\")"; done; } > .work/gt.sculta
  sculta eval --scene --render .work/gt_$shape.png --size 1400 --view quad .work/gt.sculta; exit
fi

# A mesh made of pieces, one a line: expression ; smooth ; colour. A piece keeps its own normals: joined with add(), a tube gets stray
# corners and its shine breaks up. mirror(x) keeps the original too: one piece is both sides. Tubes want smooth(.., weighted=false): weighted ones lean up to 14 degrees off a tube's side.
round='60, weighted=false'
dark=0.035,0.037,0.045 white=0.9,0.9,0.92 orange=1.0,0.42,0.03 coal=0.115,0.12,0.135 black=0.05,0.05,0.055 ink=0.042,0.045,0.053 steel=0.55,0.57,0.6
pieces() {
  case $1 in
    frame) echo "_side | mirror(x) ; $round ;
_top | mirror(x) ; $round ;
_head ; 52 ;" ;;
    retro_bar) echo "_bar | mirror(x) ; $round ;
_cross ; 40 ;
_clamp_bolts ; 30 ;" ;;
    shark_nose) echo "shark_nose ; 22 ; $ink" ;;
    shark_steer) echo "shark_steer ; 35 ; $black" ;;
    rocket_trim) echo "_mark_dark ; 20 ; $dark
_mark_line ; 20 ; $orange
_disc_edge ; 30 ; $dark
_disc ; 30 ; $white
_digit ; 30 ; $dark
_dash ; 20 ; $dark
_dash_rims ; 40 ; $steel
_dash_faces ; 30 ; $white
_dash_bars ; 20 ; $orange
_screws ; 20 ; $steel" ;;
    comet_runner) printf '%s\n' _shoe_tip _shoe_rest _shoe_ribs ;;
    comet_runner_r) printf '%s | scale(-1,1,1)\n' _shoe_tip _shoe_rest _shoe_ribs ;;
    comet_ski) printf '%s\n' _deck_tip _deck_rest _fittings ;;
    retro_steer) echo "_grips ; 40 ; $black
_sleeve ; 50 ; $coal
_straps ; 40 ; $steel
_stitches ; 20 ; $white
_clamp ; 30 ; $black" ;;
  esac
}
parts=("$@")
(( $# )) || parts=($all)
for part in "${parts[@]}"; do
  src=$classic kind=${part#*_} grain=
  [[ $part == *_* ]] && src="$classic $shapes"
  [[ $part == comet_* ]] && { grep '^def' $shapes > .work/helpers.sculta; src="$classic .work/helpers.sculta $comet"; }
  at='0,0,0' smooth=52 shade=0
  case $kind in
    strut|bar) at='0,-PY,-PZ' ;;
    steer) at='0,-PY,-PZ' shade=0.4 ;;
    ski) at='0,-PY,-PZ' smooth=40 shade=0.6 ;;
    grips) at='0,-PY,-PZ' smooth=45 ;;
    runner|runner_r) smooth=40 shade=0.6 ;;
    seat) smooth=80 shade=0.4 ;;
    brake) smooth=30 ;;
    nose|fin) smooth=22 shade=0.35 ;;
    pads) smooth=30 ;;
  esac
  [[ $part == *_seat ]] && smooth=40 shade=0.7
  [[ $part == *_steer ]] && smooth=35
  [[ $part == comet_steer ]] && smooth=60
  [[ $part == comet_pads ]] && grain=6                      # finer grains on the leaf pads
  # Without --scene sculta exports the part changed last.
  list=$(pieces $part)
  files=() n=0
  while IFS=';' read -r what soft colour; do
    what=${what:-$part} soft=${soft:-$smooth} colour=${colour// /} file=Assets/Models/GT/$part.glb
    [[ $list ]] && file=.work/piece_$n.glb && files+=("$file${colour:+@$colour}")
    name=$part; [[ $list ]] && name=piece
    { cat $src; echo "$name = $what | move($at) | smooth($soft)"; } > .work/part.sculta
    sculta eval --out $file .work/part.sculta > .work/part.log 2>&1 || { cat .work/part.log; exit 1; }
    n=$((n + 1))
  done <<< "$list"
  GRAIN=$grain python3 Tools/models/uv.py Assets/Models/GT/$part.glb $shade "${files[@]}"
done
if (( ! $# )); then riders; fi
