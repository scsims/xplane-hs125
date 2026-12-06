"""Render an OBJ8 file with Blender so the generated geometry can be checked by eye.

    blender -b -P tools/preview.py -- <file.obj[,more.obj]> <out.png> [view] [width]

view: side | top | front | iso | cockpit | "x,y,z:tx,ty,tz" (camera : target, metres, X-Plane axes)
Environment PREVIEW_NORMALS=1 shades with the file's vertex normals; PREVIEW_LENS sets the camera lens in mm (default 16).
PREVIEW_CLIP="x0,y0,z0,x1,y1,z1" (metres, X-Plane axes) keeps only triangles whose centre is in that box;
an orthographic view (side, top, front, port) then frames the box, not the geometry, and prints its
mapping ("ortho: ...") for grids drawn over the render (tools/shape_brief.py).
Only static ANIM_trans offsets are applied; rotations are ignored (rest pose).
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
path, out = argv[0], argv[1]
view = argv[2] if len(argv) > 2 else "iso"
width = int(argv[3]) if len(argv) > 3 else 1400

# X-Plane (x right, y up, z aft)  ->  Blender (x right, y forward, z up)
def conv(p):
    return (p[0], -p[2], p[1])

bpy.ops.wm.read_factory_settings(use_empty=True)

def load(path):
    """One OBJ8 file as a Blender object (its own texture); returns its vertices."""
    verts, idx, tris, tex = [], [], [], None
    stack, cur = [], (0.0, 0.0, 0.0)
    hidden_depth = None
    for ln in open(path):
        w = ln.split()
        if not w:
            continue
        if w[0] == "TEXTURE" and len(w) > 1:
            tex = os.path.join(os.path.dirname(path), w[1])
        elif w[0] == "VT":
            verts.append([float(v) for v in w[1:9]])
        elif w[0] in ("IDX", "IDX10"):
            idx.extend(int(v) for v in w[1:])
        elif w[0] == "ANIM_begin":
            stack.append(cur)
        elif w[0] == "ANIM_end":
            cur = stack.pop()
        elif w[0] == "ANIM_trans":
            v = [float(x) for x in w[1:9]]
            if v[6] == v[7]:
                cur = (cur[0] + v[0], cur[1] + v[1], cur[2] + v[2])
        elif w[0] == "ATTR_draw_disable":
            hidden_depth = True
        elif w[0] == "ATTR_draw_enable":
            hidden_depth = None
        elif w[0] == "TRIS" and not hidden_depth:     # (click zones are not drawn)
            tris.append((int(w[1]), int(w[2]), cur))


    co, faces, uvs, nml = [], [], [], []
    for first, count, off in tris:
        for k in range(first, first + count, 3):
            a, b, c = idx[k], idx[k + 1], idx[k + 2]
            if CLIP:
                m = [sum(verts[i][j] for i in (a, b, c)) / 3 + off[j] for j in range(3)]
                if not all(CLIP[j] <= m[j] <= CLIP[j + 3] for j in range(3)):
                    continue
            base = len(co)
            for i in (a, c, b):          # OBJ8 is clockwise; Blender wants CCW
                v = verts[i]
                co.append(conv((v[0] + off[0], v[1] + off[1], v[2] + off[2])))
                uvs.append((v[6], v[7]))
                nml.append(conv(v[3:6]))
            faces.append((base, base + 1, base + 2))
    me = bpy.data.meshes.new("m")
    me.from_pydata(co, [], faces)
    uvl = me.uv_layers.new()
    for i, uv in enumerate(uvs):
        uvl.data[i].uv = uv
    if os.environ.get("PREVIEW_NORMALS"):         # the file's own vertex normals, smooth shaded
        me.polygons.foreach_set("use_smooth", [True] * len(faces))
        me.use_auto_smooth = True
        me.normals_split_custom_set(nml)
    ob = bpy.data.objects.new("obj", me)
    bpy.context.scene.collection.objects.link(ob)

    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    mat.use_backface_culling = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.7
    if tex and os.path.exists(tex):
        tn = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(tex)
        mat.node_tree.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(mat)
    return co

co = []
CLIP = [float(v) for v in os.environ["PREVIEW_CLIP"].split(",")] if os.environ.get("PREVIEW_CLIP") else None
for _p in path.split(","):
    co += load(_p)

bb = [Vector(c) for c in co]
lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
if CLIP:
    a_, b_ = Vector(conv(CLIP[:3])), Vector(conv(CLIP[3:]))
    lo = Vector((min(a_.x, b_.x), min(a_.y, b_.y), min(a_.z, b_.z)))
    hi = Vector((max(a_.x, b_.x), max(a_.y, b_.y), max(a_.z, b_.z)))
ctr, size = (lo + hi) / 2, max((hi - lo))

cam_data = bpy.data.cameras.new("c")
cam = bpy.data.objects.new("c", cam_data)
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
target = ctr
aspect = 0.6
if ":" in view:
    a, b = view.split(":")
    cam.location = Vector(conv([float(v) for v in a.split(",")]))
    target = Vector(conv([float(v) for v in b.split(",")]))
    cam_data.lens = float(os.environ.get("PREVIEW_LENS", "16"))
    cam_data.clip_start = 0.02
else:
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = size * 1.08
    d = {"side": Vector((-1, 0, 0)), "port": Vector((1, 0, 0)), "top": Vector((0, 0, 1)), "front": Vector((0, -1, 0)),
         "iso": Vector((-0.8, -1.0, 0.55)), "rear": Vector((0.7, 1.0, 0.45))}[view]
    cam.location = ctr + d.normalized() * size * 3
    cam_data.clip_end = size * 10
    if view in ("side", "front", "port"):
        aspect = 0.42
    if CLIP:
        # frame the box exactly: the image's width and height are the box's extents across the view
        ext = hi - lo
        w_, h_ = {"side": (ext.y, ext.z), "port": (ext.y, ext.z), "front": (ext.x, ext.z),
                  "top": (ext.x, ext.y)}.get(view, (size, size))
        cam_data.ortho_scale = max(w_, h_)
        aspect = h_ / w_
        if h_ > w_:
            cam_data.sensor_fit = "VERTICAL"
        print("ortho: view %s centre %.4f %.4f %.4f (X-Plane m) width %.4f height %.4f" % (
            view, ctr.x, ctr.z, -ctr.y, w_, h_))
if os.environ.get("PREVIEW_CAM"):
    # an exact camera (tools/photo_match.py): location, axes as columns, lens on a 36 mm sensor
    import json
    from mathutils import Matrix
    pc = json.load(open(os.environ["PREVIEW_CAM"]))
    cam_data.type = "PERSP"
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = 36.0
    cam_data.lens = pc["lens"]
    cam_data.clip_start, cam_data.clip_end = 0.02, 100.0
    cols = pc["cols"]
    rot = Matrix([[cols[j][i] for j in range(3)] for i in range(3)])
    cam.matrix_world = Matrix.Translation(Vector(pc["loc"])) @ rot.to_4x4()
    width, aspect = pc["w"], pc["h"] / pc["w"]
else:
    direction = target - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

for ang, energy in (((0.9, 0.2, 0.6), 3.0), ((-0.6, -0.4, 2.4), 1.2)):
    ld = bpy.data.lights.new("s", "SUN")
    ld.energy = energy
    lo_ = bpy.data.objects.new("s", ld)
    lo_.rotation_euler = ang
    bpy.context.scene.collection.objects.link(lo_)
world = bpy.data.worlds.new("w")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.72, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.9
world.color = (0.45, 0.65, 0.9)            # what the workbench renderer shows behind everything
bpy.context.scene.world = world

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "STUDIO"
sc.display.shading.color_type = "TEXTURE"
sc.display.shading.show_backface_culling = True
sc.display.shading.show_cavity = True
sc.render.resolution_x = width
sc.render.resolution_y = int(width * aspect)
sc.render.filepath = out
sc.view_settings.view_transform = "Standard"
bpy.ops.render.render(write_still=True)
print("rendered", out, len(co) // 3, "tris")
