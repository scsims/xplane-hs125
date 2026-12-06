"""Rain glass for X-Plane 12's windshield rain, and the wiper gradient texture.

X-Plane draws rain on attached objects whose lighting mode is "Outside Rain Glass" (_obj_flags
8194, outward normals) or "Inside Reflector" (8195, inward normals).  The glass is the flight-deck
glazing of the fuselage itself, built from the same sections as the cockpit shell
(cockpit.section_at): the two forward panels either side of the centre post (above the sill,
below the windscreen header) and the side windows behind them, split at the pillar.

Each pane is its own UV island at one texel density, so drops are the same size everywhere and
cannot jump between panes.  The wipers' swept area is a gradient texture in the same UV space:
for every texel of a forward pane, the angle at which its wiper's blade passes over it, from
black at the parked edge (0 deg) to full at the end of the sweep (red: port wiper, green:
starboard), zero where the blade never reaches.  The blade geometry is cockpit.py's (pivot, arm,
80 deg sweep), so the texture is computed rather than baked.
"""
import bisect
import math
import os

from PIL import Image

from . import cockpit as C
from .obj8 import Mesh, Node, Obj, add, mul, sub, dot, norm, cross

TEX = 1024
DENS = 125.0              # texels a foot (about 2.4 mm a texel)
K_OUT, K_IN = 1.004, 0.99  # section scale of the outside glass and the inside reflector
Z_FWD = (5.5, 8.4)       # station range of the forward panes (cockpit.GLASS_FWD, up to the top outboard corner)
Z_SIDE = {"p2": (7.25, 9.1), "p3": (9.08, 9.95)}   # cockpit.GLASS_SIDE
SWEEP = C.WIPER_SWEEP     # deg (cockpit.py), from C.WIPER_PARK_DEG above the parked side
BLADE_R = (0.12, 0.98)    # ft from the pivot covered by the blade, with a little margin
NOMINAL_WIDTH = 0.02      # share of the arc the blade covers at rest


def point(z, th, k):
    """The (flattened) skin point: the forward panes are flat (cockpit.flat_point)."""
    return C.flat_point(z, th, k)


def head_y(z):
    return C.section_at(z)[0] * 0.955 - 0.42


def inside(z, th, name):
    """The glazing is defined once, in cockpit.pane_fields (from the three-view).  The glass runs
    a little past each opening's edge, behind the skin, so no gap shows round the pane."""
    return C.pane_fields(z, th).get(name, -1.0) > -0.04


def interp(x, xs, ys):
    """Linear interpolation on increasing xs, clamped at the ends (numpy.interp)."""
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    i = bisect.bisect_right(xs, x) - 1
    f = (x - xs[i]) / (xs[i + 1] - xs[i])
    return ys[i] + f * (ys[i + 1] - ys[i])


def cumulative(pts):
    out = [0.0]
    for p, q in zip(pts, pts[1:]):
        out.append(out[-1] + math.dist(p, q))
    return out


# arc length round a section from the crown (th = 0), and along the fuselage at a given angle
TH = [math.radians(-90.0 + 0.25 * i) for i in range(721)]


def arc_row(z):
    s = cumulative([point(z, t, 1.0)[:2] for t in TH])
    s0 = interp(0.0, TH, s)
    return [v - s0 for v in s]                 # signed: negative to port


def along_z(zs, th):
    return cumulative([point(z, th, 1.0) for z in zs])


class Pane:
    """One pane: a grid in (z, theta), its UV mapping, and the inverse for the textures."""

    def __init__(self, name, kind, z0, z1, side):
        self.name, self.kind, self.side = name, kind, side
        nz = max(8, int((z1 - z0) / 0.04) + 1)
        self.zs = [z0 + (z1 - z0) * i / (nz - 1) for i in range(nz)]
        self.rows = [arc_row(z) for z in self.zs]
        # angular extent: the glazed part of each row
        keep = []
        for z in self.zs:
            ths = [t for t in TH if (t < 0) == (side < 0) and inside(z, t, name)]
            keep.append((min(ths), max(ths)) if ths else None)
        self.keep = keep
        mid = [0.5 * (a + b) for a, b in (k for k in keep if k)]
        self.th_mid = sum(mid) / len(mid)
        self.v_of_z = along_z(self.zs, self.th_mid)
        us = [interp(t, TH, r) for kk, r in zip(keep, self.rows) if kk for t in kk]
        self.u0, self.u1 = min(us), max(us)
        self.v0, self.v1 = 0.0, float(self.v_of_z[-1])
        self.px = (self.u1 - self.u0) * DENS, (self.v1 - self.v0) * DENS
        self.origin = (0, 0)

    def uv(self, zi, th):
        u = interp(th, TH, self.rows[zi])
        x = self.origin[0] + (u - self.u0) * DENS
        y = self.origin[1] + (self.v_of_z[zi] - self.v0) * DENS
        return (x / TEX, 1.0 - y / TEX)

    def mesh(self, k, outward):
        m = Mesh()
        nth = 24
        for zi in range(len(self.zs) - 1):
            a, b = self.keep[zi], self.keep[zi + 1]
            if not a or not b:
                continue
            lo, hi = min(a[0], b[0]), max(a[1], b[1])          # union: the glass overlaps the skin
            if hi <= lo:
                continue
            ths = [lo + (hi - lo) * j / (nth - 1) for j in range(nth)]
            for j in range(nth - 1):
                quad = [(zi, ths[j]), (zi, ths[j + 1]), (zi + 1, ths[j + 1]), (zi + 1, ths[j])]
                pts = [point(self.zs[i], t, k) for i, t in quad]
                n = norm(cross(sub(pts[1], pts[0]), sub(pts[3], pts[0])))
                if dot(n, sub(pts[0], (0.0, -0.95, pts[0][2]))) < 0:
                    n = mul(n, -1)                          # outward
                if not outward:
                    n = mul(n, -1)
                order = quad if dot(cross(sub(pts[1], pts[0]), sub(pts[3], pts[0])), n) > 0 else quad[::-1]
                p2 = [point(self.zs[i], t, k) for i, t in order]
                m.poly(p2, [self.uv(i, t) for i, t in order], n)
        return m

    def texel_points(self):
        """3D points (at the glass) of every texel in this pane's island, with their pixels."""
        x0, y0 = self.origin
        w, h = int(math.ceil(self.px[0])), int(math.ceil(self.px[1]))
        out = []
        for py in range(h):
            v = self.v0 + (py + 0.5) / DENS
            z = interp(v, self.v_of_z, self.zs)
            zi = min(max(bisect.bisect_left(self.zs, z) - 1, 0), len(self.zs) - 1)
            row = self.rows[zi]
            if not self.keep[zi]:
                continue
            for px in range(w):
                u = self.u0 + (px + 0.5) / DENS
                th = interp(u, row, TH)
                if not inside(z, th, self.name):
                    continue
                out.append((int(x0 + px), int(y0 + py), point(z, th, 1.0)))
        return out


def panes():
    ps = [Pane("fwd_L", "fwd", *Z_FWD, -1), Pane("fwd_R", "fwd", *Z_FWD, 1)]
    for pane, (z0, z1) in Z_SIDE.items():
        ps.append(Pane(pane + "_L", "side", z0, z1, -1))
        ps.append(Pane(pane + "_R", "side", z0, z1, 1))
    _pack(ps)
    return ps


def _pack(ps):
    """Forward panes on the top row, side panes below, 40 texels apart."""
    gap, x, y, rowh = 40, 20, 20, 0
    for p in ps:
        w, h = p.px
        if x + w > TEX - 20:
            x, y, rowh = 20, y + rowh + gap, 0
        p.origin = (x, y)
        x += w + gap
        rowh = max(rowh, h)
    assert y + rowh < TEX, "rain glass islands do not fit the texture"


def wiper_value(p3, idx):
    """Fraction of the sweep (0..1) at which wiper idx's blade passes p3, or None."""
    pivot, along, up, _out = C.wiper_frame(idx)
    d = sub(p3, pivot)
    a, b = dot(d, along), dot(d, up)
    r = math.hypot(a, b)
    phi = math.degrees(math.atan2(b, a)) - C.WIPER_PARK_DEG
    if phi < -90:
        phi += 360
    if BLADE_R[0] <= r <= BLADE_R[1] and -1.0 <= phi <= SWEEP + 1.0:
        return min(1.0, max(0.0, phi / SWEEP))
    return None


def build(out_dir):
    ps = panes()
    names = {}
    # textures: a faint tint for the glass, and the wiper gradient
    glass = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    wiper = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    gp, wp = glass.load(), wiper.load()
    swept = [0, 0]
    for p in ps:
        for px, py, p3 in p.texel_points():
            gp[px, py] = (40, 48, 56, 22)
            if p.kind == "fwd":
                idx = 0 if p.side < 0 else 1
                f = wiper_value(p3, idx)
                if f is not None:
                    c = [0, 0, 0, 0]
                    c[idx] = 1 + int(round(254 * f))
                    wp[px, py] = tuple(c)
                    swept[idx] += 1
    glass.save(os.path.join(out_dir, "rain_glass.png"))
    wiper.save(os.path.join(out_dir, "rain_wiper.png"))
    for fname, k, outward, wipers in (("rain_glass.obj", K_OUT, True, True),
                                      ("rain_glass_in.obj", K_IN, False, False)):
        o = Obj("rain_glass.png")
        o.header += ["RAIN_scale 0.6"]
        if wipers:
            o.header += ["WIPER_texture rain_wiper.png"]
            for i in (0, 1):
                o.header.append("WIPER_param hs125/ind/wiper_deg[%d] 0 %g %g" % (i, SWEEP, NOMINAL_WIDTH))
        o.header += ["BLEND_GLASS", "GLOBAL_specular 1.0"]
        for p in ps:
            o.root.add(Node(p.name, p.mesh(k, outward)))
        names[fname] = o.write(os.path.join(out_dir, fname))
    return names, swept
