#!/usr/bin/env python3
"""Frame time of a race with six finished riders against today's box riders (CB-33). It works on two copies of the project outside the repo, so nothing here changes.
  python3 Tools/models/riders/race_time.py <empty folder under /mnt/c> [rides]
Bluebird Bowl in a real window of 1920 x 1200, vsync off, the player steering itself: the frames of the first 32 s of the race, the two games in turns.
Each of the six riders has materials and textures of their own, the hands' IK and the game's controller."""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as s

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


def skate(*args, cwd=None):
    p = subprocess.run(["skate", *args], capture_output=True, text=True, cwd=cwd)
    if p.returncode:
        sys.exit((p.stdout + p.stderr)[-1500:])
    return p.stdout


def run_ops(folder, b):
    b.write(os.path.join(folder, "ops.jsonl"))
    skate("batch", ".", "ops.jsonl", cwd=folder)


def six(b, folder):
    """Six riders in place of the boxes, each with files of their own."""
    art = os.path.join(folder, s.ART)
    for i, gt in enumerate(("Player", *(f"Racer_{k}" for k in range(1, 6)))):
        look, hat = ("alex", "hat") if i % 2 == 0 else ("stand_in", "hair")
        parts = {"": "alex", f"_{hat}": f"alex_{hat}"} | ({"_hair_hat": "alex_hair_hat"} if hat == "hat" else {})
        for old in ("Rider", "Helmet"):
            b.op("entity.transform", entity=f"{gt}/{old}", scale="0.001,0.001,0.001")
        s.rider(b, f"{gt}_Rider", gt, (0, s.c.SNOW_Y, s.c.SLED_Z), look, "ride", hat)
        for part, maps in parts.items():
            for new, old in ((f"k{i}{part}.png", f"{look}{part}.png"), (f"k{i}{part}_relief.png", f"{maps}_relief.png"), (f"k{i}{part}_shine.png", f"{maps}_shine.png")):
                shutil.copyfile(art + old, art + new)
            path = f"{s.MATS}k{i}{part}.skmat"
            s.c.material(b, path, f"k{i}{part}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
            b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{s.ART}k{i}{part}.png", "normal": f"{s.ART}k{i}{part}_relief.png", "metallicRoughness": f"{s.ART}k{i}{part}_shine.png"}
            b.op("material.assign", entity=f"{gt}/{gt}_Rider" + (f"/{gt}_Rider{part}" if part else ""), kind="link", path=path)
        s.hold(b, gt, f"{gt}/{gt}_Rider", "Classic")
        n = len(b.ops)
        clips = s.game_controller(b, False)
        del b.ops[n:]
        for m in clips[1:]:
            b.op("animation.apply", entity=f"{gt}/{gt}_Rider", animation=f"{s.CLIPS}{m}.skanim")
        b.op("animation.setController", entity=f"{gt}/{gt}_Rider", controller=f"{s.CLIPS}rider_pilot.controller.json")


def main():
    root, rides = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 5
    if os.path.exists(root) and os.listdir(root):
        sys.exit(f"{root} is not empty")
    s.c.SCENE = SCENE
    for name in ("box", "kids"):
        folder = os.path.join(root, name)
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
        if name == "kids":
            six(b, folder)
        run_ops(folder, b)
    got = {"box": [], "kids": []}
    for ride in range(rides):
        for name in (("box", "kids") if ride % 2 == 0 else ("kids", "box")):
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
            print(ride + 1, name, m.groups() if m else text[-1500:], flush=True)
            if m:
                got[name].append([float(q) for q in m.groups()])
    for name, q in got.items():
        if q:
            print(name, "middle ride: median %.2f ms, slowest 1 in 100 %.2f ms, frames over 16.7 ms %d" % (statistics.median(r[1] for r in q), statistics.median(r[2] for r in q), sum(r[3] for r in q)))


if __name__ == "__main__":
    main()
