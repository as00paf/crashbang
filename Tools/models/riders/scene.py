#!/usr/bin/env python3
"""The scene Test_Model_Rider (CB-33): Alex on the classic sled, Alex with a copilot, Alex standing; and its pictures. Run from the project folder.
  python3 Tools/models/riders/scene.py scene .work/s.jsonl  && skate batch . .work/s.jsonl            makes the scene and the materials
  python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run  the pictures, in Captures/riders/<name>/"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "../..")]
import course as c
import shapes_scene as sleds

NAME, MODELS, MATS, ART = "Test_Model_Rider", "Assets/Models/Riders/", "Assets/Materials/", "Assets/Textures/Riders/"
SEATS = {"ride": .375, "copilot": .955, "stand": 0.0}               # how far behind the sled models' zero each clip's hips are
SOCKET = (0, -.17, -.02)                                         # from the engine's "head" socket back to the head bone, measured
AT = {"Solo": -2.2, "Duo": 0.0, "Stand": 4.4, "Big": 2.2}


def rider(b, name, parent, at, look, clip, top="hat", big=1.0):
    """A rider: the skinned body with its clip, and what is on its head, hung on the head bone."""
    path = c.prim(b, "CUBE", name, "1,1,1", parent=parent, collider=False, body="NONE")
    b.op("entity.transform", entity=path, position=c.v(at[0], at[1], at[2] - SEATS[clip]), rotation="0,0,0", scale="1,1,1")
    b.op("material.setModel", entity=path, model=MODELS + ("alex_big.glb" if big > 1 else "alex.glb"))
    b.op("material.assign", entity=path, kind="link", path=f"{MATS}rider_{look}.skmat")
    if clip:
        b.op("animation.apply", entity=path, animation=f"{MODELS}rider_{clip}.glb")
        b.op("component.set", entity=path, component="Animator", fields={"isPlaying": True})
    for part in {"hat": ("hat", "hair_hat"), "hair": ("hair",)}[top]:
        p = c.prim(b, "CUBE", f"{name}_{part}", "1,1,1", parent=path, collider=False, body="NONE")
        b.op("entity.transform", entity=p, position="0,0,0", rotation="0,0,0", scale="1,1,1")
        b.op("material.setModel", entity=p, model=f"{MODELS}alex_{part}.glb")
        b.op("material.assign", entity=p, kind="link", path=f"{MATS}rider_{look}_{part}.skmat")
        b.op("component.add", entity=p, type="BoneAttachment")
        b.op("component.set", entity=p, component="BoneAttachment", fields={"socket": "head", "offset": dict(zip("xyz", SOCKET)), "scale": dict(zip("xyz", (big,) * 3))})


LEAN = math.radians(40)
# Where the left wrist goes on each steering, seen from its pivot: out, up the steering axis, forward in the wheel's plane. The right one mirrors it.
GRIPS = {"Classic": (.305, .425, -.060), "Rocket": (.300, .408, -.020), "Shark": (.262, .480, .020), "Retro": (.380, .600, .025), "Comet": (.285, .427, .000)}
WRIST = (.045, .055, .030)                                       # from the middle of the rim to the wrist: out, up, back


def hold(b, sled, rider_path, shape):
    """Two targets on the steering and the arms' IK that reaches for them. The engine finds a target by its name in the whole scene: every rider needs names of their own."""
    b.op("component.add", entity=rider_path, type="IkSetup")
    chains = []
    for side, m in (("Left", 1), ("Right", -1)):
        x, up, on = (g + w for g, w in zip(GRIPS[shape], (WRIST[0], WRIST[1], -WRIST[2])))
        name = f"{sled}_Grip{side}"
        b.op("entity.create", name=name, position=c.v(m * x, up * math.cos(LEAN) + on * math.sin(LEAN), -up * math.sin(LEAN) + on * math.cos(LEAN)))
        b.op("entity.reparent", entity=name, parent=f"{sled}/Steer", keepLocal=True)
        chains.append({"name": side, "boneNames": [side + "Arm", side + "ForeArm", side + "Hand"], "target": name})
    b.op("component.set", entity=rider_path, component="IkSetup", fields={"chains": chains})


def steered(deg):
    """The turn, in Euler degrees, of a part that turns about the leaning steering axis (as drawSteering in Brawl.kts)."""
    a, (x, y, z) = math.radians(deg), (0, math.cos(LEAN), -math.sin(LEAN))
    co, si, k = math.cos(a), math.sin(a), 1 - math.cos(a)
    m = [[co + x * x * k, x * y * k - z * si, x * z * k + y * si], [y * x * k + z * si, co + y * y * k, y * z * k - x * si], [z * x * k - y * si, z * y * k + x * si, co + z * z * k]]
    return ",".join(f"{math.degrees(q):.3f}" for q in (math.atan2(-m[1][2], m[2][2]), math.asin(m[0][2]), math.atan2(-m[0][1], m[0][0])))


def steerings(b):
    """Not saved: Alex on all five sleds, the hands led by IK, straight and turned both ways."""
    c.SCENE = NAME
    only(b)
    for shape, x in sleds.AT.items():
        n = "S_" + shape
        sleds.place(b, n, sleds.SHAPES[shape], x * .85)
        rider(b, n + "_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), "alex", "ride")
        hold(b, n, f"{n}/{n}_Pilot", shape)
    for name, deg in (("straight", 0), ("left", 30), ("right", -30)):
        for shape in sleds.AT:
            for part in sleds.SHAPES[shape]:
                if part in sleds.TURNING:
                    b.op("entity.transform", entity=f"S_{shape}/{part}", rotation=steered(deg))
        shot(b, f"steerings-{name}", (0, 2.7, 6.2), 0, 19, 30, (2000, 760))
        for shape, x in sleds.AT.items():
            shot(b, f"steering-{shape.lower()}-{name}", (x * .85 + .7, 1.55, 1.25), -30, 28, 36, (900, 700))


def scene(b):
    c.SCENE = NAME
    b.op("scene.create", name=NAME)
    for look in ("alex", "stand_in"):
        for part, rough in (("", .55), ("_hat", .95), ("_hair", .8), ("_hair_hat", .8)):
            c.material(b, f"{MATS}rider_{look}{part}.skmat", f"Rider {look}{part}", [1, 1, 1, 1], roughness=rough)
            b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{look}{part}.png"}
    c.prim(b, "CUBE", "Floor", "40,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    low = (0, c.SNOW_Y, c.SLED_Z)
    for n in ("Solo", "Duo"):
        sleds.place(b, n, sleds.SHAPES["Classic"], AT[n])
        rider(b, n + "_Pilot", n, low, "alex", "ride")
    rider(b, "Duo_Copilot", "Duo", low, "stand_in", "copilot", "hair")
    sleds.place(b, "Big", sleds.SHAPES["Classic"], AT["Big"])
    rider(b, "Big_Pilot", "Big", low, "alex", "ride", big=1.22)
    b.op("entity.create", name="Stand", position=c.v(AT["Stand"], 0, 0))
    rider(b, "Stand_Hat", "Stand", (-.75, 0, 0), "alex", "stand")
    rider(b, "Stand_Hair", "Stand", (.75, 0, 0), "alex", "stand", "hair")
    b.op("entity.transform", entity="Camera", position=c.v(0, 3.3, -6.8), rotation=c.v(14, 180, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def shot(b, name, at, yaw, pitch, fov, size=(1400, 1100)):
    b.op("scene.capture", frames=12, view=c.v(*at), yaw=yaw, pitch=pitch, fov=fov, ui=False, width=size[0], height=size[1], out=f"Captures/riders/{name}")


def only(b, *names):
    for n in AT:
        b.op("entity.setEnabled", entity=n, enabled=n in names)


def photos(b):
    c.SCENE = NAME
    for n, k in (("Solo", "alex"), ("Duo", "duo")):
        x = AT[n]
        only(b, n)
        shot(b, f"{k}-1-front", (x, 1.15, 4.4), 0, 4, 28)
        shot(b, f"{k}-2-side", (x + 4.6, .95, -.1), -90, 3, 28)
        shot(b, f"{k}-3-three-quarters", (x + 2.3, 1.5, 3.1), -37, 12, 31)
        shot(b, f"{k}-4-behind", (x, 1.45, -4.6), 180, 9, 28)
        shot(b, f"{k}-5-behind-side", (x + 2.4, 1.7, -3.2), 180 + 37, 15, 31)
    only(b, "Solo")
    shot(b, "alex-6-close", (AT["Solo"] + 1.0, 1.35, 1.75), -31, 6, 34)
    shot(b, "alex-7-hands", (AT["Solo"] + 1.15, 1.45, .75), -62, 32, 34)
    shot(b, "alex-9-over-shoulder", (AT["Solo"] + .55, 1.75, -1.15), 180 + 22, 38, 42)
    shot(b, "alex-8-feet", (AT["Solo"] + 1.7, .9, 1.0), -62, 20, 30)
    only(b, "Stand")
    shot(b, "stand-front", (AT["Stand"], .95, 5.2), 0, 1, 24, (1600, 1000))
    shot(b, "stand-back", (AT["Stand"], .95, -5.2), 180, 1, 24, (1600, 1000))
    only(b, "Solo", "Big")
    b.op("entity.transform", entity="Big", position=c.v(AT["Solo"] + 1.5, -c.SNOW_Y, 0))
    shot(b, "heads-front", (AT["Solo"] + .75, 1.3, 5.2), 0, 5, 26, (1700, 1000))
    shot(b, "heads-behind", (AT["Solo"] + .75, 2.2, -5.2), 180, 14, 28, (1700, 1000))
    b.op("entity.transform", entity="Big", position=c.v(AT["Big"], -c.SNOW_Y, 0))
    only(b, "Solo", "Duo", "Big")
    shot(b, "race-camera", (0, 3.3, -6.8), 180, 14, 60, (1920, 1080))


if __name__ == "__main__":
    b = c.Batch()
    {"scene": scene, "photos": photos, "steerings": steerings}[sys.argv[1]](b)
    b.write(sys.argv[2])
