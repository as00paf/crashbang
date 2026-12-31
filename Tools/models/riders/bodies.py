"""The finished kids without their old heads, for the new ones (heads.py) to stand on: only for the test scene Test_Model_Faces, until every kid is built with the new head.
  blender --background --factory-startup --python Tools/models/riders/bodies.py -- alex mel     -> Assets/Models/Riders/body_<kid>.glb, in the kid's own textures"""
import sys

import bmesh
import bpy

OUT = "Assets/Models/Riders/"
for kid in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=f"{OUT}{kid}.glb")
    arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
    body = next(o for o in arm.children if o.type == "MESH")
    names = {g.index: g.name for g in body.vertex_groups}
    old = {i for i, n in names.items() if n in ("Head", "Jaw", "LipUp") or n[-5:] in ("Mouth", "idLow") or n[-4:] in ("Brow", "idUp")}
    share = [sum(g.weight for g in v.groups if g.group in old) for v in body.data.vertices]
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bm.verts.ensure_lookup_table()
    at = {}                                                         # the file has a point twice at every edge of the texture: pieces are joined by place
    for v in bm.verts:
        at.setdefault(tuple(round(q, 5) for q in v.co), []).append(v)
    left, gone = set(bm.verts), []
    while left:
        piece, todo = set(), [left.pop()]
        while todo:
            v = todo.pop()
            piece.add(v)
            for w in [e.other_vert(v) for e in v.link_edges] + at[tuple(round(q, 5) for q in v.co)]:
                if w in left:
                    left.discard(w)
                    todo.append(w)
        if sum(share[v.index] for v in piece) > .4 * len(piece):
            gone += piece
    bmesh.ops.delete(bm, geom=gone, context="VERTS")
    bm.to_mesh(body.data)
    bm.free()
    print(f"body_{kid}: {len(body.data.polygons)} triangles")
    bpy.ops.object.select_all(action="DESELECT")
    arm.select_set(True)
    body.select_set(True)
    bpy.context.view_layer.objects.active = body
    bpy.ops.export_scene.gltf(filepath=f"{OUT}body_{kid}.glb", export_format="GLB", use_selection=True, export_yup=True, export_materials="NONE", export_tangents=True, export_animations=False)
