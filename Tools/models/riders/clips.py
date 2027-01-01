"""The riders' clips (CB-33), one set for all ten kids: Assets/Animations/Riders/<name>.skanim. All moves are made here, as poses and the time between them.
  bash Tools/models/build.sh clips
30 frames a second. Metres, +Z up, facing -Y, left is +X; docs/models/riders.md says what each clip is for and what the game must know of it."""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pose as ps
import rig

OUT = "Assets/Animations/Riders/"
SEAT, BEHIND = .375, .955                                           # how far back the hips of pilot and copilot are: SEATS in scene.py
SIDES = {"left": 1, "right": -1}
LOCK = 31.5                                                         # the game's wheel turns so far
ROUND, TWICE = 2 * math.pi, 4 * math.pi

# ---- Faces ---------------------------------------------------------------------------------------------------------------------------------


def face(jaw=0, lip=0, mouth=(0, 0, 0), tilt=0, rise=0, up=0, low=0):
    """rig.expression, both sides alike. A kid's own face at rest (face.py) is added to it, so these stay well below what a mouth can do."""
    return rig.expression(jaw, lip, (mouth, mouth), (tilt, tilt), (rise, rise), (up, up), (low, low))


CALM = face()
HAPPY = face(1, .001, (.004, -.002, .006), 0, .004, 0, .10)
GRIN = face(8, .005, (.011, -.006, .013), 0, .008, 0, .22)
SHOUT = face(21, .004, (-.007, -.001, -.004), 9, -.003)
EFFORT = face(5, .006, (.007, -.003, -.002), 13, -.005, .16, .30)
SHOCK = face(17, .002, (-.006, 0, -.003), -11, .011)
OUCH = face(7, .006, (.008, -.003, -.003), 14, -.005, 1, 1)


def blink(f, look, *when):
    """Both lids shut for a moment, from where look has them: what has to be added."""
    k, shut = sum(max(0, 1 - abs(f - w) / 2.5) for w in when), face(up=1, low=1)
    return {n: tuple(tuple(k * (a - b) for a, b in zip(p, q)) for p, q in zip(shut[n], look[n])) for n in shut if "Lid" in n}


# ---- Hands and feet ------------------------------------------------------------------------------------------------------------------------
def foot(at, toe=(.18, -1, 0), up=(0, 0, 1), knee=(.30, -2, .5), on=None):
    """The ankle, the way the toes point and the way the top of the foot looks."""
    toe = Vector(toe).normalized()
    x = (-toe).cross(Vector(up)).normalized()
    turn = Matrix((x, -toe, x.cross(-toe))).transposed()
    return on, Vector(at), turn @ Vector((.005, -.11, -.08)), turn @ Vector((0, 0, 1)), Vector(knee)


def hand(at, along, palm, elbow, on=None):
    return on, Vector(at), Vector(along), Vector(palm), Vector(elbow)


def fingers(side, curl, thumb):
    return {f"{side}HandIndex1": (curl[0], 0, 0), f"{side}HandIndex2": (curl[1], 0, 0), f"{side}HandThumb1": (thumb[0], 0, 0), f"{side}HandThumb2": (thumb[1], 0, 0)}


FIST, BALL, OPEN, LOOSE = ((78, 88), (26, 40)), ((38, 46), (12, 20)), ((-6, 4), (-14, 0)), ((18, 24), (4, 8))


def both(name, limb):
    q = {"Left" + name: limb}
    return q | ps.mirrored(q)


def hold(side, name="classic", turned=0):
    """A hand closed on the bar."""
    m = 1 if side == "Left" else -1
    return {side + "Hand": hand(*ps.grip(name, side, turned), (.75 * m, .55, .55))} | fingers(side, *FIST)


def spine(lean, roll=0, turn=0, neck=(0, 0, 0), head=(0, 0, 0)):
    """The back bends by three parts of a lean, a roll (above 0: to the left) and a turn (above 0: to the left)."""
    part = lambda k: (lean * k, turn * k, -roll * k)
    return {"Spine": part(.34), "Spine1": part(.34), "Spine2": part(.32), "Neck": (neck[0], neck[1], -neck[2]), "Head": (head[0], head[1], -head[2])}


SLOPE = Matrix.Rotation(math.radians(12), 3, "Z") @ Matrix.Rotation(math.radians(18), 3, "X")               # the brake pedal's: toes down
PEDAL = both("Foot", foot(Vector((.275, -.095, .239)) + SLOPE @ Vector((0, .062, .117)), SLOPE @ Vector((0, -1, 0)), SLOPE @ Vector((0, 0, 1)), (.75, -.5, 1.35)))
SHOULDERS = {"LeftShoulder": (0, 0, 12), "RightShoulder": (0, 0, -12)}
RIDE = {"up": .556, "Hips": (0, 0, 0)} | spine(26, neck=(-8, 0, 0), head=(-14, 0, 0)) | SHOULDERS | hold("Left") | hold("Right") | PEDAL | HAPPY


def alive(length, strong=1.0, *blinks, look=HAPPY):
    """Breath and the snow under the sled: small moves that go round in `length` frames."""
    def more(f):
        t = f / length
        breath, bump = math.sin(ROUND * t), math.sin(TWICE * t + .6) + .5 * math.sin(ROUND * 3 * t)
        return {"up": .0035 * strong * bump, "Spine": (.7 * strong * bump, 0, .5 * strong * math.sin(ROUND * t + 1)), "Spine2": (-1.3 * breath, 0, 0), "Neck": (-.6 * strong * bump, 0, 0),
                "Head": (.9 * breath + 1.0 * strong * math.sin(TWICE * t - .5), .8 * math.sin(ROUND * t + 2), 0), "LeftShoulder": (0, 0, 1.6 * breath), "RightShoulder": (0, 0, -1.6 * breath)} | blink(f, look, *blinks)
    return more


def steer(turned, name="classic"):
    """Into the turn: the wheel turned by so many degrees (above 0: left), the body leans in, the head looks through the turn and stays upright."""
    k = turned / LOCK
    outer = {"RightShoulder": (0, 0, -30 * k)} if k > 0 else {"LeftShoulder": (0, 0, -30 * k)}            # the arm on the outside reaches far
    return {"Hips": (0, 0, -4 * k)} | spine(38 if name == "rocket" else 33, 13 * k, 24 * k, (-10, 5 * k, -3 * k), (-18, 8 * k, -6 * k)) | outer | hold("Left", name, turned) | hold("Right", name, turned)


# Low behind the wheel (a tuck, or before a jump), and up and back on the brake.
LOW_LOOK, BRAKE_LOOK = face(0, 0, (.002, -.001, 0), 9, -.004, .18, .22), face(4, .005, (.006, -.002, -.001), -7, .008)
CROUCH = spine(72, neck=(-20, 0, 0), head=(-42, 0, 0)) | {"up": .545, "LeftShoulder": (0, 0, 8), "RightShoulder": (0, 0, -8)} | LOW_LOOK
BRAKE = spine(17, neck=(-5, 0, 0), head=(-7, 0, 0)) | {"up": .580, "LeftShoulder": (0, 0, 24), "RightShoulder": (0, 0, -24)} | BRAKE_LOOK


def throw(base, back, high):
    """With the right hand, over the shoulder: (frame, pose). The ball leaves at frame 7. The other hand stays where it is."""
    s = Vector((-.17, back, high))                                  # about where the shoulder is
    r = lambda at, along, palm, elbow: {"RightHand": hand(s + Vector(at), along, palm, s + Vector(elbow))}
    lean = 26 if base is RIDE else 15
    return [
        (0, base),
        (4, spine(lean - 16, -6, -26, (-4, 12, 4), (-8, 14, 2)) | r((-.25, .24, .15), (-.1, .45, .9), (.1, -.9, .45), (-.55, .30, -.05)) | fingers("Right", *BALL) | {"RightShoulder": (0, 0, -20)} | EFFORT),
        (7, spine(lean + 6, 5, 20, (-8, -10, 0), (-12, -8, 0)) | r((.03, -.40, .23), (.05, -.95, .30), (0, -.35, -.95), (-.50, .05, .15)) | fingers("Right", *OPEN) | SHOUT),
        (10, spine(lean + 12, 7, 27, (-10, -14, 0), (-14, -10, 0)) | r((.17, -.42, -.05), (.30, -.75, -.60), (.25, -.55, -.75), (-.45, -.05, .10))),
        (15, spine(lean + 5, 2, 10, (-8, -5, 0), (-14, -4, 0)) | r((-.17, -.30, -.10), (.05, -.85, -.55), (.55, -.3, -.6), (-.55, .10, .05)) | fingers("Right", *LOOSE) | {"RightShoulder": (0, 0, -12)} | HAPPY),
        (22, {n: base[n] for n in base if n not in CALM} | HAPPY)]


def cheer():
    """One fist up and pumping, the other hand on the wheel; goes round."""
    s = Vector((-.17, .16, 1.00))
    up = lambda at, along: {"RightHand": hand(s + Vector(at), along, (.15, -1, .1), s + Vector((-.60, .05, .10)))}
    base = RIDE | spine(18, 3, -4, (-6, -2, 0), (-20, -4, 2)) | {"up": .566, "RightShoulder": (0, 0, -34)} | fingers("Right", *FIST) | face(15, .006, (.006, -.004, .008), 0, .010, 0, .24)
    high, low = up((-.15, -.09, .46), (.05, -.10, 1)) | {"up": .572}, up((-.26, -.12, .33), (.10, -.20, 1)) | {"up": .558} | spine(23, 2, -2, (-6, -2, 0), (-19, -2, -2))
    return [(0, base | high), (8, base | low), (15, base | high), (23, base | low)]


def kick(side):
    """With the foot of that side, sole out. It hits at frame 7; both hands hold on."""
    out = [
        (0, RIDE),
        (4, spine(28, -4, 4, (-8, 10, 3), (-12, 16, 3)) | {"Hips": (0, 0, 4), "LeftFoot": foot((.36, .16, .47), (.10, -.9, .25), (-.35, .2, 1), (.62, -.45, .85))} | EFFORT),
        (7, spine(30, -9, 7, (-8, 12, 5), (-14, 22, 5)) | {"up": .566, "Hips": (0, 0, 6), "LeftShoulder": (0, 0, 28), "LeftFoot": foot((.690, .235, .52), (-.05, -.75, .60), (-1, 0, .10), (.40, -.55, 1.05))} | SHOUT),
        (9, {"LeftFoot": foot((.675, .230, .51), (-.05, -.75, .60), (-1, 0, .10), (.40, -.55, 1.05))}),
        (13, spine(28, -4, 2, (-8, 6, 3), (-14, 8, 2)) | {"Hips": (0, 0, 3), "LeftFoot": foot((.40, .10, .44), (.15, -.95, .05), (-.25, .1, 1), (.66, -.45, 1.0))} | GRIN),
        (18, {n: RIDE[n] for n in RIDE if n not in CALM}),
        (24, HAPPY)]
    return out if side == "left" else [(f, ps.mirrored(q)) for f, q in out]


def hit(side):
    """Kicked from that side: thrown over to the other, and rocking until it is calm."""
    m = -SIDES[side]                                                # +1: thrown to the left
    rock = lambda k, lean=0: {"Hips": (0, 0, -5 * k * m)} | spine(28 + 8 * abs(k) + lean, 15 * k * m, -6 * k * m, (-8, 0, 9 * k * m), (-16 + 6 * abs(k), -8 * k * m, 17 * k * m))
    limb = foot((.42, .02, .47), (.35, -1, .15), (-.2, .1, 1), (.72, -.45, 1.0))      # the foot on the side of the kick comes off its pedal
    off = {"LeftFoot": limb} if m < 0 else ps.mirrored({"LeftFoot": limb})
    return [(0, RIDE), (3, rock(1, 4) | off | {"up": .572} | SHOCK), (10, rock(-.62) | {"up": .556} | PEDAL | EFFORT), (18, rock(.38)), (26, rock(-.2) | OUCH), (34, rock(.08)), (42, RIDE)]


# In the air the arms go with the chest and the legs with the hips: places are those of the T-pose (shoulder .165 0 1.25, hip .095 0 .75).
def arm(side, at, along, palm, elbow):
    q = {"LeftHand": hand(at, along, palm, elbow, "Spine2")}
    return q if side == "Left" else ps.mirrored(q)


def leg(side, at, toe=(.1, -1, 0), up=(0, 0, 1), knee=(.12, -2, .6)):
    q = {"LeftFoot": foot(at, toe, up, knee, "Hips")}
    return q if side == "Left" else ps.mirrored(q)


LEAP = [
    (0, RIDE),
    (3, spine(44, neck=(-12, 0, 0), head=(-26, 0, 0)) | {"up": .545} | EFFORT),
    (7, spine(6, neck=(-10, 0, 0), head=(-16, 0, 0)) | {"up": .70, "Hips": (38, 0, 0)} | arm("Left", (.24, -.38, 1.42), (0, -.9, .45), (-.2, -.4, -.9), (.55, -.1, 1.15)) |
     arm("Right", (.26, -.30, 1.48), (0, -.8, .6), (-.2, -.5, -.8), (.6, .05, 1.2)) | leg("Left", (.11, .30, .24), (.05, -.6, -.8), (0, -.8, .6)) | leg("Right", (.13, .06, .33), (.05, -.8, -.6), (0, -.6, .8)) |
     fingers("Left", *OPEN) | fingers("Right", *OPEN) | SHOUT),
    (14, spine(20, neck=(-10, 0, 0), head=(-14, 0, 0)) | {"up": .66, "Hips": (8, 0, 0)} | arm("Left", (.27, -.42, 1.20), (0, -.95, -.2), (-.5, -.2, -.8), (.60, .05, 1.0)) |
     arm("Right", (.27, -.42, 1.20), (0, -.95, -.2), (-.5, -.2, -.8), (.60, .05, 1.0)) | leg("Left", (.22, -.30, .42), knee=(.45, -1.5, 1.6)) | leg("Right", (.22, -.26, .40), knee=(.45, -1.5, 1.6)))]
FLYING = {}
for _, _q in LEAP:
    FLYING |= _q
LAND = [
    (0, FLYING),
    (4, {"Hips": (0, 0, 0), "up": .540} | spine(48, neck=(-6, 0, 0), head=(-6, 0, 0)) | hold("Left") | hold("Right") | PEDAL | {"LeftShoulder": (0, 0, 20), "RightShoulder": (0, 0, -20)} | OUCH),
    (9, {"up": .566} | spine(17, neck=(-7, 0, 0), head=(-12, 0, 0)) | SHOULDERS | GRIN),
    (16, {n: RIDE[n] for n in RIDE if n not in CALM}),
    (24, HAPPY)]

# ---- On foot -------------------------------------------------------------------------------------------------------------------------------
DOWN = both("Hand", hand((.385, -.02, .83), (.25, -.1, -1), (-1, 0, -.25), (.9, .9, 1.0)))
STAND = {"up": .775, "Hips": (0, 0, 0), "LeftShoulder": (0, 0, 0), "RightShoulder": (0, 0, 0)} | spine(0) | DOWN | fingers("Left", *LOOSE) | fingers("Right", *LOOSE) | \
    both("Foot", foot((.115, 0, .115), (.36, -1, 0), knee=(.25, -2, .5))) | CALM
IDLE = [
    (0, STAND | {"up": .768, "Hips": (0, 0, 2.5)} | spine(3, 2.5, 2, (0, 3, 0), (-2, 6, 1))),
    (30, {"Hips": (0, 0, 0), "up": .772} | spine(2, 0, 0, (0, 2, 0), (-3, 5, 0))),
    (48, {"Hips": (0, 0, -2.5), "up": .768} | spine(3, -2.5, -2, (0, -4, 0), (-2, -14, -1))),
    (70, spine(3, -2.5, -2, (0, -4, 0), (-2, -12, -1)))]

RUN, SPEED, STEP = 16, 4.2, .27                                     # frames for two steps, metres a second, the part of them a foot is on the snow
SOLE = Vector((.005, -.11, -.08))                                   # from the ankle to the ball of the foot


def run_foot(t):
    """The left foot at time t (0 to 1): (place of the ball of the foot, how far the heel is up in degrees). On the snow it goes back at the run's speed."""
    way = SPEED * RUN / 30
    y0, y1 = -.350, -.350 + way * STEP
    t %= 1
    if t <= STEP:
        return y0 + way * t, .035, 42 * max(0, (t / STEP - .35) / .65) ** 1.6
    keys = [(STEP - .05, (y1 - way * .05, .025, 25)), (STEP, (y1, .035, 42)), (.40, (.400, .215, 78)), (.55, (.260, .350, 72)), (.74, (-.200, .260, 22)), (.90, (-.440, .100, -8)), (1, (y0, .035, 0)),
            (1.05, (y0 + way * .05, .035, 0))]
    return tuple(ps.smooth(t, [k for k, _ in keys], [v for _, v in keys]))


def run_leg(t):
    y, z, heel = run_foot(t)
    turn = Matrix.Rotation(math.radians(6), 3, "Z") @ Matrix.Rotation(math.radians(heel), 3, "X")
    return {"LeftFoot": foot(Vector((.092, y, z)) - turn @ SOLE, turn @ Vector((0, -1, 0)), turn @ Vector((0, 0, 1)), (.20, -2, .75))}


def run():
    out = []
    for f in range(RUN):
        t = f / RUN
        swing = math.cos(ROUND * (t - .02))                         # +1: the left foot is in front, so the right arm is
        bounce = -math.cos(TWICE * (t - STEP / 2))                  # lowest in the middle of each step
        q = {"up": .712 + .026 * bounce, "Hips": (7, -9 * swing, 0)} | spine(9 - 2 * bounce, 0, 20 * swing, (-6, -4 * swing, 0), (-7 + 2 * bounce, -7 * swing, 0))
        q |= {"LeftShoulder": (0, 0, 4), "RightShoulder": (0, 0, -4)} | run_leg(t) | ps.mirrored(run_leg(t + .5))
        for side, k in (("Left", -swing), ("Right", swing)):        # +1: this hand is in front
            a, b = (k + 1) / 2, 1 - (k + 1) / 2
            mix = lambda front, rear: Vector(front) * a + Vector(rear) * b
            q |= arm(side, mix((.185, -.33, 1.19), (.325, .10, .985)) + Vector((.05, 0, -.03)) * (1 - k * k), mix((-.25, -.6, .75), (.10, -.72, -.65)), (-1, .1, -.1), mix((.55, .45, .75), (.50, 1.0, 1.35)))
        q |= fingers("Left", (60, 70), (20, 30)) | fingers("Right", (60, 70), (20, 30)) | face(9 + 3 * bounce, .003, (.003, 0, .002), 3, .002, 0, .10)
        out.append((f, q))
    return out


FLAT = {"LeftShoulder": (0, 0, 0), "RightShoulder": (0, 0, 0)}
LIE = {"up": .150, "Hips": (-88, 0, 0)} | spine(-4, neck=(4, 0, 0), head=(8, 0, 0)) | arm("Left", (.52, .06, 1.40), (.85, .1, .5), (0, -1, 0), (.40, .1, .9)) | \
    arm("Right", (.54, .06, 1.18), (.95, .1, -.2), (0, -1, 0), (.40, .1, 1.6)) | leg("Left", (.25, .02, .125), (.75, -1, 0), knee=(.40, -1.5, .5)) | leg("Right", (.21, -.10, .150), (.6, -1, 0), knee=(.35, -1.5, .7))
FALL = [
    (0, {n: v for n, v in FLYING.items()} | {"up": .60, "Hips": (0, 0, 0)} | spine(20, neck=(-6, 0, 0), head=(-8, 0, 0)) | SHOCK),
    (5, {"up": .66, "Hips": (-34, 0, 7)} | FLAT | spine(-6, 4, 6, (6, 0, 0), (10, 0, 0)) | arm("Left", (.46, -.14, 1.55), (.5, -.3, .8), (.1, -1, -.2), (.6, .1, 1.2)) |
     arm("Right", (.50, -.20, 1.42), (.75, -.4, .5), (.1, -1, -.2), (.6, .1, 1.1)) | leg("Left", (.20, -.38, .46), (.1, -.8, .5), (0, .5, .8), (.35, -1.5, 1.5)) |
     leg("Right", (.17, -.20, .26), (.1, -.9, .3), (0, .3, .9), (.3, -1.5, 1.2)) | SHOCK),
    (10, {"up": .36, "Hips": (-72, 0, 4)} | spine(12, 2, 3, (10, 0, 0), (16, 0, 0)) | leg("Left", (.22, -.42, .52), (.1, -.6, .8), (0, .8, .6), (.35, -1.5, 1.5)) | leg("Right", (.19, -.34, .36), (.1, -.7, .7), (0, .7, .7), (.3, -1.5, 1.2))),
    (13, LIE | spine(8, neck=(8, 0, 0), head=(14, 0, 0)) | {"up": .135} | leg("Left", (.24, -.30, .30), (.3, -.8, .5), (0, .5, .8), (.4, -1.5, .9)) | leg("Right", (.21, -.36, .38), (.3, -.7, .7), (0, .7, .7), (.35, -1.5, 1.0)) | OUCH),
    (18, LIE),
    (24, LIE | spine(-2, neck=(8, 0, 0), head=(14, 6, 0)) | SHOCK),
    (28, {"Hips": (-74, 0, 0), "up": .150} | spine(26, neck=(8, 0, 0), head=(12, 0, 0)) | both("Foot", foot((.20, -.62, .135), (.45, -.35, .85), (0, .85, .35), (.40, -1.5, .9))) | EFFORT),
    (31, both("Foot", foot((.18, -.50, .150), (.35, -.8, .45), (0, .4, .9), (.38, -1.5, 1.2)))),
    (34, {"Hips": (-34, 0, 0), "up": .165} | spine(34, neck=(0, 0, 0), head=(-4, 0, 0)) | both("Hand", hand((.36, .33, .10), (.55, .35, -.35), (.1, 0, -1), (.5, 1.0, .7))) |
     both("Foot", foot((.17, -.36, .115), (.3, -1, 0), knee=(.35, -1.4, 1.4)))),
    (37, {"Hips": (-4, 0, 0), "up": .25} | spine(44, neck=(-10, 0, 0), head=(-12, 0, 0)) | both("Hand", hand((.36, .02, .20), (.35, -.2, -.8), (-.2, .3, -1), (.8, .8, .8))) |
     both("Foot", foot((.16, -.26, .115), (.3, -1, 0), knee=(.35, -1.5, 1.2)))),
    (40, {"Hips": (22, 0, 0), "up": .40} | spine(36, neck=(-14, 0, 0), head=(-18, 0, 0)) | both("Hand", hand((.30, -.22, .30), (.1, -.7, -.7), (-.3, .2, -1), (.8, .4, .8))) |
     both("Foot", foot((.14, -.05, .125), (.25, -1, -.05), knee=(.35, -1.6, .6)))),
    (45, STAND | {"up": .745, "Hips": (4, 0, 0)} | spine(10, neck=(-4, 0, 0), head=(-6, 0, 0)) | EFFORT)]

# ---- The copilot --------------------------------------------------------------------------------------------------------------------------
FLOOR = both("Foot", foot((.475, .70, .185), (.36, -1, 0), knee=(.95, .1, 1.1)))
WAIST = both("Hand", hand((.240, .455, .80), (-.25, -.9, -.25), (-.92, .15, -.2), (.9, .95, .5)))
BROAD = both("Hand", hand((.291, .495, .80), (-.25, -.9, -.25), (-.92, .15, -.2), (1.0, .95, .5)))               # the same behind Phil (CB-41)
COPILOT = {"up": .602, "Hips": (0, 0, 0)} | spine(15, neck=(-4, 0, 0), head=(-8, 0, 0)) | SHOULDERS | WAIST | fingers("Left", (40, 45), (10, 15)) | fingers("Right", (40, 45), (10, 15)) | FLOOR | HAPPY


def copilot_kick(side, base):
    """As the pilot's kick, from the seat behind: the foot comes off the runner, hits at frame 7 and goes back; both hands stay on the pilot."""
    knee = lambda x, z: (x, .955 - .90, z)
    out = [
        (0, base),
        (4, spine(20, -3, -2, (-6, 10, 2), (-12, 18, 2)) | {"Hips": (0, 0, 2), "LeftShoulder": (0, 0, 22), "LeftFoot": foot((.42, .69, .47), (.15, -.9, .25), (-.35, .2, 1), knee(.66, .95))} | EFFORT),
        (7, spine(21, -6, -4, (-6, 14, 3), (-13, 26, 4)) | {"up": .606, "Hips": (0, 0, 4), "LeftShoulder": (0, 0, 32), "LeftFoot": foot((.715, .805, .525), (-.05, -.75, .60), (-1, 0, .10), knee(.44, 1.10))} | SHOUT),
        (9, {"LeftFoot": foot((.700, .800, .515), (-.05, -.75, .60), (-1, 0, .10), knee(.44, 1.10))}),
        (13, spine(18, -3, -1, (-4, 6, 2), (-9, 8, 2)) | {"Hips": (0, 0, 2), "LeftShoulder": (0, 0, 20), "LeftFoot": foot((.49, .690, .40), (.25, -.95, .05), (-.25, .1, 1), knee(.80, 1.0))} | GRIN),
        (18, {n: base[n] for n in base if n not in CALM}),
        (24, HAPPY)]
    return out if side == "left" else [(f, ps.mirrored(q)) for f, q in out]


def copilot_hit(side, base):
    """Kicked from that side, with the pilot's hit_<side>: both are thrown over together, the copilot a little later and further, and rock until it is calm."""
    m = -SIDES[side]
    rock = lambda k, lean=0: {"Hips": (0, 0, -5 * k * m)} | spine(15 + 7 * abs(k) + lean, 16 * k * m, -5 * k * m, (-4, 0, 9 * k * m), (-8 + 5 * abs(k), -8 * k * m, 18 * k * m))
    limb = foot((.52, .66, .40), (.45, -1, .20), (-.25, .1, 1), (.90, .05, 1.1))
    off = {"LeftFoot": limb} if m < 0 else ps.mirrored({"LeftFoot": limb})
    return [(0, base), (4, rock(1, 3) | off | {"up": .608} | SHOCK), (11, rock(-.62) | {"up": .594} | FLOOR | EFFORT), (19, rock(.38)), (27, rock(-.2) | OUCH), (35, rock(.08)), (42, base)]


def copilot(turned=0, lean=0):
    """Leans with the pilot, and looks past the pilot's head."""
    k = turned / LOCK
    return {"Hips": (0, 0, -4 * k)} | spine(20 + lean, 9 * k, 15 * k, (-4, 6 * k, -4 * k), (-8 - lean * .5, 10 * k, -9 * k))


expression = rig.expression
FACES = {"calm": expression(mouth=((.010, -.005, .014), (.001, 0, .001)), tilt=(0, 3), rise=(.007, -.004), up=(.28, .34)),                       # a confident half smile
         "grin": GRIN,
         "shout": SHOUT,
         "wink": expression(0, 0, ((.004, -.003, .006), (.009, -.005, .015)), (0, 5), (.007, -.008), (.06, 1), (0, 1)), "half": expression(up=(.5, .5), low=(.2, .2))}

# As on the character select: Alex with his arms crossed; Mel with a hand on her hip, the other on her sled, a foot before the other.
CROSSED = {"LeftHand": hand((-.075, -.250, 1.115), (-.93, .22, .22), (.05, 1, -.1), (.50, -.10, .75)), "RightHand": hand((.085, -.205, 1.075), (.95, .10, .25), (0, 1, -.1), (-.50, -.10, .75))} | \
    fingers("Left", (14, 14), (0, 0)) | fingers("Right", (20, 20), (0, 0))
SELECT = {"alex": STAND | CROSSED | {"up": .765, "Hips": (0, 0, 2)} | spine(-3, 0, 0, (0, -5, -2), (3, -9, -4)) | {"LeftShoulder": (0, 0, -6), "RightShoulder": (0, 0, 6)} |
          both("Foot", foot((.15, 0, .115), (.45, -1, 0), knee=(.35, -2, .5))) | FACES["calm"],
          "mel": STAND | {"up": .755, "Hips": (0, 0, 5)} | spine(-2, -9, 5, (0, 2, -1), (2, 3, -3)) | {"LeftHand": hand((.245, -.03, .865), (-.75, -.45, -.45), (-.6, .3, .7), (.95, .35, 1.05)),
          "RightHand": hand((-.408, -.062, .700), (-.55, -.80, -.25), (0, .25, -1), (-.8, .5, .95))} | fingers("Left", (30, 40), (10, 10)) | fingers("Right", (50, 62), (15, 20)) |
          {"LeftFoot": foot((-.050, -.120, .125), (.25, -1, -.12), knee=(.30, -2, .5)), "RightFoot": foot((-.075, .05, .115), (-.30, -1, 0), knee=(-.30, -2, .5))} | FACES["wink"]}
# Tina and Dave lean with the right forearm on a sled that stands on its end, a foot crossed before the other: her hand is on her hip, his thumb is up.
LEANING = {"up": .752, "Hips": (0, 0, -3), "RightShoulder": (0, 0, -16), "LeftShoulder": (0, 0, 4)} | fingers("Right", *LOOSE) | \
    {"RightHand": hand((-.440, -.150, 1.005), (-.35, -.75, -.60), (.25, .55, -.80), (-.85, .55, .95)),
     "LeftFoot": foot((.085, .04, .115), (.30, -1, 0), knee=(.28, -2, .5)), "RightFoot": foot((.120, -.145, .130), (.30, -1, -.15), knee=(-.10, -2, .5))}
SELECT["tina"] = STAND | LEANING | spine(-3, 6, 4, (0, -4, 4), (1, 3, 4)) | {"LeftHand": hand((.235, -.05, .865), (-.75, -.45, -.45), (-.6, .3, .7), (.95, .35, 1.05))} | fingers("Left", (30, 40), (10, 10)) | \
    expression(mouth=((.006, -.003, .006), (.004, -.002, .004)), rise=(.004, .002), up=(.10, .10))
SELECT["dave"] = STAND | LEANING | spine(-3, 5, 4, (0, -4, 3), (1, 2, 4)) | {"LeftHand": hand((.400, -.270, 1.150), (-.25, -.90, .25), (-.95, .25, 0), (.60, .30, .65))} | fingers("Left", (82, 92), (-25, -10)) | \
    expression(2, .001, ((.005, -.003, .005),) * 2, rise=(.006, .006), low=(.12, .12))

# Gab, Fred and Coco (CB-40): a wrench held up; a loose steering wheel at the hip; one beside the head, the other hand on the hip. What they hold: HELD in scene.py, its places come from these hands.
APART = lambda m=1: {"up": .765, "Hips": (0, 0, 2 * m)} | both("Foot", foot((.150, 0, .115), (.42, -1, 0), knee=(.35, -2, .5)))
SELECT["gab"] = STAND | APART() | spine(-3, -3, 2, (0, 4, 1), (1, 5, -2)) | {"LeftHand": hand((.385, -.255, 1.185), (-.25, -.90, .25), (-.95, .25, 0), (.60, .30, .65)),
                "RightHand": hand((-.390, -.060, .845), (-.25, -.25, -1), (1, -.1, -.25), (-.9, .9, 1.0))} | fingers("Left", *FIST) | fingers("Right", (40, 50), (10, 15)) | \
    expression(3, .001, ((.004, -.002, .004),) * 2, rise=(.008, .008), low=(.06, .06))
SELECT["fred"] = STAND | APART(-1) | spine(-2, 3, -2, (0, -3, -2), (1, -4, 3)) | {"LeftHand": hand((.429, -.236, .961), (0, -1, 0), (-.95, 0, .30), (1, .5, .6))} | \
    fingers("Left", (62, 76), (24, 30)) | fingers("Right", (30, 40), (8, 12)) | expression(mouth=((.006, -.003, .007), (.004, -.002, .005)), rise=(.004, .001), low=(.08, .08))
SELECT["coco"] = STAND | APART() | spine(-3, 5, -4, (0, -4, -2), (2, -5, 4)) | {"LeftHand": hand((.396, -.226, 1.260), (0, -1, 0), (.50, 0, .85), (.9, .3, -.5)),
                 "RightHand": hand((-.245, -.03, .865), (.75, -.45, -.45), (.6, .3, .7), (-.95, .35, 1.05))} | fingers("Left", (62, 76), (24, 30)) | fingers("Right", (30, 40), (10, 10)) | \
    expression(2, .001, ((.006, -.003, .007), (.003, -.002, .003)), (0, 3), (.008, .002), low=(.14, .14))


# Marc, Ben and Phil (CB-41): Marc and Phil lean on a sled on its end, Marc waves and winks, Phil holds a mug; Ben has a sketchbook under his arm and a wheel in his right hand.
SELECT["marc"] = STAND | LEANING | spine(-3, 6, 4, (0, -4, 4), (1, 3, 6)) | {"LeftHand": hand((.490, -.230, 1.330), (.22, -.10, 1), (-.10, -1, -.05), (.75, .25, .70))} | fingers("Left", (-8, 2), (4, 14)) | \
    expression(3, .001, ((.006, -.003, .008), (.004, -.002, .004)), (5, 0), (-.006, .008), (1, .04), (1, .06))
SELECT["phil"] = STAND | LEANING | spine(-4, 4, 3, (0, -3, 3), (3, 2, 4)) | {"RightHand": hand((-.500, -.165, 1.005), (-.30, -.78, -.60), (.25, .55, -.80), (-.95, .50, .95)),
                "LeftHand": hand((.400, -.300, 1.115), (-.35, -.90, .10), (-.90, .35, 0), (.75, .30, .60))} | fingers("Left", *FIST) | expression(2, .001, ((.004, -.002, .004),) * 2, rise=(.006, .006), low=(.06, .06))
SELECT["ben"] = STAND | APART(-1) | spine(-2, 3, -3, (0, 3, -2), (1, 6, 3)) | {"LeftHand": hand((.205, -.265, 1.000), (-.85, -.10, .45), (.05, 1, .15), (.62, .15, .80)),
               "RightHand": hand((-.375, -.070, .840), (-.02, -.12, -1), (0, 1, -.12), (-.9, .7, 1.0))} | fingers("Left", (22, 26), (0, 0)) | fingers("Right", *FIST) | \
    expression(mouth=((.006, -.003, .006), (0, 0, .001)), rise=(.005, .001), low=(.06, .06))


def everything():
    """{name: how to play it}; free: the hands that let go of the steering, and from which frame to which (None: all the time)."""
    out = {("ride" if n == "classic" else f"ride_{n}"): dict(length=60, keys=[(0, RIDE | hold("Left", n) | hold("Right", n))], loop=True, more=alive(60, 1, 38)) for n in ps.GRIPS}
    for side, m in SIDES.items():
        out[f"steer_{side}"] = dict(length=60, keys=[(0, RIDE | steer(LOCK * m))], loop=True, more=alive(60, 1, 38))
    out["crouch"] = dict(length=60, keys=[(0, RIDE | CROUCH)], loop=True, more=alive(60, .7, 41, look=LOW_LOOK))
    out["brake"] = dict(length=60, keys=[(0, RIDE | BRAKE)], loop=True, more=alive(60, 1.6, 38, look=BRAKE_LOOK))
    for n in ps.GRIPS:                                              # the other steerings: fingers and hands closed on that bar (CB-39)
        if n != "classic":
            grips = hold("Left", n) | hold("Right", n)
            for side, m in SIDES.items():
                out[f"steer_{side}_{n}"] = dict(length=60, keys=[(0, RIDE | steer(LOCK * m, n))], loop=True, more=alive(60, 1, 38))
            out[f"crouch_{n}"] = dict(length=60, keys=[(0, RIDE | CROUCH | grips)], loop=True, more=alive(60, .7, 41, look=LOW_LOOK))
            out[f"brake_{n}"] = dict(length=60, keys=[(0, RIDE | BRAKE | grips | (spine(23, neck=(-8, 0, 0), head=(-10, 0, 0)) if n == "rocket" else {}))], loop=True, more=alive(60, 1.6, 38, look=BRAKE_LOOK))
    right = throw(RIDE, .16, 1.00)
    out["throw_right"] = dict(length=26, keys=right, free={"Right": (1, 21)})
    out["throw_left"] = dict(length=26, keys=[(f, ps.mirrored(q)) for f, q in right], free={"Left": (1, 21)})
    out["cheer"] = dict(length=30, keys=cheer(), loop=True, free={"Right": (None, None)})
    for side in SIDES:
        out[f"kick_{side}"] = dict(length=24, keys=kick(side))
        out[f"hit_{side}"] = dict(length=42, keys=hit(side))
    out["tackle"] = dict(length=14, keys=LEAP, free={"Left": (3, None), "Right": (3, None)})
    out["land"] = dict(length=24, keys=LAND, free={"Left": (0, 4), "Right": (0, 4)})
    for q in out.values():
        q["back"] = SEAT
    on_foot = {"Left": (None, None), "Right": (None, None)}
    out["fall"] = dict(length=45, keys=FALL, free=on_foot)
    out["run"] = dict(length=RUN, keys=run(), loop=True, free=on_foot)
    out["idle"] = dict(length=90, keys=IDLE, loop=True, more=alive(90, .15, 24, 62, look=CALM), free=on_foot)
    for name, look in (("stand", CALM), ("grin", GRIN), ("shout", SHOUT)):       # held, for pictures and for a layer that changes the face
        out[name] = dict(length=1, keys=[(0, STAND | look)], loop=True, free=on_foot)
    out["wink"] = dict(length=1, keys=[(0, STAND | FACES["wink"])], loop=True, free=on_foot)          # Mel's right eye; any kid can
    for name, look in FACES.items():                                # the same, and the calm half smile and sleepy eyes
        out["face_" + name] = dict(length=1, keys=[(0, STAND | look)], loop=True, free=on_foot)
    for name, q in SELECT.items():
        out["select_" + name] = dict(length=1, keys=[(0, q)], loop=True, free=on_foot)
    for end, waist in (("", WAIST), ("_broad", BROAD)):
        out |= behind(end, waist)
    return out


def behind(end, waist):
    """The copilot's clips; end, waist: their names' ending and where the hands lie on the pilot."""
    out, seat, base = {}, {"back": BEHIND, "with": "ride", "waist": waist}, COPILOT | waist
    out["copilot" + end] = seat | dict(length=60, keys=[(0, base)], loop=True, more=alive(60, 1, 21))
    for side, m in SIDES.items():
        out[f"copilot_{side}{end}"] = seat | dict(length=60, keys=[(0, base | copilot(LOCK * m))], loop=True, more=alive(60, 1, 21), **{"with": f"steer_{side}"})
    out["copilot_crouch" + end] = seat | dict(length=60, keys=[(0, base | copilot(0, 26))], loop=True, more=alive(60, .7, 24), **{"with": "crouch"})
    right = throw(base, .78, 1.05)
    out["copilot_throw_right" + end] = seat | dict(length=26, keys=right, holds=("Left",))
    out["copilot_throw_left" + end] = seat | dict(length=26, keys=[(f, ps.mirrored(q)) for f, q in right], holds=("Right",))
    for side in SIDES:
        out[f"copilot_kick_{side}{end}"] = seat | dict(length=24, keys=copilot_kick(side, base))
        out[f"copilot_hit_{side}{end}"] = seat | dict(length=42, keys=copilot_hit(side, base), **{"with": f"hit_{side}"})
    return out


# ---- Files --------------------------------------------------------------------------------------------------------------------------------
def thin(times, values, near):
    """[(time, value)] without the keys that lie on the line between their neighbours."""
    keep, n = [0], len(values)
    if all(max(abs(a - b) for a, b in zip(v, values[0])) < near for v in values):
        return [(times[0], values[0])]
    while keep[-1] < n - 1:                                         # as far as the line stays true
        i, k = keep[-1], keep[-1] + 1
        while k + 1 < n and all(abs(a + (b - a) * (m - i) / (k + 1 - i) - q) < near for m in range(i + 1, k + 1) for a, b, q in zip(values[i], values[k + 1], values[m])):
            k += 1
        keep.append(k)
    return [(times[k], values[k]) for k in keep]


def write(name, clip, frames):
    """frames: {bone: [(turn, move)]}, both from the bone's rest and in its own axes, which is what the engine's clip files hold."""
    made = []
    for bone, q in frames.items():
        times = [i / 30 for i in range(len(q))]
        for what, values, near in (("TRANSLATION", [tuple(m) for _, m in q], 3e-5), ("ROTATION", [(r.x, r.y, r.z, r.w) for r, _ in q], 1.5e-4)):         # also what stays at rest: the engine stretches a bone that has no track
            keys = thin(times, values, near)
            made.append({"bone": bone, "path": what, "interpolation": "LINEAR", "keys": [{"time": round(t, 5), "value": [round(x, 5) + 0.0 for x in v]} for t, v in keys]})
    curves = []
    for side, (go, back) in clip.get("free", {}).items():           # the weight of the arm's IK: 0 while the hand is off the steering
        keys = [(0, 0)] if go is None else ([(0, 0)] if go == 0 else [(0, 1), (go / 30, 1), ((go + 2) / 30, 0)]) + ([] if back is None else [((back - 3) / 30, 0), (back / 30, 1)])
        curves.append({"chain": side, "keys": [{"time": round(t, 5), "weight": float(w)} for t, w in keys]})
    q = {"version": 1, "name": name, "fps": 30.0, "duration": round(clip["length"] / 30, 5), "loop": bool(clip.get("loop")), "humanoid": True, "mirrored": False, "tracks": made, "events": [],
         "ikCurves": curves, "warpWindows": []}
    with open(f"{OUT}{name}.skanim", "w", encoding="utf-8", newline="\n") as f:
        json.dump(q, f, separators=(",", ":"))
        f.write("\n")


def measure(name, clip, balls, frames):
    """What the eye would catch: the jump where a loop begins again, and the slide of a foot that should stand on the snow."""
    if clip.get("loop") and clip["length"] > 1:
        step = lambda a, b: max(math.degrees(frames[n][a][0].rotation_difference(frames[n][b][0]).angle) for n in frames)
        n = clip["length"]
        print(f"  clip {name}: from the last frame to the first {step(n, 0):.2f} degrees; the steps about the seam {step(n - 1, n):.1f} and {step(0, 1):.1f}, the largest elsewhere {max(step(f, f + 1) for f in range(n)):.1f}")
    if name == "run":
        for side in balls:
            t = lambda f: (f / RUN + (side == "Right") * .5) % 1
            go = sorted((f for f in range(RUN) if t(f) <= STEP), key=t)
            at = [balls[side][f] - Vector((0, SPEED * i / 30, 0)) for i, f in enumerate(go)]
            print(f"  clip run: {side} foot on the snow for {len(go)} frames, slides {1000 * max((a - at[0]).length for a in at):.1f} mm at {SPEED} m/s")


def main():
    only = os.environ.get("CLIPS", "").split()
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a = rig.armature("Rider")
    backs = {}                                                      # of each pilot's clip: where the back is, for the copilot's hands
    clips = everything()
    for name, clip in clips.items():
        if only and name not in only and not (name in ("ride", "steer_left", "steer_right", "crouch", "hit_left", "hit_right") and any(o.startswith("copilot") for o in only)):
            continue
        k = {n: clip[n] for n in ("length", "keys", "back", "loop", "more") if n in clip}
        rest = a.data.bones["Spine1"].matrix_local.inverted()
        backs[name] = []
        if "with" in clip:                                          # the hands stay on the pilot's sides
            pilot, first = backs[clip["with"]], backs["ride"][0]
            hands, held = {n: v for n, v in clip["waist"].items()}, clip.get("holds", ("Left", "Right"))
            keys = [(f, dict(q)) for f, q in k["keys"]]
            k["keys"] = keys
            k["lead"] = lambda f, m=pilot, h=held, z=first: {n: [m[f % len(m)] @ z.inverted() @ v[1], (m[f % len(m)] @ z.inverted()).to_3x3() @ v[2], (m[f % len(m)] @ z.inverted()).to_3x3() @ v[3], v[4]]
                                                              for n, v in hands.items() if n[:-4] in h}
        balls = {"Left": [], "Right": []}

        def watch(f, a):
            backs[name].append(a.pose.bones["Spine1"].matrix @ rest)
            for side in balls:
                balls[side].append(a.pose.bones[side + "Foot"].tail.copy())
        frames = ps.play(a, watch=watch, **k)
        write(name, clip, frames)
        measure(name, clip, balls, frames)
        print(f"clip {name}: {clip['length'] / 30:.2f} s{', loops' if clip.get('loop') else ''}, {os.path.getsize(OUT + name + '.skanim') // 1024} KB")


if __name__ == "__main__":
    main()
