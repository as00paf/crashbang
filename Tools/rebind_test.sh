#!/usr/bin/env bash
# CB-18: rebinds a key in the real game, uses it, starts the game again and finds it. Two windowed scenarios (Tools/rebind/, not
# in Scenarios/: `skate test` cannot press keys) while Tools/keys.ps1 presses real keys in the game's own window (leave it
# alone for a minute). RebindTest.kts checks. Needs a desktop session.
#   bash Tools/rebind_test.sh
set -uo pipefail
cd "$(dirname "$0")/.."
settings=.skate/play/build/game.settings.json        # the settings of the game `project.play` exports, kept between its runs
bindings() {   # bindings show|forget
  python3 - "$1" "$settings" <<'P'
import json, os, sys
what, path = sys.argv[1:]
d = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
if what == "show": print("  saved bindings:", ", ".join(d.get("bindings") or {}) or "none")
elif d.pop("bindings", None) is not None: json.dump(d, open(path, "w", encoding="utf-8"), indent=4, ensure_ascii=False)
P
}
play() {   # play <scenario> <scene> "<keys>"
  echo "== $1"
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File Tools/keys.ps1 "$3" "$2" < /dev/null | sed 's/^/  /' &
  skate test . "Tools/rebind/$1.scenario.json" --windowed < /dev/null 2>&1 | tr -d '\r' > ".work/rebind-$1.txt"
  wait
  grep -ho 'TEST Rebind: [^"]*' "$(ls -td Captures/scenarios/*/ | head -1)game-log.jsonl" | sed 's/^/  /'
  bindings show
  grep -q '"passed":1,"failed":0' ".work/rebind-$1.txt" || { echo "  FAILED: see .work/rebind-$1.txt"; bad=1; }
}
bad=0
mkdir -p .work
bindings forget
play menu Test_Rebind "2:DOWN 2.5:DOWN 3:DOWN 3.6:ENTER 5:DOWN 5.4:DOWN 5.8:DOWN 6.2:DOWN 6.6:DOWN 7:DOWN 7.4:DOWN 7.8:DOWN 8.6:ENTER
  10:DOWN 10.5:DOWN 11:DOWN 11.5:DOWN 12.2:ENTER 13.2:ESC 14.4:ENTER 15.4:W 16.6:ENTER 17.6:T 19.2:SPACE:0.3 20.7:T:0.3"
play jump Test_RebindJump "2:SPACE:0.3 4.5:T:0.3"
bindings forget
[[ $bad == 0 ]] && echo "rebind: passed"
exit $bad
