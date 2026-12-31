#!/usr/bin/env python3
"""What must stay the shared sled's on every GT shape (CB-32), measured on the exported parts:  python3 Tools/models/shapes_check.py
The top of the seat under both riders, the floor and the length of the runners, the length of the whole sled, the room between the steering
(turned fully both ways) and the pilot, and the triangles. Metres, in the game's axes (+z forward) about the middle of the GT."""
import json, math, os, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shapes_scene as s
c = s.c
LOCK, RIDER_R = 0.55, 0.265             # Brawl.kts drawSteering; the placeholder rider's radius


def mesh(name):
    d = open(f"Assets/Models/GT/{name}.glb", "rb").read()
    n = struct.unpack_from("<I", d, 12)[0]
    doc, blob = json.loads(d[20:20 + n]), d[28 + n:]
    out = []
    p = doc["meshes"][0]["primitives"][0]
    for i, f, k in ((p["attributes"]["POSITION"], "f", 3), (p["indices"], "I", 1)):
        a = doc["accessors"][i]
        flat = struct.unpack_from(f"<{a['count'] * k}{f}", blob, doc["bufferViews"][a["bufferView"]]["byteOffset"])
        out.append([flat[j:j + 3] for j in range(0, len(flat), 3)])
    return out


def top(points, tris, x, z):
    best = -9
    for t in tris:
        a, b, e = (points[i] for i in t)
        d = (b[2] - e[2]) * (a[0] - e[0]) + (e[0] - b[0]) * (a[2] - e[2])
        if abs(d) < 1e-12:
            continue
        u = ((b[2] - e[2]) * (x - e[0]) + (e[0] - b[0]) * (z - e[2])) / d
        w = ((e[2] - a[2]) * (x - e[0]) + (a[0] - e[0]) * (z - e[2])) / d
        if u >= 0 and w >= 0 and u + w <= 1:
            best = max(best, u * a[1] + w * b[1] + (1 - u - w) * e[1])
    return best


def turn(p, k):                         # about the steering axis
    ax = (0, 0.766, -0.643)
    d, cr = sum(p[i] * ax[i] for i in range(3)), (ax[1] * p[2] - ax[2] * p[1], ax[2] * p[0] - ax[0] * p[2], ax[0] * p[1] - ax[1] * p[0])
    return tuple(p[i] * math.cos(k) + cr[i] * math.sin(k) + ax[i] * d * (1 - math.cos(k)) for i in range(3))


if __name__ == "__main__":
    for shape, own in s.SHAPES.items():
        parts = {k: mesh(m) for k, (m, _) in own.items()}
        seat, tris = parts["Body"]
        h = [top(seat, tris, 0.03, z - c.SLED_Z) for z in (c.RIDER_Z, -0.92)]
        run = parts["RunnerL"][0]
        floor = [p[2] + c.SLED_Z for p in run if p[1] < 0.004]
        ends = [p[2] + (c.TURN[2] if k in s.TURNING else c.SLED_Z) for k, (ps, _) in parts.items() for p in ps]
        room = min(math.hypot(q[0], q[2] + c.TURN[2] - c.RIDER_Z) - RIDER_R
                   for k in s.TURNING if k in parts and k != "Ski" for p in parts[k][0] for a in (-LOCK, -LOCK / 2, 0, LOCK / 2, LOCK) for q in [turn(p, a)])
        print(f"{shape:8} seat top {h[0]:.3f} / {h[1]:.3f}   runner floor {min(p[1] for p in run):.3f}, z {min(floor):.2f} to {max(floor):.2f}   "
              f"length {max(ends) - min(ends):.3f} (z {min(ends):.2f} to {max(ends):.2f})   steering to pilot {room:.3f}   {sum(len(t) for _, t in parts.values())} triangles")
    for name in sorted({m for own in s.SHAPES.values() for m, _ in own.values()}):          # a face that is there twice shows in no picture
        ps, ts = mesh(name)
        faces = [tuple(sorted(tuple(round(x, 5) for x in ps[i]) for i in t)) for t in ts]
        if len(faces) > len(set(faces)):
            print(f"{name}: {len(faces) - len(set(faces))} triangles are there twice")
