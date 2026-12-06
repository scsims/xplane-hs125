"""Render the aircraft's icons for X-Plane's aircraft picker (flight configuration): one per
livery, in the style of Laminar's (800 x 450 on a transparent background, the aircraft three-
quarters from ahead, and a 174 x 107 thumbnail).  Run after `python3 build.py`:

    blender -b -P tools/render_icons.py [-- <livery serial> ...]

Writes src/icons/<serial>.png at twice the size; build.py shrinks each to <acf>_icon11.png and
crops <acf>_icon11_thumb.png from it, in the aircraft's folder (the first livery) and in each
livery's.  Cycles on the CPU, several minutes in all: rerun after changing the paint.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import liveries as LV  # noqa: E402

ACF = os.path.join(ROOT, "build", "HS125 Dominie T1")
OBJS = ("exterior.obj", "exterior_glass.obj", "cockpit_out.obj", "cabin.obj", "cockpit_glass.obj", "cabin_glass.obj")
OUT = os.path.join(ROOT, "src", "icons")
# the state the picture shows: door shut, gear down (other animations are drawn at rest)
STATE = {"hs125/door/ratio": 0.0, "sim/flightmodel2/gear/deploy_ratio[0]": 1.0,
         "sim/flightmodel2/gear/deploy_ratio[1]": 1.0, "sim/flightmodel2/gear/deploy_ratio[2]": 1.0}
W, H, SS = 800, 450, 2          # rendered SS times larger, then shrunk (smooth edges)
CAM = ((15.5, 4.6, -7.5), (0.3, 0.4, 6.6))     # X-Plane axes, metres: ahead and to starboard, a little above
LENS = 44


def conv(p):
    return (p[0], -p[2], p[1])


def _interp(keys, v):
    """keys [(value, out)], clamped at the ends."""
    if v <= keys[0][0]:
        return keys[0][1]
    for (v0, a0), (v1, a1) in zip(keys, keys[1:]):
        if v <= v1:
            return a0 + (a1 - a0) * (v - v0) / (v1 - v0) if v1 != v0 else a1
    return keys[-1][1]


def load(path, tex_override=None):
    """An OBJ8 file posed for STATE: translations, rotations (two-value, extrapolated as X-Plane
    does, and keyframed), hide and show by the datarefs STATE gives; others at rest."""
    from mathutils import Matrix
    verts, idx, tris, tex = [], [], [], None
    stack, cur, hid = [], Matrix.Identity(4), False
    disabled = False
    rkeys = None
    for ln in open(path):
        w = ln.split()
        if not w:
            continue
        k = w[0]
        if k == "TEXTURE" and len(w) > 1:
            tex = os.path.join(os.path.dirname(path), w[1])
        elif k == "VT":
            verts.append([float(v) for v in w[1:9]])
        elif k in ("IDX", "IDX10"):
            idx.extend(int(v) for v in w[1:])
        elif k == "ANIM_begin":
            stack.append((cur, hid))
        elif k == "ANIM_end":
            cur, hid = stack.pop()
        elif k == "ANIM_trans":
            v = [float(x) for x in w[1:9]]
            f = 0.0
            if w[9] in STATE and v[7] != v[6]:
                f = (STATE[w[9]] - v[6]) / (v[7] - v[6])
            cur = cur @ Matrix.Translation([v[i] + f * (v[3 + i] - v[i]) for i in range(3)])
        elif k == "ANIM_rotate":
            ax = [float(x) for x in w[1:4]]
            a1, a2, v1, v2 = (float(x) for x in w[4:8])
            if w[8] in STATE:
                ang = a1 + (STATE[w[8]] - v1) / (v2 - v1) * (a2 - a1) if v2 != v1 else a1
                cur = cur @ Matrix.Rotation(math.radians(ang), 4, ax)
        elif k == "ANIM_rotate_begin":
            rkeys = ([float(x) for x in w[1:4]], w[4], [])
        elif k == "ANIM_rotate_key":
            rkeys[2].append((float(w[1]), float(w[2])))
        elif k == "ANIM_rotate_end":
            ax, dref, keys = rkeys
            if dref in STATE:
                cur = cur @ Matrix.Rotation(math.radians(_interp(keys, STATE[dref])), 4, ax)
        elif k in ("ANIM_hide", "ANIM_show") and w[3] in STATE:
            if float(w[1]) <= STATE[w[3]] <= float(w[2]):
                hid = k == "ANIM_hide"
        elif k == "ATTR_draw_disable":
            disabled = True
        elif k == "ATTR_draw_enable":
            disabled = False
        elif k == "TRIS" and not disabled and not hid:
            tris.append((int(w[1]), int(w[2]), cur.copy()))
    if tex_override and os.path.basename(tex or "") == "exterior.png":
        tex = tex_override
    co, faces, uvs, nml = [], [], [], []
    for first, count, off in tris:
        for j in range(first, first + count, 3):
            a, b, c = idx[j], idx[j + 1], idx[j + 2]
            base = len(co)
            for i in (a, c, b):
                v = verts[i]
                p = off @ Vector((v[0], v[1], v[2], 1.0))
                nn = off.to_3x3() @ Vector(v[3:6])
                co.append(conv(p[:3]))
                uvs.append((v[6], v[7]))
                nml.append(conv(nn))
            faces.append((base, base + 1, base + 2))
    me = bpy.data.meshes.new(os.path.basename(path))
    me.from_pydata(co, [], faces)
    uvl = me.uv_layers.new()
    for i, uv in enumerate(uvs):
        uvl.data[i].uv = uv
    me.polygons.foreach_set("use_smooth", [True] * len(faces))
    me.use_auto_smooth = True
    me.normals_split_custom_set(nml)
    ob = bpy.data.objects.new(os.path.basename(path), me)
    bpy.context.scene.collection.objects.link(ob)
    glass = "glass" in os.path.basename(path)
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.4
    if os.path.basename(path) == "exterior_glass.obj":
        # the lamps' clear covers: nearly transparent, glossy
        bsdf.inputs["Base Color"].default_value = (0.9, 0.93, 0.96, 1)
        bsdf.inputs["Alpha"].default_value = 0.12
        bsdf.inputs["Roughness"].default_value = 0.03
    elif glass:
        # the panes: dark and glossy (their textures are rain and tint)
        bsdf.inputs["Base Color"].default_value = (0.02, 0.025, 0.035, 1)
        bsdf.inputs["Roughness"].default_value = 0.05
    elif tex and os.path.exists(tex):
        tn = nt.nodes.new("ShaderNodeTexImage")
        tn.image = bpy.data.images.load(tex)
        tn.interpolation = "Cubic"
        nt.links.new(tn.outputs["Color"], bsdf.inputs["Base Color"])
        nml_path = tex.replace(".png", "_NML.png")
        if os.path.exists(nml_path):
            # X-Plane's NORMAL_METALNESS map: blue the metalness, alpha the gloss
            nn = nt.nodes.new("ShaderNodeTexImage")
            nn.image = bpy.data.images.load(nml_path)
            nn.image.colorspace_settings.name = "Non-Color"
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(nn.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
            inv = nt.nodes.new("ShaderNodeMath")
            inv.operation = "SUBTRACT"
            inv.inputs[0].default_value = 1.0
            nt.links.new(nn.outputs["Alpha"], inv.inputs[1])
            rng = nt.nodes.new("ShaderNodeMapRange")       # gloss 1 -> roughness 0.08
            rng.inputs["To Min"].default_value = 0.08
            rng.inputs["To Max"].default_value = 0.9
            nt.links.new(inv.outputs[0], rng.inputs["Value"])
            nt.links.new(rng.outputs["Result"], bsdf.inputs["Roughness"])
    me.materials.append(mat)
    return ob


def render(serial, tex):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name in OBJS:
        p = os.path.join(ACF, "objects", name)
        if os.path.exists(p):
            load(p, tex)
    cam_data = bpy.data.cameras.new("c")
    cam_data.lens = LENS
    cam = bpy.data.objects.new("c", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    cam.location = Vector(conv(CAM[0]))
    cam.rotation_euler = (Vector(conv(CAM[1])) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for rot, energy, angle in (((0.75, 0.15, 2.3), 4.0, 0.05), ((1.2, 0.0, -0.9), 1.0, 0.5)):
        ld = bpy.data.lights.new("sun", "SUN")
        ld.energy = energy
        ld.angle = angle
        lo = bpy.data.objects.new("sun", ld)
        lo.rotation_euler = rot
        bpy.context.scene.collection.objects.link(lo)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.72, 0.86, 1)
    bg.inputs[1].default_value = 0.8
    sc = bpy.context.scene
    sc.world = world
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48
    sc.cycles.use_denoising = False          # no OIDN in this Blender (headless bakes go black)
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = W * SS, H * SS
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.view_settings.view_transform = "Standard"
    sc.render.filepath = os.path.join(OUT, serial + ".png")
    bpy.ops.render.render(write_still=True)


def check(out, view, state, serial=None, lens=None):
    """A check render (not an icon): blender -b -P tools/render_icons.py -- --check out.png
    "x,y,z:tx,ty,tz" '{"dataref": value}' [serial] [lens]: metres, X-Plane axes."""
    global CAM, LENS, OUT
    STATE.update(json.loads(state))
    a, b = view.split(":")
    CAM = (tuple(float(v) for v in a.split(",")), tuple(float(v) for v in b.split(",")))
    LENS = float(lens) if lens else LENS
    k = next((i for i, L in enumerate(LV.LIVERIES) if L["serial"] == serial), 0)
    L = LV.LIVERIES[k]
    tex = os.path.join(ACF, "objects", "exterior.png") if k == 0 else \
        os.path.join(ACF, "liveries", L["name"], "objects", "exterior.png")
    OUT = os.path.dirname(os.path.abspath(out))
    render(os.path.splitext(os.path.basename(out))[0], tex)


def main():
    os.makedirs(OUT, exist_ok=True)
    want = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if want and want[0] == "--check":
        return check(*want[1:])
    for k, L in enumerate(LV.LIVERIES):
        if want and L["serial"] not in want:
            continue
        tex = os.path.join(ACF, "objects", "exterior.png") if k == 0 else \
            os.path.join(ACF, "liveries", L["name"], "objects", "exterior.png")
        render(L["serial"], tex)
        print("icon:", L["serial"])


main()
