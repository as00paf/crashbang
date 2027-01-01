"""The finished kids as the gear meets them (CB-39, for gear.py): each kid's skin in the poses of the clips, seen from the bone the gear hangs on. Places are those of the T-pose."""
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clips
import pose as ps
import rig

KIDS = ("alex", "mel", "tina", "dave", "gab", "fred", "coco", "marc", "ben", "phil")
OUT = "Assets/Models/Riders/"
# What a rider does most of a race, and the widest moves: (clip, frames).
POSES = (("ride", (0, 30)), ("steer_left", (0,)), ("steer_right", (0,)), ("crouch", (0,)), ("brake", (0,)), ("stand", (0,)), ("idle", (48,)), ("run", (0, 8)), ("copilot", (0,)), ("copilot_left", (0,)),
         ("copilot_right", (0,)), ("hit_left", (3, 10)), ("hit_right", (3, 10)), ("throw_left", (4, 7)), ("throw_right", (4, 7)), ("kick_left", (7,)), ("kick_right", (7,)))


def load(path):
    """The one mesh of a file: (object, its armature's objects), in Blender's axes."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.abspath(path))
    new = [o for o in bpy.data.objects if o not in before]
    return next(o for o in new if o.type == "MESH" and len(o.data.vertices) > 50), new


def skin(kid):
    """(points, triangles, {bone: weight of each point}) of a kid's body."""
    ob, new = load(f"{OUT}{kid}.glb")
    me = ob.data
    me.calc_loop_triangles()
    v = np.array([ob.matrix_world @ q.co for q in me.vertices])
    f = np.array([t.vertices for t in me.loop_triangles])
    w = np.zeros((len(v), len(ob.vertex_groups)))
    for i, q in enumerate(me.vertices):
        for g in q.groups:
            w[i, g.group] = g.weight
    names = [g.name for g in ob.vertex_groups]
    for o in new:
        bpy.data.objects.remove(o)
    return v, f, names, w / w.sum(1, keepdims=True)


def pieces(body):
    """The pieces the body is made of (a number for each triangle), by what touches what: suit, hood or collar, gloves and so on are closed meshes of their own."""
    v, f = body[0], body[1]
    _, same = np.unique(np.round(v, 5), axis=0, return_inverse=True)
    same = same.ravel()
    of = np.arange(same.max() + 1)
    while True:                                                     # the lowest number runs through each piece
        low = of[same[f]].min(1)
        new = of.copy()
        np.minimum.at(new, same[f].ravel(), np.repeat(low, 3))
        new = new[new]
        if (new == of).all():
            return of[same[f[:, 0]]]
        of = new


def clothes(body):
    """The body without head, arms, legs, gloves and boots: (suit alone, suit with hood, collar or scarf), each with the triangles that are left."""
    v, f, names, w = body
    which, far = pieces(body), np.zeros(len(v))
    for i, n in enumerate(names):
        if n in ("LeftArm", "RightArm") or n.endswith(("ForeArm", "Hand", "Leg", "Foot", "ToeBase", "Head", "Jaw", "LipUp", "Mouth", "Brow", "LidUp", "LidLow")) or "HandI" in n or "HandT" in n:
            far += w[:, i]
    middle = v[f].mean(1)
    suit = max(set(which.tolist()), key=lambda k: (which == k).sum() * (abs(middle[which == k].mean(0)[2] - .95) < .25))
    ok = (far[f] < .5).all(1)
    return [(v, f[ok & (which == suit)], names, w), (v, f[ok], names, w)]


def moves(poses=POSES):
    """{(clip, frame): {bone: how it has turned and moved from its rest}}."""
    a = rig.armature("Moves")
    every, out = clips.everything(), {}
    for name, frames in poses:
        clip = every[name]
        k = {n: clip[n] for n in ("keys", "back", "loop", "more", "length") if n in clip}

        def watch(f, a):
            if f in frames:
                out[name, f] = {b.name: np.array(b.matrix @ a.data.bones[b.name].matrix_local.inverted()) for b in a.pose.bones}
        ps.play(a, watch=watch, **k)
    bpy.data.objects.remove(a)
    return out


def posed(body, move, bone):
    """The body's points in a pose, as seen from a bone: where they are when that bone has not moved."""
    v, _, names, w = body
    h = np.concatenate([v, np.ones((len(v), 1))], 1)
    back = np.linalg.inv(move[bone])
    m = np.stack([back @ move[n] for n in names])
    return np.einsum("ik,kab,ib->ia", w, m, h)[:, :3]


def trees(body, all_moves, bone, only=None):
    """A tree to shoot rays at, a pose."""
    return [BVHTree.FromPolygons(posed(body, m, bone).tolist(), body[1].tolist()) for key, m in all_moves.items() if only is None or key[0] in only]


def reach(forest, at, way, far=.6):
    """[how far out the skin is from `at` along `way`, in each pose] (the last skin the way crosses)."""
    at, way = Vector(at), Vector(way).normalized()
    hits = [t.ray_cast(at + way * far, -way, far) for t in forest]
    return np.array([far - h[3] if h[0] is not None else 0 for h in hits])


def outermost(forest, at, way, far=.6):
    """How far out the skin is from `at` along `way`, the most of all the poses (the last skin the way crosses)."""
    return reach(forest, at, way, far).max()
