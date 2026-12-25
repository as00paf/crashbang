"""Rides mountains with the player's GT steering itself down the gate line (GtController's autosteer) and one way of
riding held all the way, and prints what came out (CB-9). Nothing is saved: the project files stay as they are.

Usage: python3 Tools/ride_test.py [--scenes A,B] [--styles tuck,coast,...] [--frames n] [--set name=value ...] [--jobs n] [-v]
  styles: coast, tuck, brake, hop (tuck and a hop every second), hold (tuck, and a full held jump every 1.5 s)
  --set sets a GtController property of the player's GT for the run
Exits 1 when a ride does not finish or a run logs an ERROR.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

RACES = ["Bluebird", "Greyrock", "Yellowpine", "Frostbite", "CrashBang"]


def timeline(style, frames):
    out = []
    if style in ("tuck", "hop", "hold"):
        out.append({"frame": 0, "action": "cb.tuck", "press": True})
    if style == "brake":
        out.append({"frame": 0, "action": "cb.brake", "press": True})
    if style == "hop":
        out += [{"frame": f, "action": "cb.jump", "tap": True} for f in range(240, frames, 60)]
    if style == "hold":
        for f in range(240, frames, 90):
            out += [{"frame": f, "action": "cb.jump", "press": True}, {"frame": f + 45, "action": "cb.jump", "press": False}]
    return sorted(out, key=lambda e: e["frame"])


def ride(o, scene):
    os.makedirs(".work", exist_ok=True)
    props = {"autosteer": "true", **dict(s.split("=") for s in o.set)}
    ops = [("script.editProperties", dict(scene=scene, entity="Player", properties=props)),
           ("entity.create", dict(scene=scene, name="RideProbe")),
           ("component.add", dict(scene=scene, entity="RideProbe", type="ScriptComponent")),
           ("script.setPath", dict(scene=scene, entity="RideProbe", path="Assets/Scripts/Tests/RideProbe.kts"))]
    if o.clear:
        ops.append(("entity.setEnabled", dict(scene=scene, entity="Obstacles", enabled=False)))
        ops += [("entity.setEnabled", dict(scene=scene, entity=f"Racer_{i}", enabled=False)) for i in range(1, 6)]
    styles = o.styles.split(",")
    for style in styles:
        ops.append(("scene.run", dict(scene=scene, frames=o.frames, input=json.dumps(timeline(style, o.frames)))))
    ops.append(("logs.list", dict(limit=60000)))
    path = f".work/ride-{scene}.jsonl"
    with open(path, "w") as f:
        for op, args in ops:
            f.write(json.dumps({"op": op, "args": args}) + "\n")
    return lambda: play(o, path, styles)


def play(o, path, styles):
    p = subprocess.run(["skate", "batch", ".", path, "--dry-run"], capture_output=True, text=True)
    logs = []
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line) or {}
        except ValueError:
            continue
        logs += [(e["level"], e["message"]) for e in (d if isinstance(d, list) else d.get("entries", d.get("logs", []))) if isinstance(e, dict) and "message" in e]
    rides = [m[m.index("RIDE ") + 5:] for _, m in logs if "RIDE " in m]
    errors = [m for level, m in logs if level == "ERROR"]
    out = [f"{level[0]} {m[-300:]}" for level, m in logs] if o.v else []
    out += [f"{style:6} {line}" for style, line in zip(styles if len(rides) == len(styles) else ["?"] * len(rides), rides)] + ["ERROR " + m[:400] for m in errors]
    ok = p.returncode == 0 and len(rides) == len(styles) and all("finished=true" in r for r in rides) and not errors
    if len(rides) != len(styles):
        out.append(f"{len(rides)} rides told of {len(styles)}: {p.stdout[-600:]} {p.stderr[-600:]}")
    print("\n".join(out), flush=True)
    return ok


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--scenes", default=",".join(RACES))
    a.add_argument("--styles", default="coast,tuck,brake,hop,hold")
    a.add_argument("--frames", type=int, default=6000)
    a.add_argument("--set", action="append", default=[])
    a.add_argument("--clear", action="store_true", help="no obstacles and rivals out of the way: what a style itself does")
    a.add_argument("-v", action="store_true")
    a.add_argument("--jobs", type=int, default=3, help="scenes at once; 1 on a computer short of memory")
    o = a.parse_args()
    with ThreadPoolExecutor(o.jobs) as pool:                    # dry runs: several at once write nothing
        ok = all(list(pool.map(lambda go: go(), [ride(o, scene) for scene in o.scenes.split(",")])))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


sys.exit(main())
