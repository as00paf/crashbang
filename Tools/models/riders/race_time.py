#!/usr/bin/env python3
"""Frame time of a race with six finished riders against today's box riders (CB-33; since CB-37 with Mel, Tina, Dave and Alex on the five sleds). It works on two copies of the project outside the repo, so nothing here changes.
  python3 Tools/models/riders/race_time.py <empty folder under /mnt/c> [rides]
Bluebird Bowl in a real window of 1920 x 1200, vsync off, the player steering itself: the frames of the first 32 s of the race, the two games in turns, each ride once the PC is quiet, or after WAIT minutes (20).
Each of the six riders has materials and textures of their own, the hands' IK and the game's controller."""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as s

SCENE, SECONDS = "Bluebird", 45
GAMES = ("box", "kids", "alex")                                                       # today's box riders, the crew, six times Alex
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


def skate(*args, cwd=None):
    p = subprocess.run(["skate", *args], capture_output=True, text=True, cwd=cwd)
    if p.returncode:
        sys.exit((p.stdout + p.stderr)[-1500:])
    return p.stdout


def run_ops(folder, b):
    b.write(os.path.join(folder, "ops.jsonl"))
    skate("batch", ".", "ops.jsonl", cwd=folder)


def busy(samples=3):
    """How busy the PC is, in percent: the busiest of a few samples of two seconds."""
    p = subprocess.run(["powershell.exe", "-NoProfile", "-Command", f"(Get-Counter '\\Processor(_Total)\\% Processor Time' -SampleInterval 2 -MaxSamples {samples}).CounterSamples.CookedValue | % {{[int]$_}}"], capture_output=True, text=True)
    return max(int(q) for q in p.stdout.split())


def wait_quiet(limit=20, minutes=float(os.environ.get("WAIT", 20))):
    """Waits until nothing else keeps the PC busy; other work doubles the times."""
    end = time.time() + minutes * 60
    while (now := busy()) > limit and time.time() < end:
        time.sleep(5)
    return now


def six(b, folder, only=None):
    """Six riders in place of the boxes, each with files of their own; `only`: all six the same kid."""
    art = os.path.join(folder, s.ART)
    for i, (gt, kid) in enumerate(s.CAST.items()):
        kid = only or kid
        s.seat(b, gt, kid)
        parts = [""] + [f"_{q}" for q in (s.KIDS[kid]["hat"] if kid in s.KIDS else ("hat", "hair_hat")) if q != "lenses"]
        for part in parts:
            for end in ("", "_relief", "_shine"):
                shutil.copyfile(f"{art}{kid}{part}{end}.png", f"{art}k{i}{part}{end}.png")
            path = f"{s.MATS}k{i}{part}.skmat"
            s.c.material(b, path, f"k{i}{part}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
            b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{s.ART}k{i}{part}.png", "normal": f"{s.ART}k{i}{part}_relief.png", "metallicRoughness": f"{s.ART}k{i}{part}_shine.png"}
            b.op("material.assign", entity=f"{gt}/{gt}_Rider" + (f"/{gt}_Rider{part}" if part else ""), kind="link", path=path)
        n = len(b.ops)
        clips = s.game_controller(b, False, s.shape_of(gt))
        del b.ops[n:]
        for m in clips[1:]:
            b.op("animation.apply", entity=f"{gt}/{gt}_Rider", animation=f"{s.CLIPS}{m}.skanim")
        b.op("animation.setController", entity=f"{gt}/{gt}_Rider", controller=f"{s.CLIPS}{s.on_sled(s.shape_of(gt))[1]}.controller.json")


def main():
    root, rides = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5
    for name in os.listdir(root):
        if not os.path.exists(os.path.join(root, name, "ops.jsonl")):
            sys.exit(f"{root} is not empty")
    s.c.SCENE = SCENE
    for name in GAMES:
        folder = os.path.join(root, name)
        if os.path.exists(folder):                                                   # from an earlier run
            continue
        shutil.copytree(".", folder, ignore=shutil.ignore_patterns(".git", ".work", ".skate", "Captures", "Builds", "docs", "tmp_*"))
        project = os.path.join(folder, "CrashBang.skateproject")
        with open(project, encoding="utf-8") as f:
            text = f.read()
        with open(project, "w", encoding="utf-8") as f:
            f.write(re.sub(r'"vsync": true', '"vsync": false', re.sub(r'"fullscreen": true', '"fullscreen": false', text)))
        with open(os.path.join(folder, "Assets/Scripts/FrameProbe.kts"), "w", encoding="utf-8") as f:
            f.write(PROBE)
        b = s.c.Batch()
        b.op("script.editProperties", entity="Player", properties={"autosteer": "true"})
        b.op("entity.create", name="FrameProbe")
        b.op("component.add", entity="FrameProbe", type="ScriptComponent")
        b.op("script.setPath", entity="FrameProbe", path="Assets/Scripts/FrameProbe.kts")
        if name != "box":
            six(b, folder, "alex" if name == "alex" else None)
        run_ops(folder, b)
    got = {name: [] for name in GAMES}
    for ride in range(rides):
        for name in GAMES[ride % 3:] + GAMES[:ride % 3]:
            folder = os.path.join(root, name)
            before = wait_quiet()
            out = subprocess.run(["skate", "op", "project.play", ".", "--scene", SCENE, "--seconds", str(SECONDS), "--width", "1920", "--height", "1200", "--shotAt", "20", "--out", f"play-{ride}"],
                                 capture_output=True, text=True, cwd=folder)
            text = out.stdout + out.stderr
            for d, _, files in os.walk(os.path.join(folder, f"play-{ride}")):
                for f in files:
                    if f.endswith((".log", ".txt", ".json", ".jsonl")):
                        with open(os.path.join(d, f), encoding="utf-8", errors="replace") as h:
                            text += h.read()
            m = re.search(r"FRAMES n=(\d+) median=([\d.]+) slow=([\d.]+) long=(\d+)", text)
            print(ride + 1, name, f"busy {before} % before, {busy()} % after", m.groups() if m else text[-1500:], flush=True)
            if m:
                got[name].append([float(q) for q in m.groups()])
    for name, q in got.items():
        if q:
            print(name, "quietest ride: median %.2f ms, slowest 1 in 100 %.2f ms" % (min(r[1] for r in q), min(r[2] for r in q)))        # other work on the PC only ever adds time
            print(name, "middle ride: median %.2f ms, slowest 1 in 100 %.2f ms, frames over 16.7 ms %d" % (statistics.median(r[1] for r in q), statistics.median(r[2] for r in q), sum(r[3] for r in q)))


if __name__ == "__main__":
    main()
