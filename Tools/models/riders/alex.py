"""Alex, blocked out (CB-33, step 2): body on the shared skeleton (rig.py), hair and hat on the head bone, a painted texture, the riding poses.
  bash Tools/models/build.sh riders
Everything is in the T-pose, 0 under the soles. What is drawn here follows the model sheet; the sheet is not in the repo."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig
import shape as s

OUT, ART = "Assets/Models/Riders/", "Assets/Textures/Riders/"
BIG = 1.22                                                        # the bigger head of the second choice (step 2)
HEAD = Vector((0, 0, 1.37))                                       # the head bone: hair and hats are exported about it


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


ALEX = dict(main=rgb("FF3A92"), second=rgb("1CB0F0"), third=rgb("FFDC28"), dark=rgb("26262A"), white=rgb("F4F4F4"), skin=rgb("B5794F"), lips=rgb("9A5A48"),
            hair=rgb("4A342A"), glasses=rgb("A64BB8"), zig=rgb("F0509A"))
STAND_IN = ALEX | dict(main=rgb("4E9A51"), second=rgb("E8E2CC"), third=rgb("C94A3A"), skin=rgb("E0A987"), lips=rgb("C07A6C"), hair=rgb("6B4226"), glasses=rgb("404048"),
                       zig=rgb("C94A3A"))                          # the copilot in the pictures: nobody of the ten


# ---- Shapes -----------------------------------------------------------------------------------------------------------------------------
def suit(p):
    torso = s.stack(p, [(0.905, .148, .112, .118), (0.93, .170, .138, .138), (0.98, .186, .152, .148), (1.06, .188, .152, .146), (1.15, .184, .142, .14), (1.22, .165, .122, .13),
                        (1.27, .125, .098, .112), (1.315, .085, .075, .09)], 2.3)
    hips = s.stack(p, [(0.70, .150, .120, .130), (0.76, .166, .132, .148), (0.83, .165, .130, .144), (0.905, .150, .114, .122)], 2.4)
    ax = np.abs(p[..., 0])
    q = np.stack([ax, p[..., 1], p[..., 2]], -1)
    leg = s.rope(q, [((.088, .005, .76), .098), ((.093, 0, .62), .097), ((.095, -.004, .47), .084), ((.095, .004, .36), .086), ((.095, .006, .27), .090), ((.095, .006, .235), .080)], (1, 1.08, 1))
    arm = s.rope(q, [((.10, 0, 1.225), .095), ((.19, 0, 1.24), .093), ((.30, 0, 1.248), .088), ((.425, 0, 1.25), .078), ((.52, 0, 1.25), .083), ((.605, 0, 1.25), .075), ((.65, 0, 1.25), .052)])
    # Soft folds: the padding is quilted by the sleeve's and the legs' seams.
    leg = leg + .0045 * np.cos(p[..., 2] * 78) * np.clip((.62 - p[..., 2]) * 8, 0, 1)
    arm = arm + .004 * np.cos(ax * 74) * np.clip((ax - .26) * 10, 0, 1)
    leg = s.carve(.02, np.maximum(leg, .226 - p[..., 2]), np.maximum(ax - .009, p[..., 2] - .665))      # two legs, not one: they part below the crotch
    seat = s.ball(q, (.075, .055, .765), (.085, .092, .092))
    body = s.blend(.04, s.blend(.05, hips, leg), seat)
    body = np.where(p[..., 2] > .905, 9, body)
    body = s.blend(.012, body, s.blend(.06, torso, arm))
    placket = s.stack(p, [(.93, .021, .154, .03), (1.0, .021, .162, .03), (1.15, .021, .152, .03), (1.25, .021, .124, .03)], 6)
    return s.blend(.01, body, np.maximum(placket, torso - .008))


def hood(p):
    ring = [(0, -.122, 1.262, .030), (.075, -.095, 1.300, .036), (.120, -.015, 1.350, .042), (.105, .075, 1.370, .050), (0, .118, 1.375, .056)]
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    roll = s.rope(q, [((x, y, z), r) for x, y, z, r in ring])
    pouch = s.ball(s.turn(p, (0, .15, 1.28), -14), (0, .150, 1.275), (.150, .070, .125))
    return s.blend(.05, roll, pouch)


def gaiter(p):
    return s.stack(p, [(1.24, .080, .082, .085), (1.33, .076, .080, .080), (1.385, .072, .076, .074), (1.40, .062, .066, .066)], 2)


def glove(p):
    hand = s.box(s.turn(p, (.72, 0, 1.248), 0), (.722, 0, 1.248), (.048, .046, .024), .022)
    cuff = s.rope(p, [((.635, 0, 1.25), .061), ((.675, 0, 1.25), .056), ((.69, 0, 1.25), .040)])
    out = s.blend(.03, hand, cuff)
    for y, end in ((-.034, .832), (-.0115, .845), (.0115, .840), (.034, .820)):
        out = s.blend(.008, out, s.rope(p, [((.75, y, 1.249), .0165), ((end, y * 1.05, 1.247), .0145)]))
    return s.blend(.016, out, s.rope(p, [((.69, -.030, 1.243), .020), ((.735, -.066, 1.232), .018), ((.772, -.086, 1.224), .0155)]))


def boot(p):
    shaft = s.rope(p, [((.095, .008, .245), .076), ((.095, .006, .17), .068), ((.095, .0, .10), .062)])
    foot = s.rope(p, [((.095, .020, .072), .056), ((.098, -.09, .066), .054), ((.101, -.145, .058), .050)], (1.04, 1, 1))
    foot = np.maximum(foot, .012 - p[..., 2])
    sole = np.maximum(s.rope(p * (1, 1, 0) + (0, 0, .02), [((.095, .024, .02), .062), ((.098, -.07, .02), .056), ((.101, -.143, .02), .059)]), np.abs(p[..., 2] - .021) - .021)
    cap = np.maximum(s.rope(p, [((.100, -.115, .055), .056), ((.101, -.148, .052), .053)], (1.04, 1, 1)), .012 - p[..., 2])
    strap = [np.maximum(s.rope(p, [((.095, .008, .245), .083), ((.095, .003, .13), .074)]), np.abs(p[..., 2] - z) - .013) for z in (.205, .150)]
    return s.blend(.006, s.blend(.03, shaft, foot), sole, cap, *strap)


EYE = np.array((.050, -.098, 1.527))


def head(p):
    q = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)
    skull = s.ball(p, (0, .012, 1.580), (.124, .142, .124))
    face = s.blend(.05, s.ball(p, (0, -.024, 1.490), (.098, .106, .098)), s.ball(p, (0, -.080, 1.414), (.050, .040, .032)), s.ball(q, (.060, -.066, 1.470), .046))
    out = s.blend(.06, skull, face)
    out = s.blend(.02, out, s.rope(q, [((.022, -.128, 1.556), .013), ((.072, -.106, 1.563), .014)]))
    out = s.carve(.02, out, s.ball(q, (.051, -.142, 1.526), (.036, .024, .022)))
    ball = s.ball(q, EYE, .0375)
    lids = np.minimum(np.maximum(ball, 1.535 + .30 * (q[..., 0] - .05) - p[..., 2]), np.maximum(ball, p[..., 2] - 1.511))
    out = s.blend(.008, out, lids)
    out = s.blend(.020, out, s.rope(p, [((0, -.130, 1.535), .010), ((0, -.153, 1.481), .017)]))
    out = s.blend(.012, out, s.ball(q, (.017, -.141, 1.476), .0125))
    out = s.blend(.014, out, s.rope(q, [((0, -.128, 1.4425), .0085), ((.026, -.116, 1.4405), .005)]), s.rope(q, [((0, -.126, 1.430), .0095), ((.024, -.115, 1.434), .005)]))
    out = s.carve(.004, out, s.rope(q, [((0, -.138, 1.4365), .0022), ((.031, -.116, 1.4385), .0018)]))
    ear = s.carve(.012, s.ball(s.turn(q, (.127, .012, 1.517), 16, 2), (.127, .012, 1.517), (.013, .027, .037)), s.ball(q, (.141, .004, 1.519), (.010, .015, .023)))
    return s.blend(.012, out, ear, s.rope(p, [((0, .015, 1.33), .056), ((0, .012, 1.45), .058)]))


def eyes(p):
    return s.ball(np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1), EYE, .0345)


def curls(p, points, r):
    out = np.full(p.shape[:-1], 9.0)
    for at, k in points:
        out = np.minimum(out, np.linalg.norm(p - at, axis=-1) - r * k)
    return out


def scalp(n, low, high=1.0):
    """Points spread over the skull, from height `low` (a function of the way round) up."""
    out = []
    for i in range(n):
        z = 1 - 2 * (i + .5) / n
        a = i * 2.399963
        v = np.array((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))
        if low(v) < v[2] <= high:
            out.append((v, .85 + .3 * ((i * 7919) % 100) / 100))
    return out


def hair(p):
    """The whole head of curls: high on top, short above the ears."""
    pts = [(np.array((0, .014, 1.590)) + v * (np.array((.118, .138, .124)) + (.016, .014, .040) * np.array(max(0, v[2]))), k)
           for v, k in scalp(230, lambda v: .20 + .16 * max(0, -v[1]) * 1.6 - .40 * max(0, v[1]))]
    return s.blend(.004, s.ball(p, (0, .018, 1.606), (.122, .138, .128)) + 9 * (p[..., 2] < 1.60 - .5 * np.clip(p[..., 1] + .02, 0, .2)), curls(p, pts, .0275))


def hair_hat(p):
    """What shows under the hat: a row of curls round the brim."""
    pts = [(np.array((0, .012, 1.585)) + v * (.121, .141, .122), k) for v, k in scalp(260, lambda v: .06 + .16 * max(0, -v[1]) - .55 * max(0, v[1]), .42)]
    return curls(p, pts, .0245)


def hat(p):
    q = s.turn(p - (0, 0, .012), (0, .02, 1.62), 11)
    dome = np.maximum(s.ball(q, (0, .020, 1.625), (.150, .164, .152)), 1.600 - q[..., 2])
    brim = s.stack(q, [(1.578, .147, .160, .160, .02), (1.590, .160, .173, .173, .02), (1.625, .164, .178, .178, .02), (1.652, .159, .172, .172, .02), (1.660, .145, .158, .158, .02)], 2)
    ang = np.arctan2(q[..., 0], q[..., 1] - .02)
    brim = brim + .0028 * np.cos(ang * 38)
    pom = s.ball(q, (0, .020, 1.800), .046) + .004 * np.sin(q[..., 0] * 330) * np.sin(q[..., 1] * 330) * np.sin(q[..., 2] * 330)
    hollow = s.ball(q, (0, .020, 1.585), (.135, .150, .165))
    return np.maximum(np.minimum(s.blend(.006, dome, brim), pom), np.where(q[..., 2] < 1.76, -hollow, -9))


# ---- Colours: each a function of where a point is at rest (p) and which way it faces (n) --------------------------------------------------
def over(c, colour, where):
    return np.where(where[..., None], colour, c)


def paint_suit(p, n, k):
    x, y, z = p.T
    a = np.abs(x)
    c = np.tile(k["main"], (len(p), 1))
    v = z - 1.105 - .40 * np.minimum(a, .2)                       # the chevron: height over a V whose point is on the chest
    chest = (a < .215) & (z > .95)
    c = over(c, k["second"], chest & (v > .035))
    c = over(c, k["third"], chest & (np.abs(v) <= .035))
    c = over(c, k["main"], (a > .195) & (z > 1.1))                # sleeve: main, a band, the second colour to the elbow, main
    c = over(c, k["third"], (a > .185) & (a < .275) & (z > 1.12) & (z < 1.185))
    c = over(c, k["third"], (a > .262) & (a < .318))
    c = over(c, k["second"], (a >= .318) & (a < .425))
    c = over(c, k["second"], (np.abs(a - .625) < .012) & (z > 1.1))
    c = over(c, k["main"], (a < .023) & (y < 0) & (z > .75))       # placket
    c = over(c, k["main"] * .55, (np.abs(a - .023) < .0022) & (y < 0) & (z > .75) & (z < 1.27))
    c = over(c, k["second"], (z > .365) & (z < .535) & (y < .02))  # knees
    c = over(c, k["second"] * .7, ((np.abs(z - .365) < .003) | (np.abs(z - .535) < .003)) & (y < .02))
    c = over(c, k["main"] * .62, np.abs(z - .908) < .006)          # waist
    zips = lambda x0, z0, x1, z1: (np.abs((x1 - x0) * (z - z0) - (z1 - z0) * (a - x0)) / math.hypot(x1 - x0, z1 - z0) < .006) & (z < max(z0, z1)) & (z > min(z0, z1)) & (y < 0)
    c = over(c, k["second"], zips(.085, 1.045, .125, .975))
    c = over(c, k["third"], zips(.105, .85, .125, .765))
    pocket = np.maximum(np.abs(y + .002) - .055, np.abs(z - .615) - .055)
    c = over(c, k["main"] * .6, (a > .15) & ((np.abs(pocket) < .003) | ((np.abs(z - .648) < .003) & (pocket < 0))))
    for bx, bz, br, col in ((.075, 1.205, .021, k["zig"]), (.105, 1.140, .023, k["dark"] * 2.4)):    # two badges, no writing
        d = np.hypot(x - bx, z - bz)
        c = over(c, k["white"], (d < br) & (y < 0))
        c = over(c, col, (d < br - .004) & (y < 0))
    return c


def paint_hood(p, n, k):
    x, y, z = p.T
    inside = (np.hypot(x / .115, (y - .005) / .115) < 1.0) & (z > 1.24) & (n[:, 2] > -.2)
    return over(np.tile(k["main"], (len(p), 1)), k["third"], inside)


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    c = np.tile(k["main"], (len(p), 1))
    c = over(c, k["dark"], (z < 1.243) | (a > .795) | ((y < -.05) & (a > .74)))
    c = over(c, k["third"], (np.abs(a - .686) < .006) & (z >= 1.243))
    return over(c, k["second"], (np.abs(a - .668) < .012) & (z >= 1.243))


def paint_boot(p, n, k):
    x, y, z = p.T
    c = np.tile(k["main"], (len(p), 1))
    c = over(c, k["dark"], (z < .062) | ((y < -.10) & (z < .125)) | ((y > .05) & (z < .11)) | (np.abs(z - .205) < .0135) | (np.abs(z - .150) < .0135))
    c = over(c, k["dark"], (np.abs(np.abs(x) - .095) < .012) & (y > .02))
    return over(c, k["dark"] * 3.6, np.abs(z - .034) < .005)


def paint_head(p, n, k):
    x, y, z = p.T
    a = np.abs(x)
    c = np.tile(k["skin"], (len(p), 1))
    c *= (1 + .10 * np.exp(-((a - .06) ** 2 + (z - 1.475) ** 2) / .0012) * (y < 0))[:, None] * np.array((1, .94, .92)) ** np.exp(-((a - .06) ** 2 + (z - 1.475) ** 2) / .0012)[:, None]
    lip = (np.abs(z - 1.4365) < .0135 * np.sqrt(np.clip(1 - (a / .031) ** 2, 0, 1))) & (y < -.09)
    c = over(c, k["lips"], lip)
    c = over(c, k["lips"] * .35, (np.abs(z - 1.4365 - .07 * a - .10 * np.maximum(x - .008, 0)) < .0017) & (a < .032) & (y < -.09))
    brow = 1.560 + .34 * (a - .03) - 5.5 * np.maximum(a - .062, 0) ** 2 * 3        # low at the nose: fierce
    c = over(c, k["hair"], (np.abs(z - brow) < .0075 - .05 * np.maximum(a - .055, 0)) & (a > .020) & (a < .090) & (y < -.06))
    line = 1.635 - .08 * np.clip(y + .06, 0, .06) / .06 - .55 * np.clip(y - .03, 0, .2)      # the short hair above and behind the ears
    side = (z > line) | ((a > .108) & (np.abs(y + .035) < .016) & (z > 1.515))
    c = over(c, k["hair"] * .6 + k["skin"] * .4, side)
    ring = (np.abs(np.linalg.norm(np.stack([a, y, z], -1) - EYE, axis=-1) - .0375) < .003) & (np.abs(z - 1.535 - .30 * (a - .05)) < .005) & (y < -.1)
    return over(c, k["hair"] * .7, ring)


def paint_eyes(p, n, k):
    a, z = np.abs(p[:, 0]), p[:, 2]
    d = np.hypot(a - EYE[0] + .002, z - EYE[2] + .001)
    c = np.tile(k["white"], (len(p), 1))
    c = over(c, rgb("3A2114"), d < .0165)
    c = over(c, rgb("7A4A26"), d < .0140)
    c = over(c, rgb("0E0A0A"), d < .0075)
    return over(c, np.array((1.0, 1.0, 1.0)), np.hypot(p[:, 0] - np.sign(p[:, 0]) * EYE[0] - .005, z - EYE[2] - .006) < .0032)


def paint_hat(p, n, k):
    q = s.turn(p - (0, 0, .012), (0, .02, 1.62), 11)
    ang, z = np.arctan2(q[:, 0], q[:, 1] - .02), q[:, 2]
    c = np.tile(k["second"], (len(p), 1))
    zig = np.abs(((ang * 9 / math.pi) % 1) - .5) * 2               # 0..1..0 round the head
    c = over(c, k["zig"], (z > 1.660) & (np.abs(z - 1.677 - .020 * zig) < .0045))
    c = over(c, k["zig"], (z > 1.660) & (np.abs(z - 1.717 + .020 * zig) < .0045))
    rib = .5 + .5 * np.cos(ang * 38 + math.pi)
    c = c * (1 - .30 * np.where(z < 1.660, rib, 0))[:, None]
    knit = .5 + .5 * np.cos(ang * 110) * np.cos(z * 900)
    return c * (1 - .12 * np.where((z > 1.660) & (z < 1.765), knit, 0))[:, None]


def plain(name):
    return lambda p, n, k: np.tile(k[name], (len(p), 1))


# ---- Which bones move a point ------------------------------------------------------------------------------------------------------------
def step(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def chain(x, names, joints, half):
    """Along a limb: names[i] moves what lies between joints[i-1] and joints[i], with a soft change `half` each side of a joint."""
    w, left = {}, 1.0
    for n, j, h in zip(names, joints, half):
        t = step(j - h, j + h, x)
        w[n] = left * (1 - t)
        left *= t
    w[names[-1]] = w.get(names[-1], 0) + left
    return w


def mix(*parts):
    out = {}
    for w, share in parts:
        for n, v in w.items():
            out[n] = out.get(n, 0) + v * share
    return out


def move_suit(v):
    side, a = "Left" if v.x > 0 else "Right", abs(v.x)
    spine = chain(v.z, ("Hips", "Spine", "Spine1", "Spine2"), (.90, .99, 1.10), (.05, .05, .05))
    leg = {side + n: w for n, w in chain(-v.z, ("UpLeg", "Leg"), (-.435,), (.065,)).items()}
    arm = {side + n: w for n, w in chain(a, ("Shoulder", "Arm", "ForeArm"), (.165, .425), (.075, .06)).items()}
    high = v.z + .55 * max(v.y, 0) - .25 * max(-v.y, 0)              # the seat stays with the hips, the lap goes with the legs
    l = step(.83, .67, high)
    if v.z > .66:
        l *= step(-.03, .05, a)                                     # the crotch belongs to neither leg
    up = step(.09, .17, a) * step(1.08, 1.17, v.z) if a < .20 else 1.0
    if v.z < 1.05:
        up = 0
    return mix((mix((spine, 1 - up), (arm, up)), 1 - l), (leg, l))


def move_glove(v):
    side, a = "Left" if v.x > 0 else "Right", abs(v.x)
    if v.y < -.046 or (a < .775 and v.y < -.040 and v.z < 1.243 and a > .70):
        return {side + n: w for n, w in chain(a, ("Hand", "HandThumb1", "HandThumb2"), (.705, .738), (.02, .014)).items()}
    return {side + n: w for n, w in chain(a, ("ForeArm", "Hand", "HandIndex1", "HandIndex2"), (.668, .758, .800), (.012, .014, .012)).items()}


def move_boot(v):
    side = "Left" if v.x > 0 else "Right"
    foot = {side + n: w for n, w in chain(-v.y, ("Foot", "ToeBase"), (.115,), (.03,)).items()}
    up = step(.09, .16, v.z)
    return mix((foot, 1 - up), ({side + "Leg": 1.0}, up))


def move_gaiter(v):
    t = step(1.28, 1.38, v.z)
    return {"Spine2": 1 - t, "Neck": t}


# name: (shape, low, high, grid, quads, mirrored, colours, bones, share of the texture)
PARTS = {
    "suit": (suit, (-.72, -.20, .13), (.72, .20, 1.34), .0075, 3000, False, paint_suit, move_suit, 1.0),
    "hood": (hood, (-.18, -.18, 1.12), (.18, .26, 1.46), .007, 420, False, paint_hood, lambda v: {"Spine2": 1.0}, .8),
    "gaiter": (gaiter, (-.1, -.1, 1.22), (.1, .1, 1.42), .008, 120, False, plain("second"), move_gaiter, .6),
    "glove": (glove, (.56, -.12, 1.17), (.87, .08, 1.33), .0040, 520, True, paint_glove, move_glove, 1.0),
    "boot": (boot, (.0, -.22, -.01), (.20, .11, .34), .0050, 520, True, paint_boot, move_boot, .9),
    "head": (head, (-.16, -.19, 1.30), (.16, .18, 1.73), .0040, 1500, False, paint_head, lambda v: {"Neck": 1 - step(1.36, 1.42, v.z), "Head": step(1.36, 1.42, v.z)}, 1.9),
    "eyes": (eyes, (-.10, -.15, 1.48), (.10, -.05, 1.57), .0040, 90, False, paint_eyes, lambda v: {"Head": 1.0}, 3.0),
}
ON_HEAD = {
    "hair": (hair, (-.20, -.21, 1.44), (.20, .23, 1.83), .0050, 1300, plain("hair")),
    "hair_hat": (hair_hat, (-.18, -.19, 1.44), (.18, .20, 1.72), .0050, 500, plain("hair")),
    "hat": (hat, (-.20, -.20, 1.52), (.20, .25, 1.90), .0045, 1000, paint_hat),
}


# ---- One texture -------------------------------------------------------------------------------------------------------------------------
def lay_out(objects, share):
    """Texture coordinates: every part flattened, sized by its share, packed into one square."""
    for ob in objects:
        s.alone(ob)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        me, uv = ob.data, ob.data.uv_layers.active.data
        flat = sum(abs(sum(uv[a].uv.cross(uv[b].uv) for a, b in zip(f.loop_indices, [*f.loop_indices[1:], f.loop_indices[0]]))) / 2 for f in me.polygons)
        k = share[ob.name] * math.sqrt(sum(f.area for f in me.polygons) / max(flat, 1e-9))
        for d in uv:
            d.uv *= k
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=.003, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def shade(ob, tree):
    """How open to the sky and the sides each point is, 0 to 1: the engine does not darken hollows."""
    way = [Vector(v) for v, _ in scalp(40, lambda v: -2)]
    out = np.zeros(len(ob.data.vertices))
    for i, v in enumerate(ob.data.vertices):
        rays = [d for d in way if d.dot(v.normal) > .15]
        hit = sum(d.dot(v.normal) for d in rays if tree.ray_cast(v.co + v.normal * .004, d, .16)[0])
        out[i] = 1 - hit / max(sum(d.dot(v.normal) for d in rays), 1e-6)
    return out


def bake(objects, paints, looks, size=2048, dark=.42):
    """The texture of each look: {name: colours} -> ART/<name>.png, half of `size` (the edges are smoothed that way)."""
    spots = {name: np.zeros((size, size, 3), np.float32) for name in looks}
    full = np.zeros((size, size), bool)
    verts, tris = [], []
    for ob in objects:
        k = len(verts)
        verts += [tuple(v.co) for v in ob.data.vertices]
        tris += [tuple(i + k for i in f.vertices) for f in ob.data.polygons]
    tree = BVHTree.FromPolygons(verts, tris)
    for ob in objects:
        me = ob.data
        me.calc_loop_triangles()
        light, uv = shade(ob, tree), np.array([d.uv for d in me.uv_layers.active.data]) * size - .5
        co, no = np.array([v.co for v in me.vertices]), np.array([v.normal for v in me.vertices])
        P, N, L, at = [], [], [], []
        for t in me.loop_triangles:
            a, b, c = uv[list(t.loops)]
            low, high = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 2, np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 2
            gx, gy = np.meshgrid(np.arange(low[0], high[0] + 1), np.arange(low[1], high[1] + 1))
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < 1e-9:
                continue
            w1 = ((gx - a[0]) * (c[1] - a[1]) - (gy - a[1]) * (c[0] - a[0])) / area
            w2 = ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0])) / area
            w0 = 1 - w1 - w2
            pad = 2.0 / math.sqrt(abs(area))
            ok = (w0 > -pad) & (w1 > -pad) & (w2 > -pad) & (gx >= 0) & (gy >= 0) & (gx < size) & (gy < size)
            w = np.stack([w0[ok], w1[ok], w2[ok]], -1)
            v = list(t.vertices)
            P.append(w @ co[v]); N.append(w @ no[v]); L.append(w @ light[v])
            at.append(np.stack([gy[ok], gx[ok], w.min(-1) >= -1e-6], -1))
        P, N, L, at = (np.concatenate(q) for q in (P, N, L, at))
        order = np.argsort(at[:, 2], kind="stable")                # what is inside a triangle goes over another's edge
        at, P, N, L = at[order], P[order], N[order], np.clip(L[order], 0, 1)
        for name, k in looks.items():
            spots[name][at[:, 0], at[:, 1]] = np.clip(paints[ob.name](P, N, k) * (1 - dark * (1 - L))[:, None], 0, 1)
        full[at[:, 0], at[:, 1]] = True
    for name, spot in spots.items():
        spot[~full] = spot[full].mean(0)
        half = spot.reshape(size // 2, 2, size // 2, 2, 3).mean((1, 3))
        img = bpy.data.images.new(name, size // 2, size // 2, alpha=False)
        img.pixels.foreach_set(np.concatenate([half, np.ones((size // 2, size // 2, 1), np.float32)], -1).astype(np.float32).ravel())
        img.filepath_raw, img.file_format = os.path.abspath(f"{ART}{name}.png"), "PNG"
        img.save()
        print("wrote", img.filepath_raw)


# ---- Poses -------------------------------------------------------------------------------------------------------------------------------
def facing(y, z):
    """A turn whose y goes along y and whose z looks as near to z as it can."""
    y = Vector(y).normalized()
    x = y.cross(Vector(z)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def pose(arm, name, hip, bend, hands, feet, elbows, knees, curl=75, shoulders=12):
    """A held pose as a clip of its own: hands and feet are given for the left, as (place of the joint, its turn); the right side mirrors it.
    bend: {bone: degrees forward}. elbows and knees: the points they look at."""
    B, rest, see = arm.pose.bones, arm.data.bones, bpy.context.view_layer
    for pb in B:
        pb.rotation_mode, pb.matrix_basis = "QUATERNION", Matrix.Identity(4)
    B["Hips"].location = rest["Hips"].matrix_local.to_3x3().inverted() @ (Vector(hip) - rest["Hips"].head_local)
    turns = {n: (deg, 0) for n, deg in bend.items()}                # bone: degrees about its x (forward, or a finger's curl) and its z
    for side, m in (("Left", 1), ("Right", -1)):
        turns |= {side + "Shoulder": (0, shoulders * m), side + "HandIndex1": (curl, 0), side + "HandIndex2": (curl * 1.15, 0), side + "HandThumb1": (curl * .35, 0),
                  side + "HandThumb2": (curl * .5, 0)}
    for n, (x, z) in turns.items():
        B[n].rotation_quaternion = (Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(x), 3, "X")).to_quaternion()
    see.update()
    for side, m in (("Left", 1), ("Right", -1)):
        flip = Matrix.Diagonal((m, 1, 1))
        for names, (at, y, z), pole in ((("Arm", "ForeArm", "Hand"), hands, elbows), (("UpLeg", "Leg", "Foot"), feet, knees)):
            goal, pole = flip @ Vector(at), flip @ Vector(pole)
            one, two, end = (B[side + n] for n in names)
            a, b, start = one.length, two.length, one.head.copy()
            way = goal - start
            far = way.length
            if far > a + b:
                print(f"  {name} {side}{names[2]}: {1000 * (far - a - b):.0f} mm too far")
            d = min(far, (a + b) * .999)
            way.normalize()
            out = pole - start
            out = (out - way * out.dot(way)).normalized()           # where the joint points
            along = (a * a - b * b + d * d) / (2 * d)
            joint = start + way * along + out * math.sqrt(max(a * a - along * along, 0))
            stop = start + way * d
            for bone, p, q in ((one, start, joint), (two, joint, stop)):
                y1 = (q - p).normalized()
                if names[0] == "Arm":                               # the elbow points along x on the left, against it on the right
                    x1 = (out - y1 * out.dot(y1)).normalized() * m
                else:
                    x1 = y1.cross(out).normalized()
                bone.matrix = Matrix.Translation(p) @ Matrix((x1, y1, x1.cross(y1))).transposed().to_4x4()
                see.update()
            end.matrix = Matrix.Translation(stop) @ facing(flip @ Vector(y), flip @ Vector(z)).to_4x4()
            see.update()
    h = B["Head"].matrix
    print(f"  {name} head at {[round(q, 4) for q in h.translation]}, up {[round(q, 4) for q in h.col[1].xyz]}, forward {[round(q, 4) for q in h.col[2].xyz]}")
    B["Hips"].location.z = 0                                        # the engine plays no sideways or forward place of the hips: the scene puts the rider at hip[1]
    arm.animation_data_create().action = bpy.data.actions.new(name)
    for pb in B:
        for f in (0, 30):
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)


def export(path, objects, **more):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=False,
                              **({"export_animations": False} | more))
    print("wrote", path)


def main(glasses):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(ART, exist_ok=True)
    made, paints, share, bones = [], {}, {}, {}
    for name, (f, low, high, grid, quads, mirror, colours, move, part) in PARTS.items():
        ob = s.mesh(name, f, low, high, grid, quads, mirror)
        made.append(ob)
        paints[name], share[name], bones[name] = colours, part, move
        print(f"{name}: {sum(len(q.vertices) - 2 for q in ob.data.polygons)} triangles")
    bpy.ops.import_scene.gltf(filepath=glasses)
    ob = [o for o in bpy.context.selected_objects if o.type == "MESH"][0]
    ob.data.transform(ob.matrix_world)
    ob.parent, ob.matrix_world, ob.name = None, Matrix.Identity(4), "glasses"
    s.alone(ob)
    for layer in list(ob.data.color_attributes):
        ob.data.color_attributes.remove(layer)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.remove_doubles(threshold=1e-5); bpy.ops.object.mode_set(mode="OBJECT")
    made.append(ob)
    paints["glasses"], share["glasses"], bones["glasses"] = plain("glasses"), .5, lambda v: {"Head": 1.0}
    lay_out(made, share)
    bake(made, paints, {"alex": ALEX, "stand_in": STAND_IN})
    for name, (f, low, high, grid, quads, colours) in ON_HEAD.items():
        ob = s.mesh(name, f, low, high, grid, quads, even=name == "hat")
        paints[name], share[name] = colours, 1.0
        lay_out([ob], share)
        bake([ob], paints, {f"alex_{name}": ALEX, f"stand_in_{name}": STAND_IN}, 1024 if name == "hat" else 512, .5)
        ob.data.transform(Matrix.Translation(-HEAD))
        export(f"{OUT}alex_{name}.glb", [ob])
        print(f"{name}: {sum(len(q.vertices) - 2 for q in ob.data.polygons)} triangles")
        ob.hide_viewport = True

    arm = rig.armature("Rider")
    for ob in made:
        for v in ob.data.vertices:
            w = sorted(((x, n) for n, x in bones[ob.name](v.co).items() if x > .004), reverse=True)[:4]
            for x, n in w:
                (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([v.index], x / sum(q for q, _ in w), "REPLACE")
    s.alone(made[0])
    for ob in made:
        ob.select_set(True)
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = "Alex"
    body.parent = arm
    body.modifiers.new("Rider", "ARMATURE").object = arm
    print(f"body: {sum(len(q.vertices) - 2 for q in body.data.polygons)} triangles")
    export(f"{OUT}alex.glb", [arm, body])
    top = body.vertex_groups["Head"].index
    small = [v.co.copy() for v in body.data.vertices]
    for v in body.data.vertices:
        w = sum(g.weight for g in v.groups if g.group == top)
        v.co = v.co.lerp(HEAD + (v.co - HEAD) * BIG, w)
    export(f"{OUT}alex_big.glb", [arm, body])
    for v, co in zip(body.data.vertices, small):
        v.co = co

    bpy.context.scene.render.fps = 30
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, 30
    lean = math.radians(40)
    up, tangent = Vector((0, math.sin(lean), math.cos(lean))), Vector((0, -math.cos(lean), math.sin(lean)))        # the wheel's axis, and the rim at its side
    grip = Vector((.293, -.413 + .425 * math.sin(lean) + .060 * math.cos(lean), .35 + .425 * math.cos(lean) - .060 * math.sin(lean)))   # on the Classic's rim, a little to the rider
    y = (-up + Vector((-.10, -.35, .15))).normalized()
    palm = Vector((-1, 0, -.15))
    hand = (grip - y * .062 - palm.normalized() * .045, y, palm)
    a = math.radians(18)                                            # the brake pedal's slope: toes down
    toes = Matrix.Rotation(math.radians(12), 3, "Z") @ Matrix.Rotation(a, 3, "X")
    fy, fz = (Vector((.005, -.11, -.08)), Vector((0, 0, 1)))
    foot = (Vector((.275, -.095, .239)) + toes @ Vector((0, .062, .117)), toes @ fy, toes @ fz)
    flat = Matrix.Rotation(math.radians(20), 3, "Z")
    waist = (Vector((.232, .455, .80)), Vector((-.25, -.9, -.25)), Vector((-.92, .15, -.2)))
    floor = (Vector((.475, .70, .185)), flat @ fy, flat @ fz)
    clips = {
        "ride": dict(hip=(0, .375, .556), bend={"Hips": 0, "Spine": 9, "Spine1": 9, "Spine2": 8, "Neck": -8, "Head": -14}, hands=hand, feet=foot, elbows=(.75, .55, .55), knees=(.75, -.5, 1.35)),
        "copilot": dict(hip=(0, .955, .602), bend={"Spine": 5, "Spine1": 5, "Spine2": 5, "Neck": -4, "Head": -8}, hands=waist, feet=floor, elbows=(.9, .95, .5), knees=(.95, .1, 1.1), curl=45),
        "stand": dict(hip=(0, 0, .775), bend={}, hands=(Vector((.385, -.02, .83)), Vector((.25, -.1, -1)), Vector((-1, 0, -.25))),
                      feet=(Vector((.115, 0, .115)), flat @ fy, flat @ fz), elbows=(.9, .9, 1.0), knees=(.25, -2, .5), curl=22, shoulders=0),
    }
    for name, how in clips.items():
        pose(arm, name, **how)
        export(f"{OUT}rider_{name}.glb", [arm], export_animations=True, export_animation_mode="ACTIVE_ACTIONS", export_force_sampling=True)


main(sys.argv[sys.argv.index("--") + 1])
