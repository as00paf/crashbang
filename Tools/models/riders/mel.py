"""Mel (CB-37), the Drift Queen: a sleek red race suit with white stripes, a dark bob under a fleece-edged hat, goggles. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider mel"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import shape as s
import wear as w
from wear import inside, near, over, rgb, start

RED, WHITE = rgb("DE2A2C"), rgb("F5F1EA")
LOOK = al.ALEX | dict(main=RED, second=WHITE, third=WHITE, dark=rgb("33302F"), skin=rgb("FBC29A"), lips=rgb("DD8478"), hair=rgb("4A2C20"), felt=WHITE,
                      goggles=(rgb("8D9098"), rgb("F2F0EC"), rgb("6E7078"), rgb("6A3A22"), rgb("F0A040")))
LOOK["boot"] = LOOK | dict(main=rgb("DE2A2C"), dark=rgb("B32022"))
PALE = LOOK | dict(main=rgb("8E8E8E"), second=rgb("FFFFFF"))
# A lopsided smile: her left corner goes up and out. The lips press together a little, so that they stay shut when a clip smiles.
REST = {"Jaw": ((1.6, 0, 0), (0, 0, 0)), "LipUp": ((0, 0, 0), (0, 0, -.0016)), "LeftMouth": ((0, 0, 0), (-.011, -.004, .0125)), "RightMouth": ((0, 0, 0), (.004, -.002, .0035)), "LeftBrow": ((0, -7, 0), (0, 0, .005))}
GLOW = LOOK | dict(main=rgb("FFFFFF"), second=rgb("000000"))
FACE = al.ALEX_FACE | dict(eye=(.0215, .0180, .10, .06), smile=7.0, nose=.60, brow=(1.5790, .0250, .0058), tip=(.004, .0125), bridge=.62, cheek=.053, taper=.20, teeth=(1.4490, .0100, .0435, 3.0), rest=REST, iris=("1C100B", "4A2B1B", "7A4A2C"), size=1.14, lash=.0034, flick=.0040, blush=1.7, hairline=1.655, burns=False,
                           bigger=.24, brows=(.0040, .0085), narrow=.16, thin=.18, chin=-.04, jaw=.02, up=.0040)
SUIT = dict(chest=.90, waist=.90, hips=.95, arm=.80, leg=.86, belly=.94, puff=.30, slope=.42, point=1.098, lines=(), bands=(.572,), knee=None, badges=((.092, 1.205, .022),), buckle=True)
ROUND = (.235, .262)                                                # the badge on her right sleeve: its middle from the body's, height is the arm's


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    o = start(p, k["main"], .36)
    v = w.chevron(a, z, .42, 1.098)
    o = over(o, k["second"], (np.abs(v) < .025) & (a < .185) & (z > .95) & ahead)
    o = over(o, k["second"], (np.abs(y + .002) < .0125) & (z > 1.25) & (a > .10))       # a stripe along the sleeve
    o = over(o, k["second"], (np.abs(y - .006) < .012) & (z < .88) & (a > .10))                       # one down the leg
    o = over(o, k["second"], (a > .572) & (z > 1.1))
    o = over(o, k["second"], z < .330)
    o = over(o, k["main"] * .62, np.abs(z - .905) < .0225, .35)
    o = w.buckled(o, p, rgb("D8D2C8"))
    o = w.zipped(o, p, k["main"] * .7)
    r = np.hypot(x - .092, z - 1.205)
    on = ahead & (r < .022) & (z > 1.0)
    o = over(o, k["second"], on)
    o = w.flake(o, x - .092, z - 1.205, on, k["main"], .016)
    dx, dy = x + ROUND[0], y                                        # a white disc with a drift track: a curl, no writing
    r = np.hypot(dx, dy)
    on = (z > 1.27) & (r < .030)
    o = over(o, k["second"], on)
    o = over(o, k["main"], on & (np.abs(r - .0265) < .0016))
    return over(o, k["main"], on & (r < .021) & (np.abs(((r / .0085 - np.arctan2(dy, dx) / 6.283) % 1) - .5) < .17))


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["main"], .5)
    o = over(o, k["second"], ((a < .697) | (a > .757)) & (z > 1.244) | (y < -.050))
    return over(o, k["dark"] * 1.3, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .62)


# ---- The bob: a fringe swept from her left, the sides to the chin, turned in at the tips ----------------------------------------------------------------
HEM = [(-np.pi, 1.380), (-2.2, 1.378), (-1.45, 1.366), (-1.12, 1.374), (-1.00, 1.470), (-.90, 1.545), (-.72, 1.588), (-.30, 1.603), (.12, 1.616), (.40, 1.634), (.62, 1.622), (.86, 1.575), (1.00, 1.480), (1.12, 1.374),
       (1.45, 1.366), (2.2, 1.378), (np.pi, 1.380)]


def bob(p, hat=False):
    turn, z = w.way_round(p), p[..., 2]
    sides = s.stack(p, [(1.366, .096, .084, .096, .014), (1.376, .118, .102, .118, .014), (1.392, .138, .118, .139, .014), (1.414, .154, .130, .154, .014), (1.440, .158, .132, .159, .014), (1.500, .150, .132, .154, .014), (1.560, .143, .137, .151, .014), (1.620, .128, .130, .138, .014)], 2)
    out = s.blend(.05, w.skull(p, .003 if hat else .010, .006), sides)
    out = out + w.strands(turn, z, .0060, .0007, 1.1 * inside(np.abs(turn - .1) - .75, .12) * inside(1.57 - z, .02))
    hem = w.below(turn, z, HEM) + .0070 * np.sin(turn * 17 + 1.5 * np.sin(turn * 3)) * inside(np.abs(np.abs(turn) - 2.1) - 1.0, .1)
    out = w.neck_free(p, -s.blend(.020, -out, -hem))
    return np.maximum(out, al.in_hat(p)[..., 2] - 1.622) if hat else out


hat = w.beanie(True, .064)


def under(p):
    q = al.in_hat(p)
    return s.blend(.02, w.dome(q), w.brim_of(q, 1.612, .040, thick=.011))


def paint_hat(p, n, k):
    q = al.in_hat(p)
    ang, z = np.arctan2(q[:, 0], q[:, 1] - .02), q[:, 2]
    o = start(p, k["second"], al.SHELL)
    o = over(o, k["main"], (z > 1.655) & (z < 1.690) | (z > 1.722) & (z < 1.745))
    return over(o, k["second"], (z > 1.655) & (z < 1.690) & (np.abs(z - 1.6725) < .004 + .004 * np.cos(ang * 24)))


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.22, .22), (.72, .22, 1.36), .0055, 3560, False, None, paint_suit, al.move_suit, 1.0),
    "collar": (w.collar((1.394, 1.404), (.092, .102)), (-.15, -.15, 1.24), (.15, .16, 1.44), .0045, 420, False, None, lambda p, n, k: w.zipped(start(p, k["main"], .38), p, k["main"] * .7, 1.2), w.move_collar, .8),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"], PARTS["gaiter"]
ON_HEAD = {
    "hair": (bob, (-.19, -.19, 1.34), (.19, .20, 1.76), .0050, 1500, w.paint_hair, 1024),
    "hair_hat": (lambda p: bob(p, True), (-.19, -.19, 1.34), (.19, .20, 1.72), .0050, 850, w.paint_hair, 1024),
    "hat": (hat, (-.22, -.23, 1.50), (.22, .29, 1.98), .0055, 900, paint_hat, 1024),
    "goggles": (w.goggles(under), (-.22, -.27, 1.56), (.22, .27, 1.80), .0040, 520, w.paint_goggles(), 1024),
}

if __name__ == "__main__":
    al.build("mel", {"mel": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"mel_hat_pale": (PALE, 0), "mel_hat_glow": (GLOW, 1)}}, frame=None, glass=None, face=FACE)
