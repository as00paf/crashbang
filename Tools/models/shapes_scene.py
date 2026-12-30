#!/usr/bin/env python3
"""The scene Test_Model_Shapes (CB-32): the four sleds side by side on snow, and the photos of it. Run from the project folder.
  python3 Tools/models/shapes_scene.py scene .work/s.jsonl  && skate batch . .work/s.jsonl             makes the scene and the new materials
  python3 Tools/models/shapes_scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run   the pictures, in Captures/shapes/<name>/
SHAPES is also the list of what goes on which sled: part: (mesh, material)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import course as c

NAME = "Test_Model_Shapes"
SHELL, TUBES = "Assets/Materials/gt_shell.skmat", "Assets/Materials/gt_tubes.skmat"
SEAT = "Assets/Materials/seat_player.skmat"
COMMON = {"Body": ("seat", SEAT), "Frame": ("frame", c.DARK), "Brake": ("brake", c.METAL), "RunnerL": ("runner", c.SKI_MAT), "RunnerR": ("runner", c.SKI_MAT),
          "Ski": ("ski", c.SKI_MAT), "Strut": ("strut", c.METAL), "Steer": ("steer", c.WHEEL_MAT)}
SHAPES = {
    "Classic": {},
    "Rocket": {"Body": ("rocket_seat", SEAT), "Rocket_Nose": ("rocket_nose", SHELL), "Steer": ("rocket_steer", c.SKI_MAT), "Frame": ("frame", TUBES)},
    "Shark": {"Body": ("shark_seat", SEAT), "Shark_Nose": ("shark_nose", c.WHEEL_MAT), "Shark_Fin": ("shark_fin", SHELL), "Steer": ("shark_steer", c.WHEEL_MAT)},
    "Retro": {"Body": ("retro_seat", SEAT), "Retro_Pads": ("retro_pads", c.WHEEL_MAT), "Steer": ("retro_steer", c.WHEEL_MAT), "Strut": ("retro_strut", c.METAL),
              "RunnerL": ("retro_runner", c.SKI_MAT), "RunnerR": ("retro_runner", c.SKI_MAT), "Ski": ("retro_ski", c.SKI_MAT)},
}
PAINT = ("Body", "Rocket_Nose", "Shark_Fin")                       # what the Garage's Paint colours, and its Runners
TRIM = {"Rocket": ("RunnerL", "RunnerR", "Ski", "Steer")}
AT = dict(zip(SHAPES, (-2.85, -0.95, 0.95, 2.85)))                  # they face +z, so the first is on the left seen from the front


def scene(b):
    c.SCENE = NAME
    if not os.path.exists(f"Scenes/{NAME}.scene"):
        b.op("scene.create", name=NAME)
    c.material(b, SHELL, "GT painted shell", c.GT_COLORS["Player"], roughness=0.32, normal="Assets/Textures/gt_plastic.png")
    c.material(b, TUBES, "GT Rocket tubes", [1.0, 0.5, 0.04, 1.0], roughness=0.22, shader=c.SHINY)
    c.prim(b, "CUBE", "Floor", "40,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for shape, own in SHAPES.items():
        b.op("entity.create", name=shape, position=c.v(AT[shape], -c.SNOW_Y, 0))
        for part, (mesh, mat) in {**COMMON, **own}.items():
            x = {"RunnerL": -0.5, "RunnerR": 0.5}.get(part, 0)
            at = c.TURN if part in ("Ski", "Strut", "Steer") else (x, c.SNOW_Y, c.SLED_Z)
            c.prim(b, "CUBE", part, "1,1,1", parent=shape, collider=False, body="NONE")
            path = f"{shape}/{part}"
            b.op("entity.transform", entity=path, position=c.v(*at), rotation="0,0,0", scale="1,1,1")
            b.op("material.setModel", entity=path, model=f"Assets/Models/GT/{mesh}.glb")
            b.op("material.assign", entity=path, kind="link", path=mat)
    b.op("entity.transform", entity="Camera", position=c.v(0, 3.3, -6.8), rotation=c.v(14, 180, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


WHITE, BLUE, BLACK, RED = [0.95, 0.96, 0.98, 1], [0.18, 0.44, 0.85, 1], [0.08, 0.09, 0.11, 1], [0.86, 0.2, 0.18, 1]
LOOKS = {"Rocket": (WHITE, BLUE), "Shark": (RED, BLACK), "Retro": (BLACK, BLACK)}         # the garage colours nearest to the reference


def look(b, shape, paint, trim):
    for part in {**COMMON, **SHAPES[shape]}:
        colour = paint if part in PAINT else trim if part in TRIM.get(shape, ("RunnerL", "RunnerR", "Ski")) else None
        if colour:
            b.op("material.assign", entity=f"{shape}/{part}", kind="unlink")        # edits of a linked material change nothing
            b.op("material.edit", entity=f"{shape}/{part}", values={"baseColor": colour})


def shot(b, name, at, yaw, pitch, fov, size=(1600, 1150)):
    b.op("scene.capture", frames=1, view=c.v(*at), yaw=yaw, pitch=pitch, fov=fov, ui=False, width=size[0], height=size[1], out=f"Captures/shapes/{name}")


def alone(b, shape):
    for other in SHAPES:
        b.op("entity.setEnabled", entity=other, enabled=other == shape or shape is None)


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
    for shape, colours in LOOKS.items():
        look(b, shape, *colours)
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


if __name__ == "__main__":
    b = c.Batch()
    {"scene": scene, "photos": photos}[sys.argv[1]](b)
    b.write(sys.argv[2])
