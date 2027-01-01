"""What the kids after Alex wear (CB-37), for mel.py, tina.py, dave.py, gab.py, fred.py, coco.py: a suit cut by numbers, stand-up collars, long hair, tousled hair and curls, ski goggles, a knitted hat, earrings, sewn-on patches, a tool belt. The body, face, gloves,
boots and the building are Alex's (alex.py). Places are those of alex.py: T-pose, metres, facing -Y, the head at its first size."""
import math
import os
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import face as fc
import shape as s

sin, cos, near, seam, inside, over, start, rgb = np.sin, np.cos, s.near, s.seam, s.inside, al.over, al.start, al.rgb
STEEL = rgb("C9C9CF")


# ---- The suit ----------------------------------------------------------------------------------------------------------------------------
def suit(chest=1, waist=1, hips=1, arm=1, leg=1, belly=1, puff=1, slope=.40, point=1.105, lines=(.036, -.036), bands=al.BANDS, knee=al.KNEE, pockets=(), slashes=(), badges=(), front="zip", buckle=True, patches=(), pouches=()):
    """The shape of a suit. Girths are times Alex's; puff: how padded and crumpled; slope, point: the V on the chest; lines, bands, knee: where it is sewn; pockets (chest) and slashes (hips):
    lines (x, z, x, z); front: zip or placket; patches: see patch(); pouches on the belt: (way round from the front in radians, half width, half height, how far under the belt)."""
    def f(p):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        a, q, ahead = np.abs(x), al.both(p), inside(y + .02, .02)
        body = lambda rows, k: s.stack(p, [(h, w * n, fr * n * m, b * n) for (h, w, fr, b), n, m in zip(rows, *k)], 2.35)
        torso = body([(0.905, .152, .116, .122), (0.935, .176, .138, .140), (0.985, .194, .156, .154), (1.06, .200, .163, .158), (1.15, .198, .156, .152), (1.22, .178, .132, .140), (1.27, .135, .104, .118),
                      (1.315, .088, .078, .093)], ((waist, waist, waist, (waist + chest) / 2, chest, chest, chest, 1), (1, belly, belly, belly, 1, 1, 1, 1)))
        low = body([(0.70, .150, .122, .132), (0.76, .170, .136, .152), (0.83, .170, .134, .148), (0.885, .156, .120, .127), (0.905, .152, .116, .122)], ((hips, hips, hips, waist, waist), (1, 1, 1, 1, 1)))
        r = lambda n, k: n * k
        legs = s.rope(q, [((.092, .005, .76), r(.100, leg)), ((.098, 0, .62), r(.101, leg)), ((.099, -.004, .47), r(.090, leg)), ((.098, .003, .385), r(.090, (leg + 1) / 2)), ((.096, .008, .345), .092), ((.095, .010, .315), .072),
                          ((.095, .010, .275), .058)], (1, 1.08, 1))
        arms = s.rope(q, [((.10, 0, 1.225), .098 * chest), ((.19, 0, 1.24), r(.100, arm)), ((.30, 0, 1.248), r(.095, arm)), ((.425, 0, 1.25), r(.084, arm)), ((.53, 0, 1.25), r(.090, (arm + 1) / 2)), ((.590, 0, 1.25), .080),
                          ((.604, 0, 1.25), .046)])
        round_arm, round_leg, round_body = np.arctan2(z - 1.25, y) * .09, np.arctan2(a - .096, y) * .09, np.arctan2(x, y) * .15
        for at in (.196, *bands):
            arms = arms + seam(a - at, round_arm, .0035 * puff)
        bends = near(a - .425, .06) + .7 * near(a - .60, .05) + .8 * near(a - .20, .05)
        arms = arms + puff * ((.0030 + .0045 * bends) * s.crease(p * (1.0, .55, .55), .034) + .0022 * s.crease(p, .019) * bends)
        legs = legs + near(z - .335, .025) * .0045 * np.abs(sin(round_leg * 95)) ** 1.5 + puff * (.0030 + .0045 * near(z - .45, .07) + .004 * near(z - .69, .06)) * s.crease(p * (.55, .55, 1.0), .036)
        if knee:
            k = np.minimum(np.minimum(z - knee[0], knee[1] - z), .02 - y)
            legs = legs - .0045 * inside(-k, .003) + seam(k, round_leg + z, .0015)
        legs = s.carve(.02, np.maximum(legs, .262 - z), np.maximum(a - .009, z - .665))
        seat = s.ball(q, (.078, .055, .765), (.088 * hips, .094, .094))
        low = s.blend(.04, s.blend(.05, low, legs), seat) + puff * .0022 * s.crease(p, .05) + seam(x + (z > .88) * 9, z, .003) * inside(z - .86)
        low = np.where(z > .905, 9, low)
        torso = torso + puff * ((.0028 + .004 * near(z - .97, .035)) * s.crease(p, .042)) + .003 * near(z - .955, .03) * np.abs(sin(round_body * 85)) ** 1.5
        v = chevron(a, z, slope, point)
        for at in lines:
            torso = torso + seam(v - at, a, .0035 * puff) * inside(a - .19, .01) * inside(.95 - z, .01)
        out = s.blend(.012, low, s.blend(.06, torso, arms))
        belt = s.stack(p, [(h, .160 * waist, .125 * waist, .131 * waist) for h in (.880, .905, .930)], 2.4)
        out = s.blend(.005, out, np.maximum(belt - .004, np.abs(z - .905) - .021))
        if buckle:
            out = np.minimum(out, s.box(p, (0, -.127 * waist - .004, .905), (.034, .008, .025), .005))
        if front == "zip":
            d = np.abs(x) + 9 * (y > 0) + 9 * (z < .93)
            out = out + .0030 * near(d, .010) - .0024 * inside(d - .0035, .001) - .0010 * near(d, .0022) * (1 + cos(z * 1500))
        else:
            out = s.blend(.006, out, np.maximum(np.maximum(np.maximum(torso, y) - .008, np.abs(x) - .023), .93 - z))
        for x0, z0, x1, z1 in pockets:
            d, t = al.line(a, z, x0, z0, x1, z1)
            out = out - .0040 * inside(d - .0085) * ahead + .0022 * near(d, .0014) * ahead
        for x0, z0, x1, z1 in slashes:
            d, t = al.line(a, z, x0, z0, x1, z1)
            out = out - .0030 * inside(d - .0085) * ahead + .0020 * near(d, .0016) * ahead
        for bx, bz, br in badges:
            out = out - .0035 * inside(np.hypot(x - bx, z - bz) - br, .0012) * ahead * inside(1.0 - z)
        for q in patches:
            d, _, _ = patch(p, q)
            out = out - .0028 * inside(d, .0012) + .0010 * near(d + .0035, .0009)
        for turn, wide, high, low_ in pouches:
            out = s.blend(.004, out, pouch(p, turn, wide, high, low_, waist))
        return out
    return f


def pouch(p, turn, wide, high, low, waist=1):
    """A bag with a flap on the belt."""
    q = p - np.array((sin(turn) * .166 * waist, -cos(turn) * .134 * waist, .905 - low))
    u, v, z = q[..., 0] * cos(turn) + q[..., 1] * sin(turn), q[..., 0] * sin(turn) - q[..., 1] * cos(turn), q[..., 2]
    bag = s.box(np.stack([u, v, z], -1), (0, 0, 0), (wide, .019, high), .008)
    return bag - .0022 * inside(high * .15 - z, .0015) - .0030 * inside(np.hypot(u, z - high * .15) - .0055, .001) + .0012 * s.crease(p, .02)


def patch(p, q):
    """A sewn-on patch q = (where, u, v, half width, half height, degrees, colour, mark[, its colour]); where: "front" (u: x, v: z) or "arm" (the outside of a sleeve, u: x, v: y).
    The distance to its edge (below 0 on it) and the place on it, -1 to 1 each way."""
    where, a, b, wide, high, deg = q[:6]
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    u, v = (x - a, z - b) if where == "front" else (x - a, y - b)
    off = (y > -.01) | (np.abs(x) > .19) | (z > 1.27) if where == "front" else (z < 1.262)
    co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    u, v = u * co + v * si, v * co - u * si
    d = np.maximum(np.abs(u) - wide, np.abs(v) - high)
    corner = np.hypot(np.maximum(np.abs(u) - wide + .006, 0), np.maximum(np.abs(v) - high + .006, 0)) - .006
    return np.maximum(d, corner) + 9 * off, u / wide, v / high


def mark(kind, u, v):
    """A drawing on a patch: where its colour goes. No writing, nobody's sign."""
    r, t = np.hypot(u, v), np.arctan2(u, v)
    if kind == "gear":
        return (r < .62 + .13 * (cos(t * 8) > 0)) & (r > .25)
    if kind == "star":
        return r < .78 * (.62 + .38 * cos(t * 5))
    if kind == "flash":
        return (np.abs(u - .28 * np.sign(v) * (1 - np.abs(v)) + .1 * v) < .26 * (1.05 - np.abs(v))) & (np.abs(v) < .9)
    if kind == "wave":
        return np.abs(((v - .25 * sin(u * 6)) * 1.6) % 1 - .5) < .22
    if kind == "peak":
        return v < .45 - 1.3 * np.abs(u + .1)
    if kind == "cross":
        return (np.minimum(np.abs(u), np.abs(v)) < .20) & (r < .8)
    if kind == "swirl":
        return (np.abs((r * 1.9 - t / 6.283) % 1 - .5) < .22) & (r < .85)
    if kind == "blocks":                                            # little squares in a pattern of its own
        i, j = np.floor((u + 1) * 3.5), np.floor((v + 1) * 2.5)
        return (((i * 5 + j * 3 + i * j) % 4) < 2) & (((u + 1) * 3.5) % 1 < .78) & (((v + 1) * 2.5) % 1 < .78) & (np.abs(u) < .84) & (np.abs(v) < .78)
    return np.zeros(np.shape(u), bool)


def patched(o, p, patches):
    """Paints them: a darker sewn edge with pale stitches, and the mark."""
    for q in patches:
        d, u, v = patch(p, q)
        colour, kind = q[6], q[7]
        o = over(o, colour, d < 0, .7)
        o = over(o, colour * .55, (d < 0) & (d > -.0024), .8)
        o = over(o, colour * .6 + .4, (np.abs(d + .0046) < .0008) & (cos((u * q[3] + v * q[4]) * 1500) > 0))
        o = over(o, q[8] if len(q) > 8 else colour * .42, (d < -.0065) & mark(kind, u * 1.25, v * 1.25))
    return o


def pins(o, p, buttons):
    """Round enamel buttons: (x, z, radius, colour, mark, its colour)."""
    x, y, z = p.T
    for bx, bz, br, colour, kind, other in buttons:
        r, on = np.hypot(x - bx, z - bz), (y < 0) & (z > 1.0)
        o = over(o, STEEL, on & (r < br), .3, 1)
        o = over(o, colour, on & (r < br - .0024), .25, 0)
        o = over(o, other, on & (r < br - .004) & mark(kind, (x - bx) / br * 1.15, (z - bz) / br * 1.15), .25, 0)
    return o


def pouched(o, p, pouches, k, waist=1):
    for turn, wide, high, low in pouches:
        d = pouch(p, turn, wide, high, low, waist)
        q = p - np.array((sin(turn) * .166 * waist, -cos(turn) * .134 * waist, .905 - low))
        u, z = q[:, 0] * cos(turn) + q[:, 1] * sin(turn), q[:, 2]
        on = (d < .0025) & (np.abs(u) < wide + .002) & (q[:, 0] * sin(turn) - q[:, 1] * cos(turn) > -.012)
        o = over(o, k, on, .6)
        o = over(o, k * .55, on & (np.abs(z - high * .15) < .0016))
        o = over(o, STEEL, on & (np.hypot(u, z - high * .15) < .0055), .3, 1)
    return o


def chevron(a, z, slope, point):
    return z - point - slope * np.minimum(a, .2)


def flake(o, dx, dz, on, k, r):
    """A snowflake as wide as r, for badges."""
    n, d = np.hypot(dx, dz), np.abs(sin(np.arctan2(dz, dx) * 3)) * np.hypot(dx, dz)
    return over(o, k, on & (n < r) & ((d < .13 * r)))


def zipped(o, p, k, low=.93):
    d = np.abs(p[:, 0]) + 9 * (p[:, 1] > 0) + 9 * (p[:, 2] < low)
    return over(over(o, k, d < .0045, .5), STEEL, d < .0018, .35, 1)


def buckled(o, p, k):
    on = (np.abs(p[:, 0]) < .0345) & (np.abs(p[:, 2] - .905) < .0255) & (p[:, 1] < -.10)
    return over(o, k, on, .35)


# ---- Collars: a band round the neck, open in front ----------------------------------------------------------------------------------------
def collar(top=(1.372, 1.395), wide=(.098, .112), split=0.0, low=1.262):
    """top: height in front and behind; wide: how far from the neck at its foot and at its edge; split: how far apart its ends are at the top."""
    def f(p):
        x, y, z = p[..., 0], p[..., 1] - .008, p[..., 2]
        t = np.clip((z - low) / .11, 0, 1.2)
        r = wide[0] + (wide[1] - wide[0]) * t
        high = top[0] + (top[1] - top[0]) * inside(-y, .03)
        out = np.abs(np.hypot(x, y * 1.02) - r) - .0095
        k = np.maximum(np.maximum(out, z - high), low - z)
        k = np.where(k > -.004, k, k)
        if split:
            k = np.maximum(k, (split * t ** 1.2 - np.abs(x)) * .8 - 9 * (y > 0))
        else:
            d = np.abs(x) + 9 * (y > 0)
            k = k + .0030 * near(d, .010) - .0020 * inside(d - .0035, .001)
        return k + .0012 * s.crease(p, .03) + .0014 * near(z - high + .010, .0016)
    return f


def move_collar(v):
    t = .55 * al.step(1.30, 1.40, v.z)
    return {"Spine2": 1 - t, "Neck": t}


# ---- What goes round the head: a hem drawn as a line over the way round ------------------------------------------------------------------------------
def below(turn, z, points, r=.14):
    """Above 0 under the line through (the way round: 0 in front, + to the kid's left, radians; height), the distance to it."""
    s_, best, under = turn * r, np.full(z.shape, 9.0), np.zeros(z.shape)
    q = [(a * r, h) for a, h in points]
    for (a, h), (b, k) in zip(q, q[1:]):
        best = np.minimum(best, al.line(s_, z, a, h, b, k)[0])
    line = np.interp(s_, [a for a, _ in q], [h for _, h in q])
    return np.where(z < line, best, -best)


def both_ways(points):
    """A line drawn on one side, for both."""
    return [(-a, h) for a, h in points[::-1]] + [q for q in points if q[0] > 0]


def way_round(p, y=.014):
    return np.arctan2(p[..., 0], y - p[..., 1])


def skull(p, grow=0, high=0):
    return s.ball(p, (0, .014, 1.590), (.130 + grow, .147 + grow, .125 + grow + high))


def neck_free(p, out, r=.092, top=1.49):
    """Hollow round the neck, so that the inside shows from below."""
    return s.carve(.01, out, s.rope(p, [((0, .006, 1.30), r), ((0, .006, top - r), r)]))


def brim_of(q, z, high=.024, out=0.0, thick=.010):
    """The turned-up edge of a knitted hat, in the hat's own turn (al.in_hat)."""
    return s.stack(q, [(z - high, .150 + out, .165 + out, .165 + out, .02), (z - high * .6, .158 + thick * .8 + out, .173 + thick * .8 + out, .173 + thick * .8 + out, .02),
                       (z, .160 + thick + out, .175 + thick + out, .175 + thick + out, .02), (z + high * .6, .157 + thick * .8 + out, .172 + thick * .8 + out, .172 + thick * .8 + out, .02),
                       (z + high, .150 + out, .165 + out, .165 + out, .02)], 2)


def dome(q):
    return s.ball(q, (0, .020, 1.618), (.150, .166, .160))


def beanie(fluffy=True, pom=.060):
    """A knitted hat like Alex's; fluffy: with a turned-up edge of fleece."""
    def f(p):
        q = al.in_hat(p)
        ang, z = np.arctan2(q[..., 0], q[..., 1] - .02), q[..., 2]
        top = np.maximum(dome(q), 1.590 - z) + .0016 * cos(ang * 118) * cos(z * 440 + 1.6 * np.abs(((ang * 59 / np.pi) % 1) - .5)) * inside(z - 1.768, .004)
        brim = brim_of(q, 1.612, .040, thick=.011)
        brim = brim + (.0020 * s.noise(q, .0040) + .0022 * s.noise(q, .012) if fluffy else .0036 * np.abs(sin(ang * 48)) ** .7)
        ball = s.ball(q, (0, .020, 1.772 + pom * .8), pom) + .0035 * s.noise(q, .012) + .0026 * s.noise(q, .0045)
        hollow = s.ball(q, (0, .020, 1.580), (.137, .153, .170))
        return np.maximum(np.minimum(s.blend(.006, top, brim), ball), np.where(z < 1.76, -hollow, -9))
    return f


# ---- Tousled hair: locks lying on the skull; and a mass of curls ------------------------------------------------------------------------------
def outside(turn, z, off=0.0, kid=None):
    """The point `off` over the skin of a head at this way round and height."""
    way, low, high = np.array((sin(turn), -cos(turn), 0.0)), 0.0, .24
    for _ in range(26):
        mid = (low + high) / 2
        q = np.array([way * mid + (0, .014, z)])
        low, high = (mid, high) if fc.form(q, kid or fc.KID, False)[0] < 0 else (low, mid)
    return way * (low + off) + (0, .014, z)


def lock(path, r, kid=None):
    """A lock of hair through (way round, height, how far off the skin), thick at its root and pointed: points for shape.rope."""
    t, n = np.array(path, float), 7
    k = np.linspace(0, len(t) - 1, n)
    if len(t) > 2:                                                  # a soft bend
        q = np.stack([np.polyval(np.polyfit(np.arange(len(t)), t[:, i], min(3, len(t) - 1)), k) for i in range(3)], -1)
    else:
        q = np.stack([np.interp(k, np.arange(len(t)), t[:, i]) for i in range(3)], -1)
    return [(outside(a, z, o, kid), max(r * (1 - .80 * (i / (n - 1)) ** 1.5), .0035)) for i, (a, z, o) in enumerate(q)]


def bent(points, n=9):
    """A soft curve through (place, radius) points."""
    q = np.array([(*at, r) for at, r in points], float)
    t, k = np.arange(len(q)), np.linspace(0, len(q) - 1, n)
    q = np.stack([np.polyval(np.polyfit(t, q[:, i], 3), k) for i in range(4)], -1)
    return [(tuple(v[:3]), max(v[3], .004)) for v in q]


def rounded(p):
    """A cut for tousled: the locks that meet on the crown make no point there."""
    return s.ball(np.stack([p[..., 0], p[..., 1], np.maximum(p[..., 2], 1.600)], -1), (0, .018, 1.600), (.200, .215, .140))


def tousled(locks, hem, grow=.006, high=.010, cut=None, kid=None, free=()):
    """Hair of locks over a thin cap that ends at the hem; cut: nothing above this (the hat's rule); free: locks that stand off the head, as points for shape.rope."""
    made = [lock(path, r, kid) for path, r in locks] + [bent(q) for q in free]

    def f(p):
        turn, z = way_round(p), p[..., 2]
        base = s.blend(.02, skull(p, grow, high), fc.form(p, kid or fc.KID, False) - grow)      # over the ears the head is wider than the skull
        base = s.blend(.03, base, s.stack(p, [(1.400, .070, .001, .078, .010), (1.435, .082, .001, .090, .010), (1.47, .098, .001, .112, .010), (1.52, .118, .01, .140, .012), (1.56, .124, .02, .147, .014)], 2))
        base = -s.blend(.008, -base, -below(turn, z, hem))
        out = s.blend(.010, base, *[s.rope(p, q) for q in made]) if made else base
        out = out + strands(turn, z, .0022, .0006, .8)
        out = neck_free(p, out, .070, 1.46)
        return np.maximum(out, cut(p)) if cut else out
    return f


def ringlets(front, rows, r=.0285, kid=None, seed=3):
    """Balls for alex.curls round the sides and the back: rows of (height, how far off the skin's side), from `front` radians round to the back."""
    made, rng = [], np.random.default_rng(seed)
    for i, (z, off) in enumerate(rows):
        n = int((np.pi - front(z)) * 2 * (.13 + off) / (r * 1.42))
        for j in range(n):
            a = front(z) + (j + .5 * (i % 2) + rng.uniform(-.15, .15)) / max(n - 1, 1) * 2 * (np.pi - front(z))
            a = min(a, 2 * np.pi - front(z))
            way = np.array((sin(a), -cos(a) * .92, .0))
            wide = .118 + off
            at = way * wide + (0, .018, z + rng.uniform(-.006, .006))
            made.append((at, rng.uniform(.84, 1.16), way * .8 + (0, 0, .6)))
    return made


# ---- Colours run into one another, as in tie-dyed cloth -------------------------------------------------------------------------------------
def dyed(p, colours, size=.055, sharp=5.0):
    """A colour for each point: blots of `colours` about `size` wide that flow into one another."""
    q = p + .35 * size * np.stack([s.noise(p[:, [1, 2, 0]] + 1.7, size * .6), s.noise(p[:, [2, 0, 1]] + .9, size * .6), s.noise(p + .4, size * .6)], -1)
    k = np.stack([np.exp(sharp * s.noise(q + np.array((.37, -.53, .71)) * (i + 1), size)) for i in range(len(colours))], -1)
    return (k / k.sum(-1, keepdims=True)) @ np.array(colours)


# ---- Goggles, pushed up on the hat ---------------------------------------------------------------------------------------------------------
def goggles(under, at=1.650, strap=.0125):
    """Ski goggles lying on the shape `under`: a frame bent round it, one wide lens with a notch over the nose, a strap all the way round."""
    def f(p):
        q = al.in_hat(p)
        z = q[..., 2]
        out = under(p)
        d = outline(q, at)
        frame = np.maximum(d, np.abs(out - .014) - .020)
        frame = s.blend(.004, frame, np.maximum(np.abs(d + .004) - .005, np.abs(out - .022) - .015))
        lens = np.maximum(d + .010, np.abs(out - .014 - .010 * np.clip(-d / .03, 0, 1)) - .020)
        band = np.maximum(np.abs(z - at) - strap, np.abs(out - .001) - .0045)
        return s.blend(.004, frame, lens, band)
    return f


def outline(q, at):
    """Below 0 inside the goggles, as seen from the front, bent round the head."""
    u, v = np.arctan2(q[..., 0], .02 - q[..., 1]) * .172, q[..., 2] - at
    half = .046 - .10 * np.clip(np.abs(u) - .05, 0, 1) ** 1.2
    d = np.maximum(np.abs(u) - .110, np.abs(v - .002) - half)
    corner = np.hypot(np.maximum(np.abs(u) - .082, 0), np.maximum(np.abs(v - .002) - (half - .028), 0)) - .028
    d = np.maximum(d, corner)
    return s.carve(.016, d, np.hypot(u / 1.05, v + .052) - .030)


def paint_goggles(at=1.650):
    """Colours: frame, rim (the pale line round the lens), strap, and the lens from its top to its foot."""
    def paint(p, n, k):
        q = al.in_hat(p)
        d, (rim, line, strap, high, low) = outline(q, at), k["goggles"]
        o = start(p, strap, .8)
        o = over(o, rim, d < .004, .45)
        o = over(o, line, (d < -.0035) & (d > -.0115), .4)
        t = np.clip((q[:, 2] - at + .035) / .07, 0, 1)[:, None]
        shine = near(q[:, 0] * .8 + q[:, 2] - at - .045, .010)[:, None] * .35 + near(q[:, 0] * .8 + q[:, 2] - at - .068, .004)[:, None] * .3
        lens = low + (high - low) * t
        lens = lens + (1 - lens) * shine
        on = d <= -.0115
        return np.where(on[:, None], lens, o[0]), np.where(on, .12, o[1]), np.where(on, .35, o[2])
    return paint


# ---- Earrings and other glasses -------------------------------------------------------------------------------------------------------------
def earrings(r=.0165, thick=.0026, sides=(-1,), turned=50, off=(0, 0, 0)):
    """Hoops; turned: degrees from hanging along the head to facing forward; off: away from the lobe, where hair hides it."""
    co, si = math.cos(math.radians(turned)), math.sin(math.radians(turned))

    def make(head):
        v, f = [], []
        p = head["p"][fc.CACHE["ear"] & (head["p"][:, 0] > 0)]
        at = p[np.argmin(p[:, 2])] + (.0015 + off[0], off[1] - .002, off[2] + .004 - r)        # through the lobe
        for m in sides:
            k = len(v)
            for i in range(12):
                a = 2 * math.pi * i / 12
                for j in range(4):
                    b = math.pi / 2 * j + math.pi / 4
                    w = r + thick * math.cos(b)
                    u, d = thick * math.sin(b), w * math.sin(a)
                    v.append((m * (at[0] + u * co + d * si), at[1] + d * co - u * si, at[2] + w * math.cos(a)))
            for i in range(12):
                for j in range(4):
                    q = (k + 4 * i + j, k + 4 * ((i + 1) % 12) + j, k + 4 * ((i + 1) % 12) + (j + 1) % 4, k + 4 * i + (j + 1) % 4)
                    f.append(q if m < 0 else q[::-1])
        ob = al.made_of("earrings", v, f)
        if not s.outward(ob.data):                                  # which way is out
            ob.data.flip_normals()
        return ob
    return make


def strands(turn, z, coarse, fine, swing=0.0, r=.14):
    """The relief of combed hair: broad locks and thin strands that run down, or lean where swing is not 0."""
    u = turn * r + swing * (z - 1.6)
    wave = .006 * sin(z * 38 + turn * 3)
    return coarse * np.abs(sin((u + wave) * 95 + 1.3 * sin(turn * 2.3))) ** .8 + fine * (cos((u + wave) * 900) + .7 * cos((u + .7 * wave) * 1430 + 2))


def paint_hair(p, n, k):
    turn = way_round(p)
    c, r, m = start(p, k["hair"], .42)
    u = turn * .14 + .006 * sin(p[:, 2] * 38 + turn * 3)
    lift = .84 + .26 * np.clip(n[:, 2], -.5, 1) + .10 * cos(u * 330) + .07 * cos(u * 1100) + .22 * near(p[:, 2] - 1.655 - .006 * cos(u * 500), .012)
    return c * lift[:, None], r, m
