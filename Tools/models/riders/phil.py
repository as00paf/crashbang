"""Phil (CB-41), the Powerhouse: the broad one. A padded green jacket with a red and yellow yoke over jeans, a tartan scarf, a leather trapper hat with fleece, brown gloves and boots. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider phil"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from wear import inside, near, over, rgb, seam, start

GREEN, RED, YELLOW, JEANS = rgb("2F9A55"), rgb("D93A2E"), rgb("F2B436"), rgb("3F6FA8")
LOOK = al.ALEX | dict(main=GREEN, second=RED, third=YELLOW, dark=rgb("4A3226"), skin=rgb("FFB68E"), hair=rgb("4E3022"), jeans=JEANS, scarf=rgb("E2B24A"), plaid=rgb("B5562E"), plaid2=rgb("8A6A2A"),
                      leather=rgb("8E4A30"), felt=rgb("F6EAD2"), gloves=rgb("80522F"))
LOOK["boot"] = LOOK | dict(main=rgb("94602F"), dark=rgb("5A3C28"), white=rgb("E0B070"))
PALE = LOOK | dict(leather=rgb("B4B4B4"), felt=rgb("FFFFFF"))
GLOW = LOOK | dict(leather=rgb("000000"), felt=rgb("D8D8D8"))

# ---- The jacket: (height, half as wide, how far to the front, to the back); its ribbed hem hangs over the jeans ---------------------------------------------------------
ROWS = [(.792, .234, .188, .172), (.806, .254, .210, .188), (.838, .259, .215, .190), (.860, .270, .229, .196), (.930, .287, .246, .201), (1.010, .287, .246, .199), (1.090, .271, .217, .188), (1.160, .242, .178, .172),
        (1.225, .198, .140, .152), (1.280, .144, .111, .125), (1.325, .092, .084, .096)]
HEM, QUILTS = .846, (.925, 1.010, 1.090)
SLOPE, POINT = .10, 1.105


def jacket(p):
    return s.stack(p, ROWS, 2.25)


def suit(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    a, q, ahead = np.abs(x), al.both(p), inside(y + .02, .02)
    round_body, round_leg = np.arctan2(x, y) * .22, np.arctan2(a - .1, y) * .1
    hips = s.stack(p, [(.70, .172, .134, .146), (.76, .198, .154, .168), (.83, .200, .154, .164), (.90, .184, .136, .146)], 2.35)
    legs = s.rope(q, [((.105, .005, .76), .127), ((.110, 0, .62), .127), ((.105, -.004, .47), .111), ((.101, .003, .385), .102), ((.096, .008, .340), .093), ((.095, .010, .312), .074), ((.095, .010, .275), .058)], (1, 1.06, 1))
    legs = legs + (.0034 * near(z - .45, .05) + .0030 * near(z - .69, .04) + .0050 * near(z - .345, .028)) * s.crease(p * (.45, .45, 1.5), .030)
    legs = s.carve(.02, np.maximum(legs, .262 - z), np.maximum(a - .009, z - .655))
    legs = legs + seam(np.where(z < .76, (y - .006) + 9 * (a < .1), 9), z, .0012)                 # the seam down the outside
    low = s.blend(.04, s.blend(.05, hips, legs), s.ball(q, (.082, .058, .762), (.102, .102, .100))) + seam(x, z, .002) * inside(.70 - z)
    low = np.where(z > .88, 9, low)
    r = [((.10, 0, 1.212), .110), ((.19, 0, 1.228), .128), ((.30, 0, 1.241), .131), ((.425, 0, 1.25), .117), ((.53, 0, 1.25), .111), ((.585, 0, 1.25), .086), ((.604, 0, 1.25), .046)]
    arms, round_arm = s.rope(q, r), np.arctan2(z - 1.25, y) * .1
    for at in (.205, .285, .365, .445, .535):
        arms = arms + seam(a - at, round_arm, .0055)
    bends = near(a - .425, .06) + .7 * near(a - .60, .05) + .8 * near(a - .20, .05)
    arms = arms + (.0030 + .0045 * bends) * s.crease(p * (1.0, .55, .55), .036) + .0022 * s.crease(p, .019) * bends
    body = jacket(p)
    for at in QUILTS:                                               # the padding lies in rolls
        body = body + seam(z - at - .010 * np.cos(x * 6), round_body, .0060) * inside(a - .29, .02)
    body = body + .0034 * s.crease(p, .050) * inside(HEM + .01 - z)
    body = body + .0060 * near(z - HEM, .006) + .0016 * np.cos(round_body * 420) * inside(z - HEM, .002)
    v = w.chevron(a, z, SLOPE, POINT)
    body = body + seam(v - .002, a, .0035) * inside(a - .19, .01) * inside(1.06 - z, .01)
    top = s.blend(.06, body, arms)
    flap = np.maximum(np.maximum(np.maximum(jacket(p), y) - .0085, np.abs(x) - .026), HEM - .035 - z)
    top = s.blend(.006, top, flap)
    d, _ = al.line(a, z, .118, 1.000, .176, .920)
    top = top - .0045 * inside(d - .0100) * ahead + .0025 * near(d, .0016) * ahead
    return s.blend(.010, low, top)


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < 0
    cloth = jacket(p) > -.022                                       # the hem, not the jeans under it
    o = start(p, k["jeans"], .85)
    grain = .92 + .08 * np.cos((x + y) * 2600) * np.cos(z * 2600) + .10 * near(np.hypot(a - .1, (z - .47) * .6), .05) * ahead
    o = over(o, k["jeans"] * grain[:, None], z < HEM, .85)
    stitch = (np.abs(np.abs(y - .006) - .006) < .0011) & (a > .1) & (np.cos(z * 1100) > -.3)
    o = over(o, rgb("E0A860"), stitch & (z < .76), .7)
    o = over(o, k["jeans"] * .7, z < .338, .85)
    top = (z > HEM + .02) | cloth & (z > .7925)
    o = over(o, k["main"], top, .42)
    v = w.chevron(a, z, SLOPE, POINT)
    chest = top & (a < .205)
    o = over(o, k["second"], chest & (v > .002) & (v < .100))
    o = over(o, k["main"], chest & (v >= .100))
    o = over(o, k["third"], chest & (v > .002) & (v < .100) & (a > .135) & (a < .205))
    o = over(o, k["second"], top & (a >= .205) & (a < .285) & (z > 1.1))
    o = over(o, k["third"], top & (a >= .225) & (a < .262) & (z > 1.1))
    o = over(o, k["second"], top & (a > .560) & (z > 1.1), .7)
    hem = top & (z < HEM) & (a < .30)
    o = over(o, k["second"], hem, .75)
    o = over(o, k["third"], hem & (np.abs(z - .822) < .006), .75)
    o = over(o, k["main"] * .92, (a < .0275) & ahead & top & (z < 1.30) & (z > HEM - .035))
    o = over(o, k["main"] * .55, (np.abs(a - .0215) < .0010) & ahead & top & (np.cos(z * 1000) > -.2))
    d, _ = al.line(a, z, .118, 1.000, .176, .920)
    return over(over(o, k["third"], (d < .0108) & ahead), k["dark"], (d < .0018) & ahead)


def move_suit(v):
    """The jacket goes with the back as one soft bag and stays over the lap; the jeans go with the legs."""
    a, p = abs(v.x), np.array([v])
    low = al.move_suit(v)
    if v.z < .785 or a > .36:
        return low
    spine = al.chain(v.z, ("Hips", "Spine", "Spine1", "Spine2"), (.91, 1.00, 1.10), (.07, .07, .07))
    if v.z > 1.06:                                                  # the arms, as Alex's
        side = "Left" if v.x > 0 else "Right"
        arm = {side + n: q for n, q in al.chain(a, ("Shoulder", "Arm", "ForeArm"), (.172, .425), (.080, .06)).items()}
        up = al.step(.09, .19, a) * al.step(1.07, 1.18, v.z) if a < .22 else al.step(1.05, 1.12, v.z)
        return al.mix((spine, 1 - up), (arm, up))
    t = al.step(.785, .800, v.z)
    if v.z < HEM:                                                   # under the hem it is the jeans when it lies well inside
        t *= 1 - al.step(.030, .050, -float(jacket(p * (1, 1, 0) + (0, 0, .82))[0]))
    return al.mix((low, 1 - t), (spine, t))


# ---- The scarf: twice round the neck, one end down his right side -----------------------------------------------------------------------------------------------------
def ring(p, at, r, deg, wide):
    q = s.turn(p, at, deg)
    d = np.hypot(q[..., 0] / r[0], (q[..., 1] - at[1]) / r[1]) - 1
    return np.hypot(d * min(r), (q[..., 2] - at[2]) * .80) - wide


END = dict(x=-.072, wide=.036, low=1.015)


def on_end(p):
    """The hanging end: (how far across it, 1 at its edges; the height over the jacket)."""
    lean = .10 * (1.30 - p[..., 2])
    return (p[..., 0] - END["x"] + lean) / END["wide"], np.minimum(jacket(p), s.ball(p, (0, .0, 1.25), (.16, .118, .10)))


def scarf(p):
    z = p[..., 2]
    roll = s.blend(.012, ring(p, (0, .004, 1.338), (.112, .114), 20, .036), ring(p, (0, .004, 1.376), (.100, .102), 22, .030))
    roll = s.blend(.012, roll, ring(p, (-.006, -.004, 1.312), (.128, .122), 20, .026))
    roll = roll + .0035 * s.crease(p * (.5, .5, 1.3), .032)
    a, y = np.abs(p[..., 0]), p[..., 1]                             # room for the chin of a shout
    chin = 1.332 + 1.3 * np.maximum(-y - .140, 0) + .9 * np.maximum(a - .085, 0) + .25 * np.maximum(y + .085, 0)
    roll = s.carve(.012, roll, np.maximum(chin - z, y))
    u, d = on_end(p)
    flat = np.maximum(np.abs(d - .016) - .0105, np.maximum((np.abs(u) - 1) * END["wide"], np.maximum(END["low"] - z, z - 1.335)))
    fringe = np.cos(u * np.pi * 4.5) * .5 + .5
    flat = flat + .0040 * (1 - fringe) * inside(z - END["low"] - .032, .002) + .0015 * near(z - END["low"] - .033, .002)
    flat = flat + 9 * (p[..., 1] > 0)
    return s.blend(.010, roll, flat)


def paint_scarf(p, n, k):
    """A tartan: bands across and along."""
    u, d = on_end(p)
    hangs = (np.abs(u) < 1.05) & (p[:, 2] < 1.300) & (p[:, 1] < 0)
    along = np.where(hangs, p[:, 2] / .11, np.arctan2(p[:, 0], p[:, 1]) * .115 / .11)
    across = np.where(hangs, u * 1.1, (p[:, 2] + .10 * p[:, 1] - 1.35) / .042)
    o = start(p, k["scarf"], al.SHELL)
    band = lambda t, at, wide: np.abs((t - at + .5) % 1 - .5) < wide
    c = o[0]
    for t, at, wide, colour, part in ((along, .25, .17, k["plaid"], .62), (across * .5, .30, .15, k["plaid"], .50), (along, .72, .05, k["plaid2"], .8), (across * .5, .78, .05, k["plaid2"], .7), (along, .50, .025, rgb("F8E2A8"), .8)):
        c = np.where(band(t, at, wide)[:, None], c * (1 - part) + colour * part, c)
    fringe = hangs & (p[:, 2] < END["low"] + .032)
    return np.where(fringe[:, None], k["scarf"] * .92, c), o[1], o[2]


def move_scarf(v):
    if v.z < 1.28:
        return al.chain(v.z, ("Spine1", "Spine2"), (1.10,), (.07,))
    t = .6 * al.step(1.31, 1.40, v.z)
    return {"Spine2": 1 - t, "Neck": t}


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["gloves"], .7)
    o = over(o, k["gloves"] * .68, (n[:, 2] < -.30) & (z < 1.250) & (a > .69), .75)
    o = over(o, k["second"], a < .645, .75)
    return over(o, k["gloves"] * 1.35, np.abs(a - .668) < .010, .7)


# ---- Short dark hair, and the trapper hat: a leather crown, a board of fleece turned up in front, flaps over the ears ---------------------------------------------------------
KID = fc.KIDS["phil"]
HAIR = w.both_ways([(0, 1.662), (.40, 1.656), (.72, 1.632), (.92, 1.596), (1.06, 1.550), (1.16, 1.500), (1.30, 1.525), (1.58, 1.545), (1.80, 1.525), (1.98, 1.480), (2.4, 1.420), (np.pi, 1.408)])
TOP = [([(-.60, 1.700, .004), (-.25, 1.706, .026), (.15, 1.684, .032), (.50, 1.640, .018)], .030), ([(-.85, 1.690, .004), (-.66, 1.690, .022), (-.32, 1.668, .030), (-.02, 1.632, .018)], .028),
       ([(-.15, 1.712, .006), (.25, 1.708, .026), (.62, 1.676, .028), (.88, 1.626, .014)], .029)] + [([(t, 1.718, .010), (t + .08, 1.692, .018), (t + .14, 1.640, .016), (t + .18, 1.580, .007)], .027) for t in (1.1, 1.65, 2.2, 2.75, -1.25, -1.8, -2.35, -2.9)]
SIDES = [([(m * 1.00, 1.625, .002), (m * 1.06, 1.575, .007), (m * 1.10, 1.512, .002)], .016) for m in (1, -1)] + [([(m * 1.36, 1.650, .003), (m * 1.46, 1.600, .010), (m * 1.56, 1.545, .006)], .022) for m in (1, -1)]
FRINGE = [([(.50, 1.668, .002), (.27, 1.648, .010), (.00, 1.622, .011), (-.24, 1.612, .008)], .024), ([(-.40, 1.666, .002), (-.28, 1.650, .008), (-.14, 1.634, .008), (-.02, 1.622, .005)], .017),
          ([(.80, 1.650, .002), (.66, 1.636, .007), (.50, 1.620, .006)], .016)]
hair = w.tousled(TOP + SIDES, HAIR, .010, .012, cut=w.rounded, kid=KID)
hair_hat = w.tousled(FRINGE + SIDES[:2], HAIR, .003, 0, cut=lambda p: al.in_hat(p)[..., 2] - 1.622, kid=KID)  # round the back too: helmet and crown leave it bare

CAP = w.both_ways([(0, 1.640), (.50, 1.636), (.70, 1.618), (.84, 1.575), (.92, 1.490), (1.02, 1.436), (1.28, 1.420), (1.54, 1.426), (1.74, 1.460), (1.92, 1.470), (2.3, 1.452), (np.pi, 1.446)])


def crown(p):
    sides = s.stack(p, [(1.400, .168, .122, .136, .012), (1.450, .170, .136, .152, .012), (1.520, .168, .148, .164, .014), (1.600, .160, .160, .170, .014), (1.650, .148, .156, .164, .014)], 2)
    return s.blend(.04, s.ball(p, (0, .016, 1.620), (.154, .170, .150)), sides)


def board(p, turn, z):
    """The turned-up front: below 0 inside its outline."""
    u, v = turn * .165, z - 1.688 + .035 * turn ** 2
    return np.hypot(np.maximum(np.abs(u) - .112, 0), np.maximum(np.abs(v) - .030, 0)) - .030


def hat(p):
    turn, z = w.way_round(p), p[..., 2]
    base = crown(p)
    hem = w.below(turn, z, CAP)
    fleece = near(hem, .020)
    fuzz = 1 + .28 * s.noise(p, .013) + .16 * s.noise(p, .005)
    out = base - .0095 * fleece * fuzz + (1 - fleece) * .0020 * s.crease(p, .05)
    for at in (0, .78, np.pi - .6):
        out = out + w.seam((np.abs(turn) - at) * .15, z, .003) * inside(1.60 - z, .01)
    out = -s.blend(.014, -out, -hem)
    front = np.maximum(np.abs(base - .010) - .020, board(p, turn, z) + .008)
    front = s.blend(.014, front, np.maximum(base - .020, board(p, turn, z) + .016)) + .0036 * s.noise(p, .013) + .0026 * s.noise(p, .005)
    out = s.blend(.005, out, front)
    inner = np.maximum(s.blend(.04, s.ball(p, (0, .014, 1.594), (.134, .151, .128)), s.stack(p, [(1.36, .148, .117, .122, .012), (1.50, .147, .132, .144, .014), (1.60, .136, .140, .149, .014)], 2)), 1.36 - z)
    return s.carve(.006, out, inner)


def paint_hat(p, n, k):
    turn, z = w.way_round(p), p[:, 2]
    base, hem = crown(p), w.below(turn, z, CAP)
    worn = .90 + .14 * s.noise(p, .05)
    o = start(p, k["leather"] * worn[:, None], .5)
    return over(o, k["felt"], (hem > -.027) | (base < -.008) | (board(p, turn, z) < .002) & (base > .0035), al.SHELL)


PARTS = al.PARTS | {
    "suit": (suit, (-.72, -.29, .22), (.72, .26, 1.38), .0055, 3860, False, None, paint_suit, move_suit, 1.15),
    "scarf": (scarf, (-.20, -.30, .99), (.20, .17, 1.46), .0045, 760, False, None, paint_scarf, move_scarf, .9),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"], PARTS["gaiter"]
ON_HEAD = {
    "hair": (hair, (-.21, -.22, 1.38), (.21, .22, 1.80), .0045, 1500, w.paint_hair, 1024),
    "hair_hat": (hair_hat, (-.20, -.20, 1.38), (.20, .22, 1.72), .0045, 560, w.paint_hair, 512),
    "hat": (hat, (-.23, -.23, 1.38), (.23, .24, 1.82), .0045, 1300, paint_hat, 1024),
}

if __name__ == "__main__":
    al.build("phil", {"phil": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"phil_hat_pale": (PALE, 0), "phil_hat_glow": (GLOW, 1)}})
