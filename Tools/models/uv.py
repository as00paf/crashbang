#!/usr/bin/env python3
"""Texture coordinates for a sculta .glb (CB-15): each triangle is laid flat along the axis it faces most, so a grain has the same size everywhere.
  python3 Tools/models/uv.py file.glb [how much darker a hollow is, 0 to 1] [piece.glb[@r,g,b] ...]
With pieces, file.glb is made of them, side by side in one mesh, each in its own colour (vertex colours: the material's is multiplied by them).
Also the shade in hollows, as vertex colours: the engine's light does not get darker in a groove, and one flat colour hides it, below most of all.
sculta's own unwrap() packs every part into one square: a grain would have another size on each part."""
import json, math, os, struct, sys

path, shade, scale = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.0, float(os.environ.get("GRAIN") or 4)      # scale: repeats of the grain a metre
pos, nor, idx, tint = [], [], [], []
for piece in sys.argv[3:] or [path]:
    name, _, colour = piece.partition("@")
    data = open(name, "rb").read()
    n = struct.unpack_from("<I", data, 12)[0]
    doc, blob = json.loads(data[20:20 + n]), data[20 + n + 8:]

    def read(i):
        a = doc["accessors"][i]
        v = doc["bufferViews"][a["bufferView"]]
        k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        f = {5126: "f", 5125: "I", 5123: "H"}[a["componentType"]]
        at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        flat = struct.unpack_from(f"<{a['count'] * k}{f}", blob, at)
        return flat if k == 1 else [flat[j:j + k] for j in range(0, len(flat), k)]

    prim = doc["meshes"][0]["primitives"][0]
    idx += [i + len(pos) for i in read(prim["indices"])]
    new = read(prim["attributes"]["POSITION"])
    pos += new
    nor += read(prim["attributes"]["NORMAL"])
    tint += [tuple(map(float, colour.split(","))) if colour else (1.0, 1.0, 1.0)] * len(new)
coloured = any("@" in a for a in sys.argv[3:])
# How hollow each vertex is: its neighbours within 3 cm, seen from its own face, stand in front of it (1) or lie behind it (below 0).
near, where = {}, lambda i: tuple(round(x, 5) for x in pos[i])
for t in range(0, len(idx), 3):
    for i in idx[t:t + 3]:
        near.setdefault(where(i), set()).update(where(j) for j in idx[t:t + 3] if j != i)


def light(i):
    p, m, sums = where(i), nor[i], []
    for q in near[p]:
        d = [q[j] - p[j] for j in range(3)]
        size = math.sqrt(sum(x * x for x in d))
        if 1e-6 < size < 0.03:
            sums.append(max(0.0, sum(d[j] * m[j] for j in range(3)) / size))
    k = 1 - shade * min(1.0, 1.6 * sum(sums) / len(sums)) if sums else 1.0
    return (*(k * x for x in tint[i]), 1.0)


U = {0: (2, 1), 1: (0, 2), 2: (0, 1)}      # the axis a triangle faces: the axes its u and v run along
made, P, N, T, UV, C, out = {}, [], [], [], [], [], []
for t in range(0, len(idx), 3):
    a, b, c = (pos[i] for i in idx[t:t + 3])
    e, f = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
    face = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]
    axis = max(range(3), key=lambda i: abs(face[i]))
    for i in idx[t:t + 3]:
        if (i, axis) not in made:
            made[i, axis] = len(P)
            p, m, (u, w) = pos[i], nor[i], U[axis]
            tan = [0.0, 0.0, 0.0]
            tan[u] = 1.0
            d = m[u]
            tan = [tan[j] - m[j] * d for j in range(3)]
            size = math.sqrt(sum(x * x for x in tan)) or 1.0
            tan = [x / size for x in tan]
            cross = m[(w + 1) % 3] * tan[(w + 2) % 3] - m[(w + 2) % 3] * tan[(w + 1) % 3]
            P.append(p); N.append(m); T.append((*tan, 1.0 if cross >= 0 else -1.0))
            C.append(light(i))
            UV.append((p[u] * scale, -p[w] * scale))
        out.append(made[i, axis])

views, accessors, body = [], [], b""


def put(rows, kind, code, target, **more):
    global body
    flat = [x for r in rows for x in r] if kind != "SCALAR" else rows
    raw = struct.pack(f"<{len(flat)}{'f' if code == 5126 else 'I'}", *flat)
    views.append({"buffer": 0, "byteOffset": len(body), "byteLength": len(raw), "target": target})
    accessors.append({"bufferView": len(views) - 1, "componentType": code, "count": len(rows), "type": kind, **more})
    body += raw
    return len(views) - 1


prim["attributes"] = {
    "POSITION": put(P, "VEC3", 5126, 34962, min=[min(p[i] for p in P) for i in range(3)], max=[max(p[i] for p in P) for i in range(3)]),
    "NORMAL": put(N, "VEC3", 5126, 34962), "TANGENT": put(T, "VEC4", 5126, 34962), "TEXCOORD_0": put(UV, "VEC2", 5126, 34962)}
if shade or coloured:
    prim["attributes"]["COLOR_0"] = put(C, "VEC4", 5126, 34962)
prim["indices"] = put(out, "SCALAR", 5125, 34963)
doc.update(accessors=accessors, bufferViews=views, buffers=[{"byteLength": len(body)}])
doc["meshes"][0].pop("extras", None)       # sculta's notes on its surfaces: half the file, and nobody reads them here
text = json.dumps(doc, separators=(",", ":")).encode()
text += b" " * (-len(text) % 4)
with open(path, "wb") as f:
    f.write(struct.pack("<4sII", b"glTF", 2, 28 + len(text) + len(body)) + struct.pack("<I4s", len(text), b"JSON") + text
            + struct.pack("<I4s", len(body), b"BIN\0") + body)
print(f"{path}: {len(out) // 3} triangles, {len(P)} vertices")
