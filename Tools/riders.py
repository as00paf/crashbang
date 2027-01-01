#!/usr/bin/env python3
"""The kids in the game (CB-16), from the modeler's files (docs/models/riders.md). Run from the project folder.
  python3 Tools/riders.py kids .work/k.jsonl          && skate batch . .work/k.jsonl    the controllers, and two prefabs a kid: <kid> (pilot) and <kid>_copilot; `kids .work/k.jsonl Mel`: hers only
  python3 Tools/riders.py put .work/p.jsonl <scene>.. && skate batch . .work/p.jsonl    scenes that exist: the box riders go, every GT gets its grips, Riders.kts draws the riders
  python3 Tools/riders.py grips                       the table `grips` of GtLooks.kts
A NEW KID: its name in KIDS here, in kidNames and kidPrefabs of Riders.kts, kid.<name> in the strings; then `kids`. Nothing in a scene names a kid.
Its files, <kid> in lower case: Assets/Models/Riders/<kid>.glb, and what the kid has of <kid>_hat, _hair_hat, _hair, _goggles, _band, _muffs, _phones, _glasses, _lenses (PARTS); materials rider_<kid>, and a part's
rider_<kid>_<part>_pale (white, the script colours it), else rider_<kid>_<part>, else rider_<part>."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "models"), os.path.join(HERE, "models/riders")]
import course as c
import scene as m

KIDS = ("Alex", "Mel", "Tina", "Dave", "Gab", "Fred", "Coco", "Marc", "Ben", "Phil")
PARTS = (("hat", "Hat"), ("hair_hat", "HairHat"), ("hair", "Hair"), ("goggles", "Goggles"), ("band", "Band"), ("muffs", "Muffs"), ("phones", "Phones"), ("glasses", "Glasses"), ("lenses", "Lenses"))
PREFABS = "Assets/Prefabs/Riders/"
STEERINGS = ("Classic", "Rocket", "Shark", "Retro", "Comet")          # as shapeNames in GtLooks.kts
WORKSHOP = "Title"                                                   # where a prefab is put together; nothing stays there
WHITE = "Assets/Materials/rider_gear.skmat"                           # what the script colours

# What anybody can wear, until there are models of it: (name, primitive, half extents, socket of the skeleton, place there, turn, material).
# The place is from the bone, as for the hat; the head's bone is 0.17 under the socket. +y up, +z the way the rider looks.
GEAR = [
    ("Helmet", "SPHERE", (.285, .215, .305), "head", (0, .135, -.045), (-6, 0, 0), WHITE),
    ("Viking_HornL", "CYLINDER", (.045, .10, .045), "head", (.30, .23, -.04), (0, 0, -45), c.CHROME),
    ("Viking_HornR", "CYLINDER", (.045, .10, .045), "head", (-.30, .23, -.04), (0, 0, 45), c.CHROME),
    ("Crown_Band", "CYLINDER", (.17, .05, .17), "head", (0, .27, -.03), (0, 0, 0), c.GOLD),
    ("Crown_Gem", "SPHERE", (.045, .045, .045), "head", (0, .29, .14), (0, 0, 0), c.CHROME),
    ("Scarf_Ring", "CYLINDER", (.155, .05, .155), "neck", (0, -.01, .0), (0, 0, 0), WHITE),
    ("Scarf_Tail", "CUBE", (.05, .16, .014), "torso", (.09, .06, -.215), (10, 0, 6), WHITE),
    ("Pack_Bag", "CUBE", (.17, .19, .085), "torso", (0, .10, -.25), (0, 0, 0), WHITE),
    ("Pack_Roll", "CYLINDER", (.065, .14, .065), "torso", (0, .34, -.25), (0, 0, 90), c.CHROME),
    ("Cape_Cloth", "CUBE", (.23, .33, .012), "torso", (0, -.05, -.27), (14, 0, 0), WHITE),
]
# Another size and place for a kid: the crown of Alex, Coco and Marc stands on their curls for under a hat (Riders.kts, highHair) and goes down to them, or the bare head shows between. The helmet of Gab, Fred, Coco, Marc, Ben and Phil is bigger: their locks came through it. Phil's scarf goes over his own, his pack and cape stand off his broad back.
FITS = {(k, n): q for k in ("Alex", "Coco", "Marc") for n, q in (("Crown_Band", ((.22, .055, .235), (0, .205, -.035))), ("Crown_Gem", ((.045, .045, .045), (0, .21, .195))))}
FITS |= {(k, "Helmet"): ((.305, .235, .335), (0, .135, -.035)) for k in ("Gab", "Fred", "Coco")}
FITS |= {(k, "Helmet"): ((.305, .235, .335), (0, .15, -.035)) for k in ("Marc", "Ben")}
FITS |= {("Phil", "Helmet"): ((.315, .25, .345), (0, .16, -.035)), ("Phil", "Scarf_Ring"): ((.185, .075, .185), (0, -.03, .0)),
         ("Phil", "Pack_Bag"): ((.17, .19, .085), (0, .10, -.29)), ("Phil", "Pack_Roll"): ((.065, .14, .065), (0, .34, -.29)), ("Phil", "Cape_Cloth"): ((.26, .33, .012), (0, -.05, -.315))}


def controllers(b):
    """The modeler's controllers with what the game adds: `grip` (0 to 4, the steering held) picks the riding clip whose fingers fit that bar, throws and kicks are
    played faster (ACTS), so that the ball and the foot answer the button, and the pilot cheers (`cheer`, until `ride` or another move). A copilot's `broad` (0 or 1) picks the clips
    with the hands further apart, for behind Phil (the modeler's rider_copilot_broad). Returns the clips each of the two needs."""
    clips = {}
    for copilot in (False, True):
        sub = c.Batch()
        clips[copilot] = m.game_controller(sub, copilot)
        q = sub.ops[-1]["args"]["controller"]
        q["name"] = "kid_copilot" if copilot else "kid_pilot"
        for s in q["states"]:
            s["speed"] = ACTS if "throw" in s["name"] or "kick" in s["name"] else 1.0
        if copilot:
            held = [n for n in clips[True] if n.startswith("copilot")]
            either = lambda a, z: {"type": "blend1d", "parameter": "broad", "children": [{"threshold": 0.0, "motion": a}, {"threshold": 1.0, "motion": z}]}
            riding = q["motions"]["riding"]
            broad = json.loads(json.dumps(riding))
            for child in broad["children"]:
                child["motion"]["clip"] += "_broad"
            q["motions"]["riding"] = either(riding, broad)
            for s in q["states"]:
                if "throw" in s["name"]:
                    s["motion"] = s["name"].replace("copilot_", "")
                    q["motions"][s["motion"]] = either(*({"type": "clip", "clip": s["name"] + end} for end in ("", "_broad")))
            q["parameters"].append({"name": "broad", "type": "FLOAT"})
            clips[True] += [n + "_broad" for n in held]
        else:
            rides = ["ride"] + [f"ride_{n.lower()}" for n in STEERINGS[1:]]
            q["motions"]["riding"]["children"][0]["motion"] = {
                "type": "blend1d", "parameter": "grip", "children": [{"threshold": float(i), "motion": {"type": "clip", "clip": r}} for i, r in enumerate(rides)]}
            q["parameters"].append({"name": "grip", "type": "FLOAT"})
            q["states"].append(m.state("cheer", True))
            q["transitions"].append({"from": None, "to": "cheer", "conditions": [{"parameter": "cheer", "op": "TRIGGER"}], "duration": .15})
            clips[copilot] = [*dict.fromkeys(rides + clips[copilot] + ["cheer"])]
        path = f"{m.CLIPS}{q['name']}.controller.json"
        b.op("animation.editController" if os.path.exists(path) else "animation.createController", path=path, controller=q)
        b.ops[-1]["args"].pop("scene")
    return clips


ACTS = 1.6                      # windUp in Snowballs.kts is 0.23 s over this


def attach(b, path, socket, at, turn=(0, 0, 0), scale=(1, 1, 1)):
    xyz = lambda q: dict(zip("xyz", q))
    b.op("component.add", entity=path, type="BoneAttachment")
    b.op("component.set", entity=path, component="BoneAttachment", fields={"socket": socket, "offset": xyz(at), "rotationDeg": xyz(turn), "scale": xyz(scale)})


def kids(b):
    c.SCENE = WORKSHOP
    c.material(b, WHITE, "Rider gear", [1, 1, 1, 1], roughness=.6)
    c.material(b, c.CHROME, "Chrome", [.8, .82, .86, 1], roughness=.2)
    c.material(b, c.GOLD, "Gold", [1, .78, .17, 1], roughness=.3)
    clips = controllers(b)
    for kid in sys.argv[3:] or KIDS:
        k = kid.lower()
        for copilot in (False, True):
            name = k + ("_copilot" if copilot else "")
            c.prim(b, "CUBE", name, "1,1,1", collider=False, body="NONE")
            b.op("entity.transform", entity=name, position="0,0,0", rotation="0,0,0", scale="1,1,1")
            b.op("material.setModel", entity=name, model=f"{m.MODELS}{k}.glb")
            b.op("material.assign", entity=name, kind="link", path=f"{m.MATS}rider_{k}.skmat")
            for clip in clips[copilot]:
                b.op("animation.apply", entity=name, animation=f"{m.CLIPS}{clip}.skanim")
            b.op("animation.setController", entity=name, controller=f"{m.CLIPS}{'kid_copilot' if copilot else 'kid_pilot'}.controller.json")
            b.op("component.set", entity=name, component="Animator", fields={"isPlaying": True})
            if not copilot:
                b.op("component.add", entity=name, type="IkSetup")
                b.op("component.set", entity=name, component="IkSetup", fields={"chains": [
                    {"name": s, "boneNames": [s + "Arm", s + "ForeArm", s + "Hand"], "target": "Grip" + s[0], "alignRotation": True} for s in ("Left", "Right")]})
            b.op("entity.create", name=kid, parent=name)                          # says who it is, for the tests
            has = [p for p, _ in PARTS if os.path.exists(f"{m.MODELS}{k}_{p}.glb")]
            off = {"glasses", "hair" if "hat" in has else "hair_hat"} | ({"lenses"} if "glasses" in has else set())      # sunglasses are for posing (Riders.kts)
            for part, entity in PARTS:
                if part not in has:
                    continue
                p = c.prim(b, "CUBE", entity, "1,1,1", parent=name, collider=False, body="NONE")
                b.op("entity.transform", entity=p, position="0,0,0", rotation="0,0,0", scale="1,1,1")
                b.op("material.setModel", entity=p, model=f"{m.MODELS}{k}_{part}.glb")
                mats = [f"{m.MATS}rider_{k}_{part}_pale.skmat", f"{m.MATS}rider_{k}_{part}.skmat", f"{m.MATS}rider_{part}.skmat"]
                b.op("material.assign", entity=p, kind="link", path=next(q for q in mats if os.path.exists(q)))
                attach(b, p, "head", m.SOCKET)
                if part in ("lenses", "glasses"):
                    b.op("component.set", entity=p, component="RenderComponent", fields={"castShadow": False})
                if part in off:
                    b.op("entity.setEnabled", entity=p, enabled=False)
            for entity, kind, half, socket, at, turn, mat in GEAR:
                half, at = FITS.get((kid, entity), (half, at))
                p = c.prim(b, kind, entity, c.v(*half), parent=name, mat=mat, collider=False, body="NONE")
                attach(b, p, socket, at, turn, half)
                b.op("entity.setEnabled", entity=p, enabled=False)
            for entity, socket in (("HandL", "leftHand"), ("HandR", "rightHand")):          # marks in the palms, for Tools/riders_test.py only (an attachment moves nothing without a mesh)
                p = c.prim(b, "SPHERE", entity, ".01,.01,.01", parent=name, collider=False, body="NONE")
                attach(b, p, socket, (0, 0, 0), scale=(.01, .01, .01))
                b.op("entity.setEnabled", entity=p, enabled=False)
            b.op("prefab.create", entity=name, path=f"{PREFABS}{name}.prefab", overwrite=True)
            b.op("entity.delete", entity=name)


# ---- The grips -----------------------------------------------------------------------------------------------------------------------------
def grip(shape):
    """[(place, Euler turn) of the left, the right wrist], from the point the steering turns about: as hold() in the modeler's scene.py."""
    bar, thumb, y, along, deep = m.GRIPS[shape]
    z = m.cross([-q for q in thumb], y)
    wrist = [p - q * along - r * deep for p, q, r in zip(bar, y, z)]
    out = []
    for side in (1, -1):
        p, ey, ez = ([side * q[0], q[1], q[2]] for q in (m.engine(wrist), m.engine(y), m.engine(z)))
        ex = m.cross(ey, ez)
        out.append((p, [float(q) for q in m.euler([[ex[i], ey[i], ez[i]] for i in range(3)]).split(",")]))
    return out


def grips(b, gt, shape="Classic"):
    """Where the hands go: one pair a GT, on an entity that turns with the steering and goes with the sled in a steal (Brawl.kts), and an empty entity named after the
    steering, which tells Riders.kts how the fingers close. GtLooks.kts moves the pair to the steering the player chose, and renames the third."""
    b.op("entity.create", name="Grips", parent=gt)
    for n in ("GripL", "GripR", shape):
        b.op("entity.create", name=n, parent=f"{gt}/Grips")
    b.op("entity.transform", entity=f"{gt}/Grips", position=c.v(*c.TURN), rotation="0,0,0")
    for n, (p, r) in zip(("GripL", "GripR"), grip(shape)):
        b.op("entity.transform", entity=f"{gt}/Grips/{n}", position=c.v(*p), rotation=c.v(*r))


def table():
    print("val grips = listOf(")
    for shape in STEERINGS:
        rows = ["floatArrayOf(" + ", ".join(f"{q:.4g}f" for q in (*p, *r)) + ")" for p, r in grip(shape)]
        print(f"    listOf({', '.join(rows)}),")


def drawer(b):
    """The entity whose script draws every rider of the scene."""
    b.op("entity.create", name="Riders")
    b.op("component.add", entity="Riders", type="ScriptComponent")
    b.op("script.setPath", entity="Riders", path="Assets/Scripts/Riders.kts")


OLD = ("Rider", "Helmet", "Gunner", "GunnerHelmet")


def put(b, scene):
    c.SCENE = scene
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        roots = json.load(f)["children"]
    for gt in roots:
        parts = [q["name"] for q in gt["children"]]
        if "Strut" not in parts and gt["name"] != "Ghost":
            continue
        for p in parts:
            if p in OLD or p.startswith(("Beanie_", "Viking_", "Crown_", "Scarf_", "Pack_", "Cape_")):
                b.op("entity.delete", entity=f"{gt['name']}/{p}")
        if "Grips" in parts:
            b.op("entity.delete", entity=f"{gt['name']}/Grips")
        grips(b, gt["name"], "Classic" if "Looks" in parts else c.RIVAL_SLED.get(gt["name"], "Classic"))
    if all(r["name"] != "Riders" for r in roots):
        drawer(b)


if __name__ == "__main__":
    if sys.argv[1] == "grips":
        table()
        sys.exit()
    b = c.Batch()
    if sys.argv[1] == "kids":
        kids(b)
    else:
        for name in sys.argv[3:]:
            put(b, name)
    b.write(sys.argv[2])
    print(len(b.ops), "operations")
