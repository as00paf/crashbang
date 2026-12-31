"""The pictures and the mesh of the snow effects (CB-14, Snow.kts): a powder puff and a star.

Usage: python3 Tools/snow_art.py        writes Assets/Textures/snow_puff.png and snow_star.png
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


if __name__ == "__main__":
    puff("Assets/Textures/snow_puff.png")
    star("Assets/Textures/snow_star.png")
