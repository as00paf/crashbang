"""Held poses for the riders (CB-33): hands and feet are given, the limbs solved exactly."""
import math

import bpy
from mathutils import Matrix, Vector

LEAN = math.radians(40)                                             # the steering axis leans back; it goes through PIVOT
PIVOT, OUT = Vector((0, -.413, .35)), Vector((1, 0, 0))
UP, ON = Vector((0, math.sin(LEAN), math.cos(LEAN))), Vector((0, -math.cos(LEAN), math.sin(LEAN)))       # up the axis, and forward in the wheel's plane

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


def grip(name, turned=0):
    """The left wrist on this steering: (place, along the hand, out of the palm)."""
    (out, up, on), thumb, y, along, deep = GRIPS[name]
    bar = PIVOT + OUT * out + UP * up + ON * on
    z = (-thumb).cross(y).normalized()
    return bar - y.normalized() * along - z * deep, y, z


def pose(arm, name, hip, bend, hands, feet, elbows, knees, curl=(75, 85), thumb=(26, 38), shoulders=12, face=None):
    """A held pose as a clip of its own. hands, feet: the left one as (place of the joint, along the bone, its z); the right mirrors it. bend: {bone: degrees
    forward}. elbows, knees: the points they look at. face: {bone: (degrees about x, y, z), (metres along x, y, z)}."""
    B, rest, see = arm.pose.bones, arm.data.bones, bpy.context.view_layer
    arm.animation_data_clear()
    for pb in B:
        pb.rotation_mode, pb.matrix_basis = "QUATERNION", Matrix.Identity(4)
    B["Hips"].location = rest["Hips"].matrix_local.to_3x3().inverted() @ (Vector(hip) - rest["Hips"].head_local)
    turns = {n: (deg, 0, 0) for n, deg in bend.items()}
    for side, m in (("Left", 1), ("Right", -1)):
        turns |= {side + "Shoulder": (0, 0, shoulders * m), side + "HandIndex1": (curl[0], 0, 0), side + "HandIndex2": (curl[1], 0, 0), side + "HandThumb1": (thumb[0], 0, 0),
                  side + "HandThumb2": (thumb[1], 0, 0)}
    for n, (turn, move) in (face or {}).items():
        turns[n] = turn
        B[n].location = move
    for n, q in turns.items():
        x, y, z = (Matrix.Rotation(math.radians(d), 3, a) for d, a in zip(q, "XYZ"))
        B[n].rotation_quaternion = (z @ y @ x).to_quaternion()
    see.update()
    for side, m in (("Left", 1), ("Right", -1)):
        flip = Matrix.Diagonal((m, 1, 1))
        for names, (at, y, z), pole in ((("Arm", "ForeArm", "Hand"), hands, elbows), (("UpLeg", "Leg", "Foot"), feet, knees)):
            goal, pole = flip @ Vector(at), flip @ Vector(pole)
            one, two, end = (B[side + n] for n in names)
            a, b, start = one.length, two.length, one.head.copy()
            way = goal - start
            far = way.length
            if far > a + b:
                print(f"  {name} {side}{names[2]}: {1000 * (far - a - b):.0f} mm too far")
            d = min(far, (a + b) * .999)
            way.normalize()
            out = pole - start
            out = (out - way * out.dot(way)).normalized()           # where the joint points
            along = (a * a - b * b + d * d) / (2 * d)
            joint = start + way * along + out * math.sqrt(max(a * a - along * along, 0))
            stop = start + way * d
            for bone, p, q in ((one, start, joint), (two, joint, stop)):
                y1 = (q - p).normalized()
                if names[0] == "Arm":                               # the elbow points along x on the left, against it on the right
                    x1 = (out - y1 * out.dot(y1)).normalized() * m
                else:
                    x1 = y1.cross(out).normalized()
                bone.matrix = Matrix.Translation(p) @ Matrix((x1, y1, x1.cross(y1))).transposed().to_4x4()
                see.update()
            end.matrix = Matrix.Translation(stop) @ facing(flip @ Vector(y), flip @ Vector(z)).to_4x4()
            see.update()
    B["Hips"].location.z = 0                                        # the engine plays no sideways or forward place of the hips: the scene puts the rider at hip[1]
    arm.animation_data_create().action = bpy.data.actions.new(name)
    for pb in B:
        for f in (0, 30):
            pb.keyframe_insert("rotation_quaternion", frame=f)
            pb.keyframe_insert("location", frame=f)
    see.update()
