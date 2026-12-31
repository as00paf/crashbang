#!/usr/bin/env python3
"""The scene Test_Model_Shapes (CB-32, CB-34): the five sleds side by side on snow, and the photos of it. Run from the project folder.
  python3 Tools/models/shapes_scene.py scene .work/s.jsonl  && skate batch . .work/s.jsonl             makes the scene and the new materials
  python3 Tools/models/shapes_scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run   the pictures, in Captures/shapes/<name>/
  python3 Tools/models/shapes_scene.py comet .work/p.jsonl  && skate batch . .work/p.jsonl --dry-run   those of the Comet (CB-34)
  python3 Tools/models/shapes_scene.py race .work/r.jsonl Bluebird [Comet] && skate batch . .work/r.jsonl --dry-run   the new sleds in a race (nothing is saved)
SHAPES is also the list of what goes on which sled: part: (mesh, material)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import course as c

NAME = "Test_Model_Shapes"
SHELL, TUBES = "Assets/Materials/gt_shell.skmat", "Assets/Materials/gt_tubes.skmat"
DETAIL, GRIP, GLOSS = (f"Assets/Materials/gt_{n}.skmat" for n in ("detail", "grip", "ski_gloss"))
SEAT = "Assets/Materials/seat_player.skmat"
LEAF, SOFT, WHITE_TUBES = "Assets/Materials/gt_leaf.skmat", "Assets/Materials/gt_soft.skmat", "Assets/Materials/gt_tubes_white.skmat"
# What the player can choose, one set of parts a slot. The skis are one set: the front ski and both runners.
CLASSIC_SKIS = {"RunnerL": ("runner", c.SKI_MAT), "RunnerR": ("runner", c.SKI_MAT), "Ski": ("ski", c.SKI_MAT)}
SLOTS = {
    "Steering": {"Classic": {"Steer": ("steer", c.WHEEL_MAT)}, "Rocket": {"Steer": ("rocket_steer", c.SKI_MAT)}, "Shark": {"Steer": ("shark_steer", DETAIL)},
                 "Retro": {"Steer": ("retro_steer", DETAIL), "Retro_Bar": ("retro_bar", c.METAL)},
                 "Comet": {"Steer": ("comet_steer", c.SKI_MAT), "Comet_Grips": ("comet_grips", SOFT)}},
    "Seat": {"Classic": {"Body": ("seat", SEAT)}, "Rocket": {"Body": ("rocket_seat", SEAT)}, "Shark": {"Body": ("shark_seat", SEAT)},
             "Retro": {"Body": ("retro_seat", SEAT), "Retro_Pads": ("retro_pads", GRIP)},
             "Comet": {"Body": ("comet_seat", SHELL), "Comet_Pads": ("comet_pads", LEAF)}},
    "Nose": {"Classic": {}, "Rocket": {"Rocket_Nose": ("rocket_nose", SHELL), "Rocket_Trim": ("rocket_trim", DETAIL)},
             "Shark": {"Shark_Nose": ("shark_nose", DETAIL), "Shark_Fin": ("shark_fin", SHELL)}, "Retro": {}, "Comet": {}},
    "Skis": {"Classic": CLASSIC_SKIS, "Rocket": CLASSIC_SKIS, "Shark": CLASSIC_SKIS,
             "Retro": {"RunnerL": ("retro_runner", GLOSS), "RunnerR": ("retro_runner", GLOSS), "Ski": ("retro_ski", GLOSS)},
             "Comet": {"RunnerL": ("comet_runner_r", c.SKI_MAT), "RunnerR": ("comet_runner", c.SKI_MAT), "Ski": ("comet_ski", c.SKI_MAT)}},
    "Frame": {"Classic": {"Frame": ("frame", c.DARK)}, "Rocket": {"Frame": ("frame", TUBES)}, "Shark": {"Frame": ("frame", c.DARK)}, "Retro": {"Frame": ("frame", c.DARK)},
              "Comet": {"Frame": ("frame", WHITE_TUBES)}},
}
COMMON = {"Strut": ("strut", c.METAL), "Brake": ("brake", c.METAL)}              # on every sled, whatever is chosen
TURNING = ("Ski", "Strut", "Steer", "Retro_Bar", "Comet_Grips")


def sled(steering, seat, nose, skis, frame):
    """The parts of a sled: {entity: (mesh, material)}."""
    parts = dict(COMMON)
    for slot, choice in zip(SLOTS, (steering, seat, nose, skis, frame)):
        parts |= SLOTS[slot][choice]
    return parts


SHAPES = {shape: sled(*[shape] * 5) for shape in ("Classic", "Rocket", "Shark", "Retro", "Comet")}
PAINT = ("Body", "Rocket_Nose", "Shark_Fin", "Comet_Pads")                       # what the Garage's Paint colours, and its Runners
AT = dict(zip(SHAPES, (-3.8, -1.9, 0.0, 1.9, 3.8)))                  # they face +z, so the first is on the left seen from the front


def place(b, name, parts, x, have=None):
    """A sled of these parts; `have` are those it has already, which are only changed."""
    if have is None:
        b.op("entity.create", name=name, position=c.v(x, -c.SNOW_Y, 0))
    else:
        b.op("entity.transform", entity=name, position=c.v(x, -c.SNOW_Y, 0))
    for part, (mesh, mat) in parts.items():
        at = c.TURN if part in TURNING else ({"RunnerL": -0.5, "RunnerR": 0.5}.get(part, 0), c.SNOW_Y, c.SLED_Z)
        path = f"{name}/{part}"
        if part not in (have or ()):
            c.prim(b, "CUBE", part, "1,1,1", parent=name, collider=False, body="NONE")
        b.op("entity.transform", entity=path, position=c.v(*at), rotation="0,0,0", scale="1,1,1")
        b.op("material.setModel", entity=path, model=f"Assets/Models/GT/{mesh}.glb")
        b.op("material.assign", entity=path, kind="link", path=mat)


def scene(b):
    c.SCENE = NAME
    have = {}                                                       # what an earlier run made: kept, and only changed
    if os.path.exists(f"Scenes/{NAME}.scene"):
        with open(f"Scenes/{NAME}.scene", encoding="utf-8") as f:
            have = {e["name"]: [k["name"] for k in e["children"]] for e in json.load(f)["children"]}
    else:
        b.op("scene.create", name=NAME)
    grit = "Assets/Textures/gt_grit.png"
    b.ops.append({"op": "asset.setTextureImport", "args": {"path": grit, "settings": {"texture.srgb": "false"}}})
    c.material(b, SHELL, "GT painted shell", c.GT_COLORS["Player"], roughness=0.32, normal="Assets/Textures/gt_plastic.png")
    c.material(b, DETAIL, "GT detail, coloured by its vertices", [1.0, 1.0, 1.0, 1.0], roughness=0.5, normal="Assets/Textures/gt_plastic.png")
    c.material(b, GRIP, "GT rough rubber", [0.2, 0.2, 0.21, 1.0], roughness=0.95, normal=grit)
    c.material(b, GLOSS, "GT polished plastic", [0.18, 0.44, 0.85, 1.0], roughness=0.3, shader=c.SHINY)
    c.material(b, TUBES, "GT Rocket tubes", [1.0, 0.5, 0.04, 1.0], roughness=0.22, shader=c.SHINY)
    c.material(b, WHITE_TUBES, "GT white tubes", [0.93, 0.94, 0.95, 1.0], roughness=0.3, shader=c.SHINY)
    c.material(b, SOFT, "GT soft rubber", [0.17, 0.17, 0.185, 1.0], roughness=0.6, normal="Assets/Textures/gt_plastic.png")
    c.material(b, LEAF, "GT leaf pads", c.GT_COLORS["Player"], roughness=0.9, normal=grit)
    b.ops[-1]["args"]["material"]["textures"]["baseColor"] = "Assets/Textures/gt_stipple.png"
    if not have:
        c.prim(b, "CUBE", "Floor", "40,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for shape, parts in SHAPES.items():
        place(b, shape, parts, AT[shape], have.get(shape))
        for old in set(have.get(shape, ())) - set(parts):
            b.op("entity.delete", entity=f"{shape}/{old}")
    b.op("entity.transform", entity="Camera", position=c.v(0, 3.3, -6.8), rotation=c.v(14, 180, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


WHITE, BLUE, BLACK, RED = [0.95, 0.96, 0.98, 1], [0.18, 0.44, 0.85, 1], [0.08, 0.09, 0.11, 1], [0.86, 0.2, 0.18, 1]
LOOKS = {"Rocket": (WHITE, BLUE), "Shark": (RED, BLACK), "Retro": (BLACK, BLACK)}         # the garage colours nearest to the reference


YELLOW, GREEN = [1.0, 0.78, 0.17, 1], [0.2, 0.7, 0.3, 1]
# Sleds of mixed parts: Steering, Seat, Nose, Skis, Frame; Paint and Runners.
MIXED = {
    "Mix_1": (("Retro", "Rocket", "Shark", "Retro", "Rocket"), (YELLOW, BLUE)),
    "Mix_2": (("Shark", "Retro", "Rocket", "Classic", "Shark"), (GREEN, WHITE)),
    "Mix_3": (("Classic", "Shark", "Rocket", "Retro", "Rocket"), (WHITE, RED)),
    "Mix_4": (("Rocket", "Classic", "Retro", "Retro", "Classic"), (RED, YELLOW)),
}


def look(b, name, parts, paint, trim):
    for part, (mesh, _) in parts.items():
        colour = paint if part in PAINT else trim if part in ("RunnerL", "RunnerR", "Ski") or mesh in ("rocket_steer", "comet_steer") else None
        if colour:
            b.op("material.assign", entity=f"{name}/{part}", kind="unlink")        # edits of a linked material change nothing
            b.op("material.edit", entity=f"{name}/{part}", values={"baseColor": colour})


def shot(b, name, at, yaw, pitch, fov, size=(1600, 1150)):
    b.op("scene.capture", frames=1, view=c.v(*at), yaw=yaw, pitch=pitch, fov=fov, ui=False, width=size[0], height=size[1], out=f"Captures/shapes/{name}")


def alone(b, shape):
    for other in SHAPES:
        b.op("entity.setEnabled", entity=other, enabled=shape in (other, None))


CLOSE = {"Rocket": ((0.95, 1.35, 1.75), -33, 31, 38), "Shark": ((1.35, 1.0, 1.35), -52, 21, 38), "Retro": ((0.95, 1.4, 1.05), -52, 28, 42)}


def photos(b):
    c.SCENE = NAME
    wide = (1900, 800)
    shot(b, "row-front", (0, 2.6, 7.6), 0, 16.5, 25, wide)
    shot(b, "row-back", (0, 2.6, -7.6), 180, 16.5, 25, wide)
    for shape in SHAPES:                                            # as in a race: a rider on each (the game's placeholder), the camera of a race
        c.prim(b, "CYLINDER", "Rider", "0.28,0.35,0.28", parent=shape, pos=c.v(0, c.RIDER_Y, c.RIDER_Z), mat=c.RIDER, collider=False, body="NONE")
        c.prim(b, "SPHERE", "Helmet", "0.3,0.3,0.3", parent=shape, pos=c.v(0, c.HELMET_Y, c.RIDER_Z), mat=SEAT, collider=False, body="NONE")
    shot(b, "race-camera", (0, 3.3, -6.8), 180, 14, 60, (1920, 1080))
    for shape in SHAPES:
        b.op("entity.setEnabled", entity=f"{shape}/Rider", enabled=False)
        b.op("entity.setEnabled", entity=f"{shape}/Helmet", enabled=False)
    for shape in CLOSE:                                             # in the default colours, where relief and materials show best
        at, yaw, pitch, fov = CLOSE[shape]
        alone(b, shape)
        shot(b, f"{shape.lower()}-4-close", (AT[shape] + at[0], *at[1:]), yaw, pitch, fov)
        shot(b, f"{shape.lower()}-5-close-behind", (AT[shape] + 1.25, 1.5, -1.9), 180 + 36, 27, 40)
    b.op("entity.setEnabled", entity="Rocket/Steer", enabled=False)     # the yoke hides the panel from outside, not from the seat
    alone(b, "Rocket")
    shot(b, "rocket-6-panel", (AT["Rocket"], 1.15, -0.35), 180, 48, 42)
    b.op("entity.setEnabled", entity="Rocket/Steer", enabled=True)
    alone(b, None)
    for shape, colours in LOOKS.items():
        look(b, shape, SHAPES[shape], *colours)
    shot(b, "row-reference-colours", (0, 2.6, 7.6), 0, 16.5, 25, wide)
    for shape in LOOKS:
        x, name = AT[shape], shape.lower()
        alone(b, shape)
        if shape == "Rocket":                                       # stood on its end in the picture: seen from above, nose up
            shot(b, f"{name}-1-reference-angle", (x, 4.6, -1.1), 180, 77, 34, (900, 1500))
        elif shape == "Shark":
            shot(b, f"{name}-1-reference-angle", (x + 1.75, 1.75, 2.35), -35, 27, 40)
        else:
            shot(b, f"{name}-1-reference-angle", (x + 2.15, 1.2, 2.95), -35, 13, 32)
        shot(b, f"{name}-2-side", (x + 4.6, 0.75, 0.0), -90, 5, 27, (1600, 800))
        shot(b, f"{name}-3-front", (x, 0.95, 4.6), 0, 8, 26, (1200, 900))
    for shape in SHAPES:
        b.op("entity.setEnabled", entity=shape, enabled=False)
    for x, (name, (choice, colours)) in zip(AT.values(), MIXED.items()):                       # the Comet's place stays empty
        place(b, name, sled(*choice), x)
        look(b, name, sled(*choice), *colours)
    shot(b, "mixed-front", (0, 2.6, 7.6), 0, 16.5, 25, wide)
    shot(b, "mixed-back", (0, 2.6, -7.6), 180, 16.5, 25, wide)
    for i, x in enumerate(AT.values()):
        for name in MIXED:
            b.op("entity.setEnabled", entity=name, enabled=name == f"Mix_{i + 1}")
        shot(b, f"mixed-{i + 1}", (x + 1.5, 1.45, 2.35), -33, 23, 42)


PURPLE = [0.5, 0.36, 0.82, 1]
MIXED_COMET = {                                                    # each part of the Comet on another's sled, and theirs on its frame
    "Mix_1": (("Comet", "Shark", "Shark", "Comet", "Classic"), (RED, YELLOW)),
    "Mix_2": (("Retro", "Comet", "Rocket", "Comet", "Comet"), (WHITE, BLUE)),
    "Mix_3": (("Comet", "Rocket", "Rocket", "Retro", "Comet"), (GREEN, PURPLE)),
}


def comet(b):
    c.SCENE = NAME
    x, wide = AT["Comet"], (2200, 800)
    shot(b, "comet-row-front", (0, 2.75, 8.7), 0, 15.5, 25, wide)
    shot(b, "comet-row-back", (0, 2.75, -8.7), 180, 15.5, 25, wide)
    alone(b, "Comet")
    shot(b, "comet-default", (x + 1.75, 1.6, 2.35), -35, 25, 40)
    look(b, "Comet", SHAPES["Comet"], PURPLE, PURPLE)               # the picture's one colour
    shot(b, "comet-1-reference-angle", (x, 4.1, -1.75), 180, 65, 36, (900, 1500))        # stood on its end in the picture: seen from behind and above
    shot(b, "comet-2-front", (x, 0.95, 4.6), 0, 8, 26, (1200, 900))
    shot(b, "comet-3-side", (x + 4.6, 0.75, 0.0), -90, 5, 27, (1600, 800))
    shot(b, "comet-4-close", (x + 1.0, 1.35, 1.75), -33, 30, 40)
    shot(b, "comet-5-close-behind", (x + 1.0, 1.45, -1.75), 180 + 31, 32, 42)
    shot(b, "comet-6-wheel", (x, 1.25, -0.35), 180, 40, 38)
    shot(b, "comet-7-tip", (x + 1.15, 1.25, 1.25), -40, 48, 34)
    shot(b, "comet-8-seat", (x + 0.75, 1.05, -1.25), 180 + 42, 38, 40)
    shot(b, "comet-9-tail", (x + 1.25, 0.75, -2.0), 180 + 36, 28, 34)
    b.op("entity.setEnabled", entity="Comet", enabled=False)
    for x, (name, (choice, colours)) in zip((-1.9, 0.0, 1.9), MIXED_COMET.items()):
        place(b, name, sled(*choice), x)
        look(b, name, sled(*choice), *colours)
    shot(b, "comet-mixed-front", (0, 2.4, 6.4), 0, 17, 25, (1900, 900))
    shot(b, "comet-mixed-back", (0, 2.4, -6.4), 180, 17, 25, (1900, 900))
    for i, x in enumerate((-1.9, 0.0, 1.9)):
        for name in MIXED_COMET:
            b.op("entity.setEnabled", entity=name, enabled=name == f"Mix_{i + 1}")
        shot(b, f"comet-mixed-{i + 1}", (x + 1.5, 1.45, 2.35), -33, 23, 42)


def race(b, name, mine="Rocket"):
    """The player on the Rocket (or the shape named behind the scene), two rivals on the Shark and the Retro, in a real race scene; for --dry-run only."""
    c.SCENE = name
    for gt, shape, n in (("Player", mine, "player"), ("Racer_1", "Shark", "racer_1"), ("Racer_2", "Retro", "racer_2")):
        for part, (mesh, mat) in SHAPES[shape].items():
            path = f"{gt}/{part}"
            if part not in SHAPES["Classic"]:
                c.prim(b, "CUBE", f"New_{part}", "1,1,1", parent=gt, collider=False, body="NONE")
                path = f"{gt}/New_{part}"                           # an old box may have the name
                b.op("entity.transform", entity=path, position=c.v(*(c.TURN if part in TURNING else (0, c.SNOW_Y, c.SLED_Z))), rotation="0,0,0", scale="1,1,1")
            b.op("material.setModel", entity=path, model=f"Assets/Models/GT/{mesh}.glb")
            b.op("material.assign", entity=path, kind="link", path=mat.replace("_player", "_" + n) if part == "Body" else f"Assets/Materials/gt_{n}.skmat" if mat == SHELL else mat)
    with open(f"Scenes/{name}.scene", encoding="utf-8") as f:
        p = next(e for e in json.load(f)["children"] if e["name"] == "Player")["components"]
    p = next(k for k in p if k["type"].endswith("Transform"))["translation"]
    for k, (gt, dx) in enumerate((("Player", 1.5), ("Racer_1", 1.5), ("Racer_2", -1.5))):          # on the start line, close by
        x = p["x"] + c.GRID_X[gt] - c.GRID_X["Player"]
        b.op("scene.capture", frames=40, view=c.v(x + dx, p["y"] + 0.95, p["z"] - 2.4), lookAt=f"{gt}/Steer", fov=45, ui=False, width=1600, height=1150,
             out=f"Captures/shapes/start-{name}-{k}")
    b.op("scene.capture", at=",".join(str(f) for f in range(200, 560, 20)), ui=True, width=1920, height=1080, out=f"Captures/shapes/race-{name}")


if __name__ == "__main__":
    b = c.Batch()
    {"scene": scene, "photos": photos, "comet": comet, "race": lambda b: race(b, *sys.argv[3:])}[sys.argv[1]](b)
    b.write(sys.argv[2])
