"""The GT models (CB-15), for Tools/course.py: writes Assets/Models/GT/*.obj, all from the figures below. Ours: no licence, no credit.

Usage: python3 Tools/gt_models.py        (then `skate op asset.reimport . --path <file>` for a file that changed while the editor is open)

One mesh per colour, because a look is one colour per entity (GtLooks.kts):
  frame       paint: the shared low frame, two loops of tube round the seat, and the fork
  classic     paint: the classic shape's cowl, before the steering column
  ski         trim (the garage's Runners): one front ski, used twice
  rubber      dark: the seat, the wide rear track, the foot rests
  metal       grey: the axle, the ski legs, the steering column, the track's rollers
  wheel       dark: the steering wheel
Metres, +Z is forward, +X the side of RunnerR, 0 the middle of the GT's box. SNOW is where the snow is when it rides (measured). The skis
stand at x = +-SKI_X, where Snow.kts lays the two grooves of the trail.
"""
import math
import os

SNOW = -0.525
SKI_X, SKI_Z = 0.5, 0.66                # where a ski's leg stands: the place of the entities RunnerL and RunnerR
WHEEL_AT, WHEEL_TILT = (0.0, 0.43, 0.36), -30.0      # the steering wheel's hub, degrees round X from lying flat
FOLDER = "Assets/Models/GT"
SMOOTH = math.cos(math.radians(38))     # faces that meet at less are shaded as one curve


def add(a, b, k=1.0): return tuple(p + q * k for p, q in zip(a, b))
def sub(a, b): return add(a, b, -1.0)
def cross(a, b): return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]
def dot(a, b): return sum(p * q for p, q in zip(a, b))
def unit(a):
    n = math.sqrt(dot(a, a)) or 1.0
    return tuple(p / n for p in a)


def curve(points, step=5, closed=False):
    """A smooth line through the points (Catmull-Rom)."""
    n, out = len(points), []
    at = (lambda i: points[i % n]) if closed else (lambda i: points[max(0, min(n - 1, i))])
    for i in range(n if closed else n - 1):
        p0, p1, p2, p3 = (at(i + k) for k in (-1, 0, 1, 2))
        for s in range(step):
            t = s / step
            out.append(tuple(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3)
                             for a, b, c, d in zip(p0, p1, p2, p3)))
    return out if closed else out + [points[-1]]


class Mesh:
    def __init__(self):
        self.faces = []                 # lists of 3 or 4 points, counter-clockwise from outside

    def rings(self, rings, closed=False, caps=True):
        """A skin over rings of points of one length, each counter-clockwise seen from the end of the row."""
        n = len(rings[0])
        for a, b in zip(rings, rings[1:] + ([rings[0]] if closed else [])):
            for j in range(n):
                k = (j + 1) % n
                self.faces.append([a[j], a[k], b[k], b[j]])
        if caps and not closed:
            for r, last in ((rings[0], False), (rings[-1], True)):
                mid = tuple(sum(p[i] for p in r) / n for i in range(3))
                for j in range(n):
                    k = (j + 1) % n
                    self.faces.append([mid, r[j], r[k]] if last else [mid, r[k], r[j]])

    def tube(self, path, r, sides=10, closed=False):
        rings, side = [], None
        n = len(path)
        for i, p in enumerate(path):
            ahead = path[(i + 1) % n] if closed else path[min(i + 1, n - 1)]
            back = path[i - 1] if closed or i else p
            d = unit(sub(ahead, back))
            if side is None:
                side = unit(cross(d, (0, 1, 0) if abs(d[1]) < 0.9 else (0, 0, 1)))
            side = unit(sub(side, tuple(k * dot(side, d) for k in d)))      # carried along, so the tube does not twist
            up = cross(d, side)
            rings.append([add(add(p, side, r * math.cos(t)), up, r * math.sin(t)) for t in (2 * math.pi * j / sides for j in range(sides))])
        self.rings(rings, closed)

    def box(self, mid, half, bevel=0.02, turn=0.0, taper=1.0, corner=3):
        """A box with round edges; `turn` degrees round X; `taper`: how wide its front (+Z) is, 1 = as its back."""
        hx, hy, hz = half
        rows = []
        steps = [(-hz, -bevel)] + [(-hz + bevel * (1 - math.cos(a)), -bevel * (1 - math.sin(a))) for a in (math.pi / 6, math.pi / 3, math.pi / 2)]
        steps = steps + [(-z, inset) for z, inset in reversed(steps)]
        c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
        for z, inset in steps:
            x, y = (hx + inset) * (1 + (taper - 1) * (z + hz) / (2 * hz)), hy + inset
            r = min(bevel, x * 0.98, y * 0.98)
            ring = []
            for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
                for k in range(corner + 1):
                    a = math.radians(a0 + 90 * k / corner)
                    ring.append((sx * (x - r) + r * math.cos(a), sy * (y - r) + r * math.sin(a), z))
            rows.append([add(mid, (px, py * c - pz * s, py * s + pz * c)) for px, py, pz in ring])
        self.rings(rows)

    def bar(self, mid, half, up):
        """A plain box across the GT, five sides: not the one it lies on."""
        hx, hy, hz = half
        on = (0, -up[2], up[1])
        p = {(x, y, z): add(add(add(mid, (x * hx, 0, 0)), up, y * hy), on, z * hz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)}
        for f in (((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1)), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)),
                  ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1)), ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1)),
                  ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))):
            self.faces.append([p[c] for c in f])

    def write(self, name):
        key = lambda p: tuple(round(k, 4) for k in p)
        normals, at = [], {}
        for i, f in enumerate(self.faces):
            n = cross(sub(f[1], f[0]), sub(f[2], f[0]))
            normals.append(n if dot(n, n) > 1e-14 or len(f) == 3 else cross(sub(f[2], f[0]), sub(f[3], f[0])))
            for p in f:
                at.setdefault(key(p), set()).add(i)
        vs, ns, vi, ni, lines, tris = [], [], {}, {}, [], 0
        for i, f in enumerate(self.faces):
            here, out = unit(normals[i]), []
            if dot(normals[i], normals[i]) < 1e-14:
                continue
            for p in f:
                total = (0.0, 0.0, 0.0)
                for j in at[key(p)]:
                    if dot(unit(normals[j]), here) > SMOOTH:
                        total = add(total, normals[j])
                n = key(unit(total))
                if key(p) not in vi:
                    vi[key(p)] = len(vs) + 1
                    vs.append(key(p))
                if n not in ni:
                    ni[n] = len(ns) + 1
                    ns.append(n)
                out.append((vi[key(p)], ni[n]))
            for k in range(1, len(out) - 1):
                t = out[0], out[k], out[k + 1]
                if len({v for v, _ in t}) == 3:
                    lines.append("f " + " ".join(f"{v}/1/{n}" for v, n in t))
                    tris += 1
        os.makedirs(FOLDER, exist_ok=True)
        with open(f"{FOLDER}/{name}.obj", "w", newline="\n") as o:
            o.write(f"# Tools/gt_models.py makes this file\no {name}\n")
            o.writelines("v %.4f %.4f %.4f\n" % p for p in vs)
            o.write("vt 0 0\n")
            o.writelines("vn %.4f %.4f %.4f\n" % n for n in ns)
            o.write("\n".join(lines) + "\n")
        print(f"{name}: {tris} triangles")


def frame():
    m = Mesh()
    # The upper loop, round the seat: one tube from the head, back, round behind the seat, and forward again.
    half = [(0.07, 0.02, 0.60), (0.17, -0.05, 0.36), (0.235, -0.08, 0.05), (0.245, -0.08, -0.55), (0.225, -0.01, -0.92), (0.11, 0.03, -1.05)]
    m.tube(curve(half + [(-x, y, z) for x, y, z in reversed(half)]), 0.036)
    for s in (1, -1):
        # The lower loop, beside the track: where the feet rest, up to the upper one at both ends.
        m.tube(curve([(s * 0.09, -0.16, 0.66), (s * 0.24, -0.30, 0.46), (s * 0.34, -0.39, 0.20), (s * 0.35, -0.40, -0.60), (s * 0.31, -0.28, -0.88),
                      (s * 0.225, -0.02, -0.93)]), 0.032)
        for z in (-0.02, -0.58):
            m.tube([(s * 0.24, -0.08, z), (s * 0.35, -0.40, z - 0.04)], 0.022, sides=8)
    # The bumper: a loop before the axle, under the cowl.
    bumper = [(0.255, -0.312, 0.43), (0.26, -0.24, 0.72), (0.20, -0.19, 0.93), (0.08, -0.17, 1.01)]
    m.tube(curve(bumper + [(-x, y, z) for x, y, z in reversed(bumper)]), 0.03)
    # The head the steering column goes through.
    m.tube([(0, -0.24, 0.72), (0, 0.10, 0.52)], 0.058, sides=12)
    return m


def classic():
    """A cowl that bends down to the bumper, widest in its middle, a ridge along it."""
    m = Mesh()
    line = curve([(0, 0.10, 0.50), (0, 0.085, 0.62), (0, 0.03, 0.78), (0, -0.06, 0.92), (0, -0.14, 1.00)], step=4)
    wide = curve([(0.12, 0, 0), (0.19, 0, 0), (0.215, 0, 0), (0.18, 0, 0), (0.10, 0, 0)], step=4)
    rows = []
    for i, p in enumerate(line):
        d = unit(sub(line[min(i + 1, len(line) - 1)], line[max(i - 1, 0)]))
        up, w = (0, d[2], -d[1]), wide[i][0]
        rows.append([add((x * w, p[1], p[2]), up, h) for x, h in
                     ((1, -0.05), (1.03, -0.015), (0.94, 0.012), (0.5, 0.03), (0.32, 0.05), (-0.32, 0.05), (-0.5, 0.03), (-0.94, 0.012), (-1.03, -0.015), (-1, -0.05))])
    m.rings(rows)
    return m


def ski():
    """A slim ski, 1.25 m, its tip turned up; at 0 is the foot of its leg, SNOW is its sole."""
    m = Mesh()
    side = [(-0.50, 0.03), (-0.42, 0.0), (-0.1, 0.0), (0.22, 0.0), (0.38, 0.025), (0.52, 0.10), (0.62, 0.21), (0.67, 0.33)]
    line = curve([(0, y, z) for z, y in side], step=4)
    rows = []
    for i, (_, y, z) in enumerate(line):
        a, b = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
        d = unit(sub(b, a))
        up = (0, d[2], -d[1])
        t = i / (len(line) - 1)
        w = 0.075 * min(1.0, 0.45 + 5 * t, 0.5 + 4.5 * (1 - t))
        p = (0, y, z)
        # Thicker in the middle: a rib along its back.
        rows.append([add((x * w, p[1], p[2]), up, h) for x, h in ((1, 0.0), (1, 0.028), (0.45, 0.034), (0.3, 0.052), (-0.3, 0.052), (-0.45, 0.034), (-1, 0.028), (-1, 0.0))])
    m.rings(rows)
    return m


def rubber():
    m = Mesh()
    # The seat: a long pad, its back end raised.
    line = curve([(0, 0.0, 0.14), (0, -0.005, -0.15), (0, -0.005, -0.62), (0, 0.02, -0.86), (0, 0.10, -1.02)], step=5)
    rows = []
    for i, (_, y, z) in enumerate(line):
        t = i / (len(line) - 1)
        w = 0.20 * (0.72 + 0.28 * min(1.0, 3.0 * t))
        k = min(1.0, 0.55 + 7 * t, 0.55 + 7 * (1 - t))          # its ends are round
        rows.append([(w * k * math.copysign(abs(math.cos(a)) ** 0.55, math.cos(a)), y + 0.058 * k * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a)), z)
                     for a in (2 * math.pi * j / 18 for j in range(18))])
    m.rings([list(reversed(r)) for r in rows])
    # The track: a belt round two rollers, with ribs across.
    r, z0, z1, w = 0.135, -0.92, -0.16, 0.235
    mid = SNOW + r + 0.018
    loop = [(z1 + r * math.sin(a), mid - r * math.cos(a), math.sin(a), -math.cos(a)) for a in (math.pi * k / 10 for k in range(11))]
    loop += [(z0 - r * math.sin(a), mid + r * math.cos(a), -math.sin(a), math.cos(a)) for a in (math.pi * k / 10 for k in range(11))]
    m.rings([[(x, y - ny * h, z - nz * h) for x, h in ((-w, 0), (w, 0), (w, 0.03), (-w, 0.03))] for z, y, nz, ny in loop], closed=True)
    long = z1 - z0
    round_ = math.pi * r
    count = 26
    for i in range(count):
        d = (i + 0.5) / count * 2 * (long + round_)
        if d < round_: a = d / r; z, y, nz, ny = z1 + r * math.sin(a), mid - r * math.cos(a), math.sin(a), -math.cos(a)
        elif d < round_ + long: z, y, nz, ny = z1 - (d - round_), mid + r, 0.0, 1.0
        elif d < 2 * round_ + long: a = (d - round_ - long) / r; z, y, nz, ny = z0 - r * math.sin(a), mid + r * math.cos(a), -math.sin(a), math.cos(a)
        else: z, y, nz, ny = z0 + (d - 2 * round_ - long), mid - r, 0.0, -1.0
        m.bar((0, y + ny * 0.006, z + nz * 0.006), (w - 0.008, 0.013, 0.02), (0, ny, nz))
    for s in (1, -1):                   # foot rests
        m.box((s * 0.40, -0.36, 0.17), (0.075, 0.022, 0.08), bevel=0.015, turn=12)
    return m


def metal():
    m = Mesh()
    m.tube([(-0.40, -0.25, 0.66), (0.40, -0.25, 0.66)], 0.03)
    for s in (1, -1):
        m.tube(curve([(s * 0.38, -0.25, 0.66), (s * 0.47, -0.27, 0.66), (s * SKI_X, -0.34, SKI_Z), (s * SKI_X, SNOW + 0.05, SKI_Z)]), 0.028)
        m.box((s * SKI_X, SNOW + 0.055, SKI_Z), (0.035, 0.025, 0.10), bevel=0.012)
        m.tube([(s * 0.36, -0.40, -0.16), (s * 0.2, SNOW + 0.153, -0.16)], 0.022, sides=8)
        m.tube([(s * 0.33, -0.36, -0.80), (s * 0.2, SNOW + 0.153, -0.92)], 0.022, sides=8)
    for z in (-0.16, -0.92):            # the rollers inside the track
        m.tube([(-0.215, SNOW + 0.153, z), (0.215, SNOW + 0.153, z)], 0.10, sides=14)
    m.tube([(0, 0.08, 0.53), WHEEL_AT], 0.028)
    return m


def wheel():
    """Lies flat round 0; its hub's stem goes down."""
    m = Mesh()
    r = 0.24
    m.tube([(r * math.sin(a), 0.03, r * math.cos(a)) for a in (2 * math.pi * k / 26 for k in range(26))], 0.026, closed=True)
    for a in (90, 210, 330):            # three spokes, one toward the rider
        s, c = math.sin(math.radians(a + 90)), math.cos(math.radians(a + 90))
        m.tube([(0.03 * s, 0.0, 0.03 * c), (0.12 * s, 0.008, 0.12 * c), (r * s, 0.03, r * c)], 0.02, sides=8)
    m.tube([(0, -0.03, 0), (0, 0.022, 0)], 0.06, sides=14)
    return m


def write():
    for part in (frame, classic, ski, rubber, metal, wheel):
        part().write(part.__name__)


if __name__ == "__main__":
    write()
