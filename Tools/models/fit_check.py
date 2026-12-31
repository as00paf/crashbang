"""Does every part fit on every sled (CB-32, CB-34)? Each pair of choices of two slots is measured, turned from lock to lock in nine steps, on the exported parts:
two parts cut into each other or they do not, whatever the other slots hold, so the pairs cover every sled that can be put together.
  "/mnt/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" --background --factory-startup --python Tools/models/fit_check.py -- [out.md]
For its triangle trees and nothing else: no scene, no file is saved. Run from the project folder. Exit 1 when a pair does not fit.
JOINTS are the places where parts go into each other on purpose; there only what shows outside counts."""
import math, os, sys

sys.path.insert(0, os.path.join(os.getcwd(), "Tools", "models"))
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import shapes_check as k
import shapes_scene as s

ANGLES = [k.LOCK * i / 4 for i in range(-4, 5)]
c = s.c
UP = Vector((0, 1, 0))


class Part:
    def __init__(self, name, mesh):
        p, t = k.mesh(mesh)
        self.name, self.mesh, self.turns = name, mesh, name in s.TURNING
        at = c.TURN if self.turns else ({"RunnerL": -0.5, "RunnerR": 0.5}.get(name, 0), c.SNOW_Y, c.SLED_Z)
        self.t = [tuple(x) for x in t]
        self.at = {a: [Vector(k.turn(q, a) if self.turns else q) + Vector(at) for q in p] for a in (ANGLES if self.turns else (0,))}
        self.tree = {a: BVHTree.FromPolygons(q, self.t) for a, q in self.at.items()}

    def pose(self, a):
        return a if self.turns else 0


def inside(tree, p):
    """How deep p lies in the closed mesh, 0 outside: the faces above it, those that face up less those that face down."""
    at, n = p.copy(), 0
    for _ in range(60):
        hit, normal, _, _ = tree.ray_cast(at, UP)
        if hit is None:
            break
        n += 1 if normal.y > 0 else -1
        at = hit + UP * 1e-5
    return tree.find_nearest(p)[3] if n > 0 else 0.0


def reach(p):
    """A point about the steering axis: how far along it, how far from it."""
    d = p - Vector(c.TURN)
    along = d.y * 0.766 - d.z * 0.643
    return along, (d - Vector((0, 0.766, -0.643)) * along).length


def joint(a, b, p):
    """A place where these two go into each other on purpose."""
    names = {a.name, b.name}
    along, r = reach(p)
    if names & {"Steer", "Comet_Grips"} and names & {"Rocket_Nose", "Rocket_Trim", "Shark_Nose", "Shark_Fin", "Frame", "Strut"} and r < 0.05 and along < 0.25:
        return True                                                                 # the column goes down through the nose and the frame's head
    if names & {"Strut"} and names & {"Rocket_Nose", "Shark_Nose", "Frame", "Ski", "Steer", "Comet_Grips", "Brake"}:
        return True                                                                 # the strut, inside the nose and the head, and in the ski's socket
    if names & {"Frame"} and names & {"Body", "Retro_Pads", "Comet_Pads"} and p.y > c.SNOW_Y + 0.31:
        return True                                                                 # the tubes carry the seat from inside
    if names & {"Frame", "Brake"} and names & {"Rocket_Nose", "Shark_Nose", "RunnerL", "RunnerR"}:
        return True                                                                 # and the nose, and lie in the runners
    if names & {"Rocket_Nose", "Shark_Nose", "Shark_Fin"} and names & {"RunnerL", "RunnerR"}:
        return True                                                                 # the wings cover the runners' tips: see tips()
    return names <= {"Steer", "Retro_Bar"} or names <= {"Steer", "Comet_Grips"} or names <= {"Body", "Retro_Pads", "Comet_Pads"} or names <= {"Frame", "Brake"} \
        or names <= {"Rocket_Nose", "Rocket_Trim"} or names <= {"Shark_Nose", "Shark_Fin"}      # one part made of two


def measure(a, b):
    """(deepest cut outside the joints, nearest distance when there is none, the angle)."""
    worst, near = (0.0, None), 9.0
    for angle in ANGLES if a.turns or b.turns else (0,):
        x, y = a.pose(angle), b.pose(angle)
        ta, tb = a.tree[x], b.tree[y]
        for i, j in ta.overlap(tb):
            m = sum((a.at[x][n] for n in a.t[i]), Vector()) / 3
            q = min((sum((b.at[y][n] for n in b.t[j]), Vector()) / 3, m), key=lambda v: reach(v)[1])
            if not joint(a, b, q) and not joint(a, b, m):
                depth = max([inside(tb, a.at[x][n]) for n in a.t[i]] + [inside(ta, b.at[y][n]) for n in b.t[j]] + [0.0005])
                worst = max(worst, (depth, angle), key=lambda w: w[0])
        for q in a.at[x][::3]:
            if not joint(a, b, q):
                near = min(near, tb.find_nearest(q, 0.5)[3] or 9.0)
        if a.turns and b.turns:
            break
    return worst[0], near, worst[1]


def tips(nose, runner):
    """How far a runner's tip shows through the top of the wing that covers it."""
    out = 0.0
    for q in runner.at[0]:
        hit = nose.tree[0].ray_cast(q + UP * 0.5, -UP)
        if hit[0] and q.y > hit[0].y and hit[0].y > c.SNOW_Y + 0.29 and hit[1].y > 0.3:
            out = max(out, q.y - hit[0].y)
    return out


def main():
    cache = {}
    def part(name, mesh):
        return cache.setdefault((name, mesh), Part(name, mesh))
    fixed = {"Every sled": {**s.COMMON, "Frame": ("frame", "")}}
    slots = {n: {ch: p for ch, p in s.SLOTS[n].items() if p} for n in ("Steering", "Seat", "Nose", "Skis")}
    slots["Skis"] = {n: slots["Skis"][n] for n in ("Classic", "Retro", "Comet")}             # the Rocket and the Shark have the Classic's
    slots["Common"] = fixed
    names, bad, rows = list(slots), 0, []
    for i, one in enumerate(names):
        for two in names[i:]:
            for ca, pa in slots[one].items():
                for cb, pb in slots[two].items():
                    if one == two and (ca != cb or one == "Common"):
                        continue
                    cut, near, at, where = 0.0, 9.0, None, ""
                    for na, (ma, _) in pa.items():
                        for nb, (mb, _) in pb.items():
                            if one == two and na >= nb:
                                continue
                            a, b = part(na, ma), part(nb, mb)
                            d, n, g = measure(a, b)
                            if d > cut:
                                cut, at, where = d, g, f"{ma} / {mb}"
                            near = min(near, n)
                            if one == "Nose" and nb.startswith("Runner") and na.endswith("_Nose") and (t := tips(a, b)) > max(cut, 0.0005):
                                cut, at, where = t, 0, f"{mb} through the top of {ma}"
                    ok = cut <= 0.0005 if cut else True
                    bad += not ok
                    rows.append((f"{one}: {ca}", f"{two}: {cb}", "fits" if ok else f"**cuts {cut * 1000:.0f} mm** ({where}, at {math.degrees(at or 0):.0f} degrees)",
                                 "" if near > 0.4 else f"{near * 1000:.0f} mm"))
    for r in rows:
        print("FIT", " | ".join(r))
    combos = 1
    for n in s.SLOTS:
        combos *= len({str(p) for p in s.SLOTS[n].values()})
    print(f"FIT {len(rows)} pairs, {bad} do not fit; they stand for {combos} different sleds (the frame's colours counted)")
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if args:
        with open(args[0], "w", encoding="utf-8", newline="\n") as f:
            f.write("| | | Fully turned both ways | Nearest |\n|---|---|---|---|\n" + "".join("| " + " | ".join(r) + " |\n" for r in rows))
    sys.stdout.flush()
    os._exit(1 if bad else 0)


main()
