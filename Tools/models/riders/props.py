"""What three kids hold on the character select (CB-40): Gab's wrench, and a loose steering wheel in Fred's and in Coco's colours. Assets/Models/Riders/<kid>_wrench.glb, kid_wheel.glb.
  bash Tools/models/build.sh props
The wheel stands upright and looks forward, its middle is its zero; the wrench stands on end, its zero is where the fist holds it."""
import os
import sys

import bpy
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import alex as al
import bake
import shape as s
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
    o = start(p, k["grip"], .7)
    o = over(o, k["arm"], r < RIM - .0155, .35, k["metal"])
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


STEERS = {"fred": dict(grip=rgb("35353C"), arm=rgb("9AA0AA"), metal=0, hub=rgb("35353C"), ring=rgb("FFC42C"), knob=rgb("E0402E")),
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
