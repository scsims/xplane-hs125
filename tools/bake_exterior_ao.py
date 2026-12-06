"""Bake the exterior's ambient occlusion onto the wings, fuselage and fin, in Blender (design guide 2h; the user).

    python3 build.py                              # writes .cache/bake/exterior_scene.bin (exterior.bake_scene)
    blender -b -P tools/bake_exterior_ao.py [-- samples]
    python3 build.py --install                    # exterior.apply_ao darkens the wings' paint by it

The surfaces with atlas texels of their own (tag 1: exterior.AO_REGIONS, the wings' sharing
theirs, the aircraft being symmetric) are baked on their UVs; the rest (tag 0) only occludes:
the nacelles and pylons, the tailplane, the fittings.  Writes src/baked/exterior_ao.png (atlas-sized)
and exterior_ao.json with the scene's hash, so the build can tell a stale bake.  Feet.
"""
import array
import json
import os
import shutil
import sys

import bpy

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCENE = os.path.join(ROOT, ".cache", "bake", "exterior_scene.bin")
OUT = os.path.join(ROOT, "src", "baked")
AO_DIST = 3.5                   # ft: the nacelles over the wing roots, the fuselage junction
TEX = 4096
LIFT = 0.01

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[0]) if argv else 64

data = array.array("f")
with open(SCENE, "rb") as f:
    data.frombytes(f.read())
tags = array.array("b")
with open(SCENE.replace(".bin", "_tags.bin"), "rb") as f:
    tags.frombytes(f.read())
meta = json.load(open(SCENE.replace(".bin", ".json")))
assert len(data) == 15 * len(tags)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = False               # no OIDN in this Blender
sc.world = bpy.data.worlds.new("w")
sc.world.light_settings.distance = AO_DIST


def make(name, ks, with_uv):
    co, faces, uvs = [], [], []
    for k in ks:
        t = data[15 * k:15 * k + 15]
        b = len(co)
        co.extend([tuple(t[0:3]), tuple(t[3:6]), tuple(t[6:9])])
        faces.append((b, b + 1, b + 2))
        uvs.extend([tuple(t[9:11]), tuple(t[11:13]), tuple(t[13:15])])
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], faces)
    if with_uv:
        layer = me.uv_layers.new(name="uv")
        for i, uv in enumerate(uvs):
            layer.data[i].uv = uv
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    mat = bpy.data.materials.new(name)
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
    return ob


tgt = make("baked", [k for k, t in enumerate(tags) if t == 1], True)
occ = make("occ", [k for k, t in enumerate(tags) if t != 1], False)
print("exterior bake: %d baked triangles, %d occluders" % (sum(1 for t in tags if t == 1), sum(1 for t in tags if t != 1)))

me = tgt.data
old = [v.co.copy() for v in me.vertices]
for v in me.vertices:
    v.co = v.co + v.normal * LIFT
img = bpy.data.images.new("exterior_ao", TEX, 2 * TEX, alpha=False, float_buffer=False)
img.colorspace_settings.name = "Non-Color"
img.generated_color = (1.0, 1.0, 1.0, 1.0)
nt = tgt.data.materials[0].node_tree
node = nt.nodes.new("ShaderNodeTexImage")
node.image = img
nt.nodes.active = node
bpy.ops.object.select_all(action="DESELECT")
tgt.select_set(True)
bpy.context.view_layer.objects.active = tgt
bpy.ops.object.bake(type="AO", margin=12, use_clear=False)
tmp = os.path.join(ROOT, ".cache", "bake", "exterior_ao.png")
img.filepath_raw = tmp
img.file_format = "PNG"
img.save()
os.makedirs(OUT, exist_ok=True)
shutil.copy(tmp, os.path.join(OUT, "exterior_ao.png"))
with open(os.path.join(OUT, "exterior_ao.json"), "w") as f:
    json.dump({"hash": meta["hash"], "dist_ft": AO_DIST, "samples": SAMPLES}, f, indent=1)
print("exterior bake: written to src/baked/exterior_ao.png")
