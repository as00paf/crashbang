#!/usr/bin/env python3
"""Whether the riders hold the steering (CB-16): the ride of Test_Riders (RidersTest.kts), stopped at the start (all five steerings), after a steal and after a fall; each
rider's hands must be on the grips of the GT they sit on. A script cannot see where a hand is, `scene.run --track` can.  python3 Tools/riders_test.py [frame ..]"""
import json
import math
import subprocess
import sys

RACERS = ["Player"] + [f"Racer_{i}" for i in range(1, 6)]
STOPS = {"at the start": 420, "after the steal": 1130, "after a fall": 2000}          # GO is at frame 180
NEAR = 0.03                                          # without the lead in Riders.kts it was 0.13 to 0.37 m


def main():
    ok = True
    stops = {f"frame {f}": int(f) for f in sys.argv[1:]} or STOPS
    with open(".work/hands.jsonl", "w", encoding="utf-8") as f:
        for frames in stops.values():
            track = ",".join(f"{r}/{p}" for r in RACERS for p in ("Rider/HandL", "Rider/HandR", "Grips/GripL", "Grips/GripR", "Grips", "Strut"))
            f.write(json.dumps({"op": "scene.run", "args": {"scene": "Test_Riders", "frames": frames, "track": track}}) + "\n")
    p = subprocess.run(["skate", "batch", ".", ".work/hands.jsonl", "--dry-run"], capture_output=True, text=True)
    runs = [json.loads(l)["tracked"] for l in p.stdout.splitlines() if '"tracked"' in l]
    if len(runs) != len(stops):
        sys.exit(p.stdout[-800:] + p.stderr[-800:])
    for when, at in zip(stops, runs):
        for r in RACERS:
            # Riders.kts holds the grips a frame's way ahead of the bar; the Strut turns about the same point and stays.
            ahead = [a - b for a, b in zip(at[f"{r}/Grips"], at[f"{r}/Strut"])]
            d = [math.dist(at[f"{r}/Rider/Hand{s}"], [g - a for g, a in zip(at[f"{r}/Grips/Grip{s}"], ahead)]) for s in "LR"]
            good = max(d) < NEAR
            ok &= good
            print(f"{'ok  ' if good else 'FAIL'} {r} {when}: hands {d[0]:.3f} and {d[1]:.3f} m from the grips")
    print("TEST Hands:", "PASS" if ok else "FAIL")
    sys.exit(not ok)


if __name__ == "__main__":
    main()
