"""Alex (CB-33): body on the shared skeleton (rig.py), curls, hat and glass on the head bone, textures. Its clips: clips.py.
  bash Tools/models/build.sh riders
Everything is in the T-pose, metres, 0 under the soles, facing -Y. A part is a function giving its detailed shape (shape.py): a light mesh is made of it, and
the detail goes into the textures (bake.py). What is drawn here follows the model sheet and the human's words; the sheet is not in the repo."""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake
import rig
import shape as s

OUT, ART = "Assets/Models/Riders/", "Assets/Textures/Riders/"
HEAD, BIG = rig.HEAD, rig.BIG                                     # the head is modelled small and made bigger about its bone at the end
sin, cos, near, seam, inside = np.sin, np.cos, s.near, s.seam, s.inside


def rgb(h):
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


ONLY = os.environ.get("ONLY", "").split()                           # "x hat hair_hat": head and collar, and these parts on it
QUICK = "QUICK" in os.environ                                       # a small texture, to look at while working
ALEX = dict(main=rgb("FF3A92"), second=rgb("1CB0F0"), third=rgb("FFDC28"), dark=rgb("2B2B30"), white=rgb("F4F4F4"), skin=rgb("C08253"), lips=rgb("AC664E"),
            hair=rgb("54392C"), glasses=rgb("E3202B"), band=rgb("D9468F"), zig=rgb("FFC4DC"), felt=rgb("F1EADB"))
STAND_IN = ALEX | dict(main=rgb("4E9A51"), second=rgb("E8E2CC"), third=rgb("C94A3A"), skin=rgb("E5B08E"), lips=rgb("C97F70"), hair=rgb("7A4E30"), glasses=rgb("404048"))
                                                                    # the copilot in the pictures: nobody of the ten
PALE = ALEX | dict(second=rgb("F7F7F7"), band=rgb("8E8E8E"), zig=rgb("FFFFFF"))       # the hat for the garage's colours: a script multiplies all of it by one colour
GLOW = PALE | dict(second=rgb("000000"), band=rgb("5A5A5A"), zig=rgb("FFFFFF"))      # its yarn that shines faintly by itself: on a black hat nothing else could show


def both(p):
    return np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1)


# ---- The suit ----------------------------------------------------------------------------------------------------------------------------
BANDS = (.262, .318, .425)                                        # the sleeve's sewn lines: metres from the middle
KNEE = (.385, .545)


def line(a, z, x0, z0, x1, z1):
    """How far from the line between two points, and how far along it (0 to 1)."""
    d = np.array((x1 - x0, z1 - z0))
    t = ((a - x0) * d[0] + (z - z0) * d[1]) / (d @ d)
    return np.hypot(a - x0 - np.clip(t, 0, 1) * d[0], z - z0 - np.clip(t, 0, 1) * d[1]), t


def chevron(a, z):
    return z - 1.105 - .40 * np.minimum(a, .2)                      # the height over a V whose point is on the chest


def cargo(y, z):
    return np.maximum(np.abs(y - .004) - .054, np.abs(z - .612) - .055)


BADGES = ((.078, 1.212, .021), (.112, 1.142, .023))
PATCH = (.222, .286, .030)                                          # on the left sleeve: from, to, half as wide


def suit(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a, q, front = np.abs(x), both(p), inside(y + .02, .02)
    torso = s.stack(p, [(0.905, .152, .116, .122), (0.935, .184, .148, .148), (0.985, .202, .166, .162), (1.06, .204, .167, .160), (1.15, .198, .156, .152), (1.22, .178, .132, .140),
                        (1.27, .135, .104, .118), (1.315, .088, .078, .093)], 2.3)
    hips = s.stack(p, [(0.70, .150, .122, .132), (0.76, .170, .136, .152), (0.83, .170, .134, .148), (0.885, .156, .120, .127), (0.905, .152, .116, .122)], 2.4)
    leg = s.rope(q, [((.092, .005, .76), .100), ((.098, 0, .62), .102), ((.099, -.004, .47), .092), ((.098, .003, .385), .094), ((.096, .008, .350), .096), ((.095, .010, .318), .070), ((.095, .010, .275), .058)],
                 (1, 1.08, 1))
    arm = s.rope(q, [((.10, 0, 1.225), .098), ((.19, 0, 1.24), .100), ((.30, 0, 1.248), .097), ((.425, 0, 1.25), .086), ((.53, 0, 1.25), .093), ((.590, 0, 1.25), .083), ((.604, 0, 1.25), .046)])
    # Padding: each panel is a puff between its sewn lines, crumpled, and more so where the body bends or an elastic gathers it.
    sleeve = inside(1.10 - z) * inside(.185 - a, .012)
    round_arm, round_leg, round_body = np.arctan2(z - 1.25, y) * .09, np.arctan2(a - .096, y) * .09, np.arctan2(x, y) * .15
    for at in (.196, *BANDS):
        arm = arm + seam(a - at, round_arm)
    bends = near(a - .425, .06) + .7 * near(a - .60, .05) + .8 * near(a - .20, .05)
    arm = arm + (.0030 + .0045 * bends) * s.crease(p * (1.0, .55, .55), .034) + .0022 * s.crease(p, .019) * bends
    leg = leg + near(z - .335, .025) * .0045 * np.abs(sin(round_leg * 95)) ** 1.5 + (.0030 + .0045 * near(z - .45, .07) + .004 * near(z - .69, .06)) * s.crease(p * (.55, .55, 1.0), .036)
    knee = np.minimum(np.minimum(z - KNEE[0], KNEE[1] - z), .02 - y)                                   # above 0 on the knee pads
    leg = leg - .0045 * inside(-knee, .003) + seam(knee, round_leg + z, .0015) + .001 * near(knee - .010, .0016) * (1 + cos((z + round_leg) * 500))
    leg = s.carve(.02, np.maximum(leg, .262 - z), np.maximum(a - .009, z - .665))                      # two legs, not one: they part below the crotch
    seat = s.ball(q, (.078, .055, .765), (.088, .094, .094))
    low = s.blend(.04, s.blend(.05, hips, leg), seat) + .0022 * s.crease(p, .05) + seam(x + (z > .88) * 9, z, .003) * inside(z - .86)
    low = np.where(z > .905, 9, low)
    torso = torso + (.0028 + .004 * near(z - .97, .035)) * s.crease(p, .042) + .003 * near(z - .955, .03) * np.abs(sin(round_body * 85)) ** 1.5
    v = chevron(a, z)
    on_chest = inside(a - .19, .01) * inside(.95 - z, .01)
    torso = torso + (seam(v - .036, a) + seam(v + .036, a)) * on_chest
    top = s.blend(.06, torso, arm)
    out = s.blend(.012, low, top)
    belt = s.stack(p, [(.882, .158, .123, .129), (.905, .159, .124, .130), (.928, .160, .125, .131)], 2.4) + .0022 * cos(round_body * 520)      # ribbed elastic
    out = s.blend(.006, out, belt)
    placket = s.stack(p, [(.93, .021, .163, .03), (1.0, .021, .175, .03), (1.06, .021, .174, .03), (1.15, .021, .164, .03), (1.25, .021, .130, .03)], 6)
    out = s.blend(.008, out, np.maximum(placket, torso - .008) + .0012 * near(np.abs(x) - .015, .0012) * (1 + cos(z * 700)))
    # What is sewn on.
    d, t = line(a, z, .092, 1.050, .134, .978)
    out = out - .0040 * inside(d - .0085) * front + .0022 * near(d, .0014) * front
    d, t = line(a, z, .108, .862, .130, .772)
    out = out - .0030 * inside(d - .0065) * front - .0012 * near(d, .0022) * (1 + cos(z * 1500)) * front
    pocket, out_side = cargo(y, z), inside(.12 - a, .008)
    out = out - (.0065 * inside(pocket, .003) + .0045 * inside(np.maximum(pocket, .640 - z), .002)) * out_side + (.0012 * near(pocket + .007, .0012) * (1 + cos((y + z) * 600))) * out_side
    out = out - .004 * near(np.hypot(y - .004, z - .650), .0045) * out_side
    for bx, bz, br in BADGES:
        r = np.hypot(x - bx, z - bz)
        out = out - .0040 * inside(r - br, .0012) * front + .0010 * near(r - br + .004, .0010) * front
    patch = np.maximum(np.abs(x - (PATCH[0] + PATCH[1]) / 2) - (PATCH[1] - PATCH[0]) / 2, np.abs(y) - PATCH[2])
    out = out - (.0025 * inside(patch, .001) + .0008 * near(patch + .003, .001) * cos((x + y) * 1100)) * inside(1.27 - z)
    tab = np.maximum(np.abs(a - .572) - .012, 1.18 - z)
    return out - .0035 * inside(tab, .0015) * sleeve


CLOTH, SHELL = .46, .95                                             # how rough: the suit's slight sheen, and wool or felt


def over(state, colour, where, rough=None, metal=None):
    c, r, m = state
    return (np.where(where[..., None], colour, c), r if rough is None else np.where(where, rough, r), m if metal is None else np.where(where, metal, m))


def start(p, colour, rough=CLOTH):
    return np.tile(colour, (len(p), 1)), np.full(len(p), rough), np.zeros(len(p))


def paint_suit(p, n, k):
    x, y, z = p.T
    a, front = np.abs(x), y < 0
    o = start(p, k["main"])
    v, chest = chevron(a, z), (a < .2) & (z > .95)
    o = over(o, k["second"], chest & (v > .036))
    o = over(o, k["third"], chest & (np.abs(v) <= .036))
    o = over(o, k["main"], (a > .196) & (z > 1.1))                 # sleeve: main, a band, the second colour to the elbow, main
    o = over(o, k["third"], (a > .188) & (a < BANDS[0] + .005) & (z > 1.12) & (z < 1.18))
    o = over(o, k["third"], (a > BANDS[0]) & (a < BANDS[1]) & (z > 1.1))
    o = over(o, k["second"], (a >= BANDS[1]) & (a < BANDS[2]) & (z > 1.1))
    o = over(o, k["second"], (np.abs(a - .572) < .012) & (z > 1.18))
    o = over(o, k["main"], (a < .0225) & front & (z > .93) & (z < 1.29))
    o = over(o, k["second"], (z > KNEE[0]) & (z < KNEE[1]) & (y < .02))
    o = over(o, k["main"] * .80, np.abs(z - .905) < .024, .7)
    d, t = line(a, z, .092, 1.050, .134, .978)
    o = over(o, k["second"], (d < .0090) & front)
    o = over(o, k["second"] * .45, (d < .0012) & front)
    d, t = line(a, z, .108, .862, .130, .772)
    o = over(o, k["third"], (d < .0065) & front)
    o = over(o, rgb("8C8C92"), (d < .0024) & front, .35, 1)
    o = over(o, rgb("C9C9CF"), (np.hypot(a - .108, z - .858) < .0055) & front, .3, 1)
    o = over(o, rgb("B9B9C0"), (np.hypot(y - .004, z - .650) < .0055) & (a > .12), .3, 1)
    for i, (bx, bz, br) in enumerate(BADGES):                      # two enamel badges and a patch: pictures, no writing
        dx, dz = x - bx, z - bz
        r = np.hypot(dx, dz)
        on = (r < br) & front & (z > .95)
        o = over(o, rgb("D5D5DA"), on, .3, 1)
        on &= r < br - .0035
        if i == 0:                                                  # a snowflake
            o = over(o, k["band"], on, .25, 0)
            arms = np.abs(sin(np.arctan2(dz, dx) * 3)) * r
            o = over(o, k["white"], on & (r < .0135) & ((arms < .0028) | (np.abs(r - .0085) < .0012)), .25, 0)
        else:                                                       # a peak under a striped sky
            o = over(o, np.array((.33, .36, .42)), on, .25, 0)
            o = over(o, k["third"], on & (np.abs(dz - .008) < .0022), .25, 0)
            o = over(o, k["main"], on & (np.abs(dz - .013) < .0022), .25, 0)
            o = over(o, k["white"], on & (dz < .004 - 1.0 * np.abs(dx + .003)), .25, 0)
    u, w = (y / PATCH[2]), (x - PATCH[0]) / (PATCH[1] - PATCH[0])    # u: -1 front to 1 back; w: 0 at the shoulder's side to 1
    on = (np.abs(u) < 1) & (w > 0) & (w < 1) & (z > 1.27)
    o = over(o, rgb("37476E"), on, .8)
    on &= (np.abs(u) < .86) & (np.abs(w - .5) < .41)
    o = over(o, rgb("8FD0F2"), on)
    o = over(o, k["third"], on & (np.hypot(u - .42, (w - .32) * 1.05) < .19))
    o = over(o, rgb("5B6FA8"), on & (1 - w < .62 - .75 * np.abs(u + .20)))
    o = over(o, k["white"], on & (1 - w < .62 - .75 * np.abs(u + .20)) & (1 - w > .42 + .06 * sin(u * 22)))
    return over(o, rgb("E8505A"), on & (w > .80))


# ---- Hood, collar, gloves, boots -----------------------------------------------------------------------------------------------------------
def hood(p):
    ring = [(0, -.128, 1.258, .024), (.050, -.122, 1.285, .030), (.100, -.080, 1.325, .036), (.128, -.005, 1.358, .042), (.108, .082, 1.376, .050), (0, .124, 1.380, .056)]
    q = both(p)
    roll = s.rope(q, [((x, y, z), r) for x, y, z, r in ring])
    pouch = s.ball(s.turn(p, (0, .15, 1.28), -14), (0, .152, 1.270), (.156, .074, .130))
    out = s.blend(.05, roll, pouch)
    edge = np.hypot(p[..., 0] / .118, (p[..., 1] - .002) / .112) - 1
    out = out + seam((edge - .16) * .11, np.arctan2(p[..., 0], p[..., 1]) * .13, .0025) * inside(1.27 - p[..., 2], .01) + seam(p[..., 0] + 9 * (p[..., 1] < .08), p[..., 2], .004)
    return out + .0042 * s.crease(p, .045) + .0018 * s.crease(p, .022)


def paint_hood(p, n, k):
    x, y, z = p.T
    lining = (np.hypot(x / .118, (y - .002) / .112) < 1.10) & (z > 1.235) & (n[:, 2] > -.35)
    o = over(start(p, k["main"]), k["third"], lining, .7)
    return over(o, rgb("C9C9CF"), np.hypot(x - .030, z - 1.285) + 9 * (y > -.1) < .0065, .3, 1)     # a snap


def gaiter(p):
    out = s.stack(p, [(1.24, .080, .082, .085), (1.33, .078, .082, .080), (1.385, .076, .080, .076), (1.40, .066, .070, .068)], 2)
    ang = np.arctan2(p[..., 0], p[..., 1])
    zip_ = np.abs(p[..., 0]) + 9 * (p[..., 1] > 0)
    return out + .0012 * cos(ang * 60) * inside(.008 - zip_) - .0020 * inside(zip_ - .0065, .001) - .0012 * near(zip_, .0022) * (1 + cos(p[..., 2] * 1500))


def paint_gaiter(p, n, k):
    d = np.abs(p[:, 0]) + 9 * (p[:, 1] > 0)
    o = over(start(p, k["second"], .8), k["second"] * .6, d < .0065)
    return over(o, k["third"], d < .0024, .35, 1)


FINGERS = ((-.036, .836, .0168), (-.0122, .850, .0176), (.0122, .845, .0174), (.0350, .822, .0160))


def glove(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    hand = s.box(p, (.722, 0, 1.248), (.050, .049, .026), .024)
    cuff = s.rope(p, [((.622, 0, 1.25), .066), ((.668, 0, 1.25), .060), ((.688, 0, 1.25), .042)])
    ang = np.arctan2(z - 1.25, y)
    cuff = cuff + .0020 * np.abs(sin(ang * 13)) * near(x - .690, .014) + seam(x - .645, ang * .06, .002)
    strap = np.abs(x - .668) - .010
    cuff = cuff - .0032 * inside(strap, .0012)
    out = s.blend(.03, hand, cuff)
    back = inside(1.252 - z, .004)
    out = out + (.0030 * near(np.abs(y) - .012, .003) + .0030 * near(y, .003)) * back * inside(np.abs(x - .735) - .02, .006)                 # ribs on the back
    for fy, end, r in FINGERS:
        out = s.blend(.007, out, s.rope(p, [((.75, fy, 1.249), r), ((end, fy * 1.04, 1.247), r * .9)]) + .0016 * near(x - .800, .003) + .0016 * near(x - .758, .003))
    thumb = s.rope(p, [((.69, -.032, 1.243), .021), ((.735, -.068, 1.232), .0185), ((.774, -.089, 1.224), .016)])
    out = s.blend(.016, out, thumb)
    return out + .0010 * s.crease(p, .016) + .0014 * near(z - 1.243, .0016) * inside(.70 - x, .003)


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["main"])
    o = over(o, k["dark"], ((n[:, 2] < -.30) & (z < 1.250) & (a > .69)) | (a > .838), .62)
    o = over(o, k["second"], np.abs(a - .668) < .010)
    return over(o, k["third"], np.abs(a - .649) < .005)


def boot_parts(p):
    """A pac boot: a thick rubber shell with a ribbed sole and a raised toe cap, a leather upper laced through D rings, a felt liner rolled over the top."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    mid = .095 + np.interp(-y, (0, .2), (0, .009))
    shaft, instep = LEG(p), FOOT(p)
    upper = s.blend(.03, shaft, instep) + .0016 * s.crease(p, .022) + .0022 * near(z - .160, .02) * s.crease(p * (.5, .5, 1), .016)
    upper = upper + seam(np.abs(x - mid) - .040 - 9 * (y > .02), z, .0012) + seam(z - .236, x + y, .001) + seam(np.abs(y - .05) + 9 * (z > .16), z, .001)
    tongue = s.blend(.03, shaft, instep) - .0035 + 9 * np.maximum(np.abs(x - mid) - .023, 0) + 9 * np.maximum(y + .02, 0) + .0008 * s.crease(p, .014)
    loaf = s.rope(p, [((.095, .034, .070), .067), ((.097, -.040, .066), .0635), ((.100, -.112, .064), .0685), ((.102, -.150, .060), .0650)], (1.07, 1, 1))
    brim = np.interp(-y, (-.09, -.03, .03, .080, .122, .16), (.122, .114, .096, .106, .160, .20))      # the shell's upper edge: high at the heel and over the toes
    shell = np.maximum(loaf, z - brim)
    lip = np.maximum(loaf - .0052, np.abs(z - brim + .007) - .0075)
    toe = y + .098 + 9 * (x - .101) ** 2
    cap = np.maximum(np.maximum(loaf - .0075, toe), .046 - z)
    shell = s.blend(.003, shell + .003 * near(toe - .006, .004), lip, cap)
    flat = p * (1, 1, 0) + (0, 0, .02)
    rim = s.rope(flat, [((.095, .034, .02), .0775), ((.097, -.050, .02), .0715), ((.102, -.146, .02), .0785)])
    around = np.arctan2(x - .098, y + .055)
    tread = .0060 * inside(cos(around * 30), .25) * inside(np.abs(z - .016) - .016, .002)
    sole = np.maximum(rim + tread, np.abs(z - .025) - .025)
    sole = s.blend(.003, sole + .0028 * near(z - .039, .0024), np.maximum(rim - .004, np.abs(z - .047) - .006))
    felt = s.rope(p * (1, 1, .66), [((.095 + .064 * cos(t), .010 + .067 * sin(t), .284 * .66), .0235) for t in np.linspace(0, 2 * np.pi, 17)])
    felt = np.maximum(felt, s.rope(p, [((.095, .010, .4), .046), ((.095, .010, .22), .046)]) * -1) + .0016 * s.noise(p, .0045) + .0026 * s.noise(p, .014) + .002 * near(z - .256, .003)
    return dict(upper=upper, tongue=tongue, shell=shell, sole=sole, felt=felt, cap=cap + .0005, lace=laces(p))


def LEG(p):
    return s.rope(p, [((.095, .010, .270), .076), ((.095, .010, .175), .071), ((.095, .004, .122), .066)])


def FOOT(p):
    return s.rope(p, [((.095, .012, .118), .064), ((.097, -.050, .100), .056), ((.099, -.100, .078), .052)])


def on_front(x, z, out=.004):
    """The point on the upper's front (or side) at this x and height."""
    y = -.16
    for _ in range(60):
        q = np.array([[x, y, z]])
        d = min(float(LEG(q)[0]), float(FOOT(q)[0])) - .0035
        y += max(d, 0) * .8
    return np.array((x, y - out, z))


ROWS = [(.142 + .0235 * i, .0330 - .0008 * i) for i in range(5)]     # height, and how far to the side
KNOTS = [[on_front(.096 + m * w, z) for m in (-1, 1)] for z, w in ROWS]
LACES = [(KNOTS[i][0], KNOTS[i + 1][1]) for i in range(4)] + [(KNOTS[i][1], KNOTS[i + 1][0]) for i in range(4)] + [tuple(KNOTS[0]), tuple(KNOTS[4])]
_top = on_front(.096, .2360, .010)
BOW = [[_top, _top + (m * .020, -.010, .006), _top + (m * .034, -.006, -.006), _top + (m * .020, -.008, -.012), _top] for m in (-1, 1)] + \
      [[_top, _top + (m * .012, -.008, -.018), _top + (m * .020, -.006, -.034)] for m in (-1, 1)]


def laces(p):
    out = np.full(p.shape[:-1], 9.0)
    for a, b in LACES:
        c = (a + b) / 2
        c = on_front_cache(c)
        out = np.minimum(out, s.rope(p, [(a, .0042), (c, .0042), (b, .0042)]))
    for q in BOW:
        out = np.minimum(out, s.rope(p, [(v, .0036) for v in q]))
    return s.blend(.004, out, s.ball(p, _top, .0075))


_front = {}


def on_front_cache(c):
    key = tuple(np.round(c, 5))
    if key not in _front:
        _front[key] = on_front(c[0], c[2], .0055)
    return _front[key]


HOLES = []


def rings():
    """The metal rings the laces go through: small plates with a D's outline on the leather; their hole is painted."""
    v, f = [], []
    leather = lambda p: s.blend(.03, LEG(p), FOOT(p))
    for pair in KNOTS:
        for m, c in zip((-1, 1), pair):
            c = Vector(c)
            n = Vector(s.slope(leather, np.array([c]))[0])
            u = Vector((0, 0, 1)).cross(n).normalized() * m          # away from the laces
            if u.x * m < 0:
                u = -u
            w = n.cross(u).normalized()
            w = w if w.z > 0 else -w
            HOLES.append(tuple(c + u * .0010 + n * .0045))
            for side in (1, -1):
                k = len(v)
                for high, big in ((.0045, 1.0), (-.004, 1.12)):
                    for x, z in ((-.0065, .0085), (.0030, .0085), (.0095, .0040), (.0095, -.0040), (.0030, -.0085), (-.0065, -.0085)):
                        q = c + u * x * big + w * z * big + n * high
                        v.append((q.x * side, q.y, q.z))
                mid, out = Vector((c.x * side, c.y, c.z)), Vector((n.x * side, n.y, n.z))
                for q in [tuple(range(k, k + 6))] + [(k + i, k + 6 + i, k + 6 + (i + 1) % 6, k + (i + 1) % 6) for i in range(6)]:
                    a, b, d = (Vector(v[i]) for i in q[:3])
                    to = out if len(q) == 6 else (a + d) / 2 - mid
                    f.append(q if (b - a).cross(d - b).dot(to) > 0 else q[::-1])
    ob = made_of("rings", v, f)
    ob.data.shade_flat()
    return ob


def paint_rings(p, n, k):
    d = np.linalg.norm(both(p)[:, None, :] - np.array(HOLES)[None], axis=-1).min(1)
    return over(start(p, rgb("CFCFD6"), .26)[:2] + (np.full(len(p), .85),), k["main"] * .22, d < .0044, .8, 0)


def bow(p):
    return s.blend(.004, *[s.rope(p, [(v, .0046) for v in q]) for q in BOW], s.ball(p, _top, .0085))


def boot_light(p):
    """The light mesh: laces are only in the texture, the rings are a part of their own, the bow is there."""
    d = boot_parts(p)
    return np.minimum(s.blend(.004, d["upper"], d["shell"], d["sole"], d["felt"]), bow(p))


def boot(p):
    d = boot_parts(p)
    return np.minimum(s.blend(.004, d["upper"], d["tongue"], d["shell"], d["sole"], d["felt"]), d["lace"])


def paint_boot(p, n, k):
    q = both(p)
    d = boot_parts(q)
    x, y, z = q.T
    names = list(d)
    which = np.argmin(np.stack([d[i] - .0010 * (i == "lace") for i in names]), 0)
    looks = {"upper": (k["main"] * .93, .55, 0), "tongue": (k["main"] * .72, .7, 0), "shell": (k["dark"] * 1.2, .50, 0), "cap": (k["dark"] * 1.45, .55, 0), "sole": (k["dark"] * .85, .6, 0), "felt": (k["felt"], SHELL, 0),
             "lace": (rgb("1C1C20"), .85, 0)}
    o = start(p, k["dark"])
    for i, name in enumerate(names):
        c, r, m = looks[name]
        o = over(o, c, which == i, r, m)
    return over(o, k["white"] * .80, (np.abs(z - .047) < .0044) & (which == names.index("sole")), .5)


# ---- The head ------------------------------------------------------------------------------------------------------------------------------
EYE, BALL = np.array((.0575, -.0770, 1.541)), .0450
LIP = 1.4465                                                        # where the lips meet, at the middle; it rises to the corners


# What a kid's face changes: the open eye (upper and lower bow, how much each edge slants), how far the corners of the mouth rise, the nose's size, brows (height over the eye, slant, half
# as thick), the iris (dark ring, colour, lower half) and its size, lashes (half as wide, and a flick at the outer corner), warm cheeks, the hairline's height, sideburns; how young() moves the points,
# where the tip of the nose goes (forward, up), how thick its bridge is, the cheeks, how much the chin narrows,
# how thin the brows end, teeth for a mouth open at rest (middle, half height, how far forward, curve), and rest: the face it has when no clip moves it, as turns and moves of the face bones (clips.py).
ALEX_FACE = dict(eye=(.0185, .0170, .13, .05), smile=4.2, nose=1.0, brow=(1.5745, .0290, .0078), iris=("2E190E", "80502C", "A9713F"), size=1.0, lash=.0024, flick=0, blush=1.0, hairline=1.648, burns=True,
                 bigger=.13, brows=(.0015, .0085), narrow=.15, thin=.10, chin=.16, jaw=0, up=.0125, tip=(0, 0), bridge=1.0, cheek=.044, taper=0, tail=.62, teeth=None, rest={})
F = dict(ALEX_FACE)                                                 # the face being built


def lip_line(a):
    return LIP + F["smile"] * np.minimum(a, .05) ** 2


def opening(q):
    """Below 0 where the eye is open: an almond, lower at the nose: a determined look."""
    dx, dz = q[..., 0] - EYE[0], q[..., 2] - EYE[2]
    bow = np.clip(1 - (dx / .0350) ** 2, -1, 1)
    up, low, slant, slant_low = F["eye"]
    return np.maximum(dz - up * bow - slant * dx - .0005, -low * bow - dz + slant_low * dx)


def head(p):
    q = both(p)
    skull = s.ball(p, (0, .012, 1.582), (.126, .143, .124))
    face = s.blend(.03, s.ball(p, (0, -.020, 1.500), (.1170, .1130, .1150)), s.ball(q, (.064, -.072, 1.470), F["cheek"]), s.ball(p, (0, -.094, 1.412), (.036, .024, .021)))
    out = s.blend(.06, skull, face)
    out = s.blend(.022, out, s.rope(q, [((.026, -.120, 1.574), .010), ((.076, -.098, 1.583), .011)]))
    out = s.carve(.022, out, s.ball(q, (.056, -.140, 1.538), (.034, .020, .021)))
    lids = np.maximum(s.ball(q, EYE, BALL + .0036), -opening(q))
    out = s.blend(.009, out, lids)
    k, (ny, nz), br = F["nose"], F["tip"], F["bridge"]
    out = s.blend(.022, out, s.rope(p, [((0, -.122, 1.546), .009 * k * br), ((0, -.136 + .02 * (1 - k), 1.508 + nz), .013 * k * br)]), s.ball(p, (0, -.1400 + .02 * (1 - k) - ny, 1.4920 + nz), (.0205 * k, .0190 * k, .0175 * k)))
    out = s.blend(.010, out, s.ball(q, (.0195 * k, -.1275, 1.4865 + .8 * nz), (.0135 * k, .0145 * k, .0118 * k)))
    out = s.carve(.005, out, s.ball(q, (.0095 * k, -.1385 + .02 * (1 - k) - .6 * ny, 1.4920 - .0155 * k + nz), (.0055 * k, .0065 * k, .0040 * k)))
    up = s.rope(q, [((0, -.1290, 1.4522), .0060), ((.011, -.1284, 1.4540), .0062), ((.026, -.1225, 1.4545), .0048), ((.037, -.1140, 1.4545), .0028)])
    low = s.rope(q, [((0, -.1285, 1.4400), .0072), ((.015, -.1262, 1.4412), .0066), ((.029, -.1200, 1.4460), .0042), ((.037, -.1140, 1.4515), .0026)])
    out = s.blend(.011, out, up, low)
    gap = np.abs(q[..., 2] - lip_line(q[..., 0]))
    out = out + .0024 * near(gap, .0016) * inside(q[..., 0] - .038, .002) * inside(p[..., 1] + .09, .004)
    ear = s.carve(.012, s.ball(s.turn(q, (.128, .010, 1.522), 20, 2), (.129, .012, 1.522), (.014, .030, .040)), s.ball(q, (.143, .002, 1.525), (.011, .017, .026)))
    ear = s.blend(.006, ear, s.ball(q, (.133, .012, 1.520), (.006, .010, .014)))
    eye = np.maximum(np.maximum(opening(q), np.linalg.norm(q - EYE, axis=-1) - BALL - .016), p[..., 1] + .088)
    out = s.carve(.0025, out, eye)                                  # open to the eyeball all the way to the corners
    return s.blend(.012, out, ear, s.rope(p, [((0, .015, 1.33), .057), ((0, .012, 1.45), .060)]))


def eyes(p):
    return np.maximum(s.ball(both(p), EYE, BALL), p[..., 1] + .088)         # only the front


def paint_head(p, n, k):
    x, y, z = p.T
    a, q, front = np.abs(x), both(p), y < 0
    o = start(p, k["skin"], .56)
    warm = np.exp(-((a - .066) ** 2 + (z - 1.480) ** 2) / .0009) * front + .8 * np.exp(-(a ** 2 + (z - 1.490) ** 2) / .0003) * front + .7 * near(a - .138, .016)
    c = o[0] * (1 + warm[:, None] * np.array((.07, -.05, -.05)) * F["blush"])
    c = c * (1 - .10 * near(z - 1.395, .012) * front)[:, None]
    c = c * (1 - .16 * np.exp(-((a - EYE[0]) ** 2 / .0016 + (z - EYE[2] - .020) ** 2 / .00012)) * front)[:, None]
    o = (c, o[1], o[2])
    tall = np.where(z > lip_line(a),   .0105 - .0032 * near(a, .004), .0125) * np.sqrt(np.clip(1 - (a / .0395) ** 2, 0, 1))
    o = over(o, k["lips"], (np.abs(z - lip_line(a)) < tall) & (y < -.09), .42)
    o = over(o, k["lips"] * .45, (np.abs(z - lip_line(a)) < .0009) & (a < .042) & (y < -.09))
    t = np.clip((a - .022) / .070, 0, 1)                            # brows: thick, low at the nose
    brow = F["brow"][0] + F["brow"][1] * t ** .8 - .0150 * t ** 3
    o = over(o, k["hair"] * .62, (np.abs(z - brow) < F["brow"][2] * (1 - F["tail"] * t ** 2)) & (a > .022) & (a < .092) & (y < -.05), .85)
    hairline = F["hairline"] - .30 * np.clip(y + .085, 0, .035) - .95 * np.clip(y - .03, 0, .15)
    o = over(o, k["hair"] * .60 + k["skin"] * .14, z > hairline, .9)
    burn = F["burns"] * inside(.100 - a, .004) * inside(np.abs(y + .022 - .4 * (z - 1.56)) - .020, .005) * np.clip((z - 1.512) / .06, 0, 1) ** .7 * .85      # cut short before the ears
    o = (o[0] * (1 - burn[:, None]) + k["hair"] * .62 * burn[:, None], o[1], o[2])
    lash = np.abs(opening(q)) < F["lash"] + F["flick"] * np.clip((a - EYE[0]) / .03, 0, 1)
    return over(o, k["hair"] * .40, lash & (z > EYE[2] + .002) & (np.linalg.norm(q - EYE, axis=-1) < BALL + .0075) & (y < -.08))


def paint_eyes(p, n, k):
    a, z = np.abs(p[:, 0]), p[:, 2]
    d = np.hypot(a - EYE[0] + .0030, z - EYE[2] - .0005) / F["size"]
    o = start(p, np.array((.93, .92, .90)), .22)
    c = o[0] * (1 - .30 * np.clip((z - EYE[2] - .004) / .012, 0, 1))[:, None]
    o = (c, o[1], o[2])
    o = over(o, rgb(F["iris"][0]), d < .0192)
    o = over(o, rgb(F["iris"][1]), d < .0168)
    o = over(o, rgb(F["iris"][2]), (d < .0150) & (z < EYE[2] - .003))
    o = over(o, rgb("0C0808"), d < .0085)
    return over(o, np.array((1.0, 1.0, 1.0)), np.hypot(p[:, 0] - np.sign(p[:, 0]) * EYE[0] - .0055, z - EYE[2] - .0065) < .0036)


def mouth(p):
    return s.ball(p, (0, -.076, 1.4460), (.0520, .0450, .0310))


def teeth(p):
    q = both(p)
    arc = lambda z, r, deep: np.maximum(np.abs(np.hypot(q[..., 0] / 1.02, (p[..., 1] + .078)) - deep) - .0035, np.abs(p[..., 2] - z) - r)
    up, low = arc(1.4500, .0095, .0390), arc(1.4320, .0050, .0365)
    return np.where(p[..., 1] > -.080, 9, np.minimum(up, low))


def teeth_open():
    """The upper row for a mouth that is open at rest: one clean band, seen from the front and from below."""
    z, r, deep, curve = F["teeth"]
    v, f, n = [], [], 14
    for i in range(n + 1):
        a = math.radians(-68 + 136 * i / n)
        x, y, up = math.sin(a), math.cos(a), curve * (1.2 * deep * math.sin(a)) ** 2
        v += [(1.2 * deep * x, -.078 - deep * y, z + up + r), (1.2 * deep * x, -.078 - deep * y, z + up - r), (1.2 * (deep - .007) * x, -.078 - (deep - .007) * y, z + up - r)]
    for i in range(n):
        a = 3 * i
        f += [(a, a + 1, a + 4, a + 3), (a + 1, a + 2, a + 5, a + 4)]
    ob = made_of("teeth", v, f)
    if ob.data.polygons[n].normal.y > 0:
        ob.data.flip_normals()
    return ob


def tongue(p):
    return s.ball(p, (0, -.088, 1.4285), (.024, .026, .0085))


def paint_teeth(p, n, k):
    a = np.abs(p[:, 0])
    gap = np.abs(sin(np.arctan2(a, -(p[:, 1] + .078)) * 9)) < .06
    return over(start(p, np.array((.97, .96, .92)), .25), np.array((.72, .68, .62)), gap)


# ---- Hair and hat --------------------------------------------------------------------------------------------------------------------------
def scalp(n, low, high=1.0):
    """Points spread over the skull, from height `low` (a function of the way round) up."""
    return [(np.array(v), .80 + .42 * ((i * 7919) % 100) / 100) for i, v in enumerate(bake.ways(n)) if low(v) < v[2] <= high]


def curls(p, points, r, wind):
    """Balls of hair, each wound up in a spiral about the way it grows."""
    shape = p.shape[:-1]
    p = p.reshape(-1, 3)
    best, second = np.full(len(p), 9.0), np.full(len(p), 9.0)
    index = np.zeros(len(p), int)
    for i, (at, k, _) in enumerate(points):
        d = np.sqrt(((p - at) ** 2).sum(-1)) - r * k
        first = d < best
        second = np.where(first, best, np.minimum(second, d))
        index = np.where(first, i, index)
        best = np.where(first, d, best)
    at, way = np.array([q[0] for q in points])[index], np.array([q[2] for q in points])[index]
    other = np.cross(way, (.3, .5, .81))
    other /= np.linalg.norm(other, axis=-1, keepdims=True)
    third, v = np.cross(way, other), p - at
    a, b = (v * other).sum(-1), (v * third).sum(-1)
    coil = cos(np.hypot(a, b) * 6.283 / wind + np.arctan2(b, a) + index * 1.7)
    return (best - .0021 * coil).reshape(shape)


def tufts(centre, size, lift, points):
    return [(np.array(centre) + v * (np.array(size) + np.array(lift) * max(0, v[2])), k, v) for v, k in points]


def in_hat(p):
    return s.turn(p - (0, .012, .024), (0, .02, 1.62), TILT)         # pushed back: the curls show on the forehead


TILT = -15
BARE = tufts((0, .014, 1.590), (.123, .139, .122), (.022, .014, .042), scalp(330, lambda v: .24 + .28 * max(0, -v[1]) - .80 * max(0, v[1]) - .42 * v[0] ** 2 * (v[1] > -.35)))
UNDER = tufts((0, .012, 1.582), (.123, .143, .124), (0, 0, 0), scalp(300, lambda v: .30 + .10 * max(0, -v[1]) - .95 * max(0, v[1]) - .22 * abs(v[0]), .62))
UNDER = [q for q in UNDER if in_hat(q[0])[2] < 1.612]


def hair(p):
    """The whole head of curls: high on top, short above the ears."""
    cap = s.ball(p, (0, .018, 1.606), (.120, .137, .126)) + 9 * (p[..., 2] < 1.62 - .6 * np.clip(p[..., 1] + .02, 0, .2))
    return s.blend(.003, cap, curls(p, BARE, .0225, .0068))


def hair_hat(p):
    """What shows under the hat: the curls on the forehead and round the back."""
    return curls(p, UNDER, .0195, .0062)


def paint_hair(p, n, k):
    c, r, m = start(p, k["hair"], .72)
    lift = .82 + .30 * np.clip(n[:, 2], -.5, 1) + .10 * s.noise(p, .02)
    return c * lift[:, None], r, m


def hat(p):
    q = in_hat(p)
    x, y, z = q[..., 0], q[..., 1] - .02, q[..., 2]
    ang = np.arctan2(x, y)
    dome = np.maximum(s.ball(q, (0, .020, 1.618), (.150, .166, .160)), 1.590 - z)
    dome = dome + .0016 * cos(ang * 118) * cos(z * 440 + 1.6 * np.abs(((ang * 59 / np.pi) % 1) - .5)) * inside(z - 1.768, .004)
    dome = dome + .0024 * (near(z - 1.668, .003) + near(z - 1.732, .003))
    brim = s.stack(q, [(1.572, .150, .165, .165, .02), (1.584, .161, .176, .176, .02), (1.612, .1665, .182, .182, .02), (1.640, .1655, .181, .181, .02), (1.655, .152, .167, .167, .02)], 2)
    brim = brim + .0036 * np.abs(sin(ang * 48)) ** .7
    pom = s.ball(q, (0, .020, 1.812), .052) + .0045 * s.noise(q, .011) + .0030 * s.noise(q, .0055)
    hollow = s.ball(q, (0, .020, 1.580), (.137, .153, .170))
    return np.maximum(np.minimum(s.blend(.006, dome, brim), pom), np.where(z < 1.76, -hollow, -9))


def paint_hat(p, n, k):
    q = in_hat(p)
    ang, z = np.arctan2(q[:, 0], q[:, 1] - .02), q[:, 2]
    o = start(p, k["second"], SHELL)
    band = (z > 1.668) & (z < 1.732)
    o = over(o, k["band"], band)
    zig = np.abs(((ang * 8 / math.pi) % 1) - .5) * 2                # 0..1..0 round the head
    for at, up in ((1.683, 1), (1.717, -1)):
        o = over(o, k["zig"], band & (np.abs(z - at - up * .018 * zig) < .0030))
    return o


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
    thumb = v.y < -.054 or (a > .70 and v.y < -.040 and v.z < 1.236 and a < .785)
    if thumb and a > .69:
        return {side + n: w for n, w in chain(a, ("Hand", "HandThumb1", "HandThumb2"), (.705, .738), (.018, .012)).items()}
    return {side + n: w for n, w in chain(a, ("ForeArm", "Hand", "HandIndex1", "HandIndex2"), (.668, .757, .800), (.012, .012, .010)).items()}


def move_boot(v):
    side = "Left" if v.x > 0 else "Right"
    foot = {side + n: w for n, w in chain(-v.y, ("Foot", "ToeBase"), (.115,), (.03,)).items()}
    up = step(.10, .165, v.z)
    return mix((foot, 1 - up), ({side + "Leg": 1.0}, up))


def move_gaiter(v):
    t = step(1.28, 1.38, v.z)
    return {"Spine2": 1 - t, "Neck": t}


def blob(v, at, size):
    return math.exp(-sum(((q - c) / r) ** 2 for q, c, r in zip((abs(v.x), v.y, v.z), at, size)))


def move_head(v, below=None):
    """The face: below says on which side of the parted lips a point is; the rest follows from its place."""
    a, side = abs(v.x), "Left" if v.x > 0 else "Right"
    top = step(1.355, 1.40, v.z)
    w = {"Neck": 1 - top}
    if v.y > -.03 or v.z < 1.37:
        return w | {"Head": top}
    line = lip_line(a)
    t = step(line + .012 + .02 * step(.03, .06, a), line - .012 - .02 * step(.03, .06, a), v.z)
    if a < .038 and v.y < -.095:
        t = (1.0 if below else 0.0) if below is not None and abs(v.z - line) < .012 else float(v.z < line)
    face = {"Jaw": t * step(.100, .060, a) * step(-.03, -.075, v.y) * step(1.372, 1.392, v.z)}
    if v.z >= line - 1e-4 and below is not True:
        face["LipUp"] = blob(v, (0, -.125, line + .004), (.026, .05, .011)) * .9
    face[side + "Mouth"] = blob(v, (.040, -.112, line + .001), (.019, .04, .017)) * .85
    face[side + "Brow"] = blob(v, (.057, -.105, 1.586), (.034, .05, .0145))
    d = (Vector((a, v.y, v.z)) - Vector(EYE)).length
    if d < BALL + .012 and v.y < EYE[1]:
        close = step(BALL + .010, BALL + .0045, d)
        edge = float(opening(np.array([[a, v.y, v.z]]))[0])
        if v.z > EYE[2] + .003:
            face[side + "LidUp"] = close * step(.020, .003, edge)
            face[side + "Brow"] *= 1 - face[side + "LidUp"]
        elif v.z < EYE[2] - .003:
            face[side + "LidLow"] = close * step(.016, .003, edge)
    total = sum(face.values())
    if total > 1:
        face = {n: x / total for n, x in face.items()}
        total = 1.0
    return w | {n: x * top for n, x in face.items()} | {"Head": top * (1 - total)}


def keep_head(p):
    """Finest where the face moves, coarse where the hat, the hair or the collar hides it."""
    q = both(p)
    z, y = p[:, 2], p[:, 1]
    lips = np.exp(-(((q[:, 0]) / .05) ** 2 + ((z - LIP) / .017) ** 2)) * (y < -.09)
    lids = near(np.linalg.norm(q - EYE, axis=-1) - BALL, .010) * (y < -.085)
    nose = np.exp(-((q[:, 0] / .026) ** 2 + ((z - 1.488) / .02) ** 2)) * (y < -.10)
    hidden = (z > 1.675 - .6 * np.clip(y + .02, 0, .2)) | (z < 1.375)
    return np.where(hidden, 0, np.clip(np.maximum(np.maximum(lips * .97, lids * .95), np.maximum(nose * .80, .20 + .06 * (y < .02))), 0, .97))


def keep_boot(p):
    return np.clip(.10 + .12 * near(p[:, 2] - .285, .03) + .25 * inside(bow(p) - .004) + .10 * (np.abs(p[:, 2] - .035) < .02) - .10 * (p[:, 2] < .003), 0, 1)


# name: (shape, low, high, grid, triangles, mirrored, finer where, colours, bones, share of the texture)
PARTS = {
    "suit": (suit, (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3750, False, None, paint_suit, move_suit, 1.0),
    "hood": (hood, (-.19, -.18, 1.10), (.19, .27, 1.46), .0055, 470, False, None, paint_hood, lambda v: {"Spine2": 1.0}, .8),
    "gaiter": (gaiter, (-.1, -.1, 1.22), (.1, .1, 1.42), .006, 150, False, None, paint_gaiter, move_gaiter, .8),
    "glove": (glove, (.55, -.12, 1.17), (.88, .08, 1.33), .0034, 720, True, None, paint_glove, move_glove, 1.0),
    "boot": (boot, (.002, -.26, -.01), (.21, .14, .33), .0034, 960, True, keep_boot, paint_boot, move_boot, 1.15),
    "head": (head, (-.17, -.18, 1.30), (.17, .18, 1.73), .0030, 2150, False, keep_head, paint_head, move_head, 1.75),
    "eyes": (eyes, (-.12, -.14, 1.48), (.12, -.08, 1.60), .0045, 180, False, None, paint_eyes, lambda v: {"Head": 1.0}, 2.6),
}
MOUTH = {
    "mouth": (mouth, (-.06, -.13, 1.41), (.06, -.02, 1.485), .004, 100, lambda p, n, k: start(p, rgb("4A1518"), .5), lambda v: {"Jaw" if v.z < 1.444 else "Head": 1.0}, .7),
    "teeth": (teeth, (-.05, -.13, 1.42), (.05, -.07, 1.475), .0022, 150, paint_teeth, lambda v: {"Jaw" if v.z < 1.4388 and not F["teeth"] else "Head": 1.0}, 1.2),
    "tongue": (tongue, (-.04, -.13, 1.41), (.04, -.05, 1.45), .004, 50, lambda p, n, k: start(p, rgb("C4545C"), .35), lambda v: {"Jaw": 1.0}, .8),
}
ON_HEAD = {
    "hair": (hair, (-.20, -.21, 1.44), (.20, .23, 1.84), .0055, 2300, paint_hair, 1024),
    "hair_hat": (hair_hat, (-.18, -.19, 1.44), (.18, .20, 1.74), .0055, 580, paint_hair, 1024),
    "hat": (hat, (-.21, -.22, 1.52), (.21, .27, 1.96), .0055, 900, paint_hat, 1024),
}


def part_lips(ob):
    """Cuts the skin where the lips meet, so that the mouth can open. Tells which points are under the cut."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for v in bm.verts:                                              # the line of the lips is made flat for the cut
        v.co.z -= lip_line(abs(v.co.x)) - LIP
    for x, n in ((-.038, Vector((1, 0, 0))), (0, Vector((1, 0, 0))), (.038, Vector((1, 0, 0))), (0, Vector((0, 0, 1)))):
        faces = [f for f in bm.faces if abs(f.calc_center_median().x) < .046 and f.calc_center_median().y < -.095 and abs(f.calc_center_median().z - LIP) < .03]
        around = faces + list({e for f in faces for e in f.edges}) + list({v for f in faces for v in f.verts})
        bmesh.ops.bisect_plane(bm, geom=around, plane_co=(x, 0, LIP), plane_no=n, dist=1e-5)
    for v in bm.verts:
        v.co.z += lip_line(abs(v.co.x)) - LIP
    on = lambda v: abs(v.co.z - lip_line(abs(v.co.x))) < 2e-4 and v.co.y < -.095
    cut = [e for e in bm.edges if on(e.verts[0]) and on(e.verts[1]) and max(abs(v.co.x) for v in e.verts) < .0385]
    print(f"lips: {len(cut)} edges parted")
    bmesh.ops.split_edges(bm, edges=cut)
    bm.verts.index_update()
    below = {}
    for v in bm.verts:
        if on(v) and v.link_faces:
            below[v.index] = bool(sum(f.calc_center_median().z - lip_line(abs(f.calc_center_median().x)) for f in v.link_faces) < 0)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.shade_smooth()
    return below


RIM = 18


def rim(m, grow=0.0):
    """Points round a lens: a broad frame, wider at the top, the outer top corner drawn up a little."""
    out = []
    for i in range(RIM):
        t = 2 * math.pi * (i + .5) / RIM
        c, d = (math.copysign(abs(q) ** .62, q) for q in (math.cos(t), math.sin(t)))
        x = c * (.0460 + grow) * (1 + .09 * d)
        z = d * (.0355 + grow) + .0035 * max(c, 0) * max(d, 0)
        out.append((m * (.0590 + x), z))
    return out


def glass_y(x):
    return -.153 + 1.55 * x * x


def lenses():
    """The glass: two sheets, a little curved, inside the rims."""
    v, f = [], []
    for m in (1, -1):
        k, ring = len(v), rim(m)
        v += [(m * .059, glass_y(.059) - .002, 1.5335)] + [(x, glass_y(x), 1.5335 + z) for x, z in ring]
        for i in range(RIM):
            q = (k, k + 1 + i, k + 1 + (i + 1) % RIM)
            f.append(q if m > 0 else q[::-1])
    ob = made_of("lenses", v, f)
    ob.data.uv_layers.new()
    return ob


def made_of(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.shade_smooth()
    return ob


def glasses():
    """The frame: two rims (thicker on top), the bridge and the arms to the ears."""
    v, f = [], []

    def sweep(rows, closed):                                        # rows of four corners
        k, n = len(v), len(rows)
        for q in rows:
            v.extend(q)
        for i in range(n if closed else n - 1):
            for j in range(4):
                f.append((k + 4 * i + j, k + 4 * ((i + 1) % n) + j, k + 4 * ((i + 1) % n) + (j + 1) % 4, k + 4 * i + (j + 1) % 4))
        if not closed:
            f.extend([(k, k + 1, k + 2, k + 3), (k + 4 * n - 1, k + 4 * n - 2, k + 4 * n - 3, k + 4 * n - 4)])

    for m in (1, -1):
        rows = []
        for (x, z), (u, w) in zip(rim(m, -.0008), rim(m, .0072)):
            top = .0018 * max(0, w / .044)
            rows.append([(x, glass_y(x) - .0045, 1.5335 + z), (u, glass_y(u) - .0045, 1.5335 + w + top), (u, glass_y(u) + .0040, 1.5335 + w + top), (x, glass_y(x) + .0040, 1.5335 + z)])
        sweep(rows, True)
        rows = []
        for (x, y, z), h in (((.109, -.1375, 1.556), .0070), ((.1235, -.118, 1.556), .0062), ((.131, -.060, 1.552), .0045), ((.1365, .004, 1.546), .0042), ((.137, .030, 1.528), .0040)):
            rows.append([(m * (x - .0022), y, z - h), (m * (x + .0022), y, z - h), (m * (x + .0022), y, z + h), (m * (x - .0022), y, z + h)])
        sweep(rows, False)
    sweep([[(x, glass_y(x) - .0045, z - .0045), (x, glass_y(x) - .0045, z + .0045), (x, glass_y(x) + .0040, z + .0045), (x, glass_y(x) + .0040, z - .0045)]
           for x, z in ((-.0095, 1.5480), (-.004, 1.5510), (.004, 1.5510), (.0095, 1.5480))], False)
    ob = made_of("glasses", v, f)
    s.alone(ob)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    return ob


def only_triangles(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def count(ob):
    return sum(len(q.vertices) - 2 for q in ob.data.polygons)


def export(path, objects, **more):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=True,
                              **({"export_animations": False} | more))
    print("wrote", path)


# ---- A younger face ---------------------------------------------------------------------------------------------------------------------------
FACE = "young"                                                      # "first": the face as the human first saw it (step 3, part A); build again and it is back


def young(v):
    """Moves a point of the head (still at its first size): larger eyes, softer brows, a smaller mouth, a shorter and rounder chin. Lips, teeth, lids and eyeballs are moved
    by the same rule, so they still fit."""
    x, y, z = v
    a, m = abs(x), math.copysign(1, x)
    front, near_front = 1 - step(-.05, .05, y), 1 - step(-.10, .11, y)
    k = front * step(1.556, 1.574, z) * (1 - step(1.590, 1.640, z))
    z += k * (F["brows"][0] + F["brows"][1] * (1 - step(.020, .085, a)))             # the brows: the inner ends go up most
    e = Vector((a, y, z)) - Vector(EYE)
    k = (1 - step(BALL + .004, BALL + .040, e.length)) * (1 - step(.022, .042, e.z))
    a, y, z = a + F["bigger"] * k * e.x * min(1, a / .028), y + .05 * k * e.y, z + F["bigger"] * k * e.z
    r = math.hypot(a / .044, (z - LIP) / .020)                      # the mouth: narrower, the lips a little thinner
    k = front * (1 - step(1, 2.3, r))
    a, z, y = a * (1 - F["narrow"] * k), LIP + (z - LIP) * (1 - F["thin"] * k), y + .0020 * k
    k = near_front * (1 - step(1.405, 1.487, z)) * step(1.320, 1.385, z)       # what is under the nose moves up, the chin most
    a *= 1 + F["chin"] * k * (1 - step(1.415, 1.440, z))
    a *= 1 + F["jaw"] * step(.03, .09, a) * step(1.380, 1.430, z) * (1 - step(1.470, 1.540, z))
    a *= 1 - F["taper"] * near_front * step(1.480, 1.405, z) * step(1.340, 1.385, z)
    return Vector((m * a, y + .006 * k, z + F["up"] * k))


def settle(ob, arm):
    """Gives the face its resting look: the points go where the face bones would take them, the bones stay."""
    go = {}
    for n, (turn, move) in F["rest"].items():
        rest = arm.data.bones[n].matrix_local
        x, y, z = (Matrix.Rotation(math.radians(d), 4, c) for d, c in zip(turn, "XYZ"))
        go[n] = rest @ Matrix.Translation(move) @ z @ y @ x @ rest.inverted()
    names = {g.index: g.name for g in ob.vertex_groups}
    for v in ob.data.vertices:
        off = Vector()
        for g in v.groups:
            if names[g.group] in go:
                off += g.weight * (go[names[g.group]] @ v.co - v.co)
        v.co += off


def build(name, looks, parts=PARTS, on_head=ON_HEAD, head_looks={}, frame=glasses, glass=lenses, face=ALEX_FACE, light={"boot": boot_light}, extra=()):
    """Makes a kid: Assets/Models/Riders/<name>.glb and what hangs on the head, <name>_<part>.glb, with their textures. looks: {file: (colours, how often halved)}; head_looks:
    more of them for a part on the head; frame, glass: the glasses, or None; light: another shape for the light mesh; extra: (function making a part, colours, bones, share)."""
    if ONLY:                                                        # only the head, to look at while working
        parts, on_head = {n: q for n, q in parts.items() if n in ("head", "eyes", "collar", "gaiter")}, {n: q for n, q in on_head.items() if n in ONLY}
    F.clear()
    F.update(face)
    colours_of = next(iter(looks.values()))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(ART, exist_ok=True)
    made, shapes, paints, share, bones, below = [], {}, {}, {}, {}, {}
    for n, (f, low, high, grid, triangles, mirror, keep, colours, move, part) in parts.items():
        ob = s.mesh(n, light.get(n, f), low, high, grid, triangles, mirror, even=n != "suit", keep=keep)
        if name != "alex" and n in ("head", "suit"):
            s.unfold(ob, f)
        made.append(ob)
        shapes[n], paints[n], share[n], bones[n] = f, colours, part, move
    below = part_lips(bpy.data.objects["head"])
    for n, (f, low, high, grid, triangles, colours, move, part) in MOUTH.items():
        ob = teeth_open() if n == "teeth" and F["teeth"] else s.mesh(n, f, low, high, grid, triangles)
        if n == "mouth":
            ob.data.flip_normals()                                  # a cave: seen from within
        made.append(ob)
        paints[n], share[n], bones[n] = colours, part, move
    if frame:
        made.append(frame())
    made.append(rings())
    paints["rings"], share["rings"], bones["rings"] = paint_rings, 1.6, move_boot
    paints["glasses"], share["glasses"], bones["glasses"] = (lambda p, n, k: start(p, k["glasses"], .25)), .6, lambda v: {"Head": 1.0}
    for make, colours, move, part in extra:
        ob = make()
        made.append(ob)
        paints[ob.name], bones[ob.name], share[ob.name] = colours, move, part
    for ob in made:
        only_triangles(ob)
        print(f"{ob.name}: {count(ob)} triangles")
    margin, bleed = (.002, 0) if name == "alex" else (.004, 12)     # Alex stays as he was seen
    bake.lay_out(made, share, margin)
    bake.bake(made, shapes, paints, looks, ART, name, 1024 if QUICK else 2048, mirrored=("glove", "boot"), lit=tuple(MOUTH), bleed=bleed)
    larger = Matrix.Scale(BIG, 4)
    for n, (f, low, high, grid, triangles, colours, size) in on_head.items():
        ob = s.mesh(n, f, low, high, grid, triangles, even=n == "hat")
        bake.lay_out([ob], {n: 1.0}, margin)
        bake.bake([ob], {n: f}, {n: colours}, {f"{name}_{n}": (colours_of, 0)} | head_looks.get(n, {}), ART, f"{name}_{n}", size // (2 if QUICK and name != "alex" else 1), .5, bleed=bleed)
        ob.data.transform(larger @ Matrix.Translation(-HEAD))
        print(f"{n}: {count(ob)} triangles")
        export(f"{OUT}{name}_{n}.glb", [ob])
    if glass:
        ob = glass()
        ob.data.transform(larger @ Matrix.Translation(-HEAD))
        print(f"lenses: {count(ob)} triangles")
        export(f"{OUT}{name}_lenses.glb", [ob])

    arm = rig.armature("Rider")
    grow = Matrix.Translation(HEAD) @ larger @ Matrix.Translation(-HEAD)
    for ob in made:
        for v in ob.data.vertices:
            w = move_head(v.co, below.get(v.index)) if ob.name == "head" else bones[ob.name](v.co)
            w = sorted(((x, n) for n, x in w.items() if x > .004), reverse=True)[:4]
            for x, n in w:
                (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([v.index], x / sum(q for q, _ in w), "REPLACE")
        if ob.name in ("head", "eyes", "glasses", "earrings", *MOUTH):
            for v in ob.data.vertices:
                if FACE == "young" and ob.name not in ("glasses", "earrings"):
                    v.co = young(v.co)
                v.co = v.co.lerp(grow @ v.co, step(1.33, 1.40, v.co.z))
            if F["rest"] and ob.name in ("head", *MOUTH):
                settle(ob, arm)
    s.alone(made[0])
    for ob in made:
        ob.select_set(True)
    bpy.ops.object.join()
    body = bpy.context.view_layer.objects.active
    body.name = name.capitalize()
    body.parent = arm
    body.modifiers.new("Rider", "ARMATURE").object = arm
    print(f"body: {count(body)} triangles")
    export(f"{OUT}{name}.glb", [arm, body])


if __name__ == "__main__":
    build("alex", {"alex": (ALEX, 0), "stand_in": (STAND_IN, 1)}, head_looks={"hair": {"stand_in_hair": (STAND_IN, 1)}, "hat": {"alex_hat_pale": (PALE, 0), "alex_hat_glow": (GLOW, 1)}})
