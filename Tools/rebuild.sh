#!/usr/bin/env bash
# Rebuilds a race scene from Tools/course.py and Tools/ui.py (CB-3): deletes it if it exists, then creates it.
# Usage: Tools/rebuild.sh <course> <Scene>      e.g. Tools/rebuild.sh bunny BunnyHill
set -euo pipefail
course=$1; scene=$2
out=.work/rebuild-$course.jsonl
mkdir -p .work
: > "$out"
if grep -q "\"Scenes/$scene.scene\"" CrashBang.skateproject; then
  echo "{\"op\":\"scene.delete\",\"args\":{\"scene\":\"$scene\"}}" >> "$out"
fi
python3 Tools/course.py scene .work/s.jsonl "$course" >/dev/null
python3 Tools/ui.py hud .work/h.jsonl "$scene" >/dev/null
cat .work/s.jsonl .work/h.jsonl >> "$out"
if [[ $course == bunny ]]; then python3 Tools/ui.py tutorial .work/t.jsonl "$scene" >/dev/null; cat .work/t.jsonl >> "$out"; fi
skate batch . "$out" | tail -1
