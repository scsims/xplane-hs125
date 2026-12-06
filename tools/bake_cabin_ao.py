"""Bake the cabin's ambient occlusion in Blender (design guide 2i; the user).

    python3 build.py                              # writes .cache/bake/cabin_scene.bin (cabin.bake_scene)
    blender -b -P tools/bake_cabin_ao.py [-- samples]
    python3 build.py --install                    # draws cabin_ao.obj over the cabin

The cabin's static triangles are welded, unwrapped onto a layout of their own and baked with
Cycles' AO into src/baked/cabin_ao.png; their positions and new UVs go to src/baked/cabin_ao.bin,
and the scene's hash to cabin_ao.json, so the build can tell a stale bake (as tools/bake_ao.py
does for the cockpit).  Units are feet.
"""
import array
import json
import math
import os
import shutil
import sys

import bmesh
import bpy

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCENE = os.path.join(ROOT, ".cache", "bake", "cabin_scene.bin")
OUT = os.path.join(ROOT, "src", "baked")
AO_DIST = 0.9                   # ft: seats on the floor, cabinets against the walls, under the table
TEX = 4096
LIFT = 0.004

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[0]) if argv else 96

data = array.array("f")
with open(SCENE, "rb") as f:
    data.frombytes(f.read())
meta = json.load(open(SCENE.replace(".bin", ".json")))
n = len(data) // 9
print("cabin bake: %d triangles" % n)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = False               # no OIDN in this Blender
sc.world = bpy.data.worlds.new("w")
sc.world.light_settings.distance = AO_DIST

co, faces = [], []
for k in range(n):
    t = data[9 * k:9 * k + 9]
    b = len(co)
    co.extend([tuple(t[0:3]), tuple(t[3:6]), tuple(t[6:9])])
    faces.append((b, b + 1, b + 2))
me = bpy.data.meshes.new("cabin")
me.from_pydata(co, [], faces)
ob = bpy.data.objects.new("cabin", me)
sc.collection.objects.link(ob)
# one-sided, as X-Plane draws it
mat = bpy.data.materials.new("m")
mat.use_nodes = True
nt = mat.node_tree
for nd in list(nt.nodes):
    nt.nodes.remove(nd)
geo, mix = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
dif, tr = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTransparent")
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
nt.links.new(dif.outputs[0], mix.inputs[1])
nt.links.new(tr.outputs[0], mix.inputs[2])
nt.links.new(mix.outputs[0], outn.inputs[0])
me.materials.append(mat)

bpy.context.view_layer.objects.active = ob
ob.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-4)
bm = bmesh.from_edit_mesh(ob.data)
seen, dup = set(), []
for f in bm.faces:
    key = frozenset(v.index for v in f.verts)
    if key in seen:
        dup.append(f)
    seen.add(key)
bmesh.ops.delete(bm, geom=dup, context="FACES_ONLY")
bmesh.update_edit_mesh(ob.data)
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.003, area_weight=0.0)
bpy.ops.object.mode_set(mode="OBJECT")
print("cabin bake: welded, %d duplicate faces dropped; unwrapped" % len(dup))

old = [v.co.copy() for v in me.vertices]
for v in me.vertices:
    v.co = v.co + v.normal * LIFT
img = bpy.data.images.new("cabin_ao", TEX, TEX, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
img.generated_color = (1.0, 1.0, 1.0, 1.0)
node = nt.nodes.new("ShaderNodeTexImage")
node.image = img
nt.nodes.active = node
bpy.ops.object.bake(type="AO", margin=8, use_clear=False)
tmp = os.path.join(ROOT, ".cache", "bake", "cabin_ao.png")
img.filepath_raw = tmp
img.file_format = "PNG"
img.save()
for v, c in zip(me.vertices, old):
    v.co = c
print("cabin bake: AO done")

me.calc_loop_triangles()
uvl = me.uv_layers.active.data
out = array.array("f")
for lt in me.loop_triangles:
    for li in lt.loops:
        out.extend(me.vertices[me.loops[li].vertex_index].co)
    for li in lt.loops:
        out.extend(uvl[li].uv)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "cabin_ao.bin"), "wb") as f:
    out.tofile(f)
shutil.copy(tmp, os.path.join(OUT, "cabin_ao.png"))
with open(os.path.join(OUT, "cabin_ao.json"), "w") as f:
    json.dump({"hash": meta["hash"], "dist_ft": AO_DIST, "samples": SAMPLES, "tris": len(me.loop_triangles)}, f, indent=1)
print("cabin bake: written to src/baked (%d triangles)" % len(me.loop_triangles))
