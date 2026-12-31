"""Dave (CB-37), the Daredevil: teal and orange with a dark yoke and knees, a fleece-lined flap cap with goggles, gloves without finger tips. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider dave"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import shape as s
import wear as w
from wear import inside, near, over, rgb, start

TEAL, ORANGE, DARK = rgb("1FC3CB"), rgb("FF7A2A"), rgb("43434B")
LOOK = al.ALEX | dict(main=TEAL, second=ORANGE, third=ORANGE, dark=DARK, skin=rgb("C47E4E"), lips=rgb("A85C48"), hair=rgb("3A241B"), felt=rgb("EFE3CC"), cap=rgb("E9DDC4"), side=rgb("7A5038"), neck=rgb("6C5AA8"),
                      goggles=(rgb("1E8E9C"), rgb("BFE6EA"), rgb("1E8E9C"), rgb("C8324A"), rgb("FFB030")))
LOOK["boot"] = LOOK | dict(main=rgb("5A5A62"), dark=rgb("2E2E34"), white=ORANGE)
PALE = LOOK | dict(main=rgb("C8C8C8"), cap=rgb("FFFFFF"), side=rgb("9A9A9A"), felt=rgb("FFFFFF"))
# An open grin with his teeth.
REST = {"Jaw": ((-7, 0, 0), (0, 0, 0)), "LipUp": ((0, 0, 0), (0, 0, .0045)), "LeftMouth": ((0, 0, 0), (-.011, -.006, .011)), "RightMouth": ((0, 0, 0), (.011, -.006, .011))}
GLOW = LOOK | dict(cap=rgb("000000"), side=rgb("9A9A9A"), felt=rgb("FFFFFF"), main=rgb("000000"))
FACE = al.ALEX_FACE | dict(eye=(.0195, .0175, .06, .04), smile=10.0, nose=.95, brow=(1.5820, .0200, .0092), cheek=.053, taper=-.02, tip=(0, .004), bridge=.8, tail=.85, teeth=(1.4490, .0118, .0450, 4.0), rest=REST, iris=("20120B", "4C2C1A", "74472A"), lash=.0022, blush=1.2, hairline=1.650, bigger=.16, brows=(.0045, .0060),
                           narrow=-.10, thin=.12, chin=.22, jaw=.055, up=.0110)
SLOPE, POINT = .46, 1.096
SUIT = dict(chest=1.03, waist=1.02, hips=1.0, arm=1.0, leg=1.0, belly=1.03, puff=1, slope=SLOPE, point=POINT, lines=(.030, -.026), bands=(.262, .545), knee=(.430, .560), pockets=((.085, 1.035, .150, .960),),
            slashes=((.095, .868, .145, .770),), badges=((.075, 1.200, .019), (-.075, 1.200, .019)), front="placket")


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"])
    v, chest = w.chevron(a, z, SLOPE, POINT), (a < .2) & (z > .95)
    o = over(o, k["dark"], chest & (v > .030), .6)
    o = over(o, k["second"], chest & (np.abs(v - .002) <= .028))
    o = over(o, k["second"], (a > .196) & (a < .262) & (z > 1.1))
    o = over(o, k["dark"], (a > .150) & (a < .262) & (z > 1.31 - .6 * np.abs(y)), .6)
    o = over(o, k["dark"], (a > .545) & (z > 1.1), .6)
    o = over(o, k["dark"], (z > .430) & (z < .560) & (y < .02), .7)
    o = over(o, k["second"], (z > .345) & (z < .408))
    o = over(o, k["white"], np.abs(z - .412) < .004)
    o = over(o, k["second"], (a < .0235) & ahead & (z > .93))
    o = over(o, w.STEEL, (np.hypot(x, (z - .955) % .055 - .0275) < .0065) & ahead & (z > .955) & (z < 1.26), .3, 1)
    o = over(o, rgb("26262B"), np.abs(z - .905) < .0225, .5)
    o = w.buckled(o, p, rgb("A9ABB2"))
    for q in (*SUIT["pockets"], *SUIT["slashes"]):
        d, _ = al.line(a, z, *q)
        o = over(over(o, k["second"], (d < .0095) & ahead), k["second"] * .45, (d < .0014) & ahead)
    for i, (bx, bz, br) in enumerate(SUIT["badges"]):              # a star and a leaping line: no writing
        dx, dz = x - bx, z - bz
        r, on = np.hypot(dx, dz), ahead & (np.hypot(dx, dz) < br) & (z > 1.0)
        o = over(o, rgb("F2D9A0") if i else ORANGE, on, .4)
        mark = r < .0125 * (.62 + .38 * np.cos(np.arctan2(dx, dz) * 5)) if i == 0 else np.abs(dz - .010 * np.sin(dx * 190)) < .0028
        o = over(o, rgb("FFF2D0") if i == 0 else rgb("B5542A"), on & mark, .4)
    return o


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["dark"], .62)
    o = over(o, k["second"], (a > .697) & (a < .752) & (z > 1.250) & (np.abs(y) < .042))
    tips = (a > .800) | (y < -.074)                                 # finger tips and the thumb's are bare
    o = over(o, k["skin"], tips, .56)
    return over(o, k["dark"] * .7, np.abs(a - .800) < .003, .7)


def paint_collar(p, n, k):
    lining = np.hypot(p[:, 0], p[:, 1] - .008) < .104 + .28 * np.clip(p[:, 2] - 1.30, 0, .1)
    o = over(start(p, k["main"]), k["second"], lining, .6)
    return over(o, k["main"] * .6, p[:, 2] < 1.282)


# ---- Short hair, combed up in front ------------------------------------------------------------------------------------------------------------------
HEM = w.both_ways([(0, 1.660), (.35, 1.655), (.62, 1.640), (.85, 1.618), (1.15, 1.590), (1.42, 1.560), (1.75, 1.560), (1.95, 1.520), (2.4, 1.430), (np.pi, 1.415)])

UNDER = [q for q in HEM if q[0] < -.8] + [(-.74, 1.622), (-.45, 1.610), (-.15, 1.600), (.12, 1.592), (.27, 1.592), (.38, 1.610), (.62, 1.628)] + [q for q in HEM if q[0] > .8]


def crop(p, hat=False):
    turn, z = w.way_round(p), p[..., 2]
    out = w.skull(p, .003 if hat else .008, 0 if hat else .016)
    if not hat:
        out = s.blend(.03, out, s.rope(p, [((-.060, -.092, 1.688), .026), ((.010, -.108, 1.702), .034), ((.072, -.084, 1.688), .026)]))
    out = s.blend(.03, out, s.stack(p, [(1.400, .070, .001, .078, .010), (1.435, .082, .001, .090, .010), (1.47, .098, .001, .112, .010), (1.52, .118, .01, .140, .012), (1.56, .124, .02, .147, .014)], 2))       # down the neck
    out = out + w.strands(turn, z, .0025 if hat else .0085, .0006, 1.8 * inside(1.62 - z, .03))
    if hat:                                                         # a fringe combed to one side shows under the cap
        out = out - .0085 * np.exp(-((turn - .05) / .6) ** 4) * inside(1.66 - z, .01) + .0012 * np.cos((turn * .14 - .55 * (z - 1.6)) * 900) * inside(np.abs(turn) - .7, .05)
    hem = w.below(turn, z, UNDER if hat else HEM) + (0 if hat else .003) * np.sin(turn * 17)
    out = -s.blend(.008, -out, -hem)
    return np.maximum(out, al.in_hat(p)[..., 2] - 1.632) if hat else out


# ---- The cap: a soft crown of cream and brown, flaps over the ears, fleece at every edge ---------------------------------------------------------------------
CAP = w.both_ways([(0, 1.632), (.50, 1.628), (.72, 1.606), (.88, 1.560), (.98, 1.470), (1.12, 1.418), (1.38, 1.402), (1.62, 1.412), (1.86, 1.418), (2.15, 1.414), (np.pi, 1.412)])


def cap_body(p):
    sides = s.stack(p, [(1.380, .134, .120, .130, .012), (1.440, .146, .134, .146, .012), (1.520, .152, .146, .160, .014), (1.600, .151, .157, .168, .014), (1.640, .145, .155, .162, .014)], 2)
    return s.blend(.04, s.ball(p, (0, .014, 1.606), (.151, .167, .138)), sides)


def cap(p):
    turn, z = w.way_round(p), p[..., 2]
    out = cap_body(p)
    hem = w.below(turn, z, CAP)
    fleece = near(hem, .017)
    out = out - .0080 * fleece * (1 + .25 * s.noise(p, .013) + .15 * s.noise(p, .005)) + (1 - fleece) * .0022 * s.crease(p, .05)
    for at in (.62, np.pi - .55):
        out = out + seam_at(turn, at, z)
    out = -s.blend(.014, -out, -hem)
    out = np.minimum(out, s.ball(p, (0, .014, 1.746), (.016, .016, .010)))
    inner = np.maximum(s.blend(.04, s.ball(p, (0, .014, 1.590), (.132, .149, .127)), s.stack(p, [(1.36, .124, .115, .120, .012), (1.50, .134, .130, .142, .014), (1.60, .131, .138, .147, .014)], 2)), 1.36 - z)
    return s.carve(.006, out, inner)


def seam_at(turn, at, z):
    return w.seam((np.abs(turn) - at) * .15, z, .002) * inside(1.60 - z, .01)


def paint_cap(p, n, k):
    turn, z = w.way_round(p), p[:, 2]
    hem = w.below(turn, z, CAP)
    crown = np.abs(turn) < .62 + 9 * (z > 1.70)
    o = start(p, k["side"], .6)
    o = over(o, k["cap"], (np.abs(turn) < .62) | (np.abs(turn) > np.pi - .55) | (z > 1.715))
    o = over(o, k["main"] * .8, (np.abs(turn) >= .80) & (np.abs(turn) < 1.9) & (z < 1.555))
    fleece = (hem > -.024) | (cap_body(p) < -.006)
    return over(o, k["felt"], fleece, al.SHELL)


GOGGLES = 1.636


def on_cap(p):
    return cap_body(p) - .004


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3560, False, None, paint_suit, al.move_suit, 1.0),
    "collar": (w.collar((1.366, 1.396), (.100, .128), .095), (-.16, -.16, 1.24), (.16, .18, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (crop, (-.19, -.20, 1.42), (.19, .20, 1.80), .0050, 1300, w.paint_hair, 1024),
    "hair_hat": (lambda p: crop(p, True), (-.19, -.20, 1.42), (.19, .20, 1.72), .0045, 560, w.paint_hair, 512),
    "hat": (cap, (-.20, -.21, 1.36), (.20, .22, 1.80), .0045, 1060, paint_cap, 1024),
    "goggles": (w.goggles(on_cap, GOGGLES), (-.21, -.25, 1.56), (.21, .25, 1.80), .0040, 520, w.paint_goggles(GOGGLES), 1024),
}

if __name__ == "__main__":
    al.build("dave", {"dave": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"dave_hat_pale": (PALE, 0), "dave_hat_glow": (GLOW, 1)}}, frame=None, glass=None, face=FACE)
