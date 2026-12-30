"""Measures the balance of the mountains (CB-13): whole races of the player against the five AI racers, headless, with three
stand-ins for a person, and prints a table per mountain: times, falls, attacks, how near the rivals stay, which medals and places
come out. Nothing is saved: the project files stay as they are.

Usage: python3 Tools/balance_test.py [--scenes A,B] [--levels new,fair,good] [--seeds n] [--solo] [--set Entity.name=value ...] [--json file] [--read file]
  The stand-ins steer themselves down the gate line and brake for a gate they would miss (GtController's autosteer and aiBrake):
    new   never tucks, rides 5 m left or right of the line, throws a snowball now and then
    fair  tucks two seconds in three, 2.5 m of the line, throws and kicks
    good  tucks all the way, 1 m of the line, throws and kicks more
  --seeds: races per stand-in, each with other dice for the rivals. --solo: the rivals out of the way (Time Trial). --set: a script property for these runs; Racer_*.name sets it on all five
Exits 1 when a race does not end or a run logs an ERROR.
"""
import argparse
import json
import os
import statistics as st
import subprocess
import sys

RACES = ["Bluebird", "Greyrock", "Yellowpine", "Frostbite", "CrashBang"]
LEVELS = {k: {"aiNoise": n, "aiBrake": "true"} for k, n in (("new", "0.5"), ("fair", "0.25"), ("good", "0.1"))}
AI = [f"Racer_{i}" for i in range(1, 6)]


def timeline(level, frames, seed):
    out = []

    def tap(action, every):
        out.extend({"frame": f + 13 * seed, "action": action, "tap": True} for f in range(420, frames - 400, every))
    if level == "fair":
        for f in range(200, frames - 200, 180):
            out += [{"frame": f, "action": "cb.tuck", "press": True}, {"frame": f + 120, "action": "cb.tuck", "press": False}]
    if level == "good":
        out.append({"frame": 0, "action": "cb.tuck", "press": True})
    tap("cb.throw", {"new": 600, "fair": 420, "good": 300}[level])
    if level != "new":
        tap("cb.kick", {"fair": 240, "good": 120}[level])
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
    for root in json.load(open(path, encoding="utf-8"))["children"]:
        walk(root)
    return out


def play(o, scene):
    """The races of one mountain in one session: [(level, BALANCE json)], errors."""
    have = scripts(f"Scenes/{scene}.scene")
    ops = [("entity.create", dict(scene=scene, name="BalanceProbe")),
           ("component.add", dict(scene=scene, entity="BalanceProbe", type="ScriptComponent")),
           ("script.setPath", dict(scene=scene, entity="BalanceProbe", path="Assets/Scripts/Tests/BalanceProbe.kts"))]
    changed = {}
    for s in o.set:
        entity, rest = s.split(".", 1)
        name, value = rest.split("=")
        for e in AI if entity == "Racer_*" else [entity]:
            changed.setdefault(e, dict(have[e]))[name] = value
    if o.solo:
        for e in ("RaceManager", "Brawl", "Snowballs", "Avalanche"):
            if e in have:
                changed.setdefault(e, dict(have[e]))["racers"] = "Player"
        ops += [("entity.delete", dict(scene=scene, entity=e)) for e in AI]
    ops += [("script.editProperties", dict(scene=scene, entity=e, properties=p)) for e, p in changed.items() if e != "Player"]
    runs = []
    for level in o.levels.split(","):
        ops.append(("script.editProperties", dict(scene=scene, entity="Player", properties={**have["Player"], "autosteer": "true", **LEVELS[level], **changed.get("Player", {})})))
        for seed in range(1, o.seeds + 1):
            runs.append(level)
            ops.append(("script.editProperties", dict(scene=scene, entity="BalanceProbe", properties={"race": str(1000 + seed)})))
            ops.append(("scene.run", dict(scene=scene, frames=o.frames, input=json.dumps(timeline(level, o.frames, seed)))))
    ops.append(("logs.list", dict(limit=60000)))
    os.makedirs(".work", exist_ok=True)
    path = f".work/balance-{scene}-{o.levels.replace(',', '-')}.jsonl"          # so that levels can run side by side
    with open(path, "w") as f:
        for op, args in ops:
            f.write(json.dumps({"op": op, "args": args}) + "\n")
    p = subprocess.run(["skate", "batch", ".", path, "--dry-run"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    races, errors = [], []
    for line in p.stdout.splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        for e in d if isinstance(d, list) else (d or {}).get("entries", (d or {}).get("logs", [])) if isinstance(d, (dict, list)) else []:
            if isinstance(e, dict) and "message" in e:
                if "BALANCE " in e["message"]:
                    races.append(json.loads(e["message"].split("BALANCE ")[1]))
                if o.v or e["level"] == "ERROR":
                    (errors if e["level"] == "ERROR" else []).append(e["message"][:300])
                    if o.v:
                        print(e["level"][0], e["message"].split(".kts] ")[-1][:240])
    if p.returncode or len(races) != len(runs):
        errors.append(f"{len(races)} races told of {len(runs)}: {p.stderr[-600:]}")
    return list(zip(runs, races)), errors


def spread(xs):
    xs = sorted(xs)
    return f"{xs[0]:.1f} / {st.median(xs):.1f} / {xs[-1]:.1f}" if xs else "-"


def table(o, scene, races):
    medals = {k: float(v) for k, v in {"gold": 31, "silver": 35, "bronze": 45, **{k: v for k, v in scripts(f"Scenes/{scene}.scene")["RaceManager"].items() if k in ("gold", "silver", "bronze")}}.items()}
    print(f"\n### {scene}   medals {medals['gold']:g} / {medals['silver']:g} / {medals['bronze']:g} s")
    names = [] if o.solo else AI
    for level in o.levels.split(","):
        rs = [r for lv, r in races if lv == level]
        if not rs:
            continue
        me = [r["racers"]["Player"] for r in rs]
        totals = [m["total"] for m in me if m["ride"] >= 0]
        got = ["gold" if t <= medals["gold"] else "silver" if t <= medals["silver"] else "bronze" if t <= medals["bronze"] else "none" for t in totals]
        line = f"{level:5} total {spread(totals)} | ride {spread([m['ride'] for m in me])} | falls {st.mean(m['falls'] for m in me):.1f} missed {st.mean(m['missed'] for m in me):.1f} | " + \
            " ".join(f"{k} {got.count(k)}" for k in ("gold", "silver", "bronze", "none") if k in got)
        if names:
            places = [1 + sum(0 <= r["racers"][n]["total"] < r["racers"]["Player"]["total"] for n in names) for r in rs]
            line += f" | places {''.join(map(str, places))} | rival within 25 m {st.mean(r['near'] for r in rs):.0%}, nearest {st.mean(r['gap'] for r in rs):.0f} m"
            line += " | took: " + ", ".join(f"{what} {st.mean(m[k] for m in me):.1f}" for k, what in (("balls", "balls"), ("kicks", "kicks"), ("stolen", "steals"), ("avalanche", "avalanche")))
        print(line)
    for n in names:
        rs = [r["racers"][n] for _, r in races]
        print(f"  {n} total {spread([r['total'] for r in rs if r['ride'] >= 0])} | ride {spread([r['ride'] for r in rs if r['ride'] >= 0])} | " + ", ".join(
            f"{k} {st.mean(r[k] for r in rs):.1f}" for k in ("falls", "missed", "resets", "hops", "bonus", "thrown", "ballsHit", "kicksHit", "steals", "takes", "landed", "avalanche"))
            + (f" | {sum(r['ride'] < 0 for r in rs)} NOT IN" if any(r["ride"] < 0 for r in rs) else ""))
    if names:
        every = [[r["racers"][n]["total"] for n in names if r["racers"][n]["ride"] >= 0] for _, r in races]
        print("  best AI", spread([min(x) for x in every if x]), "| third", spread([sorted(x)[2] for x in every if len(x) > 2]), "| last", spread([max(x) for x in every if x]))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--scenes", default=",".join(RACES))
    a.add_argument("--levels", default="new,fair,good")
    a.add_argument("--seeds", type=int, default=4)
    a.add_argument("--frames", type=int, default=5800)
    a.add_argument("--solo", action="store_true")
    a.add_argument("--set", action="append", default=[])
    a.add_argument("--json", help="also write every race there")
    a.add_argument("--read", help="play nothing: the tables of the races in this file (--json), with the medal times of today")
    a.add_argument("-v", action="store_true")
    o = a.parse_args()
    bad, out = False, {}
    for scene in o.scenes.split(","):               # one after the other: a computer short of memory cannot take more
        races, errors = play(o, scene) if not o.read else (json.load(open(o.read))[scene], [])
        out[scene] = races
        table(o, scene, races)
        late = sum(any(x["ride"] < 0 for x in r["racers"].values()) for _, r in races)
        if late:
            errors.append(f"{late} races with a racer who never came in")
        for e in errors:
            print("  ERROR", e)
        bad |= bool(errors)
        sys.stdout.flush()
    if o.json:
        json.dump(out, open(o.json, "w"))
    print("FAIL" if bad else "PASS")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
