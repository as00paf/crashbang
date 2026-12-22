"""Replays a scene file saved by an older engine as skate operations (CB-7): the engine refuses files of an older format
("Recreate it"), so the scene is made again with entity.create / component.add / component.set. Only reads the old file.

Usage: python3 Tools/replay_scene.py <old.scene> <out.jsonl> [--test]
Then:  skate batch . <out.jsonl>        (in a project that has no scene of that name)
"""
import json
import sys

FLAGS = (("isEnabled", "entity.setEnabled", "enabled"), ("isVisible", "entity.setVisible", "visible"),
         ("isLocked", "entity.setLocked", "locked"))
NEW_SCENE = ("Sun", "Camera")          # what scene.create puts in a new scene


def replay(old, test=False):
    scene = old["name"]
    ops, flags = [], []

    def op(op_id, **args):
        ops.append({"op": op_id, "args": {"scene": scene, **args}})

    def component(entity, c, have):
        at = {"entity": entity} if entity else {}
        kind = c["type"].split(".")[-1]
        if kind not in have:
            op("component.add", type=kind, **at)
        fields = {k: v for k, v in c.items() if k not in ("type", "enabled", "name")}
        material = fields.pop("material", None) if kind == "RenderComponent" else None
        link = fields.pop("materialPath", None) if kind == "RenderComponent" else None
        if fields:
            op("component.set", component=kind, fields=fields, **at)
        # component.set cannot decode RenderComponent.material (engine gap, CB-7): the material operations can.
        if material:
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
        if e["tag"] or e["layer"]:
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

    ops.append({"op": "scene.create", "args": {"name": scene}})
    for name in NEW_SCENE:
        op("entity.delete", entity=name)
    for c in old["components"]:
        component(None, c, {"EnvironmentComponent", "DayNightCycleComponent"})
    for e in old["children"]:
        entity(e, None)
    if test:
        op("project.setSceneTest", test=True)
    return ops


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        result = replay(json.load(f), "--test" in sys.argv)
    with open(sys.argv[2], "w") as f:
        for o in result:
            f.write(json.dumps(o) + "\n")
    print(f"{len(result)} operations")
