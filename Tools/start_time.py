#!/usr/bin/env python3
"""How a race starts in the exported game, now against an older commit (CB-44). It works on two copies of the project outside the repo.
  python3 Tools/start_time.py <empty folder under /mnt/c> <commit> [runs] [seconds in the menu before Play]
A window of 1920 x 1200, vsync off, a new profile with Bluebird Bowl open: Play, Mountain Cup, Bluebird Bowl, in turns. For each run: from the press to the first frame of the race, how long that
frame and the longest after it (up to GO + 2 s) stood still, and the frames over 8 ms in the Title from its first second on (what is loaded ahead is loaded there)."""
import json
import os
import re
import shutil
import statistics
import subprocess
import sys

PROBE = """// Times the frames of the Title and of the start of a race.
var last = 0L
var t = 0f
var n = 0
var first = 0f
var told = false
var go = -1f
val all = ArrayList<Pair<Float, Float>>()

fun tell(ctx: ScriptContext, what: String, from: Float) {
    val q = all.filter { it.first >= from }
    val ms = q.map { it.second }.sorted()
    if (ms.isEmpty()) return
    ctx.log.info("START $what n=${ms.size} median=%.2f longest=%.1f over8=${ms.count { it > 8f }} over16=${ms.count { it > 16.7f }} worst=${q.sortedByDescending { it.second }.take(8).joinToString(",") { "%.0f@%.1f".format(it.second, it.first) }}".format(ms[ms.size / 2], ms.last()))
}

onCreate { ctx ->
    if (ctx.scene.name == "Title") {
        ctx.saves.data["unlocked"] = arrayListOf("bluebird")
        ctx.events.on("music.leave") { _ -> ctx.saves.data["probe"] = System.nanoTime().toString(); tell(ctx, "title", 1f) }
    } else {
        last = ctx.saves.data["probe"].toString().toLong()
        ctx.events.on("race.countdown") { c -> if (c == 0) go = t }
    }
}

onUpdate { ctx, dt ->
    val now = System.nanoTime()
    val ms = if (last == 0L) 0f else (now - last) / 1e6f
    last = now
    t += dt
    n++
    if (ctx.scene.name == "Title") { if (n > 1) all.add(t to ms); return@onUpdate }
    if (n == 1) first = ms else all.add(t to ms)
    if (!told && go >= 0f && t > go + 2f) {
        told = true
        ctx.log.info("START press_to_first_frame=%.0f".format(first))
        tell(ctx, "race", 0f)
    }
}
"""


def main():
    root, commit, runs, wait = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 3, float(sys.argv[4]) if len(sys.argv) > 4 else 15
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
        with open(os.path.join(folder, "Assets/Scripts/StartProbe.kts"), "w", encoding="utf-8") as f:
            f.write(PROBE)
        with open(os.path.join(folder, "ops.jsonl"), "w", encoding="utf-8") as f:
            for scene in ("Title", "Bluebird"):
                for op, args in (("entity.create", {"name": "StartProbe"}), ("component.add", {"entity": "StartProbe", "type": "ScriptComponent"}),
                                 ("script.setPath", {"entity": "StartProbe", "path": "Assets/Scripts/StartProbe.kts"})):
                    f.write(json.dumps({"op": op, "args": {"scene": scene, **args}}) + "\n")
        with open(os.path.join(folder, "press.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps({"t": wait + .5 * i, "action": "ui.confirm", "tap": True}) + "\n" for i in range(3))
        for command in (["skate", "batch", ".", "ops.jsonl"], ["skate", "op", "project.export", ".", "--target", "WINDOWS", "--launcher", "JAR"]):
            p = subprocess.run(command, capture_output=True, text=True, cwd=folder)
            if p.returncode:
                sys.exit((p.stdout + p.stderr)[-1500:])
    got = {n: [] for n in names}
    for run in range(runs):
        for name in (names if run % 2 == 0 else names[::-1]):
            folder = os.path.join(root, name)
            out = subprocess.run(["skate", "op", "project.play", ".", "--build", "Builds", "--seconds", str(wait + 25), "--width", "1920", "--height", "1200", "--input", "press.jsonl",
                                  "--shotAt", f"{wait + 6}", "--out", f"play-{run}"], capture_output=True, text=True, cwd=folder)
            text = out.stdout + out.stderr
            for d, _, files in os.walk(os.path.join(folder, f"play-{run}")):
                for f in files:
                    if f.endswith((".log", ".txt", ".json", ".jsonl")):
                        with open(os.path.join(d, f), encoding="utf-8", errors="replace") as h:
                            text += h.read()
            first = re.search(r"START press_to_first_frame=(\d+)", text)
            rows = {k: m for k, m in re.findall(r"START (title|race) (n=[^\n\"]*)", text)}
            print(run + 1, name, f"press to first frame {first[1]} ms" if first else text[-1500:], flush=True)
            for k, m in rows.items():
                print("   ", k, m, flush=True)
            if first and "race" in rows:
                num = lambda key, k: float(re.search(rf"{key}=([\d.]+)", rows[k])[1])
                got[name].append([float(first[1]), num("longest", "race"), num("over8", "race"), num("longest", "title"), num("over8", "title")])
    for name, q in got.items():
        if q:
            m = [statistics.median(r[i] for r in q) for i in range(5)]
            print(name, "middle run: press to first frame %.0f ms, longest frame of the start %.0f ms, %d over 8 ms; in the Title longest %.0f ms, %d over 8 ms" % tuple(m))


if __name__ == "__main__":
    main()
