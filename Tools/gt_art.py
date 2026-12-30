#!/usr/bin/env python3
"""The grain of the GT's materials (CB-15): normal maps that repeat, ours, no licence. No library needed.
  python3 Tools/gt_art.py      writes Assets/Textures/gt_padding.png (the seat's vinyl) and gt_plastic.png (moulded plastic)
One picture covers 25 cm (Tools/models/uv.py lays 4 a metre)."""
import math, random, struct, zlib

SIZE = 512


def png(path, rows):
    raw = b"".join(b"\0" + bytes(r) for r in rows)
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def cells(n, seed):
    """Pebbles: n x n cells, high in the middle of a cell and low where two meet."""
    r = random.Random(seed)
    at = [[(r.random() * 0.8 + 0.1, r.random() * 0.8 + 0.1) for _ in range(n)] for _ in range(n)]
    out = []
    for y in range(SIZE):
        row = []
        v = y * n / SIZE
        for x in range(SIZE):
            u = x * n / SIZE
            near = sorted((i + at[j % n][i % n][0] - u) ** 2 + (j + at[j % n][i % n][1] - v) ** 2
                          for j in range(int(v) - 1, int(v) + 2) for i in range(int(u) - 1, int(u) + 2))[:2]
            row.append(min(1.0, (math.sqrt(near[1]) - math.sqrt(near[0])) * 2.5) ** 0.6)
        out.append(row)
    return out


def normals(path, h, depth):
    rows = []
    for y in range(SIZE):
        row = []
        for x in range(SIZE):
            dx = (h[y][(x + 1) % SIZE] - h[y][x - 1]) * depth
            dy = (h[(y + 1) % SIZE][x] - h[y - 1][x]) * depth
            k = 1 / math.sqrt(dx * dx + dy * dy + 1)
            row += [int(127.5 + 127.5 * c * k + 0.5) for c in (-dx, dy, 1)]
        rows.append(row)
    png(path, rows)


normals("Assets/Textures/gt_padding.png", cells(36, 1), 1.0)       # pebbles of 7 mm
normals("Assets/Textures/gt_plastic.png", cells(110, 2), 0.22)     # 2 mm, faint
