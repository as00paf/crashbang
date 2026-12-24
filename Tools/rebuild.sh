#!/usr/bin/env bash
# Rebuilds a race scene from Tools/course.py and Tools/ui.py (CB-3): deletes it if it exists, then creates it.
# Usage: Tools/rebuild.sh <course> <Scene>      e.g. Tools/rebuild.sh bunny BunnyHill
set -euo pipefail
course=$1; scene=$2
out=.work/rebuild-$course.jsonl
mkdir -p .work
: > "$out"
if [[ -f "Scenes/$scene.scene" ]]; then
  echo "{\"op\":\"scene.delete\",\"args\":{\"scene\":\"$scene\"}}" >> "$out"
fi
python3 Tools/course.py scene .work/s.jsonl "$course" >/dev/null
python3 Tools/ui.py hud .work/h.jsonl "$scene" >/dev/null
cat .work/s.jsonl .work/h.jsonl >> "$out"
# What came after the HUD: the online standings, and on the mountains the board beside the results.
if [[ $course != bunny ]]; then python3 Tools/ui.py net_results .work/n.jsonl "$scene" >/dev/null; cat .work/n.jsonl >> "$out"; fi
if [[ $course != bunny && $course != standing ]]; then python3 Tools/ui.py board_results .work/b.jsonl "$scene" "$course" >/dev/null; cat .work/b.jsonl >> "$out"; fi
if [[ $course == bunny ]]; then python3 Tools/ui.py tutorial .work/t.jsonl "$scene" >/dev/null; cat .work/t.jsonl >> "$out"; fi
skate batch . "$out" | tail -1
