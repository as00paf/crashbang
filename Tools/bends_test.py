"""Rides the mountains with bends to the end in every offline mode (CB-27), on the real scenes: the player's GT steers itself down the
gates, against the five AI racers in the Mountain Cup and Doubles, alone in Time Trial; then an avalanche follows the bends, and a best
time and a ghost from before the bends must not count (BendsTest.kts). Nothing is saved: --dry-run.
The online modes: python3 Tools/net_test.py bends-Bluebird bends-Greyrock bends-Frostbite bends-CrashBang

Usage: python3 Tools/bends_test.py [Scene ...] [-v]        (no scene: all five)
Exits 1 when a line of WANT is missing or a run logs an ERROR.
"""
import json
import os
import subprocess
import sys

RACES = ["Bluebird", "Greyrock", "Yellowpine", "Frostbite", "CrashBang"]
WANT = ["TEST Bends solo: PASS", "TEST Bends doubles: PASS", "TEST Bends timetrial: PASS", "TEST BendsAvalanche: PASS", "TEST BendsRecords: PASS"]
LATE = {"delay": "72.0", "startSpeed": "45.0", "maxSpeed": "45.0", "accel": "0.1"}          # an avalanche once everybody is in


def props(scene, entity):
    """The properties an entity's script has in the scene: script.editProperties sets them all at once. None: no such entity."""
    def find(n, path):
        here = f"{path}/{n['name']}" if path else n["name"]
        if here == entity:
            return dict(next(c for c in n["components"] if c["type"].endswith("ScriptComponent")).get("properties") or {})
        return next((p for p in (find(k, here) for k in n["children"]) if p is not None), None)
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        return next((p for p in (find(n, "") for n in json.load(f)["children"]) if p is not None), None)


def change(scene, entity, **more):
    return {"op": "script.editProperties", "args": {"scene": scene, "entity": entity, "properties": {**props(scene, entity), **more}}}


def script(scene, name, **more):
    return [{"op": op, "args": {"scene": scene, **args}} for op, args in (
        ("entity.create", dict(name=name)), ("component.add", dict(entity=name, type="ScriptComponent")),
        ("script.setPath", dict(entity=name, path=f"Assets/Scripts/Tests/{name}.kts")),
        ("script.editProperties", dict(entity=name, properties=more)))]


def offline(scene):
    mountain = props(scene, "Progress")["mountain"]
    ops = [change(scene, "Player", autosteer="true", aiBrake="true"), change(scene, "Canvas/BoardPanel", source="fake"),
           change(scene, "Progress", slot="bends_test"), change(scene, "Ghost", slot="bends_test")]
    if props(scene, "Avalanche") is not None:
        ops.append(change(scene, "Avalanche", **LATE))
    else:
        subprocess.run([sys.executable, "Tools/course.py", "avalanche", ".work/snow.jsonl", mountain, scene], check=True, stdout=subprocess.DEVNULL)
        ops += [json.loads(line) for line in open(".work/snow.jsonl")]
    return ops + script(scene, "BendsTest", mountain=mountain)


def online(scene):
    """What makes a mountain's scene ready for net_test.py: its online GTs ride by themselves and go back to the test lobby."""
    return [change(scene, f"Net_{i}", ai="true", autosteer="true") for i in range(1, 9)] + \
        [change(scene, "Canvas/BoardPanel", source="fake"), change(scene, "Progress", slot="net_test"),
         change(scene, "NetRace", lobbyScene="Test_NetLobby")] + script(scene, "NetBendsTest")


def run(scene, verbose):
    os.makedirs(".work", exist_ok=True)
    path = f".work/bends-{scene}.jsonl"
    with open(path, "w") as f:
        for o in offline(scene) + [{"op": "scene.run", "args": {"scene": scene, "frames": 17400}}, {"op": "logs.list", "args": {"limit": 20000}}]:
            f.write(json.dumps(o) + "\n")
    p = subprocess.run(["skate", "batch", ".", path, "--dry-run"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    logs = []
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for e in d if isinstance(d, list) else d.get("entries", d.get("logs", [])) if isinstance(d, dict) else []:
            if isinstance(e, dict) and "message" in e:
                logs.append((e["level"], e["message"].split(".kts] ")[-1]))
    bad = [m for level, m in logs if level == "ERROR"] + [f"never logged '{w}'" for w in WANT if not any(w in m for _, m in logs)]
    if p.returncode:
        bad.append(p.stderr[-600:])
    print(f"{'FAIL' if bad else 'PASS'} {scene}")
    for level, m in logs:
        if verbose or "TEST Bends" in m:
            print("  ", level[0], m[:330])
    for b in bad:
        print("    ", b[:400])
    sys.stdout.flush()
    return not bad


if __name__ == "__main__":
    scenes = [a for a in sys.argv[1:] if a != "-v"] or RACES
    sys.exit(0 if all([run(s, "-v" in sys.argv) for s in scenes]) else 1)
