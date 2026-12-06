#!/usr/bin/env python3
"""A standalone 3D model of the new centre pedestal, for checking its shape with the user before it
replaces the cockpit's (docs/design-guide.md, "Centre pedestal").  Dimensions and control positions
come from tools/pedestal_sketch.py (the user's drawing, answers and PN Pt V Fig. G); the controls
are simple stand-ins.  Writes .cache/pedestal/pedestal.obj and renders three views to
docs/shape-brief/pedestal_model.png.

    python3 tools/pedestal_model.py            # then it runs Blender for the views

Model axes in mm: x across (+ starboard), y up from the floor, z aft from the front face.
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from dominie.obj8 import Mesh, Node, Obj, add, sub, mul, dot, cross, norm  # noqa: E402
import pedestal_sketch as SK  # noqa: E402
SK.WHEEL_X = SK.along(77.2)

OUT_DIR = os.path.join(ROOT, ".cache", "pedestal")
PNG = os.path.join(ROOT, "docs", "shape-brief", "pedestal_model.png")
MM = 1 / 304.8

PALETTE = {"housing": (128, 136, 128), "plate": (150, 156, 150), "slot": (25, 25, 27), "black": (24, 24, 26),
           "white": (228, 226, 216), "red": (190, 30, 28), "grey": (110, 112, 112), "chrome": (200, 202, 205),
           "wheel": (32, 32, 34), "window": (15, 15, 18), "cream": (230, 222, 196)}
NAMES = list(PALETTE)


def uv(name):
    k = NAMES.index(name)
    return ((k * 32 + 16) / 512.0, 0.5)


def P(x, y, z):
    return (x * MM, y * MM, z * MM)


# ------------------------------------------------------------------ the housing's shape
H, W = SK.HEIGHT, SK.WIDTH
AFT, AFT_TOP, CURVE0 = SK.AFT, SK.AFT_TOP, SK.CURVE0
_q = [(SK.along(x), SK.height(y)) for x, y in SK.bez((141.92, 118.14), (155.14, 118.51), (166.53, 130.58), (166.35, 147.01), 60)]


def lerp(pts, x):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 or x1 <= x <= x0:
            t = 0 if x1 == x0 else (x - x0) / (x1 - x0)
            return y0 + t * (y1 - y0)
    return pts[-1][1] if x > pts[-1][0] else pts[0][1]


def top_h(z):
    """The top's height: flat, then curving down into the aft face."""
    return H if z <= CURVE0 else lerp(_q, z)


def x_stbd(z):
    za = SK.along(115.81)
    return W / 2 if z <= za else W / 2 + (SK.across(39.04) - W / 2) * (z - za) / (AFT - za)


def x_port(z):
    """The port side: flared at the front (clearance for the wheel), the trim column's bulge."""
    z1 = SK.along(42.94)
    side = SK.across(86.4)
    if z <= z1:
        t = z / z1
        return -W / 2 + (side + W / 2) * (1 - (1 - t) ** 2)
    b0, bm, b1 = SK.along(113.42), SK.along(131.92), SK.along(150.42)
    if z <= b0:
        return side
    if z <= b1:
        t = (z - b0) / (b1 - b0)
        return side + (SK.across(91.09) - side) * math.sin(math.pi * t)
    return side + (SK.across(78.07) - side) * (z - b1) / (AFT - b1)


def housing(m):
    zs = [AFT * k / 160 for k in range(161)]
    hu = uv("housing")
    rows_p = [[P(x_port(z), 0, z), P(x_port(z), top_h(z), z)] for z in zs]
    rows_s = [[P(x_stbd(z), 0, z), P(x_stbd(z), top_h(z), z)] for z in zs]
    rows_t = [[P(x_port(z), top_h(z), z), P(x_stbd(z), top_h(z), z)] for z in zs]
    m.grid(rows_p, lambda i, j, p: hu, out_hint=lambda c: (-1, 0, 0))
    m.grid(rows_s, lambda i, j, p: hu, out_hint=lambda c: (1, 0, 0))
    m.grid(rows_t, lambda i, j, p: hu, out_hint=lambda c: (0, 1, 0.3))
    face(m, [P(x_port(0), 0, 0), P(x_stbd(0), 0, 0), P(x_stbd(0), H, 0), P(x_port(0), H, 0)], (0, 0, -1), "housing")
    face(m, [P(x_port(AFT), 0, AFT), P(x_stbd(AFT), 0, AFT), P(x_stbd(AFT), AFT_TOP, AFT), P(x_port(AFT), AFT_TOP, AFT)],
         (0, 0, 1), "housing")


def face(m, pts, n, name):
    if dot(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])), n) < 0:
        pts = pts[::-1]
    m.poly(pts, [uv(name)] * len(pts), norm(n))


def box(m, lo, hi, name):
    m.box(P(*lo), P(*hi), uv(name))


def cyl(m, a, b, r, name, segs=16):
    m.cylinder(P(*a), P(*b), r * MM, r * MM, uv(name), segs=segs)


def aft_point(h):
    """The aft end's surface at height h: (z, outward normal in the y-z plane)."""
    if h <= AFT_TOP:
        return AFT, (0.0, 0.0, 1.0)
    zs = [CURVE0 + (AFT - CURVE0) * k / 200 for k in range(201)]
    z = min(zs, key=lambda zz: abs(top_h(zz) - h))
    dz = 1.0
    slope = (top_h(z + dz) - top_h(z - dz)) / (2 * dz)
    return z, norm((0.0, 1.0, -slope))


# ------------------------------------------------------------------ parts
def throttle_plate(m):
    """A flat sheet, very slightly arched, screwed over the cutout; the levers' slots in it."""
    z0, z1 = SK.PLATE
    xa, xb = -92, 125                   # (port edge just outboard of the airbrake's slot)
    rows = []
    for k in range(21):
        z = z0 + (z1 - z0) * k / 20
        y = H + 2 + 10 * (1 - (2 * k / 20 - 1) ** 2)
        rows.append([P(xa, y, z), P(xb, y, z)])
    m.grid(rows, lambda i, j, p: uv("plate"), out_hint=lambda c: (0, 1, 0))
    for x in (SK.frac(0.30), SK.frac(0.55), SK.frac(0.63), SK.frac(0.79)):
        for k in range(20):
            za, zb = z0 + 30 + (z1 - z0 - 60) * k / 20, z0 + 30 + (z1 - z0 - 60) * (k + 1) / 20
            ya = H + 2.5 + 10 * (1 - (2 * (za - z0) / (z1 - z0) - 1) ** 2)
            box(m, (x - 4, ya, za), (x + 4, ya + 0.8, zb), "slot")
    for x in (xa + 8, xb - 8):
        for z in (z0 + 8, z1 - 8):
            cyl(m, (x, H + 2, z), (x, H + 5, z), 3, "chrome", 8)


def trim_wheel(m):
    """The elevator trim handwheel: a rim, three spokes and a hub on an axle from the port side, its
    plane just outboard of the side, the rim a little above the top."""
    r = SK.WHEEL_D / 2
    zc, yc = SK.WHEEL_X, SK.WHEEL_TOP - r
    xw = SK.across(97.2)
    segs, rr = 60, 9.0
    rings = []
    for i in range(segs + 1):
        a = 2 * math.pi * i / segs
        c = (xw, yc + (r - rr) * math.sin(a), zc + (r - rr) * math.cos(a))
        rings.append([P(c[0] + rr * math.cos(2 * math.pi * j / 10),
                        c[1] + rr * math.sin(2 * math.pi * j / 10) * math.sin(a),
                        c[2] + rr * math.sin(2 * math.pi * j / 10) * math.cos(a)) for j in range(10)])
    m.grid(rings, lambda i, j, p: uv("wheel"), out_hint=None, closed_j=True)
    for k in range(3):
        a = math.radians(90 + 120 * k)
        cyl(m, (xw, yc, zc), (xw, yc + (r - 12) * math.sin(a), zc + (r - 12) * math.cos(a)), 6, "wheel", 8)
    cyl(m, (xw - 12, yc, zc), (x_port(zc), yc, zc), 22, "black", 16)        # hub and axle into the side
    a = math.radians(40)
    cyl(m, (xw, yc + r * math.sin(a), zc + r * math.cos(a)), (xw - 40, yc + r * math.sin(a), zc + r * math.cos(a)),
        8, "black", 10)                                                     # the spinning handle


def trim_indicator_panel(m):
    """The elevator trim indicator: a curved panel of tighter radius than the wheel, inboard of it,
    rising from the top; a dark window along its curve with a white pointer."""
    R, zc = 130.0, SK.WHEEL_X + 30
    yc = H - 70
    x0, x1 = x_port(zc) - 10, x_port(zc) + 42      # at the top's port edge, beside the wheel
    lim = math.acos(70 / R)
    angs = [-lim + 2 * lim * k / 24 for k in range(25)]
    arc = lambda x, a: P(x, yc + R * math.cos(a), zc + R * math.sin(a))
    m.grid([[arc(x0, a), arc(x1, a)] for a in angs], lambda i, j, p: uv("housing"), out_hint=lambda c: (0, 1, 0))
    for x, n in ((x0, (-1, 0, 0)), (x1, (1, 0, 0))):
        pts = [P(x, H, zc + R * math.sin(-lim))] + [arc(x, a) for a in angs] + [P(x, H, zc + R * math.sin(lim))]
        face(m, pts, n, "housing")
    for k in range(12):
        a0, a1 = -0.75 * lim + 1.5 * lim * k / 12, -0.75 * lim + 1.5 * lim * (k + 1) / 12
        q = [P(x0 + 22, yc + (R + 0.8) * math.cos(a0), zc + (R + 0.8) * math.sin(a0)),
             P(x1 - 22, yc + (R + 0.8) * math.cos(a0), zc + (R + 0.8) * math.sin(a0)),
             P(x1 - 22, yc + (R + 0.8) * math.cos(a1), zc + (R + 0.8) * math.sin(a1)),
             P(x0 + 22, yc + (R + 0.8) * math.cos(a1), zc + (R + 0.8) * math.sin(a1))]
        face(m, q, (0, math.cos((a0 + a1) / 2), math.sin((a0 + a1) / 2)), "window")
    a = 0.1
    box(m, (x0 + 30, yc + R * math.cos(a), zc + R * math.sin(a) - 2), (x1 - 30, yc + R * math.cos(a) + 2, zc + R * math.sin(a) + 2), "white")


def bias_switch(m):
    """The rudder bias override switch under its red guard: a curved sheet-metal cover, hinged at
    its aft end, closed over the toggle."""
    x, z = SK.frac(0.25), SK.PLATE[1] - 10
    box(m, (x - 18, H, z - 25), (x + 18, H + 3, z + 25), "black")
    cyl(m, (x, H + 3, z), (x, H + 22, z - 6), 3, "chrome", 8)
    r, L = 20.0, 56.0
    rows = []
    for k in range(13):
        a = math.pi * k / 12
        rows.append([P(x + r * math.cos(a), H + 3 + r * math.sin(a), z - L / 2), P(x + r * math.cos(a), H + 3 + r * math.sin(a), z + L / 2)])
    m.grid(rows, lambda i, j, p: uv("red"), out_hint=lambda c: sub(c, P(x, H + 3, c[2] / MM)))
    face(m, [P(x + r * math.cos(math.pi * k / 12), H + 3 + r * math.sin(math.pi * k / 12), z - L / 2) for k in range(13)],
         (0, 0, -1), "red")
    cyl(m, (x - r, H + 4, z + L / 2), (x + r, H + 4, z + L / 2), 3, "chrome", 8)         # the hinge


def lever(m, x, z, y0, length, tilt, knob, kname, axis=(0, 1, 0)):
    """A lever: a stalk from (x, y0, z) leaning aft by tilt deg and a knob on top."""
    t = math.radians(tilt)
    tip = (x, y0 + length * math.cos(t), z + length * math.sin(t))
    cyl(m, (x, y0, z), tip, 5, "chrome", 8)
    if knob == "ball":
        cyl(m, sub(tip, (0, 10, 0)), add(tip, (0, 18, 0)), 14, kname, 12)
    elif knob == "bar":
        cyl(m, add(tip, (-55, 0, 0)), add(tip, (55, 0, 0)), 13, kname, 14)
    elif knob == "tee":
        cyl(m, add(tip, (-35, 0, 0)), add(tip, (35, 0, 0)), 8, kname, 10)
    elif knob == "block":
        box(m, add(tip, (-14, -10, -10)), add(tip, (14, 22, 14)), kname)


def controls(m):
    L = {lab.split(" ")[0] + ("b" if "throttle 2" in lab else ""): (lab, a, c, h, where) for lab, a, c, h, where, _k in SK.ITEMS}
    # on top
    lever(m, SK.frac(0.30), SK.PLATE[0] + 40, H + 8, 70, 10, "bar", "black")          # 12 airbrake (black bar)
    for x in (SK.frac(0.55), SK.frac(0.63)):
        lever(m, x, SK.PLATE[0] + 150, H + 8, 150, -15, "block", "white")             # 9 throttles
    lever(m, SK.frac(0.79), SK.PLATE[0] + 120, H + 8, 170, -5, "tee", "grey")          # 11 handbrake
    x, z = SK.frac(0.72), CURVE0 - 40
    box(m, (x - 22, H, z - 30), (x + 22, H + 10, z + 30), "black")                     # 14 flaps indicator
    box(m, (x - 6, H + 10, z - 22), (x + 6, H + 11, z + 22), "window")
    x, z = SK.frac(0.20), 60
    box(m, (x - 15, H, z - 15), (x + 15, H + 4, z + 15), "black")                      # 27 flight control selector
    cyl(m, (x, H + 4, z), (x, H + 24, z), 3, "chrome", 8)
    cyl(m, (SK.frac(0.07), H, 40), (SK.frac(0.07), H + 18, 40), 14, "black", 12)       # 26 handpump socket
    # the aft end: flap lever, trims, HP cocks, the LP housing and its levers
    z, n = aft_point(H - 40)
    lever(m, SK.frac(0.72), z, H - 40, 120, 35, "ball", "white")                       # 13 flap lever
    for (frac, h, rad, depth, name) in ((0.17, H - 80, 52, 40, "black"),                # 22 rudder trim handwheel
                                        (0.20, 150, 46, 36, "black")):                  # 20 aileron trim handwheel
        z, n = aft_point(h)
        base = (SK.frac(frac), h, z)
        cyl(m, base, add(base, mul(n, depth)), rad, name, 18)
    z, n = aft_point(250)
    box(m, (SK.frac(0.20) - 35, 240, z), (SK.frac(0.20) + 35, 262, z + 4), "window")   # 21 aileron trim indicator
    for x in (SK.frac(0.52), SK.frac(0.62)):                                           # 15 HP cocks
        box(m, (x - 5, 150, AFT), (x + 5, 260, AFT + 1), "slot")
        lever(m, x, AFT + 2, 240, 1, 0, "ball", "red")
        cyl(m, (x, 240, AFT), (x, 240, AFT + 45), 12, "red", 12)
    # the LP cock housing: a rounded bulge on the lower aft face, its plate with three levers
    lp_x0, lp_x1 = SK.across(73.97), SK.across(43.06)
    prof = [(SK.height(y), SK.along(x) - AFT) for x, y in [(166.44, 192.71)] + SK.bez((167.03, 192.71), (181.22, 180.78), (183.34, 168.30), (167.03, 154.98), 24)]
    m.grid([[P(lp_x0, h, AFT + d), P(lp_x1, h, AFT + d)] for h, d in prof], lambda i, j, p: uv("housing"),
           out_hint=lambda c: (0, 0, 1))
    for x, s_ in ((lp_x0, -1), (lp_x1, 1)):
        face(m, [P(x, h, AFT + d) for h, d in prof], (s_, 0, 0), "housing")
    for frac in (0.27, 0.45, 0.67):                                                     # 19, 18, 16/17
        h = 60
        d = max(dd for hh, dd in prof if abs(hh - h) < 25)
        cyl(m, (SK.frac(frac), h, AFT + d), (SK.frac(frac), h + 40, AFT + d + 40), 6, "chrome", 8)
        cyl(m, (SK.frac(frac), h + 40, AFT + d + 40), (SK.frac(frac), h + 52, AFT + d + 52), 11,
            "red" if frac == 0.67 else "black", 10)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    pal = Image.new("RGB", (512, 32))
    d = ImageDraw.Draw(pal)
    for k, name in enumerate(NAMES):
        d.rectangle([k * 32, 0, k * 32 + 31, 31], fill=PALETTE[name])
    pal.save(os.path.join(OUT_DIR, "pedestal.png"))
    o = Obj("pedestal.png")
    m = Mesh()
    housing(m)
    throttle_plate(m)
    trim_wheel(m)
    trim_indicator_panel(m)
    bias_switch(m)
    controls(m)
    o.root.add(Node("pedestal", m))
    path = os.path.join(OUT_DIR, "pedestal.obj")
    o.write(path)
    # four views, metres: from between the seats, as Fig. G (port, aft, above), from port, from above
    L = AFT / 1000.0
    views = [("seats", "0.22,0.95,%.3f:0.0,0.30,%.3f" % (L + 0.55, L * 0.55), "22"),
             ("figg", "-0.85,0.95,%.3f:0.0,0.25,%.3f" % (L + 0.45, L * 0.5), "24"),
             ("port", "-1.25,0.30,%.3f:0.0,0.24,%.3f" % (L * 0.5, L * 0.5), "30"),
             ("above", "0.0,1.55,%.3f:0.0,0.2,%.3f" % (L * 0.5 + 0.001, L * 0.5), "28")]
    shots = []
    for name, cam, lens in views:
        out = os.path.join(OUT_DIR, name + ".png")
        env = dict(os.environ, PREVIEW_LENS=lens)
        subprocess.run(["blender", "-b", "-P", os.path.join(ROOT, "tools", "preview.py"), "--", path, out, cam, "700"],
                       env=env, capture_output=True)
        shots.append(Image.open(out).convert("RGB"))
    w, h = shots[0].size
    sheet = Image.new("RGB", (2 * w, 2 * h), (255, 255, 255))
    for k, s_ in enumerate(shots):
        sheet.paste(s_, ((k % 2) * w, (k // 2) * h))
    sheet.save(PNG)
    print("written", os.path.relpath(PNG, ROOT))


if __name__ == "__main__":
    main()
