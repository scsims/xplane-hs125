"""The main cabin and vestibule (PN p6 "Main cabin - general layout"; Pt I Chap 8 paras 1-11).

X-Plane axes in feet: x right, y up, z aft.  The cabin lining is a cylinder 3.0 ft in radius
inside the 3.17 ft skin, cut round the windows (holes.holed_grid) with a reveal out to the skin's
own window holes (exterior.fuselage), so the cabin shows from outside.

Stations (design guide 2i):
  z 11.0       cockpit rear bulkhead (cockpit.py); its aft face here, with the doorway
  z 11.0-14.3  vestibule: entry door to port (S.DOOR_Z), LOX pack and chemical closet to starboard
  z 14.3-27.6  main cabin; floor raised over the wing's centre section
  z 27.6-29.8  the student navigators' console, across the aft end; rear pressure bulkhead
"""
import math
import os

from PIL import Image, ImageDraw

from . import spec as S
from .holes import holed_grid, patch_columns
from .obj8 import Mesh, Node, Obj, add, sub, mul, cross, dot, norm, rot_about

TEX = 4096
R_SKIN = 3.17                   # the exterior skin's radius along the cabin (spec.FUSELAGE)
R_LIN = 3.0                     # the lining: 5 ft 11 in wide inside (DH.125 brochure)
Z_FWD = 11.0                    # cockpit rear bulkhead
Z_VEST = 14.3                   # vestibule / cabin curtain, the floor step
Z_REAR = 29.8                   # rear pressure bulkhead
Y_VEST = -2.45                  # vestibule floor: the entry door's sill
Y_FLOOR = -1.8                  # cabin floor, clear of the wing's centre section (top y -1.9)
DOOR_W = (-0.8, 0.8)            # doorway into the flight deck, x
DOOR_H = (-2.0, 2.2)            # its sill (the cockpit floor) and head, y
WIN_GROW = 0.11                 # the lining's window opening, larger than the skin's

# colours: light grey lining, pale blue curtains, grey equipment (PrimePortal thumbnail 039)
COL = {
    "lining": (206, 206, 200), "lining_dk": (178, 180, 176), "floor": (74, 80, 90),
    "tread": (60, 62, 66), "trim": (120, 124, 128), "curtain": (150, 176, 204),
    "equip": (112, 118, 122), "equip_dk": (70, 74, 78), "black": (24, 24, 26),
    "seat": (62, 74, 104), "seat_dk": (44, 52, 74), "metal": (168, 170, 172),
    "console": (138, 142, 140), "panel": (36, 38, 40), "table": (196, 194, 184),
    "seal": (40, 42, 44), "glass": (60, 72, 78), "white": (236, 236, 232), "red": (200, 36, 30),
    "lamp": (236, 232, 218), "lamp_lens": (214, 214, 206),
}
ALPHA = {"glass": 70}
CELL = 32


def sw(name):
    """UV of a colour swatch: one 32-px cell each along the atlas's top rows."""
    k = list(COL).index(name)
    x, y = (k % 48) * CELL + CELL // 2, (k // 48) * CELL + CELL // 2
    return (x / TEX, 1 - y / TEX)


# the lit texture: lamp lenses glow; on the console, its markings (whatever is painted light)
LIT_COL = {"lamp": (255, 244, 222), "lamp_lens": (255, 238, 205)}
CON_GLOW = (255, 226, 178)          # the console's panel lighting: warm white


def paint(path):
    """cabin.png (colour, the glass swatch's alpha), cabin_LIT.png and cabin_NML.png."""
    P = CabinPainter()
    for k, (name, c) in enumerate(COL.items()):
        x, y = (k % 48) * CELL, (k // 48) * CELL
        P.d.raw.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=c + (ALPHA.get(name, 255),))
        P.gloss.paste(GLOSS.get(name, 50), (x, y, x + CELL, y + CELL))
        if name in LIT_COL:
            P.dl.raw.rectangle([x, y, x + CELL - 1, y + CELL - 1], fill=LIT_COL[name])
    paint_console(P)
    P.im.save(path)
    P.lit.save(path.replace(".png", "_LIT.png"))
    normal_map(P, path.replace(".png", "_NML.png"))


GLOSS = {"glass": 250, "metal": 150, "lamp": 120, "lamp_lens": 160, "seat": 40, "seat_dk": 40, "curtain": 25,
         "floor": 20, "tread": 30, "white": 90, "panel": 70, "black": 70, "table": 90}


# ------------------------------------------------------------------ shell
def lining_section(z):
    """(yc, half height, half width) of the lining at z: the 3.0 ft circle, following the
    fuselage's taper aft of z 27."""
    from .exterior import spline
    if z <= 27.0:
        return 0.0, R_LIN, R_LIN
    rows = spline(S.FUSELAGE, 400)
    for r0, r1 in zip(rows, rows[1:]):
        if r0[0] <= z <= r1[0]:
            f = (z - r0[0]) / (r1[0] - r0[0])
            yt, yb, hw = [a + f * (b - a) for a, b in zip(r0[1:], r1[1:])]
            return (yt + yb) / 2, (yt - yb) / 2 - (R_SKIN - R_LIN), hw - (R_SKIN - R_LIN)
    return 0.0, R_LIN, R_LIN


def lin_pos(z, th):
    yc, hh, hw = lining_section(z)
    return (hw * math.sin(th), yc + hh * math.cos(th), z)


def half_width(z, y):
    yc, hh, hw = lining_section(z)
    c = max(-1.0, min(1.0, (y - yc) / hh))
    return hw * math.sqrt(1 - c * c)


def window_th(y, side, r=R_SKIN):
    return side * math.acos(max(-1.0, min(1.0, y / r)))


def window_outline(zc, side, grow):
    """outline(phi) -> (z, th) of a cabin window, on the skin's circle (radial projection)."""
    def f(phi):
        dz, dy = S.cabin_window(phi, grow)
        return zc + dz, window_th(S.CABIN_WINDOW_Y - side * dy, side)
    return f


def windows():
    """(zc, side) of every cabin window, the emergency hatch's included."""
    return S.cabin_windows()


DOOR_ZC = (S.DOOR_Z[0] + S.DOOR_Z[1]) / 2
DOOR_YC = (S.DOOR_Y[0] + S.DOOR_Y[1]) / 2
DOOR_HANDLE = (-2.98, -0.25, S.DOOR_Z[1] - 0.45)      # the door's inside handle (exterior.entry_door)


def door_outline(grow):
    """outline(phi) -> (z, th) of the entry door's opening (port), radially projected."""
    def f(phi):
        dz, dy = S.door_outline(phi, grow)
        return DOOR_ZC + dz, window_th(DOOR_YC + dy, -1)
    return f


def lining(root):
    m = Mesh()
    th_f = math.acos(-2.85 / R_LIN)          # down past the floors (hidden below them)
    n = int(math.ceil(2 * th_f / math.radians(1.5)))
    ths = [-th_f + 2 * th_f * k / n for k in range(n + 1)]
    zs = [Z_FWD + k * 0.5 for k in range(int((27.0 - Z_FWD) / 0.5) + 1)]
    zs += [27.0 + k * 0.2 for k in range(1, int((Z_REAR - 27.0) / 0.2) + 1)] + [Z_REAR]
    holes = []
    for zc, s in windows():
        g = WIN_GROW + 0.12
        ta = window_th(S.CABIN_WINDOW_Y + S.CABIN_WINDOW_B + g, s)
        tb = window_th(S.CABIN_WINDOW_Y - S.CABIN_WINDOW_B - g, s)
        i0, i1 = patch_columns(ths, min(ta, tb), max(ta, tb))
        holes.append(dict(za=zc - S.CABIN_WINDOW_A - g, zb=zc + S.CABIN_WINDOW_A + g, i0=i0, i1=i1,
                          zc=zc, thc=window_th(S.CABIN_WINDOW_Y, s),
                          outline=window_outline(zc, s, WIN_GROW)))
    # the entry door's opening
    g = 0.04
    ta, tb = window_th(S.DOOR_Y[1] + g + 0.12, -1), window_th(S.DOOR_Y[0] - g - 0.12, -1)
    i0, i1 = patch_columns(ths, min(ta, tb), max(ta, tb))
    hz = (S.DOOR_Z[1] - S.DOOR_Z[0]) / 2 + g + 0.05      # (forward edge just aft of the bulkhead)
    holes.append(dict(za=DOOR_ZC - hz, zb=DOOR_ZC + hz, i0=i0, i1=i1, zc=DOOR_ZC, thc=window_th(DOOR_YC, -1),
                      outline=door_outline(g)))
    uv = lambda p: sw("lining")
    inward = lambda p: (-p[0], -(p[1] - lining_section(p[2])[0]), 0.0)
    holed_grid(m, sorted(set(zs)), ths, lin_pos, uv, inward, holes)
    # the door's reveal, skin to lining
    ring_o, ring_i = [], []
    sk, li = door_outline(0.0), door_outline(g)
    for k in range(96):
        z, th = sk(2 * math.pi * k / 96)
        ring_o.append((R_SKIN * math.sin(th) * 0.995, R_SKIN * math.cos(th) * 0.995, z))
        ring_i.append(lin_pos(*li(2 * math.pi * k / 96)))
    m.grid([ring_o, ring_i], lambda i, j, p: sw("trim"),
           out_hint=lambda c: (0.0, DOOR_YC - c[1], DOOR_ZC - c[2]), closed_j=True)
    # window reveals: from the skin's opening in to the lining's
    for zc, s in windows():
        sk, li = window_outline(zc, s, 0.0), window_outline(zc, s, WIN_GROW)
        ring_o, ring_i = [], []
        for k in range(64):
            phi = 2 * math.pi * k / 64
            z, th = sk(phi)
            ring_o.append((R_SKIN * math.sin(th) * 0.995, R_SKIN * math.cos(th) * 0.995, z))
            ring_i.append(lin_pos(*li(phi)))
        m.grid([ring_o, ring_i], lambda i, j, p: sw("lining_dk"),
               out_hint=lambda c: (0.0, S.CABIN_WINDOW_Y - c[1], zc - c[2]), closed_j=True)
    root.add(Node("lining", m))


def section_poly(z, y0, y1=None, n=48):
    """The lining's section at z between heights y0 and y1 (top if None), anticlockwise seen from
    aft (+z)."""
    yc, hh, hw = lining_section(z)
    t0 = math.acos(max(-1.0, min(1.0, (y0 - yc) / hh)))
    t1 = 0.0 if y1 is None else math.acos(max(-1.0, min(1.0, (y1 - yc) / hh)))
    pts = [(hw * math.sin(t0 - (t0 - t1) * k / n), yc + hh * math.cos(t0 - (t0 - t1) * k / n), z) for k in range(n + 1)]
    pts += [(-x, y, z) for x, y, z in reversed(pts)]
    return pts


def section_cells(m, z, y0, step, uvf, normal, skip=None, inset=0.01):
    """The lining's section at z above height y0 as a grid of square cells, clipped to the
    lining (Sutherland-Hodgman against its ellipse): flat faces across the cabin."""
    yc, hh, hw = lining_section(z)
    a, b = hw - inset, hh - inset
    f = lambda p: 1.0 - (p[0] / a) ** 2 - ((p[1] - yc) / b) ** 2
    ys = [y0 + step * k for k in range(int((yc + hh - y0) / step) + 2)]
    xs = [-hw - step + step * k for k in range(int(2 * (hw + step) / step) + 2)]
    for ya, yb in zip(ys, ys[1:]):
        for xa, xb in zip(xs, xs[1:]):
            if skip and skip((xa + xb) / 2, (ya + yb) / 2):
                continue
            sq = [(xa, ya), (xb, ya), (xb, yb), (xa, yb)]
            vals = [f(p) for p in sq]
            if all(v < 0 for v in vals):
                continue
            poly = []
            for (pa, va), (pb, vb) in zip(zip(sq, vals), zip(sq[1:] + sq[:1], vals[1:] + vals[:1])):
                if va >= 0:
                    poly.append(pa)
                if (va >= 0) != (vb >= 0):
                    t = va / (va - vb)
                    poly.append((pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1])))
            if len(poly) < 3:
                continue
            pts = [(x, y, z) for x, y in poly]
            if normal[2] < 0:
                pts = pts[::-1]
            m.poly(pts, [uvf(p) for p in pts], normal)


def fan(m, pts, uv, normal):
    """A flat polygon, convex or star-shaped about its centroid, facing `normal`."""
    c = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
    ci = m.vert(c, normal, uv)
    ids = [m.vert(p, normal, uv) for p in pts]
    for a, b, pa, pb in zip(ids, ids[1:] + ids[:1], pts, pts[1:] + pts[:1]):
        if dot(cross(sub(pa, c), sub(pb, c)), normal) >= 0:
            m.tri(ci, a, b)
        else:
            m.tri(ci, b, a)


def floors(root):
    m = Mesh()
    f = sw("floor")
    # vestibule floor, at the door's sill
    w = half_width(Z_FWD, Y_VEST)
    m.poly([(-w, Y_VEST, Z_FWD), (-w, Y_VEST, Z_VEST), (w, Y_VEST, Z_VEST), (w, Y_VEST, Z_FWD)], [f] * 4, (0, 1, 0))
    # the step up into the cabin, over the wing's centre section
    riser = section_poly(Z_VEST, Y_VEST, Y_FLOOR, 12)
    fan(m, riser, sw("tread"), (0, 0, -1))
    # cabin floor, narrowing with the lining aft
    zs = [Z_VEST + k * 0.5 for k in range(int((Z_REAR - Z_VEST) / 0.5) + 1)] + [Z_REAR]
    for z0, z1 in zip(zs, zs[1:]):
        w0, w1 = half_width(z0, Y_FLOOR), half_width(z1, Y_FLOOR)
        m.poly([(-w0, Y_FLOOR, z0), (-w1, Y_FLOOR, z1), (w1, Y_FLOOR, z1), (w0, Y_FLOOR, z0)], [f] * 4, (0, 1, 0))
    # aisle runner, 17 in wide (DH.125 brochure)
    a = 17 / 24
    m.poly([(-a, Y_FLOOR + 0.005, Z_VEST), (-a, Y_FLOOR + 0.005, 27.6), (a, Y_FLOOR + 0.005, 27.6),
            (a, Y_FLOOR + 0.005, Z_VEST)], [sw("tread")] * 4, (0, 1, 0))
    root.add(Node("floors", m))


def bulkheads(root):
    m = Mesh()
    # the cockpit bulkhead's aft face, with the doorway into the flight deck (the cockpit's own
    # bulkhead faces forward only, so the flight deck shows through)
    z = Z_FWD + 0.02
    section_cells(m, z, Y_VEST, 0.1, lambda p: sw("lining"), (0, 0, 1),
                  skip=lambda x, y: DOOR_W[0] < x < DOOR_W[1] and DOOR_H[0] < y < DOOR_H[1])
    # the doorway's trim
    t = sw("trim")
    x0, x1 = DOOR_W
    y0, y1 = DOOR_H
    for a, b in (((x0, y0), (x0, y1)), ((x1, y1), (x1, y0)), ((x0, y1), (x1, y1))):
        p0, p1 = (a[0], a[1], z), (b[0], b[1], z)
        q0, q1 = (a[0], a[1], z - 0.04), (b[0], b[1], z - 0.04)     # (forward of it, the cockpit's partitions)
        m.poly([p0, p1, q1, q0], [t] * 4)
        m.poly([q0, q1, p1, p0], [t] * 4)          # seen from the flight deck too
    # rear pressure bulkhead, behind the console
    fan(m, section_poly(Z_REAR, Y_FLOOR), sw("lining_dk"), (0, 0, -1))
    root.add(Node("bulkheads", m))


# ------------------------------------------------------------------ helpers
def rbox(m, c, half, uv, e=0.25, nu=16, nv=10):
    """A rounded box (superellipsoid): centre c, half sizes (x, y, z), squareness e (0 a box,
    1 an ellipsoid), solid colour."""
    def f(w, k):
        return math.copysign(abs(w) ** k, w)
    rows = []
    for i in range(nv + 1):
        v = -math.pi / 2 + math.pi * i / nv
        v = max(-math.pi / 2 + 1e-4, min(math.pi / 2 - 1e-4, v))
        row = []
        for j in range(nu):
            u = -math.pi + 2 * math.pi * j / nu + math.pi / nu
            row.append((c[0] + half[0] * f(math.cos(v), e) * f(math.cos(u), e),
                        c[1] + half[1] * f(math.sin(v), e),
                        c[2] + half[2] * f(math.cos(v), e) * f(math.sin(u), e)))
        rows.append(row)
    m.grid(rows, lambda i, j, p: uv, out_hint=lambda q: sub(q, c), closed_j=True)
    # close the poles
    for row, n in ((rows[0], (0, -1, 0)), (rows[-1], (0, 1, 0))):
        fan(m, row, uv, n)
    return m


def placed(src, origin, yaw=0.0, pitch=0.0, pivot=(0.0, 0.0, 0.0)):
    """A copy of mesh `src` pitched about x (through `pivot`), then turned `yaw` degrees about y
    (positive turns +z towards +x) and moved to `origin`."""
    out = Mesh()
    ax_x, ax_y = (1.0, 0.0, 0.0), (0.0, 1.0, 0.0)
    for p, n, uv in src.v:
        q = sub(p, pivot)
        if pitch:
            q, n = rot_about(q, ax_x, pitch), rot_about(n, ax_x, pitch)
        q = add(q, pivot)
        if yaw:
            q, n = rot_about(q, ax_y, yaw), rot_about(n, ax_y, yaw)
        out.v.append((add(q, origin), n, uv))
    out.t = list(src.t)
    return out


def merge(m, other):
    base = len(m.v)
    m.v.extend(other.v)
    m.t.extend((a + base, b + base, c + base) for a, b, c in other.t)


def cab_box(m, x0, x1, y0, y1, z0, z1, uv):
    m.box((min(x0, x1), min(y0, y1), min(z0, z1)), (max(x0, x1), max(y0, y1), max(z0, z1)), uv)


def wall_cabinet(m, x_in, y0, y1, z0, z1, uv, front=True, ends=True, top=True):
    """A cabinet against the cabin wall: its inboard face the plane x = x_in, its outboard side
    the lining itself (so no corner reaches the skin), between heights y0 and y1."""
    s = 1 if x_in > 0 else -1
    n = 12
    def prof(z):
        """The section: up the front face, then back down along the lining (anticlockwise seen
        from aft for the starboard side)."""
        pts = [(x_in, y0), (x_in, y1)]
        for k in range(n + 1):
            y = y1 - (y1 - y0) * k / n
            pts.append((s * (half_width(z, y) - 0.005), y))
        return [(x, y, z) for x, y in pts]
    if front:
        m.poly([(x_in, y0, z0), (x_in, y0, z1), (x_in, y1, z1), (x_in, y1, z0)][::(1 if s > 0 else -1)], [uv] * 4,
               (-s, 0, 0))
    for y, ny in ((y1, 1), (y0, -1)):
        if (ny > 0 and not top):
            continue
        xa, xb = s * (half_width(z0, y) - 0.005), s * (half_width(z1, y) - 0.005)
        q = [(x_in, y, z0), (xa, y, z0), (xb, y, z1), (x_in, y, z1)]
        fan(m, q, uv, (0, ny, 0))
    if ends:
        fan(m, prof(z0), uv, (0, 0, -1))
        fan(m, prof(z1), uv, (0, 0, 1))


# ------------------------------------------------------------------ furniture
def seat_mesh(fabric="seat"):
    """A cabin seat at the origin, its occupant facing +z, its feet on y = 0 (PN Pt I Chap 8
    para 3(b): rearward-facing, adjustable fore and aft, lap straps; arms each side)."""
    m = Mesh()
    f, fd, mt, bk = sw(fabric), sw(fabric + "_dk"), sw("metal"), sw("black")
    # base: rails, a pedestal and a pan
    for x in (-0.55, 0.55):
        cab_box(m, x - 0.04, x + 0.04, 0.0, 0.06, -0.7, 0.7, mt)
    m.cylinder((0, 0.06, 0.0), (0, 0.95, 0.0), 0.16, 0.13, mt, segs=14)
    cab_box(m, -0.7, 0.7, 0.95, 1.05, -0.6, 0.65, bk)
    rbox(m, (0.0, 1.22, 0.08), (0.84, 0.17, 0.78), f, e=0.3)                    # cushion
    back = Mesh()
    rbox(back, (0.0, 2.45, -0.6), (0.82, 1.05, 0.2), f, e=0.3)                   # back
    rbox(back, (0.0, 3.72, -0.66), (0.5, 0.24, 0.17), fd, e=0.35)               # headrest
    rbox(back, (0.0, 2.45, -0.83), (0.78, 1.0, 0.05), fd, e=0.2)                 # its shell
    merge(m, placed(back, (0, 0, 0), pitch=-10, pivot=(0.0, 1.2, -0.6)))
    for x in (-0.94, 0.94):                                                       # arms
        rbox(m, (x, 1.95, -0.05), (0.1, 0.08, 0.62), fd, e=0.4)
        cab_box(m, x - 0.03, x + 0.03, 1.05, 1.9, 0.35, 0.45, mt)
    # lap strap buckles on the cushion
    for x in (-0.3, 0.3):
        cab_box(m, x - 0.09, x + 0.09, 1.38, 1.41, 0.05, 0.2, mt)
    return m


def seats(root):
    """Four rearward-facing seats, three to port and one to starboard (PN Pt I Chap 8 para
    3(b)(i)): the supernumerary's, the instructor's and the two students' at the console; and
    the sextant stool in the walkway (para 3(b)(ii))."""
    m = Mesh()
    s = seat_mesh()
    for name, x, z in (("supernumerary", -1.45, 16.7), ("instructor", -1.45, 21.2),
                       ("student1", -1.3, 26.05), ("student2", 1.3, 26.05)):
        merge(m, placed(s, (x, Y_FLOOR, z)))
    # the sextant stool: a swivel seat on a strut, five heights
    mt, f = sw("metal"), sw("seat")
    z = SEXTANT_Z + 0.55
    m.cylinder((0, Y_FLOOR, z), (0, Y_FLOOR + 0.03, z), 0.5, 0.5, mt, segs=20)
    m.cylinder((0, Y_FLOOR + 0.03, z), (0, Y_FLOOR + 1.55, z), 0.09, 0.08, mt, segs=12)
    rbox(m, (0, Y_FLOOR + 1.65, z), (0.55, 0.1, 0.55), f, e=0.9, nu=20)
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        m.cylinder((0, Y_FLOOR + 0.03, z), (0.45 * math.cos(a), Y_FLOOR + 0.03, z + 0.45 * math.sin(a)), 0.03, 0.03, mt, segs=6)
    root.add(Node("seats", m))
    # the folding ladder, stowed in clips on the back of the supernumerary's seat while the door
    # is shut (PN Pt I Chap 8 para 2)
    lad = Mesh()
    x, z = -1.45, 16.7 - 0.95
    for dx in (-0.5, 0.5):
        lad.cylinder((x + dx, Y_FLOOR + 0.9, z), (x + dx, Y_FLOOR + 3.4, z - 0.4), 0.04, 0.04, sw("metal"), segs=8)
    for k in range(5):
        f = (k + 0.5) / 5
        lad.box((x - 0.5, Y_FLOOR + 0.9 + 2.5 * f - 0.02, z - 0.4 * f - 0.1), (x + 0.5, Y_FLOOR + 0.9 + 2.5 * f + 0.02, z - 0.4 * f + 0.05),
                sw("metal"))
    n = root.add(Node("ladder_stowed", lad))
    n.hide(0.999, 1.0, "hs125/door/ratio")


SEXTANT_Z = S.SEXTANT_Z


def vestibule(root):
    """LOX pack and chemical closet to starboard, opposite the door; the curtained wardrobe to
    port, aft of the door (PN Pt I Chap 8 para 5; p6)."""
    m = Mesh()
    eq, ed, li, cu = sw("equip"), sw("equip_dk"), sw("lining"), sw("curtain")
    # LOX pack: a cabinet against the cockpit bulkhead, its converter's dome on top
    x0 = 0.95
    w = half_width(11.6, 0.0) - 0.05
    wall_cabinet(m, x0, Y_VEST, -0.45, Z_FWD + 0.03, 12.25, eq)
    rbox(m, ((x0 + w) / 2 - 0.1, -0.3, 11.65), (0.42, 0.2, 0.42), ed, e=0.9)
    cab_box(m, x0 - 0.01, x0, -1.6, -0.6, 11.3, 12.0, ed)                        # access panel
    # the OXYGEN COCKPIT valve's label plate (the tap itself: oxy_valve)
    cab_box(m, x0 - 0.012, x0 - 0.002, OXY_VALVE[1] - 0.1, OXY_VALVE[1] + 0.1, OXY_VALVE[2] - 0.12, OXY_VALVE[2] + 0.12,
            sw("panel"))
    # the emergency hatch's inner face round its window, and its PULL release handle
    hz0, hz1 = S.HATCH_Z
    hy0, hy1 = S.HATCH_Y
    for zz in (hz0, hz1):
        th0, th1 = window_th(hy0, 1, R_LIN), window_th(hy1 - 0.3, 1, R_LIN)
        p0 = lin_pos(zz, th0)
        p1 = lin_pos(zz, th1)
        m.poly([add(p0, (-0.03, 0, 0)), add(p1, (-0.03, 0, 0)), add(p1, (-0.03, 0, 0.04 if zz == hz0 else -0.04)),
                add(p0, (-0.03, 0, 0.04 if zz == hz0 else -0.04))], [sw("trim")] * 4)
    hp = lin_pos((hz0 + hz1) / 2, window_th(hy0 + 0.12, 1, R_LIN))
    m.cylinder(add(hp, (-0.02, 0, -0.35)), add(hp, (-0.02, 0, 0.35)), 0.03, 0.03, sw("trim"), segs=6)
    rbox(m, add(hp, (-0.09, 0, 0)), (0.05, 0.05, 0.2), sw("red"), e=0.4)
    for dz in (-0.3, 0.3):
        m.cylinder(add(hp, (-0.02, 0, dz)), add(hp, (-0.09, 0, dz)), 0.015, 0.015, sw("metal"), segs=6)
    # chemical closet: a box with a hinged lid, opposite the door
    wall_cabinet(m, x0, Y_VEST, Y_VEST + 1.45, 12.3, 14.2, li)
    rbox(m, ((x0 + w) / 2 - 0.05, Y_VEST + 1.5, 13.25), (0.6, 0.06, 0.75), sw("white"), e=0.5)
    # wardrobe: floor to ceiling, port, aft of the door, a curtain across its front
    z0, z1 = S.DOOR_Z[1] + 0.05, 15.5
    xw = -0.85
    wall_cabinet(m, xw, Y_VEST, 2.55, z0, z0 + 0.04, li, front=False)
    wall_cabinet(m, xw, Y_VEST, 2.55, z1 - 0.04, z1, li, front=False)
    wall_cabinet(m, xw, 2.5, 2.6, z0, z1, li, ends=False)
    pleats(m, (xw, Y_FLOOR + 0.05, z0 + 0.05), (xw, 2.45, z1 - 0.05), 9, cu)
    # the rails of the sliding curtains screening the flight deck and the main cabin (para 5;
    # the curtains themselves: curtains())
    cab_box(m, DOOR_W[0] - 0.45, DOOR_W[1] + 0.05, DOOR_H[1] - 0.02, DOOR_H[1] + 0.02, Z_FWD + 0.05, Z_FWD + 0.09, sw("metal"))
    zc = Z_VEST + 0.02
    cab_box(m, -0.9, 0.9, 2.47, 2.51, zc - 0.02, zc + 0.02, sw("metal"))
    root.add(Node("vestibule", m))
    oxy_valve(root)


def oxy_valve(root):
    """The OXYGEN COCKPIT valve: a stem out of the LOX cabinet's face and a tee handle, turned a
    quarter turn from OFF (across) to ON (in line with the pipe, upright)."""
    x, y, z = OXY_VALVE
    m = Mesh()
    m.cylinder((0, 0, 0), (-0.06, 0, 0), 0.015, 0.015, sw("metal"), segs=8)
    m.box((-0.075, -0.012, -0.07), (-0.06, 0.012, 0.07), sw("black"))
    n = Node("oxy_cockpit_valve", m)
    n.at((x - 0.012, y, z)).rot((1.0, 0.0, 0.0), 0, 90, 0, 1, OXY_VALVE_DREF)
    root.add(n)


# ------------------------------------------------------------------ curtains
CURTAIN_DREF = "hs125/cab/curtain[%d]"          # 0 drawn (closed), 1 open (src/lua/Dominie_cabin)
CURTAIN_SET = "hs125/cab/curtain_set[%d]"       # what a click asks for; the script slides it there
FOLD = 0.2                                      # ft of rail each fold covers when drawn
GATHER = 0.035                                  # ft between folds bunched open


def curtain_table():
    """Every sliding curtain: (index, name, rail start, rail direction, length, profile, the
    side its folds bulge to, how far beyond the rail's start the bunch slides when open).  The rail runs from `start` along the unit `direction`; profile(u) gives the curtain's
    section at rail distance u as points (bottom to top) on the flat side facing `face`; the
    folds bunch at the rail's start when open.  0: flight deck's doorway (drawn by default);
    1: the main cabin's; 2...: each cabin window (and the hatch's)."""
    t = []
    y0, y1 = DOOR_H[0] + 0.04, DOOR_H[1] - 0.04
    z = Z_FWD + 0.13
    t.append((0, "flight_deck", (DOOR_W[0] - 0.4, 0.0, z), (1.0, 0.0, 0.0), DOOR_W[1] - DOOR_W[0] + 0.45,
              lambda u: [(0.0, y0, 0.0), (0.0, y1, 0.0)], (0.0, 0.0, 1.0), 0.0))
    z = Z_VEST + 0.06
    t.append((1, "cabin", (0.85, 0.0, z), (-1.0, 0.0, 0.0), 1.7,
              lambda u: [(0.0, Y_FLOOR + 0.04, 0.0), (0.0, 2.45, 0.0)], (0.0, 0.0, -1.0), 0.0))
    for k, (zc, sd) in enumerate(windows()):
        L = 2 * (S.CABIN_WINDOW_A + WIN_GROW) + 0.2
        ys = [0.2 + 0.2 * i for i in range(9)]        # y 0.2 to 1.8, following the wall
        def prof(u, sd=sd, ys=ys, zc=zc):
            return [(sd * (half_width(zc, y) - 0.07), y, 0.0) for y in ys]
        # open, it bunches just forward of its window (clear of the next window's curtain)
        t.append((2 + k, "window%d" % k, (0.0, 0.0, zc - L / 2), (0.0, 0.0, 1.0), L, prof, (-sd, 0.0, 0.0), 0.36))
    return t


def curtains(root):
    """Sliding curtains of pale blue cloth: folds that slide along their rail and bunch at one
    end (OBJ8 can't stretch a mesh, so each fold is its own node, translated)."""
    cu = sw("curtain")
    for idx, name, start, d, L, prof, face, beyond in curtain_table():
        n = max(2, int(round(L / FOLD)))
        w = L / n
        rail_end = add(start, mul(d, L))
        for k in range(n):
            m = Mesh()
            u0, u1 = k * w, (k + 1) * w
            depth = 0.045 + 0.01 * (k % 2)
            cols = []
            for u, dep in ((u0, 0.0), ((u0 + u1) / 2, depth), (u1, 0.0)):
                base = add(start, mul(d, u))
                cols.append([add(add(base, p), mul(face, dep)) for p in prof(u)])
            # rows along the height: grid[i][j], i along the rail (3), j up the curtain
            m.grid(cols, lambda i, j, p: cu, out_hint=lambda q: face)
            m.grid(cols, lambda i, j, p: cu, out_hint=lambda q: mul(face, -1))
            nd = Node("curtain_%s_%d" % (name, k), m)
            # open: this fold slides back along the rail to its place in the bunch
            shift = mul(d, -(u0 - k * GATHER) - beyond)
            nd.trans((0.0, 0.0, 0.0), add(shift, mul(face, -0.012 * (k % 3))), 0, 1, CURTAIN_DREF % idx)
            root.add(nd)
        if name.startswith("window"):           # the window's rail, under the air duct
            r = Mesh()
            p = prof(0.0)[-1]
            a = add(add(start, p), mul(face, -0.0))
            r.cylinder(add(add(a, mul(d, -beyond - 0.1)), (0, 0.03, 0)), add(add(a, mul(d, L)), (0, 0.03, 0)), 0.018, 0.018,
                       sw("metal"), segs=6)
            root.add(Node("curtain_rail_%s" % name, r))


def pleats(m, p0, p1, n, uv, depth=0.06):
    """A drawn curtain between p0 (bottom, one end) and p1 (top, other end): n folds."""
    a, b = (p0[0], p0[2]), (p1[0], p1[2])
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    tx, tz = (b[0] - a[0]) / L, (b[1] - a[1]) / L
    nx, nz = -tz, tx
    cols = []
    for k in range(2 * n + 1):
        f = k / (2 * n)
        d = depth * (1 if k % 2 else -1)
        x, z = a[0] + f * (b[0] - a[0]) + nx * d, a[1] + f * (b[1] - a[1]) + nz * d
        cols.append([(x, p0[1], z), (x, p1[1], z)])
    rows = [[c[0] for c in cols], [c[1] for c in cols]]
    m.grid(rows, lambda i, j, p: uv, out_hint=lambda q: (nx, 0.0, nz))
    m.grid(rows, lambda i, j, p: uv, out_hint=lambda q: (-nx, 0.0, -nz))


def radio_rack(root):
    """The main radio rack, starboard, at the forward end of the cabin (p6): floor to ceiling,
    its boxes facing the aisle, a ducted fan cooling it (PN Introduction para 8)."""
    m = Mesh()
    eq, ed, mt, bk = sw("equip"), sw("equip_dk"), sw("metal"), sw("black")
    z0, z1 = Z_VEST + 0.05, 15.55
    x0 = 0.8
    xw = half_width(15.0, 0.0)
    wall_cabinet(m, x0, Y_FLOOR, 2.55, z0, z0 + 0.05, eq)
    wall_cabinet(m, x0, Y_FLOOR, 2.55, z1 - 0.05, z1, eq)
    wall_cabinet(m, x0 + 0.1, Y_FLOOR, 2.55, z0, z1, ed, ends=False)
    # shelves of black boxes with handles and connectors
    ys = [Y_FLOOR + 0.25, -1.0, -0.15, 0.6, 1.35, 2.05]
    for k, (y0, y1) in enumerate(zip(ys, ys[1:])):
        cab_box(m, x0, x0 + 0.1, y0 - 0.03, y0, z0, z1, mt)
        nb = 1 + k % 3
        for i in range(nb):
            za, zb = z0 + 0.08 + i * (z1 - z0 - 0.1) / nb, z0 + 0.02 + (i + 1) * (z1 - z0 - 0.1) / nb
            cab_box(m, x0 + 0.02, x0 + 0.1, y0 + 0.02, y1 - 0.06, za, zb, bk if (k + i) % 2 else eq)
            for zz in (za + 0.08, zb - 0.08):
                cab_box(m, x0 - 0.04, x0 + 0.02, (y0 + y1) / 2 - 0.12, (y0 + y1) / 2 + 0.12, zz - 0.015, zz + 0.015, mt)
    root.add(Node("radio_rack", m))


def sextant(root):
    """The periscopic sextant in the cabin roof over the walkway (p6), with its stowage box to
    starboard (Fig. on p6: SEXTANT STOWAGE)."""
    m = Mesh()
    mt, bk, eq = sw("metal"), sw("black"), sw("equip")
    z = SEXTANT_Z
    m.cylinder((0, R_LIN - 0.02, z), (0, R_LIN - 0.12, z), 0.42, 0.42, eq, segs=24)     # roof mount
    m.cylinder((0, R_LIN - 0.12, z), (0, 1.75, z), 0.11, 0.11, bk, segs=16)              # periscope
    rbox(m, (0, 1.6, z + 0.1), (0.2, 0.22, 0.2), bk, e=0.4)                            # body
    m.cylinder((0, 1.55, z + 0.25), (0, 1.55, z + 0.42), 0.05, 0.06, bk, segs=12)       # eyepiece
    for x in (-0.24, 0.24):
        m.cylinder((x, 1.6, z + 0.1), (x * 1.6, 1.6, z + 0.1), 0.03, 0.03, mt, segs=8)  # handles
    # stowage box on the floor, starboard
    xw = half_width(21.2, Y_FLOOR + 0.6)
    wall_cabinet(m, 1.35, Y_FLOOR, Y_FLOOR + 1.1, 20.6, 21.9, eq)
    root.add(Node("sextant", m))


def wall_trim(root):
    """Air outlets above the cabin windows (PN Pt I Chap 10 para 3), a light grey duct along each
    side; a dado rail under the windows."""
    m = Mesh()
    for s in (-1, 1):
        for y, r, col in ((1.95, 0.12, "lining_dk"), (0.05, 0.05, "trim")):
            x = s * (half_width(20.0, y) - r * 0.7)
            pts = [(x, y, z) for z in (Z_VEST + 1.3, 27.4)]
            m.cylinder(pts[0], pts[1], r, r, sw(col), segs=12)
    root.add(Node("trim", m))


# ------------------------------------------------------------------ the students' console
# Fig. J (PN Part V, PDF p173), laid out in the figure's own pixels (900 x 675 page render): the
# console face runs from x 42 to 860 across the cabin and up from the table (y 578) to the beam
# under the stowage pockets (y 240); above that, the pockets and chart stowage under the roof.
# Keys as Fig. J: 1 station boxes, 2 compass remote correction unit, 3 ADF controllers, 4 ADF
# bearing indicators, 5 AFT SERVICE LIGHT, 6 ground position indicators Mk 4A, 7-9 CENTRE TABLE
# LAMP / CABIN LIGHTS / PANEL LIGHTS, 10 time-elapsed clock, 11 Doppler DISTANCE GONE, 12 oxygen
# flow magnetic indicators, 13 VOR, 14 cabin altitude, 15 FRESH AIR EMERGENCY VALVE, 16 chart
# stowage, 17 Decometers and lane ident, 18 altimeter, 19 Machmeter, 20 compass master
# indicator, 21 ASI, 22 OAT, 23 TRAINING NET / IC switches, 24 TABLE LAMP dimmers, 25 pencil,
# 27 computer and 30 protractor stowages, 26 MAG-TRUE indicator, 28 compass latitude
# controller, 29 Decca controller, 31 Doppler drift and ground speed, 32 search radar,
# 33 DOPPLER controller.
FIGJ_X = (42.0, 860.0)
FIGJ_TABLE, FIGJ_BEAM = 578.0, 240.0
Y_TABLE = 0.35                  # the plotting table's top: 2.15 ft above the floor
Z_CONSOLE = 28.4                # the console's face
Z_TABLE = 27.3                  # the table's front edge
FIGJ_S = 198.0                  # Fig. J pixels a foot: its square shoulders (the beam's ends,
                                # x 42 and 860 at y 240) just inside the cabin's section

# (kind, x, y, size...) in Fig. J pixels
FIGJ = [
    # sub-panels: (x0, y0, x1, y1), shade
    ("panel", 265, 248, 488, 456, (126, 130, 128)), ("panel", 545, 255, 762, 452, (126, 130, 128)),
    ("panel", 270, 456, 500, 578, (132, 136, 134)), ("panel", 500, 456, 762, 578, (132, 136, 134)),
    ("panel", 490, 255, 545, 452, (30, 31, 33)),
    # instruments: dial (x, y, r, kind)
    ("dial", 210, 330, 38, "adf"), ("dial", 812, 378, 38, "adf"),
    ("dial", 340, 283, 15, "clock"), ("dial", 462, 285, 15, "alt"), ("dial", 460, 325, 22, "vor"),
    ("dial", 470, 385, 22, "speed"), ("dial", 517, 292, 18, "deca"), ("dial", 517, 335, 18, "deca"),
    ("dial", 517, 378, 18, "deca"), ("dial", 517, 421, 18, "deca"),
    ("dial", 560, 300, 22, "alt"), ("dial", 608, 300, 22, "mach"), ("dial", 585, 378, 42, "compass"),
    ("dial", 680, 300, 22, "speed"), ("dial", 722, 300, 14, "oat"),
    # units: box (x0, y0, x1, y1, kind)
    ("box", 150, 368, 248, 430, "adf_ctl"), ("box", 780, 425, 855, 482, "adf_ctl"),
    ("box", 55, 488, 135, 550, "station"), ("box", 775, 495, 855, 557, "station"),
    ("box", 48, 448, 125, 478, "cru"),
    ("box", 268, 340, 378, 448, "gpi"), ("box", 640, 340, 752, 448, "gpi"),
    ("box", 405, 462, 498, 572, "radar"), ("box", 395, 418, 450, 442, "ctl"),
    ("box", 555, 425, 615, 447, "ctl"), ("box", 520, 485, 598, 512, "ctl"), ("box", 636, 460, 660, 484, "ctl"),
    ("tri", 410, 295, 30),
    # switches and knobs: (x, y)
    ("sw", 118, 295), ("sw", 400, 380), ("sw", 165, 500), ("sw", 728, 505),
    # the lighting controls (console_controls: animated, clickable from cockpit.py)
    ("ctl_sw", 300, 318), ("ctl_knob", 345, 318), ("ctl_knob", 293, 290), ("ctl_knob", 200, 500), ("ctl_knob", 690, 505),
    ("handle", 445, 232),
    # stowage rails at the table: (x0, x1, y)
    ("rail", 285, 495, 540), ("rail", 510, 705, 540),
    ("card", 185, 470, 22), ("card", 660, 510, 22),
]

# the console's region of the atlas: Fig. J pixel (fx, fy) -> atlas pixel
CON_ORG, CON_SCALE = (-60.0, 60.0), 4.0      # 792 px/ft on the console, as the flight deck's 760


def con_px(fx, fy):
    return ((fx - CON_ORG[0]) * CON_SCALE, 600 + (fy - CON_ORG[1]) * CON_SCALE)


def figj_scale():
    return FIGJ_S, (FIGJ_X[1] - FIGJ_X[0]) / (2 * FIGJ_S)


def figj_xy(fx, fy):
    """Fig. J pixel -> (x, y) on the console face, ft."""
    s, hw = figj_scale()
    return hw - (fx - FIGJ_X[0]) / s, Y_TABLE + (FIGJ_TABLE - fy) / s      # facing aft: its left is starboard


def figj_uv(x, y):
    s, hw = figj_scale()
    fx, fy = FIGJ_X[0] + (hw - x) * s, FIGJ_TABLE - (y - Y_TABLE) * s
    fx = max(-55.0, min(955.0, fx))         # beyond the figure: its plain grey, stretched
    ax, ay = con_px(fx, fy)
    return ax / TEX, 1 - ay / TEX


# legends and titles: Fig. J's key and the panel's own lettering (as far as the figure shows it)
DIAL_TITLES = {
    (210, 330): ("ADF", "BEARING"), (812, 378): ("ADF", "BEARING"), (340, 283): ("TIME", ""),
    (462, 285): ("CABIN", "ALT"), (460, 325): ("VOR", ""), (470, 385): ("DRIFT", "G/S"),
    (517, 292): ("RED", ""), (517, 335): ("GREEN", ""), (517, 378): ("PURPLE", ""), (517, 421): ("LANE", ""),
    (560, 300): ("ALT", "FEET"), (608, 300): ("MACH", ""), (585, 378): ("COMPASS", ""),
    (680, 300): ("KNOTS", ""), (722, 300): ("OAT", "DEG C"),
}
LEGENDS = [            # (Fig. J x, y, text, size in Fig. J px)
    (118, 282, "AFT SERVICE\nLIGHT", 4.5), (300, 306, "CENTRE\nTABLE LAMP", 3.0), (293, 276, "CABIN LIGHTS", 4.0),
    (352, 306, "PANEL\nLIGHTS", 3.0), (410, 268, "OXYGEN FLOW", 4.5), (400, 368, "DISTANCE GONE", 4.0),
    (422, 410, "DOPPLER", 4.5), (585, 418, "COMPASS LAT", 4.0), (559, 478, "DECCA", 4.5), (648, 454, "MAG  TRUE", 3.8),
    (165, 486, "TRNG NET\nOPNL NET", 3.8), (200, 486, "TABLE\nLAMP", 3.8), (728, 491, "TRNG NET\nOPNL NET", 3.8),
    (690, 491, "TABLE\nLAMP", 3.8), (445, 220, "FRESH AIR\nEMERGENCY", 4.0), (95, 482, "STATION BOX", 4.0),
    (812, 486, "STATION BOX", 4.0), (199, 362, "ADF", 5.0), (817, 419, "ADF", 5.0), (451, 455, "SEARCH RADAR", 4.0),
]


def CabinPainter():
    """The cockpit's painter (cockpit.Painter: legends, discs, lit lines; its spray_paint) on the
    cabin's atlas, so the console has the flight deck's finish."""
    from . import cockpit as C

    class _P(C.Painter):
        def __init__(self):
            self.im = Image.new("RGBA", (TEX, TEX), (128, 128, 128, 255))
            self.lit = Image.new("RGB", (TEX, TEX), (0, 0, 0))
            self.d, self.dl = C.ScaledDraw(self.im), C.ScaledDraw(self.lit)
            self.height = Image.new("L", (TEX, TEX), 100)
            self.f0 = Image.new("L", (TEX, TEX), C.F0_DIELECTRIC)
            self.gloss = Image.new("L", (TEX, TEX), C.PBR["panel"][1])
            self._fonts = {}
    return _P()


def paint_console(P):
    from . import cockpit as C
    K = CON_SCALE
    Pp = con_px
    panel = C.COL["panel"]
    white = C.COL["white"]

    def rect(a, b, col):
        P.d.raw.rectangle([*Pp(*a), *Pp(*b)], fill=col + (255,))

    def polar(c, r, deg):
        return (c[0] + r * math.sin(math.radians(deg)), c[1] - r * math.cos(math.radians(deg)))

    # the whole face, then the beam, the stowage pockets above it and the chart stowage
    rect((-60, 60), (960, 640), panel)
    C.spray_paint(P, [*Pp(-60, 60), *Pp(960, 640)], 41)
    rect((-60, FIGJ_BEAM - 10), (960, FIGJ_BEAM + 4), (92, 96, 100))
    rect((330, 140), (640, FIGJ_BEAM - 14), (40, 42, 44))
    for it in FIGJ:
        if it[0] != "panel":
            continue
        _, x0, y0, x1, y1, shade = it
        if shade[0] < 60:
            rect((x0, y0), (x1, y1), shade)
        else:
            rect((x0, y0), (x1, y1), tuple(int(v * 0.97) for v in panel))
            C.spray_paint(P, [*Pp(x0, y0), *Pp(x1, y1)], 40 + x0 % 17)
        P.d.raw.rectangle([*Pp(x0, y0), *Pp(x1, y1)], outline=(70, 72, 76, 255), width=int(K))
        for cx, cy in ((x0 + 5, y0 + 5), (x1 - 5, y0 + 5), (x0 + 5, y1 - 5), (x1 - 5, y1 - 5)):
            c = Pp(cx, cy)                      # corner screws
            P.disc(c, 2.2 * K, (150, 152, 154), outline=(60, 60, 62, 255), width=1)
            P.d.raw.line([c[0] - 1.8 * K, c[1] + 0.6 * K, c[0] + 1.8 * K, c[1] - 0.6 * K], fill=(50, 50, 52, 255), width=2)
    for fx in range(60, 860, 22):            # rivet rows along the beam and the panel joint
        for fy in (252, 452):
            P.disc(Pp(fx, fy), 1.2 * K, (104, 108, 112))

    for it in FIGJ:
        k = it[0]
        if k == "dial":
            _, fx, fy, r, kind = it
            c = Pp(fx, fy)
            R = r * K
            P.disc(c, R * 1.12, (30, 30, 31), outline=(95, 95, 95, 255), width=3)
            P.disc(c, R, C.COL["face"], lit=(5, 4, 3))
            if kind in ("compass", "adf", "vor"):
                for deg in range(0, 360, 5):
                    inner = 0.8 if deg % 30 == 0 else (0.86 if deg % 10 == 0 else 0.91)
                    P.line([polar(c, R * inner, deg), polar(c, R * 0.97, deg)], white, 2 if deg % 10 else 3)
                for deg in range(0, 360, 30):
                    lab = {0: "N", 90: "E", 180: "S", 270: "W"}.get(deg, "%d" % (deg // 10))
                    P.text(polar(c, R * 0.64, deg), lab, R * 0.18)
            else:
                n = {"clock": 12, "alt": 10, "deca": 10, "mach": 6, "oat": 10, "speed": 10}[kind]
                full = kind in ("clock", "alt", "deca")
                span = 360 if full else 300
                start = 0 if full else -150
                for t in range(n * 5 + (0 if full else 1)):
                    deg = start + span * t / (n * 5)
                    major = t % 5 == 0
                    P.line([polar(c, R * (0.78 if major else 0.88), deg), polar(c, R * 0.97, deg)], white, 3 if major else 2)
                for t in range(n + (0 if full else 1)):
                    deg = start + span * t / n
                    lab = {"clock": str(t or 12), "mach": ".%d" % (t + 3), "oat": "%d" % (t * 10 - 50)}.get(kind, str(t))
                    P.text(polar(c, R * 0.6, deg), lab, R * (0.2 if len(lab) < 3 else 0.15))
            t1, t2 = DIAL_TITLES.get((fx, fy), ("", ""))
            if t1:
                P.text((c[0], c[1] - R * 0.28), t1, R * 0.16)
            if t2:
                P.text((c[0], c[1] + R * 0.3), t2, R * 0.13)
            a = {"adf": 220, "compass": 35, "clock": 70, "alt": 130, "vor": 0, "speed": 95,
                 "deca": (fy * 37) % 360, "mach": 40, "oat": 190}[kind]
            P.line([c, polar(c, R * 0.8, a)], white, max(3, int(R / 12)))
            P.line([c, polar(c, R * 0.2, a + 180)], white, max(3, int(R / 12)))
            P.disc(c, R * 0.07, (60, 60, 60))
        elif k == "box":
            _, fx0, fy0, fx1, fy1, kind = it
            ax, ay = Pp(fx0, fy0)
            bx, by = Pp(fx1, fy1)
            P.d.raw.rectangle([ax, ay, bx, by], fill=(26, 27, 29, 255), outline=(78, 80, 82, 255), width=int(K))
            w, h = bx - ax, by - ay
            for sx_, sy_ in ((ax + 2.5 * K, ay + 2.5 * K), (bx - 2.5 * K, ay + 2.5 * K), (ax + 2.5 * K, by - 2.5 * K),
                             (bx - 2.5 * K, by - 2.5 * K)):
                P.disc((sx_, sy_), 1.4 * K, (120, 122, 124))      # Dzus fasteners
            if kind == "gpi":
                c, R = (ax + w * 0.5, ay + h * 0.62), min(w, h) * 0.3
                P.disc(c, R * 1.08, (40, 40, 42), outline=(140, 140, 140, 255), width=2)
                P.disc(c, R, (222, 222, 214), lit=(40, 34, 24))
                for deg in range(0, 360, 5):
                    P.line([polar(c, R * (0.82 if deg % 30 == 0 else 0.9), deg), polar(c, R * 0.98, deg)], (24, 24, 24), 2,
                           lit=False)
                for deg in range(0, 360, 30):
                    P.text(polar(c, R * 0.66, deg), "%d" % (deg // 10), R * 0.15, col=(24, 24, 24), lit=False)
                P.line([c, polar(c, R * 0.75, 50)], (24, 24, 24), 5, lit=False)
                for t in range(6):                 # latitude and longitude counters
                    cx = ax + w * (0.14 + 0.144 * t)
                    P.d.raw.rectangle([cx - w * 0.055, ay + h * 0.09, cx + w * 0.055, ay + h * 0.2], fill=(8, 8, 8, 255))
                    P.text((cx, ay + h * 0.145), "%d" % ((t * 7 + 3) % 10), h * 0.07)
                P.text((ax + w * 0.3, ay + h * 0.25), "LAT", h * 0.05)
                P.text((ax + w * 0.72, ay + h * 0.25), "LONG", h * 0.05)
            elif kind == "radar":
                box = [ax + w * 0.1, ay + h * 0.08, bx - w * 0.1, ay + h * 0.55]
                P.d.raw.rectangle(box, fill=(14, 34, 22, 255))
                P.dl.raw.rectangle(box, fill=(6, 30, 12))
                cx, cy = ax + w * 0.5, ay + h * 0.55
                for t in range(9):
                    aa = math.pi + math.pi * t / 8
                    P.d.raw.line([cx, cy, cx + w * 0.38 * math.cos(aa), cy + h * 0.45 * math.sin(aa)], fill=(40, 90, 56, 255),
                                 width=2)
                for t in range(5):
                    kx = ax + w * (0.15 + 0.175 * t)
                    P.disc((kx, ay + h * 0.78), 3.5 * K, (60, 60, 62), outline=(120, 120, 120, 255), width=1)
                    P.text((kx, ay + h * 0.9), ("GAIN", "RANGE", "TILT", "BRILL", "MODE")[t], 2.6 * K)
            elif kind == "station":
                for i in range(5):
                    for j in range(4):
                        kx, ky = ax + w * (0.12 + 0.19 * i), ay + h * (0.15 + 0.22 * j)
                        P.disc((kx, ky), 2.6 * K, (40, 40, 42), outline=(170, 170, 166, 255), width=1)
                        P.line([(kx, ky - 2.4 * K), (kx, ky)], white, 2)
            else:
                for i in range(3):
                    kx = ax + w * (0.2 + 0.3 * i)
                    P.disc((kx, ay + h * 0.62), 3.2 * K, (48, 48, 50), outline=(140, 140, 140, 255), width=1)
                    P.line([(kx, ay + h * 0.62 - 3 * K), (kx, ay + h * 0.62)], white, 2)
                P.d.raw.rectangle([ax + w * 0.25, ay + h * 0.12, bx - w * 0.25, ay + h * 0.34], fill=(10, 10, 10, 255))
                P.text(((ax + bx) / 2, ay + h * 0.23), "%03d" % (fx0 % 1000), h * 0.16)
        elif k == "tri":
            _, fx, fy, r = it
            pts = [Pp(fx - r, fy - r * 0.6), Pp(fx + r, fy - r * 0.6), Pp(fx, fy + r * 0.9)]
            P.d.raw.polygon(pts, fill=(26, 27, 29, 255), outline=(140, 140, 140, 255))
            for ox, oy in ((-0.45, -0.2), (0.45, -0.2), (0.0, 0.35)):
                c = Pp(fx + ox * r, fy + oy * r)
                P.disc(c, 3.6 * K, (16, 16, 16), outline=(120, 120, 120, 255), width=1)
                P.line([(c[0] - 2.5 * K, c[1]), (c[0] + 2.5 * K, c[1])], white, 3)
        elif k in ("sw", "knob", "ctl_sw", "ctl_knob"):
            _, fx, fy = it
            c = Pp(fx, fy)
            P.disc(c, 4.5 * K, (36, 36, 38), outline=(110, 110, 110, 255), width=1)       # mounting plate
            if k.endswith("sw"):
                P.text((c[0] - 6 * K, c[1] - 6 * K), "ON", 2.8 * K)
                P.text((c[0] - 6 * K, c[1] + 6 * K), "OFF", 2.8 * K)
            else:
                for deg in range(-135, 136, 45):
                    P.line([polar(c, 5.2 * K, deg), polar(c, 6.4 * K, deg)], white, 2)
        elif k == "handle":
            _, fx, fy = it
            P.d.raw.rectangle([*Pp(fx - 12, fy - 8), *Pp(fx + 12, fy + 8)], fill=(196, 36, 28, 255))
            P.text(Pp(fx, fy), "PULL", 3.0 * K)
        elif k == "rail":
            _, fx0, fx1, fy = it
            P.d.raw.rounded_rectangle([*Pp(fx0, fy - 12), *Pp(fx1, fy + 12)], radius=int(12 * K / 2),
                                      fill=panel + (255,), outline=(70, 72, 74, 255), width=int(K))
            P.d.raw.rectangle([*Pp(fx0 + 12, fy - 6), *Pp(fx0 + (fx1 - fx0) * 0.45, fy + 6)], fill=(10, 10, 10, 255))
            P.d.raw.rectangle([*Pp(fx0 + (fx1 - fx0) * 0.5, fy - 6), *Pp(fx1 - 40, fy + 6)], fill=(10, 10, 10, 255))
            for t in range(5):
                P.disc(Pp(fx1 - 34 + t * 6, fy), 2.4 * K, (10, 10, 10))
        elif k == "card":
            _, fx, fy, r = it
            P.d.raw.rectangle([*Pp(fx - r - 4, fy - r - 4), *Pp(fx + r + 4, fy + r + 4)], fill=(150, 154, 152, 255))
            P.disc(Pp(fx, fy), r * K, (238, 238, 232))
            P.text(Pp(fx, fy - r * 0.3), "DEVIATION", r * K * 0.16, col=P.INK, lit=False)
    for fx, fy, txt, size in LEGENDS:
        P.engrave(Pp(fx, fy), txt, size * K * 1.3, white, True)


def normal_map(P, path):
    """NORMAL_METALNESS map: the paint's height (spray_paint) as a normal, F0 in blue, gloss in
    alpha."""
    from PIL import ImageFilter
    h = P.height.filter(ImageFilter.GaussianBlur(0.6))
    gx = h.filter(ImageFilter.Kernel((3, 3), [1, 0, -1, 2, 0, -2, 1, 0, -1], 8.0 / 2.5, 128))
    gy = h.filter(ImageFilter.Kernel((3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], 8.0 / 2.5, 128))
    Image.merge("RGBA", (gx, gy, P.f0, P.gloss)).save(path)


# Fig. J's lighting controls: (Fig. J pixel, kind, dataref, tooltip); the clickable zones are in
# the cockpit object (cockpit.py cabin_clicks), the only one X-Plane takes clicks from
CONSOLE_CONTROLS = [
    ((300, 318), "toggle", "hs125/cab/centre_lamp", "CENTRE TABLE LAMP: ON / OFF (Fig. J 7)"),
    ((293, 290), "dimmer", "hs125/cab/cabin_dim", "CABIN LIGHTS dimmer (Fig. J 8)"),
    ((345, 318), "dimmer", "hs125/cab/panel_dim", "PANEL LIGHTS dimmer (Fig. J 9)"),
    ((200, 500), "dimmer", "hs125/cab/table_dim[1]", "TABLE LAMP dimmer, starboard (Fig. J 24)"),
    ((690, 505), "dimmer", "hs125/cab/table_dim[0]", "TABLE LAMP dimmer, port (Fig. J 24)"),
    # the compass's SLAVED/DG switch, on its latitude controller under the master indicator
    # (PN Pt I Ch 6 para 14(e), Fig. J 28; moved here from the pilot's console: the user)
    ((575, 436), "toggle", "hs125/sw/slaved", "Compass SLAVED / DG (latitude controller, Fig. J 28)"),
]
# the OXYGEN COCKPIT ON/OFF valve, beside the LOX pack in the vestibule (PN Pt I Ch 9 para 2):
# a tap on the LOX cabinet's inboard face; its click zone is in cockpit.cabin_clicks
OXY_VALVE = (0.93, -0.75, 11.75)
OXY_VALVE_DREF = "hs125/sw/oxy_cockpit"


def control_at(fig_xy, dz=0.0):
    x, y = figj_xy(*fig_xy)
    return (x, y, Z_CONSOLE - dz)


def console_controls(root):
    for (fx, fy), kind, dref, _tip in CONSOLE_CONTROLS:
        c = control_at((fx, fy))
        m = Mesh()
        if kind == "toggle":
            m.cylinder((0, 0, 0), (0, 0.0, -0.09), 0.012, 0.009, sw("metal"), segs=8)
            n = Node("cab_" + dref.split("/")[-1], m)
            n.at(c).rot((1.0, 0.0, 0.0), -20, 20, 0, 1, dref)
        else:
            m.cylinder((0, 0, 0), (0, 0, -0.05), 0.035, 0.03, sw("black"), segs=12)
            m.box((-0.004, 0.0, -0.052), (0.004, 0.03, -0.049), sw("white"))
            n = Node("cab_" + dref.split("/")[-1].replace("[", "").replace("]", ""), m)
            n.at(c).rot((0.0, 0.0, -1.0), 135, -135, 0, 1, dref)      # clockwise brighter, seen from the cabin
        root.add(n)


def console(root):
    """The student navigators' console across the aft end of the cabin (PN Pt I Chap 8 para 7):
    the instrument face (Fig. J) above a plotting table, a cabinet below with knee room, map
    stowages on the sidewall at each end with an anglepoise lamp on each."""
    m = Mesh()
    s, hw = figj_scale()
    z = Z_CONSOLE
    # the face: from the table up to the roof, clipped to the lining, textured from Fig. J
    section_cells(m, z, Y_TABLE, 0.1, lambda p: figj_uv(p[0], p[1]), (0, 0, -1))
    # raised parts: bezels, unit faces, knobs
    d = 1 / s
    def at(fx, fy, dz=0.0):
        x, y = figj_xy(fx, fy)
        return (x, y, z - dz)
    for it in FIGJ:
        if it[0] == "dial":
            _, fx, fy, r, _k = it
            c = at(fx, fy)
            R = r * 1.18 * d
            ring = [(c[0] + R * math.cos(2 * math.pi * t / 28), c[1] + R * math.sin(2 * math.pi * t / 28), z) for t in range(28)]
            front = [(x, y, z - 0.05) for x, y, _ in ring]
            m.grid([ring, front], lambda i, j, p: sw("panel"), out_hint=lambda q: (q[0] - c[0], q[1] - c[1], 0.0), closed_j=True)
            rim = [(c[0] + r * d * math.cos(2 * math.pi * t / 28), c[1] + r * d * math.sin(2 * math.pi * t / 28), z - 0.05) for t in range(28)]
            m.grid([front, rim], lambda i, j, p: sw("panel"), out_hint=lambda q: (0, 0, -1), closed_j=True)
            # the face, recessed in its bezel
            pts = [(x, y, z - 0.01) for x, y, _ in rim]
            fan(m, pts, figj_uv(c[0], c[1]), (0, 0, -1))
            # (UV per vertex so the painted dial shows)
            base = len(m.v) - len(pts) - 1
            for i in range(len(pts) + 1):
                p_, n_, _ = m.v[base + i]
                m.v[base + i] = (p_, n_, figj_uv(p_[0], p_[1]))
        elif it[0] == "box":
            _, fx0, fy0, fx1, fy1, kind = it
            depth = {"radar": 0.22, "gpi": 0.1, "station": 0.06}.get(kind, 0.04)
            (xa, ya, _), (xb, yb, _) = at(fx0, fy1), at(fx1, fy0)
            xa, xb = min(xa, xb), max(xa, xb)
            sides = [((xa, ya), (xb, ya)), ((xb, ya), (xb, yb)), ((xb, yb), (xa, yb)), ((xa, yb), (xa, ya))]
            for (p0, p1) in sides:
                m.poly([(p0[0], p0[1], z), (p1[0], p1[1], z), (p1[0], p1[1], z - depth), (p0[0], p0[1], z - depth)],
                       [sw("panel")] * 4)
            q = [(xa, ya, z - depth), (xb, ya, z - depth), (xb, yb, z - depth), (xa, yb, z - depth)]
            m.poly(q[::-1], [figj_uv(p[0], p[1]) for p in q[::-1]], (0, 0, -1))
            if kind == "gpi":          # the carrying handles (Fig. J, 6)
                for fx in (fx0 + 0.2 * (fx1 - fx0), fx0 + 0.8 * (fx1 - fx0)):
                    a = at(fx, fy1 - 5, depth)
                    m.cylinder(a, (a[0], a[1], a[2] - 0.08), 0.012, 0.012, sw("metal"), segs=6)
                hx0, hx1 = at(fx0 + 0.2 * (fx1 - fx0), fy1 - 5, depth + 0.08), at(fx0 + 0.8 * (fx1 - fx0), fy1 - 5, depth + 0.08)
                m.cylinder(hx0, hx1, 0.012, 0.012, sw("metal"), segs=6)
            if kind == "radar":        # its hood
                h0 = at(fx0 + 8, fy0 + 6, depth)
                h1 = at(fx1 - 8, fy0 + 6, depth)
                for (p0, p1) in ((h0, h1),):
                    m.poly([p0, p1, (p1[0], p1[1] + 0.05, p1[2] - 0.18), (p0[0], p0[1] + 0.05, p0[2] - 0.18)],
                           [sw("black")] * 4)
        elif it[0] in ("sw", "knob"):
            _, fx, fy = it
            c = at(fx, fy)
            if it[0] == "sw":
                m.cylinder(c, (c[0], c[1] + 0.02, c[2] - 0.09), 0.012, 0.009, sw("metal"), segs=8)
            else:
                m.cylinder(c, (c[0], c[1], c[2] - 0.05), 0.035, 0.03, sw("black"), segs=12)
    # the table: its top, front lip and underside
    w0 = half_width(Z_TABLE, Y_TABLE) - 0.01
    hw = half_width(z, Y_TABLE) - 0.01
    tb, tt = sw("table"), sw("trim")
    m.poly([(-w0, Y_TABLE, Z_TABLE), (w0, Y_TABLE, Z_TABLE), (hw, Y_TABLE, z), (-hw, Y_TABLE, z)][::-1], [tb] * 4, (0, 1, 0))
    m.poly([(-w0, Y_TABLE - 0.08, Z_TABLE), (w0, Y_TABLE - 0.08, Z_TABLE), (w0, Y_TABLE, Z_TABLE), (-w0, Y_TABLE, Z_TABLE)][::-1],
           [tt] * 4, (0, 0, -1))
    m.poly([(-w0, Y_TABLE - 0.08, Z_TABLE), (w0, Y_TABLE - 0.08, Z_TABLE), (hw, Y_TABLE - 0.08, z), (-hw, Y_TABLE - 0.08, z)],
           [tt] * 4, (0, -1, 0))
    # below: a cabinet face set back for knee room, its sides at each end
    zk = z + 0.05
    wk = half_width(zk, Y_FLOOR + 0.3)
    m.poly([(-wk, Y_FLOOR, zk), (wk, Y_FLOOR, zk), (wk, Y_TABLE - 0.08, zk), (-wk, Y_TABLE - 0.08, zk)][::-1],
           [sw("console")] * 4, (0, 0, -1))
    # map stowages on the sidewall at each end, an anglepoise lamp on each
    for sx in (-1, 1):
        zc = 27.15
        xw = sx * (half_width(zc, 0.9) - 0.12)
        wall_cabinet(m, xw - sx * 0.12, 0.45, 1.45, zc - 0.4, zc + 0.4, sw("console"))
        cab_box(m, xw - sx * 0.13, xw - sx * 0.12, 0.55, 1.35, zc - 0.32, zc + 0.32, sw("equip_dk"))
        base = (xw - sx * 0.13, 1.5, zc)
        elbow = (xw - sx * 0.55, 1.95, zc + 0.15)
        head = (xw - sx * 0.85, 1.5, zc + 0.45)
        m.cylinder(base, elbow, 0.02, 0.02, sw("black"), segs=6)
        m.cylinder(elbow, head, 0.02, 0.02, sw("black"), segs=6)
        m.cylinder(head, (head[0] - sx * 0.05, head[1] - 0.18, head[2] + 0.06), 0.05, 0.13, sw("black"), segs=12)
    n = root.add(Node("console", m))
    n.light = (0, 1, LT % CAB_LIGHTS["panel"])
    console_controls(root)


# ------------------------------------------------------------------ lighting
# instrument_brightness_ratio indices (src/lua/Dominie_cabin): main cabin lights, the console's
# panel lighting, the two anglepoise table lamps, the centre table lamp, standby lighting
CAB_LIGHTS = {"cabin": 9, "panel": 10, "table1": 11, "table2": 12, "centre": 13, "stby": 14}
LT = "sim/cockpit2/switches/instrument_brightness_ratio[%d]"
FT_M = 0.3048


def spill(o, p, aim, idx, reach, half, col=(1.0, 0.93, 0.80)):
    d = norm(sub(aim, p))
    o.lights.append("LIGHT_PARAM airplane_inst_sp %.4f %.4f %.4f %.3f %.3f %.3f %d %.2f %.4f %.4f %.4f %.4f" % (
        p[0] * FT_M, p[1] * FT_M, p[2] * FT_M, col[0], col[1], col[2], idx, reach, d[0], d[1], d[2],
        math.cos(math.radians(half))))


def lamps(root, o):
    """Roof lights down the cabin and vestibule (two rows of long lenses), standby lamps, the
    anglepoise table lamps and the centre table lamp over the plotting table, each lit by its
    own dimmer; their spill lights light the cabin."""
    def lens_strip(m, x, z0, z1, w=0.22):
        yc, hh, hw = lining_section((z0 + z1) / 2)
        pts = []
        for xx in (x - w / 2, x + w / 2):
            y = yc + hh * math.sqrt(max(0.0, 1 - (xx / hw) ** 2)) - 0.025
            pts.append((xx, y))
        (xa, ya), (xb, yb) = pts
        q = [(xa, ya, z0), (xb, yb, z0), (xb, yb, z1), (xa, ya, z1)]
        m.poly(q[::-1], [sw("lamp")] * 4, norm((-(xa + xb) / 2, -1.0, 0.0)))
        return q
    # main cabin lights: two rows of lenses either side of the roof's centre line
    main = Mesh()
    zs = [(Z_FWD + 0.5, Z_VEST - 0.3)] + [(z, z + 1.4) for z in (15.0, 17.4, 19.8, 22.2, 24.6)] + [(27.0, 27.9)]
    for x in (-0.6, 0.6):
        for z0, z1 in zs:
            xx = x
            if z1 < Z_VEST:                     # (the open entry door lies under the vestibule's
                if x < 0:                       # roof, to th +16 deg: its lamp is outboard)
                    continue
                xx = 1.25
            q = lens_strip(main, xx, z0, z1)
            c = mul(add(q[0], q[2]), 0.5)
            # a short reach, straight down: X-Plane's spill lights pass through walls, so a long
            # one lit the wings and the ground outside (the user)
            spill(o, add(c, (0, -0.05, 0)), (c[0] * 1.2, Y_FLOOR, c[2]), CAB_LIGHTS["cabin"], 1.35, 50)
    n = root.add(Node("cabin_lights", main))
    n.light = (0, 1, LT % CAB_LIGHTS["cabin"])
    # standby lamps: one in the vestibule roof, one mid-cabin (PN Pt I Chap 8 para 8(c))
    sb = Mesh()
    for x, z in ((1.35, 12.6), (0.0, 21.0)):
        y = math.sqrt(R_LIN ** 2 - x * x) - 0.03
        sb.cylinder((x, y + 0.02, z), (x, y - 0.03, z), 0.15, 0.13, sw("lamp_lens"), segs=16)
        spill(o, (x, y - 0.05, z), (0, Y_FLOOR, z), CAB_LIGHTS["stby"], 1.2, 55)
    n = root.add(Node("standby_lamps", sb))
    n.light = (0, 1, LT % CAB_LIGHTS["stby"])
    # the anglepoise lamps' lenses (console(): the arms), over each end of the table
    for k, sx in enumerate((-1, 1)):
        zc = 27.15
        xw = sx * (half_width(zc, 0.9) - 0.12)
        head = (xw - sx * 0.85, 1.5, zc + 0.45)
        mouth = (head[0] - sx * 0.05, head[1] - 0.18, head[2] + 0.06)
        lm = Mesh()
        lm.cylinder(add(mouth, (0, 0.01, 0)), add(mouth, (0, -0.005, 0)), 0.125, 0.125, sw("lamp_lens"), segs=14)
        n = root.add(Node("table_lamp%d" % (k + 1), lm))
        n.light = (0, 1, LT % CAB_LIGHTS["table%d" % (k + 1)])
        spill(o, mouth, (sx * 1.0, Y_TABLE, 27.9), CAB_LIGHTS["table%d" % (k + 1)], 0.9, 35)
    # the centre table lamp, in the roof over the middle of the table
    cm = Mesh()
    yc = lining_section(27.9)[0] + lining_section(27.9)[1] - 0.03
    cm.cylinder((0, yc + 0.02, 27.9), (0, yc - 0.06, 27.9), 0.12, 0.1, sw("lamp_lens"), segs=14)
    n = root.add(Node("centre_lamp", cm))
    n.light = (0, 1, LT % CAB_LIGHTS["centre"])
    spill(o, (0, yc - 0.08, 27.9), (0, Y_TABLE, 27.9), CAB_LIGHTS["centre"], 0.9, 40)


# ------------------------------------------------------------------ glass
def glass(path):
    """The cabin windows' panes: outer, just inside the skin, and inner, at the lining (the
    double glazing of a pressurised window); blended."""
    m = Mesh()
    g = sw("glass")
    for zc, s in windows():
        for grow, depth in ((0.0, R_SKIN - 0.03), (WIN_GROW * 0.5, R_LIN + 0.04)):
            f = window_outline(zc, s, grow)
            pts = []
            for k in range(48):
                z, th = f(2 * math.pi * k / 48)
                pts.append((depth * math.sin(th), depth * math.cos(th), z))
            n = (s * math.sin(abs(window_th(S.CABIN_WINDOW_Y, s))), math.cos(window_th(S.CABIN_WINDOW_Y, s)), 0.0)
            fan(m, pts, g, n)
            fan(m, pts, g, mul(n, -1))
    o = Obj("cabin.png")
    o.root.add(Node("glass", m))
    o.root.children[0].attrs = ["ATTR_no_shadow"]
    return o.write(path)


# ------------------------------------------------------------------ ambient occlusion
ROOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
BAKE_SCENE = os.path.join(ROOT_DIR, ".cache", "bake", "cabin_scene.bin")
BAKED = os.path.join(ROOT_DIR, "src", "baked")
AO_STRENGTH = 0.85              # how dark full occlusion draws (alpha of the black overlay)
_bake_hash = None


def bake_scene(root):
    """The cabin's static triangles for tools/bake_cabin_ao.py: 9 floats each (xyz x3, ft).
    Moving parts (curtains, knobs, the stowed ladder) and the lamps' lenses are left out: their
    shadows would stay put while they moved.  Returns the set's hash, for a stale bake."""
    import array
    import hashlib
    data = array.array("f")

    def walk(node, off):
        for a in node.anim:
            if a[0] == "trans" and a[1] == a[2]:
                off = add(off, a[1])
            else:
                return                            # moving: neither baked nor an occluder
        if node.light or node.name.startswith(("curtain", "ladder")):
            return
        m = node.mesh
        if m is not None and m.t and not node.invisible:
            for t in m.t:
                pts = [add(m.v[i][0], off) for i in t]
                if 0.5 * math.sqrt(dot(*(2 * (cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])),)))) < 1e-6:
                    continue
                for q in pts:
                    data.extend(q)
        for ch in node.children:
            walk(ch, off)
    walk(root, (0.0, 0.0, 0.0))
    os.makedirs(os.path.dirname(BAKE_SCENE), exist_ok=True)
    with open(BAKE_SCENE, "wb") as f:
        data.tofile(f)
    h = hashlib.sha1(data.tobytes()).hexdigest()
    with open(BAKE_SCENE.replace(".bin", ".json"), "w") as f:
        f.write('{"hash": "%s"}' % h)
    return h


def ao_overlay(out_dir):
    """cabin_ao.obj: the baked triangles again on their own layout, black with the occlusion as
    alpha, drawn over the cabin (polygon offset), hidden in outside views.  False (and nothing
    written) when there is no bake or it is stale."""
    import array
    import json
    meta_path = os.path.join(BAKED, "cabin_ao.json")
    src = os.path.join(BAKED, "cabin_ao.bin")
    if not (os.path.exists(meta_path) and os.path.exists(src)):
        return False
    if json.load(open(meta_path)).get("hash") != _bake_hash:
        return False
    a = array.array("f")
    with open(src, "rb") as f:
        a.frombytes(f.read())
    ao = Image.open(os.path.join(BAKED, "cabin_ao.png")).convert("L")
    alpha = ao.point(lambda v: int((255 - v) * AO_STRENGTH))
    Image.merge("RGBA", (Image.new("L", ao.size, 0),) * 3 + (alpha,)).save(os.path.join(out_dir, "cabin_ao.png"))
    m = Mesh()
    for k in range(0, len(a), 15):
        t = a[k:k + 15]
        pts = [tuple(t[3 * i:3 * i + 3]) for i in range(3)]
        uvs = [tuple(t[9 + 2 * i:11 + 2 * i]) for i in range(3)]
        n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
        ids = [m.vert(q, n, uv) for q, uv in zip(pts, uvs)]
        m.tri(*ids)
    o = Obj("cabin_ao.png")
    o.header = ["GLOBAL_specular 0.0"]
    node = Node("cabin_ao", m)
    node.attrs = ["ATTR_poly_os 2", "ATTR_no_shadow"]
    node.hide(0.5, 1.5, "sim/graphics/view/view_is_external")
    o.root.add(node)
    o.write(os.path.join(out_dir, "cabin_ao.obj"))
    return True


def build(obj_path, out_dir, tex):
    paint(os.path.join(out_dir, tex))
    o = Obj(tex, tex.replace(".png", "_LIT.png"), tex.replace(".png", "_NML.png"))
    # no shadows cast: seen from outside, the lining and cabinets an inch or two inside the skin
    # shadowed the sunlit paint through X-Plane's shadow-map bias (the user)
    o.header = ["NORMAL_METALNESS", "GLOBAL_no_shadow"]
    r = o.root
    lining(r)
    floors(r)
    bulkheads(r)
    vestibule(r)
    radio_rack(r)
    seats(r)
    sextant(r)
    wall_trim(r)
    console(r)
    lamps(r, o)
    curtains(r)
    global _bake_hash
    _bake_hash = bake_scene(r)
    return o.write(obj_path)
