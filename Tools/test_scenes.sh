#!/usr/bin/env bash
# Remakes the test copies of a game scene (CB-6): run it after a change to the scene. Never shipped (exports leave out
# Scenes/Test_*.scene, see docs/testing).
#   bash Tools/test_scenes.sh menu [type]   Test_Board, Test_NetLobby (copies of Title); type: what NetLobbyTest puts in
#                                        the code box (127.0.0.1, or "code": the last host's code)
#   bash Tools/test_scenes.sh looks      Test_Looks (a copy of Title with its own profile)
#   bash Tools/test_scenes.sh rebind     Test_Rebind (a copy of Title) and Test_RebindJump (of Test_Jump), for Tools/rebind_test.sh
#   bash Tools/test_scenes.sh standing   Test_NetStanding (the same with LastStanding)
#   bash Tools/test_scenes.sh race       Test_NetRace (a copy of Bluebird whose online GTs ride by themselves; cb.jump still jumps)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work
out=.work/test-scenes.jsonl; : > "$out"
op() { echo "$1" >> "$out"; }
copy() {   # copy <from> <to>: the copy as operations (scene.saveAs would rename the open scene)
  [[ -f "Scenes/$2.scene" ]] && op "{\"op\":\"scene.delete\",\"args\":{\"scene\":\"$2\"}}"
  python3 Tools/replay_scene.py "Scenes/$1.scene" .work/copy.jsonl --as "$2" > /dev/null
  cat .work/copy.jsonl >> "$out"
}
props() { op "{\"op\":\"script.editProperties\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"properties\":$3}}"; }
script() {
  op "{\"op\":\"entity.create\",\"args\":{\"scene\":\"$1\",\"name\":\"$2\"}}"
  op "{\"op\":\"component.add\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"type\":\"ScriptComponent\"}}"
  op "{\"op\":\"script.setPath\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"path\":\"Assets/Scripts/Tests/$2.kts\"}}"
}
lobby() {   # lobby <from> <to>: the copy's race goes back to the test lobby
  python3 - "$1" "$2" >> "$out" <<'P'
import json, sys
def find(n):
    if n["name"] == "NetRace":
        return next(c for c in n["components"] if "Script" in c["type"])["properties"]
p = next(filter(None, map(find, json.load(open(f"Scenes/{sys.argv[1]}.scene"))["children"])))
print(json.dumps({"op": "script.editProperties", "args": {"scene": sys.argv[2], "entity": "NetRace", "properties": {**p, "lobbyScene": "Test_NetLobby"}}}))
P
}
case ${1:-} in
menu)
  copy Title Test_Board
  props Test_Board Canvas '{"slot":"menu_test"}'
  props Test_Board Canvas/BoardPanel '{"source":"fake"}'
  props Test_Board Canvas/ControlsPanel '{"test":"true"}'
  script Test_Board BoardTest; script Test_Board MenuTest; script Test_Board ControlsTest
  copy Title Test_NetLobby
  props Test_NetLobby Canvas '{"slot":"menu_test"}'
  props Test_NetLobby Canvas/BoardPanel '{"source":"fake"}'
  props Test_NetLobby Canvas/OnlinePanel '{"scene.bluebird":"Test_NetRace","scene.standing":"Test_NetStanding"}'
  script Test_NetLobby NetLobbyTest
  props Test_NetLobby NetLobbyTest "{\"type\":\"${2:-127.0.0.1}\"}" ;;
looks)
  copy Title Test_Looks
  props Test_Looks Canvas '{"slot":"looks_test"}'
  props Test_Looks Canvas/BoardPanel '{"source":"fake"}'
  script Test_Looks TitleLooksTest ;;
rebind)
  copy Title Test_Rebind
  props Test_Rebind Canvas '{"slot":"rebind_test"}'
  props Test_Rebind Canvas/BoardPanel '{"source":"fake"}'
  script Test_Rebind RebindTest
  copy Test_Jump Test_RebindJump
  op '{"op":"entity.delete","args":{"scene":"Test_RebindJump","entity":"JumpTest"}}'
  script Test_RebindJump RebindTest
  props Test_RebindJump RebindTest '{"part":"jump"}' ;;
race)
  copy Bluebird Test_NetRace
  for i in 1 2 3 4 5 6 7 8; do props Test_NetRace "Net_$i" '{"ai":"true","autosteer":"true"}'; done
  props Test_NetRace Canvas/BoardPanel '{"mountain":"bluebird","source":"fake"}'
  props Test_NetRace Progress '{"mountain":"bluebird","next":"greyrock","slot":"net_test"}'
  lobby Bluebird Test_NetRace
  script Test_NetRace NetRaceTest; script Test_NetRace FeelTest ;;
standing)
  copy LastStanding Test_NetStanding
  for i in $(seq 16); do props Test_NetStanding "Net_$i" '{"ai":"true","autosteer":"true"}'; done
  lobby LastStanding Test_NetStanding
  script Test_NetStanding NetStandingTest; script Test_NetStanding FeelTest ;;
*) echo "menu, looks, rebind, race or standing"; exit 1 ;;
esac
skate batch . "$out" | tail -1
