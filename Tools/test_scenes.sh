#!/usr/bin/env bash
# Remakes the test copies of a game scene (CB-6): run it after a change to the scene. Never shipped (exports leave out
# Scenes/Test_*.scene, see docs/testing).
#   bash Tools/test_scenes.sh menu [type]   Test_Board, Test_NetLobby (copies of Title); type: what NetLobbyTest puts in
#                                        the code box (127.0.0.1, or "code": the last host's code)
#   bash Tools/test_scenes.sh race       Test_NetRace (a copy of Bluebird whose online GTs ride by themselves)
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
case ${1:-} in
menu)
  copy Title Test_Board
  props Test_Board Canvas '{"slot":"menu_test"}'
  props Test_Board Canvas/BoardPanel '{"source":"fake"}'
  script Test_Board BoardTest; script Test_Board MenuTest
  copy Title Test_NetLobby
  props Test_NetLobby Canvas '{"slot":"menu_test"}'
  props Test_NetLobby Canvas/BoardPanel '{"source":"fake"}'
  props Test_NetLobby Canvas/OnlinePanel '{"scene.bluebird":"Test_NetRace"}'
  script Test_NetLobby NetLobbyTest
  props Test_NetLobby NetLobbyTest "{\"type\":\"${2:-127.0.0.1}\"}" ;;
race)
  copy Bluebird Test_NetRace
  for i in 1 2 3 4 5 6 7 8; do props Test_NetRace "Net_$i" '{"ai":"true"}'; done
  props Test_NetRace Canvas/BoardPanel '{"mountain":"bluebird","source":"fake"}'
  props Test_NetRace Progress '{"mountain":"bluebird","next":"greyrock","slot":"net_test"}'
  python3 - >> "$out" <<'P'
import json
def find(n):
    if n["name"] == "NetRace":
        return next(c for c in n["components"] if "Script" in c["type"])["properties"]
p = next(filter(None, map(find, json.load(open("Scenes/Bluebird.scene"))["children"])))
print(json.dumps({"op": "script.editProperties", "args": {"scene": "Test_NetRace", "entity": "NetRace", "properties": {**p, "lobbyScene": "Test_NetLobby"}}}))
P
  script Test_NetRace NetRaceTest ;;
*) echo "menu or race"; exit 1 ;;
esac
skate batch . "$out" | tail -1
