#!/usr/bin/env python3
"""The sound effects of the scenes (CB-17): python3 Tools/sound_scenes.py put <out.jsonl> [Scene...], then skate batch . <out.jsonl>. Without scenes: every scene of the game.
The entity `Sounds` with a child for every sound Sounds.kts plays, and in the races the zone `Hush`, which keeps the engine's own snow sounds out (a script cannot turn them down)."""
import json
import os
import sys

RACES = ["Bluebird", "Greyrock", "Yellowpine", "Frostbite", "BunnyHill", "LastStanding", "CrashBang"]
LOOPS = {"glide": 6, "rush": 6, "carve": 6, "ice": 6, "avalanche": 18}          # the distance within which it is at full volume
SHOTS = {"land": 2, "land_big": 2, "throw": 2, "burst": 3, "hit": 2, "kick": 2, "tackle": 2, "crash": 2}       # how many variants there are
SHOUTS = [f"{w}_{k}" for w in ("banzai", "yahoo", "whoa", "laugh", "ouch") for k in (1, 2)]
SIGNALS = ["count", "go", "gate", "gate_missed", "place_up", "place_down", "refill", "warning", "finish", "medal_gold", "medal_silver", "medal_bronze", "medal_none"]
MENU = ["menu_move", "menu_choose", "menu_back", "menu_locked"]


def ops(scene, there):
    out = []
    def op(name, /, **args):
        out.append({"op": name, "args": {"scene": scene, **args}})
    def source(name, files, bus="SFX", near=None, priority=128, loops=False):
        files = [f"Assets/Sounds/{f}.wav" for f in files]
        op("entity.create", name=name, parent="Sounds")
        op("audio.addComponent", entity=f"Sounds/{name}", sound=files[0], bus=bus)
        fields = {"is3D": near is not None, "loops": loops, "playOnAwake": False, "priority": priority, "dopplerFactor": 0.0}
        if loops: fields |= {"volume": 0.0, "streamMode": "NEVER"}
        if near is not None: fields |= {"minDistance": near, "maxDistance": 200.0 if near > 10 else 70.0}
        if len(files) > 1: fields["clips"] = files
        op("audio.editComponent", entity=f"Sounds/{name}", fields=fields)
    for name in there: op("entity.delete", entity=name)
    op("entity.create", name="Sounds")
    op("component.add", entity="Sounds", type="ScriptComponent")
    op("script.setPath", entity="Sounds", path="Assets/Scripts/Sounds.kts")
    race = scene in RACES or scene.startswith("Test_") and "--menu" not in sys.argv
    op("script.editProperties", entity="Sounds", properties={"menu": str(not race).lower()})
    for m in MENU: source(m, [f"Effects/{m}"], "UI", None, 200)
    if not race: return out
    for name, near in LOOPS.items():
        if name != "avalanche" or scene in ("LastStanding", "CrashBang"): source(name, [f"Effects/{name}"], "SFX", near, 180, True)
    source("wind", ["Effects/wind"], "SFX", None, 150, True)
    for i in range(1, 5): source(f"ride.{i}", ["Effects/ride"], "SFX", 5, 90, True)
    for name, n in SHOTS.items():
        for i in (1, 2): source(f"{name}.{i}", [f"Effects/{name}_{k}" for k in range(1, n + 1)], "SFX", 7)
    for s in SHOUTS: source(s, [f"Voices/{s}"], "SFX", 7, 160)
    for s in SIGNALS: source(s, [f"Effects/{s}"], "SFX", None, 200)
    op("entity.create", name="Hush")
    op("component.add", entity="Hush", type="SurfaceZone")
    op("component.set", entity="Hush", component="SurfaceZone", fields={"surface": "glass_shards", "mode": "REPLACE", "falloff": 0.0, "priority": 100})        # it has no rolling, sliding or landing sound
    far = 50000 if "Standing" in scene else 4000
    op("entity.transform", entity="Hush", scale=f"{far},{far},{far}")
    return out


if __name__ == "__main__":
    if sys.argv[1:2] != ["put"]: sys.exit(__doc__)
    lines = []
    for scene in [a for a in sys.argv[3:] if not a.startswith("--")] or ["Title", *RACES]:
        with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
            there = [r["name"] for r in json.load(f)["children"] if r["name"] in ("Sounds", "Hush")]
        lines += ops(scene, there)
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    with open(sys.argv[2], "w", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in lines)
    print(len(lines), "operations")
