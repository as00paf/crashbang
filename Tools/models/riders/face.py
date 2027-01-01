"""The riders' head (CB-37): a cartoon kid's head with edge loops round the eyes and the mouth, lids that close and a mouth inside, made from numbers.
The mesh and its expressions are MakeHuman's (CC0 1.0; head_base.py, docs/models/riders.md); its shape is ours: a soft form of a few balls (form), onto which the mesh is laid
with its lids on a round opening and its lips on a drawn line. Places are those of the first, smaller head (rig.HEAD, rig.BIG): the crown at 1.707, facing -Y, so that hats and hair made for it fit."""
import os

import numpy as np

import shape as s

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = np.load(os.path.join(HERE, "head_base.npz"))
SIZE = .155                                                         # metres in the first head for each of the base's units
AT = np.array((.0560, -.0900, 1.541))                               # where the base's own left eye is laid

# A kid in numbers, metres and (x, y, z). form: middles and radii of the balls the head is made of. eye: the middle of the opening (x, z), its half width and half height, how much
# the outer corner is higher; ball: the eyeball's radius; deep: how far it lies behind the face. teeth: the upper ones, how wide beside the mouth, how high, and their top over the middle of the mouth; mouth: height, half width, how much the corners are higher; full: how far the lips stand out,
# lip: their height, 1 = the base's. ear: (scale, height, how far it stands off). neck: half width. iris: in eyeball radii. lash: thick. brow: points (x, height over the eye's middle), thick.
# rest: the face it has when no clip moves it (rig.expression). glasses: a lens: its middle's x, half width, half height; the frame's width, how far the outer top corner is drawn out and up; the middle's height.
KID = dict(form=dict(face=((0, -.016, 1.508), (.114, .109, .110)), cheek=((.053, -.064, 1.483), (.048, .046, .046)), chin=((0, -.0840, 1.4250), (.040, .0320, .0290)),
                     nose=((0, -.1330, 1.4985), (.0165, .0160, .0132)), wing=((.0125, -.1215, 1.4955), (.0090, .0100, .0085))),
           eye=(.0510, 1.5360), open=(.0305, .0270), tilt=.0010, ball=.0385, deep=.0030, mouth=(1.4640, .0400, .0065), full=.0034, lip=.62, ear=(.80, 1.515, 1.0), neck=.050,
           iris=.66, lash=.0056, flick=0, teeth=(.60, .0220, .0175), brow=(((.019, .0415), (.036, .0505), (.057, .0530), (.083, .0420)), .0092), rest={})
FORM = KID["form"]
KIDS = {"alex": KID | dict(glasses=dict(lens=(.0520, .0410, .0360), thick=.0058, corner=(.0035, .0030), at=1.5400)),
        "mel": KID | dict(form=FORM | dict(nose=((0, -.1315, 1.4975), (.0128, .0142, .0115)), wing=((.0060, -.1215, 1.4955), (.0080, .0090, .0075))),
                          mouth=(1.4640, .0365, .0070), full=.0028, lip=.52, ear=(.60, 1.512, .40), neck=.045, iris=.68, lash=.0070, flick=.0075,
                          brow=(((.021, .0402), (.038, .0472), (.058, .0490), (.083, .0380)), .0062), rest=dict(mouth=((.003, -.001, .004), (0, 0, .001)))),
        "tina": KID | dict(form=FORM | dict(face=((0, -.016, 1.508), (.111, .109, .112)), cheek=((.052, -.064, 1.486), (.046, .046, .045)), chin=((0, -.0845, 1.4225), (.036, .0320, .0295)),
                                            nose=((0, -.1325, 1.4980), (.0145, .0155, .0125)), wing=((.0100, -.1215, 1.4950), (.0085, .0095, .0080))),
                           eye=(.0510, 1.5350), open=(.0305, .0245), tilt=.0032, mouth=(1.4630, .0385, .0075), full=.0036, lip=.66, ear=(.70, 1.512, .70), neck=.046, iris=.68, lash=.0066, flick=.0070,
                           brow=(((.020, .0385), (.038, .0465), (.060, .0488), (.087, .0390)), .0070), rest=dict(mouth=((.002, -.001, .003), (.002, -.001, .003)), up=(.10, .10), low=(.08, .08)),
                           glasses=dict(lens=(.0545, .0450, .0370), thick=.0088, corner=(.0070, .0100), at=1.5330)),
        "dave": KID | dict(form=FORM | dict(face=((0, -.016, 1.507), (.120, .110, .112)), cheek=((.058, -.063, 1.479), (.051, .047, .046)), chin=((0, -.0820, 1.4200), (.050, .0330, .0290)),
                                            nose=((0, -.1325, 1.4985), (.0195, .0165, .0138)), wing=((.0155, -.1215, 1.4955), (.0102, .0105, .0090))),
                           eye=(.0530, 1.5360), open=(.0290, .0262), mouth=(1.4630, .0455, .0085), full=.0030, lip=.60, ear=(.64, 1.512, .35), iris=.60, lash=.0046, teeth=(.90, .0350, .0260),
                           brow=(((.020, .0395), (.038, .0455), (.060, .0470), (.086, .0390)), .0102), rest=dict(jaw=6.5, lip=.0045, mouth=((.010, -.006, .012),) * 2, low=(.14, .14))),
        "gab": KID | dict(form=FORM | dict(face=((0, -.016, 1.509), (.118, .109, .106)), cheek=((.058, -.064, 1.483), (.051, .048, .047)), chin=((0, -.0825, 1.4290), (.040, .0320, .0270)),
                                           nose=((0, -.1325, 1.4995), (.0145, .0155, .0122)), wing=((.0095, -.1215, 1.4960), (.0083, .0095, .0080))),
                          eye=(.0520, 1.5380), open=(.0312, .0296), mouth=(1.4660, .0420, .0085), full=.0028, lip=.56, ear=(.86, 1.512, 1.1), neck=.046, iris=.62, lash=.0050, teeth=(.88, .0300, .0220),
                          brow=(((.021, .0440), (.038, .0520), (.059, .0535), (.083, .0440)), .0080), rest=dict(jaw=8.5, lip=.0035, mouth=((.008, -.005, .012),) * 2, low=(.08, .08))),
        "fred": KID | dict(form=FORM | dict(face=((0, -.016, 1.507), (.113, .109, .112)), cheek=((.054, -.064, 1.482), (.047, .046, .045)), chin=((0, -.0840, 1.4215), (.042, .0325, .0290)),
                                            nose=((0, -.1335, 1.4985), (.0172, .0168, .0136)), wing=((.0130, -.1215, 1.4955), (.0092, .0100, .0086))),
                           open=(.0300, .0262), mouth=(1.4635, .0430, .0080), full=.0030, lip=.56, ear=(.84, 1.512, 1.1), neck=.048, iris=.64, lash=.0050,
                           brow=(((.020, .0410), (.037, .0495), (.059, .0510), (.085, .0410)), .0098), rest=dict(mouth=((.004, -.002, .005), (.002, -.001, .003)))),
        "coco": KID | dict(form=FORM | dict(face=((0, -.016, 1.508), (.119, .109, .110)), cheek=((.057, -.064, 1.483), (.051, .047, .046)), chin=((0, -.0840, 1.4230), (.042, .0325, .0290)),
                                            nose=((0, -.1325, 1.4980), (.0172, .0160, .0132)), wing=((.0135, -.1215, 1.4950), (.0094, .0100, .0086))),
                           eye=(.0525, 1.5360), open=(.0308, .0268), tilt=.0024, mouth=(1.4630, .0445, .0085), full=.0040, lip=.70, ear=(.66, 1.512, .50), neck=.047, iris=.64, lash=.0070, flick=.0070,
                           teeth=(.90, .0325, .0235), brow=(((.020, .0395), (.038, .0480), (.060, .0500), (.087, .0400)), .0082), rest=dict(jaw=6.5, lip=.0040, mouth=((.010, -.006, .013), (.008, -.005, .010)), low=(.10, .10))),
        "marc": KID | dict(form=FORM | dict(face=((0, -.016, 1.506), (.111, .109, .114)), cheek=((.053, -.064, 1.484), (.046, .046, .045)), chin=((0, -.0850, 1.4170), (.043, .0330, .0305)),
                                            nose=((0, -.1340, 1.4985), (.0162, .0172, .0136)), wing=((.0120, -.1215, 1.4955), (.0090, .0100, .0086))),
                           eye=(.0508, 1.5365), open=(.0300, .0262), mouth=(1.4630, .0450, .0095), full=.0030, lip=.56, ear=(.76, 1.512, .90), neck=.048, iris=.64, lash=.0050, teeth=(.90, .0335, .0240),
                           brow=(((.020, .0415), (.037, .0500), (.059, .0515), (.085, .0405)), .0088), rest=dict(jaw=7.5, lip=.0040, mouth=((.011, -.006, .014), (.009, -.005, .011)), low=(.10, .10))),
        "ben": KID | dict(form=FORM | dict(face=((0, -.016, 1.506), (.110, .109, .114)), cheek=((.051, -.064, 1.483), (.045, .046, .045)), chin=((0, -.0845, 1.4185), (.039, .0325, .0300)),
                                           nose=((0, -.1335, 1.4980), (.0158, .0168, .0134)), wing=((.0118, -.1215, 1.4950), (.0088, .0098, .0084))),
                          eye=(.0510, 1.5355), open=(.0302, .0256), tilt=.0006, mouth=(1.4630, .0405, .0075), full=.0031, lip=.58, ear=(.80, 1.512, 1.0), neck=.046, iris=.65, lash=.0052,
                          brow=(((.021, .0400), (.038, .0475), (.060, .0485), (.085, .0385)), .0084), rest=dict(mouth=((.006, -.003, .008), (.002, -.001, .002)), up=(.06, .06))),
        "phil": KID | dict(form=FORM | dict(face=((0, -.014, 1.502), (.137, .113, .115)), cheek=((.072, -.059, 1.472), (.064, .053, .055)), chin=((0, -.0790, 1.4140), (.070, .0390, .0345)),
                                            nose=((0, -.1345, 1.4985), (.0180, .0172, .0142)), wing=((.0140, -.1225, 1.4955), (.0098, .0104, .0090))),
                           eye=(.0530, 1.5390), open=(.0286, .0262), mouth=(1.4610, .0490, .0095), full=.0030, lip=.56, ear=(.64, 1.512, .50), neck=.062, iris=.62, lash=.0046, teeth=(.90, .0355, .0250),
                           brow=(((.021, .0395), (.039, .0470), (.061, .0480), (.086, .0395)), .0092), rest=dict(jaw=6.5, lip=.0040, mouth=((.010, -.006, .013),) * 2, low=(.10, .10)))}
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
LOOKS = {"alex": dict(skin=rgb("B4764C"), lips=rgb("96483A"), hair=rgb("33221A"), lip=.60, iris=("1E120A", "5E4222", "B08A48"), blush=.8, rosy=(.10, -.08, -.08)),
         "stand_in": dict(skin=rgb("E8B48E"), lips=rgb("C97F70"), hair=rgb("5A3A24"), lip=.50, iris=("1E120A", "5E4222", "B08A48"), blush=.9, rosy=(.05, -.15, -.16)),
         "mel": dict(skin=rgb("FFB590"), lips=rgb("E07A68"), hair=rgb("3E241A"), lip=.40, iris=("1C100A", "4A2A1A", "8A5630"), blush=1.0, rosy=(.02, -.22, -.24)),
         "tina": dict(skin=rgb("DC9562"), lips=rgb("B9543F"), hair=rgb("2E1D16"), lip=.75, iris=("1A0E08", "4E2E1A", "8E5A30"), blush=.8, rosy=(.05, -.14, -.14)),
         "dave": dict(skin=rgb("BE7444"), lips=rgb("98503C"), hair=rgb("2A1A13"), lip=.45, iris=("140B07", "3A2213", "6A4020"), blush=.7, rosy=(.08, -.10, -.10)),
         "gab": dict(skin=rgb("FBB48C"), lips=rgb("D0705C"), hair=rgb("4A2A1A"), lip=.45, iris=("120E0C", "3E3028", "84705A"), blush=1.1, rosy=(.02, -.24, -.25)),
         "fred": dict(skin=rgb("FFBC96"), lips=rgb("D57C68"), hair=rgb("5E3722"), lip=.42, iris=("0E1C28", "2F6488", "84BEDC"), blush=.9, rosy=(.01, -.20, -.21)),
         "coco": dict(skin=rgb("D08C5C"), lips=rgb("B04C40"), hair=rgb("4A2A1C"), lip=.75, iris=("180D08", "4A2A18", "8C5A32"), blush=.9, rosy=(.06, -.16, -.15)),
         "marc": dict(skin=rgb("FFBE98"), lips=rgb("D57C68"), hair=rgb("7A4526"), lip=.42, iris=("0E1A24", "3A6480", "8CB8D0"), blush=.8, rosy=(.01, -.18, -.19)),
         "ben": dict(skin=rgb("FFC09C"), lips=rgb("D57F6C"), hair=rgb("6A3E26"), lip=.42, iris=("0E1C28", "2F6890", "88BEDC"), blush=.8, rosy=(.01, -.18, -.19)),
         "phil": dict(skin=rgb("FFB68E"), lips=rgb("D27460"), hair=rgb("43281C"), lip=.42, iris=("160D08", "44291A", "80563A"), blush=1.2, rosy=(.02, -.25, -.26))}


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
    return p + sum(k * target(n) for n, k in face.items()) * SIZE if face else p.copy(), eye, r


def form(p, kid, neck=True):
    """The distance to the head's soft form, without eyes, lips and ears."""
    q, f = np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1), kid["form"]
    out = s.blend(.030, s.ball(p, (0, .012, 1.582), (.131, .146, .124)), s.ball(p, (0, .012, 1.603), (.121, .137, .103)))
    out = s.blend(.060, out, s.ball(p, *f["face"]))
    out = s.blend(.050, out, s.ball(q, *f["cheek"]))
    out = s.blend(.045, out, s.ball(p, *f["chin"]))
    out = s.blend(.016, out, s.blend(.010, s.ball(p, *f["nose"]), s.ball(q, *f["wing"])))
    return s.blend(.035, out, s.rope(p, [((0, .022, 1.28), kid["neck"]), ((0, .016, 1.45), kid["neck"])])) if neck else out


def lidded(p, kid, eye=None):
    """The distance to the form; eye: with the lids over the balls there."""
    out = form(p, kid)
    return out if eye is None else s.blend(.014, out, s.ball(np.stack([np.abs(p[..., 0]), p[..., 1], p[..., 2]], -1), eye, kid["ball"] * LID))


def front(x, z, kid, eye=None):
    """How far forward (y) the form reaches at x and z."""
    p = np.stack([x, np.full(np.shape(x), -.22), z], -1)
    for _ in range(80):
        p[..., 1] += np.clip(lidded(p, kid, eye), -.01, .03) * .8
    return p[..., 1]


def onto(p, kid, eye=None, times=12):
    """Points put on the form the nearest way; eye: with the lids over the balls there."""
    p = p.copy()
    for _ in range(times):
        d = lidded(p, kid, eye)
        g = np.stack([lidded(p + e, kid, eye) - lidded(p - e, kid, eye) for e in np.eye(3) * 2e-4], -1)
        g /= np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)
        p -= np.clip(d, -.02, .02)[:, None] * g * .9
    return p


def smile(x, kid):
    """The height of the line where the lips meet."""
    z, wide, up = kid["mouth"]
    return z + up * np.minimum(np.abs(x) / wide, 1.15) ** 2 - up * .4


def steps(start, stop=()):
    """{point: (edges away, the point of start it hangs on)} over the skin, not through stop."""
    if "edges" not in CACHE:
        e = CACHE["edges"] = {}
        for q in BASE["f_skin"].tolist():
            for i in range(4):
                e.setdefault(q[i], set()).update((q[i - 1], q[(i + 1) % 4]))
    out, todo, stop = {int(i): (0, int(i)) for i in start}, [int(i) for i in start], set(int(i) for i in stop)
    for i in todo:
        for w in sorted(CACHE["edges"][i]):
            if w not in out and w not in stop:
                out[w] = (out[i][0] + 1, out[i][1])
                todo.append(w)
    return out


def twins(i):
    """The same points on the other side."""
    if "twin" not in CACHE:
        v = BASE["v"].astype(float)
        CACHE["twin"] = np.concatenate([((v[k:k + 400, None] * (-1, 1, 1) - v[None]) ** 2).sum(-1).argmin(1) for k in range(0, len(v), 400)])
    return CACHE["twin"][i]


def resting(kid):
    p = BASE["v"] + target("caucasian-male-child")
    l, r = p[part("eye_l")], p[part("eye_r")]
    p = (p - (l.mean(0) + r.mean(0)) / 2) / np.abs(l.mean(0) - r.mean(0))[0] * .72 * SIZE
    p[:, 1:] += AT[1:]
    skin, side, a = part("skin"), np.where(p[:, 0] < 0, -1.0, 1.0), np.abs(p[:, 0])
    n, at = len(p), np.full(len(p), -1)
    at[skin] = np.arange(len(skin))
    new, held = p.copy(), np.zeros(n, bool)
    # the scalp, straight out from the head's middle; the neck, thinner
    ear = np.linalg.norm(target("ear-scale-incr"), axis=1) > .035
    away = steps([int(np.argmax(p[:, 2]))], np.nonzero(ear)[0])    # with all that lies within it
    ear |= (at >= 0) & ~np.isin(np.arange(n), list(away)) & (a > .03)
    CACHE["ear"] = ear
    q = ((p[:, 2] > 1.625) | ((p[:, 1] > .050) & (p[:, 2] > 1.50))) & ~ear
    new[q] = onto(p[q], kid)
    held |= q
    scalp = q
    q = p[:, 2] < 1.345
    t = np.arctan2(p[q, 0], -(p[q, 1] - .030))
    new[q] = np.stack([np.sin(t) * kid["neck"], .022 - np.cos(t) * kid["neck"], p[q, 2]], -1)
    held |= q
    # the ears, smaller, at the side of the form
    big, high, out = kid["ear"]
    q = ear & (p[:, 0] > 0)
    c = p[q].mean(0)
    edge = p[(p[:, 0] > 0) & (np.linalg.norm(target("ear-scale-incr"), axis=1) > .008) & ~ear]
    flat = np.linalg.lstsq(np.c_[edge[:, 1:], np.ones(len(edge))], edge[:, 0], rcond=None)[0]     # the side of the base's head there
    o = np.c_[np.full(q.sum(), .16), (.014, high) + (p[q, 1:] - c[1:]) * big]
    for _ in range(80):
        o[:, 0] -= np.clip(form(o, kid), -.01, .03) * .8
    o[:, 0] += (p[q, 0] - p[q, 1:] @ flat[:2] - flat[2]) * big * out
    new[q] = o
    new[twins(np.nonzero(q)[0])] = new[q] * (-1, 1, 1)
    held |= ear
    # the lids' edges, a round opening on the ball
    (ex, ez), (w, h), R = kid["eye"], kid["open"], kid["ball"]
    ring, goal = rim(), {}
    for up in (True, False):
        line = rim(up)
        go = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[line], axis=0), axis=1))])
        t = np.pi * (1 - go / go[-1])
        x, z = np.cos(t), np.sin(t) * (1 if up else -1)
        for i, u, v in zip(line, x, z):
            goal[int(i)] = (ex + w * u, ez + h * np.sign(v) * (.93 if v > 0 else 1) * abs(v) ** .92 + kid["tilt"] * u)
    g = np.array([goal[int(i)] for i in ring])
    dip = lambda k: np.sqrt(np.maximum((R * k) ** 2 - (g[:, 0] - ex) ** 2 - (g[:, 1] - ez) ** 2, 0))
    eye = np.array((ex, (front(g[:, 0], g[:, 1], kid) + dip(LID)).mean() + kid["deep"], ez))
    edge = np.stack([g[:, 0], eye[1] - dip(LID), g[:, 1]], -1)
    new[ring], new[twins(ring)] = edge, edge * (-1, 1, 1)
    held[ring] = held[twins(ring)] = True
    # behind them the lining goes round the ball, out of sight
    inside = set(skin[socket()].tolist()) - set(ring.tolist()) - set(twins(ring).tolist())
    CACHE["behind"] = np.zeros(n)
    for i, (k, j) in steps(ring, set(skin.tolist()) - inside).items():
        if k:
            v = new[j] - eye
            r = np.hypot(v[0], v[2])
            t = np.arctan2(r, -v[1]) + min(.10 + .12 * k, 1.0)
            f = R * max(1.0 - .03 * k, .80)
            new[i] = eye + (v[0] / r * np.sin(t) * f, -np.cos(t) * f, v[2] / r * np.sin(t) * f)
            new[twins(i)] = new[i] * (-1, 1, 1)
            held[i] = held[twins(i)] = True
            CACHE["behind"][i] = CACHE["behind"][twins(i)] = k
    # the lips on their line, and the mouth behind them; teeth and tongue with it
    loop, lip = loop_of(*LIPS_END), lips()
    z, wide, up = kid["mouth"]
    old = p[loop]
    sx = wide / np.abs(old[:, 0]).max()
    halves = [old[np.r_[np.argmin(old[:, 0]):len(old), 0:np.argmin(old[:, 0])]]]
    k = np.argmax(halves[0][:, 0])
    halves = sorted((halves[0][:k + 1], np.concatenate([halves[0][k:], halves[0][:1]])[::-1]), key=lambda q: -q[:, 2].mean())
    line = [lambda x, i, q=q: np.interp(x, q[:, 0], q[:, i]) for q in halves]       # the upper lip's edge and the lower's

    def was(x, i, z=None):  # each lip counts from its own edge, so that they touch
        u, v = line[0](x, i), line[1](x, i)
        return (u + v) / 2 if z is None else np.where(z > (line[0](x, 2) + line[1](x, 2)) / 2, u, v)
    deep = lining(np.arange(n))
    mouth = deep.copy()
    mouth[loop] = True
    outer = (lip > .05) & ~mouth
    for q, tall in ((mouth, .8), (outer, kid["lip"])):
        x = p[q, 0] * sx
        new[q] = np.stack([x, front(x, smile(x, kid), kid) + .0008 + (p[q, 1] - was(p[q, 0], 1, p[q, 2])), smile(x, kid) + (p[q, 2] - was(p[q, 0], 2, p[q, 2])) * tall], -1)
        held |= q
    for i, (k, _) in steps(loop, set(skin.tolist()) - set(np.nonzero(deep)[0].tolist())).items():       # the lining stays behind the face
        if k:
            for _ in range(4):
                new[i, 1] += max(form(new[i:i + 1], kid)[0] + .0012 * min(k, 4), 0)
    for name, narrow, back in (("teeth_up", kid["teeth"][0], .0070), ("teeth_low", .54, .0095), ("tongue", .62, .0210)):
        q = part(name)
        new[q] = np.stack([p[q, 0] / np.abs(p[q, 0]).max() * wide * narrow, front(np.zeros(1), np.full(1, z), kid) + back + (p[q, 1] - p[q, 1].min()), p[q, 2]], -1)
        if name == "teeth_up":                                      # the upper ones show in a smile, the lower ones only just in a shout
            tall, side = (p[q, 2] - p[q, 2].min()) / np.ptp(p[q, 2]), np.abs(p[q, 0]).max()
            high = np.array([tall[np.abs(np.abs(p[q, 0]) - x) < .09 * side].max() for x in np.abs(p[q, 0])])       # the gums dip between two teeth: level
            tall = np.where(tall > .45, .45 + (tall - .45) * .55 / np.maximum(high - .45, .05), tall)
            new[q, 2] = z + kid["teeth"][2] - (1 - tall) * kid["teeth"][1] + .8 * (smile(new[q, 0], kid) - smile(0, kid))
        else:
            new[q, 2] = z - (.0085 if name == "teeth_low" else .0180) + (p[q, 2] - p[q, 2].max()) * .7
        if name != "tongue":                                        # a row of teeth follows the lips
            bow = np.polyfit(np.abs(p[q, 0]), p[q, 1], 2)
            new[q, 1] = np.maximum(front(new[q, 0], np.full(len(q), z), kid), front(new[q, 0], new[q, 2], kid)) + back + np.clip(p[q, 1] - np.polyval(bow, np.abs(p[q, 0])) + .001, 0, .004) + .010 * (new[q, 0] / wide) ** 2
    # nose and chin, in the middle
    mid = lambda low, high: (lambda q: q[np.argmin(p[q, 1])])(np.nonzero((a < .001) & (p[:, 2] > low) & (p[:, 2] < high) & (at >= 0) & ~mouth)[0])
    tip, chin = mid(1.480, 1.512), mid(1.395, 1.412)
    f = kid["form"]
    new[tip], held[tip] = (0, f["nose"][0][1] - f["nose"][1][1], f["nose"][0][2] + .002), True
    new[chin], held[chin] = (0, f["chin"][0][1] - f["chin"][1][1], f["chin"][0][2] - .4 * f["chin"][1][2]), True
    # the loops next to the lids' edges go with them
    far = np.full(n, 99)
    for k, (d, _) in steps(np.concatenate([ring, twins(ring)]), inside | set(twins(np.array(sorted(inside))).tolist())).items():
        far[k] = d
    lids = (far > 0) & (far < EDGE)                                 # whole loops of their own, laid round the opening one outside the other
    for k, (d, j) in steps(ring, inside).items():
        if 0 < d < EDGE:
            u = (new[j] - eye) * (1 / w ** 2, 0, 1 / h ** 2)
            u /= np.linalg.norm(u)
            o = new[j] + u * LOOPS[d] * (1 + .36 * min(u[0], 0))
            o[1] = front(o[:1], o[2:], kid, eye)[0]
            new[k], new[twins(k)] = o, o * (-1, 1, 1)
    held |= lids
    last = {j: k for k, (d, j) in steps(ring, inside).items() if d == EDGE - 1}
    loop = np.array([last[int(j)] for j in np.r_[ring, ring[0]]])   # what lies outside them moves with the outermost, less and less
    way = np.zeros((n, 3))
    q = np.nonzero((at >= 0) & (far >= EDGE) & (far < 99) & (p[:, 0] > -.02) & (p[:, 1] < -.02))[0]
    d, t = far_from(p[q], p[loop])
    way[q] = np.stack([np.interp(t * len(ring), np.arange(len(loop)), (new - p)[loop, i]) for i in range(3)], -1) * (1 - rise(0, .055, d))[:, None]
    way += way[twins(np.arange(n))] * (-1, 1, 1)
    start = np.where((at >= 0)[:, None] & ~np.isin(np.arange(n), list(inside))[:, None], p + way, p)
    # the rest follows softly, and is laid on the form
    D, on, lids = (new - start)[skin], held[skin], lids[skin]
    D[socket()] = 0                                                 # what lies behind an edge must not pull at the skin before it
    for i, (k, j) in steps(loop_of(*LIPS_END), set(skin.tolist()) - set(np.nonzero(deep)[0].tolist())).items():
        D[at[i]] = D[at[j]]
    q = start[skin] + relaxed(skin, D, ~on)
    q[on] = new[skin][on]
    pit = ~on & (np.hypot(q[:, 0] / .026, (q[:, 2] - f["nose"][0][2] + .002) / .026) < 1) & (q[:, 1] < -.07)
    q = relaxed(skin, q, pit, 1)                                    # the nostrils close
    lay = ~on & ~lids | outer[skin] | np.isin(skin, (tip, chin))
    on[np.isin(skin, (tip, chin)) | scalp[skin]] = False
    q[lay] = onto(q[lay], kid, eye)
    for i in range(50):                                             # evenly spread over it, the scalp more than the face
        go = ~on & ~lids & ((far[skin] > EDGE + 4) | (i < 8)) & ((i < 12) | (q[:, 2] > 1.565) | (q[:, 1] > -.040) | (q[:, 2] < 1.405))
        q[go] += .5 * (spread(q) - q)[go]
        q[go] = onto(q[go], kid, eye, 4)
    side_ = ~on & (np.abs(q[:, 0]) > .075) & (q[:, 1] > -.075) & (q[:, 2] > 1.455) & (q[:, 2] < 1.670)
    q = relaxed(skin, q, side_)                                     # the temples flat
    soft = (lip * outer)[skin]
    for _ in range(4):
        soft = np.where(mouth[skin], soft, spread(soft[:, None])[:, 0])
    q[:, 1] -= kid["full"] * soft * ~mouth[skin]
    new[skin] = q
    # the eyeballs
    for name, m in (("eye_l", 1), ("eye_r", -1)):
        q = part(name)
        v = p[q] - (p[q].min(0) + p[q].max(0)) / 2
        new[q] = eye * (m, 1, 1) + v / np.linalg.norm(v, axis=1, keepdims=True) * R
    CACHE["marks"] = dict(tip=tip, chin=chin)
    return even(new), eye, R


def even(value):
    """The middle points of the lips' inner edge and of the lining behind them lie between their neighbours: the base dents them, which shows as a notch over the teeth."""
    if "mid" not in CACHE:
        x = np.abs(BASE["v"][:, 0].astype(float))
        mine = lining(np.arange(len(x)))
        mine[loop_of(*LIPS_END)] = True
        steps([0])
        side = {int(i): [j for j in CACHE["edges"][int(i)] if x[j] > 1e-4 and mine[j]] for i in np.nonzero(mine & (x < 1e-4))[0]}
        CACHE["mid"] = {i: q for i, q in side.items() if q}
    out = value.copy()
    for i, q in CACHE["mid"].items():
        out[i] = value[q].mean(0)
    return out


EDGE = 10                                                           # so many loops round an eye are laid by hand
LOOPS = (0, .0010, .0023, .0040, .0056, .0074, .0094, .0116, .0142, .0170)       # how far outside the opening each lies
LID = 1.050                                                         # the lids' edges lie so far out, in eyeball radii


def spread(q):
    """The middle of each skin point's neighbours."""
    relaxed(part("skin"), q[:, :1], np.zeros(len(q), bool) | (np.arange(len(q)) == 0))
    return q - CACHE["around"] @ q


def closing(kid, up):
    """How the left lid's points go to shut the eye: both lids meet on a line that arches a little."""
    p, eye, R = shape(kid)
    skin, (w, h) = part("skin"), kid["open"]
    high, low = rim(True), rim(False)
    x = lambda i: (p[i, 0] - eye[0]) / w
    line = lambda u: eye[2] + kid["tilt"] * u - .0050 + .0065 * (1 - u ** 2)
    mine, other = (high, low) if up else (low, high)
    D, held = np.zeros((len(p), 3)), np.zeros(len(p), bool)
    ends = np.abs(x(mine)) > .985
    z = np.where(ends, p[mine, 2], line(x(mine)))
    D[mine, 2] = z - p[mine, 2]
    D[mine, 1] = eye[1] - np.sqrt(np.maximum((R * LID) ** 2 - (p[mine, 0] - eye[0]) ** 2 - (z - eye[2]) ** 2, 0)) - p[mine, 1]
    held[mine] = held[other] = True
    q = np.nonzero((CACHE["behind"] == 0) & ~held & (p[:, 0] > 0) & (p[:, 1] < -.05))[0]
    flat = np.array((1, 0, 1))
    best, t = far_from(p[q] * flat, p[mine] * flat)
    own = (best < kid["lash"] * 1.15) & (best < far_from(p[q] * flat, p[other] * flat)[0])    # the loops with the lashes go as one with the edge
    D[q[own]] = np.stack([np.interp(t[own] * (len(mine) - 1), np.arange(len(mine)), D[mine, i]) for i in range(3)], -1)
    held[q[own]] = True
    near = np.hypot((p[:, 0] - eye[0]) / w, (p[:, 2] - eye[2]) / h)
    free = ~held & (near < (1.50 if up else 1.9)) & (p[:, 1] < -.03) & (CACHE["behind"] == 0) & (p[:, 0] > .004)
    out = D.copy()
    out[skin] = relaxed(skin, D[skin], free[skin], 1)
    for i, (k, j) in steps(mine, set(skin.tolist()) - set(np.nonzero(CACHE["behind"])[0].tolist())).items():
        out[i] = D[j]                                               # the lining goes with its edge
    out[other] = 0
    return out


def relaxed(skin, value, free, order=2):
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
    out[i] = np.linalg.solve(M[i], -(L[i].astype(float) @ out)) if order == 1 else np.linalg.solve(M.T @ M, -M.T @ (L.astype(float) @ out))
    return out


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


def paint(q, rest, eye, r, kid, look):
    """The colour of points q of the face at rest; rest: all the base's points at rest."""
    x, y, z = q.T
    a, front = np.abs(x), y < -.05
    hair = look["hair"] * .60
    (_, _, nose), (mz, mw, _) = kid["form"]["nose"][0], kid["mouth"]
    c = np.tile(look["skin"], (len(q), 1))
    over = lambda c, new, k: c * (1 - k[:, None]) + np.array(new) * k[:, None]
    spot = lambda at, size: np.exp(-(((a - at[0]) / size[0]) ** 2 + ((z - at[1]) / size[1]) ** 2)) * front
    warm = spot((.073, 1.486), (.027, .021)) + .62 * spot((0, nose), (.017, .012)) + .35 * spot((0, kid["form"]["chin"][0][2]), (.026, .012))
    c = c * (1 + np.clip(warm, 0, 1)[:, None] * np.array(look["rosy"]) * look["blush"])
    c = c * (1 - .13 * spot((0, nose - .0145), (.0135, .0035)) - .12 * spot((0, mz - .0150), (.0150, .0040)))[:, None]      # under the nose and the lower lip
    c = over(c, (1, 1, 1), .16 * spot((.002, nose + .005), (.0050, .0036)))
    u = np.clip(1 - (a / (mw * 1.02)) ** 2, 0, 1)                   # the lips: thin and soft, a little fuller below
    d = z - smile(a, kid)
    c = over(c, look["lips"], look["lip"] * front * (1 - rise(.55, 1.15, np.abs(d) / np.maximum(np.where(d > 0, .0062, .0082) * kid["lip"] / .6 * np.sqrt(u), 1e-5))) * rise(0, .15, u))
    loop = rest[loop_of(*LIPS_END)]
    d, _ = to_line(x, z, np.concatenate([loop, loop[:1]])[:, ::2])
    c = over(c, look["lips"] * .42, (1 - rise(.0002, .0014, d)) * front * .85)
    tail = np.array([(mw - .001, smile(mw, kid)), (mw + .0006, smile(mw, kid) + .0004)])                # the smile's corner
    d, t = to_line(a, z, tail)
    c = over(c, look["lips"] * .45, (1 - rise(-.0003, .0007, d - .0009 * (1 - t))) * front * .8)
    high, low = rest[rim(True)], rest[rim(False)]                   # only the upper lid has lashes: one thick line, thickest outward
    above = rise(-.0004, .0004, z - (np.interp(a, high[:, 0], high[:, 2]) + np.interp(a, low[:, 0], low[:, 2])) / 2)
    d, t = to_line(a, z, high[:, ::2])
    c = over(c, hair, (1 - rise(-.0004, .0004, d - kid["lash"] * (.45 + .55 * rise(0, .7, t)) * np.sqrt(np.clip(np.minimum(t / .16, (1 - t) / .10), 0, 1)) - .0004 * ((t <= 0) | (t >= 1)))) * above * front)
    d, _ = to_line(a, z, low[:, ::2])
    c = over(c, look["skin"] * (.62, .50, .46), (1 - rise(.0002, .0016, d)) * (1 - above) * front * .6)
    if kid["flick"]:
        g = high[np.argsort(high[:, 0])]
        u, v = g[int(len(g) * .86)][::2]
        k = kid["flick"]
        d, t = to_line(a, z, np.array([(u - .0030, v + .0030), (u + .45 * k, v + .0022), (u + 1.15 * k, v + .0022 + .50 * k)]))
        c = over(c, hair, (1 - rise(-.0004, .0004, d - kid["lash"] * .50 * (1 - t) ** .7)) * front)
    line, thick = kid["brow"]
    line = curve([(u, eye[2] + w) for u, w in line])
    d, t = to_line(a, z, line)
    wide = thick * np.sqrt(np.clip((t + .07) / .14, 0, 1)) * (1 - .62 * np.clip((t - .40) / .60, 0, 1) ** 1.4)
    return over(c, hair, (1 - rise(-.0008, .0008, d - wide)) * front)


LIPS_END, MOUTH = (520, 521), 537                                  # points of the base: two of the loop inside the lips, one behind it
LOOK_IN = .0020                                                     # the iris looks a little inward: eyes that meet yours


def paint_eye(q, eye, r, kid, look):
    """The eyeball: a large iris straight ahead, dark at its edge and under the upper lid, lighter below, one big light in it and a small one across."""
    a, z = np.abs(q[:, 0]) - eye[0] + LOOK_IN, q[:, 2] - eye[2] + .0005
    d, i, soft = np.hypot(a, z) / r, kid["iris"], .016
    c = np.tile(np.array((.97, .96, .94)), (len(q), 1))
    over = lambda c, new, k: c * (1 - k[:, None]) + np.array(new) * k[:, None]
    dark, mid, bright = (rgb(n) for n in look["iris"])
    c = over(c, dark, 1 - rise(i - soft, i + soft, d))
    c = over(c, mid, 1 - rise(i * .86 - 1.5 * soft, i * .86 + 1.5 * soft, d))
    c = over(c, bright, (1 - rise(i * .30, i * .95, np.hypot(a, z + .42 * i * r) / r)) * (d < i * .86) * .95)
    c = over(c, rgb("0C0706"), 1 - rise(i * .50 - soft, i * .50 + soft, d))
    c = c * (1 - .30 * rise(.30 * r, .72 * r, z))[:, None]          # the upper lid's shadow
    x = q[:, 0] - np.sign(q[:, 0]) * (eye[0] - LOOK_IN)
    light = lambda at, size: 1 - rise(size - soft, size + soft, np.hypot(x - at[0] * r, z - at[1] * r) / r)
    c = over(c, (1, 1, 1), light((-.20, .23), .150))
    return over(c, (1, 1, 1), light((.20, -.24), .060) * .85)
