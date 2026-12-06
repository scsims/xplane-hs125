"""Minimal X-Plane OBJ8 writer: meshes, an animation tree, manipulators.

All geometry is authored in FEET in aircraft axes (x right, y up, z aft) and
converted to metres on output.  Triangles are authored counter-clockwise seen
from outside (right-hand normal); OBJ8 wants clockwise, so indices are reversed
when written.
"""
import math

FT = 0.3048


# ------------------------------------------------------------------ vectors
def add(a, b): return (a[0] + b[0], a[1] + b[1], a[2] + b[2])
def sub(a, b): return (a[0] - b[0], a[1] - b[1], a[2] - b[2])
def mul(a, s): return (a[0] * s, a[1] * s, a[2] * s)
def dot(a, b): return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
def cross(a, b): return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
def length(a): return math.sqrt(dot(a, a))


def norm(a):
    l = length(a)
    return (0.0, 1.0, 0.0) if l < 1e-12 else (a[0] / l, a[1] / l, a[2] / l)


def rot_about(p, axis, deg):
    """Rodrigues rotation of p about a unit axis (right-hand rule)."""
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return add(add(mul(p, c), mul(cross(axis, p), s)), mul(axis, dot(axis, p) * (1 - c)))


# ------------------------------------------------------------------ mesh
class Mesh:
    def __init__(self):
        self.v = []     # (pos, normal, (u, v))
        self.t = []     # (a, b, c) CCW from outside

    def vert(self, p, n, uv):
        self.v.append((tuple(p), tuple(n), tuple(uv)))
        return len(self.v) - 1

    def tri(self, a, b, c):
        self.t.append((a, b, c))

    def merge(self, other, offset=(0.0, 0.0, 0.0)):
        base = len(self.v)
        for p, n, uv in other.v:
            self.v.append((add(p, offset), n, uv))
        for a, b, c in other.t:
            self.t.append((a + base, b + base, c + base))
        return self

    def translated(self, d):
        m = Mesh()
        m.v = [(add(p, d), n, uv) for p, n, uv in self.v]
        m.t = list(self.t)
        return m

    def poly(self, pts, uvs, normal=None):
        """Flat convex polygon as a fan.  pts must be CCW seen from the front."""
        n = normal or norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        idx = [self.vert(p, n, uv) for p, uv in zip(pts, uvs)]
        for k in range(1, len(idx) - 1):
            self.tri(idx[0], idx[k], idx[k + 1])
        return self

    def grid(self, pts, uv, out_hint=None, closed_j=False, keep=None):
        """Smooth-shaded quad grid.  pts[i][j] positions; uv(i, j, p) -> (u, v).
        out_hint(p) -> approximate outward direction, used to orient the surface."""
        ni, nj = len(pts), len(pts[0])
        acc = [[(0.0, 0.0, 0.0)] * nj for _ in range(ni)]
        quads, score = [], 0.0
        jmax = nj if closed_j else nj - 1
        for i in range(ni - 1):
            for j in range(jmax):
                j2 = (j + 1) % nj
                p00, p10, p11, p01 = pts[i][j], pts[i + 1][j], pts[i + 1][j2], pts[i][j2]
                n = cross(sub(p11, p00), sub(p01, p10))
                if length(n) < 1e-12:
                    continue
                if keep and not keep(mul(add(add(p00, p10), add(p11, p01)), 0.25)):
                    continue
                quads.append((i, j, j2))
                if out_hint:
                    c = mul(add(add(p00, p10), add(p11, p01)), 0.25)
                    score += dot(n, out_hint(c))
                for (a, b) in ((i, j), (i + 1, j), (i + 1, j2), (i, j2)):
                    acc[a][b] = add(acc[a][b], n)
        flip = out_hint is not None and score < 0
        sgn = -1.0 if flip else 1.0
        idx = [[self.vert(pts[i][j], norm(mul(acc[i][j], sgn)), uv(i, j, pts[i][j]))
                for j in range(nj)] for i in range(ni)]
        for i, j, j2 in quads:
            a, b, c, d = idx[i][j], idx[i + 1][j], idx[i + 1][j2], idx[i][j2]
            if flip:
                self.tri(a, c, b); self.tri(a, d, c)
            else:
                self.tri(a, b, c); self.tri(a, c, d)
        return self

    def box(self, lo, hi, uv):
        """Axis-aligned box, flat shaded, single uv point (solid colour swatch)."""
        x0, y0, z0 = lo
        x1, y1, z1 = hi
        faces = [
            ([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], (0, 0, 1)),
            ([(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)], (0, 0, -1)),
            ([(x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)], (1, 0, 0)),
            ([(x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)], (-1, 0, 0)),
            ([(x0, y1, z1), (x1, y1, z1), (x1, y1, z0), (x0, y1, z0)], (0, 1, 0)),
            ([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0)),
        ]
        for pts, n in faces:
            self.poly(pts, [uv] * 4, n)
        return self

    def cylinder(self, p0, p1, r0, r1, uv, segs=12, caps=True):
        """Cylinder / cone from p0 to p1, solid colour."""
        axis = norm(sub(p1, p0))
        ref = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
        u = norm(cross(axis, ref))
        w = cross(axis, u)
        rings = []
        for p, r in ((p0, r0), (p1, r1)):
            rings.append([add(p, add(mul(u, r * math.cos(2 * math.pi * k / segs)),
                                     mul(w, r * math.sin(2 * math.pi * k / segs)))) for k in range(segs)])
        mid = mul(add(p0, p1), 0.5)
        self.grid(rings, lambda i, j, p: uv, out_hint=lambda c: sub(c, mid), closed_j=True)
        if caps:
            for p, ring, n in ((p0, rings[0], mul(axis, -1)), (p1, rings[1], axis)):
                c = self.vert(p, n, uv)
                ids = [self.vert(q, n, uv) for q in ring]
                for k in range(segs):
                    a, b = ids[k], ids[(k + 1) % segs]
                    if dot(cross(sub(ring[k], p), sub(ring[(k + 1) % segs], p)), n) > 0:
                        self.tri(c, a, b)
                    else:
                        self.tri(c, b, a)
        return self


def num(x):
    """Plain decimal text.  X-Plane's OBJ reader does not understand exponent notation
    (1e+06 is read as 1), so values must never be written in a format that can produce it."""
    t = ("%.6f" % x).rstrip("0").rstrip(".")
    return "0" if t in ("", "-0") else t


# ------------------------------------------------------------------ scene tree
class Node:
    def __init__(self, name="", mesh=None):
        self.name = name
        self.mesh = mesh
        self.anim = []          # list of tuples, see Obj._anim
        self.children = []
        self.manip = None       # full "ATTR_manip_..." line
        self.light = None       # (v1, v2, dataref) for ATTR_light_level
        self.attrs = []         # raw attribute lines emitted before TRIS
        self.invisible = False  # not drawn but still clickable (ATTR_draw_disable)

    def add(self, child):
        self.children.append(child)
        return child

    # animation helpers (feet / degrees)
    def at(self, p):
        self.anim.append(("trans", p, p, 0, 0, "none")); return self

    def trans(self, p1, p2, v1, v2, dref):
        self.anim.append(("trans", p1, p2, v1, v2, dref)); return self

    def rot(self, axis, a1, a2, v1, v2, dref):
        self.anim.append(("rot", norm(axis), a1, a2, v1, v2, dref)); return self

    def rot_keys(self, axis, keys, dref):
        self.anim.append(("rotkeys", norm(axis), keys, dref)); return self

    def trans_keys(self, keys, dref):
        """Keyframed translation: keys [(value, (x, y, z) ft)], held at the ends (a two-value
        ANIM_trans extrapolates beyond its range)."""
        self.anim.append(("transkeys", keys, dref)); return self

    def show(self, v1, v2, dref):
        self.anim.append(("show", v1, v2, dref)); return self

    def hide(self, v1, v2, dref):
        self.anim.append(("hide", v1, v2, dref)); return self


class Obj:
    def __init__(self, texture, texture_lit=None, texture_normal=None):
        self.texture, self.texture_lit, self.texture_normal = texture, texture_lit, texture_normal
        self.root = Node("root")
        self.header = []        # extra global lines
        self.lights = []        # LIGHT_PARAM lines (static, in the object's own space)

    def write(self, path):
        verts, body = [], []

        def emit(node, depth):
            ind = "\t" * depth
            wrap = bool(node.anim)
            if wrap:
                body.append(ind + "ANIM_begin")
                for a in node.anim:
                    body.extend(ind + "\t" + ln for ln in self._anim(a))
                ind += "\t"
            if node.mesh is not None and node.mesh.t:
                base = len(verts)
                verts.extend(node.mesh.v)
                first = len(self._idx)
                for a, b, c in node.mesh.t:
                    self._idx.extend((base + a, base + c, base + b))   # CCW -> CW
                for ln in node.attrs:
                    body.append(ind + ln)
                if node.invisible:
                    body.append(ind + "ATTR_draw_disable")
                if node.light:
                    body.append(ind + "ATTR_light_level %s %s %s" % (num(node.light[0]), num(node.light[1]), node.light[2]))
                if node.manip:
                    body.append(ind + node.manip)
                body.append(ind + "TRIS %d %d" % (first, len(node.mesh.t) * 3))
                if node.invisible:
                    body.append(ind + "ATTR_draw_enable")
                if node.manip:
                    body.append(ind + "ATTR_manip_none")
                if node.light:
                    body.append(ind + "ATTR_light_level_reset")
            for ch in node.children:
                emit(ch, depth + (1 if wrap else 0))
            if wrap:
                body.append("\t" * depth + "ANIM_end")

        self._idx = []
        emit(self.root, 0)
        out = ["A", "800", "OBJ", "", "TEXTURE " + self.texture]
        if self.texture_lit:
            out.append("TEXTURE_LIT " + self.texture_lit)
        if self.texture_normal:
            out.append("TEXTURE_NORMAL " + self.texture_normal)
        out += self.header
        out += ["", "POINT_COUNTS %d 0 0 %d" % (len(verts), len(self._idx)), ""]
        for p, n, uv in verts:
            out.append("VT %.5f %.5f %.5f %.4f %.4f %.4f %.5f %.5f" % (
                p[0] * FT, p[1] * FT, p[2] * FT, n[0], n[1], n[2], uv[0], uv[1]))
        out.append("")
        idx = self._idx
        full = len(idx) // 10 * 10
        for k in range(0, full, 10):
            out.append("IDX10 " + " ".join(str(i) for i in idx[k:k + 10]))
        for i in idx[full:]:
            out.append("IDX %d" % i)
        out.append("")
        out += body
        out += self.lights
        with open(path, "w", newline="\n") as f:
            f.write("\n".join(out) + "\n")
        return len(verts), len(idx) // 3

    @staticmethod
    def _anim(a):
        kind = a[0]
        if kind == "trans":
            _, p1, p2, v1, v2, dref = a
            return ["ANIM_trans %.5f %.5f %.5f %.5f %.5f %.5f %s %s %s" % (
                p1[0] * FT, p1[1] * FT, p1[2] * FT, p2[0] * FT, p2[1] * FT, p2[2] * FT, num(v1), num(v2), dref)]
        if kind == "rot":
            _, ax, a1, a2, v1, v2, dref = a
            return ["ANIM_rotate %.5f %.5f %.5f %s %s %s %s %s" % (
                ax[0], ax[1], ax[2], num(a1), num(a2), num(v1), num(v2), dref)]
        if kind == "rotkeys":
            _, ax, keys, dref = a
            lines = ["ANIM_rotate_begin %.5f %.5f %.5f %s" % (ax[0], ax[1], ax[2], dref)]
            lines += ["ANIM_rotate_key %s %s" % (num(v), num(ang)) for v, ang in keys]
            return lines + ["ANIM_rotate_end"]
        if kind == "transkeys":
            _, keys, dref = a
            lines = ["ANIM_trans_begin %s" % dref]
            lines += ["ANIM_trans_key %s %.5f %.5f %.5f" % (num(v), p[0] * FT, p[1] * FT, p[2] * FT) for v, p in keys]
            return lines + ["ANIM_trans_end"]
        if kind in ("show", "hide"):
            _, v1, v2, dref = a
            return ["ANIM_%s %s %s %s" % (kind, num(v1), num(v2), dref)]
        raise ValueError(kind)
