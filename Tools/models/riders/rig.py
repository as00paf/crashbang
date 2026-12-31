"""The riders' shared skeleton (CB-33), for the Blender scripts beside it. Metres, +Z up, facing -Y (the engine's +Y up, +Z forward).
Rest is a T-pose, and the bones have the names and axes of the engine's own clips (Mixamo's), so those clips fit as they are."""
import bpy
from mathutils import Vector

# Name: (parent, head, tail). The left side is +X; the right side is its mirror.
_MID = {
    "Hips": (None, (0, 0, 0.78), (0, 0, 0.88)),
    "Spine": ("Hips", (0, 0, 0.88), (0, 0, 0.99)),
    "Spine1": ("Spine", (0, 0, 0.99), (0, 0, 1.11)),
    "Spine2": ("Spine1", (0, 0, 1.11), (0, 0, 1.28)),
    "Neck": ("Spine2", (0, 0, 1.31), (0, 0, 1.37)),
    "Head": ("Neck", (0, 0, 1.37), (0, 0, 1.62)),
}
_LEFT = {
    "Shoulder": ("Spine2", (0.05, 0, 1.27), (0.165, 0, 1.25)),
    "Arm": ("Shoulder", (0.165, 0, 1.25), (0.425, 0, 1.25)),
    "ForeArm": ("Arm", (0.425, 0, 1.25), (0.665, 0, 1.25)),
    "Hand": ("ForeArm", (0.665, 0, 1.25), (0.755, 0, 1.25)),
    "HandThumb1": ("Hand", (0.695, -0.035, 1.24), (0.735, -0.065, 1.23)),
    "HandThumb2": ("HandThumb1", (0.735, -0.065, 1.23), (0.775, -0.085, 1.22)),
    "HandIndex1": ("Hand", (0.755, 0, 1.25), (0.80, 0, 1.25)),                   # all four fingers
    "HandIndex2": ("HandIndex1", (0.80, 0, 1.25), (0.85, 0, 1.25)),
    "UpLeg": ("Hips", (0.095, 0, 0.75), (0.095, 0, 0.435)),
    "Leg": ("UpLeg", (0.095, 0, 0.435), (0.095, 0, 0.115)),
    "Foot": ("Leg", (0.095, 0, 0.115), (0.10, -0.11, 0.035)),
    "ToeBase": ("Foot", (0.10, -0.11, 0.035), (0.105, -0.19, 0.035)),
}
# The face, as placed on the head before it is made bigger (BIG): what the expressions move. The mouth's halves part, the lids turn about the eye.
HEAD, BIG = Vector((0, 0, 1.37)), 1.22
_FACE = {
    "Jaw": ((0, -0.01, 1.49), (0, -0.10, 1.41)),
    "LipUp": ((0, -0.10, 1.452), (0, -0.13, 1.452)),
}
_FACE_LEFT = {
    "Mouth": ((0.043, -0.085, 1.449), (0.043, -0.115, 1.449)),
    "Brow": ((0.055, -0.09, 1.583), (0.055, -0.12, 1.583)),
    "LidUp": ((0.057, -0.080, 1.541), (0.057, -0.125, 1.541)),
    "LidLow": ((0.057, -0.080, 1.541), (0.057, -0.123, 1.535)),
}
ARMS = ("Shoulder", "Arm", "ForeArm", "Hand", "HandIndex1", "HandIndex2", "HandThumb1", "HandThumb2")


def bones():
    """{name: (parent, head, tail, the way its z axis looks)}, parents first."""
    out = {n: (p, Vector(h), Vector(t), Vector((0, -1, 0))) for n, (p, h, t) in _MID.items()}
    for side, m in (("Left", 1), ("Right", -1)):
        for n, (p, h, t) in _LEFT.items():
            z = (0, 0, -1) if n in ARMS else (0, 0, 1) if n in ("Foot", "ToeBase") else (0, -1, 0)
            out[side + n] = (p if p in _MID else side + p, Vector((h[0] * m, *h[1:])), Vector((t[0] * m, *t[1:])), Vector(z))
    grow = lambda q: HEAD + (Vector(q) - HEAD) * BIG
    face = dict(_FACE)
    for n, (h, t) in _FACE_LEFT.items():
        face |= {"Left" + n: (h, t), "Right" + n: ((-h[0], *h[1:]), (-t[0], *t[1:]))}
    for n, (h, t) in face.items():
        out[n] = ("Head", grow(h), grow(t), Vector((0, 0, 1)))
    return out


def armature(name="Rider", prefix=""):
    arm = bpy.data.objects.new(name, bpy.data.armatures.new(name))
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (parent, head, tail, z) in bones().items():
        b = arm.data.edit_bones.new(prefix + n)
        b.head, b.tail = head, tail
        b.align_roll(z)
        if parent:
            b.parent = arm.data.edit_bones[prefix + parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm
