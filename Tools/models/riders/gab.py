"""Gab (CB-40), the Tinkerer: an orange work suit full of patches with teal knees and a brown belt, a bobble hat with goggles, big ears. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider gab"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from mel import under
from wear import near, over, rgb, start

ORANGE, TEAL, TAN, RUST, SAND = rgb("F5822A"), rgb("2F8F98"), rgb("C98E4A"), rgb("B5502C"), rgb("F2CE8C")
LOOK = al.ALEX | dict(main=ORANGE, second=TEAL, third=RUST, dark=rgb("3A332F"), skin=rgb("FBB48C"), hair=rgb("54301E"), belt=rgb("6B4428"), neck=rgb("3A7F96"), knit=ORANGE, brim=TEAL, pom=TEAL,
                      goggles=(rgb("1F7D88"), rgb("BFE6EA"), rgb("1F6670"), rgb("C8324A"), rgb("FFB030")))
LOOK["boot"] = LOOK | dict(main=rgb("3C7C84"), dark=rgb("4A372C"), white=ORANGE)
PALE = LOOK | dict(knit=rgb("FFFFFF"), brim=rgb("B8B8B8"), third=rgb("8E8E8E"), pom=rgb("E4E4E4"))
GLOW = LOOK | dict(knit=rgb("000000"), brim=rgb("000000"), third=rgb("FFFFFF"), pom=rgb("000000"))
POUCHES = ((1.02, .029, .032, .030), (-1.02, .029, .032, .030))
PATCHES = (("front", -.088, 1.196, .036, .028, 8, TAN, "gear", RUST), ("front", .090, 1.188, .032, .032, -6, TEAL, "flash", SAND), ("front", .100, 1.075, .036, .025, 5, SAND, "blocks", RUST),
           ("front", -.100, 1.070, .030, .030, -10, RUST, "star", SAND), ("arm", .305, .006, .030, .030, 8, TAN, "swirl", TEAL), ("arm", -.300, .004, .028, .032, -6, TEAL, "gear", SAND),
           ("arm", -.470, .004, .024, .026, 10, SAND, "cross", RUST), ("front", .108, .668, .035, .031, -8, TAN, "flash", RUST), ("front", -.105, .655, .032, .034, 7, SAND, "gear", TEAL),
           ("front", .102, .356, .024, .017, 4, RUST, "blocks", SAND))
SUIT = dict(chest=1.02, waist=1.07, hips=1.04, arm=1.03, leg=1.04, belly=1.07, puff=.9, slope=.0, point=1.137, lines=(0.0,), bands=(.262, .400, .560), knee=(.395, .545), patches=PATCHES, pouches=POUCHES,
            slashes=((.070, .852, .100, .780),))


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"])
    o = over(o, k["main"] * .80, (a < .2) & (z > .95) & (np.abs(z - 1.137) < .0035))
    o = over(o, k["second"], (z > .395) & (z < .545) & (y < .02))
    o = over(o, k["second"], (a > .400) & (a < .440) & (z > 1.1))
    o = over(o, k["third"], (a > .560) & (z > 1.1))
    o = over(o, k["third"], (z > .318) & (z < .345))
    o = over(o, k["belt"], np.abs(z - .905) < .0225, .5)
    o = w.buckled(o, p, rgb("D8B060"))
    for q in SUIT["slashes"]:
        d, _ = al.line(a, z, *q)
        o = over(over(o, k["third"], (d < .0090) & ahead), k["dark"], (d < .0014) & ahead)
    o = w.zipped(o, p, k["belt"])
    return w.pouched(w.patched(o, p, PATCHES), p, POUCHES, k["belt"] * 1.15, SUIT["waist"])


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["second"], .6)
    o = over(o, rgb("E8A33C"), (a > .697) & (z > 1.246) | (y < -.050), .6)
    o = over(o, k["dark"] * 1.3, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .7)
    return over(o, k["third"], np.abs(a - .668) < .010)


def paint_collar(p, n, k):
    o = over(start(p, k["main"]), k["third"], np.hypot(p[:, 0], p[:, 1] - .008) < .102 + .28 * np.clip(p[:, 2] - 1.30, 0, .1), .7)
    return over(o, k["main"] * .8, p[:, 2] < 1.280)


# ---- Short brown hair, its top combed over; under the hat a tuft on the forehead ---------------------------------------------------------------------------
KID = fc.KIDS["gab"]
HEM = w.both_ways([(0, 1.662), (.40, 1.656), (.72, 1.636), (.95, 1.606), (1.14, 1.575), (1.26, 1.520), (1.38, 1.535), (1.58, 1.550), (1.80, 1.535), (1.98, 1.500), (2.4, 1.430), (np.pi, 1.415)])
LOCKS = [([(.55, 1.700, .006), (.20, 1.700, .030), (-.20, 1.672, .034), (-.52, 1.628, .016)], .030), ([(.75, 1.690, .004), (.55, 1.694, .026), (.20, 1.672, .034), (-.08, 1.628, .018)], .028),
         ([(1.0, 1.680, .002), (.95, 1.676, .020), (.72, 1.655, .026), (.48, 1.620, .014)], .025), ([(-.55, 1.700, .004), (-.75, 1.684, .018), (-.95, 1.645, .018), (-1.06, 1.600, .008)], .024)]
LOCKS += [([(t, 1.715, .010), (t - .10, 1.690, .020), (t - .18, 1.640, .018), (t - .22, 1.580, .008)], .027) for t in (1.35, 1.85, 2.4, 2.95, -1.35, -1.85, -2.4)]
OVER_EARS = [(path, r) for m in (1, -1) for path, r in (([(m * 1.30, 1.655, .004), (m * 1.36, 1.600, .010), (m * 1.42, 1.548, .007)], .021), ([(m * 1.52, 1.655, .004), (m * 1.58, 1.605, .012), (m * 1.64, 1.556, .010)], .022),
                                                         ([(m * 1.74, 1.650, .004), (m * 1.82, 1.590, .012), (m * 1.90, 1.520, .009)], .023))]
LOCKS += OVER_EARS
LOCKS += [([(m * 1.10, 1.600, .002), (m * 1.13, 1.560, .005), (m * 1.15, 1.505, .002)], .013) for m in (1, -1)]
FRINGE = [([(.42, 1.668, .004), (.22, 1.648, .010), (.04, 1.624, .010), (-.08, 1.603, .007)], .021), ([(-.45, 1.665, .002), (-.32, 1.648, .008), (-.20, 1.630, .008), (-.10, 1.612, .006)], .017),
          ([(.76, 1.650, .002), (.62, 1.634, .007), (.48, 1.618, .006)], .015), ([(-.78, 1.650, .002), (-.66, 1.634, .006), (-.54, 1.622, .005)], .014)]
FRINGE += [([(m * 1.02, 1.620, .002), (m * 1.10, 1.570, .006), (m * 1.14, 1.500, .003)], .015) for m in (1, -1)] + [([(t, 1.500, .006), (t, 1.455, .012), (t + .05, 1.415, .008)], .018) for t in (2.1, 2.5, 2.9, -2.1, -2.5, -2.9)]
hair = w.tousled(LOCKS, HEM, .009, .012, kid=KID)
hair_hat = w.tousled(FRINGE + OVER_EARS, HEM, .005, 0, cut=lambda p: al.in_hat(p)[..., 2] - 1.625, kid=KID)


def paint_hat(p, n, k):
    q = al.in_hat(p)
    ang, z = np.arctan2(q[:, 0], q[:, 1] - .02), q[:, 2]
    o = start(p, k["knit"], al.SHELL)
    o = over(o, k["brim"], z < 1.655)
    o = over(o, k["third"], (z > 1.662) & (z < 1.668 + .018 * (np.abs(((ang * 9 / np.pi) % 1) - .5) * 2)))
    return over(o, k["pom"], z > 1.768)


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.24, .22), (.72, .24, 1.36), .0055, 3780, False, None, paint_suit, al.move_suit, 1.1),
    "collar": (w.collar((1.364, 1.396), (.100, .124), .060), (-.16, -.16, 1.24), (.16, .18, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (hair, (-.20, -.21, 1.40), (.20, .21, 1.80), .0045, 1500, w.paint_hair, 1024),
    "hair_hat": (hair_hat, (-.20, -.20, 1.38), (.20, .21, 1.72), .0045, 760, w.paint_hair, 512),
    "hat": (w.beanie(False, .054), (-.22, -.23, 1.50), (.22, .29, 1.98), .0055, 860, paint_hat, 1024),
    "goggles": (w.goggles(under), (-.22, -.27, 1.56), (.22, .27, 1.80), .0040, 520, w.paint_goggles(), 1024),
}

if __name__ == "__main__":
    al.build("gab", {"gab": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"gab_hat_pale": (PALE, 0), "gab_hat_glow": (GLOW, 1)}})
