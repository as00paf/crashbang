#!/usr/bin/env bash
# Remakes the test copies of a game scene (CB-6): run it after a change to the scene. Never shipped: every copy is
# flagged as a test scene (course.py flags the ones it makes), and exports leave those out (CB-26).
#   bash Tools/test_scenes.sh flags      flags every Scenes/Test_*.scene (one made by hand)
#   bash Tools/test_scenes.sh menu [type]   Test_Board, Test_NetLobby (copies of Title); type: what NetLobbyTest puts in
#                                        the code box (127.0.0.1, or "code": the last host's code)
#   bash Tools/test_scenes.sh nav        Test_Garage, Test_Sleds, Test_GarageMix and Test_Kids (copies of Title that start on the Garage page) and Test_Menus (of Bluebird: its pause menu, results and online standings)
#   bash Tools/test_scenes.sh looks      Test_Looks (a copy of Title with its own profile)
#   bash Tools/test_scenes.sh rebind     Test_Rebind (a copy of Title) and Test_RebindJump (of Test_Jump), for Tools/rebind_test.sh
#   bash Tools/test_scenes.sh standing   Test_NetStanding, Test_Standing, Test_StandingDuo, Test_Slope (copies of LastStanding)
#   bash Tools/test_scenes.sh bends      Test_Bends and Test_NetBends (copies of Yellowpine: the player, or the online GTs, steer themselves)
#   bash Tools/test_scenes.sh race       Test_NetRace (the straight run Bluebird was before its bends, CB-27, whose online GTs ride by
#                                        themselves; cb.jump still jumps)
#   bash Tools/test_scenes.sh snow       Test_Snow (a copy of Bluebird: the player steers itself, nobody kicks or steals)
#   bash Tools/test_scenes.sh sounds     Test_Sounds (a copy of Bluebird: the player steers itself, nobody kicks or steals)
#   bash Tools/test_scenes.sh riders     Test_Riders (a copy of Bluebird: the player steers itself, RidersTest.kts makes everybody move)
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .work
out=.work/test-scenes.jsonl; : > "$out"
op() { echo "$1" >> "$out"; }
copy() {   # copy <from> <to>: at once, as a file (CB-29: replayed as operations, the GTs' runner grip is refused, "must be from 0 to 5")
  { [[ ! -f "Scenes/$2.scene" ]] || echo "{\"op\":\"scene.delete\",\"args\":{\"scene\":\"$2\"}}"
    echo "{\"op\":\"scene.duplicateAsTest\",\"args\":{\"scene\":\"$1\"}}"; } > .work/copy.jsonl
  skate batch . .work/copy.jsonl > /dev/null
  echo "{\"op\":\"scene.rename\",\"args\":{\"scene\":\"$1_Test\",\"newName\":\"$2\"}}" > .work/copy.jsonl
  skate batch . .work/copy.jsonl > /dev/null
}
props() { op "{\"op\":\"script.editProperties\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"properties\":$3}}"; }
script() {
  op "{\"op\":\"entity.create\",\"args\":{\"scene\":\"$1\",\"name\":\"$2\"}}"
  op "{\"op\":\"component.add\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"type\":\"ScriptComponent\"}}"
  op "{\"op\":\"script.setPath\",\"args\":{\"scene\":\"$1\",\"entity\":\"$2\",\"path\":\"Assets/Scripts/Tests/$2.kts\"}}"
}
merge() {   # merge <from> <to> <Entity> <json>: the entity's script properties as in <from>, with these changed
  python3 - "$@" >> "$out" <<'P'
import json, sys
scene, to, name, more = sys.argv[1:]
def find(n):
    if n["name"] == name:
        return dict(next(c for c in n["components"] if "Script" in c["type"])["properties"])
    return next((p for p in map(find, n["children"]) if p is not None), None)
p = find(json.load(open(f"Scenes/{scene}.scene")))
p.update(json.loads(more))
print(json.dumps({"op": "script.editProperties", "args": {"scene": to, "entity": name, "properties": p}}))
P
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
flags)
  for f in Scenes/Test_*.scene; do op "{\"op\":\"project.setSceneTest\",\"args\":{\"scene\":\"$(basename "$f" .scene)\",\"test\":true}}"; done ;;
menu)
  copy Title Test_Board
  props Test_Board Canvas '{"slot":"menu_test"}'
  props Test_Board GarageCanvas '{"slot":"menu_test"}'
  props Test_Board Canvas/BoardPanel '{"source":"fake"}'
  props Test_Board Canvas/ControlsPanel '{"test":"true"}'
  script Test_Board BoardTest; script Test_Board MenuTest; script Test_Board ControlsTest; script Test_Board NavTest
  copy Title Test_NetLobby
  props Test_NetLobby Canvas '{"slot":"menu_test"}'
  props Test_NetLobby Canvas/BoardPanel '{"source":"fake"}'
  props Test_NetLobby Canvas/OnlinePanel '{"scene.bluebird":"Test_NetRace","scene.standing":"Test_NetStanding","seed":"6"}'
  script Test_NetLobby NetLobbyTest
  props Test_NetLobby NetLobbyTest "{\"type\":\"${2:-127.0.0.1}\"}" ;;
nav)
  for t in "Test_Garage menu_test" "Test_Sleds sleds_test" "Test_GarageMix mix_test" "Test_Kids kids_test"; do
    read -r scene slot <<< "$t"
    copy Title "$scene"
    props "$scene" Canvas "{\"slot\":\"$slot\",\"startPage\":\"Garage\"}"
    props "$scene" Canvas/BoardPanel '{"source":"fake"}'
    props "$scene" GarageCanvas "{\"slot\":\"$slot\"}"
  done
  script Test_Garage NavTest
  script Test_Sleds SledsTest
  script Test_GarageMix GarageMixTest
  script Test_Kids KidsTest
  copy Bluebird Test_Menus
  props Test_Menus Canvas '{"titleScene":"Test_Board","resultsDelay":"0.5"}'
  props Test_Menus Canvas/BoardPanel '{"mountain":"bluebird","source":"fake"}'
  props Test_Menus Progress '{"mountain":"bluebird","next":"greyrock","slot":"menu_test","course":"2"}'
  merge Bluebird Test_Menus Brawl '{"aiStealChance":"0","aiKickChance":"0"}'
  lobby Bluebird Test_Menus
  script Test_Menus NavTest; props Test_Menus NavTest '{"finish":"5"}' ;;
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
  bash Tools/rebuild.sh straight Test_NetRace
  python3 Tools/ui.py readable .work/r.jsonl Test_NetRace > /dev/null; skate batch . .work/r.jsonl > /dev/null
  for i in 1 2 3 4 5 6 7 8; do props Test_NetRace "Net_$i" '{"ai":"true","autosteer":"true"}'; done
  props Test_NetRace Canvas/BoardPanel '{"mountain":"bluebird","source":"fake"}'
  props Test_NetRace Progress '{"mountain":"bluebird","next":"greyrock","slot":"net_test"}'
  lobby Test_NetRace Test_NetRace
  script Test_NetRace NetRaceTest; script Test_NetRace FeelTest; script Test_NetRace LookBackTest ;;
bends)
  copy Yellowpine Test_Bends
  props Test_Bends Player '{"ai":"false","autosteer":"true","aiBrake":"true"}'
  props Test_Bends Canvas/BoardPanel '{"mountain":"yellowpine","source":"fake"}'
  props Test_Bends Progress '{"mountain":"yellowpine","next":"frostbite","slot":"bends_test","course":"2"}'
  props Test_Bends Ghost '{"mountain":"yellowpine","slot":"bends_test","course":"2"}'
  python3 Tools/course.py avalanche .work/snow.jsonl yellowpine Test_Bends > /dev/null; cat .work/snow.jsonl >> "$out"
  script Test_Bends BendsTest
  copy Yellowpine Test_NetBends
  for i in 1 2 3 4 5 6 7 8; do props Test_NetBends "Net_$i" '{"ai":"true","autosteer":"true"}'; done
  props Test_NetBends Canvas/BoardPanel '{"mountain":"yellowpine","source":"fake"}'
  props Test_NetBends Progress '{"mountain":"yellowpine","next":"frostbite","slot":"net_test","course":"2"}'
  lobby Yellowpine Test_NetBends
  script Test_NetBends NetBendsTest ;;
standing)
  # The online copy: its avalanche comes late and fast, so that a round holds every check and ends within two minutes.
  copy LastStanding Test_NetStanding
  for i in $(seq 16); do props Test_NetStanding "Net_$i" '{"ai":"true","autosteer":"true"}'; done
  lobby LastStanding Test_NetStanding
  merge LastStanding Test_NetStanding Avalanche '{"delay":"40","startSpeed":"30","accel":"0.5"}'
  script Test_NetStanding NetStandingTest; script Test_NetStanding FeelTest; script Test_NetStanding LookBackTest
  copy LastStanding Test_Standing
  # A slope where a player who does nothing rides on for half a minute, and no rival who throws them off before the test does.
  merge LastStanding Test_Standing Slope '{"seed":"6"}'
  merge LastStanding Test_Standing Brawl '{"aiStealChance":"0","aiKickChance":"0"}'
  script Test_Standing StandingTest; script Test_Standing FeelTest
  copy LastStanding Test_StandingDuo
  merge LastStanding Test_StandingDuo Slope '{"seed":"3"}'
  script Test_StandingDuo StandingTest; props Test_StandingDuo StandingTest '{"part":"duo"}'
  # The long ride: the player's GT steers itself, no avalanche, no 5 s.
  copy LastStanding Test_Slope
  merge LastStanding Test_Slope Slope '{"seed":"1"}'
  merge LastStanding Test_Slope Player '{"autosteer":"true"}'
  merge LastStanding Test_Slope Avalanche '{"delay":"100000"}'
  merge LastStanding Test_Slope RaceManager '{"offLimit":"100000"}'
  script Test_Slope SlopeProbe; props Test_Slope SlopeProbe '{"metres":"4500","quit":"true"}' ;;
sounds)
  copy Bluebird Test_Sounds
  merge Bluebird Test_Sounds Player '{"autosteer":"true"}'
  merge Bluebird Test_Sounds Brawl '{"aiStealChance":"0","aiKickChance":"0"}'
  props Test_Sounds Progress '{"mountain":"bluebird","next":"greyrock","slot":"sounds_test","course":"2"}'
  script Test_Sounds SoundsTest ;;
snow)
  copy Bluebird Test_Snow
  merge Bluebird Test_Snow Player '{"autosteer":"true"}'
  merge Bluebird Test_Snow Brawl '{"aiStealChance":"0","aiKickChance":"0"}'
  props Test_Snow Progress '{"mountain":"bluebird","next":"greyrock","slot":"snow_test","course":"2"}'
  script Test_Snow SnowTest ;;
riders)
  copy Bluebird Test_Riders
  merge Bluebird Test_Riders Player '{"autosteer":"true","aiBrake":"true"}'
  merge Bluebird Test_Riders Brawl '{"aiStealChance":"0","aiKickChance":"0"}'
  for i in 1 2 3 4 5; do merge Bluebird Test_Riders Racer_$i '{"aiThrowMin":"900","aiThrowMax":"901"}'; done
  props Test_Riders Progress '{"mountain":"bluebird","next":"greyrock","slot":"riders_test","course":"2"}'
  script Test_Riders RidersTest
  op '{"op":"entity.create","args":{"scene":"Test_Riders","name":"ShotCamera"}}'
  op '{"op":"component.add","args":{"scene":"Test_Riders","entity":"ShotCamera","type":"CameraComponent"}}' ;;
*) echo "riders, flags, menu, nav, looks, rebind, race, bends, snow or standing"; exit 1 ;;
esac
skate batch . "$out" | tail -1
