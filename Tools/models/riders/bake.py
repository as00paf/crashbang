"""The riders' textures (CB-33): colour, relief (a normal map) and shine, read from the detailed shape onto the light mesh. Each shape is a function
(shape.py), so every point of the texture finds its place on the detailed surface and the way that faces exactly."""
import math
import os

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

import heads
import shape as s


def lay_out(objects, share, margin=.002, sewn={}):
    """Texture coordinates: every part flattened, sized by its share, packed into one square; those in sewn are cut only at their marked seams, {name: how large each face is to be}."""
    for ob in objects:
        s.alone(ob)
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        if ob.name in sewn:
            bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=.001)
            bpy.ops.uv.select_all(action="SELECT")
            bpy.ops.uv.average_islands_scale()
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.0)
        bpy.ops.object.mode_set(mode="OBJECT")
        me, uv = ob.data, ob.data.uv_layers.active.data
        flat = sum(abs(sum(uv[a].uv.cross(uv[b].uv) for a, b in zip(f.loop_indices, [*f.loop_indices[1:], f.loop_indices[0]]))) / 2 for f in me.polygons)
        k = share[ob.name] * math.sqrt(sum(f.area for f in me.polygons) / max(flat, 1e-9))
        for d in uv:
            d.uv *= k
        for face, size in zip(me.polygons, sewn.get(ob.name, ())):
            for i in face.loop_indices:
                uv[i].uv *= size
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(margin=margin, rotate=True, scale=True)
    bpy.ops.object.mode_set(mode="OBJECT")


def ways(n):
    for i in range(n):
        z, a = 1 - 2 * (i + .5) / n, i * 2.399963
        yield Vector((math.sqrt(1 - z * z) * math.cos(a), math.sqrt(1 - z * z) * math.sin(a), z))


def openness(ob, tree):
    """How open to the sky and the sides each point is, 0 to 1: the engine does not darken hollows."""
    way, out = list(ways(40)), np.zeros(len(ob.data.vertices))
    for i, v in enumerate(ob.data.vertices):
        rays = [d for d in way if d.dot(v.normal) > .15]
        hit = sum(d.dot(v.normal) for d in rays if tree.ray_cast(v.co + v.normal * .006, d, .16)[0])
        out[i] = 1 - hit / max(sum(d.dot(v.normal) for d in rays), 1e-6)
    return out


def texels(ob, light, size, over=3.0, more=None):
    """Every texel of the part: where in the picture, where on the light mesh, its normal and tangent, its light, and how the place changes a texel on;
    more: other numbers of the mesh's points, added at the end."""
    me = ob.data
    me.calc_loop_triangles()
    me.calc_tangents()
    uv = np.array([d.uv for d in me.uv_layers.active.data]) * size - .5
    co, no = np.array([v.co for v in me.vertices]), np.array([n.vector for n in me.corner_normals])
    ta = np.array([q.tangent for q in me.loops])
    turned = sum(q.bitangent_sign < 0 for q in me.loops)
    if turned:
        print(f"{ob.name}: {turned} corners have a mirrored texture")
    out = []
    for t in me.loop_triangles:
        q, v = list(t.loops), list(t.vertices)
        a, b, c = uv[q]
        low, high = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - 3, np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + 3
        gx, gy = np.meshgrid(np.arange(max(low[0], 0), min(high[0], size - 1) + 1), np.arange(max(low[1], 0), min(high[1], size - 1) + 1))
        area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(area) < 1e-9 or not gx.size:
            continue
        w1 = ((gx - a[0]) * (c[1] - a[1]) - (gy - a[1]) * (c[0] - a[0])) / area
        w2 = ((b[0] - a[0]) * (gy - a[1]) - (b[1] - a[1]) * (gx - a[0])) / area
        w0 = 1 - w1 - w2
        long = max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c))
        pad = over * long / abs(area)                               # so many texels over the edge
        ok = (w0 > -pad) & (w1 > -pad) & (w2 > -pad)
        w = np.stack([w0[ok], w1[ok], w2[ok]], -1)
        dx = ((c[1] - a[1]) * (co[v[1]] - co[v[0]]) - (b[1] - a[1]) * (co[v[2]] - co[v[0]])) / area
        dy = (-(c[0] - a[0]) * (co[v[1]] - co[v[0]]) + (b[0] - a[0]) * (co[v[2]] - co[v[0]])) / area
        n = len(w)
        out.append(np.concatenate([np.stack([gy[ok], gx[ok], w.min(-1) >= -1e-6], -1), w @ co[v], w @ no[q], w @ ta[q], (w @ light[v])[:, None],
                                   np.broadcast_to(dx, (n, 3)), np.broadcast_to(dy, (n, 3)), *(() if more is None else (w @ more[v],))], -1).astype(np.float32))
    out = np.concatenate(out)
    out = out[np.argsort(out[:, 2], kind="stable")]                 # what is inside a triangle goes over another's edge
    at = out[:, 0].astype(np.int64) * size + out[:, 1].astype(np.int64)
    _, last = np.unique(at[::-1], return_index=True)
    return out[len(at) - 1 - last]


def save(path, picture, linear=False):
    h, w, _ = picture.shape
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False, is_data=linear)
    img.pixels.foreach_set(np.concatenate([picture, np.ones((h, w, 1), np.float32)], -1).astype(np.float32).ravel())
    img.filepath_raw, img.file_format = os.path.abspath(path), "PNG"
    img.save()
    bpy.data.images.remove(img)


def halve(p):
    h, w, c = p.shape
    return p.reshape(h // 2, 2, w // 2, 2, c).mean((1, 3))


def spread(p, full, steps):
    """Grows the colours past the islands' edges, so that no neighbour's colour shows at a seam, also from afar."""
    n = int(len(full) ** .5)
    p, full = p.reshape(n, n, 3).copy(), full.reshape(n, n).copy()
    for _ in range(steps):
        total, many = np.zeros_like(p), np.zeros((n, n), np.float32)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            on = np.roll(full, (dy, dx), (0, 1))
            total += np.roll(p, (dy, dx), (0, 1)) * on[..., None]
            many += on
        new = ~full & (many > 0)
        p[new] = total[new] / many[new][:, None]
        full |= new
    return p.reshape(-1, 3)


def bake(objects, shapes, paints, looks, folder, name, size=2048, dark=.42, mirrored=(), reach=.014, bleed=0, head=None):
    """looks: {file: (colours, how often halved)}; head: a made head (heads.py), {file: its colours}. Writes <file>.png for each, and <name>_relief.png and <name>_shine.png (green rough, blue metal)."""
    verts, tris = [], []
    for ob in [*objects, *(head[0]["made"] if head else ())]:
        k = len(verts)
        verts += [tuple(v.co) for v in ob.data.vertices]
        tris += [tuple(i + k for i in f.vertices) for f in ob.data.polygons]
    tree = BVHTree.FromPolygons(verts, tris)
    colour = {f: np.zeros((size * size, 3), np.float32) for f in looks}
    relief, shine, full = np.full((size * size, 3), (.5, .5, 1), np.float32), np.full((size * size, 3), (1, .7, 0), np.float32), np.zeros(size * size, bool)
    unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
    for ob in objects:
        every, f = texels(ob, openness(ob, tree), size, .8 if bleed else 3.0), shapes.get(ob.name)
        for part in np.array_split(every, max(1, len(every) // 250000)):
            at = part[:, 0].astype(np.int64) * size + part[:, 1].astype(np.int64)
            P, N, T, L, dx, dy = (part[:, i:j].astype(np.float64) for i, j in ((3, 6), (6, 9), (9, 12), (12, 13), (13, 16), (16, 19)))
            N = unit(N)
            side = np.where(P[:, :1] < 0, -1.0, 1.0) if ob.name in mirrored else np.ones((len(P), 1))
            flip = np.concatenate([side, np.ones((len(P), 2))], -1)
            hit, detail, hollow = P * flip, N, np.ones(len(P))
            if f:
                go = N * flip
                deep = np.zeros(len(P))
                for _ in range(6):                                  # along the light mesh's normal to the detailed surface
                    deep = np.clip(deep - .85 * f(hit + go * deep[:, None]), -reach, reach)
                hit = hit + go * deep[:, None]
                face = s.slope(f, hit)
                face = np.where(((face * go).sum(-1) < .2)[:, None], unit(face + go * 1.2), face)
                for d in (.004, .010, .022):                        # small hollows: how much room is there above the point
                    hollow -= .28 * np.clip(1 - f(hit + face * d) / d, 0, 1)
                detail = face * flip
            T = unit(T - N * (T * N).sum(-1, keepdims=True))
            B = np.cross(N, T)
            relief[at] = unit(np.stack([(detail * T).sum(-1), (detail * B).sum(-1), np.maximum((detail * N).sum(-1), .15)], -1)) * .5 + .5
            shade = ((1 - dark * (1 - np.clip(L[:, 0], 0, 1))) * (1 - .75 * (1 - np.clip(hollow, 0, 1))))[:, None]
            place = hit * flip                                      # paints see both sides as they are
            for file, (k, _) in looks.items():
                sums = 0
                for ox, oy in ((-.25, -.25), (.25, -.25), (-.25, .25), (.25, .25)):     # four looks a texel: smooth edges
                    c, rough, metal = paints[ob.name](place + dx * ox + dy * oy, detail, k)
                    sums = sums + c / 4
                colour[file][at] = np.clip(sums * shade, 0, 1)
            shine[at] = np.stack([np.ones(len(P)), np.clip(rough, .05, 1), metal], -1)
            full[at] = True
    if head:
        verts, tris = [], []
        for ob in head[0]["made"]:                                  # by itself: its open mouth would have the chin in the collar
            k = len(verts)
            verts += [tuple(v.co) for v in ob.data.vertices]
            tris += [tuple(i + k for i in f.vertices) for f in ob.data.polygons]
        heads.paint(*head, BVHTree.FromPolygons(verts, tris), size, colour, relief, shine, full)
    for file, (_, times) in looks.items():
        p = colour[file]
        p[~full] = p[full].mean(0)
        if bleed:
            p = spread(p, full, bleed)
        p = p.reshape(size, size, 3)
        for _ in range(times):
            p = halve(p)
        save(f"{folder}{file}.png", p)
    if bleed:
        relief, shine = spread(relief, full, bleed), spread(shine, full, bleed)
    save(f"{folder}{name}_relief.png", relief.reshape(size, size, 3), True)
    save(f"{folder}{name}_shine.png", halve(shine.reshape(size, size, 3)), True)
    print(f"{name}: {size} px, {100 * full.mean():.0f} % of the texture used")
