"""The mountains' course geometry and the skate batch files that build them (CB-2, CB-3).

The terrain cannot be sculpted from the CLI yet (see GAME.md, "Engine gaps"), so a run is a chain of static
snow slabs going down -Z, with fences (or rock walls) on both sides. This file is the single source of each
course's layout: the slabs, the GT start grid, gates, kickers, obstacles and powder piles. COURSES holds one table
per mountain; `bluebird` is the CB-2 layout as built.

Usage: python3 Tools/course.py <section> <out.jsonl> [course] [scene, for more_racers and balance]   (course: bluebird (default), greyrock)
  sections: scene (a whole new race scene), mountain, player, looks, content, snowballs, ai, runners, managers, snow_prefabs (CB-14: made in the scene, nothing stays there),
  snow (the effects for a scene that exists), trails (CB-31: grooves in the snow, in a scene that exists; may be run again)
Then:  skate batch . <out.jsonl>
"""
import json
import math
import random
import sys

import bends


def down(*places):
    """Places given as (side, metres down the line, ...) as this file's (x, z, ...), for a course with BENDS."""
    return [(p[0], 300.0 - p[1], *p[2:]) for p in places]


COURSES = {
    # Bluebird Bowl (mountain 1: speed and first jumps): a slalom of four wide open bowls, two natural lips between them (CB-27).
    # Nothing here needs the brake.
    "bluebird": {
        "SCENE": "Bluebird", "MOUNTAIN": "bluebird", "NEXT": "greyrock",
        "HALF_WIDTH": 25.0, "START_Z": 300.0,
        # (slope length m, pitch degrees down, turn degrees, + = right; cross-section, Tools/bends.py); a natural lip where the pitch grows
        # by 8 degrees or more.
        "BENDS": [(45, 5, 0, "flat"), (80, 12, 50, "bowl"), (45, 15, 0, "flat"), (35, 24, 0, "flat"), (110, 10, -95, "bowl"),
                  (50, 14, 0, "flat"), (35, 23, 0, "flat"), (100, 11, 80, "bowl"), (60, 13, 0, "flat"), (60, 9, -40, "bowl"),
                  (50, 8, 0, "flat"), (55, 3, 0, "flat")],
        "WALL": "fence", "WALL_HALF_H": 0.75, "PRESET": "CLEAR_DAY", "TIME": 11.0,
        "GATES": down((8, 90), (5, 150), (-8, 250), (-5, 322), (8, 430), (-5, 520), (-7, 575), (0, 612)),
        "FINISH_Z": -360.0,
        "KICKERS": down((-10, 142, 3.0, 3.5, 16), (10, 335, 3.0, 3.5, 16), (0, 636, 6.0, 5.0, 18)),
        "POWDER": down((12, 220), (-12, 500)),
        "TREES": down((-20, 30), (20, 40), (-21, 75), (-18, 110), (19, 128), (-20, 160), (18, 190), (20, 235), (3, 268), (17, 285),
                      (-20, 312), (20, 350), (-19, 380), (-17, 415), (-4, 455), (20, 480), (17, 540), (18, 590)),
        "ROCKS": down((-15, 98, 1.4), (15, 165, 1.2), (-18, 205, 1.6), (14, 262, 1.3), (-15, 345, 1.5), (-14, 440, 1.2), (15, 508, 1.0),
                      (14, 565, 1.2)),
        "CRATES": down((-16, 60), (15, 300), (-13, 470), (16, 605)),
        "BARRELS": down((18, 70), (-19, 330), (12, 550)),
        "LOGS": [], "BESIDE": (100, 0),
        "MEDALS": {"gold": 32.0, "silver": 35.0, "bronze": 46.0},
    },
    # Bluebird Bowl as it was before its bends: the straight run down -Z that the tests of the race itself ride (Test_Race, Test_Trial,
    # Test_NetRace, which test_scenes.sh race makes from it). Never shipped.
    "straight": {
        "SCENE": "Test_NetRace", "MOUNTAIN": "bluebird", "NEXT": "greyrock",
        "HALF_WIDTH": 25.0, "START_Z": 300.0,
        # (slope length m, pitch degrees down): a natural lip where the pitch grows by 8 degrees or more.
        "SEGMENTS": [(40, 4), (70, 12), (60, 15), (40, 24), (70, 10), (60, 14),
                     (40, 23), (70, 11), (60, 13), (50, 8), (60, 3)],
        "WALL": "fence", "WALL_HALF_H": 0.75, "PRESET": "CLEAR_DAY", "TIME": 11.0,
        "GATES": [(8, 235), (-8, 165), (6, 110), (-6, 55), (8, -15), (-10, -90), (6, -150), (0, -185)],
        "FINISH_Z": -250.0,
        "KICKERS": [(-10, 210, 3.0, 3.5, 16), (10, 5, 3.0, 3.5, 16), (0, -215, 6.0, 5.0, 18)],
        "POWDER": [(-12, 80), (12, -115)],
        "TREES": [(-17, 48), (16, 40), (-4, 30), (19, 22), (-19, 12), (0, -2), (-15, -8), (18, -30), (-20, -40),
                  (3, -48), (17, -60), (-8, -62), (20, -100), (-20, -130), (-21, 200), (21, 150), (20, 260),
                  (-20, 250)],
        "ROCKS": [(-15, 180, 1.4), (15, 120, 1.2), (-18, 100, 1.6), (14, -75, 1.3), (-14, -165, 1.5),
                  (18, -200, 1.2), (-6, 140, 0.9), (16, 190, 1.0)],
        "CRATES": [(-16, 225), (13, 85), (-12, -110), (16, -170)],
        "BARRELS": [(18, 215), (-19, 70), (10, -135)],
        "LOGS": [],
        "MEDALS": {"gold": 31.0, "silver": 35.0, "bronze": 45.0},
    },
    # Greyrock Gulch (mountain 2: obstacles and braking): a narrow crooked canyon between rock walls (CB-27): short corners one after the
    # other, three sharp elbows, the last right after a steep drop, boulders in the line and log piles to brake around.
    "greyrock": {
        "SCENE": "Greyrock", "MOUNTAIN": "greyrock", "NEXT": "yellowpine",
        "HALF_WIDTH": 15.0, "START_Z": 300.0,
        "BENDS": [(40, 5, 0, "flat"), (50, 14, 45, "gully"), (35, 16, 0, "flat"), (45, 15, -85, "berm"), (35, 27, 0, "flat"),
                  (50, 12, 60, "gully"), (40, 17, 0, "flat"), (50, 13, 75, "berm"), (38, 28, 0, "flat"), (55, 12, -90, "berm"),
                  (45, 15, 0, "gully"), (50, 14, -50, "gully"), (45, 9, 45, "gully"), (30, 9, 0, "flat"), (55, 3, 0, "flat")],
        "WALL": "rock", "WALL_HALF_H": 1.6, "PRESET": "CLOUDY", "TIME": 15.5,
        "GATES": down((5, 68), (-4, 108), (-7, 146), (5, 225), (-4, 272), (7, 312), (-7, 395), (4, 442), (-5, 492), (3, 540)),
        "FINISH_Z": -305.0,
        "KICKERS": down((6, 256, 3.0, 3.5, 16), (-4, 574, 4.5, 4.5, 16)),
        "POWDER": down((-9, 190), (9, 420)),
        "TREES": down((-13, 20), (13, 45), (13, 112), (-13, 215), (-13, 440), (13, 565)),
        "ROCKS": down((-9, 60, 1.3), (10, 84, 1.4), (4, 130, 1.1), (11, 160, 1.3), (10, 212, 1.2), (-10, 238, 1.4), (-11, 262, 1.3),
                      (-11, 300, 1.4), (-4, 324, 1.2), (3, 352, 1.2), (10, 385, 1.5), (4, 412, 1.1), (-11, 470, 1.4), (8, 520, 1.3),
                      (-9, 548, 1.5), (11, 590, 1.3)),
        "CRATES": [],
        "BARRELS": [],
        # Log piles: (x, z, half length): three logs stacked across the line; ride round them or brake.
        "LOGS": down((8, 98, 2.4), (-8, 206, 2.4), (9, 280, 2.2), (-8, 456, 2.2), (9, 500, 2.2)),
        "BESIDE": (30, 80),
        "MEDALS": {"gold": 29.5, "silver": 33.0, "bronze": 43.0},
        # 30 m wide: no room for the outer two beside the others.
        "GRID": {"Racer_4": (6.0, 4.5), "Racer_5": (-6.0, 4.5)},
    },
    # CB-3 milestone 2. Bunny Hill (tutorial): gentle, wide, one slow dummy GT to practise on (Tutorial.kts).
    "bunny": {
        "SCENE": "BunnyHill", "MOUNTAIN": "bunny", "NEXT": "bluebird",
        "HALF_WIDTH": 30.0, "START_Z": 300.0,
        "SEGMENTS": [(40, 6), (80, 7), (80, 8), (80, 6), (80, 9), (80, 7), (80, 8), (80, 6), (60, 3)],
        "WALL": "fence", "WALL_HALF_H": 0.75, "PRESET": "CLEAR_DAY", "TIME": 10.5,
        # Gate 1 teaches steering (far right), gate 2 brings the player back to the middle.
        "GATES": [(9, 210), (0, 150)],
        "FINISH_Z": -320.0,
        "KICKERS": [(-6, 60, 4.0, 3.5, 14)],
        "POWDER": [(-6, 175)],
        "TREES": [(-27, 270), (27, 240), (-27, 120), (27, 20), (-27, -80), (27, -200)],
        "ROCKS": [], "CRATES": [], "BARRELS": [], "LOGS": [],
        "MEDALS": {"gold": 0.0, "silver": 0.0, "bronze": 0.0},     # the tutorial gives no medal (no free stars)
        "RACERS": ["Racer_1"],
        # The dummy: a slow AI GT that starts ahead and never throws or kicks.
        "AI_PROPS": {"drag": "0.03", "tuckDrag": "0.03", "aiThrowMin": "999", "aiThrowMax": "999",
                     "aiNoise": "0.0", "aiJumpChance": "0"},
        "GRID": {"Player": (0.0, 0.0), "Racer_1": (-4.0, -60.0)},
        "TUTORIAL": True,
    },
    # Yellowpine Pass (mountain 3: carving, kicks and tackles, shortcuts): forest switchbacks (CB-19). Two bowls, two gullies and three
    # hairpins with a berm outside; between the second and the third a tree island splits the run (the left lane has a kicker).
    "yellowpine": {
        "SCENE": "Yellowpine", "MOUNTAIN": "yellowpine", "NEXT": "frostbite",
        "HALF_WIDTH": 22.0, "START_Z": 300.0,
        # (slope length m, pitch degrees down, turn degrees, + = right; cross-section, Tools/bends.py)
        "BENDS": [(45, 5, 0, "flat"), (75, 13, 55, "bowl"), (45, 15, 0, "flat"), (100, 11, -135, "berm"), (75, 16, 0, "gully"),
                  (112, 11, 150, "berm"), (90, 17, 0, "flat"), (105, 11, -140, "berm"), (45, 21, 0, "flat"), (85, 12, 95, "bowl"),
                  (60, 14, -25, "gully"), (50, 9, 0, "flat"), (60, 3, 0, "flat")],
        "WALL": "fence", "WALL_HALF_H": 0.75, "PRESET": "CLEAR_DAY", "TIME": 9.0,
        # In the hairpins the gates stand on the inside.
        "GATES": down((7, 95), (-6, 150), (-9, 210), (5, 285), (9, 385), (0, 440), (-9, 580), (5, 650), (4, 718), (-6, 785), (0, 830)),
        "FINISH_Z": -582.0,
        "KICKERS": down((-11, 478, 3.0, 3.5, 16), (0, 846, 5.0, 4.0, 16)),
        "POWDER": down((-3, 262), (12, 540), (-10, 748)),
        "TREES": down((-19, 25), (19, 38), (19, 70), (-18, 125), (18, 158), (14, 205), (-20, 270), (20, 312), (-14, 372), (19, 445),
                      (-19, 525), (14, 590), (18, 665), (-16, 705), (-19, 770), (19, 800), (-19, 850)),
        # Tree islands: (x, z top, z bottom): a row of pines down the middle every 7 m.
        "ISLANDS": [(0, -160.0, -212.0)],         # 460 to 512 m down
        "ROCKS": down((-12, 135, 1.2), (12, 240, 1.1), (-13, 330, 1.2), (13, 470, 1.2), (13, 630, 1.1), (-13, 735, 1.1), (13, 820, 1.2)),
        "CRATES": down((15, 60)), "BARRELS": down((-16, 45)), "LOGS": down((12, 142, 2.2), (-12, 655, 2.4)),
        "MEDALS": {"gold": 41.0, "silver": 46.0, "bronze": 56.0},
    },
    # Frostbite Falls (mountain 4: ice, jumps over gaps): one long curl (CB-27). Down a frozen waterfall, round the foot of it and back
    # beside it, over the gap off a full-width kicker, down a second fall and out on a frozen lake that bends.
    "frostbite": {
        "SCENE": "Frostbite", "MOUNTAIN": "frostbite", "NEXT": "crashbang",
        "HALF_WIDTH": 20.0, "START_Z": 300.0,
        "BENDS": [(40, 4, 0, "flat"), (60, 12, -45, "bowl"), (35, 15, 0, "flat"), (35, 30, 0, "flat"), (120, 10, 165, "berm"),
                  (50, 14, 0, "flat"), (14, 25, 0, "flat"), (50, 12, 0, "flat"), (80, 12, -75, "bowl"), (38, 28, 0, "flat"),
                  (75, 9, -45, "bowl"), (70, 3, 0, "flat")],
        "ICE": [3, 9, 10], "GAPS": [6],
        "WALL": "rock", "WALL_HALF_H": 1.4, "PRESET": "FOGGY", "TIME": 13.0,
        # The gate before the gap stands less than 40 m above it: who falls in starts there again with speed (gapSpeed).
        "GATES": down((-6, 72), (-4, 124), (7, 195), (7, 250), (0, 298), (0, 362), (-7, 430), (4, 488), (3, 548)),
        "FINISH_Z": -305.0,
        # The gap kicker spans the whole run, its lip at the end of segment 5 (329 m down).
        "KICKERS": down((0, 321.5, 20.0, 3.6, 16), (8, 110, 3.0, 3.0, 15)),
        "POWDER": down((-10, 215), (10, 382)),
        "TREES": down((-17, 25), (17, 45), (17, 96), (-17, 172), (-17, 262), (-17, 400), (17, 440), (17, 520), (-17, 598)),
        "ROCKS": down((10, 88, 1.2), (-11, 184, 1.1), (9, 410, 1.2), (12, 555, 1.3)),
        "CRATES": [], "BARRELS": [], "LOGS": down((8, 60, 2.2), (-8, 274, 2.2)), "BESIDE": (50, 40),
        "MEDALS": {"gold": 36.5, "silver": 40.0, "bronze": 50.0},
    },
    # Mount CrashBang (mountain 5: everything): a steep night race under floodlights (CB-27): a gully, a drop into two hairpins, a bowl of
    # ice, a tree island, log piles, and an avalanche chasing the pack (Avalanche.kts).
    "crashbang": {
        "SCENE": "CrashBang", "MOUNTAIN": "crashbang", "NEXT": "",
        "HALF_WIDTH": 24.0, "START_Z": 300.0,
        "BENDS": [(40, 5, 0, "flat"), (60, 15, 40, "gully"), (35, 20, 0, "flat"), (35, 30, 0, "flat"), (100, 13, -130, "berm"),
                  (60, 18, 0, "flat"), (100, 12, 140, "berm"), (30, 14, 0, "flat"), (40, 26, 0, "flat"), (90, 12, -45, "bowl"), (70, 20, 0, "flat"),
                  (80, 14, 60, "gully"), (65, 11, -65, "bowl"), (45, 8, 0, "flat"), (60, 3, 0, "flat")],
        "ICE": [9],
        "WALL": "rock", "WALL_HALF_H": 1.6, "PRESET": "NO_FOG", "TIME": 21.5,
        "GATES": down((7, 75), (-5, 120), (-7, 180), (-3, 240), (-2, 290), (9, 350), (-5, 432), (-2, 503), (4, 547), (8, 674), (-7, 744)),
        "FINISH_Z": -531.0,
        "KICKERS": down((12, 278, 3.0, 3.5, 16), (-11, 591, 3.0, 3.5, 17), (0, 801, 6.0, 5.0, 18)),
        "POWDER": down((-12, 108), (-12, 330), (12, 654)),
        "TREES": down((-21, 15), (21, 45), (-21, 92), (21, 165), (-21, 300), (21, 469), (-21, 559), (21, 641), (-21, 729), (21, 811)),
        "ISLANDS": [(0, -283.0, -323.0)],         # 583 to 623 m down
        "ROCKS": down((-14, 60, 1.3), (14, 105, 1.4), (5, 205, 1.0), (16, 225, 1.2), (-15, 268, 1.3), (-13, 375, 1.4), (13, 499, 1.2),
                      (14, 591, 1.2), (-13, 679, 1.4), (13, 764, 1.3)),
        "CRATES": down((17, 180)), "BARRELS": down((-17, 791)), "LOGS": down((-10, 641, 2.4), (12, 529, 2.4)), "BESIDE": (70, 40),
        "MEDALS": {"gold": 40.0, "silver": 46.0, "bronze": 57.0},
        "NIGHT": True,
        "AVALANCHE": {"delay": "6.0", "startSpeed": "10.0", "maxSpeed": "21.0", "accel": "0.6"},
    },
}

def _standing():
    """Last One Standing (CB-12): the start of the endless slope; Slope.kts makes the rest while they ride."""
    return {
        "SCENE": "LastStanding", "MOUNTAIN": "standing", "NEXT": "",
        "HALF_WIDTH": 22.0, "START_Z": 300.0, "SEGMENTS": [(60, 10)],
        "WALL": "fence", "WALL_HALF_H": 0.75, "PRESET": "CLEAR_DAY", "TIME": 13.0,
        "GATES": [], "FINISH_Z": 240.0,
        "KICKERS": [], "POWDER": [], "TREES": [], "ROCKS": [], "CRATES": [], "BARRELS": [], "LOGS": [], "MEDALS": None,
        "STANDING": True, "NET_POOL": 16,
        # No end: faster and faster until nobody can outrun it (GAME.md, CB-12, has the sums).
        "AVALANCHE": {"delay": "10.0", "startSpeed": "12.0", "maxSpeed": "60.0", "accel": "0.1", "sweep": "true",
                      "stopZ": "-1000000000", "profile": ""},
    }


COURSES["standing"] = _standing()

# Optional course keys and their defaults (use() resets them for each course).
DEFAULTS = {"ICE": [], "GAPS": [], "ISLANDS": [], "NIGHT": False, "AVALANCHE": None,
            "RACERS": ["Racer_1", "Racer_2", "Racer_3", "Racer_4", "Racer_5"], "AI_PROPS": {}, "GRID": None, "TUTORIAL": False,
            "STANDING": False, "BENDS": None, "LINE": None,
            "NET_POOL": 8, "BESIDE": (140, 0)}         # BESIDE: pines and boulders next to a run with bends


def _profile():
    """Junction points (z, y) of the segments, the last one at y = 0 (the valley floor)."""
    pts = [(START_Z, 0.0)]
    for length, pitch in SEGMENTS:
        z, y = pts[-1]
        r = math.radians(pitch)
        pts.append((z - length * math.cos(r), y - length * math.sin(r)))
    drop = -pts[-1][1]
    return [(z, y + drop) for z, y in pts]


def use(course):
    """Makes `course` (a COURSES key) the current one: its values become this module's globals."""
    g = globals()
    g.update(DEFAULTS)
    g.update(COURSES[course])
    if BENDS:
        # Rock walls are higher than the nets, so they rise less with a bank.
        g["LINE"] = bends.Line(BENDS, HALF_WIDTH, START_Z, net=bends.NET if WALL == "fence" else 1.0, gaps=GAPS)
        LINE.check()
        g["SEGMENTS"] = [s[:2] for s in BENDS]
        g["PROFILE"] = [(START_Z - d, LINE.row(d)[1]) for d in LINE.joints]
    else:
        g["PROFILE"] = _profile()
    g["END_Z"] = g["PROFILE"][-1][0]
    g["GRID_Z"] = g["START_Z"] - 8.0
    g["START_LINE_Z"] = g["START_Z"] - 4.0


use("bluebird")


def surface_y(z):
    """Height of the run's surface at z (straight course: the same across its width)."""
    if z >= PROFILE[0][0]:
        return PROFILE[0][1]
    for (z0, y0), (z1, y1) in zip(PROFILE, PROFILE[1:]):
        if z1 <= z <= z0:
            t = (z0 - z) / (z0 - z1)
            return y0 + (y1 - y0) * t
    return 0.0


def at(x, z):
    """Where this file's (x, z) is in the world: (x, y, z) on the snow, and the turn about Y that faces it down the run."""
    if not LINE:
        return x, surface_y(z), z, 0.0
    wx, wy, wz, head = LINE.world(x, START_Z - z)
    return wx, wy, wz, -head


def rise(x, z, side):
    """How much higher than at x the snow is `side` metres to its right (a bowl, a gully, a berm)."""
    return LINE.lift(x + side, START_Z - z) - LINE.lift(x, START_Z - z) if LINE else 0.0


def spot(b, name, parent, x, z, up=0.0, turned=False):
    """An empty entity on the run, facing down it when `turned`."""
    wx, wy, wz, yaw = at(x, z)
    b.op("entity.create", name=name, parent=parent, position=v(wx, wy + up, wz))
    if turned and yaw:
        b.op("entity.transform", entity=f"{parent}/{name}", rotation=v(0, yaw, 0))


def pitch_at(z):
    for i, ((z0, _), (z1, _)) in enumerate(zip(PROFILE, PROFILE[1:])):
        if z1 <= z <= z0:
            return SEGMENTS[i][1]
    return 0.0


def v(x, y, z):
    return f"{x:.3f},{y:.3f},{z:.3f}"


class Batch:
    def __init__(self):
        self.ops = []

    def op(self, op_name, **args):
        args.setdefault("scene", SCENE)
        if op_name.startswith(("file.", "material.saveFile", "script.save", "project.", "scene.create")):
            args.pop("scene")
        self.ops.append({"op": op_name, "args": args})
        if op_name == "scene.create" and args["name"].startswith("Test_"):          # exports leave it out (CB-26)
            self.ops.append({"op": "project.setSceneTest", "args": {"scene": args["name"], "test": True}})

    def write(self, path):
        with open(path, "w") as f:
            for o in self.ops:
                f.write(json.dumps(o) + "\n")


def material(b, path, name, color, roughness=0.8, surface=None, emissive=None, metallic=0.0, normal=None, shader=None):
    m = {"name": name, "schema": "pbr-metallic-roughness",
         "params": {"baseColor": color, "metallicFactor": [metallic], "roughnessFactor": [roughness]},
         "version": 2}
    if normal:
        m["textures"] = {"normal": normal}
    if shader:
        m["shader"] = shader
    if surface:
        m["surface"] = surface
    if emissive:
        m["params"]["emissiveFactor"] = emissive
    if {"op": "material.saveFile", "args": {"file": path, "material": m}} not in b.ops[:200]:       # the same for every GT
        b.op("material.saveFile", file=path, material=m)


def prim(b, kind, name, half, parent=None, pos=None, rot=None, body=None, mat=None, collider=True):
    """A primitive; collider False removes its collider (decoration only). Its place and turn are its parent's (keepLocal: since the
    install of 2026-12-29 entity.reparent would keep it where it is in the scene)."""
    args = {"type": kind, "name": name, "halfExtents": half}
    if body:
        args["body"] = body
    b.op("entity.createPrimitive", **args)
    path = name
    if parent:
        b.op("entity.reparent", entity=name, parent=parent, keepLocal=True)
        path = f"{parent}/{name}"
    if not collider:
        coll = {"CUBE": "BoxCollider3D", "PLANE": "BoxCollider3D", "SPHERE": "CapsuleCollider3D",
                "CYLINDER": "CylinderCollider3D"}[kind]
        b.op("component.remove", entity=path, component=coll)
    t = {}
    if pos:
        t["position"] = pos
    if rot:
        t["rotation"] = rot
    if t:
        b.op("entity.transform", entity=path, **t)
    if mat:
        b.op("material.assign", entity=path, kind="link", path=mat)
    return path


SNOW = "Assets/Materials/snow.skmat"
SLAB_FRICTION = 0.03        # snow slabs and kickers: what the runner wheels slide on (CB-3)
FENCE = "Assets/Materials/fence_blue.skmat"
SNOW_SIDE = "Assets/Materials/snow_side.skmat"


ICE_MAT = "Assets/Materials/ice.skmat"
ICE_FRICTION = 0.015


def mountain(b):
    material(b, SNOW, "Snow", [0.93, 0.96, 1.0, 1.0], roughness=0.85, surface="snow")
    if ICE:
        material(b, ICE_MAT, "Ice", [0.62, 0.82, 0.95, 1.0], roughness=0.15, surface="ice")
    material(b, SNOW_SIDE, "Snow side", [0.80, 0.85, 0.92, 1.0], roughness=0.9, surface="snow")
    material(b, FENCE, "Fence blue", [0.18, 0.44, 0.85, 1.0], roughness=0.6, surface="wood")
    b.op("entity.create", name="Course")
    if LINE:
        bent(b)
    for i, ((length, pitch), (z0, y0), (z1, y1)) in enumerate(() if LINE else zip(SEGMENTS, PROFILE, PROFILE[1:])):
        seg = f"Seg_{i:02d}"
        b.op("entity.create", name=seg, parent="Course", position=v(0, (y0 + y1) / 2, (z0 + z1) / 2))
        b.op("entity.transform", entity=f"Course/{seg}", rotation=v(-pitch, 0, 0))
        # Each slab runs 1 m past its downhill end, buried under the next one (no gap, no step uphill).
        half_len = (length + 1) / 2
        parent = f"Course/{seg}"
        if i in GAPS:           # a gap to jump: no slab, no walls, nothing under it (a racer who falls is reset)
            continue
        ice = i in ICE
        floor = "Ice" if ice else "Floor"           # GtController grips less on a slab named Ice
        p = prim(b, "CUBE", floor, v(HALF_WIDTH, 1, half_len), parent=parent, pos=v(0, -1, -0.5),
                 mat=ICE_MAT if ice else SNOW)
        b.op("component.set", entity=p, component="RigidBody3D",
             fields={"friction": ICE_FRICTION if ice else SLAB_FRICTION})
        if not ice:
            takes_trails(b, p)
        wall = FENCE if WALL == "fence" else ROCK
        thick = 0.25 if WALL == "fence" else 1.2
        for side, x in (("FenceL", -HALF_WIDTH - thick), ("FenceR", HALF_WIDTH + thick)):
            prim(b, "CUBE", side, v(thick, WALL_HALF_H, half_len), parent=parent, pos=v(x, WALL_HALF_H, -0.5),
                 mat=wall)
        # The mountain under the run: a wide snow block down to the valley (looks only, no collider).
        depth = ((y0 + y1) / 2 + 20) / 2
        prim(b, "CUBE", "Body", v(HALF_WIDTH + 60, depth, half_len), parent=parent, pos=v(0, -2 - depth, -0.5),
             mat=SNOW_SIDE, collider=False, body="NONE")
    if STANDING:
        return endless(b)
    # The valley: a flat snow terrain at y = 0 around the finish.
    b.op("entity.create", name="Valley", position=v(0, 0, 0))
    b.op("component.add", entity="Valley", type="TerrainComponent")
    b.op("terrain.applyPreset", entity="Valley", preset="FLAT")
    layer = {"material": SNOW, "tilingMetres": 4.0, "triplanar": False, "surface": "snow"}
    b.op("component.set", entity="Valley", component="TerrainComponent",
         fields={"sizeMetres": 1024, "sampleSpacing": 4, "layers": [layer] * 4})
    b.op("environment.applyPreset", preset=PRESET)
    b.op("environment.set", property="timeOfDay", value=TIME)
    b.op("environment.set", property="sunIntensity", value=0.25 if NIGHT else 1.2)
    if NIGHT:
        b.op("environment.set", property="ambientLight", value=[0.25, 0.3, 0.5])
        b.op("environment.set", property="ambientIntensity", value=0.35)
        b.op("component.set", component="EnvironmentComponent",
             fields={"skyColor": NIGHT_SKY, "fogColor": NIGHT_SKY, "renderFog": True, "fogDensity": 0.006,
                     "skyLightIntensity": 0.15})
        b.op("component.set", component="DayNightCycleComponent", fields={"timeScale": 0.0})


def model(b, name, parent, path, mat, friction=None):
    """A mesh of the run (Tools/bends.py), solid with `friction`. Its vertices are where they stand in the world."""
    full = prim(b, "CUBE", name, "1,1,1", parent=parent, pos=v(0, 0, 0), body=None if friction is not None else "NONE", collider=False)
    b.op("material.setModel", entity=full, model=path)
    b.op("material.assign", entity=full, kind="link", path=mat)
    if friction is not None:
        b.op("component.add", entity=full, type="MeshCollider3D")
        b.op("component.set", entity=full, component="MeshCollider3D", fields={"meshRef": path})
        b.op("component.set", entity=full, component="RigidBody3D", fields={"friction": friction})


SIGN = "Assets/Materials/kicker_yellow.skmat"


def bent(b):
    """A run with bends (CB-19): its meshes, the course line for the scripts, signs outside the hairpins and the forest beside it."""
    material(b, SIGN, "Kicker yellow", [1.0, 0.78, 0.17, 1.0], roughness=0.6, surface="wood")
    made = bends.meshes(LINE, f"Assets/Models/Courses/{MOUNTAIN}", WALL_HALF_H * 2)
    for i in range(len(BENDS)):
        b.op("entity.create", name=f"Seg_{i:02d}", parent="Course")
    for i, part, path in made:
        parent = "Course" if i < 0 else f"Course/Seg_{i:02d}"
        ice = part == "Floor" and i in ICE
        if part == "Cliff":                 # a gap: its two faces, nothing solid (a racer who falls is reset)
            model(b, part, parent, path, ICE_MAT)
            continue
        mat = {"Floor": ICE_MAT if ice else SNOW, "Bank": SNOW_SIDE, "Body": SNOW_SIDE}.get(part, FENCE if WALL == "fence" else ROCK)
        model(b, "Ice" if ice else part, parent, path, mat, {"Floor": ICE_FRICTION if ice else SLAB_FRICTION, "Bank": None}.get(part, 0.5))
        if part == "Floor" and not ice:
            takes_trails(b, f"{parent}/Floor")
    b.op("component.add", entity="Course", type="ScriptComponent")
    b.op("script.setPath", entity="Course", path="Assets/Scripts/Course.kts")
    # In pieces: an export dies on one long property (a StackOverflowError at 7000 characters; reported, CB-19).
    pts = [f"{r[1]:.2f}:{r[2]:.2f}:{r[3]:.2f}" for r in LINE.rows]
    pieces = {f"line{i // 40 + 1}": ";".join(pts[i:i + 40]) for i in range(0, len(pts), 40)}
    b.op("script.editProperties", entity="Course", properties={"halfWidth": str(HALF_WIDTH), **pieces})
    b.op("entity.create", name="Signs")
    n = 0
    for (_, _, turn, shape), top, end in zip(BENDS, LINE.joints, LINE.joints[1:]):
        if shape != "berm":
            continue
        side = -1 if turn > 0 else 1
        d = top + 6
        while d < end - 4:
            n += 1
            spot(b, f"Sign_{n}", "Signs", side * (HALF_WIDTH + 0.9), START_Z - d, up=0, turned=True)
            up = rise(side * (HALF_WIDTH + 0.9), START_Z - d, -side * 0.9) + LINE.wall(side > 0, d, WALL_HALF_H * 2) - WALL_HALF_H * 2
            for part, dy, tilt in (("Upper", 0.42, -40), ("Lower", -0.42, 40)):          # an arrow head, seen from the run
                prim(b, "CUBE", part, "0.12,0.16,0.75", parent=f"Signs/Sign_{n}", pos=v(0, up + 3.2 + dy, 0), rot=v(-tilt, 0, 0),
                     mat=SIGN, collider=False, body="NONE")
            prim(b, "CYLINDER", "Pole", "0.07,2.3,0.07", parent=f"Signs/Sign_{n}", pos=v(0, up + 0.4, 0), mat=FENCE, collider=False, body="NONE")
            d += 14
    b.op("entity.create", name="Forest")
    dice, n = random.Random(19), 0
    while n < BESIDE[0]:
        r = dice.choice(LINE.rows[4:])
        side = dice.choice((-1, 1)) * dice.uniform(HALF_WIDTH + 6, HALF_WIDTH + 38)
        x, z = r[1] + math.cos(r[4]) * side, r[3] + math.sin(r[4]) * side
        if LINE.nearest(x, z)[0] < HALF_WIDTH + 5:
            continue
        n += 1
        size = dice.uniform(1.5, 2.6)
        pine = prim(b, "CUBE", f"Pine_{n}", "0.5,0.5,0.5", parent="Forest", pos=v(x, LINE.ground(x, z) - 0.3, z), collider=False, body="NONE")
        b.op("material.setModel", entity=pine, model="Assets/Models/Foliage/tree_pine_lod0.glb")
        b.op("entity.transform", entity=pine, scale=v(size, size, size))
    n = 0
    while n < BESIDE[1]:
        r, size = dice.choice(LINE.rows[4:]), dice.uniform(1.5, 5.0)
        side = dice.choice((-1, 1)) * dice.uniform(HALF_WIDTH + 5 + size * 1.4, HALF_WIDTH + 34)
        x, z = r[1] + math.cos(r[4]) * side, r[3] + math.sin(r[4]) * side
        if LINE.nearest(x, z)[0] < HALF_WIDTH + 4 + size * 1.4:
            continue
        n += 1
        prim(b, "SPHERE", f"Boulder_{n}", v(size * 1.3, size, size), parent="Forest", pos=v(x, LINE.ground(x, z) + size * 0.2, z),
             rot=v(0, dice.uniform(0, 180), 0), mat=ROCK, collider=False, body="NONE")


def endless(b):
    """The endless slope: its sky (the fog hides where the slope is still being made, the sun stands still) and Slope.kts."""
    slope_prefabs(b)
    b.op("environment.applyPreset", preset=PRESET)
    b.op("environment.set", property="timeOfDay", value=TIME)
    b.op("environment.set", property="sunIntensity", value=1.2)
    b.op("component.set", component="EnvironmentComponent", fields={"fogDensity": 0.006})
    # Off, not timeScale 0: the clock runs on with that (CB-12, reported), and a round would end at night.
    b.op("component.setEnabled", component="DayNightCycleComponent", enabled=False)
    b.op("entity.create", name="Slope")
    b.op("component.add", entity="Slope", type="ScriptComponent")
    b.op("script.setPath", entity="Slope", path="Assets/Scripts/Slope.kts")
    b.op("script.editProperties", entity="Slope",
         properties={"racers": ",".join(["Player"] + RACERS), "edge": f"{END_Z:.4f}:0", "halfWidth": str(HALF_WIDTH)})


def slope_prefabs(b):
    """What the endless slope is made of (Slope.kts spawns them): each is built in the scene, written and taken out."""
    material(b, TRUNK, "Pine trunk", [0.36, 0.26, 0.18, 1.0], roughness=0.9, surface="wood")
    material(b, KICKER_MAT, "Kicker yellow", [1.0, 0.78, 0.17, 1.0], roughness=0.6, surface="wood")
    material(b, POWDER_MAT, "Powder", [1.0, 1.0, 1.0, 1.0], roughness=1.0, surface="snow")

    def save(name):
        b.op("prefab.create", entity=name, path=f"Assets/Prefabs/Slope/{name}.prefab", overwrite=True)
        b.op("entity.delete", entity=name)

    # 60 m of slope (the origin in the middle of the surface): as mountain()'s slabs, 1 m longer, under the next one.
    b.op("entity.create", name="Slope_Slab")
    p = prim(b, "CUBE", "Floor", v(HALF_WIDTH, 1, 30.5), parent="Slope_Slab", pos=v(0, -1, -0.5), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    takes_trails(b, p)
    for side, x in (("FenceL", -HALF_WIDTH - 0.25), ("FenceR", HALF_WIDTH + 0.25)):
        prim(b, "CUBE", side, v(0.25, WALL_HALF_H, 30.5), parent="Slope_Slab", pos=v(x, WALL_HALF_H, -0.5), mat=FENCE)
    prim(b, "CUBE", "Body", v(HALF_WIDTH + 60, 20, 30.5), parent="Slope_Slab", pos=v(0, -22, -0.5), mat=SNOW_SIDE,
         collider=False, body="NONE")
    save("Slope_Slab")
    b.op("entity.create", name="Slope_Tree")
    prim(b, "CYLINDER", "Trunk", "0.35,1.6,0.35", parent="Slope_Tree", pos=v(0, 1.6, 0), mat=TRUNK)
    crown = prim(b, "CUBE", "Crown", "0.5,0.5,0.5", parent="Slope_Tree", pos=v(0, 0.5, 0), collider=False, body="NONE")
    b.op("material.setModel", entity=crown, model="Assets/Models/Foliage/tree_pine_lod0.glb")
    b.op("entity.transform", entity=crown, scale="1.6,1.6,1.6")
    save("Slope_Tree")
    prim(b, "SPHERE", "Slope_Rock", v(1.3, 0.8, 1), mat=ROCK)
    save("Slope_Rock")
    b.op("entity.create", name="Slope_Logs")
    for j, (dz, dy) in enumerate(((-0.32, 0.3), (0.32, 0.3), (0.0, 0.85))):
        prim(b, "CYLINDER", f"Log_{j + 1}", v(0.3, 2.4, 0.3), parent="Slope_Logs", pos=v(0, dy, dz), rot=v(0, 0, 90), mat=TRUNK)
    save("Slope_Logs")
    p = prim(b, "CUBE", "Slope_Kicker", v(3, 0.5, 3.5), mat=KICKER_MAT)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    save("Slope_Kicker")
    b.op("entity.create", name="Slope_Powder")
    prim(b, "SPHERE", "Mound", "3.2,0.7,3.2", parent="Slope_Powder", pos=v(0, 0, 0), mat=POWDER_MAT, collider=False, body="NONE")
    save("Slope_Powder")


GT_COLORS = {"Player": [1.0, 0.78, 0.17, 1.0], "Racer_1": [0.18, 0.44, 0.85, 1.0],
             "Racer_2": [0.55, 0.59, 0.63, 1.0], "Racer_3": [0.15, 0.15, 0.18, 1.0],
             "Racer_4": [0.92, 0.95, 0.98, 1.0], "Racer_5": [0.06, 0.16, 0.38, 1.0]}
GRID_X = {"Player": 3.0, "Racer_1": -3.0, "Racer_2": 9.0, "Racer_3": -9.0, "Racer_4": 15.0, "Racer_5": -15.0}


# How well each racer rides (GtController's aiSkill, CB-13).
AI_SKILL = {"Racer_1": 0.9, "Racer_2": 0.7, "Racer_3": 0.5, "Racer_4": 0.3, "Racer_5": 0.1}
# Per mountain (CB-13): what is added to that skill, seconds between an AI's throws, its chance of a kick at each look, of a steal.
RIVALS = {"bluebird": (-0.45, 10, 16, 0.1, 0.03), "greyrock": (-0.3, 9, 14, 0.12, 0.04), "yellowpine": (-0.3, 8, 13, 0.2, 0.06),
          "frostbite": (-0.15, 7, 12, 0.18, 0.05), "crashbang": (0.0, 7, 11, 0.18, 0.06)}


def rival_props(name):
    if MOUNTAIN not in RIVALS or name not in AI_SKILL:
        return {}
    skill, first, last = RIVALS[MOUNTAIN][:3]
    return {"aiSkill": f"{AI_SKILL[name] + skill:.2f}", "aiThrowMin": str(first), "aiThrowMax": str(last)}


def brawl_props():
    return {"aiKickChance": str(RIVALS[MOUNTAIN][3]), "aiStealChance": str(RIVALS[MOUNTAIN][4])} if MOUNTAIN in RIVALS else {}


LAT = 12.0                 # runner grip: lateralFriction x the slab friction (0.03)


def wheel(x, y, z, steer):
    """A sled runner (PHY-72 runner wheel): never spins, slides along its length with the ground's friction."""
    lat = [{"x": 0.0, "y": 0.0}, {"x": 3.0, "y": LAT * 0.9}, {"x": 20.0, "y": LAT * 0.6}]
    lon = [{"x": 0.0, "y": 0.0}, {"x": 0.06, "y": 0.5}, {"x": 0.2, "y": 0.4}]
    return {"offset": {"x": x, "y": y - 0.15, "z": z}, "radius": 0.1, "steerable": steer, "driven": not steer,
            "runner": True,
            "width": 0.1, "inertia": 0.2, "angularDamping": 0.02, "maxBrakeTorque": 120.0,
            "maxHandBrakeTorque": 0.0, "suspensionMinLength": 0.05, "suspensionMaxLength": 0.2,
            "suspensionFrequency": 2.0, "suspensionDampingRatio": 0.6,
            "longitudinalFriction": lon, "lateralFriction": lat}


def gt(b, name, ai, mat=None):
    """A GT: a Dynamic chassis with a VehicleComponent whose 4 small wheels act as runners, and its look."""
    color = GT_COLORS[name]
    if not mat:
        mat = f"Assets/Materials/gt_{name.lower()}.skmat"
        material(b, mat, f"GT {name}", color, roughness=0.4)
    x, z = GRID_X[name], GRID_Z
    if GRID and name in GRID:
        x, z = GRID[name][0], GRID_Z + GRID[name][1]
    b.op("entity.create", name=name, position=v(x, surface_y(z) + 0.7, z))
    b.op("entity.transform", entity=name, rotation=v(0, 180, 0))
    b.op("component.add", entity=name, type="BoxCollider3D")
    b.op("component.set", entity=name, component="BoxCollider3D",
         fields={"halfExtents": {"x": 0.55, "y": 0.22, "z": HALF_LENGTH}})
    b.op("component.add", entity=name, type="RigidBody3D")
    b.op("component.set", entity=name, component="RigidBody3D",
         fields={"mass": 120, "friction": 0.1, "angularDamping": 0.4, "linearDamping": 0.0})
    b.op("component.add", entity=name, type="VehicleComponent")
    wheels = [wheel(-0.5, -0.15, 0.75, True), wheel(0.5, -0.15, 0.75, True),
              wheel(-0.5, -0.15, -0.75, False), wheel(0.5, -0.15, -0.75, False)]
    b.op("component.set", entity=name, component="VehicleComponent",
         fields={"wheels": wheels, "maxPitchRollAngle": 0.7, "maxSteerAngle": 0.35,
                 "engine": {"maxTorque": 20.0, "minRpm": 1000.0, "maxRpm": 6000.0,
                            "torqueCurve": [{"x": 0.0, "y": 0.8}, {"x": 0.66, "y": 1.0}, {"x": 1.0, "y": 0.8}],
                            "inertia": 0.5, "angularDamping": 0.2},
                 "antiRollBars": [{"leftWheel": 0, "rightWheel": 1, "stiffness": 300.0},
                                  {"leftWheel": 2, "rightWheel": 3, "stiffness": 300.0}]})
    b.op("component.add", entity=name, type="ScriptComponent")
    b.op("script.setPath", entity=name, path="Assets/Scripts/GtController.kts")
    props = {"ai": "true" if ai else "false"}
    if ai:
        props.update(AI_PROPS)
        props.update(rival_props(name))
    b.op("script.editProperties", entity=name, properties=props)
    gt_parts(b, name, mat)

DARK = "Assets/Materials/gt_dark.skmat"
METAL = "Assets/Materials/gt_metal.skmat"
WHEEL_MAT = "Assets/Materials/gt_wheel.skmat"
SKI_MAT = "Assets/Materials/gt_ski.skmat"
SHINY = "Assets/Shaders/gt_shiny.glsl"          # draws what metal mirrors: our skies are one flat colour


# The models are built by Tools/models/build.sh (sculta): one mesh per material, 0 is under the runners. SNOW_Y is where they go: 3 cm above
# where the snow is when a GT rides (measured). SLED_Z: the model's
# 0 is that far before the middle of the GT, so that its box collider (HALF_LENGTH) reaches from the front ski to the runners' ends. What turns with
# the steering is modelled about the steering axis: TURN is a point of it (PY and PZ in gt_classic.sculta).
SNOW_Y = -0.495
SLED_Z = 0.11
HALF_LENGTH = 1.11
TURN = (0, SNOW_Y + 0.35, SLED_Z + 0.413)


# What the rivals ride (CB-15): one whole sled each, in their own colour (GT_COLORS). The player's and the online GTs hold every part of every sled, and
# GtLooks.kts shows the chosen ones.
RIVAL_SLED = {"Racer_1": "Shark", "Racer_2": "Retro", "Racer_3": "Comet", "Racer_4": "Rocket", "Racer_5": "Classic"}


def is_sled(part):
    """As isSled in Brawl.kts: a part of the GT, not of its riders."""
    return part in ("Body", "Frame", "RunnerL", "RunnerR", "Ski", "Strut", "Steer", "Brake") or part.startswith(("Rocket_", "Shark_", "Retro_", "Comet_"))


def every_part():
    """The parts of a GT that can be dressed as any sled: {entity: (part, mesh, material)}, those of the Classic first. The part says where it stands. An entity is named
    as in GtLooks.kts: the Classic's as its part (Steer), another sled's with its name before it (Rocket_Steer; Body is Rocket_Seat). What a sled takes over from the Classic is not made twice."""
    from models import shapes_scene as shapes
    parts = {part: (part, *look) for part, look in shapes.SHAPES["Classic"].items()}
    for options in shapes.SLOTS.values():
        for sled, chosen in options.items():
            for part, look in chosen.items():
                if options["Classic"].get(part) != look:
                    parts[part if "_" in part else f"{sled}_{'Seat' if part == 'Body' else part}"] = (part, *look)
    return parts


def painted(b, base, kind, color):
    """A copy of a material of the models in a rival's colour."""
    with open(base, encoding="utf-8") as f:
        m = json.load(f)
    m["name"], m["params"]["baseColor"] = f"{m['name']} {kind}", color
    path = base.replace("/gt_", "/").replace(".skmat", f"_{kind}.skmat")
    b.op("material.saveFile", file=path, material=m)
    return path


def sled_parts(b, name, have=(), dressed=False):
    """A GT's own look (CB-15): the parts of its sled, or of every sled when it is `dressed` by GtLooks.kts. Parts in `have` exist and are changed, the others made; those that do not
    belong on it (the old boxes, another sled's) go. The Ghost is a Classic of one material."""
    from models import shapes_scene as shapes
    grain = "Assets/Textures/gt_plastic.png"
    material(b, DARK, "GT painted steel", [0.23, 0.245, 0.29, 1.0], roughness=0.22, shader=SHINY)
    material(b, METAL, "GT bare metal", [0.78, 0.8, 0.83, 1.0], roughness=0.2, metallic=1.0, shader=SHINY)
    material(b, WHEEL_MAT, "GT black plastic", [0.17, 0.17, 0.18, 1.0], roughness=0.5, normal=grain)
    material(b, SKI_MAT, "GT moulded plastic", [0.18, 0.44, 0.85, 1.0], roughness=0.42, normal=grain)
    rival = name in RIVAL_SLED
    kind = "net" if name.startswith("Net_") else name.lower() if name in GT_COLORS else "player"
    color = GT_COLORS.get(name, GT_COLORS["Player"])
    seat = f"Assets/Materials/seat_{kind}.skmat"
    material(b, seat, f"Seat {kind}", color, roughness=0.75, normal="Assets/Textures/gt_padding.png")
    own = {shapes.SEAT: seat}
    parts = every_part() if dressed else {part: (part, *look) for part, look in shapes.SHAPES[RIVAL_SLED.get(name, "Classic")].items()}
    for old in have:
        if is_sled(old) and old not in parts:
            b.op("entity.delete", entity=f"{name}/{old}")
    for entity, (part, mesh, mat) in parts.items():
        path = f"{name}/{entity}"
        if entity not in have:
            prim(b, "CUBE", entity, "1,1,1", parent=name, collider=False, body="NONE")
        at = TURN if part in shapes.TURNING else ({"RunnerL": -0.5, "RunnerR": 0.5}.get(part, 0), SNOW_Y, SLED_Z)
        b.op("entity.transform", entity=path, position=v(*at), rotation="0,0,0", scale="1,1,1")
        b.op("material.setModel", entity=path, model=f"Assets/Models/GT/{mesh}.glb")
        if rival and part in shapes.PAINT and mat not in own:
            own[mat] = painted(b, mat, kind, color)
        b.op("material.assign", entity=path, kind="link", path=GHOST_MAT if name == "Ghost" else own.get(mat, mat))
        if dressed:
            b.op("entity.setEnabled", entity=path, enabled=entity in shapes.SHAPES["Classic"])


# What presses the trails (CB-31): (name, metres before the middle of the GT, half the distance between its two lines, half a line's width). The runners'
# lines begin under the back half of the runners, the ski's under the front ski. Two entities: one writer has one pair of lines, and 0 makes it one.
GROOVES = (("Groove", -0.6, 0.5, 0.12), ("SkiGroove", 0.8, 0.0, 0.14))
GROOVE_Y = -0.4              # 13 cm above the snow: a writer that dips under it (a landing, a lean) writes nothing


def grooves(b, name, have=()):
    for part, z, half, wide in GROOVES:
        path = f"{name}/{part}"
        if part not in have:
            b.op("entity.create", name=part, parent=name)
            b.op("component.add", entity=path, type="TrailWriterComponent")
        b.op("entity.transform", entity=path, position=v(0, GROOVE_Y, z), rotation="0,0,0")
        b.op("component.set", entity=path, component="TrailWriterComponent",
             fields={"wheels": True, "wheelHalfTrack": half, "wheelHalfBase": 0.0, "wheelRadius": wide, "wheelStrength": 0.7,
                     "contactDistance": 0.38})         # to 25 cm under the runners: less, and the lines have gaps on uneven snow at speed


def takes_trails(b, path):
    b.op("component.set", entity=path, component="RenderComponent", fields={"receiveTrails": True})


def trails(b, scene):
    """CB-31: the snow of the run takes trails (not ice, kickers or the mountain under it) and every GT presses them."""
    global SCENE
    SCENE = scene

    def look(n, path):
        if n["name"] == "Floor":
            takes_trails(b, path)
        parts = [c["name"] for c in n["children"]]
        if "Strut" in parts and any(c["type"].endswith(".RigidBody3D") for c in n["components"]):
            grooves(b, path, have=parts)
        for c in n["children"]:
            look(c, f"{path}/{c['name']}")
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        for root in json.load(f)["children"]:
            look(root, root["name"])


def gt_parts(b, name, mat):
    """A GT's look: the sled and the rider (body and helmet). No colliders: the chassis box is the collider."""
    sled_parts(b, name)
    grooves(b, name)
    prim(b, "CYLINDER", "Rider", "0.28,0.35,0.28", parent=name, pos=v(0, RIDER_Y, RIDER_Z), mat=RIDER,
         collider=False, body="NONE")
    prim(b, "SPHERE", "Helmet", "0.3,0.3,0.3", parent=name, pos=v(0, HELMET_Y, RIDER_Z), mat=mat, collider=False,
         body="NONE")


def sleds(b, scene):
    """CB-15: the GT models put on every GT of a scene that exists, in place (may be run again). The riders move to the seat."""
    global SCENE
    SCENE = scene
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        roots = json.load(f)["children"]
    riders = {n: (x, y, z) for n, _, _, (x, y, z), *_ in GUNNER_PARTS + RIDER_PARTS} | {"Rider": (0, RIDER_Y, RIDER_Z), "Helmet": (0, HELMET_Y, RIDER_Z)}
    for gt_ in roots:
        name, parts = gt_["name"], {c["name"]: c for c in gt_["children"]}
        if "Strut" not in parts and name != "Ghost":
            continue
        sled_parts(b, name, have=parts, dressed="Looks" in parts)
        if any(c["name"] == "BoxCollider3D" for c in gt_["components"]):
            b.op("component.set", entity=name, component="BoxCollider3D", fields={"halfExtents": {"x": 0.55, "y": 0.22, "z": HALF_LENGTH}})
        for part in sorted(parts.keys() & riders.keys()):
            b.op("entity.transform", entity=f"{name}/{part}", position=v(*riders[part]))


GARAGE_Y = -0.55 + 0.1425 - SNOW_Y         # the engine's cylinder is 1.425 times its scale high


def garage(b):
    """CB-3: the Garage scene: a snow floor, the player's GT on a turntable (no physics) and the camera."""
    global SCENE
    SCENE = "Garage"
    b.op("scene.create", name="Garage")
    material(b, SNOW, "Snow", [0.93, 0.96, 1.0, 1.0], roughness=0.85, surface="snow")
    prim(b, "CYLINDER", "Turntable", "3,0.1,3", pos=v(1.4, -0.55, 0), mat=SNOW_SIDE)
    prim(b, "CUBE", "Floor", "30,0.5,30", pos=v(0, -1.15, 0), mat=SNOW)
    b.op("entity.create", name="Player", position=v(1.4, GARAGE_Y, 0))
    b.op("entity.transform", entity="Player", rotation=v(0, 150, 0))
    gt_parts(b, "Player", "Assets/Materials/gt_player.skmat")
    looks(b)
    b.op("entity.transform", entity="Camera", position=v(-0.2, 2.0, 6.0), rotation=v(15, 0, 0))  # +x looks down
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)


def test_doubles(b):
    """CB-3 test scene (not shipped): the player's GT on a long 8 degree snow slab, no race manager (it rides at
    once), the snowball manager and DoublesTest (doubles input, gunner, looks)."""
    global SCENE
    SCENE = "Test_Doubles"
    b.op("scene.create", name="Test_Doubles")
    b.op("entity.create", name="Slope", position=v(0, 0, 0))
    b.op("entity.transform", entity="Slope", rotation=v(-8, 0, 0))
    p = prim(b, "CUBE", "Floor", v(40, 1, 200), parent="Slope", pos=v(0, -1, -150), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    gt(b, "Player", ai=False)
    b.op("entity.transform", entity="Player", position=v(0, 0.8, 0))
    looks(b)
    snowballs(b, racers="Player")
    b.op("component.add", entity="Camera", type="FollowCameraComponent")
    b.op("component.set", entity="Camera", component="FollowCameraComponent", fields={"targetName": "Player", "distance": 7.0, "usePlayerPresets": False})
    chase_camera(b)
    test_script(b, "LookBackTest")
    feel_test(b, SCENE, hops="1", opens="3", seconds="6.8", air="0.9")
    b.op("entity.create", name="DoublesTest")
    b.op("component.add", entity="DoublesTest", type="ScriptComponent")
    b.op("script.setPath", entity="DoublesTest", path="Assets/Scripts/Tests/DoublesTest.kts")


def test_script(b, name):
    """A script of Assets/Scripts/Tests on an entity of its own name."""
    b.op("entity.create", name=name)
    b.op("component.add", entity=name, type="ScriptComponent")
    b.op("script.setPath", entity=name, path=f"Assets/Scripts/Tests/{name}.kts")


def feel_test(b, scene, **props):
    """CB-9: FeelTest (the held jump and the speed view) on a test scene."""
    b.op("entity.create", scene=scene, name="FeelTest")
    b.op("component.add", scene=scene, entity="FeelTest", type="ScriptComponent")
    b.op("script.setPath", scene=scene, entity="FeelTest", path="Assets/Scripts/Tests/FeelTest.kts")
    if props:
        b.op("script.editProperties", scene=scene, entity="FeelTest", properties=props)


def test_jump(b):
    """CB-9 test scene (not shipped): the player's GT on a 10 degree slab, 85 m long, that ends in a 24 degree one."""
    global SCENE
    SCENE = "Test_Jump"
    b.op("scene.create", name=SCENE)
    z, y = 0.0, 0.0
    for i, (length, pitch) in enumerate(((85, 10), (200, 24))):
        b.op("entity.create", name=f"Slope_{i}", position=v(0, y, z))
        b.op("entity.transform", entity=f"Slope_{i}", rotation=v(-pitch, 0, 0))
        p = prim(b, "CUBE", "Floor", v(40, 1, length / 2), parent=f"Slope_{i}", pos=v(0, -1, -length / 2), mat=SNOW)
        b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
        z -= length * math.cos(math.radians(pitch))
        y -= length * math.sin(math.radians(pitch))
    gt(b, "Player", ai=False)
    b.op("entity.transform", entity="Player", position=v(0, 0.3, -4))
    test_script(b, "JumpTest")


def test_ai_jump(b):
    """CB-13 test scene (not shipped): three AI racers, each in its own lane of a 10 degree slab that ends in a 24 degree one:
    Racer_1 meets only that lip, Racer_2 a kicker half way down, Racer_3 (which never jumps) the lip too. AiJumpTest.kts."""
    global SCENE
    SCENE = "Test_AiJump"
    b.op("scene.create", name=SCENE)
    z, y = 0.0, 0.0
    for i, (length, pitch) in enumerate(((120, 10), (260, 24))):
        b.op("entity.create", name=f"Slope_{i}", position=v(0, y, z))
        b.op("entity.transform", entity=f"Slope_{i}", rotation=v(-pitch, 0, 0))
        p = prim(b, "CUBE", "Floor", v(40, 1, length / 2), parent=f"Slope_{i}", pos=v(0, -1, -length / 2), mat=SNOW)
        b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
        z -= length * math.cos(math.radians(pitch))
        y -= length * math.sin(math.radians(pitch))
    hx, hz, a = 4.0, 3.5, math.radians(16)
    p = prim(b, "CUBE", "Kicker_1", v(hx, 0.5, hz), parent="Slope_0", rot=v(16, 0, 0), mat=KICKER_MAT,
             pos=v(-15, -0.05 - (0.5 * math.cos(a) - hz * math.sin(a)), -70 - (0.5 * math.sin(a) + hz * math.cos(a))))
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    for name, x, chance in (("Racer_1", 0, "1"), ("Racer_2", -15, "1"), ("Racer_3", 15, "0")):
        gt(b, name, ai=True)
        b.op("entity.transform", entity=name, position=v(x, 0.3, -4))
        b.op("script.editProperties", entity=name, properties={"ai": "true", "aiNoise": "0", "aiJumpChance": chance})
    test_script(b, "AiJumpTest")


def test_on_foot(b, part="own"):
    """CB-10 test scenes (not shipped): the player and two AI racers on an 8 degree slab with a gate and a finish, the race
    and its rules; OnFootTest.kts plays `part` (own: Test_OnFoot, other: Test_OnFootOther)."""
    global SCENE
    SCENE = "Test_OnFoot" if part == "own" else "Test_OnFootOther"
    y = lambda z: z * math.tan(math.radians(8))
    b.op("scene.create", name=SCENE)
    b.op("entity.create", name="Slope", position=v(0, 0, 0))
    b.op("entity.transform", entity="Slope", rotation=v(-8, 0, 0))
    p = prim(b, "CUBE", "Floor", v(40, 1, 200), parent="Slope", pos=v(0, -1, -180), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    for name, z in (("Gate_1", -15), ("Finish", -280)):
        b.op("entity.create", name=name, position=v(0, y(z), z))
    b.op("entity.create", name="Obstacles")
    for name, x in (("Player", 0), ("Racer_1", 12), ("Racer_2", -12)):
        gt(b, name, ai=name != "Player")
        b.op("entity.transform", entity=name, position=v(x, 0.8, 0))
        if name != "Player":
            b.op("script.editProperties", entity=name, properties={"ai": "true", "aiThrowMin": "900", "aiThrowMax": "901"})
    racers = "Player,Racer_1,Racer_2"
    snowballs(b, racers=racers)
    brawl(b, racers=racers)
    b.op("script.editProperties", entity="Brawl", properties={"racers": racers, "aiKickChance": "0", "aiStealChance": "0"})
    b.op("entity.create", name="RaceManager")
    b.op("component.add", entity="RaceManager", type="ScriptComponent")
    b.op("script.setPath", entity="RaceManager", path="Assets/Scripts/RaceManager.kts")
    b.op("script.editProperties", entity="RaceManager", properties={"racers": racers, "countdown": "1"})
    b.op("component.add", entity="Camera", type="FollowCameraComponent")
    b.op("component.set", entity="Camera", component="FollowCameraComponent", fields={"targetName": "Player", "distance": 7.0, "usePlayerPresets": False})
    chase_camera(b)
    b.op("entity.create", name="OnFootTest")
    b.op("component.add", entity="OnFootTest", type="ScriptComponent")
    b.op("script.setPath", entity="OnFootTest", path="Assets/Scripts/Tests/OnFootTest.kts")
    b.op("script.editProperties", entity="OnFootTest", properties={"part": part})
    if part == "own":
        test_script(b, "LookBackTest")


def net_gt(b, name, x, z):
    """One GT of the online pool: the player's GT with its looks parts (NetRace.kts: its player's game simulates it, the
    others show it)."""
    GRID_X[name], GT_COLORS[name] = x, GT_COLORS["Player"]
    gt(b, name, ai=False, mat="Assets/Materials/gt_net.skmat")
    looks(b, name, paint="Assets/Materials/gt_net.skmat")
    b.op("entity.transform", entity=name, position=v(x, 0.7, z))


def net_grid():
    """The start places of the online GTs (x, z offset from the grid line): rows of `per` GTs, the next row 4.5 m uphill
    (behind) the first."""
    per, gap = (8, 5.0) if STANDING else (4, 6.0)
    return [((i % per - (per - 1) / 2) * gap, (i // per) * 4.5) for i in range(NET_POOL)]


def net(b):
    """CB-6: what an online race adds to a race scene: the pool of GTs Net_1..n (parked in a row in the valley until
    NetRace.kts needs them) and NetRace itself."""
    material(b, "Assets/Materials/gt_net.skmat", "GT Net", GT_COLORS["Player"], roughness=0.4)
    for i in range(NET_POOL):
        net_gt(b, f"Net_{i + 1}", 300 + i * 5, 0)
    b.op("entity.create", name="NetRace")
    b.op("component.add", entity="NetRace", type="ScriptComponent")
    b.op("script.setPath", entity="NetRace", path="Assets/Scripts/NetRace.kts")
    grid = ";".join(f"{x:.2f}:{surface_y(GRID_Z + dz) + 0.7:.2f}:{GRID_Z + dz:.2f}" for x, dz in net_grid())
    b.op("script.editProperties", entity="NetRace",
         properties={"offline": ",".join(["Player"] + RACERS), "pool": str(NET_POOL), "grid": grid})


def test_brawl(b):
    """CB-3 test scene (not shipped): the player and Racer_1 side by side on a long slab, the brawl manager (AI
    kicks off) and BrawlTest."""
    global SCENE
    SCENE = "Test_Brawl"
    b.op("scene.create", name="Test_Brawl")
    b.op("entity.create", name="Slope", position=v(0, 0, 0))
    b.op("entity.transform", entity="Slope", rotation=v(-8, 0, 0))
    p = prim(b, "CUBE", "Floor", v(40, 1, 200), parent="Slope", pos=v(0, -1, -150), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    gt(b, "Player", ai=False)
    b.op("entity.transform", entity="Player", position=v(0, 0.8, 0))
    gt(b, "Racer_1", ai=True)
    b.op("entity.transform", entity="Racer_1", position=v(2.4, 0.8, 0))
    brawl(b, racers="Player,Racer_1")
    b.op("script.editProperties", entity="Brawl", properties={"racers": "Player,Racer_1", "aiKickChance": "0", "aiStealChance": "0"})
    b.op("entity.create", name="BrawlTest")
    b.op("component.add", entity="BrawlTest", type="ScriptComponent")
    b.op("script.setPath", entity="BrawlTest", path="Assets/Scripts/Tests/BrawlTest.kts")


def test_steal(b):
    """CB-8 test scene (not shipped): a duo and Racer_1 side by side on a long slab; the AI steals as soon as it may."""
    global SCENE
    SCENE = "Test_Steal"
    b.op("scene.create", name="Test_Steal")
    b.op("entity.create", name="Slope", position=v(0, 0, 0))
    b.op("entity.transform", entity="Slope", rotation=v(-8, 0, 0))
    p = prim(b, "CUBE", "Floor", v(40, 1, 200), parent="Slope", pos=v(0, -1, -150), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    takes_trails(b, p)
    gt(b, "Player", ai=False)
    b.op("entity.transform", entity="Player", position=v(0, 0.8, 0))
    looks(b)
    gt(b, "Racer_1", ai=True)
    b.op("entity.transform", entity="Racer_1", position=v(2.4, 0.8, 0))
    brawl(b)
    b.op("script.editProperties", entity="Brawl",
         properties={"racers": "Player,Racer_1", "aiKickChance": "0", "aiStealChance": "1", "aiStealFrom": "3", "aiStealCooldown": "60"})
    snow(b)             # for the pictures of the scenario trails-steal (CB-31)
    b.op("entity.create", name="StealTest")
    b.op("component.add", entity="StealTest", type="ScriptComponent")
    b.op("script.setPath", entity="StealTest", path="Assets/Scripts/Tests/StealTest.kts")


def test_landing(b):
    """CB-11 test scene (not shipped): the player and two AI racers on a long slab; LandingTest.kts puts them in the
    player's way."""
    global SCENE
    SCENE = "Test_Landing"
    b.op("scene.create", name=SCENE)
    b.op("entity.create", name="Slope", position=v(0, 0, 0))
    b.op("entity.transform", entity="Slope", rotation=v(-12, 0, 0))
    p = prim(b, "CUBE", "Floor", v(40, 1, 300), parent="Slope", pos=v(0, -1, -250), mat=SNOW)
    b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    b.op("entity.create", name="Obstacles")
    for name, x in (("Player", 0), ("Racer_1", 14), ("Racer_2", -14)):
        gt(b, name, ai=name != "Player")
        b.op("entity.transform", entity=name, position=v(x, 0.8, 0))
        if name != "Player":
            b.op("script.editProperties", entity=name, properties={"ai": "true", "aiThrowMin": "900", "aiThrowMax": "901"})
    racers = "Player,Racer_1,Racer_2"
    brawl(b, racers=racers)
    b.op("script.editProperties", entity="Brawl", properties={"racers": racers, "aiKickChance": "0", "aiStealChance": "0"})
    b.op("entity.create", name="LandingTest")
    b.op("component.add", entity="LandingTest", type="ScriptComponent")
    b.op("script.setPath", entity="LandingTest", path="Assets/Scripts/Tests/LandingTest.kts")


def test_progress(b):
    """CB-3 test scene (not shipped): Progress (bluebird -> greyrock) and ProgressTest."""
    global SCENE
    SCENE = "Test_Progress"
    b.op("scene.create", name="Test_Progress")
    for name, path in (("Progress", "Assets/Scripts/Progress.kts"), ("ProgressTest", "Assets/Scripts/Tests/ProgressTest.kts")):
        b.op("entity.create", name=name)
        b.op("component.add", entity=name, type="ScriptComponent")
        b.op("script.setPath", entity=name, path=path)
    b.op("script.editProperties", entity="Progress", properties={"mountain": "bluebird", "next": "greyrock"})


RIDER = "Assets/Materials/rider.skmat"
CHROME = "Assets/Materials/chrome.skmat"
# CB-3 looks: the doubles gunner, off by default. (name, kind, half extents, position, rotation, material: "paint" or "rider")
GUNNER_PARTS = [
    ("Gunner", "CYLINDER", "0.25,0.3,0.25", (0, 0.39, -0.92), (0, 0, 0), "rider"),
    ("GunnerHelmet", "SPHERE", "0.27,0.27,0.27", (0, 0.84, -0.92), (0, 0, 0), "paint"),
]
RIDER_Y, HELMET_Y, RIDER_Z = 0.43, 0.93, -0.33         # they sit on the seat, the wheel before their chest
# CB-6: what the rider wears (GtLooks.kts: hat and gear), placed on the rider's helmet and back.
RIDER_PARTS = [
    ("Beanie_Brim", "CYLINDER", "0.32,0.06,0.32", (0, 0.92, RIDER_Z), (0, 0, 0), "rider"),
    ("Beanie_Pom", "SPHERE", "0.11,0.11,0.11", (0, 1.18, RIDER_Z), (0, 0, 0), "chrome"),
    ("Viking_HornL", "CYLINDER", "0.06,0.18,0.06", (-0.32, 1.02, RIDER_Z), (0, 0, 35), "chrome"),
    ("Viking_HornR", "CYLINDER", "0.06,0.18,0.06", (0.32, 1.02, RIDER_Z), (0, 0, -35), "chrome"),
    ("Crown_Band", "CYLINDER", "0.2,0.07,0.2", (0, 1.19, RIDER_Z), (0, 0, 0), "gold"),
    ("Crown_Gem", "SPHERE", "0.07,0.07,0.07", (0, 1.28, RIDER_Z), (0, 0, 0), "gold"),
    ("Scarf_Ring", "CYLINDER", "0.31,0.07,0.31", (0, 0.64, RIDER_Z), (0, 0, 0), "rider"),
    ("Scarf_Tail", "CUBE", "0.07,0.03,0.32", (0.14, 0.60, RIDER_Z - 0.55), (10, 0, 0), "rider"),
    ("Pack_Bag", "CUBE", "0.2,0.22,0.11", (0, 0.38, RIDER_Z - 0.33), (0, 0, 0), "rider"),
    ("Pack_Roll", "CYLINDER", "0.08,0.24,0.08", (0, 0.66, RIDER_Z - 0.33), (0, 0, 90), "chrome"),
    ("Cape_Cloth", "CUBE", "0.27,0.02,0.4", (0, 0.43, RIDER_Z - 0.5), (38, 0, 0), "rider"),
]
GOLD = "Assets/Materials/gold.skmat"


def emitter(b, name, parent=None, **fields):
    """A particle emitter that waits for its script (Snow.kts): no rate, no burst, playing."""
    b.op("entity.create", name=name, **({"parent": parent} if parent else {}))
    path = f"{parent}/{name}" if parent else name
    b.op("component.add", entity=path, type="ParticleEmitter")
    b.op("component.set", entity=path, component="ParticleEmitter", fields={"emissionRate": 0.0, "burstCount": 0, "looping": True, **fields})
    return path


def snow_prefabs(b):
    """The snow effects (CB-14, Snow.kts spawns them), pictures by Tools/snow_art.py."""
    def rgba(r, g, bl, a):
        return {"x": r, "y": g, "z": bl, "w": a}

    def xyz(x, y, z):
        return {"x": x, "y": y, "z": z}

    def save(name):
        b.op("prefab.create", entity=name, path=f"Assets/Prefabs/Snow/{name}.prefab", overwrite=True)
        b.op("entity.delete", entity=name)

    # Lit by the scene (CB-30): one set for day and night. Twice the light (litBrightness, CB-31), or white powder in the sun is just as bright as the snow behind it; its shade shows it too:
    # below in the picture (Tools/snow_art.py), all over on the grains. The stars are not lit: they shine.
    powder = {"texturePath": "Assets/Textures/snow_puff.png", "lit": True, "litBrightness": 2.0, "startColor": rgba(1, 1, 1, 0.95), "endColor": rgba(1, 1, 1, 0.0)}
    grains = {"lit": True, "litBrightness": 2.0, "startColor": rgba(0.82, 0.88, 0.97, 1.0), "endColor": rgba(0.82, 0.88, 0.97, 0.6), "softness": 0.0, "gravity": xyz(0, -9.8, 0), "startSize": 0.09, "endSize": 0.05}
    # Behind the runners all the time: small, low and short, so it never hides the run from the camera behind it.
    emitter(b, "Snow_Spray", maxParticles=200, shape="CONE", coneAngle=32.0, shapeRadius=0.55, lifetimeMin=0.25, lifetimeMax=0.6,
            speedMin=1.5, speedMax=4.0, endSpeedScale=0.3, gravity=xyz(0, -3, 0), startSize=0.16, endSize=0.6, softness=0.4, **powder)
    emitter(b, "Grains", "Snow_Spray", maxParticles=100, shape="CONE", coneAngle=38.0, shapeRadius=0.5, lifetimeMin=0.3, lifetimeMax=0.7,
            speedMin=3.0, speedMax=6.5, **grains)
    # At the front ski (CB-15): 1.8 m before the runners' end.
    front = emitter(b, "Front", "Snow_Spray", maxParticles=40, shape="CONE", coneAngle=40.0, shapeRadius=0.16, lifetimeMin=0.2, lifetimeMax=0.45,
                    speedMin=1.0, speedMax=2.8, endSpeedScale=0.3, gravity=xyz(0, -3, 0), startSize=0.12, endSize=0.4, softness=0.4, **powder)
    b.op("entity.transform", entity=front, position=v(0, 0, 1.82))
    save("Snow_Spray")
    # A landing, a fall.
    emitter(b, "Snow_Puff", maxParticles=120, shape="CONE", coneAngle=78.0, shapeRadius=0.7, lifetimeMin=0.4, lifetimeMax=1.0,
            speedMin=2.0, speedMax=6.0, endSpeedScale=0.1, gravity=xyz(0, -1.5, 0), startSize=0.4, endSize=1.5, softness=0.4, **powder)
    emitter(b, "Grains", "Snow_Puff", maxParticles=80, shape="CONE", coneAngle=55.0, shapeRadius=0.7, lifetimeMin=0.5, lifetimeMax=1.0,
            speedMin=3.0, speedMax=8.0, **grains)
    save("Snow_Puff")
    # A snowball that hits something.
    emitter(b, "Snow_Burst", maxParticles=60, shape="SPHERE", shapeRadius=0.15, lifetimeMin=0.25, lifetimeMax=0.55,
            speedMin=1.5, speedMax=4.0, endSpeedScale=0.1, startSize=0.3, endSize=0.95, softness=0.2, **powder)
    emitter(b, "Grains", "Snow_Burst", maxParticles=60, shape="SPHERE", shapeRadius=0.15, lifetimeMin=0.4, lifetimeMax=0.8,
            speedMin=3.0, speedMax=7.0, **{**grains, "startSize": 0.13})
    save("Snow_Burst")
    # Stars fly off a rider knocked off, then go round their head: the script moves Ring on a circle.
    star = {"texturePath": "Assets/Textures/snow_star.png", "startColor": rgba(1, 1, 1, 1), "endColor": rgba(1, 1, 1, 0.9), "softness": 0.0}
    emitter(b, "Snow_Stars", maxParticles=24, shape="CONE", coneAngle=65.0, shapeRadius=0.3, lifetimeMin=0.6, lifetimeMax=1.0, speedMin=3.0, speedMax=5.5,
            endSpeedScale=0.4, gravity=xyz(0, -4, 0), startSize=0.55, endSize=0.1, **star)
    emitter(b, "Ring", "Snow_Stars", maxParticles=24, shape="POINT", lifetimeMin=0.45, lifetimeMax=0.45, speedMin=0.0, speedMax=0.0, startSize=0.38, endSize=0.12, **star)
    save("Snow_Stars")


def snow(b, scene=None):
    """CB-14: spray, puffs, bursts and stars (Snow.kts), in the scene being made or added to one that exists."""
    global SCENE
    SCENE = scene or SCENE
    b.op("entity.create", name="Snow")
    b.op("component.add", entity="Snow", type="ScriptComponent")
    b.op("script.setPath", entity="Snow", path="Assets/Scripts/Snow.kts")
    b.op("script.editProperties", entity="Snow", properties={"racers": ",".join(["Player"] + RACERS)})


def rider_parts(b, name="Player"):
    material(b, GOLD, "Gold", [1.0, 0.78, 0.17, 1.0], roughness=0.3)
    _parts(b, name, RIDER_PARTS, {"chrome": CHROME, "rider": RIDER, "gold": GOLD})


def _parts(b, name, parts, mats):
    for part, kind, half, pos, rot, mat in parts:
        prim(b, kind, part, half, parent=name, pos=v(*pos), rot=v(*rot), mat=mats[mat], collider=False, body="NONE")
        b.op("entity.setEnabled", entity=f"{name}/{part}", enabled=False)


def looks(b, name="Player", paint=None):
    """The parts of a GT that GtLooks.kts dresses (every sled, CB-15; the gunner, hats and gear) and that script."""
    material(b, CHROME, "Chrome", [0.8, 0.82, 0.86, 1.0], roughness=0.2)
    paint = paint or f"Assets/Materials/gt_{name.lower()}.skmat"
    from models import shapes_scene as shapes
    sled_parts(b, name, have=shapes.SHAPES["Classic"], dressed=True)
    _parts(b, name, GUNNER_PARTS, {"paint": paint, "rider": RIDER})
    rider_parts(b, name)
    # The script that applies the chosen looks sits on a child (the chassis already runs GtController).
    b.op("entity.create", name="Looks", parent=name)
    b.op("component.add", entity=f"{name}/Looks", type="ScriptComponent")
    b.op("script.setPath", entity=f"{name}/Looks", path="Assets/Scripts/GtLooks.kts")


def player(b):
    material(b, RIDER, "Rider jacket", [0.18, 0.44, 0.85, 1.0], roughness=0.7)
    gt(b, "Player", ai=False)
    b.op("component.add", entity="Camera", type="FollowCameraComponent")
    b.op("component.set", entity="Camera", component="FollowCameraComponent",
         fields={"targetName": "Player", "distance": 7.0, "pivotHeight": 1.6, "pitch": 14.0,
                 "usePlayerPresets": False, "followSharpness": 10.0, "autoAlignDelay": 0.3,
                 "autoAlignSharpness": 4.0, "autoAlignMaxAngle": 120.0})
    b.op("component.set", entity="Camera", component="CameraComponent", fields={"fov": 60.0, "farPlane": 900.0 if STANDING else 1500.0})
    chase_camera(b)


def chase_camera(b):
    """CB-9, CB-20: the view widens with speed, shakes on landings and hits, turns round (ChaseCamera.kts)."""
    b.op("component.set", entity="Camera", component="FollowCameraComponent", fields={"shakeMaxOffset": 0.25, "shakeMaxRoll": 3.0})
    b.op("component.add", entity="Camera", type="ScriptComponent")
    b.op("script.setPath", entity="Camera", path="Assets/Scripts/ChaseCamera.kts")


GATE_HALF = 6.0                      # a gate is 12 m wide
KICKER_MAT = "Assets/Materials/kicker_yellow.skmat"
GATE_BLUE = "Assets/Materials/gate_blue.skmat"
GATE_YELLOW = "Assets/Materials/gate_yellow.skmat"
TRUNK = "Assets/Materials/trunk.skmat"
ROCK = "Assets/Materials/rock.skmat"


def segment_of(z):
    for i, ((z0, _), (z1, _)) in enumerate(zip(PROFILE, PROFILE[1:])):
        if z1 <= z <= z0:
            return i
    raise ValueError(z)


def arch(b, name, x, z, half, mat, height=3.6):
    """A gate-like arch: a marker entity on the run with two poles and a banner (no colliders)."""
    spot(b, name, "Gates", x, z, turned=True)
    path = f"Gates/{name}"
    for side, px in (("PoleL", -half), ("PoleR", half)):
        prim(b, "CYLINDER", side, v(0.12, height / 2, 0.12), parent=path, pos=v(px, height / 2 + rise(x, z, px), 0), mat=mat,
             collider=False, body="NONE")
    prim(b, "CUBE", "Banner", v(half, 0.4, 0.05), parent=path, pos=v(0, height, 0), mat=mat, collider=False,
         body="NONE")


def content(b):
    material(b, KICKER_MAT, "Kicker yellow", [1.0, 0.78, 0.17, 1.0], roughness=0.6, surface="wood")
    material(b, GATE_BLUE, "Gate blue", [0.18, 0.44, 0.85, 1.0], roughness=0.5)
    material(b, GATE_YELLOW, "Gate yellow", [1.0, 0.78, 0.17, 1.0], roughness=0.5)
    material(b, TRUNK, "Pine trunk", [0.36, 0.26, 0.18, 1.0], roughness=0.9, surface="wood")
    material(b, POWDER_MAT, "Powder", [1.0, 1.0, 1.0, 1.0], roughness=1.0, surface="snow")
    b.op("entity.create", name="Gates")
    arch(b, "Start", 0, START_LINE_Z, HALF_WIDTH, GATE_BLUE, height=5)
    for i, (x, z) in enumerate(GATES, start=1):
        arch(b, f"Gate_{i}", x, z, GATE_HALF, GATE_YELLOW if i % 2 else GATE_BLUE)
    if not STANDING:
        arch(b, "Finish", 0, FINISH_Z, HALF_WIDTH, GATE_YELLOW, height=5)
    # Kickers: a yellow box tilted up toward -Z, sunk in the slab so its uphill edge meets the snow.
    b.op("entity.create", name="Jumps")
    for i, (x, z, hx, hz, ang) in enumerate(KICKERS, start=1):
        seg = segment_of(z)
        (z0, y0), (z1, y1) = PROFILE[seg], PROFILE[seg + 1]
        pitch = math.radians(SEGMENTS[seg][1])
        local_z = (z - (z0 + z1) / 2) / math.cos(pitch)
        a = math.radians(ang)
        y_c = -0.05 - (0.5 * math.cos(a) - hz * math.sin(a))
        z_c = local_z - (0.5 * math.sin(a) + hz * math.cos(a))  # uphill edge at local_z
        name = f"Kicker_{i}"
        if LINE:              # in a frame of its own that faces down the run; the slope's tilt is in the kicker's
            spot(b, f"Ramp_{i}", "Jumps", x, z, turned=True)
            z_c -= local_z
            path = prim(b, "CUBE", name, v(hx, 0.5, hz), parent=f"Jumps/Ramp_{i}", rot=v(ang - SEGMENTS[seg][1], 0, 0), mat=KICKER_MAT,
                        pos=v(0, y_c * math.cos(pitch) + z_c * math.sin(pitch), z_c * math.cos(pitch) - y_c * math.sin(pitch)))
            b.op("component.set", entity=path, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
            continue
        path = prim(b, "CUBE", name, v(hx, 0.5, hz), parent=f"Course/Seg_{seg:02d}", pos=v(x, y_c, z_c),
                    rot=v(ang, 0, 0), mat=KICKER_MAT)
        b.op("component.set", entity=path, component="RigidBody3D", fields={"friction": SLAB_FRICTION})
    # Powder piles: a soft mound (no collider) the racers ride through to refill snowballs.
    b.op("entity.create", name="Pickups")
    for i, (x, z) in enumerate(POWDER, start=1):
        spot(b, f"Powder_{i}", "Pickups", x, z)
        prim(b, "SPHERE", "Mound", "3.2,0.7,3.2", parent=f"Pickups/Powder_{i}", pos=v(0, 0, 0), mat=POWDER_MAT,
             collider=False, body="NONE")
    # Obstacles.
    b.op("entity.create", name="Obstacles")
    for i, (x, z) in enumerate(TREES, start=1):
        name = f"Tree_{i:02d}"
        spot(b, name, "Obstacles", x, z)
        path = f"Obstacles/{name}"
        prim(b, "CYLINDER", "Trunk", "0.35,1.6,0.35", parent=path, pos=v(0, 1.6, 0), mat=TRUNK)
        crown = prim(b, "CUBE", "Crown", "0.5,0.5,0.5", parent=path, pos=v(0, 0.5, 0), collider=False, body="NONE")
        b.op("material.setModel", entity=crown, model="Assets/Models/Foliage/tree_pine_lod0.glb")
        b.op("entity.transform", entity=crown, scale="1.6,1.6,1.6")
    n = len(TREES)
    for ix, z_top, z_bottom in ISLANDS:          # tree islands: a row of pines splitting the run in two lanes
        z = z_top
        while z >= z_bottom:
            n += 1
            name = f"Tree_{n:02d}"
            spot(b, name, "Obstacles", ix, z)
            path = f"Obstacles/{name}"
            prim(b, "CYLINDER", "Trunk", "0.35,1.6,0.35", parent=path, pos=v(0, 1.6, 0), mat=TRUNK)
            crown = prim(b, "CUBE", "Crown", "0.5,0.5,0.5", parent=path, pos=v(0, 0.5, 0), collider=False,
                         body="NONE")
            b.op("material.setModel", entity=crown, model="Assets/Models/Foliage/tree_pine_lod0.glb")
            b.op("entity.transform", entity=crown, scale="1.6,1.6,1.6")
            z -= 7.0
    for i, (x, z, r) in enumerate(ROCKS, start=1):
        wx, wy, wz, _ = at(x, z)
        prim(b, "SPHERE", f"Rock_{i}", v(r * 1.3, r * 0.8, r), parent="Obstacles", pos=v(wx, wy + r * 0.2, wz),
             rot=v(0, i * 37 % 180, 0), mat=ROCK)
    # Log piles: three logs stacked across the line (two side by side, one on top).
    for i, (x, z, half) in enumerate(LOGS, start=1):
        name = f"Logs_{i}"
        spot(b, name, "Obstacles", x, z, turned=True)
        path = f"Obstacles/{name}"
        for j, (dz, dy) in enumerate(((-0.32, 0.3), (0.32, 0.3), (0.0, 0.85))):
            prim(b, "CYLINDER", f"Log_{j + 1}", v(0.3, half, 0.3), parent=path, pos=v(0, dy, dz), rot=v(0, 0, 90),
                 mat=TRUNK)
    for kind, items in (("CRATE", CRATES), ("BARREL", BARRELS)):
        for i, (x, z) in enumerate(items, start=1):
            wx, wy, wz, _ = at(x, z)
            b.op("prefab.spawn", prefab=kind, position={"x": wx, "y": wy + 0.6, "z": wz})
            name = f"{kind.title()}_{i}"
            b.op("entity.rename", entity=kind.title(), name=name)
            b.op("entity.reparent", entity=name, parent="Obstacles", keepLocal=True)


POWDER_MAT = "Assets/Materials/powder.skmat"
SNOWBALL_MAT = "Assets/Materials/snowball.skmat"
SNOWBALLS = 12


def snowballs(b, racers="Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5"):
    """The snowball manager (CB-3: each throw spawns its ball; no pool)."""
    b.op("entity.create", name="Snowballs")
    b.op("component.add", entity="Snowballs", type="ScriptComponent")
    b.op("script.setPath", entity="Snowballs", path="Assets/Scripts/Snowballs.kts")
    b.op("script.editProperties", entity="Snowballs", properties={"racers": racers})


def runners(b):
    """CB-3: the GTs' wheels become runner wheels (PHY-72)."""
    wheels = [wheel(-0.5, -0.15, 0.75, True), wheel(0.5, -0.15, 0.75, True),
              wheel(-0.5, -0.15, -0.75, False), wheel(0.5, -0.15, -0.75, False)]
    for name in ["Player"] + RACERS:
        b.op("component.set", entity=name, component="VehicleComponent", fields={"wheels": wheels})


def standing_managers(b):
    """Last One Standing: the survival manager plays the race manager's part (entity RaceManager)."""
    b.op("entity.create", name="RaceManager")
    b.op("component.add", entity="RaceManager", type="ScriptComponent")
    b.op("script.setPath", entity="RaceManager", path="Assets/Scripts/Survival.kts")
    b.op("script.editProperties", entity="RaceManager", properties={"racers": ",".join(["Player"] + RACERS)})


def managers(b):
    """The race manager (medal times per course) and the progress keeper (unlocks the next mountain)."""
    b.op("entity.create", name="RaceManager")
    b.op("component.add", entity="RaceManager", type="ScriptComponent")
    b.op("script.setPath", entity="RaceManager", path="Assets/Scripts/RaceManager.kts")
    props = {k: str(v_) for k, v_ in (MEDALS or {}).items()}
    props["racers"] = ",".join(["Player"] + RACERS)
    b.op("script.editProperties", entity="RaceManager", properties=props)
    b.op("entity.create", name="Progress")
    b.op("component.add", entity="Progress", type="ScriptComponent")
    b.op("script.setPath", entity="Progress", path="Assets/Scripts/Progress.kts")
    b.op("script.editProperties", entity="Progress", properties={"mountain": MOUNTAIN, "next": NEXT, **version()})


def version():
    """The bends are the mountain's second course: ghosts and best times of the first one do not count on it."""
    return {"course": "2"} if BENDS else {}


def brawl(b, racers="Player,Racer_1,Racer_2,Racer_3,Racer_4,Racer_5"):
    """CB-3: the brawl manager (kicks, tackles, steals)."""
    b.op("entity.create", name="Brawl")
    b.op("component.add", entity="Brawl", type="ScriptComponent")
    b.op("script.setPath", entity="Brawl", path="Assets/Scripts/Brawl.kts")
    b.op("script.editProperties", entity="Brawl", properties={"racers": racers, **(brawl_props() if SCENE in (COURSES.get(MOUNTAIN, {}).get("SCENE"), COURSES["straight"]["SCENE"]) else {})})


FLOODLIGHT = {"color": {"x": 1.0, "y": 0.92, "z": 0.75}, "intensity": 4.0, "linear": 0.04, "quadratic": 0.004}
NIGHT_SKY = {"x": 0.03, "y": 0.05, "z": 0.14}


def floodlights(b):
    """Night races: a point light high over each gate, the start and the finish."""
    names = ["Start"] + [f"Gate_{i}" for i in range(1, len(GATES) + 1)] + ["Finish"]
    for name in names:
        light = f"Light_{name}"
        b.op("entity.createLight", type="POINT", name=light)
        b.op("entity.reparent", entity=light, parent=f"Gates/{name}", keepLocal=True)
        b.op("entity.transform", entity=f"Gates/{name}/{light}", position=v(0, 9, 0))
        b.op("component.set", entity=f"Gates/{name}/{light}", component="PointLightComponent",
             fields=FLOODLIGHT)


def avalanche(b):
    """Mount CrashBang's avalanche: a wall of snow across the run above the start (Avalanche.kts moves it)."""
    depth = 8.0
    z = START_Z + depth + 6
    b.op("entity.create", name="Avalanche", position=v(0, surface_y(z), z))
    prim(b, "CUBE", "Wall", v(HALF_WIDTH + 1, 7, depth), parent="Avalanche", pos=v(0, 5, 0), mat=SNOW_SIDE,
         collider=False, body="NONE")
    prim(b, "SPHERE", "Cloud", v(HALF_WIDTH + 4, 6, depth + 2), parent="Avalanche", pos=v(0, 10, 2), mat=SNOW,
         collider=False, body="NONE")
    b.op("component.add", entity="Avalanche", type="ScriptComponent")
    b.op("script.setPath", entity="Avalanche", path="Assets/Scripts/Avalanche.kts")
    profile = ";".join(f"{zz:.1f}:{yy:.2f}" for zz, yy in PROFILE)
    props = {"profile": profile, "depth": str(depth), "stopZ": str(FINISH_Z),
             "racers": ",".join(["Player"] + RACERS)}
    props.update(AVALANCHE)
    b.op("script.editProperties", entity="Avalanche", properties=props)


def late_avalanche(b):
    """CB-19, for Test_Bends: an avalanche that comes once everybody is in, and fast."""
    global SCENE, AVALANCHE
    SCENE, AVALANCHE = sys.argv[4], {"delay": "72.0", "startSpeed": "45.0", "maxSpeed": "45.0", "accel": "0.1"}
    avalanche(b)


GHOST_MAT = "Assets/Materials/ghost.skmat"


def ghost(b):
    """CB-3 Time Trial: the ghost GT (looks only: no physics, no collider), driven by Ghost.kts."""
    material(b, GHOST_MAT, "Ghost", [0.75, 0.88, 1.0, 1.0], roughness=0.3, emissive=[0.25, 0.35, 0.5])
    x, z = GRID_X["Player"], GRID_Z
    b.op("entity.create", name="Ghost", position=v(x, surface_y(z) + 0.7, z))
    b.op("entity.transform", entity="Ghost", rotation=v(0, 180, 0))
    sled_parts(b, "Ghost")
    prim(b, "CYLINDER", "Rider", "0.28,0.35,0.28", parent="Ghost", pos=v(0, RIDER_Y, RIDER_Z), mat=GHOST_MAT,
         collider=False, body="NONE")
    prim(b, "SPHERE", "Helmet", "0.3,0.3,0.3", parent="Ghost", pos=v(0, HELMET_Y, RIDER_Z), mat=GHOST_MAT, collider=False,
         body="NONE")
    b.op("component.add", entity="Ghost", type="ScriptComponent")
    b.op("script.setPath", entity="Ghost", path="Assets/Scripts/Ghost.kts")
    b.op("script.editProperties", entity="Ghost", properties={"mountain": MOUNTAIN, **version()})


def whole_scene(b):
    """A new race scene for the current course: everything but the HUD (Tools/ui.py hud <out> <scene>)."""
    b.op("scene.create", name=SCENE)
    mountain(b)
    player(b)
    looks(b)
    content(b)
    snowballs(b, racers=",".join(["Player"] + RACERS))
    ai_racers(b)
    (standing_managers if STANDING else managers)(b)
    racers = ",".join(["Player"] + RACERS)
    brawl(b, racers=racers)
    if TUTORIAL:          # the dummy never kicks or steals
        b.op("script.editProperties", entity="Brawl", properties={"racers": racers, "aiKickChance": "0", "aiStealChance": "0"})
        b.op("entity.create", name="Tutorial")
        b.op("component.add", entity="Tutorial", type="ScriptComponent")
        b.op("script.setPath", entity="Tutorial", path="Assets/Scripts/Tutorial.kts")
    if not TUTORIAL and not STANDING:
        ghost(b)
    if NIGHT:
        floodlights(b)
    if AVALANCHE:
        avalanche(b)
    snow(b)
    if not TUTORIAL:
        net(b)


def ai_racers(b):
    for name in RACERS:
        gt(b, name, ai=True)


def balance(b, scene):
    """CB-13: this table's figures (AI skill, medal times, avalanche) put on a race scene that exists."""
    global SCENE
    SCENE = scene
    more = {name: rival_props(name) for name in AI_SKILL}
    more["Brawl"] = brawl_props()
    more["RaceManager"] = {k: str(t) for k, t in (MEDALS or {}).items()}
    more["Avalanche"] = AVALANCHE or {}

    def walk(n):
        for c in n["components"]:
            if c["type"].endswith("ScriptComponent") and more.get(n["name"]):
                b.op("script.editProperties", entity=n["name"], properties={**(c.get("properties") or {}), **more[n["name"]]})
        for k in n["children"]:
            walk(k)
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        for root in json.load(f)["children"]:
            walk(root)


def more_racers(b, scene):
    """CB-13: Racer_4 and Racer_5 added to a race scene that exists (a mountain or a test copy of one), and every script told."""
    global SCENE
    SCENE = scene
    for name in ("Racer_4", "Racer_5"):
        gt(b, name, ai=True)
    racers = ",".join(["Player"] + RACERS)

    def walk(n):
        for c in n["components"]:
            if c["type"].endswith("ScriptComponent"):
                p = dict(c.get("properties") or {})
                key = "offline" if n["name"] == "NetRace" else "racers"
                if key in p or n["name"] == "RaceManager":
                    b.op("script.editProperties", entity=n["name"], properties={**p, key: racers})
        for k in n["children"]:
            walk(k)
    with open(f"Scenes/{scene}.scene", encoding="utf-8") as f:
        for root in json.load(f)["children"]:
            walk(root)


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    use(sys.argv[3] if len(sys.argv) > 3 else "bluebird")
    b = Batch()
    {"mountain": mountain, "player": player, "content": content, "snowballs": snowballs, "ai": ai_racers,
     "runners": runners, "camera": chase_camera, "looks": looks, "rider": rider_parts, "managers": managers, "brawl": brawl, "ghost": ghost, "scene": whole_scene,
     "avalanche": late_avalanche, "garage": garage, "test_doubles": test_doubles, "test_brawl": test_brawl, "test_steal": test_steal, "test_landing": test_landing, "test_jump": test_jump, "test_ai_jump": test_ai_jump, "more_racers": lambda b: more_racers(b, sys.argv[4]), "balance": lambda b: balance(b, sys.argv[4]), "test_on_foot": test_on_foot,
     "test_on_foot_other": lambda b: test_on_foot(b, "other"), "net": net, "test_progress": test_progress,
     "snow_prefabs": snow_prefabs, "snow": lambda b: snow(b, sys.argv[4]), "sleds": lambda b: sleds(b, sys.argv[4]), "trails": lambda b: trails(b, sys.argv[4]), "slope_prefabs": slope_prefabs}[section](b)
    b.write(out)
    print(f"{len(b.ops)} operations; run {SEGMENTS.__len__()} segments, start y {PROFILE[0][1]:.1f}, end z {END_Z:.1f}")
