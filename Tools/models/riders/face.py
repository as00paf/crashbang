"""The riders' head (CB-37): a real head with edge loops round the eyes and the mouth, lids that close and a mouth inside, made into a cartoon kid by numbers.
It starts from MakeHuman's base mesh and the shapes its makers modelled for it (CC0 1.0; head_base.py, docs/models/riders.md). Places are those of the first, smaller head (rig.HEAD, rig.BIG):
the eyes at z 1.541, the crown at 1.707, facing -Y, so that hats, hair and glasses made for it fit."""
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = np.load(os.path.join(HERE, "head_base.npz"))
SIZE = .155                                                         # metres in the first head for each of the base's units
EYE = np.array((.0560, -.0900, 1.541))                              # the middle of the left eyeball
CHILD = ("african-male-child", "caucasian-female-child", "caucasian-male-child", "asian-female-child")

# A kid in numbers. from_: how much of each of the base's children; eye: size; gap: the eyes' distance, 1 = as EYE; wide, crown: the face's and the skull's width; low: the height under the eyes,
# chin: how much narrower the face ends; more: the base's own shapes, by name; rest: the same for the resting expression. brow: points (x, z over the eye), thick.
KID = dict(from_={"african-male-child": .55, "caucasian-male-child": .45}, eye=1.36, gap=.95, wide=1.0, crown=1.18, low=1.03, chin=.12, iris=.47, lash=.0060, smooth=.85, nose=.88, mouth=(.003, .003),
           more={"head-age-decr": .5, "head-fat-incr": .15, "cheek-volume-incr": .2, "nose-scale-vert-decr": .3, "nose-point-up": .2, "nose-volume-incr": .5, "eye-height2-incr": .8, "ear-scale-incr": 1.3, "ear-lobe-decr": .8, "ear-wing-incr": .5,
                 "mouth-lowerlip-volume-decr": .4, "mouth-upperlip-volume-decr": .7, "mouth-scale-horiz-incr": .8, "chin-prominent-incr": .2, "mouth-philtrum-volume-decr": .6},
           rest={"x_mouth-corner-puller": .25, "x_mouth-part-later": -.12},
           brow=(((.017, .0310), (.036, .0395), (.057, .0435), (.080, .0350)), .0064))
KIDS = {"alex": KID,
        "mel": KID | dict(from_={"caucasian-female-child": 1.0}, wide=1.05, low=.96, chin=.10, smooth=.95, nose=.85, mouth=(.008, .006), eye=1.40, gap=.96, iris=.52, brow=(((.024, .0425), (.040, .0480), (.058, .0485), (.078, .0405)), .0048),
                          lash=.0050, more={"head-age-decr": .5, "head-fat-incr": .45, "cheek-volume-incr": .4, "nose-scale-vert-decr": .5, "nose-scale-depth-decr": .3, "nose-volume-incr": .4, "eye-height1-incr": .2, "eye-height2-incr": .8, "eye-height3-incr": .4, "chin-prominent-incr": .2, "ear-scale-incr": .4,
                                            "mouth-upperlip-volume-decr": .7, "mouth-lowerlip-volume-decr": .3, "mouth-upperlip-height-decr": .2, "mouth-philtrum-volume-decr": 1.0},
                          rest={"x_mouth-corner-puller": .30, "x_mouth-part-later": -.20})}
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
LOOKS = {"alex": dict(skin=rgb("B27A55"), lips=rgb("A8614B"), hair=rgb("3A2820"), lip=.62, iris=("1E100A", "4E2C18", "744626"), blush=.5),
         "mel": dict(skin=rgb("FFC9A2"), lips=rgb("E08C7C"), hair=rgb("4A2C20"), lip=.42, iris=("20120C", "50301E", "7C4E2E"), blush=1.5)}


def target(name):
    out = np.zeros((len(BASE["v"]), 3))
    for n in ("l-" + name, "r-" + name) if f"t_{name}_i" not in BASE.files else (name,):
        if f"t_{n}_i" in BASE.files:
            out[BASE[f"t_{n}_i"]] += BASE[f"t_{n}_d"]
        else:
            raise KeyError(name)
    return out


def part(name):
    return np.unique(BASE["f_" + name])


def rise(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def shape(kid, face={}):
    """All the base's points as this kid's face at rest, and the numbers' eye: (points, middle of the left eyeball, its radius)."""
    if CACHE.get("kid") is not kid:
        CACHE.update(kid=kid, face=resting(kid))
    p, eye, r = CACHE["face"]
    if face:                                                        # an expression goes as far as the eyes have grown
        skin, k = CACHE["eye_part"]
        way = sum(k * target(n) for n, k in face.items()) * SIZE
        way[skin] *= 1 + (kid["eye"] - 1) * np.clip(k, 0, 1)[:, None]
        return p + way, eye, r
    return p.copy(), eye, r


def resting(kid):
    p = BASE["v"].astype(float)
    mixed = np.zeros_like(p)
    for n, k in kid["from_"].items():
        q = p + target(n)
        l, r = q[part("eye_l")], q[part("eye_r")]
        mid = (l.mean(0) + r.mean(0)) / 2                           # the children are of different height: laid over each other at the eyes
        mixed += k * (q - mid) / np.abs(l.mean(0) - r.mean(0))[0]    # in eye distances
    mixed *= .56 / sum(kid["from_"].values())
    for q in (kid["more"], kid["rest"]):
        for n, k in q.items():
            mixed += k * target(n)
    p = mixed * SIZE
    p[:, 1:] += EYE[1:]
    return warp(p, kid)


def relaxed(skin, value, free):
    """Numbers of the skin's points: given ones stay, those at free points become as smooth as can be."""
    if "around" not in CACHE:
        n, at = len(skin), np.full(len(BASE["v"]), -1)
        at[skin] = np.arange(n)
        m = np.zeros((n, n), np.float32)
        q = at[BASE["f_skin"]]
        for i in range(4):
            m[q[:, i], q[:, i - 1]] = m[q[:, i - 1], q[:, i]] = 1
        np.fill_diagonal(m, 0)
        CACHE["around"] = np.eye(n, dtype=np.float32) - m / np.maximum(m.sum(1, keepdims=True), 1)
    L = CACHE["around"]
    i = np.nonzero(free)[0]
    M = L[:, i].astype(float)
    out = value.copy()
    out[i] = 0
    out[i] = np.linalg.solve(M.T @ M, -M.T @ (L.astype(float) @ out))
    return out


def warp(p, kid):
    x, y, z = p.T.copy()
    side = np.sign(x) + (x == 0)
    a = np.abs(x)
    e = p[part("eye_l")]
    mid, r = (e.min(0) + e.max(0)) / 2, (e.max(0) - e.min(0)).max() / 2
    # width: the skull more than the face, the chin less; what is under the eyes a little shorter
    up = rise(1.500, 1.690, z)
    down = rise(1.500, 1.395, z) * rise(.02, -.05, y)
    a = a * (kid["wide"] + (kid["crown"] - kid["wide"]) * up) * (1 - kid["chin"] * down) * (1 - .10 * rise(1.640, 1.715, z))
    z = np.where(z < EYE[2], EYE[2] + (z - EYE[2]) * kid["low"], z)
    mid[0] *= kid["wide"]
    # the mouth: back and up, lips, teeth and tongue as one, the chin and the cheeks follow softly
    back, higher = kid["mouth"]
    near = (1 - rise(.35, 1, np.sqrt((a / .075) ** 2 + ((z - 1.442) / .046) ** 2))) * (1 - rise(-.080, -.030, y))
    for n in ("teeth_up", "teeth_low", "tongue"):
        near[part(n)] = 1
    y, z = y + back * near, z + higher * near
    # the nose: smaller about its root, tip and wings alike
    q = np.nonzero((a < .010) & (z > 1.465) & (z < 1.525))[0]
    tip = q[np.argmin(y[q])]
    root, up = y[tip] + .020, z[tip]
    near = (1 - rise(.35, 1, np.sqrt((a / .036) ** 2 + ((z - up) / .040) ** 2))) * (y < root + .020) * (kid["nose"] - 1)
    a, y, z = a * (1 + near), y + near * (y - root), z + near * (z - up)
    # the eyes: larger, with the lids; the skin between them and the rest of the face gives way softly, and lies over the ball everywhere
    grow, ball = kid["eye"] - 1, r * kid["eye"]
    d = np.stack([a, y, z], -1) - mid
    move = np.array((EYE[0] * kid["gap"] - mid[0], grow * .95 * r, 0))
    skin, far = part("skin"), np.linalg.norm(d * (1, .55, 1), axis=-1)
    new = mid + move
    for q in ("eye_l", "eye_r"):
        q = part(q)
        p_ = new + d[q] * kid["eye"]
        a[q], y[q], z[q] = p_.T
    lids = np.linalg.norm(d[skin][:, None] - d[rim()][None], axis=2).min(1)
    hard = (far[skin] < 1.60 * r) & (socket() | (lids < .20 * r))
    free = ~hard & (far[skin] < 4.6 * r) & (z[skin] > 1.440 + .03 * (a[skin] < .045)) & (y[skin] < .030) & (np.linalg.norm(target("ear-scale-incr") + target("ear-wing-incr"), axis=1)[skin] < 1e-4)
    D = np.zeros((len(skin), 3))
    D[hard] = (d[skin] * grow + move)[hard]
    D[:, 0] *= side[skin]                                           # both sides at once: the bridge of the nose stays in the middle
    k = relaxed(skin, np.concatenate([D, hard[:, None] * 1.0], 1), free)
    CACHE["eye_part"] = (skin, k[:, 3])
    q = np.stack([side[skin] * a[skin], y[skin], z[skin]], -1) + k[:, :3]
    # no bags, folds or grooves, as in a drawing: round the lids and over the cheeks the skin itself is relaxed; nose, lips, ears stay
    b, h = q[:, 0] * side[skin], q[:, 2]
    out = np.linalg.norm((np.stack([b, q[:, 1], h], -1) - new) * (1, .55, 1), axis=1)
    lip = q[(lips()[skin] > .05) | np.isin(skin, loop_of(*LIPS_END))]
    from_lip = np.linalg.norm(q[:, None] - lip[None], axis=2).min(1)
    nose = b < .030 - .012 * rise(1.500, 1.530, h)
    calm = ~hard & (q[:, 1] < -.030) & (h < new[2] + .050) & (h > 1.405) & ~(nose & (h > 1.462)) & (from_lip > .0065) & ~((b < .030) & (h < 1.440)) & ~lining(skin)
    q += kid["smooth"] * (relaxed(skin, q, calm) - q)
    for _ in range(3):
        o = q * np.stack([side[skin], q[:, 0] * 0 + 1, q[:, 0] * 0 + 1], -1) - new
        n = np.linalg.norm(o, axis=1)
        push = np.where(free & (o[:, 1] < -.1 * ball), np.maximum(ball * 1.05 - n, 0), 0)
        v = o / n[:, None] * push[:, None]
        v[:, 0] *= side[skin]
        q += relaxed(skin, v, free & (push <= 0) & (n < 2.2 * ball)) if push.max() > 1e-5 else 0
    a[skin], y[skin], z[skin] = q[:, 0] * side[skin], q[:, 1], q[:, 2]
    # the mouth's inside: the upper teeth longer, the tongue low between the lower ones
    q = part("teeth_up")
    z[q] = z[q].max() - (z[q].max() - z[q]) * 1.45
    y[q] += .0015
    z[part("tongue")] -= .0080
    y[part("tongue")] += .0060
    return np.stack([side * a, y, z], -1), new, ball


def loop_of(start, through=None):
    """The edge loop through a point (and another next to it), straight on through every crossing of four edges: the edge of the lid."""
    faces, edges = {}, {}
    for k, q in enumerate(BASE["f_skin"].tolist()):
        for i in range(4):
            faces.setdefault(q[i], set()).add(k)
            edges.setdefault(q[i], set()).add(q[i - 1])
            edges.setdefault(q[i - 1], set()).add(q[i])
    for second in sorted(edges[start]) if through is None else [through]:
        out = [start, second]
        while len(out) < 200:
            u, v = out[-2:]
            ahead = [w for w in edges[v] if w != u and not (faces[w] & faces[v] & faces[u])]
            if len(ahead) != 1:
                break
            if ahead[0] == start:
                return np.array(out)
            out.append(ahead[0])


def lining(skin):
    """Which of the skin's points are the lining of the mouth, behind the loop that ends the lips on the inside."""
    if "lining" not in CACHE:
        near = {}
        for q in BASE["f_skin"].tolist():
            for i in range(4):
                near.setdefault(q[i], set()).update((q[i - 1], q[(i + 1) % 4]))
        seen, todo = set(LIPS_END) | {MOUTH}, [MOUTH]
        ring = loop_of(LIPS_END[0], LIPS_END[1])
        seen |= set(ring.tolist())
        while todo:
            for w in near[todo.pop()] - seen:
                seen.add(w)
                todo.append(w)
        out = np.zeros(len(BASE["v"]), bool)
        out[list(seen - set(ring.tolist()))] = True
        CACHE["lining"] = out
    return CACHE["lining"][skin]


def socket():
    """Which of the skin's points lie inside the lids' edges, the edges too, of both eyes."""
    if "socket" not in CACHE:
        skin, edges = part("skin"), {}
        for q in BASE["f_skin"].tolist():
            for i in range(4):
                edges.setdefault(q[i], set()).update((q[i - 1], q[(i + 1) % 4]))
        ball = BASE["v"][part("eye_l")]
        ways = []
        for start in edges[int(rim()[5])] - set(rim().tolist()):    # one way leads into the socket, the other over the whole face
            seen, todo = {start} | set(rim().tolist()), [start]
            while todo:
                for w in edges[todo.pop()] - seen:
                    seen.add(w)
                    todo.append(w)
            ways.append(seen)
        p, left = BASE["v"][skin].astype(float), np.isin(skin, list(min(ways, key=len)))
        twin = [np.argmin(((p - q) ** 2).sum(1)) for q in p[left] * (-1, 1, 1)]
        left[twin] = True
        CACHE["socket"] = left
    return CACHE["socket"]


def rim(up=None):
    """The points of the left lids' edge, all the way round, or of the upper or lower lid from the nose outward."""
    if "loop" not in CACHE:
        CACHE["loop"] = loop_of(int(np.argmax(np.linalg.norm(target("x_eye-left-closure"), axis=1))))
    q = CACHE["loop"]
    if up is None:
        return q
    b = BASE["v"][q]
    i, j = np.argmin(b[:, 0]), np.argmax(b[:, 0])
    ways = [np.roll(q, -i)[:(j - i) % len(q) + 1], np.roll(q[::-1], i + 1)[:(i - j) % len(q) + 1]]
    return max(ways, key=lambda w: BASE["v"][w][:, 2].mean() * (1 if up else -1))


CACHE = {}


def far_from(p, line):
    """The distance of points from a line in space, and how far along it, 0 to 1."""
    best, at, n = np.full(len(p), 9.0), np.zeros(len(p)), len(line) - 1
    for i, (a, b) in enumerate(zip(line, line[1:])):
        d = b - a
        t = np.clip(((p - a) @ d) / max(d @ d, 1e-12), 0, 1)
        k = np.linalg.norm(p - a - t[:, None] * d, axis=1)
        at, best = np.where(k < best, (i + t) / n, at), np.minimum(best, k)
    return best, at


def to_line(x, z, line):
    """How far from a line of points (x, z), and how far along it, 0 to 1."""
    best, at = np.full(len(x), 9.0), np.zeros(len(x))
    n = len(line) - 1
    for i, ((ax, az), (bx, bz)) in enumerate(zip(line, line[1:])):
        dx, dz = bx - ax, bz - az
        t = np.clip(((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-12), 0, 1)
        d = np.hypot(x - ax - t * dx, z - az - t * dz)
        at, best = np.where(d < best, (i + t) / n, at), np.minimum(best, d)
    return best, at


def curve(points, n=24):
    """A smooth line through a few points."""
    p = np.array(points, float)
    t = np.linspace(0, len(p) - 1, n)
    return np.stack([np.interp(t, np.arange(len(p)), p[:, i]) for i in range(2)], -1) if len(p) < 3 else np.stack([np.polyval(np.polyfit(np.arange(len(p)), p[:, i], min(3, len(p) - 1)), t) for i in range(2)], -1)


def lips():
    """How much each point is lip, 0 to 1."""
    m = sum(np.linalg.norm(target(n), axis=1) for n in ("mouth-upperlip-volume-incr", "mouth-lowerlip-volume-incr"))
    return rise(.002, .010, m)


def paint(q, shut, lip, edge, rest, eye, r, kid, look):
    """The colour of points q of the face at rest; shut: the same points with the eyes shut, edge: the upper lid's edge then; rest: all the base's
    points at rest; lip: how much each is lip."""
    x, y, z = q.T
    a, front = np.abs(x), y < -.05
    skin, hair = look["skin"], look["hair"] * .55
    c = np.tile(skin, (len(q), 1))
    over = lambda c, new, k: c * (1 - k[:, None]) + np.array(new) * k[:, None]
    warm = np.exp(-((a - .062) ** 2 + (z - 1.492) ** 2) / .0007) * front + .7 * np.exp(-(a ** 2 + (z - 1.485) ** 2) / .0002) * front
    c = c * (1 + warm[:, None] * np.array((.09, -.05, -.05)) * look["blush"])
    c = over(c, look["lips"], look["lip"] * lip * front)
    high, low = rest[rim(True)], rest[rim(False)]                   # only the upper lid has lashes, though the lids touch when shut
    above = rise(-.0004, .0004, z - (np.interp(a, high[:, 0], high[:, 2]) + np.interp(a, low[:, 0], low[:, 2])) / 2)
    d, t = far_from(np.abs(shut) * (1, 0, 1) + shut * (0, 1, 0), edge)
    c = over(c, hair, (1 - rise(-.0004, .0004, d - kid["lash"] * (.45 + .55 * t) * np.sqrt(np.clip(np.minimum((t - .10) / .22, (1.04 - t) / .10), 0, 1)))) * above * .95)
    line, thick = kid["brow"]
    line = curve([(u, eye[2] + w) for u, w in line])
    d, t = to_line(a, z, line)
    wide = thick * np.sqrt(np.clip(np.minimum(t / .10, 1), 0, 1)) * (1 - .72 * np.clip((t - .35) / .65, 0, 1) ** 1.3)
    return over(c, hair, (1 - rise(-.0008, .0008, d - wide)) * front * .92)


LIPS_END, MOUTH = (520, 521), 537                                  # points of the base: two of the loop inside the lips, one behind it
LOOK_OUT = .0020                                                    # the iris in the middle of the open eye


def paint_eye(q, eye, r, kid, look):
    """The eyeball: the iris straight ahead, darker at its edge and under the upper lid, one light in it."""
    a, z = np.abs(q[:, 0]) - eye[0] - LOOK_OUT, q[:, 2] - eye[2]
    d = np.hypot(a, z) / r
    soft = .02
    c = np.tile(np.array((.95, .94, .92)), (len(q), 1))
    over = lambda c, new, k: c * (1 - k[:, None]) + np.array(new) * k[:, None]
    i = kid["iris"]
    c = over(c, rgb(look["iris"][0]), 1 - rise(i - soft, i + soft, d))
    c = over(c, rgb(look["iris"][1]), 1 - rise(i * .84 - soft, i * .84 + soft, d))
    c = over(c, rgb(look["iris"][2]), (1 - rise(i * .50, i * .80, np.hypot(a, z + .25 * i * r) / r)) * .9)
    c = over(c, rgb("0A0606"), 1 - rise(i * .46 - soft, i * .46 + soft, d))
    c = c * (1 - .34 * rise(.10 * r, .55 * r, z))[:, None]
    light = np.hypot(q[:, 0] - np.sign(q[:, 0]) * (eye[0] + LOOK_OUT) - .17 * r, z - .20 * r) / r
    return over(c, (1, 1, 1), 1 - rise(.085, .125, light))
