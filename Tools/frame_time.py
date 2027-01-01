#!/usr/bin/env python3
"""The frame time of a race now against an older commit (CB-16). It works on two copies of the project outside the repo, so nothing here changes.
  python3 Tools/frame_time.py <empty folder under /mnt/c> <commit> [rides] [gear]          gear: all six riders in horns or crown with scarf, pack or cape (CB-45)
Bluebird Bowl in a real window of 1920 x 1200, vsync off, the player steering itself: the frames of the first 32 s, the two games in turns. A picture of each ride at 20 s.
Also how long the start stands still: the first frame, in which the scripts put the riders there. Builds on the same PC disturb all of it: compare the calmest ride too."""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys

SCENE, SECONDS = "Bluebird", 45
PROBE = """// Times the frames of the first 32 s of the race.
var last = 0L
var t = 0f
val all = ArrayList<Float>()

var told = false

fun onUpdate(ctx: ScriptContext, dt: Float) {
    val now = System.nanoTime()
    val ms = (now - last) / 1e6f
    last = now
    t += dt
    if (told || t < 5f || t > 37f) { if (t > 37f && !told) { told = true; all.sort()
        ctx.log.info("FRAMES n=${all.size} median=${all[all.size / 2]} slow=${all[all.size * 99 / 100]} long=${all.count { it > 16.7f }}") }; return }
    all.add(ms)
}
"""


def main():
    root, commit, rides = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 5
    if os.path.exists(root) and os.listdir(root):
        sys.exit(f"{root} is not empty")
    names = ("before", "now")
    for name in names:
        folder = os.path.join(root, name)
        if name == "now":
            shutil.copytree(".", folder, ignore=shutil.ignore_patterns(".git", ".work", ".skate", "Captures", "Builds", "docs", "tmp_*"))
        else:
            os.makedirs(folder)
            subprocess.run(f"git archive {commit} | tar -x -C '{folder}' --exclude=docs", shell=True, check=True)
        project = os.path.join(folder, "CrashBang.skateproject")
        with open(project, encoding="utf-8") as f:
            text = f.read()
        with open(project, "w", encoding="utf-8") as f:
            f.write(re.sub(r'"vsync": true', '"vsync": false', re.sub(r'"fullscreen": true', '"fullscreen": false', text)))
        with open(os.path.join(folder, "Assets/Scripts/FrameProbe.kts"), "w", encoding="utf-8") as f:
            f.write(PROBE)
        if "gear" in sys.argv:
            riders = os.path.join(folder, "Assets/Scripts/Riders.kts")
            with open(riders, encoding="utf-8") as f:
                text = f.read()
            for old, new in (('"helmet" to 1 + hats[n % hats.size]', '"helmet" to 1 + hats[n % hats.size], "hat" to 2 + n % 2, "gear" to 1 + n % 3'),
                             ('fun mine(ctx: ScriptContext) = ctx.saves.data["looks"] as? Map<*, *>', 'fun mine(ctx: ScriptContext): Map<*, *>? = mapOf("hat" to 2, "gear" to 2)')):
                if old not in text:
                    sys.exit(f"{name}: Riders.kts has changed, no {old}")
                text = text.replace(old, new)
            with open(riders, "w", encoding="utf-8") as f:
                f.write(text)
        ops = [("script.editProperties", {"entity": "Player", "properties": {"autosteer": "true"}}), ("entity.create", {"name": "FrameProbe"}),
               ("component.add", {"entity": "FrameProbe", "type": "ScriptComponent"}), ("script.setPath", {"entity": "FrameProbe", "path": "Assets/Scripts/FrameProbe.kts"})]
        with open(os.path.join(folder, "ops.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps({"op": op, "args": {"scene": SCENE, **args}}) + "\n" for op, args in ops)
        p = subprocess.run(["skate", "batch", ".", "ops.jsonl"], capture_output=True, text=True, cwd=folder)
        if p.returncode:
            sys.exit((p.stdout + p.stderr)[-1500:])
    got = {n: [] for n in names}
    for ride in range(rides):
        for name in (names if ride % 2 == 0 else names[::-1]):
            folder = os.path.join(root, name)
            out = subprocess.run(["skate", "op", "project.play", ".", "--scene", SCENE, "--seconds", str(SECONDS), "--width", "1920", "--height", "1200", "--shotAt", "20", "--out", f"play-{ride}"],
                                 capture_output=True, text=True, cwd=folder)
            text = out.stdout + out.stderr
            for d, _, files in os.walk(os.path.join(folder, f"play-{ride}")):
                for f in files:
                    if f.endswith((".log", ".txt", ".json", ".jsonl")):
                        with open(os.path.join(d, f), encoding="utf-8", errors="replace") as h:
                            text += h.read()
            m = re.search(r"FRAMES n=(\d+) median=([\d.]+) slow=([\d.]+) long=(\d+)", text)
            first = -1.0
            for d, _, files in os.walk(os.path.join(folder, f"play-{ride}")):
                if "frame-times.txt" in files:
                    with open(os.path.join(d, "frame-times.txt")) as h:
                        first = float(h.readline().split()[-1])
            print(ride + 1, name, m.groups() if m else text[-1500:], "first frame %.0f ms" % first, flush=True)
            if m:
                got[name].append([float(q) for q in m.groups()] + [first])
    for name, q in got.items():
        if q:
            print(name, "middle ride: median %.2f ms, slowest 1 in 100 %.2f ms, frames over 16.7 ms %d" % (statistics.median(r[1] for r in q), statistics.median(r[2] for r in q), sum(r[3] for r in q)))
            print(name, "calmest ride: median %.2f ms, slowest 1 in 100 %.2f ms, over 16.7 ms %d; first frame %.0f ms (middle %.0f)" % (min(r[1] for r in q), min(r[2] for r in q), min(r[3] for r in q), min(r[4] for r in q), statistics.median(r[4] for r in q)))


if __name__ == "__main__":
    main()
