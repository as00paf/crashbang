"""What kids hold on the character select (CB-40, CB-41): Gab's wrench; a loose steering wheel in Fred's, Coco's and Ben's colours; Ben's sketchbook; Phil's mug. Assets/Models/Riders/<kid>_<what>.glb, kid_wheel.glb.
  bash Tools/models/build.sh props
The wheel stands upright and looks forward, its middle is its zero; the wrench stands on end, its zero is where the fist holds it, as the mug's is in its handle; the book's is its middle."""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import bake
import shape as s
import wear as w
import ben as artist
from wear import STEEL, inside, near, over, rgb, start

RIM = .150


def around(p):
    return np.hypot(p[..., 0], p[..., 2]), np.arctan2(p[..., 0], p[..., 2])


def spokes(t):
    """How far round from the nearest of the three spokes, in radians."""
    return np.abs(((t + np.pi) % (2 * np.pi / 3)) - np.pi / 3)


def wheel(p):
    r, t = around(p)
    y = p[..., 1]
    rim = np.hypot(r - RIM, y) - .0165 + .0016 * (np.cos(t * 40) > .75)
    arm = np.maximum(np.maximum(spokes(t) * r - .0170 - .05 * np.clip(r - .05, 0, .1), np.abs(y - .006) - .0055), np.maximum(r - RIM, .02 - r))
    arm = np.maximum(arm, .0105 - np.hypot(spokes(t) * r, r - .098))           # a hole in each spoke
    hub = np.maximum(r - .043, np.abs(y - .004) - .014) - .003
    knob = s.ball(p, (0, -.012, 0), (.022, .012, .022))
    return s.blend(.004, s.blend(.008, rim, arm), hub, knob)


def paint_wheel(p, n, k):
    r, t = around(p)
    o = start(p, w.dyed(p, k["dyes"], .050) if "dyes" in k else k["grip"], .7)
    o = over(o, k["arm"] if "dyes" not in k else w.dyed(p, k["dyes"][::-1], .035), r < RIM - .0155, .35, k["metal"])
    o = over(o, k["hub"], r < .046, .45, 0)
    o = over(o, k["ring"], (r < .031) & (r > .024) & (p[:, 1] < 0), .4)
    return over(o, k["knob"], (r < .0235) & (p[:, 1] < -.010), .3)


def wrench(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    handle = s.box(p, (0, 0, .010), (.0125, .0060, .100), .005) + .0016 * inside(np.abs(x) - .006) * inside(np.abs(z - .010) - .070, .003)
    head = np.maximum(np.hypot(x, z - .128) - .034, np.abs(y) - .0085) - .0015
    a, c = np.cos(.3), np.sin(.3)
    u, v = x * a - (z - .128) * c, x * c + (z - .128) * a               # the jaw opens a little to one side
    jaw = np.maximum(np.abs(u) - .0145, -v - .006)
    ring = np.maximum(np.hypot(x, z + .104) - .024, np.abs(y) - .0080) - .0015
    hole = np.hypot(x, z + .104) - .0125
    return s.carve(.002, s.carve(.002, s.blend(.014, handle, head, ring), jaw), hole)


def paint_wrench(p, n, k):
    o = start(p, rgb("B4B8C2"), .28)[:2] + (np.ones(len(p)),)
    return over(o, rgb("7E828C"), (np.abs(p[:, 0]) < .0062) & (np.abs(p[:, 2] - .010) < .070), .5)


def mug(p):
    """A tall mug beside its handle, which stands where the fist is; some cocoa in it."""
    x, y, z = p[..., 0] + .078, p[..., 1], p[..., 2]
    r = np.hypot(x, y)
    cup = np.maximum(r - .046, np.abs(z - .004) - .058) - .003
    inside_ = np.maximum(r - .0425, .044 - z)
    handle = np.hypot(np.hypot(np.maximum(np.abs(z - .002) - .018, 0), x - .054) - .024, y * .8) - .0062
    return s.blend(.004, s.carve(.002, cup, inside_), np.maximum(handle, .043 - r))


def paint_mug(p, n, k):
    x, y, z = p[:, 0] + .078, p[:, 1], p[:, 2]
    o = start(p, rgb("F7F3EA"), .25)
    o = over(o, rgb("5A3220"), (np.hypot(x, y) < .0425) & (z < .0475) & (z > .035), .3)
    o = over(o, rgb("D93A2E"), (np.abs(z + .046) < .003) & (np.hypot(x, y) > .045), .3)
    u, v = np.arctan2(x, -y) * .049 / .024, (z + .002) / .024       # a mountain in a round field
    o = over(o, rgb("F2B436"), np.hypot(u, v) < 1, .3)
    return over(o, rgb("2F9A55"), (np.hypot(u, v) < 1) & (v < .35 - 1.2 * np.abs(u - .1)), .3)


def book(p):
    x, y, z = p[..., 0], p[..., 1], p[..., 2]
    pages = s.box(p, (.004, 0, 0), (.072, .0085, .098), .002) + .0010 * (np.cos(y * 2200) > 0) * (np.abs(x) > .07)
    covers = np.maximum(s.box(p, (0, 0, 0), (.080, .0130, .105), .003), .0088 - np.abs(y))
    coil = np.hypot(np.hypot(x + .078, y) - .0125, ((z + .0085) % .017 - .0085) * .9) - .0028
    return np.minimum(s.blend(.001, pages, covers), np.maximum(coil, np.abs(z) - .094))


def paint_book(p, n, k):
    x, y, z = p.T
    o = start(p, rgb("F4EFE2"), .8)
    cover = np.abs(y) > .0092
    o = over(o, rgb("E8E0CC"), cover, .6)
    art = cover & (np.abs(x - .006) < .058) & (np.abs(z) < .086)
    o = over(o, rgb("FBF8F0"), art, .6)
    blots = w.dyed(p, artist.WARM, .022)
    o = over(o, blots, art & (s.noise(p, .024) > .12) & (np.hypot((x - .006) / .050, z / .076) < 1), .6)
    line = np.abs(z - .030 * np.sin(x * 70) * np.cos(x * 23 + 1)) < .0016
    o = over(o, rgb("3A3840"), art & line & (np.abs(x - .006) < .046), .6)
    return over(o, rgb("5A5A64"), (x < -.0715) & (np.abs((z + .0085) % .017 - .0085) < .0042), .4)


STEERS = {"ben": dict(dyes=artist.DYES, grip=rgb("35353C"), arm=rgb("9AA0AA"), metal=0, hub=rgb("6A6E78"), ring=rgb("F4C23C"), knob=rgb("35353C")),
          "fred": dict(grip=rgb("35353C"), arm=rgb("9AA0AA"), metal=0, hub=rgb("35353C"), ring=rgb("FFC42C"), knob=rgb("E0402E")),
          "coco": dict(grip=rgb("3A3A42"), arm=rgb("FF4FB4"), metal=0, hub=rgb("3A3A42"), ring=rgb("FF4FB4"), knob=rgb("F08A2C"))}


def make(file, f, low, high, grid, triangles, colours, looks, size):
    ob = s.mesh("prop", f, low, high, grid, triangles, even=False)
    bake.lay_out([ob], {"prop": 1.0}, .006)
    bake.bake([ob], {"prop": f}, {"prop": colours}, looks, al.ART, file, size, .5, bleed=8)
    print(f"{file}: {al.count(ob)} triangles")
    al.export(f"{al.OUT}{file}.glb", [ob])
    bpy.data.objects.remove(ob)


if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make("kid_wheel", wheel, (-.18, -.04, -.18), (.18, .04, .18), .0028, 1100, paint_wheel, {f"{kid}_wheel": (k, 0) for kid, k in STEERS.items()}, 512)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make("gab_wrench", wrench, (-.05, -.02, -.14), (.05, .02, .175), .0018, 420, paint_wrench, {"gab_wrench": (None, 0)}, 256)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make("phil_mug", mug, (-.14, -.06, -.07), (.03, .06, .08), .0020, 560, paint_mug, {"phil_mug": (None, 0)}, 512)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    make("ben_book", book, (-.10, -.025, -.115), (.09, .025, .115), .0020, 420, paint_book, {"ben_book": (None, 0)}, 512)
