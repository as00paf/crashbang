#!/usr/bin/env python3
"""The music of the scenes (CB-17): python3 Tools/music_scenes.py put <out.jsonl> [Scene...], then skate batch . <out.jsonl>. Without scenes: every scene of the game."""
import json
import os
import sys

DAY, NIGHT, MENU = ["day_1", "day_2"], ["night_1", "night_2"], ["menu"]
SCENES = {"Title": MENU, "Bluebird": DAY, "Greyrock": DAY, "Yellowpine": DAY, "Frostbite": DAY, "BunnyHill": DAY, "LastStanding": DAY, "CrashBang": NIGHT}


def ops(scene, takes, there=False):
    out = []
    def op(name, /, **args):
        out.append({"op": name, "args": {"scene": scene, **args}})
    if there:
        op("entity.delete", entity="Music")
    op("entity.create", name="Music")
    op("component.add", entity="Music", type="ScriptComponent")
    op("script.setPath", entity="Music", path="Assets/Scripts/Music.kts")
    op("script.editProperties", entity="Music", properties={"song": takes[0].split("_")[0]})
    for take in takes:
        op("entity.create", name=take, parent="Music")
        op("audio.addComponent", entity=f"Music/{take}", sound=f"Assets/Sounds/Music/{take}.ogg", bus="MUSIC")
        op("audio.editComponent", entity=f"Music/{take}", fields={"is3D": False, "loops": True, "playOnAwake": False, "volume": 0.0, "priority": 250, "keepAcrossScenes": True,
                                                                     "pausedVolume": 1.0 if takes is MENU else 0.5})
    return out


if __name__ == "__main__":
    if sys.argv[1:2] != ["put"]:
        sys.exit(__doc__)
    lines = []
    for scene in sys.argv[3:] or SCENES:
        with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
            there = any(r["name"] == "Music" for r in json.load(f)["children"])
        lines += ops(scene, SCENES.get(scene, DAY), there)
    os.makedirs(os.path.dirname(sys.argv[2]) or ".", exist_ok=True)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        f.writelines(json.dumps(x) + "\n" for x in lines)
    print(len(lines), "operations")
