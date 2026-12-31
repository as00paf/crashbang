#!/usr/bin/env python3
"""The rough top of the Retro's seat pads (CB-32): Assets/Textures/gt_grit.png, a normal map that repeats, ours, no licence. No library needed.
And gt_stipple.png (CB-34), the same grains as light and dark: a grain of one colour is only a flat grey from a metre away.
  python3 Tools/models/art.py
One picture covers 25 cm (uv.py lays 4 a metre): grains of about 2 mm, sharp and uneven, as on sanded rubber."""
import math, random, struct, zlib

SIZE, GRAINS = 512, 15000
r = random.Random(32)
h = [[0.0] * SIZE for _ in range(SIZE)]
for _ in range(GRAINS):                                     # small cones, dropped anywhere; the higher one shows
    x, y, size, top = r.randrange(SIZE), r.randrange(SIZE), r.uniform(1.5, 3.4), r.uniform(0.4, 1.0)
    for j in range(-4, 5):
        for i in range(-4, 5):
            k = top * (1 - math.hypot(i, j) / size)
            row = h[(y + j) % SIZE]
            if k > row[(x + i) % SIZE]:
                row[(x + i) % SIZE] = k
rows, spots = [], []
for y in range(SIZE):
    out, dots = bytearray(b"\0"), bytearray(b"\0")
    for x in range(SIZE):
        dx, dy = h[y][(x + 1) % SIZE] - h[y][x - 1], h[(y + 1) % SIZE][x] - h[y - 1][x]
        k = 1 / math.sqrt(dx * dx + dy * dy + 1)
        out += bytes(int(127.5 + 127.5 * c * k + 0.5) for c in (-dx, dy, 1))
        dots += bytes([int(208 + 47 * min(1.0, h[y][x] * 1.25))] * 3)
    rows.append(bytes(out))
    spots.append(bytes(dots))
chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))
for name, lines in (("grit", rows), ("stipple", spots)):
    with open(f"Assets/Textures/gt_{name}.png", "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(lines), 9)) + chunk(b"IEND", b""))
