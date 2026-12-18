#!/usr/bin/env bash
# CB-4: plays the real game (project.play, exported) against the fake online service (Tools/fake_online.py), never the
# live one: the project's service URL is switched to http://localhost:<port> for the run and put back afterwards.
#   bash Tools/board_check.sh title|race [port]
#   title: Title > Leaderboards, then Next (Greyrock).  race: Bluebird, tuck to the finish (about 60 s), submit, results.
# Start the fake first (another shell): python3 Tools/fake_online.py 8765 fake.log seed
# Output: Captures/board-check-<mode>/ (screenshots, game-log.jsonl); the fake logs every request it gets.
set -euo pipefail
mode=${1:-title}; port=${2:-8765}
cd "$(dirname "$0")/.."
live=$(python3 -c "import json;print(json.load(open('CrashBang.skateproject'))['online']['serviceUrl'])")
seturl() {
  python3 - "$1" > .board-url.jsonl <<'PY'
import json, sys
o = json.load(open('CrashBang.skateproject'))['online']; o['serviceUrl'] = sys.argv[1]
print(json.dumps({"op": "project.setOnlineSettings", "args": {"settings": o}}))
PY
  skate batch . .board-url.jsonl > /dev/null; rm -f .board-url.jsonl
}
trap 'seturl "$live"; echo "service URL back to $live"' EXIT
seturl "http://localhost:$port"
if [[ $mode == race ]]; then
  echo '{"t": 0, "action": "cb.tuck", "press": true}' > .board-input.jsonl
  args=(--scene Bluebird --seconds 70 --shotAt 30,66)
else
  printf '%s\n' '{"t": 2.0, "action": "ui.down", "tap": true}' '{"t": 2.3, "action": "ui.down", "tap": true}' \
    '{"t": 2.6, "action": "ui.down", "tap": true}' '{"t": 2.9, "action": "ui.down", "tap": true}' \
    '{"t": 3.2, "action": "ui.confirm", "tap": true}' '{"t": 8.0, "action": "ui.confirm", "tap": true}' > .board-input.jsonl
  args=(--seconds 12 --shotAt 6,11)
fi
skate op project.play . "${args[@]}" --window hidden --input .board-input.jsonl --sheet 0 \
  --out "Captures/board-check-$mode" | tail -1 | cut -c1-400
rm -f .board-input.jsonl
grep -h "Leaderboard" "Captures/board-check-$mode/game-log.jsonl" || true
