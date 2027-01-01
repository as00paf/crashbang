"""What the garage lends to any kid (CB-39): helmet, horns on it, crown with its velvet cap, scarf, pack, cape. Assets/Models/Riders/gear_<piece>.glb fits every head; <kid>_<piece>.glb is laid on that kid's own back and neck.
  bash Tools/models/build.sh gear [helmet scarf ...]      all, or those pieces (helmet, horns, crown, crown_cap, scarf, scarf_end, pack, cape, cape_clasp)
One texture a piece, whoever wears it: the same mesh, its points moved (worn.py measures the finished kids in the poses of the clips). White and grey, the garage's colour goes over it; horns, crown and clasp have their own colours.
Head pieces are drawn at the head's first size, as the hats are, and hang like them; the others are drawn in the T-pose, metres, facing -Y, and their zero is the bone they hang on (ZERO)."""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import bake
import rig
import shape as s
import wear as w
import worn
from alex import over, rgb, start
from shape import inside, near

ZERO = {"torso": (0, 0, .990), "neck": (0, 0, 1.310)}               # Spine1 and Neck: what the engine's sockets `torso` and `neck` follow
PIVOT = {"cape": (0, .10, 1.270), "scarf_end": (.035, .115, 1.375)}     # the zero of what swings: a child of the clasp, of the scarf
RIDING = (("ride", (0, 30)), ("steer_left", (0,)), ("steer_right", (0,)), ("brake", (0,)), ("stand", (0,)), ("copilot", (0,)), ("copilot_left", (0,)), ("copilot_right", (0,)))
WHITE, PALE, MID, DARK, BLACK = (np.full(3, q) for q in (.97, .84, .64, .36, .17))
sin, cos = np.sin, np.cos


# ---- The helmet ----------------------------------------------------------------------------------------------------------------------------
HEM = w.both_ways([(0, 1.606), (.55, 1.604), (.95, 1.590), (1.20, 1.560), (1.50, 1.535), (1.90, 1.530), (2.50, 1.510), (3.15, 1.505)])       # its lower edge: way round, height
SIZE = (.166, .184, .166)


def worn_low(p):
    return s.turn(p, (0, .018, 1.61), -5)                           # almost level: it ends just over the brows


def shell(q, grow=0.0):
    """The dome; under its middle the wall goes straight down."""
    return s.ball(np.stack([q[..., 0], q[..., 1], np.maximum(q[..., 2], 1.612)], -1), (0, .018, 1.612), tuple(r + grow for r in SIZE))


def hem(q):
    return w.below(np.arctan2(q[..., 0], .018 - q[..., 1]), q[..., 2], HEM, .17)


def ear(q):
    """The soft pad over an ear: below 0 on it, seen from the side."""
    turn, z = np.arctan2(np.abs(q[..., 0]), .018 - q[..., 1]), q[..., 2]
    return np.hypot((turn - 1.56) * .17 / .046, (np.minimum(z, 1.520) - 1.520) / .062) - 1


def helmet(p):
    q = worn_low(p)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    low, out = hem(q), shell(q)
    cup = -s.blend(.006, -out, -low)
    edge = np.hypot(np.maximum(np.abs(low) - .006, 0), out - .001) - .0055                                   # a rubber edge all round
    ridge = inside(np.abs(x) - .030, .003) * inside(1.66 - z + .25 * np.maximum(y, 0), .01)
    cup = cup - .0050 * ridge
    for a in (.060, .092):                                          # two slits for the air each side
        slit = np.maximum(np.abs(np.abs(x) - a) - .0055, np.abs(y - .010) - (.056 if a < .08 else .038))
        cup = cup + .0075 * inside(slit, .0016) * inside(1.66 - z)
    turn = np.arctan2(x, .018 - y)
    peak = np.maximum(shell(q) - .040 * np.clip(1 - (turn / .95) ** 2, 0, 1) + .004, np.abs(z - 1.611 + .10 * (.018 - y - .18)) - .0055) + 9 * (np.abs(turn) > 1.0)
    pad = np.maximum(np.maximum(ear(q) * .046, np.abs(out + .005) - .0120) - .0030 * near(ear(q) + .25, .10), -low - .004)
    hollow = shell(q, -.0135)
    return s.blend(.004, np.maximum(s.blend(.005, cup, edge), -hollow), np.maximum(peak, -hollow), pad)


def paint_helmet(p, n, k):
    q = worn_low(p)
    x, y, z = q.T
    low, out, pad = hem(q), shell(q), ear(q)
    o = start(p, k[0], .22)
    band = np.abs(x)
    o = over(o, k[2], band < .030, .22)
    o = over(o, k[0], (band > .036) & (band < .041) & (z > 1.63), .22)
    o = over(o, k[1], (band >= .041) & (band < .049) & (z > 1.63), .22)
    turn = np.arctan2(x, .018 - y)
    flash = (np.abs(z - 1.640 - .022 * np.sign(sin(turn * 9 + .6)) * (1 - np.abs(((turn * 9 + .6) / np.pi) % 1 * 2 - 1)) * (np.abs(turn) > .5)) < .0065) & (np.abs(turn) > .62) & (np.abs(turn) < 2.5)
    o = over(o, k[2], flash, .22)
    for a in (.060, .092):
        o = over(o, k[4], (np.maximum(np.abs(band - a) - .0060, np.abs(y - .010) - (.057 if a < .08 else .039)) < 0) & (z > 1.66), .6)
    peak = (out > .007) & (np.abs(turn) < 1.0) & (z < 1.63)
    o = over(o, k[3], peak, .4)
    o = over(o, k[4], np.abs(low) < .0095, .6)
    o = over(o, k[3], (pad < .10) & (low > .0095), .85)
    o = over(o, k[1], (np.abs(pad + .42) < .07) & (low > .0095), .8)
    return over(o, k[4], out < -.010, .9)


# ---- Horns on the helmet: an iron band with rivets over its brow and over the top, and two horns in iron cups ------------------------------------------------
HORN = [((.150, .010, 1.668), .040), ((.192, .004, 1.688), .0375), ((.236, -.008, 1.722), .0315), ((.262, -.022, 1.772), .0235), ((.262, -.034, 1.818), .0145), ((.252, -.040, 1.852), .0040)]


def brow(q):
    """Above 0 under the iron band's middle line."""
    turn = np.arctan2(q[..., 0], .018 - q[..., 1])
    return q[..., 2] - np.interp(np.abs(turn), (0, .6, 1.1, 1.7, 3.15), (1.638, 1.636, 1.625, 1.600, 1.575))


def horns(p):
    q = worn_low(p)
    a = al.both(q)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    out = shell(q)
    band = np.maximum(np.abs(brow(q)) - .0165, np.abs(out - .004) - .0075)
    top = np.maximum(np.maximum(np.abs(x) - .0175 - .016 * near(y + .145, .03), np.abs(out - .0065) - .0085), 1.632 - z)
    horn = s.rope(a, HORN)
    along = (a[..., 0] - .150) * .75 + (z - 1.668) * .65
    horn = horn + .0012 * cos(along * 330) * inside(along - .12, .02)
    cup = np.maximum(s.rope(a, HORN[:2]) - .0055, a[..., 0] - .184 + .35 * (z - 1.67))
    lip = np.maximum(s.rope(a, HORN[:3]) - .0095, np.abs(a[..., 0] - .182 + .35 * (z - 1.67)) - .0055)
    rivet = np.hypot(np.hypot(((np.arctan2(x, .018 - y) / (np.pi / 9)) % 1 - .5) * .058, brow(q)), np.maximum(out - .0105, 0)) - .0062
    iron = s.blend(.003, band, top, cup, lip, rivet)
    return np.maximum(s.blend(.003, iron, horn), -shell(q, -.006))


def paint_horns(p, n, k):
    q = worn_low(p)
    a = al.both(q)
    iron, rust, bone, tip, root = k
    o = start(p, iron, .38)[:2] + (np.full(len(p), .85),)
    on = (np.abs(brow(q)) < .019) & (np.abs(np.abs(brow(q)) - .0125) < .0018) & (a[:, 0] < .175)
    o = over(o, rust, on, .6)
    along = np.clip(((a[:, 0] - .182) * .55 + (q[:, 2] - 1.668) * .9) / .19, 0, 1)
    ring = .90 + .10 * cos(along * 62)
    c = (root + (bone - root) * np.clip(along / .28, 0, 1)[:, None]) * ring[:, None]
    c = c + (tip - c) * np.clip((along - .72) / .28, 0, 1)[:, None]
    return over(o, c, (a[:, 0] > .1885 - .35 * (q[:, 2] - 1.67)) & (a[:, 0] > .165), .45, 0)


# ---- The crown, and the velvet in it -------------------------------------------------------------------------------------------------------------
POINTS = 8


def worn_crown(p):
    return s.turn(p - (0, .006, .012), (0, .02, 1.62), -11)


def round_crown(q):
    """(way round, how far out of the crown's wall)."""
    x, y, z = q[..., 0], (q[..., 1] - .020) * .905, q[..., 2]
    lean = .168 + .16 * np.maximum(z - 1.600, 0)
    return np.arctan2(x, -y), np.hypot(x, y) - lean


def tooth(turn):
    """0 between two points of the crown, 1 at a point."""
    return np.abs(((turn * POINTS / (2 * np.pi)) % 1) - .5) * 2


def crown(p):
    q = worn_crown(p)
    turn, out = round_crown(q)
    z = q[..., 2]
    high = 1.645 + .070 * np.clip(tooth(turn) * 1.12 - .06, 0, 1) ** 1.25
    wall = np.maximum(np.abs(out) - .0055, np.maximum(z - high, 1.588 - z) * .8)
    rings = [np.hypot(np.maximum(np.abs(z - h) - .0035, 0), out - .003) - r for h, r in ((1.592, .0075), (1.642, .0050))]
    step = 2 * np.pi / POINTS
    t = (turn + step / 2) % step - step / 2
    pearl = np.sqrt((t * .188) ** 2 + (out - .0) ** 2 + (z - 1.722) ** 2) - .0125
    gem = np.sqrt((t * .175 / 1.25) ** 2 + ((out - .005) * 1.5) ** 2 + ((z - 1.617) / 1.05) ** 2) - .0125
    setting = np.maximum(np.hypot(t * .175 / 1.25, z - 1.617) - .0165, np.abs(out - .004) - .0055)
    t2 = (turn % step) - step / 2
    dot = np.sqrt((t2 * .175) ** 2 + (out - .005) ** 2 + (z - 1.617) ** 2) - .0068
    return s.blend(.003, wall, *rings, pearl, setting, gem, dot)


def paint_crown(p, n, k):
    q = worn_crown(p)
    turn, out = round_crown(q)
    z, step = q[:, 2], 2 * np.pi / POINTS
    gold, deep, red, blue, white = k
    o = start(p, gold, .24)[:2] + (np.full(len(p), .80),)
    o = over(o, deep, (out < -.003), .45)
    o = over(o, deep, (np.abs(z - 1.6015) < .0018) | (np.abs(z - 1.6345) < .0018), .4)
    t = (turn + step / 2) % step - step / 2
    i = np.round(turn / step).astype(int) % 2
    jewel = (np.hypot(t * .175 / 1.25, z - 1.617) < .0128) & (out > .004)
    o = over(o, red, jewel & (i == 0), .10, 0)
    o = over(o, blue, jewel & (i == 1), .10, 0)
    shine = jewel & (np.hypot(t * .175 + .004, z - 1.6215) < .0032)
    o = over(o, white, shine, .1, 0)
    t2 = (turn % step) - step / 2
    o = over(o, white, np.sqrt((t2 * .175) ** 2 + (z - 1.617) ** 2) + 9 * (out < .002) < .0072, .2, 0)
    return over(o, white * .97, (np.sqrt((t * .188) ** 2 + (z - 1.722) ** 2) < .0135) & (z > 1.708), .2, 0)


def crown_cap(p):
    """Soft velvet in puffs that come up between the points, gathered under a button."""
    q = worn_crown(p)
    turn, _ = round_crown(q)
    x, y, z = q[..., 0], q[..., 1] - .020, q[..., 2]
    r = np.hypot(x, y * .905)
    puffs = np.abs(cos(turn * POINTS / 2 + np.pi / 2))
    out = s.ball(np.stack([x, y, np.maximum(z, 1.630)], -1), (0, 0, 1.630), (.1600, .1765, .112)) - .012 * puffs * np.clip(r / .12, 0, 1) * inside(1.645 - z, .012)
    out = out + .0018 * s.crease(p, .030) + .010 * near(r, .020) * (z > 1.7)
    button = s.ball(q, (0, .020, 1.742), (.020, .020, .012))
    return np.maximum(s.blend(.004, out, button), 1.600 - z)


def paint_cap(p, n, k):
    q = worn_crown(p)
    turn, _ = round_crown(q)
    r = np.hypot(q[:, 0], (q[:, 1] - .020) * .905)
    o = start(p, k[0] * (.80 + .20 * np.abs(cos(turn * POINTS / 2 + np.pi / 2)) ** .7)[:, None], .88)
    return over(o, k[1], (r < .0215) & (q[:, 2] > 1.735), .7)


# ---- The scarf: two turns round the neck with a knot and a short end in front; the long ends behind swing by themselves ------------------------------------------------
def turns(p):
    """(way round, out, up) of a point from the middle of the wool, which rises to the back."""
    x, y = p[..., 0], p[..., 1] - .012
    turn = np.arctan2(x, -y)
    return turn, np.hypot(x, y) - .1290, p[..., 2] - 1.3570 + .0200 * cos(turn)


def knit(u, v):
    return .0011 * cos(u * 900) * cos(v * 620 + 1.6 * np.abs((u * 900 / np.pi) % 2 - 1))


def scarf(p):
    turn, out, up = turns(p)
    wave = .0045 * sin(turn * 3 + .6) + .0035 * sin(turn * 7 + 2)
    one = np.hypot(out / 1.0, (up - .0175 - .010 * cos(turn - .8) - wave) / 1.02) - .0262
    two = np.hypot((out - .0055) / 1.0, (up + .0185 - .008 * cos(turn - .8) + wave) / 1.02) - .0275
    fold = .0032 * np.abs(sin(turn * 11 + up * 60)) ** 1.5 + .0016 * s.crease(p, .022)
    ring = s.blend(.006, one, two) + fold
    knot = s.ball(s.turn(p, (.048, -.158, 1.330), 24, 1), (.048, -.158, 1.330), (.033, .027, .030)) + .0022 * s.crease(p, .018)
    end = front_end(p)[0]
    out = s.blend(.006, ring, s.blend(.005, knot, end))
    return out + knit(turn * .15 + up, up)


def front_end(p):
    """The short end, hanging from the knot: (distance, across -1 to 1, along 0 to 1)."""
    q = s.turn(p, (.048, -.158, 1.330), -9, 1)
    t = np.clip((1.330 - q[..., 2]) / .165, 0, 1)
    wide = .019 + .017 * np.sqrt(t)
    x, y = q[..., 0] - .048, q[..., 1] + .168 + .012 * t - .010 * t * t + .0035 * cos((q[..., 0] - .048) * 150)
    fringe = .012 * inside(.90 - t, .01) * (np.abs(((x / .0115) % 1) - .5) * 2 > .55)
    d = np.maximum(np.maximum(np.abs(x) - wide, np.abs(y) - .0085), np.abs(q[..., 2] - 1.2475) - .0825) - .002
    return d + fringe, x / wide, t


def paint_scarf(p, n, k):
    turn, out, up = turns(p)
    d, x, t = front_end(p)
    o = start(p, k[0], .95)
    stripe = ((turn * 7 / np.pi + up * 9) % 2) < .62
    o = over(o, k[2], stripe)
    o = over(o, k[1], (((turn * 7 / np.pi + up * 9) % 2) > .74) & (((turn * 7 / np.pi + up * 9) % 2) < .90))
    knot = np.linalg.norm((p - (.048, -.158, 1.330)) / (.037, .033, .034), axis=-1) < 1
    o = over(o, k[0], knot)
    on = (d < .004) & (p[:, 2] < 1.318)
    return striped(over(o, k[0], on), on, t, k)


def striped(o, on, t, k):
    o = over(o, k[2], on & (np.abs(t - .52) < .085))
    o = over(o, k[1], on & (np.abs(np.abs(t - .52) - .125) < .018))
    return over(o, k[1], on & (t > .905))


# ---- The pack: a school bag with a front pocket and a mat rolled up under it; it lies on the back at y = 0 ------------------------------------------------------
LEANS = .13                                                         # the bag's top comes nearer to the back


def pack(p):
    x, y, z = p[..., 0] / 1.10, p[..., 1], p[..., 2]
    a = np.abs(x)
    slim = 1 - .55 * np.clip(z - 1.10, 0, .2)
    bag = s.box(np.stack([x / slim, y, z], -1), (0, .060, 1.085), (.132, .058, .128), .046) + .0022 * s.crease(p, .045)
    zip_ = np.abs(z - 1.150 - .020 * inside(a - .09, .02) + .45 * np.maximum(a - .10, 0)) + 9 * (y < .03)
    bag = bag + .0035 * near(zip_, .006) - .0022 * inside(zip_ - .0028, .001)
    pocket = s.box(p, (0, .119, 1.030), (.088, .030, .062), .020) + .0016 * s.crease(p, .03)
    flap = s.box(p, (0, .124, 1.068), (.092, .032, .026), .014) + .0012 * near(z - 1.046, .003)
    side = s.ball(np.stack([a, y, z], -1), (.128, .060, 1.030), (.030, .040, .058))
    mat = np.maximum(np.hypot(y - .056, z - .917) - .0430, a - .170) - .003
    spiral = np.hypot(y - .056, z - .917)
    mat = mat + .0030 * (cos(spiral * 560 + np.arctan2(z - .917, y - .056)) > .2) * (a > .168)
    straps = np.maximum(np.minimum(np.minimum(bag - .0045, np.hypot(y - .056, z - .917) - .0500), flap - .0035), np.abs(a - .066) - .0105)
    straps = np.maximum(straps, .03 - y)
    buckle = s.box(np.stack([a, y, z], -1), (.066, .1585, 1.040), (.015, .006, .0115), .003)
    loop = np.hypot(np.hypot(x / 1.5, np.maximum(z - 1.190, 0) - .024) * 1.0 - .0, y - .040)
    loop = np.hypot(np.hypot(x / 1.6, (z - 1.205)) - .021, (y - .040) * .8) - .0062
    out = s.blend(.004, s.blend(.008, bag, side), s.blend(.003, pocket, flap), mat)
    return np.minimum(s.blend(.002, out, straps, buckle), loop)


def paint_pack(p, n, k):
    x, y, z = (p / (1.10, 1, 1)).T
    a = np.abs(x)
    o = start(p, k[0], .62)
    o = over(o, k[2], (z > 1.118) & (z < 1.138) & (y > -.01), .62)
    zip_ = np.abs(z - 1.150 - .020 * inside(a - .09, .02) + .45 * np.maximum(a - .10, 0)) + 9 * (y < .03)
    o = over(o, k[4], zip_ < .0050, .6)
    o = over(o, k[1], zip_ < .0020, .3, 1)
    pocket = (a < .0935) & (z < 1.096) & (z > .966) & (y > .1215)
    o = over(o, k[1], pocket, .62)
    o = over(o, k[2], pocket & (z > 1.0405), .62)
    o = over(o, k[1], pocket & (z > 1.0405) & (np.abs(np.maximum(np.abs(a) - .084, np.abs(z - 1.068) - .0205)) < .0010), .7)
    o = over(o, k[3], (a > .1365) & (z > .95) & (z < 1.064) & (y > .015) & (y < .105), .75)
    o = over(o, k[4], (y < .006), .85)
    mat = z < .9635
    o = over(o, k[3], mat, .8)
    o = over(o, k[1], mat & (a > .1655) & (cos(np.hypot(y - .056, z - .917) * 560 + np.arctan2(z - .917, y - .056)) > .2), .8)
    o = over(o, k[1], mat & (np.abs(a - .135) < .010) & (a < .165), .8)
    strap = (np.abs(a - .066) < .0112) & (y > .028)
    o = over(o, k[4], strap, .6)
    o = over(o, k[1], (np.abs(a - .066) < .0165) & (np.abs(z - 1.040) < .0125) & (y > .154), .3, .9)
    o = over(o, k[4], (np.abs(a - .066) < .0095) & (np.abs(z - 1.040) < .0055) & (y > .154), .6, 0)
    u, v = x / .027, (z - 1.004) / .022                             # a flash on the pocket
    o = over(o, k[4], pocket & (z < 1.036) & (y > .140) & w.mark("flash", u, v), .5)
    return over(o, k[4], (z > 1.192) & (np.hypot(x / 1.6, z - 1.205) < .031) & (np.abs(y - .040) < .0095) & (np.hypot(x / 1.6, z - 1.205) > .012), .6)


# ---- Bands laid on a body --------------------------------------------------------------------------------------------------------------------------
def eased(v, times=2):
    v = np.array(v, float)
    for _ in range(times):
        v[1:-1] = v[1:-1] * .5 + (v[:-2] + v[2:]) * .25
    return v


def band(at, out, wide, thick):
    """A flat band through the points `at`; out: the way off the body at each; (points, faces), closed."""
    at, out = np.array(at, float), np.array(out, float)
    wide, thick = np.broadcast_to(wide, len(at)), np.broadcast_to(thick, len(at))
    way = np.gradient(at, axis=0)
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    out = out - way * (out * way).sum(1, keepdims=True)
    out /= np.linalg.norm(out, axis=1, keepdims=True)
    across = np.cross(way, out)
    v = np.stack([at + across * (m * wide / 2)[:, None] + out * (n * thick)[:, None] for m, n in ((-1, 0), (-1, 1), (1, 1), (1, 0))], 1).reshape(-1, 3)
    f = [(4 * i + j, 4 * i + 4 + j, 4 * i + 4 + (j + 1) % 4, 4 * i + (j + 1) % 4) for i in range(len(at) - 1) for j in range(4)]
    n = len(v)
    return v, f + [(0, 1, 2, 3), (n - 1, n - 2, n - 3, n - 4)]


def both_sides(v, f):
    return np.concatenate([v, v * (-1, 1, 1)]), f + [tuple(i + len(v) for i in q[::-1]) for q in f]


def on_shoulder(suit, x, deg, off=.003):
    """The point over the skin, seen from inside the shoulder: 0 degrees to the back, 90 up, 180 to the front; and the way there."""
    way = np.array((0, cos(np.radians(deg)), sin(np.radians(deg))))
    return np.array((x, 0, 1.17)) + way * (worn.reach(suit, (x, 0, 1.17), way).max() + off), way


def pack_straps(k):
    """A padded strap over each shoulder, and the web from it round the side to the bag's foot."""
    suit, back = k["suit"], k["back"]
    at, out = [np.array((.074, back - .012, 1.120))], [np.array((0, 1.0, .1))]
    for deg, x in ((14, .078), (32, .084), (49, .090), (66, .098), (84, .105), (102, .110), (120, .114), (138, .118), (156, .121), (174, .124)):
        p, way = on_shoulder(suit, x, deg)
        at.append(p), out.append(way)
    for z, x in ((1.120, .128), (1.075, .134)):
        d = worn.reach(suit, (x, 0, z), (0, -1, 0)).max()
        at.append(np.array((x, -d - .003, z))), out.append(np.array((0, -1.0, 0)))
    at = np.array(at)
    off = np.linalg.norm(at[1:11] - np.stack([at[1:11, 0], 0 * at[1:11, 0], 0 * at[1:11, 0] + 1.17], 1), axis=1)
    off = np.maximum(off, eased(off))
    at[1:11] = [(x, d * o[1], 1.17 + d * o[2]) for x, d, o in zip(at[1:11, 0], off, out[1:11])]
    v1, f1 = band(at, out, [.034] + [.040] * (len(at) - 2) + [.030], .013)
    side, ways = [at[-1] + (0, .004, .010)], [np.array((.3, -1, 0))]
    for deg in (46, 62, 80, 98, 116, 134):
        z = 1.060 - .075 * (deg - 40) / 100
        way = np.array((sin(np.radians(deg)), -cos(np.radians(deg)), 0))
        side.append(np.array((0, 0, z)) + way * (worn.reach(suit, (0, 0, z), way).max() + .002)), ways.append(way)
    side.append(np.array((.112, back + .020, .975))), ways.append(np.array((1.0, .2, 0)))
    v2, f2 = band(side, ways, .020, .006)
    return both_sides(np.concatenate([v1, v2]), f1 + [tuple(i + len(v1) for i in q) for q in f2])


def paint_straps(p, n, k):
    o = start(p, k[3], .8)
    return over(o, k[1], (p[:, 1] < -.05) & (np.abs(p[:, 2] - 1.096) < .012), .35, .9)


# ---- The cape: cloth that falls from the shoulders, its clasp and bands ---------------------------------------------------------------------------------------
COLUMNS, LINES, HIGH = 17, 13, 4                                    # HIGH: so many lines lie on the shoulders
FOOT, TOP = .795, 1.262


def cape(k):
    """A sheet with two sides: round the neck and over the shoulders, then straight down the back, in folds that grow."""
    suit, u = k["suit"], np.linspace(-1, 1, COLUMNS)
    rest, ways = np.zeros((LINES, COLUMNS, 3)), np.zeros((LINES, COLUMNS, 3))
    off = .009
    for i in range(HIGH):
        for j, a in enumerate(u):
            deg = 60 + 40 * abs(a) ** 1.2
            rest[i, j], ways[i, j] = on_shoulder(suit, a * (.138 + .008 * i), deg + (14 - deg) * i / (HIGH - 1), off)
    top, fall = rest[HIGH - 1, :, 2].mean(), 0.0
    for i in range(HIGH, LINES):
        v = (i - HIGH + 1) / (LINES - HIGH)
        z, half = top + (FOOT - top) * v, .162 + .068 * v ** .8
        bow = 1.9 - 1.3 * v                                         # how much the sheet bends round the back
        fall = max(fall, max(worn.reach(suit, (x, 0, z), (0, 1, 0)).max() + bow * x * x for x in np.linspace(-.13, .13, 7)) + off)       # cloth does not go in again under the shoulders
        wave = cos(u * np.pi * 3) * .6 + cos(u * np.pi * 5 + .8) * .25
        rest[i] = np.stack([u * half, fall - bow * (u * half) ** 2 + .055 * v ** 1.6 + .030 * v * wave, np.full(COLUMNS, z)], -1)
        ways[i] = (0, 1, 0)
    for _ in range(4):                                              # smooth, and out of the suit again
        rest[1:-1, 1:-1] = rest[1:-1, 1:-1] * .5 + (rest[:-2, 1:-1] + rest[2:, 1:-1] + rest[1:-1, :-2] + rest[1:-1, 2:]) * .125
        for i in range(1, HIGH + 3):
            for j in range(COLUMNS):
                q = rest[i, j]
                c = np.array((q[0], 0, 1.17 if i < HIGH else q[2]))
                d = np.linalg.norm(q - c)
                rest[i, j] = c + (q - c) / d * max(d, worn.reach(suit, c, q - c).max() + off - .003)
    way = np.cross(np.gradient(rest, axis=1), np.gradient(rest, axis=0))
    way /= np.linalg.norm(way, axis=-1, keepdims=True)
    way *= np.sign((way * (0, 1, .6)).sum(-1, keepdims=True))
    v = np.concatenate([(rest + way * .004).reshape(-1, 3), (rest - way * .003).reshape(-1, 3)])
    n, c = LINES * COLUMNS, COLUMNS
    f = []
    for i in range(LINES - 1):
        for j in range(c - 1):
            a = i * c + j
            f += [(a, a + c, a + c + 1, a + 1), (n + a, n + a + 1, n + a + c + 1, n + a + c)]
    rim = [j for j in range(c)] + [i * c + c - 1 for i in range(1, LINES)] + [(LINES - 1) * c + j for j in range(c - 2, -1, -1)] + [i * c for i in range(LINES - 2, 0, -1)]
    f += [(a, b, n + b, n + a) for a, b in zip(rim, rim[1:] + rim[:1])]
    return v, f


def paint_cape(p, n, k):
    x, y, z = p.T
    v = np.clip((TOP - z) / (TOP - FOOT), -.3, 1.05)
    o = start(p, k[0], .72)
    o = over(o, k[2], (v > .86) & (v < .93), .6)
    o = over(o, k[1], ((v > .835) & (v < .850)) | ((v > .940) & (v < .955)), .6)
    dx, dz = x / .068, (z - 1.045) / .075                           # a big flash in a ring
    r = np.hypot(x, (z - 1.045) * .92)
    o = over(o, k[1], r < .086, .6)
    o = over(o, k[3], r < .080, .6)
    o = over(o, k[0], (r < .080) & w.mark("flash", dx * .82, dz * .82), .5)
    lining = n[:, 1] < -.05
    return over(o, k[2] * .8, lining, .8)


def cape_clasp(k):
    """A band from each upper corner of the cape down to a round clasp on the chest."""
    suit, at, out = k["suit"], [], []
    for deg, x in ((84, .124), (102, .123), (120, .118), (135, .108), (149, .092), (161, .070), (171, .044), (179, .012)):
        p, way = on_shoulder(suit, x, deg, .0015)
        at.append(p), out.append(way)
    at = np.array(at)
    at[:, 1:] = np.maximum(np.abs(at[:, 1:]), np.abs(eased(at, 1)[:, 1:])) * np.sign(at[:, 1:])
    v, f = both_sides(*band(at, out, [.050, .042] + [.026] * (len(at) - 2), .007))
    c, n = at[-1] * (0, 1, 1) + (0, -.006, 0), len(v)
    rows = [c + np.array((r * sin(a), -d, r * cos(a))) for r, d in ((.031, -.006), (.031, .004), (.024, .0085)) for a in np.linspace(0, 2 * np.pi, 16, endpoint=False)]
    v = np.concatenate([v, rows, [c + (0, -.0085, 0)]])
    for i in range(2):
        f += [(n + 16 * i + j, n + 16 * i + (j + 1) % 16, n + 16 * i + 16 + (j + 1) % 16, n + 16 * i + 16 + j) for j in range(16)]
    f += [(n + 32 + j, n + 32 + (j + 1) % 16, n + 48) for j in range(16)]
    k["clasp"] = c
    return v, f


def paint_clasp(p, n, k):
    gold, deep, red, cord, white = k
    c = BASE["clasp"]
    r = np.hypot(p[:, 0] - c[0], p[:, 2] - c[2]) + 9 * (p[:, 1] > c[1] + .0075)
    o = start(p, cord, .6)
    o = over(o, gold, r < .0325, .25, .85)
    o = over(o, deep, np.abs(r - .0215) < .0014, .4, .85)
    return over(o, red, (r < .020) & w.mark("star", (p[:, 0] - c[0]) / .020, (p[:, 2] - c[2]) / .020), .2, 0)


def scarf_end(k):
    """Two long ends from the back of the neck over collar or hood and down the back."""
    cloth, v, f = k["cloth"], np.zeros((0, 3)), []
    for x, lean, long, lift in ((.022, -.10, 1.0, .004), (.052, .22, .78, .012)):
        at, ways = [np.array((x * .9, .118, 1.372))], [np.array((0, .5, 1.0))]
        for deg in (62, 44, 26, 8):
            way = np.array((0, cos(np.radians(deg)), sin(np.radians(deg))))
            at.append(np.array((x, .050, 1.290)) + way * max(np.median(worn.reach(cloth, (x, .050, 1.290), way)) + lift + .003, .092)), ways.append(way)
        far, top = at[-1][1], at[-1][2]
        for i in range(1, 7):
            z = top - .235 * long * i / 6
            far = max(far, np.median(worn.reach(cloth, (x, 0, z), (0, 1, 0))) + lift + .006)
            at.append(np.array((x + lean * (top - z), far + .030 * (i / 6) ** 1.5 + .006 * sin(i * 1.5 + x * 60), z))), ways.append(np.array((0, 1.0, .1)))
        at = np.array(at)
        at[1:-1, 1:] = (at[1:-1, 1:] * .5 + (at[:-2, 1:] + at[2:, 1:]) * .25) + (0, .003)
        q, g = band(at, ways, np.linspace(.050, .076, len(at)), .010)
        f += [tuple(i + len(v) for i in h) for h in g]
        v = np.concatenate([v, q])
    k["ends"] = [v[:44], v[44:]]
    return v, f


def paint_end(p, n, k):
    """Striped by how far along the nearest end a point is."""
    o, best, along, u = start(p, k[0], .95), np.full(len(p), 9.0), np.zeros(len(p)), np.zeros(len(p))
    for q in BASE["ends"]:
        m = q.reshape(-1, 4, 3)
        mid, across = m.mean(1), m[:, 2] - m[:, 1]
        for i in range(len(mid) - 1):
            d = mid[i + 1] - mid[i]
            t = np.clip(((p - mid[i]) @ d) / (d @ d), 0, 1)
            far = np.linalg.norm(p - mid[i] - t[:, None] * d, axis=1)
            wide = np.linalg.norm(across[i])
            side = ((p - mid[i] - t[:, None] * d) @ across[i]) / wide ** 2 * 2
            low = far - .1 * np.abs(side) * wide
            ok = low < best
            best, along, u = np.where(ok, low, best), np.where(ok, (i + t) / (len(mid) - 1), along), np.where(ok, side, u)
    on = np.ones(len(p), bool)
    t = (along - .30) / .70
    o = striped(o, on, t, k)
    o = over(o, k[2], np.abs(t - .05) < .05)
    o = over(o, k[3], (t > .92) & (np.abs(((u * 4.5) % 1) - .5) < .17))       # the fringe
    return o[0] * (.93 + .07 * cos(u * 42))[:, None] * (.95 + .05 * cos(along * 260))[:, None], o[1], o[2]


def tuck(kid):
    """The hair for under a hat, pressed in where it would come through the helmet: <kid>_hair_helmet, with the material of <kid>_hair_hat."""
    ob, new = worn.load(f"{worn.OUT}{kid}_hair_hat.glb")
    me = ob.data
    me.transform(ob.matrix_world)
    ob.parent, ob.matrix_world = None, Matrix.Identity(4)
    hang = Matrix.Translation(-rig.SINK) @ Matrix.Scale(rig.BIG, 4) @ Matrix.Translation(-rig.HEAD)
    me.transform(hang.inverted())
    at = np.array([v.co for v in me.vertices])
    first, many = at.copy(), 0
    for _ in range(12):                                             # above the hem it ends inside the shell, and under it the change dies away
        q = worn_low(at)
        over_ = (shell(q) + .016) * np.clip((.014 - hem(q)) / .014, 0, 1)
        if _ == 0:
            many = int(((shell(q) > -.004) & (hem(q) < -.006)).sum())
        way = np.stack([at[:, 0], at[:, 1] - .018, np.maximum(at[:, 2] - 1.63, 0)], -1)
        at = at - way / np.maximum(np.linalg.norm(way, axis=1, keepdims=True), 1e-6) * np.maximum(over_, 0)[:, None]
    print(f"{kid}: {many} points of the hair came through the helmet, {int(((shell(worn_low(at)) > -.004) & (hem(worn_low(at)) < -.006)).sum())} left")
    if many:
        me.vertices.foreach_set("co", at.astype(np.float32).ravel())
        me.normals_split_custom_set([(0, 0, 0)] * len(me.loops))
        me.transform(hang)
        me.update()
        al.export(f"{al.OUT}{kid}_hair_helmet.glb", [ob])
    for o in new:
        bpy.data.objects.remove(o)


# ---- Making them ---------------------------------------------------------------------------------------------------------------------------------
WOOL = CLOTH = (WHITE, PALE, MID, DARK, BLACK)
IRON = (rgb("AEB4BE"), rgb("6E737E"), rgb("F0E2C0"), rgb("4A3B30"), rgb("B99A6B"))
GOLD = (rgb("FFC93A"), rgb("C98A1C"), rgb("E8213A"), rgb("2A6CE0"), rgb("FFFFFF"))
CLASP = (rgb("FFC93A"), rgb("C98A1C"), rgb("E8213A"), rgb("B98A2A"), rgb("FFFFFF"))
# name: (shape, low, high, grid, triangles, colours' painter, colours, pixels)
HEAD = {
    "helmet": (helmet, (-.20, -.26, 1.43), (.20, .23, 1.81), .0050, 1440, paint_helmet, CLOTH, 1024),
    "horns": (horns, (-.30, -.21, 1.52), (.30, .24, 1.88), .0045, 1440, paint_horns, IRON, 1024),
    "crown": (crown, (-.22, -.22, 1.54), (.22, .25, 1.79), .0036, 1120, paint_crown, GOLD, 1024),
    "crown_cap": (crown_cap, (-.20, -.21, 1.55), (.20, .24, 1.80), .0055, 360, paint_cap, CLOTH, 512),
}
BODY = ("scarf", "scarf_end", "pack", "cape", "cape_clasp")
GLOW = {"helmet", "scarf", "scarf_end", "pack", "cape"}             # in black the marks shine faintly, as on the hats
BASE = {}                                                           # the kid the textures are made on
ONLY = os.environ.get("GEAR", "").split()


def looks(name, colours):
    out = {f"gear_{name}": (colours, 0)}
    if name in GLOW:
        out[f"gear_{name}_glow"] = (tuple(np.full(3, q) for q in (0, .30, .85, .45, .25)), 1)
    return out


def measure(kid, moves):
    """What the gear has to know of a kid."""
    body = worn.skin(kid)
    suit, cloth = worn.clothes(body)
    k = {"kid": kid, "suit": worn.trees(suit, moves, "Spine1"), "cloth": worn.trees(cloth, moves, "Neck")}
    k["back"] = max(worn.reach(k["suit"], (x, 0, z), (0, 1, 0)).max() for x in (-.11, -.05, 0, .05, .11) for z in (.97, 1.02, 1.07, 1.12)) - .004
    return k


def head_gear(name):
    f, low, high, grid, triangles, colours, k, size = HEAD[name]
    ob = s.mesh(name, f, low, high, grid, triangles, even=True)
    s.unfold(ob, f)
    bake.lay_out([ob], {name: 1.0}, .005)
    bake.bake([ob], {name: f}, {name: colours}, looks(name, k), al.ART, f"gear_{name}", size, .5, bleed=12)
    ob.data.transform(Matrix.Translation(-rig.SINK) @ Matrix.Scale(rig.BIG, 4) @ Matrix.Translation(-rig.HEAD))
    print(f"{name}: {al.count(ob)} triangles")
    al.export(f"{al.OUT}gear_{name}.glb", [ob])


def sheet(name, v, f):
    ob = al.made_of(name, [tuple(q) for q in v], f)
    if not s.outward(ob.data):
        ob.data.flip_normals()
    al.only_triangles(ob)
    ob.data.set_sharp_from_angle(angle=math.radians(62))
    return ob


def body_gear(name, kids):
    """Made and painted on the first kid, then laid on the others: [(object, how its points lie on a kid)]."""
    made, shapes, paints = [], {}, {}
    if name == "scarf":
        ob = s.mesh(name, scarf, (-.20, -.22, 1.14), (.20, .20, 1.45), .0050, 1060, even=False)
        s.unfold(ob, scarf)
        rest = np.array([v.co for v in ob.data.vertices])
        made.append((ob, lambda k: wider(rest, k)))
        shapes[name], paints[name], colours, zero, size = scarf, paint_scarf, WOOL, ZERO["neck"], 1024
    elif name == "pack":
        b = kids[0]["back"]
        own = lambda p: np.stack([p[..., 0], p[..., 1] - b + LEANS * (p[..., 2] - 1.03), p[..., 2]], -1)
        f = lambda p: pack(own(p))
        ob = s.mesh(name, f, (-.20, b - .03, .84), (.20, b + .20, 1.26), .0052, 1080, even=True)
        s.unfold(ob, f)
        rest = np.array([v.co for v in ob.data.vertices])
        made += [(ob, lambda k: rest + (0, k["back"] - b, 0)), (sheet("straps", *pack_straps(kids[0])), lambda k: pack_straps(k)[0])]
        shapes[name], paints[name], paints["straps"] = f, lambda p, n, k: paint_pack(own(p), n, k), paint_straps
        colours, zero, size = CLOTH, ZERO["torso"], 1024
    else:
        make, paint, colours, zero, size = {"cape": (cape, paint_cape, CLOTH, PIVOT["cape"], 1024), "cape_clasp": (cape_clasp, paint_clasp, CLASP, ZERO["torso"], 512),
                                            "scarf_end": (scarf_end, paint_end, WOOL, PIVOT["scarf_end"], 512)}[name]
        ob = sheet(name, *make(kids[0]))
        BASE.update({q: kids[0][q] for q in ("clasp", "ends") if q in kids[0]})
        made.append((ob, lambda k: make(k)[0]))
        paints[name] = paint
    bake.lay_out([ob for ob, _ in made], {ob.name: 1.0 for ob, _ in made}, .006)
    bake.bake([ob for ob, _ in made], shapes, paints, looks(name, colours), al.ART, f"gear_{name}", size, .45, bleed=12)
    for k in kids:
        new = []
        for ob, lay in made:
            o = ob.copy()
            o.data = ob.data.copy()
            bpy.context.scene.collection.objects.link(o)
            o.data.vertices.foreach_set("co", (lay(k) - np.array(zero)).astype(np.float32).ravel())
            o.data.update()
            new.append(o)
        s.alone(new[0])
        for o in new:
            o.select_set(True)
        if len(new) > 1:
            bpy.ops.object.join()
        o = bpy.context.view_layer.objects.active
        o.name = name
        if k is kids[0]:
            print(f"{name}: {al.count(o)} triangles")
        al.export(f"{al.OUT}{k['kid']}_{name}.glb", [o])
        bpy.data.objects.remove(o)


def wider(rest, k):
    """The scarf round Phil's own scarf: his neck is wider with it."""
    return rest if k["kid"] != "phil" else (rest - (0, .012, 1.355)) * (1.13, 1.13, 1.12) + (0, .010, 1.352)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in HEAD:
        if not ONLY or name in ONLY:
            head_gear(name)
    if not ONLY or "helmet" in ONLY:
        for kid in worn.KIDS:
            tuck(kid)
    todo = [n for n in BODY if not ONLY or n in ONLY]
    if todo:
        moves = worn.moves(RIDING)
        everyone = [measure(kid, moves) for kid in ("mel", *(q for q in worn.KIDS if q != "mel"))]
        for name in todo:
            body_gear(name, everyone)
