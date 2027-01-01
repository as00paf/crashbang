"""Marc (CB-41), the Lucky Maverick: a purple suit with a lime yoke under a white line, lime gloves and boots, hair combed up in a wave, fluffy ear muffs over a knitted band. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider marc"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from wear import inside, near, over, rgb, start

PURPLE, LIME, WHITE, MUSTARD = rgb("8445C4"), rgb("C4E02E"), rgb("F6F4EE"), rgb("D99A33")
LOOK = al.ALEX | dict(main=PURPLE, second=LIME, third=WHITE, dark=rgb("3A3340"), skin=rgb("FFBE98"), hair=rgb("8A4F2C"), belt=MUSTARD, neck=rgb("8F55CC"), knit=MUSTARD, muff=rgb("FBF5E8"), arch=rgb("3A3A40"))
LOOK["boot"] = LOOK | dict(main=rgb("B4D02C"), dark=rgb("DAD8CC"), white=PURPLE, felt=rgb("F4F0E4"))
PALE = LOOK | dict(knit=rgb("FFFFFF"), muff=rgb("F0F0F0"), arch=rgb("5A5A5A"))
GLOW = LOOK | dict(knit=rgb("000000"), muff=rgb("303030"), arch=rgb("000000"))
SLOPE, POINT = .34, 1.090
PINS = ((.082, 1.190, .021, rgb("E08A2C"), "flash", rgb("5A2E14")), (-.082, 1.190, .021, rgb("E0A040"), "star", rgb("6A3A18")))
SUIT = dict(chest=1.0, waist=.96, hips=.98, arm=.98, leg=.96, belly=.98, puff=.85, slope=SLOPE, point=POINT, lines=(.021, -.021), bands=(.262, .545), knee=(.420, .535), slashes=((.090, .865, .128, .775),),
            pockets=((.088, 1.035, .140, .965),), badges=tuple(q[:3] for q in PINS), buckle=False)


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"])
    v, chest = w.chevron(a, z, SLOPE, POINT), (a < .2) & (z > .95)
    o = over(o, k["second"], chest & (v > .021))
    o = over(o, k["third"], chest & (np.abs(v) <= .021))
    o = over(o, k["second"], (a > .196) & (a < .262) & (z > 1.1) & (z > 1.262 - .3 * np.abs(y)))
    o = over(o, k["third"], (a > .262) & (a < .276) & (z > 1.1))
    o = over(o, k["second"], (a > .565) & (z > 1.1))
    o = over(o, k["second"], (z > .420) & (z < .535) & (y < .02))
    o = over(o, k["second"], (a > .150) & (np.abs(y) < .010) & (z < .88) & (z > .35))              # a piped line down the side of the leg
    o = over(o, k["belt"], np.abs(z - .905) < .0225, .7)
    o = over(o, k["belt"] * .8, (np.abs(z - .905) < .0225) & (np.cos(np.arctan2(x, y) * 90) > .5), .8)
    o = over(o, k["second"], (z < .335), .6)
    o = w.zipped(o, p, k["third"])
    for q in (*SUIT["slashes"], *SUIT["pockets"]):
        d, _ = al.line(a, z, *q)
        o = over(over(o, k["second"], (d < .0100) & ahead), k["dark"], (d < .0016) & ahead)
    return w.pins(o, p, PINS)


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["second"] * .92, .6)
    o = over(o, k["second"] * .62, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .7)
    o = over(o, k["third"], np.abs(a - .668) < .010)
    return over(o, rgb("5F7E86"), (np.abs(a - .722) < .016) & (np.abs(y) < .018) & (z > 1.25), .4)


def paint_collar(p, n, k):
    o = over(start(p, k["second"]), k["main"], np.hypot(p[:, 0], p[:, 1] - .008) < .109 + .28 * np.clip(p[:, 2] - 1.30, 0, .1), .7)
    return over(o, k["second"] * .8, p[:, 2] < 1.282)


# ---- Brown hair, short at the sides, combed up over the forehead in a wave to his left ------------------------------------------------------------------------
KID = fc.KIDS["marc"]
HEM = w.both_ways([(0, 1.668), (.40, 1.662), (.72, 1.640), (.95, 1.606), (1.12, 1.570), (1.22, 1.505), (1.34, 1.530), (1.58, 1.550), (1.80, 1.530), (1.98, 1.490), (2.4, 1.420), (np.pi, 1.408)])
WAVE = [[((-.088, -.080, 1.676), .028), ((-.040, -.124, 1.716), .038), ((.030, -.138, 1.756), .038), ((.098, -.118, 1.792), .022), ((.136, -.092, 1.822), .005)],
        [((-.098, -.045, 1.696), .028), ((-.045, -.084, 1.742), .038), ((.026, -.098, 1.782), .036), ((.088, -.080, 1.814), .021), ((.118, -.058, 1.842), .005)],
        [((-.030, -.116, 1.676), .024), ((.034, -.132, 1.708), .034), ((.090, -.114, 1.738), .029), ((.134, -.082, 1.764), .015), ((.158, -.056, 1.786), .005)],
        [((.045, -.110, 1.674), .020), ((.088, -.092, 1.698), .025), ((.122, -.060, 1.712), .019), ((.146, -.032, 1.722), .010), ((.158, -.010, 1.734), .004)]]
SIDES = [([(m * 1.08, 1.640, .002), (m * 1.13, 1.590, .008), (m * 1.15, 1.525, .002)], .016) for m in (1, -1)] + \
        [([(m * 1.34, 1.655, .002), (m * 1.42, 1.600, .010), (m * 1.50, 1.545, .006)], .021) for m in (1, -1)] + [([(m * 1.72, 1.650, .002), (m * 1.80, 1.590, .010), (m * 1.88, 1.520, .006)], .022) for m in (1, -1)]
NAPE = [([(t, 1.560, .002), (t, 1.480, .010), (t, 1.415, .006)], .022) for t in (2.15, 2.6, 3.05, -2.15, -2.6)]
FRINGE = [([(-.50, 1.668, .002), (-.28, 1.650, .009), (-.02, 1.632, .009), (.20, 1.622, .006)], .019), ([(.05, 1.668, .002), (.26, 1.650, .009), (.50, 1.632, .008), (.68, 1.618, .005)], .018)]
hair = w.tousled(SIDES + NAPE, HEM, .010, .006, kid=KID, free=WAVE)
hair_hat = w.tousled(FRINGE + SIDES + NAPE, HEM, .004, 0, cut=lambda p: al.in_hat(p)[..., 2] - 1.625, kid=KID)


# ---- Ear muffs: a knitted band over the head behind the wave, a thin dark arch over it, two balls of fleece on the ears ----------------------------------------------
EAR = (.150, .012, 1.520)
LEANS = -17                                                         # the bands lean back


def over_head(p):
    """Seen along the bands: (the distance to the hair's surface, how far before or behind the middle of the knitted band)."""
    q = s.turn(p, (0, .012, 1.52), LEANS)
    return s.ball(p, (0, .014, 1.602), (.139, .156, .140)), q[..., 1] - .012, q[..., 2]


def muffs(p):
    d, y, z = over_head(p)
    around = np.arctan2(p[..., 0], z - 1.55)
    knit = s.box(np.stack([d - .004, y, 0 * y], -1), (0, 0, 0), (.0115, .031, 1), .010) + .0020 * np.abs(np.sin(y * 260)) ** .7 + .0008 * np.cos(around * 130)
    knit = np.maximum(knit, 1.525 - z)
    arch = s.box(np.stack([d - .031, y - .010, 0 * y], -1), (0, 0, 0), (.0065, .0125, 1), .005)
    arch = np.maximum(arch, 1.535 - z)
    q = al.both(p)
    fluff = s.ball(q, EAR, (.046, .066, .069)) + .0042 * s.noise(p, .012) + .0032 * s.noise(p, .0045)
    cup = s.ball(q, (EAR[0] + .034, EAR[1], EAR[2] + .006), (.016, .026, .030))
    return np.minimum(s.blend(.004, np.minimum(knit, arch), cup), fluff)


def paint_muffs(p, n, k):
    d, y, z = over_head(p)
    q = al.both(p)
    o = start(p, k["knit"], al.SHELL)
    o = over(o, k["knit"] * .72, np.abs((y * 41.4) % 1 - .5) > .40)
    o = over(o, k["muff"], (np.abs(y) > .0245) & (d < .022), al.SHELL)
    o = over(o, k["arch"], d > .0205, .4)
    fluff = s.ball(q, EAR, (.046, .066, .069)) < .010
    return over(o, k["muff"], fluff, al.SHELL)


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3560, False, None, paint_suit, al.move_suit, 1.0),
    "collar": (w.collar((1.370, 1.400), (.100, .132), .105), (-.17, -.17, 1.24), (.17, .19, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (hair, (-.22, -.26, 1.36), (.24, .22, 1.84), .0045, 1300, w.paint_hair, 1024),
    "hair_hat": (hair_hat, (-.20, -.20, 1.36), (.20, .21, 1.72), .0045, 800, w.paint_hair, 512),
    "muffs": (muffs, (-.23, -.10, 1.42), (.23, .14, 1.82), .0045, 900, paint_muffs, 1024),
}

if __name__ == "__main__":
    al.build("marc", {"marc": (LOOK, 0)}, PARTS, ON_HEAD, {"muffs": {"marc_muffs_pale": (PALE, 0), "marc_muffs_glow": (GLOW, 1)}})
