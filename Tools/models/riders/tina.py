"""Tina (CB-37), the Smooth Glider: a lilac suit with pink, white and teal, long dark waves, sunglasses, hoops in her ears, a knitted headband. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider tina"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import shape as s
import wear as w
from wear import inside, near, over, rgb, start

LILAC, PINK, TEAL, WHITE = rgb("B184E6"), rgb("F79AD6"), rgb("40D3C4"), rgb("F6F4F8")
LOOK = al.ALEX | dict(main=LILAC, second=TEAL, third=PINK, white=WHITE, dark=rgb("8A5CC4"), skin=rgb("CF8A5C"), lips=rgb("B9594F"), hair=rgb("3E261E"), glasses=rgb("C45AC8"), felt=rgb("F4EEF8"))
LOOK["boot"] = LOOK | dict(main=rgb("EDEAF2"), dark=rgb("C9C4D4"), white=TEAL)
PALE = LOOK | dict(main=rgb("FFFFFF"), third=rgb("B8B8B8"), second=rgb("8E8E8E"))
REST = {"Jaw": ((1.6, 0, 0), (0, 0, 0)), "LipUp": ((0, 0, 0), (0, 0, -.0016)), "LeftMouth": ((0, 0, 0), (-.009, -.003, .009)), "RightMouth": ((0, 0, 0), (.006, -.003, .0065))}
GLOW = LOOK | dict(main=rgb("000000"), white=rgb("FFFFFF"), second=rgb("5A5A5A"))
FACE = al.ALEX_FACE | dict(eye=(.0190, .0165, .14, .06), smile=7.0, nose=.76, brow=(1.5830, .0270, .0062), tip=(.002, .006), bridge=.8, cheek=.046, taper=.08, teeth=(1.4490, .0100, .0435, 3.0), rest=REST, iris=("24140C", "5E3820", "8A5632"), lash=.0034, flick=.0045, blush=1.2, hairline=1.662, burns=False,
                           bigger=.18, brows=(.0060, .0085), narrow=.12, thin=-.12, chin=0, jaw=-.10, up=.0100)
SLOPE, POINT = .52, 1.082
SUIT = dict(chest=.95, waist=.88, hips=.98, arm=.95, leg=.90, belly=.94, puff=.85, slope=SLOPE, point=POINT, lines=(.052, .024, -.022), bands=(.255, .290, .395), knee=(.395, .535), pockets=((.075, 1.030, .120, .965),),
            slashes=((.095, .872, .140, .800),), buckle=True)


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"])
    v, chest = w.chevron(a, z, SLOPE, POINT), (a < .2) & (z > .95)
    o = over(o, k["third"], chest & (v > .052))
    o = over(o, k["white"], chest & (v > .024) & (v <= .052))
    o = over(o, k["second"], chest & (np.abs(v - .001) <= .023))
    sleeve = (a > .196) & (z > 1.1)
    o = over(o, k["third"], sleeve & (a < .255))
    o = over(o, k["white"], sleeve & (a >= .255) & (a < .290))
    o = over(o, k["second"], sleeve & (a >= .290) & (a < .395))
    o = over(o, k["main"], sleeve & (a >= .395))
    o = over(o, k["second"], (z > .395) & (z < .535) & (y < .02))
    o = over(o, k["dark"], np.abs(z - .905) < .0225, .5)
    o = w.buckled(o, p, k["second"])
    for q in SUIT["pockets"]:
        d, _ = al.line(a, z, *q)
        o = over(over(o, k["dark"], (d < .0090) & ahead), k["dark"] * .5, (d < .0014) & ahead)
    for q in SUIT["slashes"]:
        d, _ = al.line(a, z, *q)
        o = over(o, k["second"], (d < .0090) & ahead)
    return w.zipped(o, p, k["white"])


def paint_glove(p, n, k):
    a, z = np.abs(p[:, 0]), p[:, 2]
    o = over(start(p, k["dark"] * 1.08), k["dark"] * .75, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .62)
    return over(o, k["second"], np.abs(a - .668) < .010)


def paint_collar(p, n, k):
    o = over(start(p, k["main"]), k["dark"], np.hypot(p[:, 0], p[:, 1] - .008) < .100 + .30 * np.clip(p[:, 2] - 1.30, 0, .1), .6)
    return over(o, k["main"] * .85, p[:, 2] > 1.386, .5)


# ---- Long waves, parted on her left, tucked behind her right ear --------------------------------------------------------------------------------------
HEM = [(-np.pi, 1.358), (-2.3, 1.358), (-2.20, 1.372), (-2.10, 1.470), (-1.96, 1.550), (-1.62, 1.592), (-1.10, 1.590), (-.75, 1.618), (-.30, 1.638), (.12, 1.655), (.34, 1.664), (.52, 1.640), (.78, 1.598), (.98, 1.560),
       (1.10, 1.480), (1.14, 1.376), (1.50, 1.356), (2.3, 1.358), (np.pi, 1.358)]


def wavy(p, turn, low):
    """Loose waves: each lock bends at a height, a length and a depth of its own."""
    calm, slow = s.noise(p * (1, 1, .35), .055), s.noise(p[..., [1, 0, 2]] + .3, .09)
    return low * (.0125 + .0065 * slow) * np.sin(p[..., 2] * (64 + 9 * np.sin(turn * 1.3)) + 2.4 * calm + 1.5 * np.sin(turn * 2) + turn) + low * .0060 * calm


def waves(p, hat=False):
    turn, z = w.way_round(p), p[..., 2]
    low = np.clip((1.60 - z) / .10, 0, 1)
    sides = s.stack(p, [(1.330, .150, .106, .150, .016), (1.390, .172, .128, .174, .020), (1.455, .174, .132, .180, .022), (1.530, .160, .134, .172, .020), (1.600, .143, .136, .152, .014)], 2)
    out = s.blend(.05, w.skull(p, .003 if hat else .018, .004 if hat else .026), sides)
    out = out - wavy(p, turn, low) - (0 if hat else .010) * np.exp(-((turn - .75) / .45) ** 2 - ((z - 1.665) / .035) ** 2)
    swing = 1.5 * inside(np.abs(turn) - 1.2, .2) * inside(1.60 - z, .02) * np.where(turn < .34, -1, 1)
    out = out + w.strands(turn + low * .10 * np.sin(z * 78), z, .0075, .0007, swing)
    out = out + .008 * near((turn - .34) * .14, .006) * inside(1.66 - z, .01) * inside(p[..., 1] + .01, .02)              # the parting
    hem = w.below(turn, z, HEM) + .012 * np.sin(turn * 13 + 1) * inside(1.45 - np.abs(turn), .2) * inside(z - 1.44, .02)
    out = w.neck_free(p, -s.blend(.012, -out, -hem), .106)
    return np.maximum(out, al.in_hat(p)[..., 2] - 1.622) if hat else out


def headband(p):
    """A broad knitted band over the hair, over the forehead and the tops of the ears."""
    q = s.turn(p, (0, .02, 1.62), -14)
    z = q[..., 2]
    base = s.blend(.05, w.skull(p, .018, .026), s.stack(p, [(1.500, .163, .134, .172, .020), (1.600, .143, .136, .152, .014)], 2))
    ang = w.way_round(q)
    ribs = .0028 * np.abs(np.sin(ang * 48)) ** .7
    d = s.box(np.stack([base - .001, z - 1.638, 0 * z], -1), (0, 0, 0), (.0105, .031, 1), .009)
    return d + ribs


def paint_headband(p, n, k):
    q = s.turn(p, (0, .02, 1.62), -14)
    ang, z = w.way_round(q), q[:, 2] - 1.638
    o = start(p, k["main"], al.SHELL)
    zig = np.abs(((ang * 9 / np.pi) % 1) - .5) * 2
    o = over(o, k["white"], np.abs(z - .018 * (zig - .5)) < .0100)
    return over(o, k["second"], np.abs(z - .018 * (zig - .5)) < .0042)


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3420, False, None, paint_suit, al.move_suit, 1.0),
    "collar": (w.collar((1.372, 1.402), (.098, .124), .085), (-.16, -.16, 1.24), (.16, .18, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (waves, (-.22, -.21, 1.32), (.22, .24, 1.79), .0050, 1420, w.paint_hair, 1024),
    "hair_hat": (lambda p: waves(p, True), (-.22, -.21, 1.32), (.22, .24, 1.72), .0050, 1100, w.paint_hair, 1024),
    "band": (headband, (-.20, -.20, 1.52), (.20, .22, 1.75), .0050, 330, paint_headband, 512),
}
def shades_rim(m, grow=0.0):
    """Broad sunglasses: flat on top, narrower below, the outer corners drawn up."""
    out = []
    for i in range(al.RIM):
        a = 2 * np.pi * (i + .5) / al.RIM
        c, d = (np.copysign(abs(q) ** .72, q) for q in (np.cos(a), np.sin(a)))
        out.append((m * (.0610 + c * (.0480 + grow) * (1 + .15 * d)), d * (.0365 + grow) * (1 if d > 0 else 1.06) + .0130 * max(c, 0) * max(d, 0)))
    return out


al.rim = shades_rim
HOOPS = (w.earrings(), lambda p, n, k: start(p, rgb("E8E4DC"), .22)[:2] + (np.ones(len(p)),), lambda v: {"Head": 1.0}, 1.0)

if __name__ == "__main__":
    al.build("tina", {"tina": (LOOK, 0)}, PARTS, ON_HEAD, {"band": {"tina_band_pale": (PALE, 0), "tina_band_glow": (GLOW, 1)}}, face=FACE, extra=(HOOPS,))
