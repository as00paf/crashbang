"""Coco (CB-40), the Wildcard Rebel: hot pink trousers, a black jacket with pins and lime shards, black knee pads, a mass of brown curls under a black hat with patches, gold hoops. Alex's skeleton, gloves and boots.
  bash Tools/models/build.sh rider coco"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s
import wear as w
from mel import lower
from wear import inside, near, over, rgb, start

PINK, BLACK, LIME, GOLD, ROSE = rgb("FF66B2"), rgb("35353D"), rgb("A4E03A"), rgb("EBB444"), rgb("F2A8A0")
LOOK = al.ALEX | dict(main=PINK, second=BLACK, third=LIME, dark=rgb("2B2B30"), skin=rgb("D08C5C"), hair=rgb("9C6138"), belt=rgb("1E1E22"), neck=rgb("3E4A3C"), knit=rgb("3A3A42"), rag=rgb("B048B8"), patch=(GOLD, ROSE, GOLD), ink=rgb("5A3A20"))
LOOK["boot"] = LOOK | dict(main=rgb("3C3C44"), dark=rgb("26262B"), white=LIME, felt=PINK)
PALE = LOOK | dict(knit=rgb("FFFFFF"), rag=rgb("9A9A9A"), patch=(rgb("B4B4B4"),) * 3, ink=rgb("5A5A5A"))
GLOW = LOOK | dict(knit=rgb("000000"), rag=rgb("7A7A7A"), patch=(rgb("FFFFFF"),) * 3, ink=rgb("000000"))
PATCHES = (("arm", .300, .004, .030, .030, 6, rgb("4A4A54"), "swirl", LIME), ("arm", -.300, .004, .030, .030, -6, rgb("4A4A54"), "star", PINK))
PINS = ((-.078, 1.222, .022, LIME, "swirl", BLACK), (-.126, 1.172, .019, ROSE, "star", rgb("8A3050")), (.070, 1.226, .020, rgb("E07A5A"), "peak", rgb("FFE0A0")), (.118, 1.182, .021, ROSE, "gear", BLACK), (.082, 1.145, .017, LIME, "cross", BLACK),
        (-.080, 1.140, .017, PINK, "flash", rgb("FFE0A0")))
SHARDS = (((-.150, 1.118), (-.085, 1.096), (-.118, 1.040)), ((.060, 1.096), (.140, 1.112), (.098, 1.030)), ((.020, 1.070), (.052, 1.085), (.030, 1.010)),
          ((.060, .428), (.138, .444), (.088, .372)), ((-.140, .440), (-.070, .424), (-.120, .368)), ((.066, .556), (.142, .528), (.128, .604)), ((-.056, .530), (-.132, .552), (-.084, .612)), ((.045, .500), (.080, .512), (.058, .462)))
SUIT = dict(chest=.98, waist=.95, hips=1.05, arm=.97, leg=1.02, belly=.99, puff=.8, slope=.34, point=1.060, lines=(0.0,), bands=(.420, .545), knee=(.405, .550), patches=PATCHES, badges=tuple(q[:3] for q in PINS))


def shard(x, z, q):
    """Inside a triangle."""
    d = [(b[0] - a[0]) * (z - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(q, (*q[1:], q[0]))]
    return np.all([v > 0 for v in d], 0) | np.all([v < 0 for v in d], 0)


def paint_suit(p, n, k):
    x, y, z = p.T
    a, ahead = np.abs(x), y < .02
    o = start(p, k["main"])
    v = w.chevron(a, z, SUIT["slope"], SUIT["point"]) + .012 * np.sign(np.sin(x * 62))                      # a torn edge
    o = over(o, k["second"], (a < .2) & (v > 0) & (z > .95), .55)
    o = over(o, k["second"], (a >= .2) & (a < .420) & (z > 1.1), .55)
    o = over(o, k["third"], (a >= .420) & (a < .434) & (z > 1.1))
    o = over(o, k["second"], (a > .545) & (z > 1.1), .55)
    o = over(o, k["second"], z < .340, .55)
    o = over(o, k["second"], (np.abs(z - .478 + .010 * np.sign(np.sin(x * 74))) < .068) & (y < .02), .55)
    for q in SHARDS:
        o = over(o, k["third"], ahead & shard(x, z, q))
    o = over(o, k["belt"], np.abs(z - .905) < .0225, .5)
    round_ = np.arctan2(x, -y) * .14
    o = over(o, w.STEEL, np.hypot((round_ % .030) - .015, z - .905) < .0052, .3, 1)
    o = w.buckled(o, p, rgb("B9BAC2"))
    o = w.zipped(o, p, k["second"] * .6)
    return w.pins(w.patched(o, p, PATCHES), p, PINS)


def paint_glove(p, n, k):
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    o = start(p, k["second"], .6)
    o = over(o, k["main"], (a > .700) & (a < .752) & (z > 1.250) & (np.abs(y) < .040))
    o = over(o, k["skin"], (a > .806) | (y < -.078), .56)            # the finger tips are bare
    return over(o, k["third"], np.abs(a - .668) < .010)


def paint_collar(p, n, k):
    o = over(start(p, k["second"], .55), k["main"], np.hypot(p[:, 0], p[:, 1] - .008) < .104 + .28 * np.clip(p[:, 2] - 1.30, 0, .1), .6)
    return over(o, k["main"], p[:, 2] > 1.372, .6)


# ---- Curls down to the shoulders -------------------------------------------------------------------------------------------------------------------------
KID = fc.KIDS["coco"]
FRONT = lambda z: 1.18 - .30 * np.clip((1.47 - z) / .08, 0, 1) + .0 * z
ROWS = ((1.625, .020), (1.592, .034), (1.558, .048), (1.522, .060), (1.486, .070), (1.450, .074), (1.414, .066), (1.382, .050))
MASS = w.ringlets(FRONT, ROWS)
MASS += [(w.outside(m * (a + .05 * (i % 2)), z, off, KID), k, np.array((m * .55, -.7, .35))) for m in (1, -1) for i, (a, z, off, k) in enumerate(     # beside the face, over the ears
    ((1.10, 1.600, .012, .80), (1.16, 1.566, .022, .92), (1.20, 1.530, .026, .95), (1.16, 1.494, .030, 1.0), (1.10, 1.458, .036, 1.0), (1.02, 1.424, .046, 1.05), (.98, 1.392, .052, .95),
     (1.40, 1.580, .024, 1.0), (1.42, 1.540, .034, 1.0), (1.40, 1.500, .040, 1.05), (1.36, 1.460, .048, 1.05), (1.32, 1.420, .056, 1.05)))]
CROWN = al.tufts((0, .014, 1.592), (.128, .142, .126), (.030, .020, .052), al.scalp(300, lambda v: .30 + .26 * max(0, -v[1]) - .45 * max(0, v[1])))


def core(p):
    """The dark inside of the mass, so that no gap shows between the curls."""
    turn, z = w.way_round(p), p[..., 2]
    out = s.stack(p, [(1.372, .140, .100, .140, .018), (1.410, .176, .120, .172, .018), (1.455, .188, .125, .180, .018), (1.520, .178, .130, .172, .018), (1.590, .150, .134, .158, .016), (1.640, .120, .124, .134, .014)], 2)
    return s.carve(.02, out, (np.abs(turn) - 1.42) * .15)


def curly(p, hat=False):
    out = s.blend(.004, core(p), al.curls(p, MASS, .0300, .0100))
    if hat:
        temple = [(w.outside(m * a, z, .004, KID), .62, np.array((m * .8, -.5, .2))) for m in (1, -1) for a, z in ((.72, 1.622), (.92, 1.600), (1.04, 1.570), (1.10, 1.538))]
        out = s.blend(.003, out, al.curls(p, temple, .0270, .0090))
        out = w.neck_free(p, out, .104)
        return np.maximum(out, lower(lambda q: al.in_hat(q)[..., 2] - 1.625)(p))
    cap = s.ball(p, (0, .018, 1.612), (.130, .145, .150)) + 9 * (z_low(p) > 0)
    return w.neck_free(p, s.blend(.004, out, cap, al.curls(p, CROWN, .0285, .0095)), .104)


def z_low(p):
    return 1.628 - .6 * np.clip(p[..., 1] + .02, 0, .2) - p[..., 2]


# ---- A black hat with a broad turned-up edge, sewn-on patches, and rags of purple on its crown ---------------------------------------------------------------
STITCHED = ((-.62, 1.612, .032, .0215, 7), (0.0, 1.614, .031, .0230, -3), (.62, 1.612, .032, .0215, -8))     # way round, height, half width, half height, degrees
RAGS = ((-.55, 1.712, .030, .022, 24), (.50, 1.722, .034, .014, -38), (2.4, 1.705, .034, .024, 15))


def on_hat(q, at):
    """The distance to a patch's edge, and the place on it."""
    turn, high, wide, tall, deg = at
    t = np.arctan2(q[..., 0], .02 - q[..., 1]) - turn
    u, v = (t + np.pi) % (2 * np.pi) - np.pi, q[..., 2] - high
    u = u * .172
    co, si = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    u, v = u * co + v * si, v * co - u * si
    return np.maximum(np.abs(u) - wide, np.abs(v) - tall), u / wide, v / tall


def hat(p):
    q = al.in_hat(p)
    ang, z = np.arctan2(q[..., 0], q[..., 1] - .02), q[..., 2]
    top = np.maximum(s.blend(.06, w.dome(q), s.ball(q, (.012, .050, 1.735), (.116, .118, .082))), 1.590 - z)
    top = top + .0012 * np.cos(ang * 118) * np.cos(z * 440) + .0035 * s.crease(p, .05) * inside(1.69 - z, .02)
    brim = w.brim_of(q, 1.612, .040, thick=.013) + .0016 * np.abs(np.sin(ang * 60)) ** .7
    for at in STITCHED:
        brim = brim - .0026 * inside(on_hat(q, at)[0], .0012)
    for at in RAGS:
        top = top - .0022 * inside(on_hat(q, at)[0], .0012)
    hollow = s.ball(q, (0, .020, 1.580), (.137, .153, .170))
    return np.maximum(s.blend(.006, top, brim), np.where(z < 1.72, -hollow, -9))


def paint_hat(p, n, k):
    q = al.in_hat(p)
    o = start(p, k["knit"], al.SHELL)
    o = over(o, k["knit"] * .78, np.abs(q[:, 2] - 1.656) < .003)
    for at in RAGS:
        d, u, v = on_hat(q, at)
        o = over(over(o, k["rag"], d < 0, .7), k["rag"] * .55, (d < 0) & ((d > -.0022) | (np.abs(u + .4 * v) < .05)), .8)
    for at, c in zip(STITCHED, k["patch"]):
        d, u, v = on_hat(q, at)
        o = over(over(o, c, d < 0, .7), c * .6, (d < 0) & (d > -.0024))
        o = over(o, k["ink"], (d < -.006) & w.mark("blocks", u * 1.2, v * 1.25))
    return o


PARTS = al.PARTS | {
    "suit": (w.suit(**SUIT), (-.72, -.24, .22), (.72, .24, 1.36), .0055, 3560, False, None, paint_suit, al.move_suit, 1.1),
    "collar": (w.collar((1.368, 1.394), (.100, .130), .100), (-.16, -.16, 1.24), (.16, .18, 1.43), .0045, 420, False, None, paint_collar, w.move_collar, .8),
    "gaiter": (*al.PARTS["gaiter"][:7], lambda p, n, k: start(p, k["neck"], .8), *al.PARTS["gaiter"][8:]),
    "glove": (*al.PARTS["glove"][:7], paint_glove, *al.PARTS["glove"][8:]),
    "boot": (*al.PARTS["boot"][:7], lambda p, n, k: al.paint_boot(p, n, k["boot"]), *al.PARTS["boot"][8:]),
}
del PARTS["hood"]
ON_HEAD = {
    "hair": (curly, (-.26, -.24, 1.32), (.26, .28, 1.84), .0055, 2500, al.paint_hair, 1024),
    "hair_hat": (lambda p: curly(p, True), (-.26, -.24, 1.32), (.26, .28, 1.72), .0055, 1480, al.paint_hair, 1024),
    "hat": (lower(hat), (-.22, -.23, 1.50), (.22, .29, 1.90), .0055, 700, lower(paint_hat), 1024),
}
HOOPS = (w.earrings(.0165, .0032, (-1, 1), 65, (-.012, -.062, -.004)), lambda p, n, k: start(p, rgb("F0BE4A"), .22)[:2] + (np.ones(len(p)),), lambda v: {"Head": 1.0}, 1.0)

if __name__ == "__main__":
    al.build("coco", {"coco": (LOOK, 0)}, PARTS, ON_HEAD, {"hat": {"coco_hat_pale": (PALE, 0), "coco_hat_glow": (GLOW, 1)}}, extra=(HOOPS,))
