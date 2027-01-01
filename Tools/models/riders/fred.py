"""Fred (CB-40), the Jack of all Trades: a blue suit with a yellow chest, red and yellow patches, a belt with tool bags, tousled brown hair under a striped bobble hat. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider fred"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from mel import lower
from wear import near, over, rgb, start

BLUE, YELLOW, RED, SAND, TAN = rgb("2B6CD4"), rgb("FFC42C"), rgb("E0402E"), rgb("F6E3B4"), rgb("E88A2C")
LOOK = al.ALEX | dict(main=BLUE, second=YELLOW, third=RED, dark=rgb("39322E"), skin=rgb("FFBC96"), hair=rgb("6B3F26"), belt=rgb("5C5F68"), bag=rgb("80522F"), neck=rgb("2F7FC0"), knit=YELLOW, brim=BLUE, zig=RED, pom=YELLOW)
LOOK["boot"] = LOOK | dict(main=rgb("8A5532"), dark=rgb("40322A"), white=YELLOW)
PALE = LOOK | dict(knit=rgb("FFFFFF"), brim=rgb("B0B0B0"), zig=rgb("7E7E7E"), pom=rgb("F2F2F2"))
GLOW = LOOK | dict(knit=rgb("000000"), brim=rgb("000000"), zig=rgb("FFFFFF"), pom=rgb("000000"))
POUCHES = ((.92, .030, .036, .034), (1.38, .024, .030, .030), (-.92, .030, .036, .034), (-1.38, .024, .030, .030))
PATCHES = (("front", -.092, 1.122, .033, .029, 0, RED, "", RED), ("front", .092, 1.122, .033, .029, 0, TAN, "", RED), ("arm", .440, .002, .036, .036, 0, RED, "", YELLOW), ("arm", -.440, .002, .036, .036, 0, YELLOW, "", RED),
           ("front", .100, .480, .050, .056, 4, YELLOW, "", RED), ("front", -.100, .480, .050, .056, -4, RED, "", YELLOW), ("front", .112, .650, .026, .024, -10, RED, "star", YELLOW), ("arm", .285, .004, .026, .026, 8, SAND, "gear", BLUE))
PINS = ((-.085, 1.215, .018, rgb("E88A2C"), "flash", rgb("3A2A20")), (.080, 1.218, .017, rgb("7A4A2C"), "gear", rgb("FFE0A0")))
SUIT = dict(chest=1.0, waist=.98, hips=1.0, arm=.97, leg=.98, belly=1.0, puff=.85, slope=.10, point=1.062, lines=(0.0,), bands=(.245, .330, .545), knee=None, patches=PATCHES, pouches=POUCHES,
            badges=tuple(q[:3] for q in PINS))


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"])
    v = w.chevron(a, z, SUIT["slope"], SUIT["point"])
    o = over(o, k["second"], (a < .196) & (v > 0) & (z > .95))
    o = over(o, k["second"], (a > .196) & (a < .245) & (z > 1.1))
    o = over(o, k["third"], (a >= .245) & (a < .258) & (z > 1.1))
    o = over(o, k["second"], (a > .545) & (z > 1.1))
    o = over(o, k["third"], (a > .533) & (a < .545) & (z > 1.1))
    o = over(o, k["second"], z < .350)
    o = over(o, k["third"], np.abs(z - .356) < .007)
    o = over(o, k["main"], (a < .0225) & ahead & (z > .93))
    o = over(o, k["belt"], np.abs(z - .905) < .0225, .5)
    o = w.buckled(o, p, rgb("C9CAD0"))
    o = w.zipped(o, p, k["main"] * .6)
    o = w.pins(w.patched(o, p, PATCHES), p, PINS)
    for q in PATCHES[:2]:                                           # the flaps of the chest pockets
        d, u, h = w.patch(p, q)
        o = over(over(o, q[6] * .5, (d < -.003) & (np.abs(h - .35) < .045)), w.STEEL, (d < 0) & (np.hypot(u * q[3], (h - .55) * q[4]) < .0045), .3, 1)
    return w.pouched(o, p, POUCHES, k["bag"], SUIT["waist"])


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["second"], .6)
    o = over(o, k["main"], a < .645, .6)
    o = over(o, k["bag"] * 1.1, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .7)
    return over(o, k["third"], np.abs(a - .668) < .010)


def paint_collar(p, n, k):
    o = over(start(p, k["third"]), k["third"] * .72, np.hypot(p[:, 0], p[:, 1] - .008) < .102 + .28 * np.clip(p[:, 2] - 1.30, 0, .1), .7)
    return over(o, k["second"], p[:, 2] < 1.290)


# ---- Tousled brown hair: locks over the forehead and the ears, flipped out in the neck ------------------------------------------------------------------------
KID = fc.KIDS["fred"]
HEM = w.both_ways([(0, 1.650), (.40, 1.645), (.72, 1.624), (.95, 1.590), (1.10, 1.545), (1.22, 1.500), (1.34, 1.535), (1.58, 1.560), (1.82, 1.530), (2.0, 1.430), (2.4, 1.395), (np.pi, 1.385)])
SIDES = [([(m * .92, 1.640, .006), (m * 1.02, 1.590, .014), (m * 1.08, 1.540, .010), (m * 1.02, 1.490, .006)], .021) for m in (1, -1)] + \
        [([(m * 1.22, 1.640, .006), (m * 1.30, 1.600, .018), (m * 1.36, 1.560, .022), (m * 1.26, 1.525, .024)], .020) for m in (1, -1)] + \
        [([(m * 1.66, 1.640, .006), (m * 1.72, 1.580, .020), (m * 1.84, 1.520, .018), (m * 1.72, 1.462, .030)], .024) for m in (1, -1)]
NAPE = [([(t, 1.560, .008), (t, 1.480, .022), (t - .04, 1.430, .024), (t - .12, 1.392, .040)], .025) for t in (1.98, 2.35, 2.72, 3.08)] + [([(-t, 1.560, .008), (-t, 1.480, .022), (-t + .04, 1.430, .024), (-t + .12, 1.388, .038)], .025) for t in (1.98, 2.35, 2.72)]
FRINGE = [([(-.60, 1.668, .004), (-.35, 1.640, .012), (-.05, 1.612, .012), (.18, 1.596, .010)], .021), ([(-.85, 1.655, .004), (-.68, 1.628, .010), (-.46, 1.602, .010), (-.28, 1.588, .009)], .019),
          ([(-.15, 1.668, .004), (.10, 1.645, .012), (.34, 1.618, .012), (.56, 1.604, .010)], .021), ([(.30, 1.668, .004), (.50, 1.642, .010), (.70, 1.612, .010), (.86, 1.580, .008)], .018)]
TOP = [([(-.70, 1.705, .006), (-.38, 1.712, .030), (.05, 1.690, .038), (.40, 1.640, .022)], .031), ([(-1.0, 1.690, .004), (-.78, 1.690, .026), (-.42, 1.660, .030), (-.12, 1.612, .018)], .029),
       ([(-.20, 1.715, .008), (.20, 1.716, .032), (.58, 1.680, .034), (.84, 1.625, .018)], .030), ([(-1.15, 1.680, .004), (-1.05, 1.665, .018), (-.82, 1.632, .020), (-.58, 1.598, .012)], .024)] + \
      [([(t, 1.720, .012), (t + .12, 1.696, .026), (t + .22, 1.645, .024), (t + .30, 1.580, .012)], .029) for t in (1.0, 1.55, 2.1, 2.65, -1.45, -2.0, -2.55, -3.1)]
hair = w.tousled(TOP + SIDES + NAPE, HEM, .012, .014, kid=KID)
hair_hat = w.tousled(FRINGE + SIDES + NAPE, HEM, .002, 0, cut=lambda p: al.in_hat(p)[..., 2] - 1.625, kid=KID)


def paint_hat(p, n, k):
    q = al.in_hat(p)
    ang, z = np.arctan2(q[:, 0], q[:, 1] - .02), q[:, 2]
    o = start(p, k["knit"], al.SHELL)
    o = over(o, k["zig"], (z > 1.655) & (z < 1.680 + .016 * (np.abs(((ang * 8 / np.pi) % 1) - .5) * 2)))
    o = over(o, k["brim"], (z > 1.718) & (z < 1.728))
    o = over(o, k["brim"], z < 1.655)
    return over(o, k["pom"], z > 1.768)


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.24, .22), (.72, .24, 1.36), .0055, 3780, False, None, paint_suit, al.move_suit, 1.1),
    "collar": (w.collar((1.368, 1.398), (.100, .130), .100), (-.16, -.16, 1.24), (.16, .18, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (hair, (-.22, -.22, 1.34), (.22, .24, 1.80), .0045, 1900, w.paint_hair, 1024),
    "hair_hat": (hair_hat, (-.22, -.20, 1.34), (.22, .24, 1.72), .0045, 1080, w.paint_hair, 1024),
    "hat": (w.beanie(False, .056), (-.22, -.23, 1.50), (.22, .29, 1.98), .0055, 860, paint_hat, 1024),
}

if __name__ == "__main__":
    al.build("fred", {"fred": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"fred_hat_pale": (PALE, 0), "fred_hat_glow": (GLOW, 1)}})
