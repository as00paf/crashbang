#!/usr/bin/env python3
"""The scene Test_Model_Rider (CB-33): Alex on the classic sled, Alex with a copilot, Alex standing; and its pictures. Run from the project folder.
  python3 Tools/models/riders/scene.py scene .work/s.jsonl  && skate batch . .work/s.jsonl            makes the scene and the materials
  python3 Tools/models/riders/scene.py photos .work/p.jsonl && skate batch . .work/p.jsonl --dry-run  the pictures, in Captures/riders/<name>/
  ... steerings .work/p.jsonl: the five steerings; ... race .work/p.jsonl CrashBang: in a race; both with --dry-run, nothing is saved"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, ".."), os.path.join(HERE, "../..")]
import course as c
import shapes_scene as sleds

CLIPS = "Assets/Animations/Riders/"
NAME, MODELS, MATS, ART = "Test_Model_Rider", "Assets/Models/Riders/", "Assets/Materials/", "Assets/Textures/Riders/"
SEATS = {"ride": .375, "copilot": .955}                             # how far behind the sled models' zero the hips of the clips are (standing: 0)
LOOKS = ("calm", "grin", "shout", "wink")                           # the held faces face_* in the pictures (CB-37)
ON_FOOT = (*(f"face_{q}" for q in (*LOOKS, "half")), *(f"select_{q}" for q in ("alex", "mel", "tina", "dave", "gab", "fred", "coco", "marc", "ben", "phil")), "fall", "run", "idle", "stand", "grin", "shout", "wink")
SOCKET = (0, -.17, -.02)                                         # from the engine's "head" socket back to the head bone, measured
AT = {"Solo": -2.2, "Duo": 0.0, "Stand": 4.4, "Faces": 8.0}
FACES = ("stand", "grin", "shout")


# The kids after Alex (CB-37, CB-40): what hangs on the head with a hat, and with bare hair: (part, material).
KIDS = {"mel": {"hat": ("hat", "hair_hat", "goggles"), "hair": ("hair",)}, "tina": {"hat": ("hair", "band"), "hair": ("hair",), "shades": ("hair", "band", "glasses", "lenses")}, "dave": {"hat": ("hat", "hair_hat", "goggles"), "hair": ("hair",)},
        "gab": {"hat": ("hat", "hair_hat", "goggles"), "hair": ("hair",)}, "fred": {"hat": ("hat", "hair_hat"), "hair": ("hair",)}, "coco": {"hat": ("hat", "hair_hat"), "hair": ("hair",)},
        "marc": {"hat": ("hair", "muffs"), "hair": ("hair",)}, "ben": {"hat": ("hat", "hair_hat", "phones"), "hair": ("hair",)}, "phil": {"hat": ("hat", "hair_hat"), "hair": ("hair",)}}


def rider(b, name, parent, at, look, clip, top="hat"):
    """A rider: the skinned body with its clip, and what is on its head, hung on the head bone."""
    path = c.prim(b, "CUBE", name, "1,1,1", parent=parent, collider=False, body="NONE")
    b.op("entity.transform", entity=path, position=c.v(at[0], at[1], at[2] - (0 if clip in ON_FOOT else SEATS["copilot" if clip.startswith("copilot") else "ride"])), rotation="0,0,0", scale="1,1,1")
    model = look if look in KIDS else "alex"
    b.op("material.setModel", entity=path, model=f"{MODELS}{model}.glb")
    b.op("material.assign", entity=path, kind="link", path=f"{MATS}rider_{look}.skmat")
    b.op("animation.apply", entity=path, animation=f"{CLIPS}{clip}.skanim")
    b.op("component.set", entity=path, component="Animator", fields={"isPlaying": True})
    for part in top if isinstance(top, tuple) else KIDS[look][top] if look in KIDS else {"hat": ("hat", "hair_hat"), "hair": ("hair",)}[top] + ("lenses",):
        p = c.prim(b, "CUBE", f"{name}_{part}", "1,1,1", parent=path, collider=False, body="NONE")
        b.op("entity.transform", entity=p, position="0,0,0", rotation="0,0,0", scale="1,1,1")
        b.op("material.setModel", entity=p, model=f"{MODELS}{model}_{part}.glb")
        b.op("material.assign", entity=p, kind="link", path=f"{MATS}rider_{part}.skmat" if part == "lenses" and model == "alex" else f"{MATS}rider_{look}_{part.replace('hair_helmet', 'hair_hat')}.skmat")
        b.op("component.add", entity=p, type="BoneAttachment")
        b.op("component.set", entity=p, component="BoneAttachment", fields={"socket": "head", "offset": dict(zip("xyz", SOCKET))})
        if part == "lenses":
            b.op("component.set", entity=p, component="RenderComponent", fields={"castShadow": False})


LEAN = math.radians(40)
CO, SI = math.cos(LEAN), math.sin(LEAN)
# Where the left hand holds each steering, seen from its pivot (out, up the steering axis, forward in the wheel's plane), as GRIPS in pose.py: the middle of
# the bar, the thumb's way, the fingers' way, from the wrist to the bar along the hand, and from the hand's middle to the bar.
UPRIGHT = ((0, 0, 1), (0, -1, 0))
GRIPS = {"Classic": ((.305, .425, -.060), *UPRIGHT, .054, .048), "Rocket": ((.300, .408, -.020), *UPRIGHT, .054, .050), "Shark": ((.264, .478, .020), *UPRIGHT, .054, .048),
         "Retro": ((.385, .600, .020), (-1, 0, 0), (0, -.8647, .5015), .062, .046), "Comet": ((.284, .427, .000), *UPRIGHT, .054, .046)}


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def engine(q):
    """From (out, up the axis, forward) to the engine's axes."""
    return (q[0], q[1] * CO + q[2] * SI, -q[1] * SI + q[2] * CO)


def euler(m):
    if abs(m[0][2]) > .99999:                                       # straight up or down: only the sum of two turns counts
        return f"{math.degrees(math.atan2(m[2][1], m[1][1])):.3f},{math.copysign(90, m[0][2]):.3f},0.000"
    return ",".join(f"{math.degrees(q):.3f}" for q in (math.atan2(-m[1][2], m[2][2]), math.asin(max(-1, min(1, m[0][2]))), math.atan2(-m[0][1], m[0][0])))


def hold(b, sled, rider_path, shape):
    """Two targets on the steering and the arms' IK that reaches for them. The engine finds a target by its name in the whole scene: every rider needs names of their own."""
    b.op("component.add", entity=rider_path, type="IkSetup")
    bar, thumb, y, along, deep = GRIPS[shape]
    z = cross([-q for q in thumb], y)
    wrist = [p - q * along - r * deep for p, q, r in zip(bar, y, z)]
    chains = []
    for side, m in (("Left", 1), ("Right", -1)):
        p, ey, ez = ([m * q[0], q[1], q[2]] for q in (engine(wrist), engine(y), engine(z)))
        ex = cross(ey, ez)
        name = f"{sled}_Grip{side}"
        b.op("entity.create", name=name, position=c.v(*p))
        b.op("entity.reparent", entity=name, parent=f"{sled}/Steer", keepLocal=True)
        b.op("entity.transform", entity=f"{sled}/Steer/{name}", rotation=euler([[ex[i], ey[i], ez[i]] for i in range(3)]))
        chains.append({"name": side, "boneNames": [side + "Arm", side + "ForeArm", side + "Hand"], "target": name, "alignRotation": True})
    b.op("component.set", entity=rider_path, component="IkSetup", fields={"chains": chains})


def steered(deg):
    """The turn, in Euler degrees, of a part that turns about the leaning steering axis (as drawSteering in Brawl.kts)."""
    a, (x, y, z) = math.radians(deg), (0, CO, -SI)
    co, si, k = math.cos(a), math.sin(a), 1 - math.cos(a)
    return euler([[co + x * x * k, x * y * k - z * si, x * z * k + y * si], [y * x * k + z * si, co + y * y * k, y * z * k - x * si], [z * x * k - y * si, z * y * k + x * si, co + z * z * k]])


def steerings(b, kid="alex"):
    """Not saved: a kid (Alex if none is named) on all five sleds; straight with the clip of each steering, then turned both ways with the hands led by IK (it takes half a second to turn a hand)."""
    c.SCENE = NAME
    only(b)
    pre = "" if kid == "alex" else kid + "-"
    for shape, x in sleds.AT.items():
        n = "S_" + shape
        sleds.place(b, n, sleds.SHAPES[shape], x * .85)
        rider(b, n + "_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), kid, "ride" if shape == "Classic" else "ride_" + shape.lower())
    for name, deg in (("straight", 0), ("left", LOCK), ("right", -LOCK)):
        for shape in sleds.AT:
            if name == "left":
                hold(b, f"S_{shape}", f"S_{shape}/S_{shape}_Pilot", shape)
            for part in sleds.SHAPES[shape]:
                if part in sleds.TURNING:
                    b.op("entity.transform", entity=f"S_{shape}/{part}", rotation=steered(deg))
        shot(b, f"{pre}steerings-{name}", (0, 2.7, 6.2), 0, 19, 30, (2000, 760), 60)
        for shape, x in sleds.AT.items():
            shot(b, f"{pre}steering-{shape.lower()}-{name}", (x * .85 + .7, 1.55, 1.25), -30, 28, 36, (900, 700), 60)
            if name == "straight":
                shot(b, f"{pre}hand-{shape.lower()}", (x * .85 + 1.0, 1.25, .75), -62, 32, 26, (900, 700), 60)
                shot(b, f"{pre}hand-{shape.lower()}-front", (x * .85 + .45, 1.15, 1.5), -8, 22, 22, (900, 700), 60)


def bars(b, kid="alex"):
    """Not saved: the clips with the fingers on the other four steerings (CB-39), turned left and right, low and braking: Captures/riders/bar-<sled>-<clip>/ and -hand/."""
    c.SCENE = NAME
    only(b)
    before = None
    for shape in [q for q in sleds.SHAPES if q != "Classic"]:
        for clip, deg in (("steer_left", LOCK), ("steer_right", -LOCK), ("crouch", 0), ("brake", 0)):
            n = f"B_{shape}_{clip}"
            sleds.place(b, n, sleds.SHAPES[shape], 0)
            rider(b, n + "_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), kid, f"{clip}_{shape.lower()}")
            hold(b, n, f"{n}/{n}_Pilot", shape)
            for part in sleds.SHAPES[shape]:
                if part in sleds.TURNING:
                    b.op("entity.transform", entity=f"{n}/{part}", rotation=steered(deg))
            if before:
                b.op("entity.setEnabled", entity=before, enabled=False)
            before = n
            shot(b, f"bar-{shape.lower()}-{clip}", (.25, 1.75, 3.6), -4, 17, 27, (700, 700), 40)
            shot(b, f"bar-{shape.lower()}-{clip}-hand", (1.15, 1.45, .95), -58, 33, 30, (700, 700), 3)


def glow(b, name="alex_hat"):
    """On the material just written: the zigzag's yarn shines faintly, so that it shows on a black hat."""
    m = b.ops[-1]["args"]["material"]
    m["params"]["emissiveFactor"] = [.20, .20, .22]
    m["textures"]["emissive"] = f"{ART}{name}_glow.png"


def materials(b):
    for look, part, maps in (("alex", "", "alex"), ("stand_in", "", "alex"), ("alex", "_hat", "alex_hat"), ("alex", "_hair", "alex_hair"), ("alex", "_hat_pale", "alex_hat"), ("alex", "_hair_hat", "alex_hair_hat"),
                             ("stand_in", "_hair", "alex_hair")):
        c.material(b, f"{MATS}rider_{look}{part}.skmat", f"Rider {look}{part}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
        b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{look}{part}.png", "normal": f"{ART}{maps}_relief.png", "metallicRoughness": f"{ART}{maps}_shine.png"}
        if part == "_hat_pale":
            glow(b)
    for name in ("alex", "alex_hat", "alex_hair", "alex_hair_hat"):
        for kind in ("relief", "shine"):
            b.op("asset.setTextureImport", path=f"{ART}{name}_{kind}.png", settings={"texture.srgb": "false"})
            b.ops[-1]["args"].pop("scene", None)
    c.material(b, f"{MATS}rider_lenses.skmat", "Rider lenses", [.018, .021, .025, .10], roughness=.08, metallic=1.0)      # so dark a mirror that the sky is only a hint in it
    b.ops[-1]["args"]["material"]["alphaMode"] = "BLEND"
    b.ops[-1]["args"]["material"]["params"]["transmission"] = [.9]


def kid_materials(b):
    for kid, tops in KIDS.items():
        for part in ("", *(f"_{q}" for q in dict.fromkeys(tops["hat"] + tops["hair"] + ("hair_hat",)) if q not in ("lenses", "glasses"))):
            c.material(b, f"{MATS}rider_{kid}{part}.skmat", f"Rider {kid}{part}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
            b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{kid}{part}.png", "normal": f"{ART}{kid}{part}_relief.png", "metallicRoughness": f"{ART}{kid}{part}_shine.png"}
            for kind in ("relief", "shine"):
                b.op("asset.setTextureImport", path=f"{ART}{kid}{part}_{kind}.png", settings={"texture.srgb": "false"})
                b.ops[-1]["args"].pop("scene", None)
    for name, maps in (("gab_wrench", "gab_wrench"), ("fred_wheel", "kid_wheel"), ("coco_wheel", "kid_wheel"), ("ben_wheel", "kid_wheel"), ("ben_book", "ben_book"), ("phil_mug", "phil_mug")):
        c.material(b, f"{MATS}rider_{name}.skmat", f"Rider {name}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
        b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{name}.png", "normal": f"{ART}{maps}_relief.png", "metallicRoughness": f"{ART}{maps}_shine.png"}
    for name in ("gab_wrench", "kid_wheel", "ben_book", "phil_mug"):
        for kind in ("relief", "shine"):
            b.op("asset.setTextureImport", path=f"{ART}{name}_{kind}.png", settings={"texture.srgb": "false"})
            b.ops[-1]["args"].pop("scene", None)
    for name in ("mel_hat", "dave_hat", "tina_band", "gab_hat", "fred_hat", "coco_hat", "marc_muffs", "ben_hat", "phil_hat"):                # in the garage's colours: a script multiplies them
        c.material(b, f"{MATS}rider_{name}_pale.skmat", f"Rider {name}_pale", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
        b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{name}_pale.png", "normal": f"{ART}{name}_relief.png", "metallicRoughness": f"{ART}{name}_shine.png"}
        glow(b, name)
    c.material(b, f"{MATS}rider_tina_lenses.skmat", "Rider tina_lenses", [.085, .035, .120, .70], roughness=.10, metallic=.6)      # sunglasses: the eyes are only just seen
    b.ops[-1]["args"]["material"]["alphaMode"] = "BLEND"
    c.material(b, f"{MATS}rider_tina_glasses.skmat", "Rider tina_glasses", [.60, .17, .60, 1], roughness=.28, metallic=0.0)


CREW = "Test_Model_Crew"


def crew(b):
    """The scene Test_Model_Crew (CB-37): Mel, Tina and Dave standing with hat and with bare hair, and riding the Classic, Alex beside them."""
    c.SCENE = CREW
    if os.path.exists(f"Scenes/{CREW}.scene"):
        with open(f"Scenes/{CREW}.scene", encoding="utf-8") as f:
            for e in json.load(f)["children"]:
                if e["name"] in ("Floor", "Standing", "Bare", *(k.capitalize() for k in ("alex", *KIDS))):
                    b.op("entity.delete", entity=e["name"])
    else:
        b.op("scene.create", name=CREW)
    kid_materials(b)
    c.prim(b, "CUBE", "Floor", "140,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for n, top, z in (("Standing", "hat", 0), ("Bare", "hair", -8)):
        b.op("entity.create", name=n, position=c.v(0, 0, z))
        for i, kid in enumerate(("alex", *KIDS)):
            rider(b, f"{n}_{kid}", n, (1.1 * (i - 1.5), 0, 0), kid, "stand", top)
    for i, kid in enumerate(("alex", *KIDS)):
        sleds.place(b, kid.capitalize(), sleds.SHAPES["Classic"], 5 + 6.0 * i)
        rider(b, f"{kid}_ride", kid.capitalize(), (0, c.SNOW_Y, c.SLED_Z), kid, "ride")
    b.op("entity.transform", entity="Camera", position=c.v(0, 1.4, 6), rotation=c.v(3, 0, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def crew_photos(b, *kids):
    """Not saved: the pictures of the crew, Captures/riders/<kid>-<what>/."""
    c.SCENE = CREW
    shot(b, "crew-front", (1.6, 1.0, 9.6), 0, 1, 18, (3000, 900))
    shot(b, "crew-back", (0, 1.0, -5.5), 180, 1, 28, (1900, 900))
    shot(b, "crew-bare", (0, 1.0, -8 + 6.4), 0, 1, 24, (1900, 900))
    for i, kid in enumerate(("alex", *KIDS)):
        if kid not in (kids or KIDS):
            continue
        x, r = 1.1 * (i - 1.5), 5 + 6.0 * i
        shot(b, f"{kid}-face", (x + .62, 1.58, 1.75), -20, 1, 23, (900, 900))
        shot(b, f"{kid}-face-front", (x, 1.58, 1.88), 0, 1, 23, (900, 900))
        shot(b, f"{kid}-face-bare", (x + .62, 1.58, -8 + 1.75), -20, 1, 23, (900, 900))
        shot(b, f"{kid}-face-bare-front", (x, 1.58, -8 + 1.88), 0, 1, 23, (900, 900))
        shot(b, f"{kid}-stand", (x + 1.0, 1.05, 4.6), -12, 2, 26, (900, 1200))
        shot(b, f"{kid}-ride-side", (r + 4.6, 1.0, -.1), -90, 3, 27, (1100, 900))
        shot(b, f"{kid}-ride", (r + 2.3, 1.5, 3.1), -37, 12, 31, (1100, 900))
        shot(b, f"{kid}-ride-behind", (r, 1.45, -4.6), 180, 9, 27, (1100, 900))
        shot(b, f"{kid}-face-side", (x - 1.75, 1.58, .62), 70, 1, 23, (900, 900))
    night(b)
    shot(b, "crew-night", (0, 1.0, 6.4), 0, 1, 24, (1900, 900))


HEADS = "Test_Model_Faces"
ROWS = ("alex", "mel", "tina", "dave", "gab", "fred", "coco", "marc", "ben", "phil")
GROUP, LINE = -66, -74                                              # how far behind the rows the group of the character select is, and the line of all heads with their own hair
STANDS = {"mel": -2.6, "alex": -1.0, "tina": .95, "dave": 2.85, "gab": 4.45, "fred": 5.95, "coco": 7.45, "marc": 9.80, "ben": 11.35, "phil": 13.75}        # where they stand in the group of the character select


def heads(b):
    """The scene Test_Model_Faces (CB-37): each kid with its own hair and its four faces in a row; behind them all in the poses of the character select, and a line of all heads."""
    c.SCENE = HEADS
    if os.path.exists(f"Scenes/{HEADS}.scene"):
        with open(f"Scenes/{HEADS}.scene", encoding="utf-8") as f:
            for e in json.load(f)["children"]:
                if e["name"] in ("Floor", "select", "line", *ROWS):
                    b.op("entity.delete", entity=e["name"])
    else:
        b.op("scene.create", name=HEADS)
    c.prim(b, "CUBE", "Floor", "50,0.5,170", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for i, kid in enumerate(ROWS):
        b.op("entity.create", name=kid, position=c.v(0, 0, -6 * i))
        for j, q in enumerate(LOOKS):
            rider(b, f"{kid}_{q}", kid, (1.2 * (j - 1.5), 0, 0), kid, f"face_{q}", "hair")
    b.op("entity.create", name="select", position=c.v(0, 0, GROUP))
    for kid, x in STANDS.items():
        rider(b, f"select_{kid}", "select", (x, 0, 0), kid, f"select_{kid}", {"alex": "hair", "tina": "shades"}.get(kid, "hat"))
    b.op("entity.create", name="line", position=c.v(0, 0, LINE))
    for i, kid in enumerate(ROWS):
        rider(b, f"line_{kid}", "line", (.60 * (i - 4.5), 0, 0), kid, "face_calm", "hair")
    for kid, mesh, at, turn in HELD:
        p = c.prim(b, "CUBE", f"held_{kid}_{mesh.split('_')[1]}", "1,1,1", parent="select", collider=False, body="NONE")
        b.op("entity.transform", entity=p, position=c.v(STANDS[kid] + at[0], at[1], at[2]), rotation=euler(turn), scale="1,1,1")
        b.op("material.setModel", entity=p, model=f"{MODELS}{mesh}.glb")
        b.op("material.assign", entity=p, kind="link", path=f"{MATS}rider_{kid}_{mesh.split('_')[1]}.skmat")
    sleds.place(b, "Sled", sleds.SHAPES["Classic"], 0)               # Mel's hand lies on its wheel
    b.op("entity.reparent", entity="Sled", parent="select")
    b.op("entity.transform", entity="select/Sled", position=c.v(STANDS["mel"] - .435 - .305, -c.SNOW_Y, .10 - .204), rotation="0,0,0")
    for kid in ("tina", "dave", "marc", "phil"):                    # theirs stand on end, the seat to the front
        n = f"Sled_{kid}"
        sleds.place(b, n, sleds.SHAPES["Classic"], 0)
        b.op("entity.reparent", entity=n, parent="select")
        b.op("entity.transform", entity=f"select/{n}", position=c.v(STANDS[kid] + UPRIGHT_AT[0] - .06 * (kid == "phil"), UPRIGHT_AT[1], UPRIGHT_AT[2]), rotation=euler(UPRIGHT_TURN))
    b.op("entity.transform", entity="Camera", position=c.v(0, 1.65, 4.5), rotation=c.v(1, 0, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=13.0)


_t = math.radians(8)                                                # how far the sled on its end leans back
UPRIGHT_TURN = [[-1, 0, 0], [0, math.sin(_t), math.cos(_t)], [0, math.cos(_t), -math.sin(_t)]]
UPRIGHT_AT = (-.93, .58, .20)


def fist(wrist, along, palm):
    """What a hand of a pose in clips.py (wrist, the fingers' way, the palm's way, in Blender's axes) holds: the middle of the grip and the way of the bar in it, in the engine's axes."""
    unit = lambda q: [x / math.sqrt(sum(y * y for y in q)) for x in q]
    f = unit(along)
    k = sum(a * b for a, b in zip(palm, f))
    n = unit([a - k * b for a, b in zip(palm, f)])
    at, bar = [w + .054 * a + .048 * b for w, a, b in zip(wrist, f, n)], cross(n, f)
    return [(q[0], q[2], -q[1]) for q in (at, bar)]


def held():
    """[(kid, mesh, place, turn)] of what is in the hands on the character select: the hands of SELECT in clips.py, and where on the wheel's rim they hold."""
    at, up = fist((.385, -.255, 1.185), (-.25, -.90, .25), (-.95, .25, 0))

    def upright(up):
        side = cross(up, (0, 0, 1))
        side = [q / math.sqrt(sum(x * x for x in side)) for q in side]
        ahead = cross(side, up)
        return [[side[i], up[i], ahead[i]] for i in range(3)]
    out = [("gab", "gab_wrench", at, upright(up))]
    level = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    for kid, wrist, palm in (("fred", (.429, -.236, .961), (-.95, 0, .30)), ("coco", (.396, -.226, 1.260), (.50, 0, .85))):
        at, _ = fist(wrist, (0, -1, 0), palm)
        k = .150 / math.hypot(palm[0], palm[2])
        out.append((kid, "kid_wheel", (at[0] + palm[0] * k, at[1] + palm[2] * k, at[2]), level))
    at, up = fist((.400, -.300, 1.115), (-.35, -.90, .10), (-.90, .35, 0))
    out.append(("phil", "phil_mug", at, level))
    at, _ = fist((-.375, -.070, .840), (-.02, -.12, -1), (0, 1, -.12))
    out.append(("ben", "kid_wheel", (at[0], at[1] - .150, at[2]), level))
    co, si = math.cos(math.radians(16)), math.sin(math.radians(16))
    out.append(("ben", "ben_book", (.100, 1.105, .225), [[co, -si, 0], [si, co, 0], [0, 0, 1]]))
    return out


HELD = held()


def night(b):
    b.op("environment.set", property="timeOfDay", value=22.0)
    b.op("environment.set", property="sunIntensity", value=.25)     # as at night in Tools/course.py
    b.op("environment.set", property="ambientLight", value=[.25, .3, .5])
    b.op("environment.set", property="ambientIntensity", value=.35)
    b.op("component.set", component="EnvironmentComponent", fields={"skyColor": {"x": .02, "y": .03, "z": .08}, "skyLightIntensity": .15})


def heads_photos(b, *rows):
    """Not saved: Captures/riders/face-<kid>-<look>-<view>/, and -small as big as in a race; select-...: the four of the character select. Rows: kids, select, night. The heads turn, the camera and the sun stay."""
    c.SCENE = HEADS
    everyone = (*ROWS, "select", "line")
    alone = lambda row: [b.op("entity.setEnabled", entity=other, enabled=other == row) for other in everyone]
    if not rows or "select" in rows:
        alone("select")
        shot(b, "select-all", (-.35, 1.0, GROUP + 10.2), 0, 0, 14.8, (2600, 900))
        shot(b, "select-seven", (2.25, 1.0, GROUP + 15.5), 0, 0, 11.6, (3400, 760))
        shot(b, "select-three", (5.95, 1.0, GROUP + 9.0), 0, 0, 15.5, (1700, 900))
        shot(b, "select-last", (11.35, 1.0, GROUP + 9.0), 0, 0, 15.5, (2300, 900))
        shot(b, "select-ten", (5.25, 1.0, GROUP + 24.0), 0, 0, 7.9, (3800, 640))
        for kid, x in STANDS.items():
            shot(b, f"select-{kid}", (x - .22 * (kid != "alex"), .95, GROUP + 5.2), 0, 0, 23, (1100, 1300))
            shot(b, f"select-{kid}-face", (x, 1.60, GROUP + 3.0), 0, 0, 17, (800, 880))
            shot(b, f"select-{kid}-three", (x + 1.7, 1.62, GROUP + 2.5), -34, 0, 17, (800, 880))
    if not rows or "line" in rows:
        alone("line")
        for view, turn in (("front", 0), ("three", -35), ("side", -90)):
            for kid in ROWS:
                b.op("entity.transform", entity=f"line/line_{kid}", rotation=c.v(0, turn, 0))
            shot(b, f"line-{view}", (0, 1.62, LINE + 9.0), 0, 0, 5.9, (4600, 700))
    for view, turn in (("front", 0), ("three", -35), ("side", -90)):
        for i, kid in enumerate(ROWS):
            if rows and kid not in rows:
                continue
            for q in LOOKS:
                b.op("entity.transform", entity=f"{kid}/{kid}_{q}", rotation=c.v(0, turn, 0))
            alone(kid)
            for j, q in enumerate(LOOKS):
                shot(b, f"face-{kid}-{q}-{view}", (1.2 * (j - 1.5), 1.62, -6 * i + 2.6), 0, 0, 14, (900, 960))
            shot(b, f"face-{kid}-small-{view}", (0, 1.62, -6 * i + 5), 0, 0, 60, (1920, 1080))
    if not rows or "night" in rows:
        alone("select")
        night(b)
        shot(b, "select-all-night", (-.35, 1.0, GROUP + 10.2), 0, 0, 14.8, (2600, 900))
        shot(b, "select-seven-night", (2.25, 1.0, GROUP + 15.5), 0, 0, 11.6, (3400, 760))
        shot(b, "select-ten-night", (5.25, 1.0, GROUP + 24.0), 0, 0, 7.9, (3800, 640))
        for kid, x in STANDS.items():
            shot(b, f"select-{kid}-night", (x, 1.60, GROUP + 3.0), 0, 0, 17, (800, 880))


# ---- The garage's gear (CB-39) -------------------------------------------------------------------------------------------------------------
GEAR = "Test_Model_Gear"
COLORS = ((1, .78, .17), (.18, .44, .85), (.86, .2, .18), (.2, .7, .3), (.95, .96, .98), (.08, .09, .11), (.55, .59, .63), (.5, .36, .82))      # as in Riders.kts
# piece: (the file, socket, offset) or (the file, the piece it is a child of, its place there), does it take the garage's colour. {kid}: that kid's own file.
PIECES = {"helmet": ("gear_helmet", "head", SOCKET, True), "horns": ("gear_horns", "head", SOCKET, False), "crown": ("gear_crown", "head", SOCKET, False), "crown_cap": ("gear_crown_cap", "head", SOCKET, True),
          "scarf": ("{kid}_scarf", "neck", (0, -.03, 0), True), "scarf_end": ("{kid}_scarf_end", "scarf", (.035, .065, -.115), True), "pack": ("{kid}_pack", "torso", (0, 0, 0), True),
          "cape_clasp": ("{kid}_cape_clasp", "torso", (0, 0, 0), False), "cape": ("{kid}_cape", "cape_clasp", (0, .280, -.100), True)}
SETS = {"helmet": ("helmet",), "viking": ("helmet", "horns"), "crown": ("crown", "crown_cap"), "scarf": ("scarf", "scarf_end"), "pack": ("pack",), "cape": ("cape_clasp", "cape")}


def gear_materials(b):
    for name in PIECES:
        c.material(b, f"{MATS}rider_gear_{name}.skmat", f"Rider gear {name}", [1, 1, 1, 1], roughness=1.0, metallic=1.0)
        b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}gear_{name}.png", "normal": f"{ART}gear_{name}_relief.png", "metallicRoughness": f"{ART}gear_{name}_shine.png"}
        if os.path.exists(f"{ART}gear_{name}_glow.png"):
            glow(b, f"gear_{name}")
        for kind in ("relief", "shine"):
            b.op("asset.setTextureImport", path=f"{ART}gear_{name}_{kind}.png", settings={"texture.srgb": "false"})
            b.ops[-1]["args"].pop("scene", None)


def geared(b, name, parent, at, kid, clip, sets, hat=(1, 1, 1), coat=(1, 1, 1), swing=0):
    """A rider with gear of the garage (names of SETS) in two colours, on the head and on the body; swing: how many degrees cape and scarf ends are lifted."""
    on_head = {"helmet", "viking", "crown"} & set(sets)
    own = {"alex": ("hat", "hair_hat", "lenses")}.get(kid) or KIDS[kid]["hat"]
    if on_head:
        under = "hair_helmet" if "crown" not in on_head and os.path.exists(f"{MODELS}{kid}_hair_helmet.glb") else "hair_hat"
        own = (under,) + (("lenses",) if kid == "alex" else ())
    path = f"{parent}/{name}" if parent else name
    rider(b, name, parent, at, kid, clip, own)
    for piece in [q for w in sets for q in SETS[w]]:
        file, on, place, tinted = PIECES[piece]
        p = c.prim(b, "CUBE", f"{name}_{piece}", "1,1,1", parent=path + (f"/{name}_{on}" if on in PIECES else ""), collider=False, body="NONE")
        child = on in PIECES
        b.op("entity.transform", entity=p, position=c.v(*place) if child else "0,0,0", rotation=f"{swing},0,0" if child else "0,0,0", scale="1,1,1")
        b.op("material.setModel", entity=p, model=f"{MODELS}{file.format(kid=kid)}.glb")
        b.op("material.assign", entity=p, kind="link", path=f"{MATS}rider_gear_{piece}.skmat")
        if tinted:                                                  # as ScriptMaterial.color does in the game
            b.op("material.assign", entity=p, kind="unlink")
            own = {"baseColor": [*(hat if on == "head" else coat), 1], "metallic": 1.0, "roughness": 1.0, "baseColorTexture": f"{ART}gear_{piece}.png", "normalMap": f"{ART}gear_{piece}_relief.png",
                   "metallicRoughnessTexture": f"{ART}gear_{piece}_shine.png"}
            if os.path.exists(f"{ART}gear_{piece}_glow.png"):
                own |= {"emissive": [.20, .20, .22], "emissiveTexture": f"{ART}gear_{piece}_glow.png"}
            b.op("material.edit", entity=p, values=own)
        if not child:
            b.op("component.add", entity=p, type="BoneAttachment")
            b.op("component.set", entity=p, component="BoneAttachment", fields={"socket": on, "offset": dict(zip("xyz", place))})
    return path


SHELF = (("helmet", "scarf"), ("viking", "pack"), ("crown", "cape"))  # the rows of the scene: every piece once on every kid


def gear(b):
    """The scene Test_Model_Gear (CB-39): the ten kids in three rows, each row with two kinds of gear, in the garage's colours; Alex and Mel riding with all of it beside them."""
    c.SCENE = GEAR
    if os.path.exists(f"Scenes/{GEAR}.scene"):
        with open(f"Scenes/{GEAR}.scene", encoding="utf-8") as f:
            for e in json.load(f)["children"]:
                if e["name"] in ("Floor", *("_".join(q) for q in SHELF)) or e["name"].startswith("Ride_"):
                    b.op("entity.delete", entity=e["name"])
    else:
        b.op("scene.create", name=GEAR)
    gear_materials(b)
    c.prim(b, "CUBE", "Floor", "60,0.5,60", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for r, sets in enumerate(SHELF):
        n = "_".join(sets)
        b.op("entity.create", name=n, position=c.v(0, 0, -7 * r))
        for i, kid in enumerate(ROWS):
            geared(b, f"{n}_{kid}", n, (.95 * (i - 4.5), 0, 0), kid, "stand", sets, COLORS[(i + 3 * r) % 8], COLORS[(i + 3 * r + 2) % 8])
    for i, kid in enumerate(("alex", "mel")):
        for r, sets in enumerate(SHELF):
            n = f"Ride_{kid}_{r}"
            sleds.place(b, n, sleds.SHAPES["Classic"], 9 + 3 * r + 10 * i)
            geared(b, f"{n}_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), kid, "ride", sets, COLORS[(2, 1, 7)[r]], COLORS[(1, 0, 2)[r]])
    b.op("entity.transform", entity="Camera", position=c.v(0, 1.5, 9), rotation=c.v(3, 0, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def gear_photos(b, *what):
    """Not saved: Captures/riders/gear-...: rows (each row from the front, the side and behind), rides (Alex and Mel), night."""
    c.SCENE = GEAR
    rows = ["_".join(q) for q in SHELF]
    rides = [f"Ride_{kid}_{r}" for kid in ("alex", "mel") for r in range(3)]
    alone = lambda *keep: [b.op("entity.setEnabled", entity=n, enabled=n in keep) for n in rows + rides]
    if not what or "rows" in what:
        for r, n in enumerate(rows):
            alone(n)
            for view, turn in (("front", 0), ("three", -40), ("side", -90), ("back", 180), ("backthree", 145)):
                for kid in ROWS:
                    b.op("entity.transform", entity=f"{n}/{n}_{kid}", rotation=c.v(0, turn, 0))
                shot(b, f"gear-{n}-{view}", (0, 1.39, -7 * r + 24), 0, 0, 3.0, (4000, 500))
    if not what or "rides" in what:
        for n in rides:
            alone(n)
            x, z = 9 + 3 * int(n[-1]) + 10 * ("mel" in n), 0
            for view, at, yaw, pitch in (("front", (1.55, 1.65, 3.0), -27, 13), ("back", (-1.5, 1.95, -3.1), 180 - 26, 17), ("side", (4.2, 1.25, -.1), -90, 4)):
                shot(b, f"gear-{n}-{view}", (x + at[0], at[1], z + at[2]), yaw, pitch, 30, (900, 900))
    if not what or "swing" in what:                                 # what a script can do with the cape and the scarf's ends: 0, 15 and 30 degrees
        alone()
        before = None
        for deg in (0, 15, 30):
            for gt, sets, kid in (("cape", ("crown", "cape"), "alex"), ("scarf", ("helmet", "scarf"), "mel")):
                n = f"Swing_{gt}_{deg}"
                sleds.place(b, n, sleds.SHAPES["Classic"], -12)
                geared(b, f"{n}_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), kid, "ride", sets, COLORS[1], COLORS[2 if gt == "cape" else 0], deg)
                if before:
                    b.op("entity.setEnabled", entity=before, enabled=False)
                before = n
                shot(b, f"gear-swing-{gt}-{deg}", (-12 + 4.2, 1.25, -.2), -90, 4, 30, (900, 900))
        b.op("entity.setEnabled", entity=before, enabled=False)
    if not what or "behind" in what:                                # the copilot behind a pack and a cape
        alone()
        before = None
        for pilot, behind, sets, clip in (("alex", "mel", ("viking", "pack"), "copilot"), ("alex", "mel", ("crown", "cape"), "copilot"), ("alex", "mel", ("viking", "pack"), "copilot_crouch"), ("alex", "mel", ("crown", "cape"), "copilot_crouch"),
                                          ("phil", "coco", ("viking", "pack"), "copilot"), ("phil", "coco", ("crown", "cape"), "copilot")):
            n = f"Behind_{pilot}_{sets[1]}_{clip}"
            sleds.place(b, n, sleds.SHAPES["Classic"], -12)
            geared(b, f"{n}_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), pilot, PILOTS.get(clip, "ride"), sets, COLORS[1], COLORS[0])
            geared(b, f"{n}_Copilot", n, (0, c.SNOW_Y, c.SLED_Z), behind, clip + "_broad" * (pilot == "phil"), ("helmet", "scarf"), COLORS[2], COLORS[3])
            if before:
                b.op("entity.setEnabled", entity=before, enabled=False)
            before = n
            for view, at, yaw, pitch in (("side", (4.4, 1.35, -.45), -90, 5), ("back", (2.6, 2.3, -2.9), 180 + 42, 20)):
                shot(b, f"gear-behind-{pilot}-{sets[1]}-{clip}-{view}", (-12 + at[0], *at[1:]), yaw, pitch, 27, (900, 800))
        b.op("entity.setEnabled", entity=before, enabled=False)
    if not what or "night" in what:
        alone(*rows[:1])
        night(b)
        for n in rows:
            alone(n)
            for kid in ROWS:
                b.op("entity.transform", entity=f"{n}/{n}_{kid}", rotation=c.v(0, 145 if "cape" in n or "pack" in n else 0, 0))
            shot(b, f"gear-{n}-night", (0, 1.39, -7 * rows.index(n) + 24), 0, 0, 3.0, (4000, 500))


def scene(b):
    c.SCENE = NAME
    if os.path.exists(f"Scenes/{NAME}.scene"):                      # made again in place: its id and its entry in the project stay
        with open(f"Scenes/{NAME}.scene", encoding="utf-8") as f:
            for e in json.load(f)["children"]:
                if e["name"] in ("Solo", "Duo", "Big", "Stand", "Faces", "Floor"):
                    b.op("entity.delete", entity=e["name"])
    else:
        b.op("scene.create", name=NAME)
    materials(b)
    c.prim(b, "CUBE", "Floor", "40,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    low = (0, c.SNOW_Y, c.SLED_Z)
    for n in ("Solo", "Duo"):
        sleds.place(b, n, sleds.SHAPES["Classic"], AT[n])
        rider(b, n + "_Pilot", n, low, "alex", "ride")
    rider(b, "Duo_Copilot", "Duo", low, "stand_in", "copilot", "hair")
    b.op("entity.create", name="Stand", position=c.v(AT["Stand"], 0, 0))
    rider(b, "Stand_Hat", "Stand", (-.75, 0, 0), "alex", "stand")
    rider(b, "Stand_Hair", "Stand", (.75, 0, 0), "alex", "stand", "hair")
    b.op("entity.create", name="Faces", position=c.v(AT["Faces"], 0, 0))
    for i, face in enumerate(FACES):
        rider(b, "Face_" + face, "Faces", (.95 * (i - 1), 0, 0), "alex", face)
    b.op("entity.transform", entity="Camera", position=c.v(0, 3.3, -6.8), rotation=c.v(14, 180, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def shot(b, name, at, yaw, pitch, fov, size=(1400, 1100), frames=12):
    b.op("scene.capture", frames=frames, view=c.v(*at), yaw=yaw, pitch=pitch, fov=fov, ui=False, width=size[0], height=size[1], out=f"Captures/riders/{name}")


def only(b, *names):
    for n in AT:
        b.op("entity.setEnabled", entity=n, enabled=n in names)


# How each clip is shown: (frames of the clip, a camera); the camera is seen from the sled: place, yaw, pitch, fov.
FRONT, BACK, SIDE, WALK = ((2.05, 1.62, 2.75), -37, 13, 32), ((1.5, 2.0, -2.9), 180 + 26, 21, 33), ((4.6, 1.20, .05), -90, 3, 24), ((4.4, 1.35, 1.9), -67, 7, 24)
FACE, LEFT, DUO = ((.62, 1.58, 1.75), -20, 1, 23), ((.25, 1.75, 3.6), -4, 14, 28), ((3.2, 1.95, 2.35), -51, 15, 31)
STRIPS = {"ride": ((0, 15, 30, 38, 45, 60), FRONT), "steer_left": ((0, 20, 40, 60), LEFT), "steer_right": ((0, 20, 40, 60), LEFT), "crouch": ((0, 20, 40, 60), SIDE), "brake": ((0, 20, 40, 60), SIDE),
          "throw_right": ((0, 2, 4, 6, 7, 10, 15, 22), LEFT), "throw_left": ((0, 2, 4, 6, 7, 10, 15, 22), LEFT), "kick_left": ((0, 2, 4, 6, 7, 10, 13, 18), LEFT),
          "kick_right": ((0, 2, 4, 6, 7, 10, 13, 18), LEFT), "hit_left": ((0, 3, 6, 10, 14, 18, 26, 42), LEFT), "hit_right": ((0, 3, 6, 10, 14, 18, 26, 42), LEFT),
          "tackle": ((0, 3, 5, 7, 9, 11, 14), SIDE), "land": ((0, 2, 4, 6, 9, 12, 16, 24), SIDE), "fall": ((0, 3, 5, 8, 10, 13, 18, 24, 28, 31, 34, 37, 39, 45), WALK),
          "run": ((0, 2, 4, 6, 8, 10, 12, 14), SIDE), "idle": ((0, 15, 30, 48, 62, 75), FRONT), "grin": ((0,), FACE), "shout": ((0,), FACE), "wink": ((0,), FACE), "cheer": ((0, 4, 8, 12, 15, 19, 23, 27), LEFT), "copilot": ((0, 20, 40, 60), BACK), "copilot_left": ((0, 20, 40, 60), DUO),
          "copilot_right": ((0, 20, 40, 60), DUO), "copilot_crouch": ((0, 20, 40, 60), DUO), "copilot_throw_right": ((0, 2, 4, 6, 7, 10, 15, 22), DUO),
          "copilot_throw_left": ((0, 2, 4, 6, 7, 10, 15, 22), DUO)}
ENDS = {"tackle": 14, "land": 24, "fall": 45, "hit_left": 42, "hit_right": 42}         # a clip played without a controller begins again
for _q, _f in (("kick", (0, 3, 5, 7, 9, 11, 14, 19)), ("hit", (0, 3, 5, 8, 12, 17, 26, 42))):            # CB-39
    for _r in ("left", "right"):
        STRIPS[f"copilot_{_q}_{_r}"] = (_f, DUO)
ENDS |= {"copilot_hit_left": 42, "copilot_hit_right": 42}
PILOTS = {"copilot_hit_left": "hit_left", "copilot_hit_right": "hit_right", "copilot_left": "steer_left", "copilot_right": "steer_right", "copilot_crouch": "crouch"}


def strips(b, *names, kid="alex"):
    """Not saved: each clip played on the Classic sled (or on the snow), the hands led by IK; Captures/riders/clip-<name>/ has its frames."""
    c.SCENE = NAME
    only(b)
    pre = "" if kid == "alex" else kid + "-"
    low, before = (0, c.SNOW_Y, c.SLED_Z), None
    for name in names or STRIPS:
        n = "Clip_" + name
        if name in ON_FOOT:
            b.op("entity.create", name=n, position="0,0,0")
            rider(b, n + "_Rider", n, (0, 0, 0), kid, name)
        else:
            sleds.place(b, n, sleds.SHAPES["Classic"], 0)
            pilot = PILOTS.get(name, "ride") if name.startswith("copilot") else name
            rider(b, n + "_Pilot", n, low, kid, pilot)
            hold(b, n, f"{n}/{n}_Pilot", "Classic")
            turned = {"steer_left": LOCK, "steer_right": -LOCK}.get(pilot, 0)
            for part in sleds.SHAPES["Classic"]:
                if part in sleds.TURNING:
                    b.op("entity.transform", entity=f"{n}/{part}", rotation=steered(turned))
            if name.startswith("copilot"):
                rider(b, n + "_Copilot", n, low, *(("stand_in", name, "hair") if kid == "alex" else (kid, name + "_broad" * (kid == "phil"))))
        if before:
            b.op("entity.setEnabled", entity=before, enabled=False)
        before = n
        frames, (at, yaw, pitch, fov) = STRIPS[name]
        b.op("scene.capture", at=",".join(str(2 * f + 1 - 2 * (f == ENDS.get(name))) for f in frames), view=c.v(*at), yaw=yaw, pitch=pitch, fov=fov, ui=False, width=620, height=700, out=f"Captures/riders/{pre}clip-{name}")


LOCK = 31.5


def duos(b, *pairs):
    """Not saved: pilot and copilot of different girth, "phil+mel": riding, leaning, low and throwing, seen from the side, the front and behind; Captures/riders/duo-<pair>-<clip>-<view>/."""
    c.SCENE = NAME
    only(b)
    before = None
    for pair in pairs:
        pilot, behind = pair.split("+")
        for clip in ("copilot", "copilot_left", "copilot_right", "copilot_crouch", "copilot_throw_right"):
            n = f"Duo_{pilot}_{behind}_{clip}"
            sleds.place(b, n, sleds.SHAPES["Classic"], 0)
            ride = PILOTS.get(clip, "ride")
            rider(b, n + "_Pilot", n, (0, c.SNOW_Y, c.SLED_Z), pilot, ride)
            hold(b, n, f"{n}/{n}_Pilot", "Classic")
            rider(b, n + "_Copilot", n, (0, c.SNOW_Y, c.SLED_Z), behind, clip + "_broad" * (pilot == "phil"))
            for part in sleds.SHAPES["Classic"]:
                if part in sleds.TURNING:
                    b.op("entity.transform", entity=f"{n}/{part}", rotation=steered({"steer_left": LOCK, "steer_right": -LOCK}.get(ride, 0)))
            if before:
                b.op("entity.setEnabled", entity=before, enabled=False)
            before = n
            for view, (at, yaw, pitch, fov) in {"side": ((4.4, 1.35, -.45), -90, 5, 26), "front": DUO, "back": BACK}.items():
                shot(b, f"duo-{pair}-{clip}-{view}", at, yaw, pitch, fov, (700, 640), 15)


# ---- Controllers ---------------------------------------------------------------------------------------------------------------------------
def controller(b, name, q):
    path = f"{CLIPS}{name}.controller.json"
    b.op("animation.editController" if os.path.exists(path) else "animation.createController", path=path, controller=q)
    b.ops[-1]["args"].pop("scene")


def state(name, loop):
    return {"name": name, "motion": name, "loop": loop}


def on_sled(shape):
    """The riding clip with the hands closed on that sled's steering, and the pilot's controller that starts from it."""
    end = "" if shape == "Classic" else "_" + shape.lower()
    return "ride" + end, "rider_pilot" + end


def game_controller(b, copilot, shape="Classic", broad=False):
    """For the game: `steer` (-1 right to 1 left, what the wheel is turned by) and `crouch` (-1 up and back on the brake, 1 low) blend the riding; triggers play the rest."""
    on, name = ("copilot", "rider_copilot") if copilot else on_sled(shape)
    end = "_broad" if copilot and broad else ""                     # the copilot behind Phil
    clip = lambda n: {"type": "clip", "clip": n}
    sides = ("copilot_left", "copilot_right", "copilot_crouch", "copilot") if copilot else ("steer_left", "steer_right", "crouch", "brake")
    bar = "" if copilot or shape == "Classic" else "_" + shape.lower()                            # the fingers on that sled's steering (CB-39)
    on, name, sides = on + end, name + end, tuple(q + end + bar for q in sides)
    riding = {"type": "blend2d", "parameterX": "steer", "parameterY": "crouch",
              "children": [{"x": x, "y": y, "motion": clip(n)} for x, y, n in ((0, 0, on), (1, 0, sides[0]), (-1, 0, sides[1]), (0, 1, sides[2]), (0, -1, sides[3]))]}
    acts = tuple(f"copilot_{q}_{r}" for q in ("throw", "kick", "hit") for r in ("left", "right")) if copilot else ("throw_left", "throw_right", "kick_left", "kick_right", "hit_left", "hit_right")
    acts = tuple(q + end for q in acts)
    go = lambda a, z, trigger, s=.08: {"from": a, "to": z, "conditions": [{"parameter": trigger, "op": "TRIGGER"}], "duration": s}
    then = lambda a, z, s=.12: {"from": a, "to": z, "hasExitTime": True, "exitTime": .95, "duration": s}
    moves = [go(None, n, n.replace("copilot_", "").replace("_broad", "")) for n in acts] + [then(n, "riding") for n in acts]
    moves += [go(None, "tackle", "tackle", .05), then("tackle", "land", .03), then("land", "riding"), go(None, "land", "land", .05), go(None, "fall", "fall", .05), then("fall", "on_foot", .1), go(None, "ride", "ride")]
    moves = [m for m in moves if m["to"] != "ride"] + [go(None, "riding", "ride")]
    foot = {"type": "blend1d", "parameter": "pace", "children": [{"threshold": 0.0, "motion": clip("idle")}, {"threshold": 4.2, "motion": clip("run")}]}
    controller(b, name, {
        "name": name, "defaultState": "riding",
        "parameters": [{"name": n, "type": "FLOAT"} for n in ("steer", "crouch", "pace")],
        "states": [state("riding", True), state("on_foot", True)] + [state(n, False) for n in (*acts, "tackle", "land", "fall")],
        "motions": {"riding": riding, "on_foot": foot}, "transitions": moves})
    return [*dict.fromkeys((on, *sides)), *acts, "tackle", "land", "fall", "idle", "run"]


SHOWS = {"pilot": ("ride", "steer_left", "steer_right", "crouch", "brake", "throw_right", "throw_left", "kick_right", "kick_left", "hit_left", "hit_right", "tackle", "land"),
         "copilot": ("copilot", "copilot_throw_right", "copilot_throw_left"), "leaning": ("copilot_left", "copilot_right", "copilot_crouch"), "foot": ("idle", "run", "fall")}


def show(b):
    """The scene Test_Model_Clips: press Play and the clips follow one another, on a sled, with a copilot and on foot (the run on the spot)."""
    c.SCENE = "Test_Model_Clips"
    if os.path.exists(f"Scenes/{c.SCENE}.scene"):
        with open(f"Scenes/{c.SCENE}.scene", encoding="utf-8") as f:
            for e in json.load(f)["children"]:
                if e["name"] in ("Floor", "Alone", "Duo", "Foot"):
                    b.op("entity.delete", entity=e["name"])
    else:
        b.op("scene.create", name=c.SCENE)
    c.prim(b, "CUBE", "Floor", "40,0.5,40", pos=c.v(0, -0.5, 0), mat=c.SNOW)
    for name, clips in SHOWS.items():
        if name == "leaning":
            continue
        loops = ("ride", "steer_left", "steer_right", "crouch", "brake", "copilot", "idle", "run")
        controller(b, "show_" + name, {"name": "show_" + name, "defaultState": clips[0], "states": [state(n, n in loops) for n in clips],
                                       "transitions": [{"from": n, "to": clips[(i + 1) % len(clips)], "hasExitTime": True, "exitTime": .97, "duration": .03 if n == "tackle" else .12} for i, n in enumerate(clips)]})
    low = (0, c.SNOW_Y, c.SLED_Z)

    def cast(path, clips, name):
        for n in clips[1:]:
            b.op("animation.apply", entity=path, animation=f"{CLIPS}{n}.skanim")
        b.op("animation.setController", entity=path, controller=f"{CLIPS}{name}.controller.json")
    for n, x in (("Alone", -1.6), ("Duo", .4)):
        sleds.place(b, n, sleds.SHAPES["Classic"], x)
        rider(b, n + "_Pilot", n, low, "alex", "ride")
        hold(b, n, f"{n}/{n}_Pilot", "Classic")
    cast("Alone/Alone_Pilot", SHOWS["pilot"], "show_pilot")
    rider(b, "Duo_Copilot", "Duo", low, "stand_in", "copilot", "hair")
    cast("Duo/Duo_Copilot", SHOWS["copilot"], "show_copilot")
    b.op("entity.create", name="Foot", position=c.v(2.4, 0, 0))
    rider(b, "Foot_Rider", "Foot", (0, 0, 0), "alex", "idle", "hair")
    cast("Foot/Foot_Rider", SHOWS["foot"], "show_foot")
    b.op("entity.transform", entity="Camera", position=c.v(.4, 1.9, 4.5), rotation=c.v(13, 0, 0))
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def tries(b, *kids):
    """Not saved: Alex, or the named kids in turns with the next one behind, on the game's controllers, with parameters set by their defaults: half a turn left with half a crouch, and a throw over a turn."""
    c.SCENE = NAME
    only(b)
    low = (0, c.SNOW_Y, c.SLED_Z)
    for i, (steer, crouch) in enumerate(((.5, .5), (-1, 0), (0, -1), (1, 1)) + (((1, 0),) if kids else ())):
        n, shape = f"Try_{i}", list(sleds.SHAPES)[i] if kids else "Classic"                # the kids: each time on another sled
        sleds.place(b, n, sleds.SHAPES[shape], 0)
        rider(b, n + "_Pilot", n, low, kids[i % len(kids)] if kids else "alex", on_sled(shape)[0])
        rider(b, n + "_Copilot", n, low, *((kids[(i + 1) % len(kids)], "copilot") if kids else ("stand_in", "copilot", "hair")))
        hold(b, n, f"{n}/{n}_Pilot", shape)
        for part in sleds.SHAPES[shape]:
            if part in sleds.TURNING:
                b.op("entity.transform", entity=f"{n}/{part}", rotation=steered(LOCK * steer))
        for who, copilot in (("Pilot", False), ("Copilot", True)):
            k = len(b.ops)
            clips = game_controller(b, copilot, shape, broad=copilot and bool(kids) and kids[i % len(kids)] == "phil")
            q = b.ops.pop(k)["args"]["controller"]
            for p in q["parameters"]:
                p["default"] = {"steer": float(steer), "crouch": float(crouch)}.get(p["name"], 0.0)
            path = f"{CLIPS}try_{i}_{who.lower()}.controller.json"
            b.op("animation.createController", path=path, controller=q)
            b.ops[-1]["args"].pop("scene")
            for m in clips if clips[0].endswith("_broad") else clips[1:]:
                b.op("animation.apply", entity=f"{n}/{n}_{who}", animation=f"{CLIPS}{m}.skanim")
            b.op("animation.setController", entity=f"{n}/{n}_{who}", controller=path)
        if i:
            b.op("entity.setEnabled", entity=f"Try_{i - 1}", enabled=False)
        shot(b, f"try-{kids[i % len(kids)]}-{i}" if kids else f"try-{i}", DUO[0], *DUO[1:], (900, 900))


# ---- The hat in the garage's colours -------------------------------------------------------------------------------------------------------
def hats(b, kid="alex"):
    """Not saved: the pale hat in each colour of the garage (GtLooks.kts), and the hat as it is."""
    c.SCENE = NAME
    only(b)
    part, pre = {"tina": "band", "marc": "muffs"}.get(kid, "hat"), "" if kid == "alex" else kid + "-"
    maps = f"{kid}_{part}"
    colors = ((1, .78, .17), (.18, .44, .85), (.86, .2, .18), (.2, .7, .3), (.95, .96, .98), (.08, .09, .11), (.55, .59, .63), None)
    for i, q in enumerate(colors):
        n = f"Hat_{i}"
        x = (i % 4 - 1.5) * .62
        rider(b, n, "", (x, -.72 * (i // 4), .6 * (i // 4)), kid, "stand")
        if q:
            path = f"{MATS}tmp_hat_{i}.skmat"
            c.material(b, path, n, [*q, 1], roughness=1.0, metallic=1.0)
            b.ops[-1]["args"]["material"]["textures"] = {"baseColor": f"{ART}{maps}_pale.png", "normal": f"{ART}{maps}_relief.png", "metallicRoughness": f"{ART}{maps}_shine.png"}
            glow(b, maps)
            b.op("material.assign", entity=f"{n}/{n}_{part}", kind="link", path=path)
    shot(b, pre + "hats", (0, 1.62, 4.6), 0, 3, 20, (2000, 1100))
    night(b)
    shot(b, pre + "hats-night", (0, 1.62, 4.6), 0, 3, 20, (2000, 1100))


def ages(b, first):
    """Not saved: the face of today beside the first one (a file `first` made with FACE = "first" in alex.py)."""
    c.SCENE = NAME
    only(b)
    for i, (face, x) in enumerate((("first", -20), ("young", 20))):
        rider(b, "Age_" + face, "", (x, 0, 0), "alex", "stand")
        if face == "first":
            b.op("material.setModel", entity="Age_" + face, model=first)
            b.op("material.assign", entity="Age_" + face, kind="link", path=f"{MATS}rider_alex.skmat")
        shot(b, f"age-{face}-1", (x + .95, 1.60, 1.62), -30, 1, 17, (900, 900))
        shot(b, f"age-{face}-2", (x, 1.58, 1.88), 0, 1, 17, (900, 900))
        shot(b, f"age-{face}-3", (x + 1.88, 1.58, .02), -90, 1, 17, (900, 900))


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
    x = AT["Solo"]
    shot(b, "alex-6-close", (x + 1.0, 1.35, 1.75), -31, 6, 34)
    shot(b, "alex-7-hands", (x + 1.15, 1.45, .75), -62, 32, 34)
    shot(b, "alex-8-feet", (x + 1.7, .9, 1.0), -62, 20, 30)
    shot(b, "alex-9-over-shoulder", (x + .55, 1.75, -1.15), 180 + 22, 38, 42)
    only(b, "Stand")
    x = AT["Stand"]
    shot(b, "stand-front", (x, .95, 5.2), 0, 1, 24, (1600, 1000))
    shot(b, "stand-back", (x, .95, -5.2), 180, 1, 24, (1600, 1000))
    shot(b, "stand-side", (x + 5.2, .95, 0), -90, 1, 20, (1100, 1100))
    shot(b, "face-hat", (x - .75 + .62, 1.58, 1.75), -20, 1, 23, (1200, 1200))
    shot(b, "face-hair", (x + .75 + .62, 1.58, 1.75), -20, 1, 23, (1200, 1200))
    shot(b, "face-hair-side", (x + .75 + 1.9, 1.62, 0), -90, 2, 23, (1200, 1200))
    shot(b, "boots", (x - .75 + .75, .42, 1.0), -37, 14, 27, (1400, 1000))
    shot(b, "boots-front", (x - .75, .35, 1.25), 0, 8, 26, (1400, 1000))
    only(b, "Faces")
    shot(b, "faces", (AT["Faces"], 1.58, 4.2), 0, 1, 14.5, (2100, 900))
    only(b, "Solo", "Duo")
    shot(b, "race-camera", (-1.1, 3.3, -6.8), 180, 14, 60, (1920, 1080))


def race(b, name):
    """Not saved: Alex on the player's GT and the stand-in on two rivals, in a real race scene."""
    c.SCENE = name
    b.op("entity.setEnabled", entity="Riders", enabled=False)
    for gt, look, top in (("Player", "alex", "hat"), ("Racer_1", "stand_in", "hair"), ("Racer_2", "stand_in", "hair")):
        rider(b, f"{gt}_Rider", gt, (0, c.SNOW_Y, c.SLED_Z), look, "ride", top)
    with open(f"Scenes/{name}.scene", encoding="utf-8") as f:
        p = next(e for e in json.load(f)["children"] if e["name"] == "Player")["components"]
    p = next(k for k in p if k["type"].endswith("Transform"))["translation"]
    for i, (dx, dz) in enumerate(((2.0, -3.6), (-2.3, 3.4))):
        b.op("scene.capture", frames=40, view=c.v(p["x"] + dx, p["y"] + 1.5, p["z"] + dz), lookAt="Player/Body", fov=46, ui=False, width=1600, height=1150, out=f"Captures/riders/start-{name}-{i}")
    b.op("scene.capture", at=",".join(str(f) for f in range(160, 560, 40)), ui=True, width=1920, height=1080, out=f"Captures/riders/race-{name}")


CAST = {"Player": "mel", "Racer_1": "tina", "Racer_2": "dave", "Racer_3": "alex", "Racer_4": "mel", "Racer_5": "tina"}


def shape_of(gt):
    """The sled a GT of the game has: Classic, or the rival's own."""
    return c.RIVAL_SLED.get(gt, "Classic")


def seat(b, gt, kid, top="hat"):
    """A finished rider on a GT, hands on that sled's own steering."""
    shape = shape_of(gt)
    rider(b, f"{gt}_Rider", gt, (0, c.SNOW_Y, c.SLED_Z), kid, on_sled(shape)[0], top)
    hold(b, gt, f"{gt}/{gt}_Rider", shape)


def crew_race(b, name, *kids):
    """Not saved: the crew on all six GTs of a real race, five sleds among them; kids: others than CAST, the player first."""
    c.SCENE = name
    b.op("entity.setEnabled", entity="Riders", enabled=False)       # the game's own riders (Riders.kts) stay away
    for gt, kid in zip(CAST, kids or CAST.values()):
        seat(b, gt, kid)
    with open(f"Scenes/{name}.scene", encoding="utf-8") as f:
        at = {e["name"]: next(k for k in e["components"] if k["type"].endswith("Transform"))["translation"] for e in json.load(f)["children"] if e["name"] in CAST}
    for gt in ("Player", "Racer_1", "Racer_2"):
        p = at[gt]
        for i, (dx, dz) in enumerate(((2.3, -4.1), (-1.9, 2.8))):
            b.op("scene.capture", frames=40, view=c.v(p["x"] + dx, p["y"] + 1.4, p["z"] + dz), lookAt=f"{gt}/Steer", fov=42, ui=False, width=1300, height=950, out=f"Captures/riders/crew-start-{name}-{gt}-{i}")
    b.op("scene.capture", at=",".join(str(f) for f in range(200, 500, 60)), ui=True, width=1920, height=1080, out=f"Captures/riders/crew-race-{name}")


def gear_race(b, name):
    """Not saved: a real race with everyone in gear of the garage, seen as the player sees it: Captures/riders/gear-race-<name>/."""
    c.SCENE = name
    b.op("entity.setEnabled", entity="Riders", enabled=False)
    for i, (gt, kid, sets) in enumerate((("Player", "alex", ("viking", "pack")), ("Racer_1", "mel", ("crown", "cape")), ("Racer_2", "coco", ("helmet", "scarf")), ("Racer_3", "phil", ("crown", "pack")), ("Racer_4", "tina", ("viking", "cape")), ("Racer_5", "ben", ("helmet", "scarf")))):
        geared(b, f"{gt}_Rider", gt, (0, c.SNOW_Y, c.SLED_Z), kid, on_sled(shape_of(gt))[0], sets, COLORS[i], COLORS[(i + 3) % 8], 15 if "cape" in sets or "scarf" in sets else 0)
        hold(b, gt, f"{gt}/{gt}_Rider", shape_of(gt))
    b.op("scene.capture", at=",".join(str(f) for f in range(20, 500, 60)), ui=True, width=1920, height=1080, out=f"Captures/riders/gear-race-{name}")


if __name__ == "__main__":
    b = c.Batch()
    {"materials": lambda b: (setattr(c, "SCENE", NAME), materials(b)), "show": show, "tries": lambda b: tries(b, *sys.argv[3:]), "duos": lambda b: duos(b, *sys.argv[3:]), "hats": lambda b: hats(b, *sys.argv[3:]), "controllers": lambda b: [game_controller(b, True), game_controller(b, True, broad=True)] + [game_controller(b, False, k) for k in sleds.SHAPES], "ages": lambda b: ages(b, sys.argv[3]), "strips": lambda b: strips(b, *[n for n in sys.argv[3:] if n not in ("alex", *KIDS)], kid=next((n for n in sys.argv[3:] if n in KIDS), "alex")), "crew": crew, "gear": gear, "gear_race": lambda b: gear_race(b, *sys.argv[3:]), "gear_photos": lambda b: gear_photos(b, *sys.argv[3:]), "heads": heads, "heads_photos": lambda b: heads_photos(b, *sys.argv[3:]), "crew_photos": lambda b: crew_photos(b, *sys.argv[3:]), "scene": scene, "photos": photos, "steerings": lambda b: steerings(b, *sys.argv[3:]), "bars": lambda b: bars(b, *sys.argv[3:]), "crew_race": lambda b: crew_race(b, *sys.argv[3:]), "race": lambda b: race(b, sys.argv[3])}[sys.argv[1]](b)
    b.write(sys.argv[2])
