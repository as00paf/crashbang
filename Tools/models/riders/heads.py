"""Builds a rider's head from its numbers (face.py): the light mesh, the weights of the ten face bones, the textures.
  blender --background --factory-startup --python Tools/models/riders/heads.py -- alex mel     -> Assets/Models/Riders/head_<kid>.glb (the skeleton with the bare head only) and its textures
A face bone's weight at a point is how far that bone, in the pose below, has to carry the point to where the base's own expression puts it: so lids close and corners rise as they were modelled."""
import math
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bake
import face as fc
import rig
import shape as s

OUT, ART = "Assets/Models/Riders/", "Assets/Textures/Riders/"
TRIANGLES = 5040                                                    # the skin of the head and the neck
rgb = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])

# The upper and the lower lid shut, to meet over the eyeball: degrees they turn, metres they go forward and up.
UPPER, LOWER = ((-40, 0, 0), (0, .016, 0)), ((45, 0, 0), (0, .014, .008))
# What a bone does when its weight is learned (degrees; metres of the finished head: outward or to its x, forward, up), and the base's expression it has to match.
LEARN = {
    "LidUp": (UPPER, None),                                                # the lids: face.closing
    "LidLow": (LOWER, None),
    "Mouth": (((0, 0, 0), (-.0100, -.0075, .0200)), {"x_mouth-corner-puller": 1.0}),
    "Brow": (((0, 0, 0), (0, 0, .0095)), {"x_eyebrows-left-up": 1.0, "x_eyebrows-left-inner-up": 1.0, "x_eyebrows-left-extern-up": .6}),
    "Jaw": (((-24, 0, 0), (0, 0, 0)), {"x_mouth-open": .8}),
    "LipUp": (((0, 0, 0), (0, 0, .0080)), {"x_mouth-elevation": 1.0}),
}


WORK = {"Jaw": ((-16, 0, 0), (0, 0, 0)), "LeftLidUp": UPPER, "RightLidUp": UPPER,
        "LeftLidLow": LOWER, "RightLidLow": LOWER}


def big(p):
    return np.asarray(rig.HEAD) + (p - np.asarray(rig.HEAD)) * rig.BIG


def bones():
    """The rest place of each bone as a matrix."""
    out = {}
    for n, (_, head, tail, z) in rig.bones().items():
        y = (tail - head).normalized()
        x = y.cross(z).normalized()
        out[n] = Matrix.Translation(head) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()
    return out


BONES = bones()


def moved(bone, pose, p):
    """Where points go when a bone takes them along wholly."""
    (a, b, c), move = pose
    m = BONES[bone]
    t = m @ Matrix.Translation(move) @ Matrix.Rotation(math.radians(c), 4, "Z") @ Matrix.Rotation(math.radians(b), 4, "Y") @ Matrix.Rotation(math.radians(a), 4, "X") @ m.inverted()
    t = np.array(t)
    return p @ t[:3, :3].T + t[:3, 3]


def weights(kid):
    """{bone: weight of every point of the base}, learned from the base's expressions."""
    p = big(fc.shape(kid)[0])
    out = {}
    for bone, (pose, looks) in LEARN.items():
        go = (big(fc.shape(kid, looks)[0]) - p) if looks else fc.closing(kid, bone == "LidUp") * rig.BIG
        pairs = [("Left" + bone, p[:, 0] > 0)] if bone in ("LidUp", "LidLow", "Mouth", "Brow") else [(bone, p[:, 0] > -9)]
        for name, on in pairs:
            way = moved(name, pose, p) - p
            if not looks:                                           # its height must be right, the lid has room before the eyeball
                w = np.clip(go[:, 2] / np.where(np.abs(way[:, 2]) < .004, 9, way[:, 2]), 0, 1) * on
            else:
                w = np.clip((go * way).sum(1) / np.maximum((way ** 2).sum(1), 1e-12), 0, 1) * on
            out[name] = w
    skin = fc.part("skin")
    lips = np.isin(skin, fc.loop_of(*fc.LIPS_END)) | fc.lining(skin)
    q = p[skin] - big(np.array((0, 0, kid["form"]["nose"][0][2])))
    calm = fc.rise(.7, 1.5, np.hypot(q[:, 0] / .034, q[:, 2] / .026)) * (q[:, 1] < 0) + (q[:, 1] >= 0)
    for name in ("LeftMouth", "LipUp"):                             # the face gives way softly, the nose stays
        for _ in range(8):
            go = fc.spread(out[name][skin][:, None])[:, 0]
            out[name][skin] = np.where(lips, out[name][skin], .5 * out[name][skin] + .5 * go) * np.where(lips, 1, calm)
    n = fc.twins(np.arange(len(p)))
    for name in [q for q in out if q.startswith("Left")]:
        if name == "LeftMouth":                                     # the middle belongs to both
            out[name] *= fc.rise(-.002, .020, p[:, 0])
        out["Right" + name[4:]] = out[name][n]
    out["Jaw"][fc.part("teeth_low")] = 1
    out["Jaw"][fc.part("tongue")] = 1
    for q in ("teeth_up", "eye_l", "eye_r"):
        for w in out.values():
            w[fc.part(q)] = 0
    for q in ("teeth_low", "tongue"):
        for name, w in out.items():
            if name != "Jaw":
                w[fc.part(q)] = 0
    lid = sum(w for q, w in out.items() if "Lid" in q)              # a lid's own way comes first
    others = sum(w for q, w in out.items() if "Lid" not in q)
    for q, w in out.items():
        if "Lid" not in q:
            w *= np.minimum(1, (1 - lid) / np.maximum(others, 1e-9))
    head = 1 - sum(out.values())
    top = fc.rise(1.352, 1.400, p[:, 2])
    for w in out.values():
        w *= top
    return out | {"Head": head * top, "Neck": 1 - top}


def unmoved(bone, pose_, p):
    a, b = (moved(bone, pose_, np.vstack([np.eye(3), np.zeros(3)]))[i] for i in (slice(0, 3), 3))
    return (p - b) @ np.linalg.inv(a - b)


def small(p):
    return np.asarray(rig.HEAD) + (p - np.asarray(rig.HEAD)) / rig.BIG


def pose(p, w, look):
    """Points as an expression {bone: (turn, move)} moves them, as the engine will."""
    return p + sum(w[n][:, None] * (moved(n, q, p) - p) for n, q in look.items() if n in w)


# ---- The meshes ----------------------------------------------------------------------------------------------------------------------------------
def solid(name, p, faces):
    used = np.unique(faces)
    new = np.full(len(p), -1)
    new[used] = np.arange(len(used))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(q) for q in p[used]], [], [tuple(dict.fromkeys(q)) for q in new[faces].tolist()])
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    me.shade_smooth()
    return ob, used


def finer(name, p, faces, extra, times=2):
    """The smooth surface: (points, triangles, normals, the extra numbers of each point)."""
    ob, used = solid(name, p, faces)
    layers = []
    for k in range(0, extra.shape[1], 3):
        a = ob.data.attributes.new(f"x{k}", "FLOAT_VECTOR", "POINT")
        q = np.zeros((len(used), 3), np.float32)
        q[:, :extra.shape[1] - k] = extra[used, k:k + 3]
        a.data.foreach_set("vector", q.ravel())
        layers.append(f"x{k}")
    m = ob.modifiers.new("s", "SUBSURF")
    m.levels = m.render_levels = times
    s.alone(ob)
    bpy.ops.object.modifier_apply(modifier="s")
    me = ob.data
    n = len(me.vertices)
    get = lambda data, key: (lambda q: (data.foreach_get(key, q), q.reshape(-1, 3))[1])(np.zeros(n * 3, np.float32)).astype(float)
    x = np.concatenate([get(me.attributes[k].data, "vector") for k in layers], 1)[:, :extra.shape[1]]
    me.calc_loop_triangles()
    out = get(me.vertices, "co"), np.array([t.vertices for t in me.loop_triangles]), get(me.vertex_normals, "vector"), x
    bpy.data.objects.remove(ob)
    return out


class Surface:
    """Finds the nearest place of a surface, and any numbers of its points there."""
    def __init__(self, p, t, *fields):
        self.p, self.t, self.fields = p, t, fields
        self.tree = BVHTree.FromPolygons([tuple(q) for q in p], t.tolist())

    def __call__(self, q):
        at, which = np.zeros((len(q), 3)), np.zeros(len(q), int)
        for i, x in enumerate(q):
            hit = self.tree.find_nearest(x)
            at[i], which[i] = hit[0], hit[2]
        a, b, c = (self.p[self.t[which, i]] for i in range(3))
        u, v, w = b - a, c - a, at - a
        uu, uv, vv, wu, wv = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1), (w * u).sum(1), (w * v).sum(1)
        d = np.maximum(uu * vv - uv * uv, 1e-18)
        s_, t_ = (vv * wu - uv * wv) / d, (uu * wv - uv * wu) / d
        k = np.stack([1 - s_ - t_, s_, t_], -1)
        return at, [sum(k[:, i, None] * f[self.t[which, i]] for i in range(3)) for f in self.fields]


def triangles(faces):
    out = []
    for q in faces.tolist():
        q = list(dict.fromkeys(q))
        out += [(q[0], q[i], q[i + 1]) for i in range(1, len(q) - 1)]
    return np.array(out)


def keep(p, eye, r, kid):
    """Where the light mesh stays fine: lids, lips, nose; the scalp, the neck and what is hidden inside go coarse."""
    a, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    lids = 1 - fc.rise(1.25 * r, 2.1 * r, np.linalg.norm(np.stack([a, y, z], -1) - eye, axis=1))
    lids *= y < eye[1] - .35 * r
    mouth = np.exp(-((a / .042) ** 4 + ((z - kid["mouth"][0]) / .024) ** 4)) * (y < -.085)
    nose = np.exp(-((a / .028) ** 4 + ((z - 1.496) / .022) ** 4)) * (y < -.105)
    face = .42 * (y < -.03) * (z > 1.365) * (z < 1.60)
    chin = .85 * (y < -.06) * (a < .050) * (z > 1.350) * (z < 1.42)
    return np.clip(np.maximum.reduce([chin, 1.15 * lids, 1.15 * mouth, .8 * nose, face, .55 * (a > .108) * (np.abs(z - 1.520) < .065) * (y > -.05), np.where(z > 1.425, .62, .80)]), 0, 1)


def light(p, faces, rest, eye, r, kid, data):
    """The light mesh, as an object posed like p: lids, lips and nose keep every point, the rest is thinned; the neck ends in a clean ring.
    data: numbers of the points, which go with them; returns (object, its points' numbers)."""
    faces = faces[~(fc.CACHE["behind"][faces] > 3).all(1)]           # deep in the sockets nobody can look
    ob, used = solid("head", p, faces)
    s.alone(ob)
    me = ob.data
    fine = keep(rest[used], eye, r, kid)
    names = [f"d{i}" for i in range(data.shape[1])]
    for i, n in enumerate(names):
        me.attributes.new(n, "FLOAT", "POINT").data.foreach_set("value", data[used, i].astype(np.float32))
    low = 1.352
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    mark = bm.verts.layers.float.new("keep")
    for v in bm.verts:
        v[mark] = fine[v.index]
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, low), plane_no=(0, 0, -1), clear_outer=True, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    k = np.array([v[mark] for v in bm.verts])
    stay = 0
    for f in bm.faces:
        whole = bool(min(k[v.index] for v in f.verts) >= .95)
        f.select_set(False)
        stay += whole
        f.tag = whole
    total = len(bm.faces)
    bm.to_mesh(me)
    hold = [f.tag for f in bm.faces]
    bm.free()
    g = ob.vertex_groups.new(name="thin")
    for i, x in enumerate(k):
        g.add([i], float(1 - x), "REPLACE")
    ob.vertex_groups.active = g
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    me.polygons.foreach_set("select", [not h for h in hold])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.decimate(ratio=(TRIANGLES - stay) / (total - stay), use_vertex_group=True, vertex_group_factor=30.0, use_symmetry=True, symmetry_axis="X")
    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"head: {stay} triangles kept as they were")
    ob.vertex_groups.clear()
    me.shade_smooth()
    out = np.zeros((len(me.vertices), len(names)), np.float32)
    for i, n in enumerate(names):
        q = np.zeros(len(me.vertices), np.float32)
        me.attributes[n].data.foreach_get("value", q)
        out[:, i] = q
        me.attributes.remove(me.attributes[n])
    return ob, out.astype(float)


def inner():
    """1 for the points of the mouth's inside, behind the lips."""
    out, ring = np.zeros(len(fc.BASE["v"])), fc.loop_of(*fc.LIPS_END)
    skin = fc.part("skin")
    for i, (k, _) in fc.steps(ring, skin[~fc.lining(skin) & ~np.isin(skin, ring)]).items():
        out[i] = min(k / 2, 1)
    return out


def sorts(p):
    """For the base's points: in a socket behind the lids' edges, in the mouth behind the lips, on an ear, on the front of the face."""
    skin, out = fc.part("skin"), np.zeros((len(fc.BASE["v"]), 4))
    out[skin, 0] = fc.socket()
    for side in (fc.rim(), fc.twins(fc.rim())):
        out[side, 0] = 0
    out[skin, 1] = fc.lining(skin)
    out[:, 2] = np.linalg.norm(fc.target("ear-scale-incr"), axis=1) > .02
    out[:, 3] = (1 - (p[:, 0] / .100) ** 2 - ((p[:, 2] - 1.495) / .115) ** 2) * (p[:, 1] < -.03)
    return out


def seams(ob, sort):
    """Marks where the texture is cut: down the back of the head, round the ears and the face, and behind the edges of lids and lips; returns how large each face may be in the texture."""
    me = ob.data
    p = np.array([v.co for v in me.vertices])
    kind = [tuple(int(sort[list(f.vertices), i].max() > (.02 if i < 2 else .5)) for i in range(3)) for f in me.polygons]
    kind = [(*k, int(not any(k) and sort[list(f.vertices), 3].mean() > 0)) for f, k in zip(me.polygons, kind)]
    at = {}
    for f, k in zip(me.polygons, kind):
        for e in f.edge_keys:
            at.setdefault(e, set()).add(k)
    cut = 0
    for e in me.edges:
        a, b = p[list(e.vertices)]
        back = max(abs(a[0]), abs(b[0])) < 2e-4 and min(a[1], b[1]) > -.02
        e.use_seam = bool(len(at.get(e.key, ())) > 1 or back)
        cut += back
    print(f"head: {cut} edges cut down the back")
    return [.3 if k[0] else .8 if k[1] else 1.7 if k[3] else .75 for k in kind]


def cap(at, r, around=16, rings=4, wide=68):
    """The front of an eyeball."""
    v, f = [at - (0, r, 0)], []
    for i in range(1, rings + 1):
        t = math.radians(wide * i / rings)
        for j in range(around):
            a = 2 * math.pi * j / around
            v.append(at + (r * math.sin(t) * math.cos(a), -r * math.cos(t), r * math.sin(t) * math.sin(a)))
            b, c = 1 + (i - 1) * around, 1 + (j + 1) % around - 1
            f.append((0, 1 + j, 1 + c, 1 + c) if i == 1 else (b + j - around, b + j, b + c, b + c - around))
    return np.array(v), np.array(f)


def build(name, kid, look):
    """The objects of a head at the first head's size, textures written; returns [(object, weights by bone name)]."""
    p, eye, r = fc.shape(kid)
    w = weights(kid)
    names = list(w)
    W = np.stack([w[n] for n in names], 1)
    skin = fc.BASE["f_skin"].astype(int)
    # Lips and lids touch at rest: the head is thinned, unwrapped and painted with its mouth open and its eyes shut, and then put back.
    at_work = small(pose(big(p), w, WORK))
    lips, deep = np.maximum(fc.lips(), fc.lining(np.arange(len(p)))), inner()
    fine = Surface(*finer("fine", at_work, skin, np.concatenate([np.stack([lips, deep, 0 * deep], 1), p], 1)))
    ob, back = light(at_work, skin, p, eye, r, kid, np.concatenate([W, p, np.stack([lips, deep], 1), sorts(p)], 1))
    made = [ob]
    sizes = seams(made[0], back[:, -4:])
    given, rests, own = [back[:, :len(names)]], [back[:, len(names):-6]], back[:, len(names):]
    used_eye = fc.part("eye_l")[:1]
    for n in ("eye_l", "eye_r", "teeth_up", "teeth_low", "tongue"):
        f = fc.BASE["f_" + n].astype(int)
        if n.startswith("eye"):                                     # only the front of the ball can be seen
            v, f = cap(eye * ((1 if n == "eye_l" else -1), 1, 1), r)
            ob, _ = solid(n, v, f)
            made.append(ob)
            rests.append(v)
            given.append(np.repeat(W[used_eye], len(v), 0))
            continue
        ob, used = solid(n, at_work, f)
        rests.append(p[used])
        if n == "tongue":
            s.alone(ob)
            m = ob.modifiers.new("thin", "DECIMATE")
            m.ratio = .34
            bpy.ops.object.modifier_apply(modifier="thin")
            given.append(np.repeat(W[used[:1]], len(ob.data.vertices), 0))
            rests[-1] = None
        else:
            given.append(W[used])
        made.append(ob)
    for ob in made:
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        print(f"{ob.name}: {len(ob.data.polygons)} triangles")
    paint(name, kid, look, made, fine, own, sizes, p, eye, r)
    for ob, q in zip(made, rests):
        if q is None:                                               # the tongue goes with the jaw
            q = small(unmoved("Jaw", WORK["Jaw"], big(np.array([v.co for v in ob.data.vertices]))))
        ob.data.vertices.foreach_set("co", q.astype(np.float32).ravel())
        ob.data.update()
    return [(ob, {n: g[:, i] for i, n in enumerate(names)}) for ob, g in zip(made, given)]


def paint(name, kid, look, made, fine, own, sizes, p, eye, r, size=1024):
    share = {"head": 1.0, "eye_l": 1.7, "eye_r": 1.7, "teeth_up": .9, "teeth_low": .7, "tongue": .5}
    bake.lay_out(made, share, .012, {"head": sizes})
    verts, tris = [], []
    for ob in made:
        k = len(verts)
        verts += [tuple(v.co) for v in ob.data.vertices]
        tris += [tuple(i + k for i in f.vertices) for f in ob.data.polygons]
    tree = BVHTree.FromPolygons(verts, tris)
    colour, relief = np.tile(look["skin"].astype(np.float32), (size * size, 1)), np.full((size * size, 3), (.5, .5, 1), np.float32)
    shine, full = np.full((size * size, 3), (1, .6, 0), np.float32), np.zeros(size * size, bool)
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
    for ob in made:
        t = bake.texels(ob, bake.openness(ob, tree), size, .8, own if ob.name == "head" else None)
        at = t[:, 0].astype(np.int64) * size + t[:, 1].astype(np.int64)
        P, N, T, L, dx, dy = (t[:, i:j].astype(float) for i, j in ((3, 6), (6, 9), (9, 12), (12, 13), (13, 16), (16, 19)))
        N, detail = unit(N), unit(N)
        shade = 1 - .45 * (1 - np.clip(L, 0, 1))
        if ob.name == "head":
            shutq, (detail, extra) = fine(P)
            detail, there, lip, deep, mine = unit(detail), extra[:, 3:6], extra[:, 0], extra[:, 1:2], t[:, 19:].astype(float)
            # where shut lids or lips touch, the nearest place may be the other one's: there the light mesh's own numbers count
            near = np.linalg.norm((mine[:, :3] * np.where(mine[:, :1] < 0, (-1, 1, 1), 1) - eye) * (1, .55, 1), axis=1) < 1.5 * r
            near |= np.linalg.norm((mine[:, :3] - (0, -.110, kid["mouth"][0])) * (1, .5, 1), axis=1) < .050
            lost = near | (np.linalg.norm(there - mine[:, :3], axis=1) > .0015)
            shutq, there, lip, deep = np.where(lost[:, None], P, shutq), np.where(lost[:, None], mine[:, :3], there), np.where(lost, mine[:, 3], lip), np.where(lost[:, None], mine[:, 4:5], deep)
            detail = np.where((near | lost & ((detail * N).sum(-1) < .9))[:, None], N, detail)
            c = sum(fc.paint(there + dx * ox + dy * oy, p, eye, r, kid, look) for ox, oy in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25))) / 4
            inside = np.clip(deep, 0, 1)
            c = c * (1 - inside) + rgb("5A1A1C") * inside
            wall = np.clip(mine[:, 5:6] * 2 - .6, 0, 1)             # the lids' edge towards the ball
            c = c * (1 - wall) + look["skin"] * (.52, .40, .36) * wall
            shade = shade * (1 - inside) + inside
            round_eye = 1 - fc.rise(1.55, 2.1, np.hypot(np.abs(mine[:, 0]) - eye[0], mine[:, 2] - eye[2]) / kid["open"][0])       # the shut lids of the pose cast no shade
            shade = shade + (1 - shade) * round_eye[:, None] * (mine[:, 1:2] < -.05)
            rough = .56 - .08 * np.clip(lip, 0, 1) + .35 * inside[:, 0]
        elif ob.name.startswith("eye"):
            c, rough = sum(fc.paint_eye(P + dx * ox + dy * oy, eye, r, kid, look) for ox, oy in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25))) / 4, np.full(len(P), .16)
            shade = np.ones_like(shade)
        elif ob.name == "tongue":
            c, rough, shade = np.tile(rgb("B94E58"), (len(P), 1)), np.full(len(P), .4), np.ones_like(shade)
        else:
            gap = np.abs(np.sin(np.arctan2(P[:, 0], -(P[:, 1] + .080)) * 9)) < .07
            c, rough, shade = np.where(gap[:, None], rgb("D8D0C4"), rgb("FBF8F0")), np.full(len(P), .3), np.ones_like(shade)
        T = unit(T - N * (T * N).sum(-1, keepdims=True))
        B = np.cross(N, T)
        relief[at] = unit(np.stack([(detail * T).sum(-1), (detail * B).sum(-1), np.maximum((detail * N).sum(-1), .15)], -1)) * .5 + .5
        colour[at], shine[at], full[at] = np.clip(c * shade, 0, 1), np.stack([np.ones(len(P)), rough, np.zeros(len(P))], -1), True
    colour, relief, shine = (bake.spread(q, full, 12).reshape(size, size, 3) for q in (colour, relief, shine))
    bake.save(f"{ART}{name}.png", colour)
    bake.save(f"{ART}{name}_relief.png", relief, True)
    bake.save(f"{ART}{name}_shine.png", bake.halve(shine), True)


# ---- Glasses --------------------------------------------------------------------------------------------------------------------------------------
RIM, LENS = 22, (.0520, .0410, .0360)                               # points round a lens; a lens: its middle's x, half its width, half its height


def ring(m, grow=0.0):
    """Points (x, height) round a lens: broad, straighter on top, narrower below, the outer top corner drawn out."""
    out = []
    for i in range(RIM):
        t = 2 * math.pi * (i + .5) / RIM
        c, d = (math.copysign(abs(q) ** .72, q) for q in (math.cos(t), math.sin(t)))
        x = c * (LENS[1] + grow) * (1 + .08 * d) + .0035 * max(c, 0) * max(d, 0)
        out.append((m * (LENS[0] + x), d * (LENS[2] + grow) + .0030 * max(c, 0) * max(d, 0)))
    return out


def glasses(skin):
    """The frame and the glass, close before a head's face, the arms over its ears: (frame, glass)."""
    p = np.array([v.co for v in skin.data.vertices])
    z0 = 1.5400
    near = p[(np.abs(p[:, 2] - z0) < LENS[2] + .008) & (np.abs(p[:, 0]) > .013) & (np.abs(p[:, 0]) < LENS[0] + LENS[1] + .012) & (p[:, 1] < -.03)]
    bend = 1.9
    front = (near[:, 1] - bend * near[:, 0] ** 2).min() - .0065     # the whole frame stands clear of brow, cheek and lashes
    y = lambda x: front + bend * x * x
    print(f"glasses: {(-front) * 1000:.0f} mm before the head's middle, the nose reaches {(-p[:, 1].min()) * 1000:.0f}")
    v, f = [], []

    def sweep(rows, closed):                                        # rows of four corners
        k, n = len(v), len(rows)
        for q in rows:
            v.extend(q)
        for i in range(n if closed else n - 1):
            for j in range(4):
                f.append((k + 4 * i + j, k + 4 * ((i + 1) % n) + j, k + 4 * ((i + 1) % n) + (j + 1) % 4, k + 4 * i + (j + 1) % 4))
        if not closed:
            f.extend([(k, k + 1, k + 2, k + 3), (k + 4 * n - 1, k + 4 * n - 2, k + 4 * n - 3, k + 4 * n - 4)])

    out = LENS[0] + LENS[1]
    side = p[(np.abs(p[:, 2] - 1.560) < .012) & (p[:, 0] > .05)]
    wide = lambda at: side[np.abs(side[:, 1] - at) < .02][:, 0].max() if (np.abs(side[:, 1] - at) < .02).any() else 0
    for m in (1, -1):
        rows = []
        for (x, z), (u, w) in zip(ring(m), ring(m, .0058)):
            top = .0022 * max(0, w / LENS[2])
            rows.append([(x, y(x) - .0030, z0 + z), (u, y(u) - .0030, z0 + w + top), (u, y(u) + .0030, z0 + w + top), (x, y(x) + .0030, z0 + z)])
        sweep(rows, True)
        rows = []
        a = out + .0075
        for at, h in ((y(a) - .0015, .0062), (y(a) + .012, .0056), (-.075, .0050), (-.060, .0046), (-.045, .0042), (-.025, .0040), (-.005, .0038), (.022, .0036)):
            k = (at - y(a)) / (.022 - y(a))
            x = max(a + .0015 + .004 * k, wide(at) + .0030) if at > -.09 else a
            z = 1.5610 - (.016 if at > .02 else .002 * k)
            rows.append([(m * (x - .0019), at, z - h), (m * (x + .0019), at, z - h), (m * (x + .0019), at, z + h), (m * (x - .0019), at, z + h)])
        sweep(rows, False)
    gap = LENS[0] - LENS[1] - .0035
    sweep([[(x, y(x) - .0030, z - .0042), (x, y(x) - .0030, z + .0042), (x, y(x) + .0030, z + .0042), (x, y(x) + .0030, z - .0042)] for x, z in ((-gap, z0 + .013), (-gap * .4, z0 + .016), (gap * .4, z0 + .016), (gap, z0 + .013))], False)
    made = []
    for name, vs, fs in (("glasses", v, f), ("lenses", [], [])):
        if name == "lenses":
            for m in (1, -1):
                k, q = len(vs), ring(m)
                vs += [(m * LENS[0], y(LENS[0]) - .001, z0)] + [(x, y(x), z0 + z) for x, z in q]
                fs += [(k, k + 1 + i, k + 1 + (i + 1) % RIM)[::m] for i in range(RIM)]
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(q) for q in vs], [], fs)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if name == "glasses":
            s.alone(ob)
            m = ob.modifiers.new("b", "BEVEL")
            m.width, m.segments, m.limit_method, m.angle_limit = .0011, 1, "ANGLE", math.radians(50)
            bpy.ops.object.modifier_apply(modifier="b")
            bm = bmesh.new()
            bm.from_mesh(ob.data)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(ob.data)
            bm.free()
        me.shade_smooth()
        me.uv_layers.new()
        print(f"{name}: {len(me.polygons)} triangles")
        made.append(ob)
    return made


def main(kids):
    for k in kids:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        made = build("head_" + k, fc.KIDS[k], fc.LOOKS[k])
        for ob in glasses(made[0][0]) if k == "alex" else ():         # hung on the head bone, as hats: its own zero is the head bone's
            for v in ob.data.vertices:
                v.co = Vector(big(np.array(v.co))) - Vector(rig.HEAD)
            s.alone(ob)
            bpy.ops.export_scene.gltf(filepath=f"{OUT}head_{k}_{ob.name}.glb", export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=True, export_animations=False)
        arm = rig.armature("Rider")
        for ob, w in made:
            for n, q in w.items():
                on = np.nonzero(q > .004)[0]
                if len(on):
                    g = ob.vertex_groups.new(name=n)
                    for i in on:
                        g.add([int(i)], float(q[i]), "REPLACE")
            for v in ob.data.vertices:                              # four bones a point at most
                g = sorted(v.groups, key=lambda x: -x.weight)
                for x in g[4:]:
                    x.weight = 0
                total = sum(x.weight for x in g[:4])
                for x in g[:4]:
                    x.weight /= total
                v.co = Vector(big(np.array(v.co)))
        s.alone(made[0][0])
        for ob, _ in made:
            ob.select_set(True)
        bpy.ops.object.join()
        body = bpy.context.view_layer.objects.active
        body.name, body.parent = k.capitalize(), arm
        body.modifiers.new("Rider", "ARMATURE").object = arm
        print(f"{k}: {len(body.data.polygons)} triangles")
        s.alone(arm)
        body.select_set(True)
        bpy.ops.export_scene.gltf(filepath=f"{OUT}head_{k}.glb", export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=True, export_animations=False)


if __name__ == "__main__":
    main(sys.argv[sys.argv.index("--") + 1:])
