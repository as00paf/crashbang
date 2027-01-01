"""Ben (CB-41), the Artist: a tie-dyed suit with a hood, a tie-dyed hat under big headphones, long brown hair to one side, bare hands. Alex's skeleton and boots; his hands have the outline of Alex's gloves.
  bash Tools/models/build.sh rider ben"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from wear import inside, near, over, rgb, start

TEAL, PINK, ORANGE, YELLOW, VIOLET = rgb("2FA8BC"), rgb("E0508E"), rgb("F2853A"), rgb("F4C23C"), rgb("7A55B8")
DYES, WARM = (TEAL, VIOLET, ORANGE, YELLOW, TEAL * .9, PINK), (ORANGE, YELLOW, TEAL, PINK, VIOLET)
LOOK = al.ALEX | dict(main=TEAL, second=VIOLET, third=ORANGE, dark=rgb("3A3840"), skin=rgb("FFC09C"), hair=rgb("7A482C"), neck=rgb("56627E"), dyes=DYES, hat=WARM, shell=rgb("45454D"), ring=rgb("E0A83C"))
LOOK["boot"] = LOOK | dict(main=rgb("D88A4A"), dark=rgb("E2DCCB"), white=rgb("C8503C"), felt=rgb("F4F0E4"))
PALE = LOOK | dict(hat=(rgb("FFFFFF"), rgb("C4C4C4"), rgb("EDEDED"), rgb("9E9E9E"), rgb("DADADA")))
GLOW = LOOK | dict(hat=(rgb("000000"), rgb("101010"), rgb("000000"), rgb("404040"), rgb("000000")))
SUIT = dict(chest=1.0, waist=1.02, hips=1.03, arm=1.02, leg=1.06, belly=1.0, puff=.95, slope=.0, point=1.140, lines=(), bands=(.262,), knee=None, slashes=((.085, .862, .120, .775),), buckle=False)


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, w.dyed(p, k["dyes"], .060), .55)
    o = over(o, k["second"], (a > .560) & (z > 1.1))
    o = over(o, o[0] * .82, np.abs(z - .905) < .0225, .7)
    for q in SUIT["slashes"]:
        d, _ = al.line(a, z, *q)
        o = over(over(o, k["second"], (d < .0085) & ahead), k["dark"], (d < .0016) & ahead)
    return w.zipped(o, p, k["second"])


def paint_hood(p, n, k):
    x, y, z = p.T
    lining = (np.hypot(x / .118, (y - .002) / .112) < 1.10) & (z > 1.235) & (n[:, 2] > -.35)
    return over(start(p, w.dyed(p, k["dyes"], .050), .55), k["second"] * .9, lining, .7)


def hand(p):
    return al.glove(p, True)


def paint_hand(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    skin = k["skin"] * (1 - .06 * near(a - .757, .008)[:, None] - .05 * near(a - .800, .006)[:, None])
    o = start(p, skin, .56)
    for fy, end, r in al.FINGERS:                                   # nails
        o = over(o, k["skin"] * (1.0, .93, .91), (np.abs(y - fy * 1.04) < r * .55) & (np.abs(a - end) < .0085) & (z > 1.252), .4)
    o = over(o, k["third"] * .5 + k["skin"] * .5, (np.abs(a - .838) < .006) & (np.abs(y + .012) < .010) & (z < 1.25), .5)      # paint on a finger
    return over(o, k["second"] * (1 - .15 * (np.cos(np.arctan2(z - 1.25, y) * 30) > .3)[:, None]), a < .690, .85)


# ---- Brown hair down to the neck, swept to his right ------------------------------------------------------------------------------------------------------------
KID = fc.KIDS["ben"]
HEM = w.both_ways([(0, 1.655), (.40, 1.648), (.72, 1.626), (.95, 1.592), (1.10, 1.545), (1.20, 1.480), (1.34, 1.500), (1.58, 1.520), (1.82, 1.500), (2.0, 1.420), (2.4, 1.385), (np.pi, 1.378)])
SWEPT = [([(.62, 1.668, .004), (.36, 1.650, .014), (.04, 1.622, .016), (-.26, 1.596, .012)], .023), ([(.25, 1.668, .004), (-.05, 1.650, .016), (-.38, 1.618, .018), (-.70, 1.582, .016)], .025),
         ([(-.15, 1.668, .004), (-.48, 1.646, .016), (-.82, 1.604, .020), (-1.08, 1.562, .030)], .025), ([(.92, 1.650, .002), (.74, 1.636, .009), (.56, 1.616, .010), (.40, 1.602, .008)], .019)]
SIDES = [([(m * .98, 1.640, .004), (m * 1.06, 1.585, .012), (m * 1.10, 1.530, .010), (m * 1.06, 1.462, .008)], .021) for m in (1, -1)] + \
        [([(m * 1.26, 1.640, .006), (m * 1.34, 1.590, .016), (m * 1.40, 1.530, .018), (m * 1.34, 1.478, .018)], .022) for m in (1, -1)] + \
        [([(m * 1.70, 1.640, .006), (m * 1.78, 1.570, .018), (m * 1.88, 1.490, .018), (m * 1.78, 1.428, .028)], .025) for m in (1, -1)]
NAPE = [([(t, 1.560, .008), (t, 1.470, .020), (t, 1.415, .022), (t - .08, 1.376, .034)], .026) for t in (2.02, 2.38, 2.74, 3.09, -2.02, -2.38, -2.74)]
TOP = [([(.75, 1.712, .006), (.40, 1.720, .030), (-.05, 1.698, .038), (-.48, 1.640, .026)], .032), ([(.95, 1.690, .004), (.78, 1.690, .022), (.52, 1.664, .026), (.24, 1.622, .014)], .027),
       ([(.25, 1.716, .008), (-.20, 1.714, .032), (-.62, 1.680, .034), (-.95, 1.606, .030)], .031)] + [([(t, 1.720, .012), (t + .10, 1.692, .026), (t + .18, 1.636, .024), (t + .22, 1.570, .014)], .029) for t in (1.15, 1.7, 2.25, 2.8, -1.35, -1.9, -2.45, -3.0)]
hair = w.tousled(TOP + SIDES + NAPE, HEM, .012, .006, cut=w.rounded, kid=KID)
hair_hat = w.tousled(SWEPT + SIDES + NAPE, HEM, .004, 0, cut=lambda p: al.in_hat(p)[..., 2] - 1.625, kid=KID)


# ---- A soft hat with a turned-up edge, and headphones over it ----------------------------------------------------------------------------------------------------
def hat(p):
    q = al.in_hat(p)
    ang, z = np.arctan2(q[..., 0], q[..., 1] - .02), q[..., 2]
    top = np.maximum(s.blend(.06, w.dome(q), s.ball(q, (.010, .060, 1.722), (.118, .122, .078))), 1.590 - z)
    top = top + .0012 * np.cos(ang * 118) * np.cos(z * 440) + .0035 * s.crease(p, .05) * inside(1.69 - z, .02)
    brim = w.brim_of(q, 1.610, .036, thick=.011) + .0022 * np.abs(np.sin(ang * 52)) ** .7
    return np.maximum(s.blend(.006, top, brim), np.where(z < 1.72, -s.ball(q, (0, .020, 1.580), (.137, .153, .170)), -9))


def paint_hat(p, n, k):
    q = al.in_hat(p)
    o = start(p, w.dyed(q, k["hat"], .050), al.SHELL)
    return over(o, o[0] * .72, np.abs(q[:, 2] - 1.650) < .003)


CUP = (.152, .006, 1.512)
_t = np.linspace(0, 1, 15)                                          # from the cup up past the hat's edge, and close over its top
ARCH = [tuple(np.interp(t, np.linspace(0, 1, 9), q) for q in ((.170, .183, .187, .182, .164, .134, .094, .048, 0), (.006, .007, .010, .018, .028, .038, .046, .052, .054), (1.530, 1.575, 1.625, 1.680, 1.730, 1.770, 1.797, 1.811, 1.815))) for t in _t]


def phones(p):
    q = al.both(p)
    u = np.hypot(q[..., 1] - CUP[1], q[..., 2] - CUP[2])
    out = q[..., 0] - CUP[0]
    pad = np.hypot(np.maximum(u - .043, 0), out + .010) - .015
    shell = np.maximum(u - .054 + .25 * np.clip(out - .012, 0, 1), np.abs(out - .012) - .018) - .002 + .0014 * (near(u - .041, .0016) + near(u - .024, .0016)) * (out > .01)
    arch = s.rope(q, [(v, .0088) for v in ARCH], (1, 1.7, 1))
    soft = s.rope(q, [(v, .0125) for v in ARCH[-5:]], (1, 1.6, .9))
    fork = s.rope(q, [((.176, .006, 1.512), .010), ((.184, .007, 1.560), .0095), ((.190, .008, 1.590), .0095)], (1, 1.5, 1))
    return s.blend(.004, pad, shell, s.blend(.004, arch, soft, fork))


def paint_phones(p, n, k):
    q = al.both(p)
    u, out = np.hypot(q[:, 1] - CUP[1], q[:, 2] - CUP[2]), q[:, 0] - CUP[0]
    o = start(p, k["shell"], .45)
    o = over(o, k["dark"] * .8, (out < .0) & (u < .07), .85)
    on = (out > .014) & (u < .06) & (n[:, 0] * np.sign(p[:, 0]) > .5)
    o = over(o, w.dyed(p, k["hat"], .030), on & (u < .041), .4)
    o = over(o, k["ring"], on & ((np.abs(u - .043) < .0030) | (np.abs(u - .024) < .0016) | (u < .008)), .35)
    return over(o, k["dark"] * .9, q[:, 2] > 1.778, .8)


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3520, False, None, paint_suit, al.move_suit, 1.1),
    "hood": (*al.PARTS["hood"][:7], paint_hood, *al.PARTS["hood"][8:]),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (hand, *al.PARTS["glove"][1:7], paint_hand, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
ON_HEAD = {
    "hair": (hair, (-.23, -.22, 1.33), (.23, .24, 1.80), .0045, 1900, w.paint_hair, 1024),
    "hair_hat": (hair_hat, (-.22, -.20, 1.33), (.22, .24, 1.72), .0045, 940, w.paint_hair, 1024),
    "hat": (hat, (-.22, -.23, 1.50), (.22, .29, 1.92), .0055, 620, paint_hat, 1024),
    "phones": (phones, (-.23, -.08, 1.44), (.23, .12, 1.86), .0040, 800, paint_phones, 512),
}

if __name__ == "__main__":
    al.build("ben", {"ben": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"ben_hat_pale": (PALE, 0), "ben_hat_glow": (GLOW, 1)}})
