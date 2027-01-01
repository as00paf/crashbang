"""Soft shapes for the riders (CB-33): a shape is a function giving the distance to its surface (below 0 inside); shapes blend into each
other, and mesh() turns the result into even quads. numpy and openvdb come with Blender."""
import bmesh
import bpy
import numpy as np
import openvdb


def ball(p, at, r):
    """An ellipsoid (r is a number or three)."""
    r = np.broadcast_to(np.array(r, float), 3)
    q = (p - np.array(at, float)) / r
    k = np.linalg.norm(q, axis=-1)
    return (k - 1) * k / np.maximum(np.linalg.norm(q / r, axis=-1), 1e-6)


def rope(p, points, flat=(1, 1, 1)):
    """A soft tube through ((x, y, z), radius) points; flat stretches it along the axes (1.2 in x = 1.2 times as wide)."""
    f = np.array(flat, float)
    q, best = p / f, None
    for (a, ra), (b, rb) in zip(points, points[1:]):
        a, b = np.array(a, float) / f, np.array(b, float) / f
        d = b - a
        t = np.clip(((q - a) @ d) / max(d @ d, 1e-9), 0, 1)
        new = np.linalg.norm(q - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)
        best = new if best is None else np.minimum(best, new)
    return best * f.min()


def box(p, at, half, r=0.01):
    q = np.abs(p - np.array(at, float)) - (np.array(half, float) - r)
    return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(axis=-1), 0) - r


def stack(p, rings, power=2.0):
    """A body of rings one above the other: (z, half width, front, back[, middle y]). power over 2 makes it squarer."""
    z = p[..., 2]
    r = np.array([[*q, 0.0][:5] for q in rings], float)
    w, f, b, m = (np.interp(z, r[:, 0], r[:, i]) for i in (1, 2, 3, 4))
    y = p[..., 1] - m
    d = np.where(y < 0, f, b)
    k = (np.abs(p[..., 0] / w) ** power + np.abs(y / d) ** power) ** (1 / power)
    side = (k - 1) * np.minimum(w, d)
    ends = np.maximum(r[0, 0] - z, z - r[-1, 0])
    return np.maximum(side, ends)


def blend(k, *shapes):
    """The shapes as one, with a soft join about k wide."""
    out = shapes[0]
    for s in shapes[1:]:
        h = np.maximum(k - np.abs(out - s), 0) / k
        out = np.minimum(out, s) - h * h * k / 4
    return out


def carve(k, shape, tool):
    return -blend(k, -shape, tool)


def turn(p, at, deg, axis=0):
    """p as seen by a shape turned deg degrees about an axis (0 x, 1 y, 2 z) through `at`."""
    a, (i, j) = np.radians(deg), [(1, 2), (2, 0), (0, 1)][axis]
    q = p - np.array(at, float)
    out = q.copy()
    out[..., i], out[..., j] = q[..., i] * np.cos(a) + q[..., j] * np.sin(a), -q[..., i] * np.sin(a) + q[..., j] * np.cos(a)
    return out + np.array(at, float)


def mesh(name, f, low, high, step=0.006, triangles=None, mirror=False, even=True, keep=None):
    """The surface of f in the box low..high as an object, brought down to about `triangles`; mirror adds the other side; even: the two sides alike; keep: where it stays finer."""
    ob = surface(name, f, low, high, step)
    alone(ob)
    if triangles:
        thin = ob.modifiers.new("thin", "DECIMATE")
        thin.ratio, thin.use_symmetry, thin.symmetry_axis = triangles / (2 * len(ob.data.polygons)), not mirror and even, "X"
        if keep:                                                   # how much finer than the rest a place stays, 0 to 1
            g = ob.vertex_groups.new(name="thin")
            for v, w in enumerate(keep(np.array([v.co for v in ob.data.vertices]))):
                g.add([v], float(1 - w), "REPLACE")
            thin.vertex_group, thin.vertex_group_factor = "thin", 30.0
        bpy.ops.object.modifier_apply(modifier="thin")
        ob.data.validate()                                          # thinning can leave a face twice
        ob.vertex_groups.clear()
    if not outward(ob.data):
        ob.data.flip_normals()
    if mirror:
        m = ob.data
        v = [tuple(x.co) for x in m.vertices]
        q = [tuple(x.vertices) for x in m.polygons]
        k = len(v)
        both = bpy.data.meshes.new(name)
        both.from_pydata(v + [(-x, y, z) for x, y, z in v], [], q + [tuple(i + k for i in reversed(x)) for x in q])
        ob.data = both
    ob.data.shade_smooth()
    return ob


def unfold(ob, f, rounds=12):
    """Thinning can fold a small face over its neighbour, which shows as a dark scratch: such faces are smoothed out and put back on the shape, or closed."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)

    def folded():
        bm.normal_update()
        faces = [q for q in bm.faces if q.calc_area() > 1e-10]
        way = slope(f, np.array([q.calc_center_median() for q in faces]))
        turned = (np.array([q.normal for q in faces]) * way).sum(-1) < .1
        sharp = [min((q.normal.dot(o.normal) for e in q.edges for o in e.link_faces if o is not q), default=1) < -.5 for q in faces]
        return [q for q, a, b in zip(faces, turned, sharp) if a and b]
    first = len(folded())
    for i in range(rounds):
        bad = folded()
        if not bad:
            break
        if i % 4 == 3:                                              # smoothing did not help: the shortest edge goes
            edges = dict.fromkeys(min(q.edges, key=lambda e: e.calc_length()) for q in bad)
            bmesh.ops.collapse(bm, edges=list(edges), uvs=False)
            bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
            continue
        for v in dict.fromkeys(v for q in bad for v in q.verts):        # in a fixed order, or each build is another
            near_ = [e.other_vert(v).co for e in v.link_edges]
            at = np.array([sum(near_, near_[0] * 0) / len(near_)])
            for _ in range(4):
                at = at - f(at)[:, None] * slope(f, at)
            v.co = at[0]
    print(f"{ob.name}: {first} faces folded over, {len(folded())} left")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.shade_smooth()


def surface(name, f, low, high, step):
    low, high = np.array(low, float), np.array(high, float)
    n = np.ceil((high - low) / step).astype(int) + 1
    grid = np.stack(np.meshgrid(*[low[i] + step * np.arange(n[i]) for i in range(3)], indexing="ij"), -1)
    vdb = openvdb.FloatGrid(background=1.0)
    vdb.copyFromArray(np.asarray(f(grid), dtype=np.float32))
    points, faces = vdb.convertToQuads(isovalue=0.0)
    bm = bmesh.new()
    for v in points * step + low:
        bm.verts.new(v)
    bm.verts.ensure_lookup_table()
    for q in faces:
        bm.faces.new([bm.verts[i] for i in dict.fromkeys(q.tolist())])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bad = [e for e in bm.edges if not e.is_manifold], [v for v in bm.verts if not v.is_manifold]
    if bad[0] or bad[1]:
        print(f"{name}: {len(bad[0])} edges and {len(bad[1])} points are not closed")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def outward(me):
    """True when the faces look out: the volume they enclose is positive."""
    me.calc_loop_triangles()
    c = [v.co for v in me.vertices]
    return sum(c[a].dot(c[b].cross(c[d])) for a, b, d in (t.vertices for t in me.loop_triangles)) > 0


def alone(ob):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob


# ---- Relief: small changes of the distance (above 0 goes in, below 0 comes out) -----------------------------------------------------------
_rng = np.random.default_rng(33)
_WAVES = [(_rng.normal(size=3), _rng.uniform(0, 6.283)) for _ in range(9)]


def noise(p, size):
    """Smooth and random, about -1 to 1, with bumps about `size` metres wide."""
    out = np.zeros(p.shape[:-1])
    for v, a in _WAVES:
        out += np.sin((p @ (v / np.linalg.norm(v))) * (3.14159 / size) * (.7 + .1 * abs(v[0])) + a)
    return out / 3.2


def crease(p, size, soft=.22):
    """1 in the creases of crumpled cloth, 0 on the puffs between them."""
    return np.exp(-(noise(p + .35 * size * np.stack([noise(p[..., [1, 2, 0]], size * 1.3)] * 3, -1), size) / soft) ** 2)


def near(d, width):
    return np.exp(-(d / width) ** 2)


def seam(d, along, puff=.0035):
    """A sewn line: a narrow groove, the padding falling off to it, and the pucker of the thread."""
    return .0022 * near(d, .0022) + puff * near(d, .013) + .0011 * np.cos(along * 420) * near(np.abs(d) - .006, .006)


def inside(d, soft=.002):
    """1 where d is below 0, 0 above, with a soft edge."""
    return .5 - .5 * np.tanh(d / soft)


def slope(f, p, e=.0005):
    """Which way f grows at p: the way the surface faces."""
    k = np.array([(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)], float)
    g = sum(f(p + v * e)[..., None] * v for v in k)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-12)
