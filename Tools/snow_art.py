"""The pictures and the mesh of the snow effects (CB-14, Snow.kts): a powder puff, a star, and a strip of trail (the two grooves of a GT's runners).

Usage: python3 Tools/snow_art.py        writes Assets/Textures/snow_puff.png, snow_star.png, snow_track.png and Assets/Models/snow_track.obj
Then:  python3 Tools/course.py snow_prefabs <out.jsonl> && skate batch . <out.jsonl>
"""
import math
import random

from PIL import Image, ImageDraw, ImageFilter


def puff(path, size=128):
    """A lump of powder: white above, the blue of snow in the shade below, very soft at the edge. The scene lights it (CB-30), so in the sun it has the snow's
    own colour and only this shade shows it: a wide one, since a thin one at the edge looks like a bubble."""
    dice, big = random.Random(14), size * 2
    alpha, shade = Image.new("L", (big, big), 0), Image.new("L", (big, big), 0)
    a, s = ImageDraw.Draw(alpha), ImageDraw.Draw(shade)
    for i in range(7):
        turn, r = i * 2 * math.pi / 7, big * dice.uniform(0.12, 0.21)
        x, y = big / 2 + math.cos(turn) * big * 0.23, big / 2 + math.sin(turn) * big * 0.23
        a.ellipse((x - r, y - r, x + r, y + r), fill=255)
        s.ellipse((x - r * 0.9, y - r * 1.3, x + r * 0.9, y - r * 0.1), fill=255)
    a.ellipse([big * 0.28] * 2 + [big * 0.72] * 2, fill=255)
    s.ellipse((big * 0.3, big * 0.14, big * 0.7, big * 0.44), fill=255)
    alpha, shade = alpha.filter(ImageFilter.GaussianBlur(big * 0.04)), shade.filter(ImageFilter.GaussianBlur(big * 0.06))
    out = Image.composite(Image.new("RGB", (big, big), (255, 255, 255)), Image.new("RGB", (big, big), (140, 166, 208)), shade)
    out.putalpha(alpha)
    out.resize((size, size), Image.LANCZOS).save(path)


def star(path, size=128):
    big = size * 4
    img = Image.new("RGBA", (big, big), (255, 199, 44, 0))
    d = ImageDraw.Draw(img)

    def points(r):
        return [(big / 2 + math.sin(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.5),
                 big * 0.52 - math.cos(i * math.pi / 5) * r * (1 if i % 2 == 0 else 0.5)) for i in range(10)]
    d.polygon(points(big * 0.49), fill=(150, 84, 0, 255))
    d.polygon(points(big * 0.38), fill=(255, 199, 44, 255))
    d.polygon(points(big * 0.2), fill=(255, 240, 170, 255))
    img.resize((size, size), Image.LANCZOS).save(path)


# Across one groove: metres from its middle, height, colour. The outer edge is snow colour and lies a little under the snow.
SNOW, RIM, DEEP = (237, 245, 255), (255, 255, 255), (168, 190, 222)
ACROSS = [(-0.17, -0.04, SNOW), (-0.095, 0.045, RIM), (-0.05, 0.012, DEEP), (0.05, 0.012, DEEP), (0.095, 0.045, RIM), (0.17, -0.04, SNOW)]
GROOVES = [(-0.5, 1.0), (0.0, 1.25), (0.5, 1.0)]        # the two rear runners and the front ski (CB-15): where, how wide


def track(png, obj):
    width = 64
    img = Image.new("RGB", (width, 4))
    lo, hi = ACROSS[0][0], ACROSS[-1][0]
    for px in range(width):
        x = lo + (hi - lo) * px / (width - 1)
        i = max(k for k in range(len(ACROSS) - 1) if ACROSS[k][0] <= x + 1e-9)
        k = (x - ACROSS[i][0]) / (ACROSS[i + 1][0] - ACROSS[i][0])
        c = tuple(round(p + (q - p) * min(k, 1)) for p, q in zip(ACROSS[i][2], ACROSS[i + 1][2]))
        for py in range(4):
            img.putpixel((px, py), c)
    img.save(png)
    v, vt, vn, f = [], [], [], []
    for side, wide in GROOVES:
        for (x0, y0, _), (x1, y1, _) in zip(ACROSS, ACROSS[1:]):
            n = len(v)
            x0, x1 = x0 * wide, x1 * wide
            size = math.hypot(x1 - x0, y1 - y0)
            for x, y, z in ((x0, y0, -0.5), (x0, y0, 0.5), (x1, y1, 0.5), (x1, y1, -0.5)):
                v.append(f"v {side + x:.4f} {y:.4f} {z:.4f}")
                vt.append(f"vt {(x / wide - lo) / (hi - lo):.4f} {z + 0.5:.1f}")
                vn.append(f"vn {-(y1 - y0) / size:.4f} {(x1 - x0) / size:.4f} 0.0")
            a, b, c, d = (f"{n + i}/{n + i}/{n + i}" for i in (1, 2, 3, 4))
            f += [f"f {a} {b} {c}", f"f {a} {c} {d}"]
    with open(obj, "w") as out:
        out.write("# The trail of a GT's two runners and front ski, 1 m long (Tools/snow_art.py)\no Track\n" + "\n".join(v + vt + vn + f) + "\n")


if __name__ == "__main__":
    puff("Assets/Textures/snow_puff.png")
    star("Assets/Textures/snow_star.png")
    track("Assets/Textures/snow_track.png", "Assets/Models/snow_track.obj")
