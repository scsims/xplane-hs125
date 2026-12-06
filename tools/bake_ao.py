"""Bake the cockpit's ambient occlusion in Blender (design guide 2d; the user).

    python3 build.py                       # writes .cache/bake/scene.bin (cockpit.bake_scene)
    blender -b -P tools/bake_ao.py [-- samples]
    python3 build.py --install             # applies the bake

Two bakes, from the same scene (every drawn triangle; moving parts at rest are occluders only):
  - the panel faces (tag 1), on their own UVs, into src/baked/ao_panels.png (atlas-sized; only the
    painted frames' areas are used, by cockpit.ao_panels);
  - the structure (tag 2: shell, glareshield, linings, consoles, floor, seats), welded and
    unwrapped onto a layout of its own, into src/baked/ao_struct.png, its triangles and UVs in
    src/baked/ao_struct.bin (cockpit.ao_overlay draws them as a darkening overlay).
Then the edge and crevice masks for edge wear and grime (cockpit.weather_panels and
weather_overlay):
  - cav_*.png: short-reach AO (crevices);
  - edge_struct.png: AO cast into the body (faces close behind the surface: convex edges);
  - edge_panels.png: the panel faces' footprint (the plates are too thin for rays into them).
src/baked/ao.json keeps the scene's hashes, so the build can tell a stale bake.
Units are feet (the scene's); AO_DIST is the occlusion's reach.
"""
import array
import json
import math
import os
import shutil
import sys

import bpy

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCENE = os.path.join(ROOT, ".cache", "bake", "scene.bin")
OUT = os.path.join(ROOT, "src", "baked")
AO_DIST = 0.7                   # ft (about 210 mm): contact shadows, recesses, under the glareshield
MIN_AREA = 2.5e-4               # ft^2: smaller structure triangles are occluders only (no overlay)
PANEL_TEX, STRUCT_TEX = 4096, 2048

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SAMPLES = int(argv[0]) if argv else 96

data = array.array("f")
with open(SCENE, "rb") as f:
    data.frombytes(f.read())
tags = array.array("b")
with open(SCENE.replace(".bin", "_tags.bin"), "rb") as f:
    tags.frombytes(f.read())
with open(SCENE.replace(".bin", ".json")) as f:
    meta = json.load(f)
assert len(data) == 15 * len(tags)


def tri(k):
    t = data[15 * k:15 * k + 15]
    return [tuple(t[3 * i:3 * i + 3]) for i in range(3)], [tuple(t[9 + 2 * i:11 + 2 * i]) for i in range(3)]


def area(p):
    a = [p[1][i] - p[0][i] for i in range(3)]
    b = [p[2][i] - p[0][i] for i in range(3)]
    c = (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    return 0.5 * math.sqrt(sum(v * v for v in c))


groups = {"panel": [], "front": [], "struct": [], "occ": []}
for k, t in enumerate(tags):
    if t == 1:
        groups["panel"].append(k)
    elif t == 3:                                  # in front of another panel face on the same pixels
        groups["front"].append(k)
    elif t == 2 and area(tri(k)[0]) >= MIN_AREA:
        groups["struct"].append(k)
    else:
        groups["occ"].append(k)
print("bake: panel %d (+%d in front), structure %d, occluders %d triangles" % tuple(len(groups[g]) for g in ("panel", "front", "struct", "occ")))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = False               # no OIDN in this Blender (memory)
sc.world = bpy.data.worlds.new("w")
sc.world.light_settings.distance = AO_DIST
sc.cycles.transparent_max_bounces = 16


def make(name, ks, with_uv):
    co, faces, uvs = [], [], []
    for k in ks:
        p, uv = tri(k)
        b = len(co)
        co.extend(p)                              # the scene's triangles are CCW from their front
        faces.append((b, b + 1, b + 2))
        uvs.extend(uv)
    me = bpy.data.meshes.new(name)
    me.from_pydata(co, [], faces)
    if with_uv:
        layer = me.uv_layers.new(name="uv")
        for i, uv in enumerate(uvs):
            layer.data[i].uv = uv
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    # one-sided, as X-Plane draws it: a ray meeting a face from behind passes through (a stray
    # inward-facing face would otherwise shade whatever it hangs over)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    geo, mix = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader")
    dif, tr = nt.nodes.new("ShaderNodeBsdfDiffuse"), nt.nodes.new("ShaderNodeBsdfTransparent")
    outn = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
    nt.links.new(dif.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], outn.inputs[0])
    me.materials.append(mat)
    return ob


def bake_mask(ob, size, path, inside, dist, img=None, fill=False):
    """A mask from Cycles' AO shader, baked as emission: inside (rays into the body, so faces close
    behind the surface, as at a convex edge) or outside at a short reach (crevices).  1 is open."""
    if img is None:
        img = bpy.data.images.new(os.path.basename(path), size, size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "Non-Color"
        img.generated_color = (0.0, 0.0, 0.0, 1.0) if fill else (1.0, 1.0, 1.0, 1.0)
    nt = ob.data.materials[0].node_tree
    outn = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
    old = outn.inputs[0].links[0].from_socket
    ao, em = nt.nodes.new("ShaderNodeAmbientOcclusion"), nt.nodes.new("ShaderNodeEmission")
    ao.inside, ao.only_local, ao.samples = inside, False, 8
    ao.inputs["Distance"].default_value = dist
    if fill:                                   # the faces' footprint: white where there is a face
        em.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    else:
        nt.links.new(ao.outputs["AO"], em.inputs["Color"])
    nt.links.new(em.outputs[0], outn.inputs[0])
    node = nt.nodes.new("ShaderNodeTexImage")
    node.image = img
    nt.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="EMIT", margin=0 if fill else 6, use_clear=False)
    nt.links.new(old, outn.inputs[0])
    for n in (ao, em, node):
        nt.nodes.remove(n)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def bake_into(ob, size, path, img=None):
    if img is None:
        img = bpy.data.images.new(os.path.basename(path), size, size, alpha=False, float_buffer=False)
        img.colorspace_settings.name = "Non-Color"
        img.generated_color = (1.0, 1.0, 1.0, 1.0)
    mat = ob.data.materials[0]
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = img
    mat.node_tree.nodes.active = node
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="AO", margin=6, use_clear=False)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


os.makedirs(OUT, exist_ok=True)
occ = make("occ", groups["occ"], False)
panel = make("panel", groups["panel"], True)
front = make("front", groups["front"], True)
struct = make("struct", groups["struct"], False)

def weld(ob, unwrap=False):
    """Weld coincident vertices (so a lifted surface stays closed) and drop duplicate faces (two
    copies of one face block each other's rays); optionally unwrap onto a layout of its own."""
    import bmesh
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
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
    print("bake: %s welded, %d duplicate faces dropped" % (ob.name, len(dup)))
    if unwrap:
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(55), island_margin=0.004, area_weight=0.0)
    bpy.ops.object.mode_set(mode="OBJECT")


weld(panel)
weld(front)
weld(struct, unwrap=True)               # the structure, onto its own layout

def lift(ob, eps):
    """Move a baked surface eps along its normals for the bake (returns the old positions):
    surfaces lying exactly on another (a plate on a panel, a face on a coincident face) would
    otherwise block every ray and bake black."""
    me = ob.data
    old = [v.co.copy() for v in me.vertices]
    for v in me.vertices:
        v.co = v.co + v.normal * eps
    return old


def unlift(ob, old):
    for v, c in zip(ob.data.vertices, old):
        v.co = c


LIFT = 0.004                    # ft (1.2 mm)
lifted = {ob.name: lift(ob, LIFT) for ob in (panel, front, struct)}

tmp = os.path.join(ROOT, ".cache", "bake")
img = bake_into(panel, PANEL_TEX, os.path.join(tmp, "ao_panels.png"))
bake_into(front, PANEL_TEX, os.path.join(tmp, "ao_panels.png"), img)      # over the faces behind
print("bake: panels done")
bake_into(struct, STRUCT_TEX, os.path.join(tmp, "ao_struct.png"))
print("bake: structure done")

# edge and crevice masks (edge wear and grime, cockpit.weather_*): crevices from the lifted
# surfaces (as the AO), edges from surfaces moved the other way, so the rays start past any
# coincident face behind them
EDGE_DIST, CAV_DIST = 0.035, 0.08            # ft: about 10 mm and 25 mm
sc.cycles.samples = 24
img = bake_mask(panel, PANEL_TEX, os.path.join(tmp, "cav_panels.png"), False, CAV_DIST)
bake_mask(front, PANEL_TEX, os.path.join(tmp, "cav_panels.png"), False, CAV_DIST, img)
bake_mask(struct, STRUCT_TEX, os.path.join(tmp, "cav_struct.png"), False, CAV_DIST)
for ob in (panel, front, struct):
    unlift(ob, lifted[ob.name])
    lifted[ob.name] = lift(ob, -LIFT)
# (the panel plates are too thin for rays into them: their edges come from the faces' footprint)
img = bake_mask(panel, PANEL_TEX, os.path.join(tmp, "edge_panels.png"), True, EDGE_DIST, fill=True)
bake_mask(front, PANEL_TEX, os.path.join(tmp, "edge_panels.png"), True, EDGE_DIST, img, fill=True)
bake_mask(struct, STRUCT_TEX, os.path.join(tmp, "edge_struct.png"), True, EDGE_DIST)
print("bake: edge and crevice masks done")

# the overlay's triangles: positions (ft, as built: unlifted) and their new UVs
unlift(struct, lifted["struct"])
me = struct.data
me.calc_loop_triangles()
uvl = me.uv_layers.active.data
out = array.array("f")
for lt in me.loop_triangles:
    for li in lt.loops:
        out.extend(me.vertices[me.loops[li].vertex_index].co)
    for li in lt.loops:
        out.extend(uvl[li].uv)
with open(os.path.join(OUT, "ao_struct.bin"), "wb") as f:
    out.tofile(f)
for name in ("ao_panels.png", "ao_struct.png", "cav_panels.png", "cav_struct.png", "edge_panels.png", "edge_struct.png"):
    shutil.copy(os.path.join(tmp, name), os.path.join(OUT, name))
with open(os.path.join(OUT, "ao.json"), "w") as f:
    json.dump({"panel": meta["panel"], "struct": meta["struct"], "dist_ft": AO_DIST, "samples": SAMPLES,
               "overlay_tris": len(me.loop_triangles)}, f, indent=1)
print("bake: written to src/baked (%d overlay triangles)" % len(me.loop_triangles))
