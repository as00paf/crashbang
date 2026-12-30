"""The snow of a mountain with bends (CB-19, CB-27), for Tools/course.py: the line, its cross-section, and the meshes.

A bend cannot be made of tilted slabs (two of them meet with a step at the walls), so a run with bends is a mesh, written as .obj files:
rows of vertices across the line, a few metres apart. course.py keeps its tables: a place is (x, z) as on a straight mountain, where x
is the metres right of the middle and START_Z - z the metres down the line; world() turns that into the world.
"""
import math
import os

STEP = 3.0          # metres between two rows
BLEND = 14.0        # metres either side of a joint over which one cross-section turns into the next
# Cross-sections: how high the snow is at the left wall, at the right wall, and how far from the middle it stays flat.
SHAPES = {"flat": (0.0, 0.0, 8.0), "bowl": (4.5, 4.5, 3.0), "gully": (5.5, 5.5, 9.0)}
BERM = 4.5          # a "berm" is high on the outside of its bend only
CHASM = 16.0        # how deep a gap is
NET = 2.2           # how much higher the wall is where the snow rises to it: whoever does not brake would fly over the fence


class Line:
    def __init__(self, segments, half_width, start_z, net=NET, gaps=()):
        """segments: (slope length m, pitch degrees down, turn degrees (+ = right), shape); gaps: which of them have no snow (CB-27)"""
        self.net, self.gaps = net, gaps
        self.w, self.start_z = half_width, start_z
        self.rows, self.joints, self.shapes = [], [0.0], []
        x, y, z, head, down = 0.0, 0.0, start_z, 0.0, 0.0
        self.rows.append([down, x, y, z, head])
        for length, pitch, turn, shape in segments:
            flat = length * math.cos(math.radians(pitch))
            n = max(1, round(flat / STEP))
            d, t = flat / n, math.radians(turn) / n
            for _ in range(n):
                mid = head + t / 2
                x, z = x + math.sin(mid) * d, z - math.cos(mid) * d
                y -= math.tan(math.radians(pitch)) * d
                head, down = head + t, down + d
                self.rows.append([down, x, y, z, head])
            self.joints.append(down)
            self.shapes.append(((BERM, 0.0, 4.0) if turn > 0 else (0.0, BERM, 4.0)) if shape == "berm" else SHAPES[shape])
        for r in self.rows:
            r[2] -= y
        self.length = down

    def row(self, down):
        """(x, y, z, heading) of the middle, `down` metres down; straight on before the start and past the end."""
        rows = self.rows
        if down <= 0 or down >= self.length:
            r = rows[0] if down <= 0 else rows[-1]
            e = down - r[0]
            return r[1] + math.sin(r[4]) * e, r[2], r[3] - math.cos(r[4]) * e, r[4]
        lo, hi = 0, len(rows) - 1
        while hi - lo > 1:
            m = (lo + hi) // 2
            lo, hi = (m, hi) if rows[m][0] <= down else (lo, m)
        a, b = rows[lo], rows[hi]
        k = (down - a[0]) / (b[0] - a[0])
        return tuple(a[i] + (b[i] - a[i]) * k for i in (1, 2, 3, 4))

    def section(self, down):
        j = self.joints
        i = next((i for i in range(len(self.shapes)) if down <= j[i + 1]), len(self.shapes) - 1)
        for near, other in ((j[i], i - 1), (j[i + 1], i + 1)):
            if abs(down - near) < BLEND and 0 <= other < len(self.shapes):
                k = 0.5 + abs(down - near) / BLEND / 2
                k = k * k * (3 - 2 * k)
                return [a * k + b * (1 - k) for a, b in zip(self.shapes[i], self.shapes[other])]
        return self.shapes[i]

    def lift(self, side, down):
        """How much higher than the middle the snow is there."""
        left, right, flat = self.section(down)
        k = max(0.0, abs(side) - flat) / (self.w - flat)
        return (right if side > 0 else left) * k * k

    def wall(self, right, down, height):
        """The wall's height above the snow at its foot; `height` where the run is flat."""
        return height + self.net * min(1.0, self.lift(self.w if right else -self.w, down) / BERM)

    def world(self, side, down):
        """(x, y, z, heading in degrees, + = right of -Z) of the snow."""
        x, y, z, h = self.row(down)
        return x + math.cos(h) * side, y + self.lift(side, down), z + math.sin(h) * side, math.degrees(h)

    def nearest(self, x, z):
        """(distance to the middle, side, down) of a place in the world."""
        r = min(self.rows, key=lambda r: (r[1] - x) ** 2 + (r[3] - z) ** 2)
        dx, dz = x - r[1], z - r[3]
        return math.hypot(dx, dz), dx * math.cos(r[4]) + dz * math.sin(r[4]), r[0] + dx * math.sin(r[4]) - dz * math.cos(r[4])

    def check(self):
        """Two legs need room for both runs and the mountain between; a bend needs an inside."""
        need = 2 * self.w + 10
        for i, a in enumerate(self.rows):
            for b in self.rows[i + 1:]:
                if b[0] - a[0] > 1.6 * need and math.hypot(a[1] - b[1], a[3] - b[3]) < need:
                    raise SystemExit(f"legs too close: {a[0]:.0f} m and {b[0]:.0f} m down are {math.hypot(a[1] - b[1], a[3] - b[3]):.0f} m apart")
        for a, b in zip(self.rows, self.rows[1:]):
            if a[4] != b[4] and (b[0] - a[0]) / abs(b[4] - a[4]) < self.w + 8:
                raise SystemExit(f"bend too tight at {a[0]:.0f} m")
        if any(abs(r[1]) > 480 or abs(r[3]) > 480 for r in self.rows):
            raise SystemExit("the run leaves the valley's terrain")

    def in_gap(self, down):
        return any(self.joints[i] < down < self.joints[i + 1] for i in self.gaps)

    def ground(self, x, z):
        """The mountain beside the run: just under the walls, and between two legs a slope from one to the other."""
        d, side, down = self.nearest(x, z)
        side = max(-self.w, min(self.w, side))
        near = self.row(down)[1] + self.lift(side, down) if 0 < down < self.length else self.row(down)[1]
        if self.in_gap(down) and d < self.w + 12:
            return near - CHASM
        if d < self.w + 5:
            return near - 2.5
        total = weight = 0.0
        for r in self.rows[::3]:
            q = 1 / ((r[1] - x) ** 2 + (r[3] - z) ** 2) ** 3
            total, weight = total + q * r[2], weight + q
        k = min((d - self.w - 5) / 25, 1.0)
        return (near - 2.5) * (1 - k) + (total / weight - 2.5) * k


class Mesh:
    def __init__(self):
        self.v, self.f = [], []

    def grid(self, rows, flip=False):
        """Rows of points of one length; the faces look up when each row runs to the right and the rows go down."""
        base, n = len(self.v), len(rows[0])
        for r in rows:
            self.v += r
        for i in range(len(rows) - 1):
            for j in range(n - 1):
                a = base + i * n + j
                quad = (a, a + 1, a + n + 1), (a, a + n + 1, a + n)
                self.f += [(q[0], q[2], q[1]) for q in quad] if flip else list(quad)

    def write(self, path, tile=4.0):
        normals = [[0.0, 0.0, 0.0] for _ in self.v]
        for f in self.f:
            a, b, c = (self.v[i] for i in f)
            u, w = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
            n = u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]
            for i in f:
                for k in range(3):
                    normals[i][k] += n[k]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="\n") as out:
            out.write("# Tools/bends.py makes this file\no " + os.path.basename(path)[:-4] + "\n")
            for p in self.v:
                out.write("v %.3f %.3f %.3f\n" % tuple(p))
            for p in self.v:
                out.write("vt %.3f %.3f\n" % (p[0] / tile, p[2] / tile))
            for n in normals:
                size = math.sqrt(sum(k * k for k in n)) or 1.0
                out.write("vn %.3f %.3f %.3f\n" % tuple(k / size for k in n))
            for f in self.f:
                out.write("f " + " ".join(f"{i + 1}/{i + 1}/{i + 1}" for i in f) + "\n")


def meshes(line, folder, wall_height):
    """Writes the meshes of the run; returns [(segment, part, path)]: per segment Floor, FenceL, FenceR and Bank (for a gap only
    Cliff, its two faces), and once Body."""
    out = []
    w, across = line.w, 22
    for i, (top, end) in enumerate(zip(line.joints, line.joints[1:])):
        downs = [r[0] for r in line.rows if top - 1e-6 <= r[0] <= end + 1e-6]
        if i in line.gaps:
            cliff = Mesh()
            for d, flip in ((downs[0], False), (downs[-1], True)):
                top_row = [line.world(-w - 4 + (2 * w + 8) * j / across, d)[:3] for j in range(across + 1)]
                cliff.grid([top_row, [(x, y - CHASM - 3, z) for x, y, z in top_row]], flip=flip)
            path = f"{folder}/seg_{i:02d}_cliff.obj"
            cliff.write(path)
            out.append((i, "Cliff", path))
            continue
        floor = Mesh()
        floor.grid([[line.world(-w + 2 * w * j / across, d)[:3] for j in range(across + 1)] for d in downs])
        parts = {"Floor": floor, "Bank": Mesh()}
        for name, s in (("FenceL", -1), ("FenceR", 1)):
            fence = Mesh()
            # A wall 0.5 m thick: its inner side, top and outer side, each with its own vertices (sharp edges).
            def edge(side, up, d):
                x, _, z, _ = line.world(s * side, d)
                return x, line.world(s * w, d)[1] + up, z
            top_at = {d: line.wall(s > 0, d, wall_height) for d in downs}
            for (a, ya), (b, yb) in (((w, -0.5), (w, None)), ((w, None), (w + 0.5, None)), ((w + 0.5, None), (w + 0.5, -1.0))):
                fence.grid([[edge(a, top_at[d] if ya is None else ya, d), edge(b, top_at[d] if yb is None else yb, d)] for d in downs], flip=s < 0)
            for d, turned in ((downs[0], s > 0), (downs[-1], s < 0)):                  # its ends
                fence.grid([[edge(w, top_at[d], d), edge(w + 0.5, top_at[d], d)], [edge(w, -0.5, d), edge(w + 0.5, -0.5, d)]], flip=turned)
            parts[name] = fence
            parts["Bank"].grid([[edge(w + 0.4, 0.0, d), edge(w + 4.0, -6.0, d)] for d in downs], flip=s < 0)
        for name, m in parts.items():
            path = f"{folder}/seg_{i:02d}_{name.lower()}.obj"
            m.write(path)
            out.append((i, name, path))
    xs, zs = [r[1] for r in line.rows], [r[3] for r in line.rows]
    cell, margin = 6.0, 75.0
    x0, z0 = min(xs) - margin, min(zs) - 10
    nx, nz = int((max(xs) + margin - x0) / cell) + 1, int((max(zs) + 30 - z0) / cell) + 1
    body = Mesh()
    body.grid([[(x0 + i * cell, line.ground(x0 + i * cell, z0 + k * cell), z0 + k * cell) for i in range(nx + 1)] for k in range(nz, -1, -1)])
    body.write(f"{folder}/body.obj", tile=12.0)
    out.append((-1, "Body", f"{folder}/body.obj"))
    return out
