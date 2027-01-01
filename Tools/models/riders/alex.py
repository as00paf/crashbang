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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake
import face as faces
import heads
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
    return (colour if np.ndim(colour) == 2 else np.tile(colour, (len(p), 1))), np.full(len(p), rough), np.zeros(len(p))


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


def glove(p, bare=False):
    """bare: a hand without its glove, in a knitted cuff; the same outline, so that one light mesh does for both."""
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    hand = s.box(p, (.722, 0, 1.248), (.050, .049, .026), .024)
    cuff = s.rope(p, [((.622, 0, 1.25), .066), ((.668, 0, 1.25), .060), ((.688, 0, 1.25), .042)])
    ang = np.arctan2(z - 1.25, y)
    cuff = cuff + .0020 * np.abs(sin(ang * 13)) * near(x - .690, .014) + seam(x - .645, ang * .06, .002)
    strap = np.abs(x - .668) - .010
    cuff = cuff - .0032 * inside(strap, .0012) * (not bare)
    out = s.blend(.03, hand, cuff)
    back = inside(1.252 - z, .004)
    if bare:                                                        # knuckles, and nails
        for fy, end, r in FINGERS:
            out = s.blend(.010, out, s.rope(p, [((.75, fy, 1.249), r), ((end, fy * 1.04, 1.247), r * .9)]))
            nail = np.maximum(np.abs(y - fy * 1.04) - r * .55, np.abs(x - end) - .0085)
            out = out + .0010 * near(nail, .0012) * back + .0008 * near(x - .800, .003) * back
        return s.blend(.016, out, s.rope(p, [((.69, -.032, 1.243), .021), ((.735, -.068, 1.232), .0185), ((.774, -.089, 1.224), .016)]))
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
BARE = tufts((0, .014, 1.592), (.126, .142, .126), (.034, .020, .074), scalp(330, lambda v: .24 + .28 * max(0, -v[1]) - .80 * max(0, v[1]) - .42 * v[0] ** 2 * (v[1] > -.35)))
UNDER = tufts((0, .012, 1.582), (.123, .143, .124), (0, 0, 0), scalp(300, lambda v: .30 + .10 * max(0, -v[1]) - .95 * max(0, v[1]) - .22 * abs(v[0]), .62))
UNDER = [q for q in UNDER if in_hat(q[0])[2] < 1.612]


def hair(p):
    """The whole head of curls: high on top, short above the ears."""
    cap = s.ball(p, (0, .018, 1.618), (.128, .143, .152)) + 9 * (p[..., 2] < 1.62 - .6 * np.clip(p[..., 1] + .02, 0, .2))
    return s.blend(.003, cap, curls(p, BARE, .0250, .0074))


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


def keep_boot(p):
    return np.clip(.10 + .12 * near(p[:, 2] - .285, .03) + .25 * inside(bow(p) - .004) + .10 * (np.abs(p[:, 2] - .035) < .02) - .10 * (p[:, 2] < .003), 0, 1)


# name: (shape, low, high, grid, triangles, mirrored, finer where, colours, bones, share of the texture)
PARTS = {
    "suit": (suit, (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3750, False, None, paint_suit, move_suit, 1.0),
    "hood": (hood, (-.19, -.18, 1.10), (.19, .27, 1.46), .0055, 470, False, None, paint_hood, lambda v: {"Spine2": 1.0}, .8),
    "gaiter": (gaiter, (-.1, -.1, 1.22), (.1, .1, 1.42), .006, 150, False, None, paint_gaiter, move_gaiter, .8),
    "glove": (glove, (.55, -.12, 1.17), (.88, .08, 1.33), .0034, 720, True, None, paint_glove, move_glove, 1.0),
    "boot": (boot, (.002, -.26, -.01), (.21, .14, .33), .0034, 960, True, keep_boot, paint_boot, move_boot, 1.15),
}
ON_HEAD = {
    "hair": (hair, (-.21, -.22, 1.44), (.21, .24, 1.90), .0055, 2300, paint_hair, 1024),
    "hair_hat": (hair_hat, (-.18, -.19, 1.44), (.18, .20, 1.74), .0055, 580, paint_hair, 1024),
    "hat": (hat, (-.21, -.22, 1.52), (.21, .27, 1.96), .0055, 900, paint_hat, 1024),
}


def made_of(name, v, f):
    me = bpy.data.meshes.new(name)
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.shade_smooth()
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


HEAD_SHARE = 1.9                                                    # the head's share of the texture


def build(name, looks, parts=PARTS, on_head=ON_HEAD, head_looks={}, worn=(), light={"boot": boot_light}, extra=()):
    """Makes a kid: Assets/Models/Riders/<name>.glb and what hangs on the head, <name>_<part>.glb, with their textures. The head is that of face.py with the same name. looks: {file: (colours, how
    often halved)}; head_looks: more of them for a part on the head; worn: "glasses": the frame is part of the body (the glass hangs on the head); light: another shape for the light mesh;
    extra: (function making a part of the finished head, colours, bones, share)."""
    if ONLY:                                                        # only the head, to look at while working
        parts, on_head = {n: q for n, q in parts.items() if n in ("collar", "gaiter")}, {n: q for n, q in on_head.items() if n in ONLY}
    colours_of = next(iter(looks.values()))[0]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(ART, exist_ok=True)
    made, shapes, paints, share, bones = [], {}, {}, {}, {}
    head = heads.make(faces.KIDS[name])
    for n, (f, low, high, grid, triangles, mirror, keep, colours, move, part) in parts.items():
        ob = s.mesh(n, light.get(n, f), low, high, grid, triangles, mirror, even=n != "suit", keep=keep)
        if n == "suit":
            s.unfold(ob, f)
        made.append(ob)
        shapes[n], paints[n], share[n], bones[n] = f, colours, part, move
    glasses = heads.glasses(head) if faces.KIDS[name].get("glasses") else ()
    if "glasses" in worn:
        made.append(glasses[0])
    made.append(rings())
    paints["rings"], share["rings"], bones["rings"] = paint_rings, 1.6, move_boot
    paints["glasses"], share["glasses"], bones["glasses"] = (lambda p, n, k: start(p, k["glasses"], .25)), 1.0, lambda v: {"Head": 1.0}
    for make, colours, move, part in extra:
        ob = make(head)
        made.append(ob)
        paints[ob.name], bones[ob.name], share[ob.name] = colours, move, part
    for ob in made:
        only_triangles(ob)
        print(f"{ob.name}: {count(ob)} triangles")
    size, margin, bleed = 1024 if QUICK else 2048, .005, 12
    bake.lay_out([*made, *head["made"]], share | {n: q * HEAD_SHARE for n, q in heads.SHARE.items()}, margin, {"head": head["sizes"]})
    bake.bake(made, shapes, paints, looks, ART, name, size, mirrored=("glove", "boot"), bleed=bleed, head=(head, {f: faces.LOOKS[f] for f in looks}))
    hang = lambda ob: ob.data.transform(Matrix.Translation(-rig.SINK) @ Matrix.Scale(BIG, 4) @ Matrix.Translation(-HEAD))        # a part's own zero is the head bone's
    for n, (f, low, high, grid, triangles, colours, size) in on_head.items():
        ob = s.mesh(n, f, low, high, grid, triangles, even=n == "hat")
        bake.lay_out([ob], {n: 1.0}, margin)
        bake.bake([ob], {n: f}, {n: colours}, {f"{name}_{n}": (colours_of, 0)} | head_looks.get(n, {}), ART, f"{name}_{n}", size // (2 if QUICK else 1), .5, bleed=bleed)
        hang(ob)
        print(f"{n}: {count(ob)} triangles")
        export(f"{OUT}{name}_{n}.glb", [ob])
    for ob in glasses:
        if ob not in made:
            hang(ob)
            export(f"{OUT}{name}_{ob.name}.glb", [ob])

    arm = rig.armature("Rider")
    grown = [v for ob in made if ob.name in ("glasses", "earrings") for v in ob.data.vertices]
    for ob in made:
        give(ob, [bones[ob.name](v.co) for v in ob.data.vertices])
    for ob, w in heads.finish(head):
        rows = np.stack(list(w.values()), 1)
        give(ob, [dict(zip(w, q)) for q in rows.tolist()])
        grown += list(ob.data.vertices)
        made.append(ob)
    for v in grown:
        v.co = HEAD - rig.SINK + (v.co - HEAD) * BIG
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


def give(ob, weights):
    """Each point's bones, four at most."""
    for i, w in enumerate(weights):
        w = sorted(((x, n) for n, x in w.items() if x > .004), reverse=True)[:4]
        for x, n in w:
            (ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)).add([i], x / sum(q for q, _ in w), "REPLACE")


if __name__ == "__main__":
    build("alex", {"alex": (ALEX, 0), "stand_in": (STAND_IN, 1)}, head_looks={"hair": {"stand_in_hair": (STAND_IN, 1)}, "hat": {"alex_hat_pale": (PALE, 0), "alex_hat_glow": (GLOW, 1)}}, worn=("glasses",))
