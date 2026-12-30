"""Replays a scene file saved by an older engine as skate operations (CB-7): the engine refuses files of an older format
("Recreate it"), so the scene is made again with entity.create / component.add / component.set. Only reads the old file.

Usage: python3 Tools/replay_scene.py <old.scene> <out.jsonl> [--as <Scene>] [--only <Root,Root...>]
  --as: the scene to make (default: the file's name), so this also copies a scene under another name
  --only: just these root objects, added to a scene that exists (Title's GT and stage come from Garage)
Then:  skate batch . <out.jsonl>        (without --only: the project must have no scene of that name)
"""
import argparse
import glob
import json


def asset_paths():
    """GUID -> project path: new scenes name project assets by GUID, material.assign wants a path."""
    paths = {}
    for meta in glob.glob("Assets/**/*.meta", recursive=True):
        with open(meta) as f:
            paths[json.load(f).get("guid")] = meta[:-len(".meta")].replace("\\", "/")
    return paths


ASSETS = asset_paths()

FLAGS = (("isEnabled", "entity.setEnabled", "enabled"), ("isVisible", "entity.setVisible", "visible"),
         ("isLocked", "entity.setLocked", "locked"))
NEW_SCENE = ("Sun", "Camera")          # what scene.create puts in a new scene


# Fields older scenes hold and the engine no longer has (the install of 2026-12-29, CB-28); 1 everywhere, its default.
GONE = {"DayNightCycleComponent": {"shadowIntensity"}}


def replay(old, scene, only=None):
    ops = []

    def op(op_id, **args):
        ops.append({"op": op_id, "args": {"scene": scene, **args}})

    def component(entity, c, have):
        at = {"entity": entity} if entity else {}
        kind = c["type"].split(".")[-1]
        if kind not in have:
            op("component.add", type=kind, **at)
        fields = {k: v for k, v in c.items() if k not in ("type", "enabled", "name") and k not in GONE.get(kind, ())}
        material = fields.pop("material", None) if kind == "RenderComponent" else None
        link = fields.pop("materialPath", None) if kind == "RenderComponent" else None
        link = ASSETS.get(link, link)
        if fields:
            op("component.set", component=kind, fields=fields, **at)
        # component.set cannot decode RenderComponent.material (engine gap, CB-7): the material operations can.
        if material or link:                                         # newer scenes keep only the link
            op("material.assign", kind="override", **at)
        if link and not link.startswith("engine:"):
            op("material.assign", kind="load", path=link, **at)      # its values, then the link to the file
        elif material and material["baseColorTexture"]:              # crate, barrel, the engine's rock
            color = material["baseColor"]
            op("material.edit", values={"baseColorTexture": material["baseColorTexture"]["filePath"],
                                        "baseColor": [color[k] for k in "xyzw"], "surface": material["surface"],
                                        "roughness": material["roughnessFactor"]}, **at)
        if link:
            op("material.assign", kind="link", path=link, **at)
        if not c["enabled"]:
            op("component.setEnabled", component=kind, enabled=False, **at)
        if c["name"] != kind:
            print(f"note: {scene}/{entity}: component {kind} is named {c['name']}")

    def entity(e, parent):
        path = f"{parent}/{e['name']}" if parent else e["name"]
        op("entity.create", name=e["name"], **({"parent": parent} if parent else {}))
        kinds = [c["type"].split(".")[-1] for c in e["components"]]
        if len(set(kinds)) != len(kinds):
            raise SystemExit(f"{scene}/{path}: two components of one type")
        if e.get("tag") or e.get("layer"):          # layer 0 is not written since CB-20
            raise SystemExit(f"{scene}/{path}: tag or layer set")
        for c in e["components"]:
            component(path, c, {"Transform"})
        if "Transform" not in kinds:
            op("component.remove", entity=path, component="Transform")
        names = [c["name"] for c in e["children"]]
        if len(set(names)) != len(names):
            raise SystemExit(f"{scene}/{path}: two children of one name")
        for c in e["children"]:
            entity(c, path)
        for flag, name, arg in FLAGS:
            if e[flag] != (flag != "isLocked"):
                op(name, entity=path, **{arg: e[flag]})

    if not only:
        ops.append({"op": "scene.create", "args": {"name": scene}})
        if scene.startswith("Test_"):          # exports leave it out (CB-26)
            ops.append({"op": "project.setSceneTest", "args": {"scene": scene, "test": True}})
        for name in NEW_SCENE:
            op("entity.delete", entity=name)
        for c in old["components"]:
            component(None, c, {"EnvironmentComponent", "DayNightCycleComponent"})
    for e in old["children"]:
        if not only or e["name"] in only:
            entity(e, None)
    return ops


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("old")
    args.add_argument("out")
    args.add_argument("--as", dest="scene")
    args.add_argument("--only")
    args = args.parse_args()
    with open(args.old) as f:
        source = json.load(f)
    result = replay(source, args.scene or source["name"], args.only and args.only.split(","))
    with open(args.out, "w") as f:
        for o in result:
            f.write(json.dumps(o) + "\n")
    print(f"{len(result)} operations")
