"""Moves for the riders (CB-33): poses at given frames, the hands and feet led to their places, the limbs between them solved exactly for every frame."""
import math

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

LEAN = math.radians(40)                                             # the steering axis leans back; it goes through PIVOT
PIVOT, OUT = Vector((0, -.413, .35)), Vector((1, 0, 0))
UP, ON = Vector((0, math.sin(LEAN), math.cos(LEAN))), Vector((0, -math.cos(LEAN), math.sin(LEAN)))       # up the axis, and forward in the wheel's plane
FLIP = Matrix.Diagonal((-1, 1, 1))
LIMBS = {side + limb: (side, m, names) for side, m in (("Left", 1), ("Right", -1)) for limb, names in (("Hand", ("Arm", "ForeArm", "Hand")), ("Foot", ("UpLeg", "Leg", "Foot")))}

# Where the left hand holds each steering: the middle of the bar (out, up the axis, forward), where the thumb points, where the fingers point before
# they close, and where the bar lies in the hand: from the wrist to the bar along the hand, and from the hand's middle to the bar.
GRIPS = {
    "classic": ((.305, .425, -.060), ON, -UP, .054, .048),
    "rocket": ((.300, .408, -.020), ON, -UP, .054, .050),
    "shark": ((.264, .478, .020), ON, -UP, .054, .048),
    "retro": ((.385, .600, .020), -OUT, Vector((0, -.94, -.34)), .062, .046),
    "comet": ((.284, .427, .000), ON, -UP, .054, .046),
}


def facing(y, z):
    """A turn whose y goes along y and whose z looks as near to z as it can."""
    y = Vector(y).normalized()
    x = y.cross(Vector(z)).normalized()
    return Matrix((x, y, x.cross(y))).transposed()


def grip(name, side="Left", turned=0):
    """The wrist on this steering, turned by so many degrees (above 0: to the left): (place, along the hand, out of the palm)."""
    (out, up, on), thumb, y, along, deep = GRIPS[name]
    bar = OUT * out + UP * up + ON * on
    z = (-thumb).cross(y).normalized()
    got = bar - y.normalized() * along - z * deep, y, z
    if side == "Right":
        got = [FLIP @ q for q in got]
    turn = Matrix.Rotation(math.radians(turned), 3, UP)
    return PIVOT + turn @ got[0], turn @ got[1], turn @ got[2]


# A pose is {"up": height of the hips, "Hips", "Spine" ... any bone: (degrees about its x, y, z), a face bone: ((degrees), (metres)),
# "LeftHand" and so on: a limb = (bone it goes with or None for the world, place of the joint, along the hand or foot, its z, the point the elbow or knee looks at)}.
def mirrored(pose):
    """Left for right."""
    out = {}
    swap = lambda n: n.replace("Left", "Right") if "Left" in n else n.replace("Right", "Left")
    for n, v in pose.items():
        if n == "up":
            out[n] = v
        elif n in LIMBS:
            out[swap(n)] = (v[0] and swap(v[0]), *(FLIP @ Vector(q) for q in v[1:]))
        elif len(v) == 2:
            (a, b, c), (x, y, z) = v
            out[swap(n)] = ((a, -b, -c), (-x, y, z))
        else:
            out[swap(n)] = (v[0], -v[1], -v[2])
    return out


def smooth(at, frames, values, period=None):
    """The value at a time: a curve through all values, that stops at the highest and lowest and never goes past them. period: it goes round."""
    t, v = np.array(frames, float), np.array(values, float)
    if len(t) == 1:
        return v[0]
    if period:                                                      # the last is the first, again
        t, v = np.concatenate([[t[-2] - period], t, [t[1] + period]]), np.concatenate([[v[-2]], v, [v[1]]])
    i = int(np.clip(np.searchsorted(t, at, "right") - 1, 0, len(t) - 2))
    h, d = np.diff(t), np.diff(v, axis=0) / np.diff(t)[:, None]

    def slope(k):
        if k in (0, len(t) - 1):
            return np.zeros(v.shape[1])
        a, b, w1, w2 = d[k - 1], d[k], 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
        same = a * b > 0
        return np.where(same, (w1 + w2) / np.where(same, w1 / np.where(same, a, 1) + w2 / np.where(same, b, 1), 1), 0)
    s, k = (at - t[i]) / h[i], h[i]
    return (2 * s ** 3 - 3 * s ** 2 + 1) * v[i] + (s ** 3 - 2 * s ** 2 + s) * k * slope(i) + (3 * s ** 2 - 2 * s ** 3) * v[i + 1] + (s ** 3 - s ** 2) * k * slope(i + 1)


FAR = {}                                                            # {limb: [(millimetres, frame)]} it could not reach in this clip


def solve(arm, name, at, goal, pole):
    """Turns a limb so that its hand or foot is at goal = (place, y, z)."""
    B, see = arm.pose.bones, bpy.context.view_layer
    side, m, names = LIMBS[name]
    one, two, end = (B[side + n] for n in names)
    a, b, start = one.length, two.length, one.head.copy()
    way = goal[0] - start
    far = way.length
    if far > a + b + .002:
        FAR.setdefault(name, []).append((round(1000 * (far - a - b)), at))
    d = min(far, (a + b) * .999)
    way.normalize()
    out = pole - start
    out = (out - way * out.dot(way)).normalized()                   # where the joint points
    along = (a * a - b * b + d * d) / (2 * d)
    joint, stop = start + way * along + out * math.sqrt(max(a * a - along * along, 0)), start + way * d
    for bone, p, q in ((one, start, joint), (two, joint, stop)):
        y = (q - p).normalized()
        if names[0] == "Arm":                                       # the elbow points along x on the left, against it on the right
            x = (out - y * out.dot(y)).normalized() * m
        else:
            x = y.cross(out).normalized()
        bone.matrix = Matrix.Translation(p) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()
        see.update()
    end.matrix = Matrix.Translation(stop) @ facing(goal[1], goal[2]).to_4x4()
    see.update()


def carried(arm, bone, limb):
    """A limb's goal and pole in the world, when it is given on a bone (at the places of the rest pose)."""
    if not bone:
        return [Vector(q) for q in limb]
    m = arm.pose.bones[bone].matrix @ arm.data.bones[bone].matrix_local.inverted()
    turn = m.to_3x3()
    return [m @ Vector(limb[0]), turn @ Vector(limb[1]), turn @ Vector(limb[2]), m @ Vector(limb[3])]


def play(arm, length, keys, back=0.0, loop=False, more=None, lead=None, watch=None):
    """Plays a clip of so many frames from keys [(frame, pose)]: each pose holds only what changes from the one before. back: how far behind
    zero the hips are. A loop ends on its first pose. more(frame) gives what is added to the turns, lead(frame) hands and feet
    that follow something else, watch(frame, arm)
    looks at the finished pose. Returns {bone: [(turn, move) at each frame]}, from the bone's rest and in its own axes."""
    B, rest, see = arm.pose.bones, arm.data.bones, bpy.context.view_layer
    full, whole = {}, []
    for f, q in keys:
        full = full | q
        whole.append((f, full))
    if loop:
        whole.append((length, whole[0][1]))
    for i, (f, q) in enumerate(whole):                              # what a key does not name yet is as at rest
        whole[i] = (f, {n: q.get(n, ((0, 0, 0), (0, 0, 0)) if len(full[n]) == 2 else (0, 0, 0)) if n != "up" and n not in LIMBS else q[n] for n in full})
    frames, period = [f for f, _ in whole], length if loop else None
    into = rest["Hips"].matrix_local.to_3x3().inverted()
    for pb in B:
        pb.rotation_mode, pb.matrix_basis = "QUATERNION", Matrix.Identity(4)
    out = {pb.name: [] for pb in B}
    FAR.clear()
    for f in range(length + 1):
        plus, led = more(f) if more else {}, lead(f) if lead else {}
        up = smooth(f, frames, [[q["up"]] for _, q in whole], period)[0] + plus.get("up", 0)
        B["Hips"].location = into @ (Vector((0, back, up)) - rest["Hips"].head_local)
        for n in list(full) + [n for n in plus if n not in full]:
            if n == "up" or n in LIMBS:
                continue
            v = smooth(f, frames, [np.ravel(q[n]) for _, q in whole], period) if n in full else np.zeros(3)
            add = np.ravel(plus.get(n, (0, 0, 0)))                  # a turn, or a turn and a move
            v = v + np.resize(np.concatenate([add, np.zeros(3)]), len(v))
            x, y, z = (Matrix.Rotation(math.radians(d), 3, a) for d, a in zip(v, "XYZ"))
            B[n].rotation_quaternion = (z @ y @ x).to_quaternion()
            if len(v) == 6:
                B[n].location = v[3:]
        see.update()
        for n in LIMBS:
            at = [carried(arm, q[n][0], q[n][1:]) for _, q in whole]
            turns = [facing(q[1], q[2]).to_quaternion() for q in at]
            for i in range(1, len(turns)):                          # the short way round
                if turns[i].dot(turns[i - 1]) < 0:
                    turns[i].negate()
            if period and turns[-1].dot(turns[0]) < 0:
                print(f"  {n}: turns right round")
            q = Quaternion(smooth(f, frames, [tuple(q) for q in turns], period)).normalized().to_matrix()
            place, pole = (Vector(smooth(f, frames, [q[i] for q in at], period)) for i in (0, 3))
            goal = (place, q.col[1], q.col[2])
            if n in led:
                *goal, pole = led[n]
            solve(arm, n, f, goal, pole)
        if watch:
            watch(f, arm)
        B["Hips"].location.z = 0                                    # the engine plays no sideways or forward place of the hips: the scene puts the rider at `back`
        for pb in B:
            q = pb.rotation_quaternion.copy()
            if out[pb.name] and q.dot(out[pb.name][-1][0]) < 0:
                q.negate()
            out[pb.name].append((q, pb.location.copy()))
    for n, q in FAR.items():
        print(f"  {n}: up to {max(q)[0]} mm too far, frames {q[0][1]} to {q[-1][1]}")
    return out
