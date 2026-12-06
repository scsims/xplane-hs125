"""Bake the cockpit's tileable material textures from Blender procedural nodes.

    blender -b -P tools/bake_textures.py -- [out_dir]      (default src/textures)

Each material is a node tree of Blender's procedural textures (wave, noise, Voronoi) on a unit
plane, baked with Cycles to a 512 x 512 colour tile (EMIT) and a tangent-space normal tile
(NORMAL, from the bump).  The tiles repeat seamlessly: the threads are whole numbers of waves
across the tile, and the noise is sampled on a 4-D torus, (cos u, sin u, cos v, sin v).

    fabric  the seats' woven grey upholstery (photographs: hs125_dominie_cockpit*.jpg)
    lining  the crinkle-finish grey paint of the walls, linings and consoles
    fibreglass  the painted glass-fibre mouldings: cockpit shell, bulkheads, footwell
    sheepskin  the pilots' seat covers

cockpit.py copies the tiles into its atlas (TILES) and maps the seats, linings and console sides
with world-aligned repeating UVs.  The baked PNGs are kept in the source tree, so building the
aircraft does not need Blender.
"""
import math
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "textures")
SIZE = 512
TAU = 2 * math.pi


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 16
    sc.cycles.device = "CPU"
    sc.cycles.use_denoising = False          # this build has no OpenImageDenoise
    bpy.ops.mesh.primitive_plane_add(size=1.0)
    return bpy.context.active_object


class Tree:
    def __init__(self, mat):
        mat.use_nodes = True
        self.nt = mat.node_tree
        self.nt.nodes.clear()
        self.x = 0

    def node(self, kind, **inputs):
        n = self.nt.nodes.new(kind)
        n.location = (self.x, 0)
        self.x += 200
        for k, v in inputs.items():
            if k.startswith("_"):
                setattr(n, k[1:], v)
            elif hasattr(v, "bl_idname") or isinstance(v, bpy.types.NodeSocket):
                self.nt.links.new(v, n.inputs[k])
            else:
                n.inputs[k].default_value = v
        return n

    def math(self, op, a, b=None):
        n = self.node("ShaderNodeMath", _operation=op)
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.nt.links.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v
        return n.outputs[0]


def torus(t, uv, radius):
    """Seamless 4-D coordinates for a noise texture: (vector, w)."""
    sep = t.node("ShaderNodeSeparateXYZ", Vector=uv)
    a = t.math("MULTIPLY", sep.outputs[0], TAU)
    b = t.math("MULTIPLY", sep.outputs[1], TAU)
    ca, sa = t.math("MULTIPLY", t.math("COSINE", a), radius), t.math("MULTIPLY", t.math("SINE", a), radius)
    cb, sb = t.math("MULTIPLY", t.math("COSINE", b), radius), t.math("MULTIPLY", t.math("SINE", b), radius)
    vec = t.node("ShaderNodeCombineXYZ", X=ca, Y=sa, Z=cb)
    return vec.outputs[0], sb


def noise4(t, uv, radius, scale, detail, rough):
    vec, w = torus(t, uv, radius)
    n = t.node("ShaderNodeTexNoise", _noise_dimensions="4D", Vector=vec, W=w, Scale=scale, Detail=detail, Roughness=rough)
    return n.outputs["Fac"]


def bands(t, uv, count, axis):
    """Wave bands, a whole number of periods across the tile (Blender: phase = 20 * coord * scale)."""
    n = t.node("ShaderNodeTexWave", _wave_type="BANDS", _bands_direction=axis, _wave_profile="SIN",
               Vector=uv, Scale=TAU * count / 20.0, Distortion=0.0, Detail=0.0)
    return n.outputs["Fac"]


def ramp(t, fac, c0, c1):
    r = t.node("ShaderNodeValToRGB", Fac=fac)
    r.color_ramp.elements[0].color = c0 + (1.0,)
    r.color_ramp.elements[1].color = c1 + (1.0,)
    return r.outputs["Color"]


def srgb(c):
    return tuple(((v / 255.0 + 0.055) / 1.055) ** 2.4 if v / 255.0 > 0.04045 else v / 255.0 / 12.92 for v in c)


def material(name, build):
    obj = reset()
    mat = bpy.data.materials.new(name)
    obj.data.materials.append(mat)
    t = Tree(mat)
    uv = t.node("ShaderNodeTexCoord").outputs["UV"]
    colour, height, strength = build(t, uv)
    bump = t.node("ShaderNodeBump", Strength=strength, Distance=0.02, Height=height)
    bsdf = t.node("ShaderNodeBsdfPrincipled", Normal=bump.outputs["Normal"])
    t.nt.links.new(colour, bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.0
    out = t.node("ShaderNodeOutputMaterial")
    t.nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    for kind, suffix in (("EMIT", "col"), ("NORMAL", "nrm")):
        img = bpy.data.images.new("%s_%s" % (name, suffix), SIZE, SIZE)
        if suffix == "nrm":
            img.colorspace_settings.name = "Non-Color"
        tex = t.node("ShaderNodeTexImage")
        tex.image = img
        t.nt.nodes.active = tex
        bpy.context.scene.cycles.bake_type = kind
        bpy.context.scene.render.bake.normal_space = "TANGENT"
        bpy.ops.object.bake(type=kind)
        path = os.path.join(OUT, "%s_%s.png" % (name, suffix))
        img.filepath_raw = path
        img.file_format = "PNG"
        img.save()
        t.nt.nodes.remove(tex)
        print("baked", path)


def fabric(t, uv):
    """Plain-woven upholstery: warp and weft threads, a fibre grain and a slight mottle."""
    warp, weft = bands(t, uv, 40, "X"), bands(t, uv, 40, "Y")
    weave = t.math("MULTIPLY", t.math("ADD", warp, weft), 0.5)
    fibre = noise4(t, uv, 6.0, 9.0, 8.0, 0.7)
    mottle = noise4(t, uv, 1.0, 2.0, 3.0, 0.5)
    shade = t.math("ADD", t.math("MULTIPLY", weave, 0.55), t.math("MULTIPLY", fibre, 0.45))
    base = ramp(t, mottle, srgb((150, 152, 158)), srgb((172, 174, 180)))
    tint = ramp(t, shade, srgb((150, 150, 150)), srgb((255, 255, 255)))
    mix = t.node("ShaderNodeMix", _data_type="RGBA", _blend_type="MULTIPLY", Factor=1.0)
    t.nt.links.new(base, mix.inputs[6])
    t.nt.links.new(tint, mix.inputs[7])
    return mix.outputs[2], shade, 0.8


def lining(t, uv):
    """Crinkle-finish paint: a fine cellular ripple over a soft noise."""
    vec, w = torus(t, uv, 4.0)
    vor = t.node("ShaderNodeTexVoronoi", _voronoi_dimensions="4D", _feature="SMOOTH_F1", Vector=vec, W=w, Scale=6.0)
    fine = noise4(t, uv, 3.0, 12.0, 6.0, 0.6)
    h = t.math("ADD", t.math("MULTIPLY", vor.outputs["Distance"], 0.6), t.math("MULTIPLY", fine, 0.4))
    tone = noise4(t, uv, 1.0, 1.5, 2.0, 0.5)
    col = ramp(t, tone, srgb((146, 156, 165)), srgb((158, 168, 177)))
    return col, h, 0.25


def fibreglass(t, uv):
    """Painted glass-fibre moulding: a fine, matt, slightly rough paint skin, with the glass
    strands faintly printing through."""
    fine = noise4(t, uv, 8.0, 14.0, 10.0, 0.75)                 # paint roughness
    vec, w = torus(t, uv, 2.0)
    strands = t.node("ShaderNodeTexVoronoi", _voronoi_dimensions="4D", _feature="DISTANCE_TO_EDGE",
                     Vector=vec, W=w, Scale=5.0)
    edge = t.math("POWER", t.math("MINIMUM", t.math("MULTIPLY", strands.outputs["Distance"], 12.0), 1.0), 0.5)
    h = t.math("ADD", t.math("MULTIPLY", fine, 0.8), t.math("MULTIPLY", edge, 0.2))
    tone = noise4(t, uv, 1.0, 1.8, 2.0, 0.5)
    col = ramp(t, tone, srgb((146, 153, 158)), srgb((156, 163, 168)))
    return col, h, 0.3


def sheepskin(t, uv):
    """Sheepskin seat cover: dense curly wool in tufts, cream with shadowed hollows."""
    vec, w = torus(t, uv, 3.0)
    tufts = t.node("ShaderNodeTexVoronoi", _voronoi_dimensions="4D", _feature="SMOOTH_F1",
                   Vector=vec, W=w, Scale=7.0)
    curl = noise4(t, uv, 6.0, 22.0, 14.0, 0.8)
    tuft = t.math("SUBTRACT", 1.0, t.math("MINIMUM", tufts.outputs["Distance"], 1.0))
    h = t.math("ADD", t.math("MULTIPLY", tuft, 0.72), t.math("MULTIPLY", curl, 0.28))
    col = ramp(t, h, srgb((170, 162, 146)), srgb((252, 249, 240)))
    return col, h, 1.0


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    material("lining", lining)
    material("fibreglass", fibreglass)
    material("sheepskin", sheepskin)
