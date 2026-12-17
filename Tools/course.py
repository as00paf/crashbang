"""Bluebird Bowl course geometry and the skate batch files that build it (CB-2).

The terrain cannot be sculpted from the CLI yet (see GAME.md, "Engine gaps"), so the run is a chain of static
snow slabs going down -Z, with fences on both sides. This file is the single source of the course layout: the
slabs (step 2), the GT start grid (step 3), gates, kickers, obstacles and powder piles (step 4).

Usage: python3 Tools/course.py <section> <out.jsonl>   (sections: mountain, course)
Then:  skate batch . <out.jsonl>
"""
import json
import math
import sys

SCENE = "Bluebird"
HALF_WIDTH = 25.0          # half width of the run (m)
START_Z = 300.0            # top of the run
# (slope length m, pitch degrees down): a natural lip where the pitch grows by 8 degrees or more.
SEGMENTS = [
    (40, 4), (70, 12), (60, 15), (40, 24), (70, 10), (60, 14),
    (40, 23), (70, 11), (60, 13), (50, 8), (60, 3),
]


def _profile():
    """Junction points (z, y) of the segments, the last one at y = 0 (the valley floor)."""
    pts = [(START_Z, 0.0)]
    for length, pitch in SEGMENTS:
        z, y = pts[-1]
        r = math.radians(pitch)
        pts.append((z - length * math.cos(r), y - length * math.sin(r)))
    drop = -pts[-1][1]
    return [(z, y + drop) for z, y in pts]


PROFILE = _profile()
END_Z = PROFILE[-1][0]


def surface_y(z):
    """Height of the run's surface at z (straight course: the same across its width)."""
    if z >= PROFILE[0][0]:
        return PROFILE[0][1]
    for (z0, y0), (z1, y1) in zip(PROFILE, PROFILE[1:]):
        if z1 <= z <= z0:
            t = (z0 - z) / (z0 - z1)
            return y0 + (y1 - y0) * t
    return 0.0


def pitch_at(z):
    for i, ((z0, _), (z1, _)) in enumerate(zip(PROFILE, PROFILE[1:])):
        if z1 <= z <= z0:
            return SEGMENTS[i][1]
    return 0.0


def v(x, y, z):
    return f"{x:.3f},{y:.3f},{z:.3f}"


class Batch:
    def __init__(self):
        self.ops = []

    def op(self, op_name, **args):
        args.setdefault("scene", SCENE)
        if op_name.startswith(("file.", "material.saveFile", "script.save", "project.")):
            args.pop("scene")
        self.ops.append({"op": op_name, "args": args})

    def write(self, path):
        with open(path, "w") as f:
            for o in self.ops:
                f.write(json.dumps(o) + "\n")


def material(b, path, name, color, roughness=0.8, surface=None, emissive=None):
    m = {"name": name, "schema": "pbr-metallic-roughness",
         "params": {"baseColor": color, "metallicFactor": [0.0], "roughnessFactor": [roughness]},
         "version": 2}
    if surface:
        m["surface"] = surface
    if emissive:
        m["params"]["emissive"] = emissive
    b.op("material.saveFile", file=path, material=m)


def prim(b, kind, name, half, parent=None, pos=None, rot=None, body=None, mat=None, collider=True):
    """A primitive; collider False removes its collider (decoration only)."""
    args = {"type": kind, "name": name, "halfExtents": half}
    if body:
        args["body"] = body
    b.op("entity.createPrimitive", **args)
    path = name
    if parent:
        b.op("entity.reparent", entity=name, parent=parent)
        path = f"{parent}/{name}"
    if not collider:
        coll = {"CUBE": "BoxCollider3D", "PLANE": "BoxCollider3D", "SPHERE": "CapsuleCollider3D",
                "CYLINDER": "CylinderCollider3D"}[kind]
        b.op("component.remove", entity=path, component=coll)
    t = {}
    if pos:
        t["position"] = pos
    if rot:
        t["rotation"] = rot
    if t:
        b.op("entity.transform", entity=path, **t)
    if mat:
        b.op("material.assign", entity=path, kind="link", path=mat)
    return path


SNOW = "Assets/Materials/snow.skmat"
FENCE = "Assets/Materials/fence_blue.skmat"
SNOW_SIDE = "Assets/Materials/snow_side.skmat"


def mountain(b):
    material(b, SNOW, "Snow", [0.93, 0.96, 1.0, 1.0], roughness=0.85, surface="snow")
    material(b, SNOW_SIDE, "Snow side", [0.80, 0.85, 0.92, 1.0], roughness=0.9, surface="snow")
    material(b, FENCE, "Fence blue", [0.18, 0.44, 0.85, 1.0], roughness=0.6, surface="wood")
    b.op("entity.create", name="Course")
    for i, ((length, pitch), (z0, y0), (z1, y1)) in enumerate(zip(SEGMENTS, PROFILE, PROFILE[1:])):
        seg = f"Seg_{i:02d}"
        b.op("entity.create", name=seg, parent="Course", position=v(0, (y0 + y1) / 2, (z0 + z1) / 2))
        b.op("entity.transform", entity=f"Course/{seg}", rotation=v(-pitch, 0, 0))
        # Each slab runs 1 m past its downhill end, buried under the next one (no gap, no step uphill).
        half_len = (length + 1) / 2
        parent = f"Course/{seg}"
        p = prim(b, "CUBE", "Floor", v(HALF_WIDTH, 1, half_len), parent=parent, pos=v(0, -1, -0.5), mat=SNOW)
        b.op("component.set", entity=p, component="RigidBody3D", fields={"friction": 0.15})
        for side, x in (("FenceL", -HALF_WIDTH - 0.25), ("FenceR", HALF_WIDTH + 0.25)):
            prim(b, "CUBE", side, v(0.25, 0.75, half_len), parent=parent, pos=v(x, 0.75, -0.5), mat=FENCE)
        # The mountain under the run: a wide snow block down to the valley (looks only, no collider).
        depth = ((y0 + y1) / 2 + 20) / 2
        prim(b, "CUBE", "Body", v(HALF_WIDTH + 60, depth, half_len), parent=parent, pos=v(0, -2 - depth, -0.5),
             mat=SNOW_SIDE, collider=False, body="NONE")
    # The valley: a flat snow terrain at y = 0 around the finish.
    b.op("entity.create", name="Valley", position=v(0, 0, 0))
    b.op("component.add", entity="Valley", type="TerrainComponent")
    b.op("terrain.applyPreset", entity="Valley", preset="FLAT")
    layer = {"material": SNOW, "tilingMetres": 4.0, "triplanar": False, "surface": "snow"}
    b.op("component.set", entity="Valley", component="TerrainComponent",
         fields={"sizeMetres": 1024, "sampleSpacing": 4, "layers": [layer] * 4})
    b.op("environment.applyPreset", preset="CLEAR_DAY")
    b.op("environment.set", property="timeOfDay", value=11.0)
    b.op("environment.set", property="sunIntensity", value=1.2)


GRID_Z = 292.0
GT_COLORS = {"Player": [1.0, 0.78, 0.17, 1.0], "Racer_1": [0.18, 0.44, 0.85, 1.0],
             "Racer_2": [0.55, 0.59, 0.63, 1.0], "Racer_3": [0.95, 0.95, 0.97, 1.0]}
GRID_X = {"Player": 3.0, "Racer_1": -3.0, "Racer_2": 9.0, "Racer_3": -9.0}


def wheel(x, y, z, steer):
    lat = [{"x": 0.0, "y": 0.0}, {"x": 3.0, "y": 0.9}, {"x": 20.0, "y": 0.6}]
    lon = [{"x": 0.0, "y": 0.0}, {"x": 0.06, "y": 0.5}, {"x": 0.2, "y": 0.4}]
    return {"offset": {"x": x, "y": y, "z": z}, "radius": 0.18, "steerable": steer, "driven": not steer,
            "width": 0.1, "inertia": 0.2, "angularDamping": 0.02, "maxBrakeTorque": 120.0,
            "maxHandBrakeTorque": 0.0, "suspensionMinLength": 0.1, "suspensionMaxLength": 0.3,
            "suspensionFrequency": 2.0, "suspensionDampingRatio": 0.6,
            "longitudinalFriction": lon, "lateralFriction": lat}


def gt(b, name, ai):
    """A GT: a Dynamic chassis with a VehicleComponent whose 4 small wheels act as runners, and its look."""
    color = GT_COLORS[name]
    mat = f"Assets/Materials/gt_{name.lower()}.skmat"
    material(b, mat, f"GT {name}", color, roughness=0.4)
    x, z = GRID_X[name], GRID_Z
    b.op("entity.create", name=name, position=v(x, surface_y(z) + 0.7, z))
    b.op("entity.transform", entity=name, rotation=v(0, 180, 0))
    b.op("component.add", entity=name, type="BoxCollider3D")
    b.op("component.set", entity=name, component="BoxCollider3D",
         fields={"halfExtents": {"x": 0.55, "y": 0.22, "z": 1.0}})
    b.op("component.add", entity=name, type="RigidBody3D")
    b.op("component.set", entity=name, component="RigidBody3D",
         fields={"mass": 120, "friction": 0.1, "angularDamping": 0.4, "linearDamping": 0.0})
    b.op("component.add", entity=name, type="VehicleComponent")
    wheels = [wheel(-0.5, -0.15, 0.75, True), wheel(0.5, -0.15, 0.75, True),
              wheel(-0.5, -0.15, -0.75, False), wheel(0.5, -0.15, -0.75, False)]
    b.op("component.set", entity=name, component="VehicleComponent",
         fields={"wheels": wheels, "maxPitchRollAngle": 0.7, "maxSteerAngle": 0.35,
                 "engine": {"maxTorque": 20.0, "minRpm": 1000.0, "maxRpm": 6000.0,
                            "torqueCurve": [{"x": 0.0, "y": 0.8}, {"x": 0.66, "y": 1.0}, {"x": 1.0, "y": 0.8}],
                            "inertia": 0.5, "angularDamping": 0.2},
                 "antiRollBars": [{"leftWheel": 0, "rightWheel": 1, "stiffness": 300.0},
                                  {"leftWheel": 2, "rightWheel": 3, "stiffness": 300.0}]})
    b.op("component.add", entity=name, type="ScriptComponent")
    b.op("script.setPath", entity=name, path="Assets/Scripts/GtController.kts")
    b.op("script.editProperties", entity=name, properties={"ai": "true" if ai else "false"})
    # Look: body, nose, two runners, the rider (body and helmet). No colliders: the chassis box is the collider.
    prim(b, "CUBE", "Body", "0.5,0.18,0.9", parent=name, pos=v(0, 0.02, 0), mat=mat, collider=False, body="NONE")
    prim(b, "CUBE", "Nose", "0.45,0.12,0.25", parent=name, pos=v(0, 0.12, 0.85), rot=v(-20, 0, 0), mat=mat,
         collider=False, body="NONE")
    for side, sx in (("RunnerL", -0.5), ("RunnerR", 0.5)):
        prim(b, "CUBE", side, "0.05,0.04,1.1", parent=name, pos=v(sx, -0.3, 0), mat=FENCE, collider=False,
             body="NONE")
    prim(b, "CYLINDER", "Rider", "0.28,0.35,0.28", parent=name, pos=v(0, 0.55, -0.2), mat=RIDER,
         collider=False, body="NONE")
    prim(b, "SPHERE", "Helmet", "0.3,0.3,0.3", parent=name, pos=v(0, 1.05, -0.2), mat=mat, collider=False,
         body="NONE")


RIDER = "Assets/Materials/rider.skmat"


def player(b):
    material(b, RIDER, "Rider jacket", [0.18, 0.44, 0.85, 1.0], roughness=0.7)
    gt(b, "Player", ai=False)
    b.op("component.add", entity="Camera", type="FollowCameraComponent")
    b.op("component.set", entity="Camera", component="FollowCameraComponent",
         fields={"targetName": "Player", "distance": 7.0, "pivotHeight": 1.6, "pitch": 14.0,
                 "usePlayerPresets": False, "followSharpness": 10.0, "autoAlignDelay": 0.3,
                 "autoAlignSharpness": 4.0, "autoAlignMaxAngle": 120.0})
    b.op("component.set", entity="Camera", component="CameraComponent", fields={"fov": 60.0, "farPlane": 1500.0})


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    b = Batch()
    {"mountain": mountain, "player": player}[section](b)
    b.write(out)
    print(f"{len(b.ops)} operations; run {SEGMENTS.__len__()} segments, start y {PROFILE[0][1]:.1f}, end z {END_Z:.1f}")
