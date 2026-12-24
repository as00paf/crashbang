"""Rides the endless slope of Last One Standing (CB-12) with the player's GT steering itself, headless, and prints how it
went: SLOPE lines (SlopeProbe.kts) and who went out when. Nothing is saved: the project files stay as they are.

Usage: python3 Tools/slope_test.py [--metres n] [--idle] [--alone] [--no-avalanche] [--seed n[,n...]] [--style tuck|coast|half|hold]
                                   [--set Entity.name=value ...] [--frames n] [-v]
  --alone: no rivals. --no-avalanche: it never comes and a fall never puts anyone out, so the ride only ends at --metres.
  --set changes a script property for the run, e.g. Avalanche.accel=0.1
Exits 1 when a run logs an ERROR, or with --metres when the ride does not get there.
"""
import argparse
import json
import os
import subprocess
import sys


def timeline(style, frames):
    if style == "tuck":
        return [{"frame": 0, "action": "cb.tuck", "press": True}]
    out = []
    if style == "half":                       # tucks two seconds in three, as a person who looks where they go
        for f in range(200, frames, 180):
            out += [{"frame": f, "action": "cb.tuck", "press": True}, {"frame": f + 120, "action": "cb.tuck", "press": False}]
    if style == "hold":
        out.append({"frame": 0, "action": "cb.tuck", "press": True})
        for f in range(240, frames, 90):
            out += [{"frame": f, "action": "cb.jump", "press": True}, {"frame": f + 45, "action": "cb.jump", "press": False}]
    return sorted(out, key=lambda e: e["frame"])


def scripts(path):
    """Entity -> the properties its script has in the scene: script.editProperties sets them all at once."""
    out = {}

    def walk(n):
        for c in n["components"]:
            if c["type"].endswith("ScriptComponent"):
                out[n["name"]] = dict(c.get("properties") or {})
        for k in n["children"]:
            walk(k)
    walk(json.load(open(path, encoding="utf-8")))
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--metres", type=int, default=0)
    a.add_argument("--alone", action="store_true")
    a.add_argument("--no-avalanche", action="store_true")
    a.add_argument("--idle", action="store_true", help="nobody steers the player")
    a.add_argument("--seed", default="1")
    a.add_argument("--style", default="half")
    a.add_argument("--set", action="append", default=[])
    a.add_argument("--frames", type=int, default=18000)
    a.add_argument("-v", action="store_true")
    o = a.parse_args()
    scene = "LastStanding"
    props = scripts(f"Scenes/{scene}.scene")
    props["SlopeProbe"] = {"metres": str(o.metres or 100000)}
    props["Player"]["autosteer"] = "false" if o.idle else "true"
    if o.alone:
        props["RaceManager"]["racers"] = props["Avalanche"]["racers"] = props["Slope"]["racers"] = "Player"
    if o.no_avalanche:
        props["Avalanche"]["delay"] = "100000"
        props["RaceManager"]["offLimit"] = "100000"
    for s in o.set:
        entity, rest = s.split(".", 1)
        name, value = rest.split("=")
        props[entity][name] = value
    ops = [("entity.create", dict(scene=scene, name="SlopeProbe")),
           ("component.add", dict(scene=scene, entity="SlopeProbe", type="ScriptComponent")),
           ("script.setPath", dict(scene=scene, entity="SlopeProbe", path="Assets/Scripts/Tests/SlopeProbe.kts"))]
    if o.alone:
        ops += [("entity.delete", dict(scene=scene, entity=f"Racer_{i}")) for i in range(1, 6)]
    for seed in o.seed.split(","):
        props["Slope"]["seed"] = seed
        for e in ("Player", "SlopeProbe", "Slope", "Avalanche", "RaceManager", *[s.split(".")[0] for s in o.set]):
            ops.append(("script.editProperties", dict(scene=scene, entity=e, properties=dict(props[e]))))
        ops.append(("scene.run", dict(scene=scene, frames=o.frames, input=json.dumps(timeline(o.style, o.frames)))))
    ops.append(("logs.list", dict(limit=60000)))
    os.makedirs(".work", exist_ok=True)
    with open(".work/slope.jsonl", "w") as f:
        for op, args in ops:
            f.write(json.dumps({"op": op, "args": args}) + "\n")
    p = subprocess.run(["skate", "batch", ".", ".work/slope.jsonl", "--dry-run"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    logs = []
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        logs += [(e["level"], e["message"]) for e in (d if isinstance(d, list) else d.get("entries", d.get("logs", [])) if isinstance(d, dict) else []) if isinstance(e, dict) and "message" in e]
    bad = p.returncode != 0
    passed = 0
    for level, m in logs:
        m = m.split(".kts] ")[-1]
        wrong = level == "ERROR" and "index.json" not in m
        bad |= wrong
        passed += "TEST Slope: PASS" in m
        if o.v or wrong or m.startswith(("SLOPE", "TEST", "Slope: seed", "Survival: player", "Survival: P")) or "last one standing" in m:
            print(level[0], m[:400])
    if p.returncode:
        print(p.stdout[-1200:], p.stderr[-400:])
    if o.metres and passed < len(o.seed.split(",")):
        bad = True
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
