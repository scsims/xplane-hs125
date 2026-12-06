"""Exterior model: lofted from the same numbers as the flight model, painted as XS726 in the
red/white/grey training scheme (design guide 2h), with X-Plane 12 materials; the other schemes in
liveries.py are painted as X-Plane liveries (build_liveries)."""
import math
import os

from PIL import Image, ImageDraw

from . import liveries as LV
from . import spec as S
from .obj8 import Mesh, Node, Obj, add, sub, mul, norm, cross, dot, FT

K = 2                 # atlas scale: layout below is in 2048-atlas px
TEX = 2048 * K        # the atlas's width; it is twice as tall (TEX_H), the lower half the starboard
TEX_H = 2 * TEX       # side's own regions, so serials and titles read from both sides
PPF = 42.0 * K        # texture pixels per foot
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"


class Region:
    """A rectangle of the atlas onto which model coordinates (a, b) are projected.  x0, y0 in
    2048-atlas px; flip_a mirrors it (the starboard side of the fin, so its lettering reads)."""

    def __init__(self, x0, y0, a0, a1, b0, b1, flip_b=True, flip_a=False):
        self.x0, self.y0, self.a0, self.a1, self.b0, self.b1 = x0 * K, y0 * K, a0, a1, b0, b1
        self.flip_b, self.flip_a = flip_b, flip_a
        self.w, self.h = (a1 - a0) * PPF, (b1 - b0) * PPF

    def px(self, a, b):
        x = self.x0 + ((self.a1 - a) if self.flip_a else (a - self.a0)) * PPF
        fb = (b - self.b0) / (self.b1 - self.b0)
        y = self.y0 + (1 - fb if self.flip_b else fb) * self.h
        return x, y

    def uv(self, a, b):
        x, y = self.px(a, b)
        return (x / TEX, 1.0 - y / TEX_H)

    def box(self):
        return [self.x0, self.y0, self.x0 + self.w, self.y0 + self.h]


R_FUS = Region(10, 10, 0.0, S.LENGTH, -3.4, 3.4)                 # a = z, b = y
# the starboard side's own fuselage, mirrored so its markings read from that side (R_FUS is the port)
R_FUS_S = Region(10, 2100, 0.0, S.LENGTH, -3.4, 3.4, flip_a=True)
R_FIN = Region(10, 310, 30.0, 47.6, 1.5, 10.0)                   # a = z, b = y; port side
R_FIN_S = Region(10, 1500, 30.0, 47.6, 1.5, 10.0, flip_a=True)   # starboard side, mirrored
R_NAC = Region(780, 310, 26.0, 37.5, -1.5, 1.5)                  # a = z, b = y rel. engine
R_HST = Region(1300, 310, 0.0, 10.2, 39.0, 47.6, flip_b=False)    # a = |x|, b = z
R_WTOP = Region(10, 690, 0.0, 23.7, 15.5, 31.5, flip_b=False)    # a = |x|, b = z
R_WBOT = Region(1030, 690, 0.0, 23.7, 15.5, 31.5, flip_b=False)
R_WBOT_S = Region(10, 2420, 0.0, 23.7, 15.5, 31.5, flip_b=False)   # the starboard wing's underside
R_PERF = Region(800, 1500, 0.0, 8.0, 0.0, 1.2)                    # the lower airbrakes' perforated plate
# the engine intake (the user): its duct (a = depth from the lip, 0-1.6 ft; b = round it, 0-2),
# then strips for the compressor blades (a 2-3: root to tip), the inlet guide vanes (3.2-4.2),
# the spinner (4.4-5.4: tip to base) and the dark compressor face behind them (5.6-5.9).  Their
# shading is painted ambient occlusion: darker deeper in the duct and towards the blade roots.
R_ENG = Region(800, 1600, 0.0, 6.0, 0.0, 2.0, flip_b=False)
INTAKE_DEPTH = 1.6

# the red/white/grey training scheme, as XS726 (design guide 2h)
SW_COL = {"grey": (184, 188, 186), "white": (236, 236, 232), "black": (22, 22, 24), "tyre": (36, 36, 38),
          "metal": (168, 170, 172), "red": (196, 30, 34), "dark": (58, 60, 64), "glass": (24, 32, 44),
          "steel": (150, 144, 136), "lens_red": (150, 14, 14), "lens_green": (20, 140, 50),
          "lens_clear": (190, 196, 200), "chrome": (200, 202, 206)}
SWATCH = {n: k for k, n in enumerate(SW_COL)}
# X-Plane 12 NORMAL_METALNESS material per colour: (F0, gloss), 0..255
# (gloss paint near Laminar's: their fuselage's gloss has a median of 240)
PBR = {"grey": (10, 215), "white": (10, 228), "black": (10, 60), "tyre": (10, 35), "metal": (215, 175),
       "red": (10, 228), "dark": (10, 90), "glass": (10, 248), "steel": (225, 130),
       "lens_red": (14, 245), "lens_green": (14, 245), "lens_clear": (14, 250), "chrome": (245, 225)}
ANTIGLARE = (10, 45)          # the matt black panel ahead of the windscreen


def sw(name):
    k = SWATCH[name]
    return ((40 + k * 80) * K / TEX, 1.0 - 1440.0 * K / TEX_H)


# ---------------------------------------------------------------- scheme outlines (side view, ft)
def _lerp(pts, z):
    if z <= pts[0][0]:
        return pts[0][1]
    for (z0, y0), (z1, y1) in zip(pts, pts[1:]):
        if z <= z1:
            return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
    return pts[-1][1]


def fus_bottom(z):
    return _lerp([(r[0], r[2]) for r in S.FUSELAGE], z)


ANTIGLARE_LOW = [(0.15, -1.95), (2.0, -0.95), (4.0, -0.05), (6.3, 0.50), (7.25, 0.80)]   # its lower edge, nose to the windscreen's rear corner
RED_TOP = [(7.25, 0.80), (9.0, 0.40), (27.0, 0.40), (41.6, 0.35)]           # just under the cabin windows
RED_LOW = [(0.15, -2.05), (4.0, -1.95), (8.5, -1.75), (27.0, -1.75), (31.0, -1.65)]


def _smooth(pts, z):
    """Monotone cubic (Fritsch-Carlson) through `pts`: the painted outlines without the corners a
    polyline shows on the curved nose."""
    if z <= pts[0][0]:
        return pts[0][1]
    if z >= pts[-1][0]:
        return pts[-1][1]
    n = len(pts)
    d = [(pts[k + 1][1] - pts[k][1]) / (pts[k + 1][0] - pts[k][0]) for k in range(n - 1)]
    m = [d[0]] + [0.0 if d[k - 1] * d[k] <= 0 else 3 * (pts[k + 1][0] - pts[k - 1][0]) / (
        (2 * pts[k + 1][0] - pts[k][0] - pts[k - 1][0]) / d[k - 1] + (pts[k + 1][0] + pts[k][0] - 2 * pts[k - 1][0]) / d[k])
        for k in range(1, n - 1)] + [d[-1]]
    k = max(i for i in range(n - 1) if pts[i][0] <= z)
    h = pts[k + 1][0] - pts[k][0]
    t = (z - pts[k][0]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * pts[k][1] + (t ** 3 - 2 * t ** 2 + t) * h * m[k] +
            (-2 * t ** 3 + 3 * t ** 2) * pts[k + 1][1] + (t ** 3 - t ** 2) * h * m[k + 1])


def red_low(z):
    """The band's lower edge: along the cabin, then aft of the wing it sweeps down to the belly."""
    if z <= 31.0:
        return _smooth(RED_LOW, z)
    f = min(1.0, (z - 31.0) / 5.0)
    return -1.65 + f * (fus_bottom(z) - 0.2 + 1.65)


# ------------------------------------------------------------------ texture
class Paint:
    """Colour plus the material and surface-height layers drawn in step with it."""

    def __init__(self):
        self.im = Image.new("RGB", (TEX, TEX_H), (120, 120, 120))
        self.f0 = Image.new("L", (TEX, TEX_H), 10)
        self.gl = Image.new("L", (TEX, TEX_H), PBR["white"][1])
        self.h = Image.new("L", (TEX, TEX_H), 128)
        self.d, self.df, self.dg, self.dh = (ImageDraw.Draw(i) for i in (self.im, self.f0, self.gl, self.h))

    def fill(self, shape, xy, col, mat):
        getattr(self.d, shape)(xy, fill=col)
        getattr(self.df, shape)(xy, fill=mat[0])
        getattr(self.dg, shape)(xy, fill=mat[1])

    def poly(self, reg, pts, name, mat=None):
        self.fill("polygon", [reg.px(*p) for p in pts], SW_COL[name] if isinstance(name, str) else name,
                  mat or PBR[name if isinstance(name, str) else "white"])

    def groove(self, pts, w=1.6):
        """A panel line: a narrow groove in the height map, a hair darker in the paint."""
        self.dh.line(pts, fill=96, width=max(1, int(w * K)))

    def rivets(self, p0, p1, pitch_ft=0.12):
        L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
        n = max(1, int(L / (pitch_ft * PPF)))
        r = 0.55 * K
        for i in range(n + 1):
            x, y = p0[0] + (p1[0] - p0[0]) * i / n, p0[1] + (p1[1] - p0[1]) * i / n
            self.dh.ellipse([x - r, y - r, x + r, y + r], fill=140)

    def text(self, reg, a, b, s, h_ft, col, anchor="mm", font=None):
        from PIL import ImageFont
        f = ImageFont.truetype(font or FONT, int(h_ft * PPF * 1.38))
        x, y = reg.px(a, b)
        if reg.flip_a:      # draw mirrored into a scratch image so it reads from that side
            w = int(f.getlength(s)) + 8
            tmp = Image.new("L", (w, int(h_ft * PPF * 2)), 0)
            ImageDraw.Draw(tmp).text((w / 2, tmp.height / 2), s, font=f, fill=255, anchor="mm")
            self.im.paste(col, (int(x - w / 2), int(y - tmp.height / 2)), tmp)
        else:
            self.d.text((x, y), s, font=f, fill=col, anchor=anchor)

    def roundel(self, reg, a, b, r):
        cx, cy = reg.px(a, b)
        for col, k in (((32, 48, 110), 1.0), (SW_COL["white"], 0.66), ((190, 28, 36), 0.33)):
            R = r * PPF * k
            self.fill("ellipse", [cx - R, cy - R, cx + R, cy + R], col, PBR["red"])

    def normal(self, path, k=2.5):
        from PIL import ImageFilter
        h = self.h.filter(ImageFilter.GaussianBlur(0.6 * K))
        gx = h.filter(ImageFilter.Kernel((3, 3), [1, 0, -1, 2, 0, -2, 1, 0, -1], 8.0 / k, 128))
        gy = h.filter(ImageFilter.Kernel((3, 3), [-1, -2, -1, 0, 0, 0, 1, 2, 1], 8.0 / k, 128))
        Image.merge("RGBA", (gx, gy, self.f0, self.gl)).save(path)


def _grime(P, box, seed, strength=10, streak=False):
    """Faint dirt: a soft mottle, or streaks running aft (+x in the atlas)."""
    import random
    from PIL import ImageFilter, ImageChops
    rnd = random.Random(seed)
    x0, y0, x1, y1 = [int(v) for v in box]
    w, h = x1 - x0, y1 - y0
    m = Image.new("L", (w, h), 0)
    dm = ImageDraw.Draw(m)
    for _ in range(int(w * h / (900 * K * K))):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        if streak:
            L = rnd.uniform(20, 120) * K
            dm.line([x, y, x + L, y + rnd.uniform(-2, 2) * K], fill=rnd.randint(30, 120), width=rnd.randint(1, 3) * K)
        else:
            r = rnd.uniform(4, 20) * K
            dm.ellipse([x - r, y - r, x + r, y + r], fill=rnd.randint(20, 90))
    m = m.filter(ImageFilter.GaussianBlur(6 * K if not streak else 2 * K)).point(lambda v: v * strength // 100)
    region = P.im.crop((x0, y0, x1, y1))
    dark = Image.new("RGB", (w, h), (70, 64, 56))
    P.im.paste(Image.composite(dark, region, m), (x0, y0))
    gl = P.gl.crop((x0, y0, x1, y1))
    P.gl.paste(ImageChops.subtract(gl, m.point(lambda v: v // 2)), (x0, y0))


def paint_intake(P):
    """R_ENG: the intake duct, blades, vanes and spinner, shaded with painted ambient occlusion
    (they are solids of revolution, so it depends on depth and radius only)."""
    import random
    rnd = random.Random(11)
    R = R_ENG
    sm = lambda t: (lambda u: u * u * (3 - 2 * u))(min(1.0, max(0.0, t)))

    def col(c, k):
        return tuple(int(max(0, min(255, v * k))) for v in c)

    def column(a0, a1, f, b0=0.0, b1=2.0):
        """Fill a's columns: f(t) -> (colour, metalness, gloss), t 0..1 from a0 to a1."""
        x0, x1 = R.px(a0, 0)[0], R.px(a1, 0)[0]
        y0, y1 = sorted((R.px(0, b0)[1], R.px(0, b1)[1]))
        for x in range(int(x0), int(x1) + 1):
            c, mt, gl = f((x - x0) / max(1.0, x1 - x0))
            P.d.line([(x, y0), (x, y1)], fill=c)
            P.df.line([(x, y0), (x, y1)], fill=mt)
            P.dg.line([(x, y0), (x, y1)], fill=gl)

    # the duct: polished lip, then aluminium darkening into the duct (AO from its walls and the
    # compressor), a little duller deep in
    def duct(t):
        d = t * INTAKE_DEPTH
        if d < 0.12:
            return (206, 208, 212), 250, 225
        ao = 1.0 - 0.78 * sm((d - 0.1) / (INTAKE_DEPTH - 0.1)) ** 0.8
        return col((168, 171, 175), ao), 220, int(170 - 60 * t)
    column(0.0, INTAKE_DEPTH, duct)
    for d in (0.12, 0.75, 1.35):                                   # circumferential joints, rivets
        x = R.px(d, 0)[0]
        P.groove([(x, R.px(0, 0)[1]), (x, R.px(0, 2.0)[1])], 1.0)
        P.rivets((x + 3 * K, R.px(0, 0)[1]), (x + 3 * K, R.px(0, 2.0)[1]), 0.1)
    for b in (0.0, 0.5, 1.0, 1.5):                                 # longitudinal seams
        y = R.px(0, b + 0.01)[1]
        P.groove([(R.px(0.12, 0)[0], y), (R.px(INTAKE_DEPTH, 0)[0], y)], 1.0)
    for _ in range(400):                                           # streaks and grime along the flow
        b = rnd.uniform(0.0, 2.0)
        a0 = rnd.uniform(0.15, INTAKE_DEPTH - 0.1)
        a1 = min(INTAKE_DEPTH, a0 + rnd.uniform(0.05, 0.4))
        k = rnd.uniform(0.85, 1.08)
        y = R.px(0, b)[1]
        c = duct(a0 / INTAKE_DEPTH)[0]
        P.d.line([R.px(a0, b), R.px(a1, b)], fill=col(c, k), width=max(1, K // 2))
    # compressor blades: titanium, dark at the root (the spinner and the next blade shade it),
    # lighter to the tip, a bright leading edge (b 0.15-0.3), all dimmed by the duct round them
    def blade(t):
        ao = 0.38 + 0.42 * sm(t * 1.2)
        return col((176, 176, 172), ao), 235, 165
    column(2.0, 3.0, blade)
    column(2.0, 3.0, lambda t: (col((205, 205, 200), 0.45 + 0.4 * sm(t * 1.2)), 245, 200), 0.15, 0.3)
    # inlet guide vanes: shaded at both ends where they meet the bullet and the duct wall
    column(3.2, 4.2, lambda t: (col((150, 152, 156), 0.42 + 0.3 * math.sin(math.pi * t)), 220, 140))
    # spinner: polished at the tip, darker towards its base among the blade roots
    column(4.4, 5.4, lambda t: (col((196, 197, 200), 0.95 - 0.5 * sm(t)), 245, 215))
    # behind the blades: the next stages, almost black
    column(5.6, 5.9, lambda t: ((26, 26, 28), 120, 60))


# ------------------------------------------------------------------ liveries (liveries.py)
def fus_top(z):
    return _lerp([(r[0], r[1]) for r in S.FUSELAGE], z)


def _supersample(size_px, draw, ss=4):
    """An RGBA image size_px square, drawn by draw(d, n) at ss times the size and shrunk (smooth edges)."""
    n = max(8, int(size_px)) * ss
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    draw(ImageDraw.Draw(im), n)
    return im.resize((n // ss, n // ss), Image.LANCZOS)


def _star(cx, cy, r, points=5, inner=0.42, rot=-math.pi / 2):
    return [(cx + (r if k % 2 == 0 else r * inner) * math.cos(rot + math.pi * k / points),
             cy + (r if k % 2 == 0 else r * inner) * math.sin(rot + math.pi * k / points)) for k in range(2 * points)]


def _crown(d, cx, cy, w, gold, dark):
    """A heraldic crown, w wide, its band's centre at (cx, cy)."""
    h = w * 0.62
    d.polygon([(cx - w / 2, cy), (cx - w * 0.56, cy - h * 0.75), (cx - w * 0.28, cy - h * 0.45), (cx, cy - h),
               (cx + w * 0.28, cy - h * 0.45), (cx + w * 0.56, cy - h * 0.75), (cx + w / 2, cy)], fill=gold, outline=dark,
              width=max(1, int(w * 0.03)))
    d.rectangle([cx - w / 2, cy - h * 0.06, cx + w / 2, cy + h * 0.2], fill=gold, outline=dark, width=max(1, int(w * 0.03)))
    for f in (-0.3, 0.0, 0.3):
        r = w * 0.05
        d.ellipse([cx + f * w - r, cy + h * 0.07 - r, cx + f * w + r, cy + h * 0.07 + r], fill=(170, 30, 40))
    r = w * 0.07
    d.ellipse([cx - r, cy - h - 2 * r, cx + r, cy - h], fill=gold, outline=dark)


def _badge(d, n, inner_fill, ring_fill):
    """The standard RAF badge frame: a ring with the unit's field inside and a crown on top."""
    c = n / 2
    R = n * 0.4
    d.ellipse([c - R, c - R + n * 0.08, c + R, c + R + n * 0.08], fill=ring_fill, outline=(30, 30, 34), width=max(1, n // 90))
    r = R * 0.74
    d.ellipse([c - r, c - r + n * 0.08, c + r, c + r + n * 0.08], fill=inner_fill, outline=(30, 30, 34), width=max(1, n // 120))
    _crown(d, c, c - R + n * 0.06, n * 0.3, LV.COL["gold"], (90, 60, 20))
    return c, c + n * 0.08, r


def emblem_ans(n_px):
    """No. 1 Air Navigation School: eleven white stars on a large blue six-pointed star (the sheet)."""
    def draw(d, n):
        cx, cy, r = _badge(d, n, (240, 240, 236), (150, 176, 200))
        d.polygon(_star(cx, cy, r * 0.92, 6, 0.58), fill=LV.COL["roundel_blue"])
        for k, (fx, fy) in enumerate(((0, -0.5), (-0.2, -0.3), (0.2, -0.3), (-0.35, -0.05), (0, -0.1), (0.35, -0.05),
                                      (-0.2, 0.15), (0.2, 0.15), (0, 0.3), (-0.12, 0.48), (0.12, 0.48))):
            d.polygon(_star(cx + fx * r, cy + fy * r, r * 0.085), fill=(255, 255, 255))
    return draw, n_px


def emblem_caw(n_px):
    """College of Air Warfare: a gold crown pierced by a dark blue arrow, on white edged light blue and black."""
    def draw(d, n):
        c = n / 2
        R = n * 0.46
        d.ellipse([c - R, c - R, c + R, c + R], fill=(20, 20, 22))
        d.ellipse([c - R * 0.93, c - R * 0.93, c + R * 0.93, c + R * 0.93], fill=LV.COL["light_blue"])
        d.ellipse([c - R * 0.82, c - R * 0.82, c + R * 0.82, c + R * 0.82], fill=(244, 244, 240))
        blue = (24, 34, 90)
        d.line([(c, c + R * 0.7), (c, c - R * 0.55)], fill=blue, width=max(2, n // 28))
        d.polygon([(c, c - R * 0.75), (c - R * 0.12, c - R * 0.5), (c + R * 0.12, c - R * 0.5)], fill=blue)
        for k in (0.5, 0.6):
            d.line([(c - R * 0.1, c + R * k + R * 0.08), (c, c + R * k), (c + R * 0.1, c + R * k + R * 0.08)], fill=blue,
                   width=max(1, n // 60))
        _crown(d, c, c + R * 0.18, R * 0.95, LV.COL["gold"], (20, 20, 22))
    return draw, n_px


def emblem_rafc(n_px):
    """RAF College: a shield of light and dark blue, silver and white, with gold lions (the sheet)."""
    def draw(d, n):
        c = n / 2
        w, h = n * 0.36, n * 0.42
        top = c - h * 0.55
        shield = [(c - w, top), (c + w, top), (c + w, top + h * 0.75), (c, top + h * 1.25), (c - w, top + h * 0.75)]
        d.polygon(shield, fill=(250, 250, 248), outline=(30, 30, 34))
        k = 0.86
        inner = [(c + (x - c) * k, top + (y - top) * k + h * 0.05) for x, y in shield]
        d.polygon(inner, fill=(150, 184, 222))
        d.polygon([(c, inner[0][1]), (inner[1][0], inner[1][1]), (inner[2][0], inner[2][1]), (c, inner[3][1])],
                  fill=(28, 44, 104))
        d.line([(inner[0][0], top + h * 0.45), (inner[1][0], top + h * 0.45)], fill=(200, 200, 206), width=max(2, n // 30))
        for fx, fy in ((-0.45, 0.22), (0.45, 0.22), (-0.4, 0.72), (0.4, 0.72)):
            r = w * 0.17
            d.ellipse([c + fx * w - r, top + fy * h - r, c + fx * w + r, top + fy * h + r], fill=LV.COL["gold"])
        sy = top + h * 1.32
        d.rectangle([c - w * 1.25, sy, c + w * 1.25, sy + h * 0.2], fill=(244, 244, 240), outline=(30, 30, 34))
    return draw, n_px


def emblem_sq55(n_px):
    """No. 55 Squadron's disc on the black scheme's fin: white, its figure in light blue
    (walkaround_fanakit 38: an arm and hand grasping a spear, simplified)."""
    def draw(d, n):
        c = n / 2
        R = n * 0.47
        d.ellipse([c - R, c - R, c + R, c + R], fill=(246, 246, 244), outline=(150, 160, 170), width=max(1, n // 60))
        blue = (96, 150, 200)
        w = max(2, n // 16)
        d.line([(c - R * 0.55, c - R * 0.15), (c + R * 0.55, c - R * 0.15)], fill=blue, width=w)        # the spear
        d.polygon([(c + R * 0.7, c - R * 0.15), (c + R * 0.5, c - R * 0.27), (c + R * 0.5, c - R * 0.03)], fill=blue)
        d.line([(c, c - R * 0.15), (c - R * 0.1, c + R * 0.6)], fill=blue, width=w)                    # the arm
        r = R * 0.13
        d.ellipse([c - r, c - R * 0.15 - r, c + r, c - R * 0.15 + r], fill=blue)                     # the hand
    return draw, n_px


EMBLEMS = {"ans": emblem_ans, "caw": emblem_caw, "rafc": emblem_rafc, "sq55": emblem_sq55}


def text_img(s, h_ft, col):
    from PIL import ImageFont
    f = ImageFont.truetype(FONT, max(6, int(h_ft * PPF * 1.38)))
    w = int(f.getlength(s)) + 8
    im = Image.new("RGBA", (w, int(h_ft * PPF * 2) + 4), col + (0,))
    ImageDraw.Draw(im).text((w / 2, im.height / 2), s, font=f, fill=col + (255,), anchor="mm")
    return im


def stamp(P, reg, a, b, img, mat, mirror=False, angle=0.0):
    """Paste an RGBA image (its alpha the mask) centred on (a, b) of a region: mirrored on a flip_a
    region (or when mirror), so it reads from that side, and turned by angle (deg, anticlockwise)."""
    if reg.flip_a != mirror:
        img = img.transpose(Image.FLIP_LEFT_RIGHT)
    if angle:
        img = img.rotate(angle, resample=Image.BICUBIC, expand=True)
    x, y = reg.px(a, b)
    x0, y0 = int(round(x - img.width / 2)), int(round(y - img.height / 2))
    box = (x0, y0, x0 + img.width, y0 + img.height)
    m = img.getchannel("A")
    P.im.paste(img.convert("RGB"), box, m)
    P.f0.paste(mat[0], box, m)
    P.gl.paste(mat[1], box, m)


def _fill(P, reg, pts, name):
    P.fill("polygon", [reg.px(*p) for p in pts], LV.COL[name], LV.MAT[name])


def _clip(pts, a0, a1, b0, b1):
    """A polygon clipped to the rectangle a0..a1, b0..b1 (Sutherland-Hodgman)."""
    def cut(poly, inside, meet):
        out = []
        for i, q in enumerate(poly):
            p_ = poly[i - 1]
            if inside(q):
                if not inside(p_):
                    out.append(meet(p_, q))
                out.append(q)
            elif inside(p_):
                out.append(meet(p_, q))
        return out

    def at_a(v):
        return lambda p_, q: (v, p_[1] + (q[1] - p_[1]) * (v - p_[0]) / ((q[0] - p_[0]) or 1e-9))

    def at_b(v):
        return lambda p_, q: (p_[0] + (q[0] - p_[0]) * (v - p_[1]) / ((q[1] - p_[1]) or 1e-9), v)
    for inside, meet in ((lambda p_: p_[0] >= a0, at_a(a0)), (lambda p_: p_[0] <= a1, at_a(a1)),
                         (lambda p_: p_[1] >= b0, at_b(b0)), (lambda p_: p_[1] <= b1, at_b(b1))):
        pts = cut(pts, inside, meet)
        if not pts:
            break
    return pts


def _fillc(P, reg, pts, name):
    """_fill, clipped to the region (art that runs past a part's edge stays in its own region)."""
    pts = _clip(list(pts), reg.a0, reg.a1, reg.b0, reg.b1)
    if len(pts) >= 3:
        _fill(P, reg, pts, name)


SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def union_flag(P, reg, origin, ua, va, clip=None):
    """The Union Flag drawn on a part: its hoist corner at origin (a, b), ua and va the vectors
    (in a, b) of its length (2 units) and height (1 unit): blue field, white and red saltires, the
    red cross with its white edging.  clip: a polygon (a, b) it is cut to (as well as the region)."""
    def m(u, v):
        return (origin[0] + u * ua[0] + v * va[0], origin[1] + u * ua[1] + v * va[1])

    def put(poly_uv, name):
        pts = [m(u, v) for u, v in poly_uv]
        if clip:
            pts = _clip_poly(pts, clip)
        if len(pts) >= 3:
            _fillc(P, reg, pts, name)

    def bar(p0, p1, w):
        (x0, y0), (x1, y1) = p0, p1
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L * w / 2, (x1 - x0) / L * w / 2
        return [(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)]
    put([(0, 0), (2, 0), (2, 1), (0, 1)], "flag_blue")
    for d in (((0, 0), (2, 1)), ((0, 1), (2, 0))):
        put(bar(*d, 0.2), "white")
        put(bar(*d, 0.067), "ba_red")
    put(bar((0, 0.5), (2, 0.5), 1 / 3), "white")
    put(bar((1, 0), (1, 1), 1 / 3), "white")
    put(bar((0, 0.5), (2, 0.5), 0.2), "ba_red")
    put(bar((1, 0), (1, 1), 0.2), "ba_red")


def _clip_poly(pts, clip):
    """A polygon cut to a convex clip polygon (a, b), its points anticlockwise or clockwise."""
    area = sum(clip[i - 1][0] * clip[i][1] - clip[i][0] * clip[i - 1][1] for i in range(len(clip)))
    sgn = 1 if area > 0 else -1
    for i in range(len(clip)):
        a, b = clip[i - 1], clip[i]
        side = lambda p_: sgn * ((b[0] - a[0]) * (p_[1] - a[1]) - (b[1] - a[1]) * (p_[0] - a[0])) >= 0

        def meet(p_, q):
            d1 = (b[0] - a[0]) * (p_[1] - a[1]) - (b[1] - a[1]) * (p_[0] - a[0])
            d2 = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
            t = d1 / ((d1 - d2) or 1e-9)
            return (p_[0] + t * (q[0] - p_[0]), p_[1] + t * (q[1] - p_[1]))
        out = []
        for k, q in enumerate(pts):
            p_ = pts[k - 1]
            if side(q):
                if not side(p_):
                    out.append(meet(p_, q))
                out.append(q)
            elif side(p_):
                out.append(meet(p_, q))
        pts = out
        if not pts:
            break
    return pts


def paint_fus_side(P, reg, side, L):
    """One side of the fuselage (side -1 port, +1 starboard: its own mirrored region)."""
    from . import cockpit as C
    zs = [i * 0.05 for i in range(int(S.LENGTH / 0.05) + 2)]
    lo = [(z, red_low(z)) for z in zs]
    top_edge = [(z, _smooth(ANTIGLARE_LOW, z) if z <= ANTIGLARE_LOW[-1][0] else _lerp(RED_TOP, z)) for z in zs]
    P.fill("rectangle", reg.box(), *_c({"training": "white", "initial": "aluminium", "black": "gloss_black",
                                        "civil": L["body"]}[L["scheme"]]))
    if L["scheme"] == "civil":
        # a civil scheme (liveries.py): the belly below its boundary, then the cheat lines and
        # other bands, each a polygon in (z, y)
        if L["belly"]:
            col, edge = L["belly"]
            _fillc(P, reg, list(edge) + [(edge[-1][0], -3.4), (edge[0][0], -3.4)], col)
        for col, poly in L["bands"]:
            _fillc(P, reg, poly, col)
    elif L["scheme"] == "black":
        # the white roof: from the windscreen's head to the fin, its lower edge half a foot down
        # the fuselage's side from the top (walkaround_fanakit 16, xs709_16)
        roof = [(z, max(2.2, fus_top(z) - 0.5)) for z in zs if 7.25 <= z <= 40.6]
        _fill(P, reg, roof + [(z, 3.4) for z, _ in roof][::-1], "white")
    elif L["scheme"] == "initial":
        # painted aluminium; light grey lower fuselage aft of the dayglo band, a white roof fairing
        # along the top, and the dayglo band aft of the white radome as far as the flight deck's rear
        aft = [(z, y) for z, y in lo if z >= 9.7]
        _fill(P, reg, aft + [(z, -3.4) for z, _ in aft][::-1], "lag")
        roof = [(z, fus_top(z) - 0.45) for z in zs if 10.0 <= z <= 40.5]
        _fill(P, reg, roof + [(z, 3.4) for z, _ in roof][::-1], "white")
        band = [(z, y) for z, y in top_edge if 2.3 <= z <= 9.7]
        _fill(P, reg, band + [(9.7, -3.4), (2.3, -3.4)], "dayglo")
    else:                                   # training
        _fill(P, reg, lo + [(z, -3.4) for z in zs][::-1], "lag")
        _fill(P, reg, top_edge + lo[::-1], "red")
        if L["grey_stripe"]:
            st = [(z, y) for z, y in top_edge if z >= 7.6]
            _fill(P, reg, st + [(z, y - 0.32) for z, y in st][::-1], "lag")
    z0 = 0.0
    if L["radome"]:
        z0 = 2.3
        _fill(P, reg, [(0.0, 3.4), (z0, 3.4), (z0, -3.4), (0.0, -3.4)], L["radome"])
    # the anti-glare panel: over the nose and back under the windscreen to its rear corner
    # (xs726_11), no higher than the windscreen's head (the roof behind it is white)
    nose = [(z, _smooth(ANTIGLARE_LOW, z)) for z in zs if z0 <= z <= ANTIGLARE_LOW[-1][0]]
    if L["antiglare"]:
        P.poly(reg, [(z0, 2.14), (ANTIGLARE_LOW[-1][0], 2.14)] + nose[::-1] + ([(0.0, -1.95)] if not z0 else []),
               SW_COL["black"], ANTIGLARE)
    if L["code_nose"]:
        P.text(reg, 5.0, -0.8, L["code_nose"], 0.75, SW_COL["white"])
    if L["roundels"]:
        P.roundel(reg, 9.95, -0.55, 0.92)
    if L["scheme"] == "initial":
        P.text(reg, 38.7, 0.0, L["serial"], 0.5, SW_COL["black"])           # aft of the jet pipes
    for t in L["titles"]:
        s_, z, y, h = t[:4]
        col = LV.COL[t[4]] if len(t) > 4 else SW_COL["black"]
        P.text(reg, z, y, s_, h, col, font=t[5] if len(t) > 5 else None)
    for kind, z, y, size, sides in L["emblems"]:
        if sides == "both" or side < 0:
            draw, n = EMBLEMS[kind](size * PPF)
            stamp(P, reg, z, y, _supersample(n, draw), LV.MAT["white"])
    if L["star_panel"]:
        za, zb, ya, yb = L["star_panel"]
        _fill(P, reg, [(za, ya), (zb, ya), (zb, yb), (za, yb)], "light_blue")
        for k in range(5):
            cx, cy = reg.px(za + (zb - za) * (k + 0.5) / 5, (ya + yb) / 2)
            P.fill("polygon", _star(cx, cy, 0.13 * PPF), (255, 255, 255), LV.MAT["white"])
    cx, cy = reg.px(10.4, 1.15)                                                  # first-aid cross
    c = 0.09 * PPF
    for bx in ([cx - c, cy - 3 * c, cx + c, cy + 3 * c], [cx - 3 * c, cy - c, cx + 3 * c, cy + c]):
        P.fill("rectangle", bx, (200, 30, 34), PBR["red"])
    # cabin windows: real holes (fuselage()); round each a dark rubber seal, its groove in the
    # height map
    for z in S.CABIN_WINDOWS_Z:
        ring = lambda g: [reg.px(z + dz, S.CABIN_WINDOW_Y + dy) for dz, dy in
                          (S.cabin_window(2 * math.pi * k / 64, g) for k in range(64))]
        P.fill("polygon", ring(0.05), (38, 40, 42), (10, 120))
        P.dh.polygon(ring(0.08), outline=100)
    pane = [C.dev_to3(u, y, -1)[0] for u, y in C.rounded_pts(C.fwd_poly()[0], C.GLASS_FWD_R)]
    P.fill("polygon", [reg.px(p[2], p[1]) for p in pane], SW_COL["glass"], PBR["glass"])
    for name in ("p2", "p3"):
        P.fill("polygon", [reg.px(*p) for p in C.rounded_outline(name)], SW_COL["glass"], PBR["glass"])
    # panel lines and rivet rows
    for z in (2.3, 9.7, 14.2, 18.9, 22.7, 27.05, 30.5, 34.06, 37.0, 40.6):                  # frames
        x, _ = reg.px(z, 0)
        P.groove([(x, reg.y0), (x, reg.y0 + reg.h)], 1.2)
        P.rivets((x + 3 * K, reg.y0), (x + 3 * K, reg.y0 + reg.h))
        P.rivets((x - 3 * K, reg.y0), (x - 3 * K, reg.y0 + reg.h))
    for y in (2.2, -0.9, -2.4):                                                             # stringer laps
        p0, p1 = reg.px(2.3, y), reg.px(40.6, y)
        P.groove([p0, p1], 1.0)
        P.rivets(p0, p1, 0.15)
    _grime(P, reg.box(), 1 if side < 0 else 11, 8)
    xa, xb = sorted((reg.px(12, 0)[0], reg.px(34, 0)[0]))
    _grime(P, [xa, reg.px(0, -1.6)[1], xb, reg.box()[3]], 2 if side < 0 else 12, 22, streak=True)   # belly


def _c(name):
    return LV.COL[name], LV.MAT[name]


SPEEDBIRD = [(1.0, 0.56), (0.83, 0.63), (0.6, 0.66), (0.38, 0.72), (0.12, 0.95), (0.0, 0.98), (0.2, 0.74),
             (0.06, 0.62), (0.3, 0.6), (0.14, 0.34), (0.24, 0.33), (0.46, 0.53), (0.72, 0.53)]
# the Speedbird in unit coordinates (x forward, y up): beak, head and back, the swept-back upper
# wing tip, the lower wing; a stylised outline, not a copy of the artwork


def paint_civil_fin(P, reg, L, le_z, hinge_z, fin_chord):
    """A civil scheme's fin (liveries.py: fin = dict(colour, art, reg)): its colour, its art and
    the registration.  The fin's art is placed by fin-relative coordinates: f along the chord from
    the leading edge (0) to the trailing edge (1), y up the fin."""
    F = L["fin"]
    P.fill("rectangle", reg.box(), *_c(F["colour"]))
    te = lambda y: le_z(y) + fin_chord(y)
    at = lambda f, y: (le_z(y) + f * fin_chord(y), y)
    art = F.get("art")
    if art == "speedbird":
        # gold, over the fin's upper middle, facing forward
        cy, h = 5.2, 3.2
        f0, f1 = 0.04, 0.96
        pts = []
        for u, v in SPEEDBIRD:
            y = cy - h / 2 + v * h
            pts.append(at(f1 - u * (f1 - f0), y))
        _fillc(P, reg, pts, "boac_gold")
    elif art == "negus":
        # the fin's top cut on a diagonal, above it a section of the Union Flag (the Negus scheme)
        cut = [at(-0.3, 5.6), at(1.3, 7.2), at(1.3, 10.5), at(-0.3, 10.5)]
        union_flag(P, reg, at(-0.2, 5.4), (fin_chord(7.0) * 0.8, 0.0), (0.0, 3.6), clip=cut)
    elif art == "landor":
        # the Landor scheme's tail: midnight blue above, the quartered flag's red and pearl
        # sweeping up the fin's lower part, and a small crest near the top
        sweep = [at(-0.3, 2.0), at(1.3, 2.0), at(1.3, 3.6), at(-0.3, 6.2)]
        _fillc(P, reg, sweep, "pearl")
        for (fa, fb, ya, yb), col in (((-0.3, 1.3, 3.1, 4.3), "ba_red"), ((-0.3, 1.3, 4.0, 4.6), "pearl")):
            _fillc(P, reg, [at(fa, ya), at(fb, ya - 0.9), at(fb, yb - 0.9), at(fa, yb)], col)
        cx, cy = at(0.45, 8.0)
        for ra, rb, col in ((0.45, 0.55, "boac_gold"), (0.33, 0.42, "midnight")):
            (x0, y0), (x1, y1) = reg.px(cx - ra, cy - rb), reg.px(cx + ra, cy + rb)
            P.fill("ellipse", [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], LV.COL[col], LV.MAT[col])
    if F.get("reg"):
        text, y, h, col = F["reg"]
        P.text(reg, (le_z(y) + hinge_z(y)) / 2 + 0.1, y, text, h, LV.COL[col], font=F.get("reg_font"))
    for t in F.get("titles", ()):
        text, y, h, col = t[:4]
        P.text(reg, (le_z(y) + hinge_z(y)) / 2 + 0.1, y, text, h, LV.COL[col], font=t[4] if len(t) > 4 else None)
    if F.get("rudder"):                # the rudder alone in another finish (G-ARYA: bare metal)
        ys = [S.FIN_ROOT_Y - 0.6, S.HSTAB_Y - 0.5]
        _fill(P, reg, [(hinge_z(ys[0]), ys[0]), (hinge_z(ys[0]) + 4, ys[0]), (hinge_z(ys[1]) + 4, ys[1]),
                       (hinge_z(ys[1]), ys[1])], F["rudder"])
    # (with metal_trim, the rudder's polished metal is painted after, as for every scheme)


def paint(path, nml_path, L=None, lit=True):
    L = L or LV.LIVERIES[0]
    P = Paint()
    d = P.d
    WHITE = SW_COL["white"]

    # ---- fuselage: each side its own region (titles, serials and emblems read from both sides)
    paint_fus_side(P, R_FUS, -1, L)
    paint_fus_side(P, R_FUS_S, 1, L)
    # the emergency hatch (starboard): an arched outline, its window (a hole, fuselage()) and
    # EMERGENCY EXIT stencilled below
    hz0, hz1 = S.HATCH_Z
    hy0, hy1 = S.HATCH_Y
    r = (hz1 - hz0) / 2
    arch = [(hz0, hy0), (hz1, hy0)] + [((hz0 + hz1) / 2 + r * math.cos(math.pi * k / 24), hy1 - r + r * math.sin(math.pi * k / 24))
                                       for k in range(25)]
    P.dh.polygon([R_FUS_S.px(a, b) for a, b in arch], outline=92)
    P.text(R_FUS_S, (hz0 + hz1) / 2, hy0 - 0.12, "EMERGENCY EXIT", 0.13, (228, 168, 24))
    P.text(R_FUS_S, (hz0 + hz1) / 2, hy0 - 0.3, "PRESS BUTTON", 0.09, (228, 168, 24))
    # the entry door (port): no window, but a round flush handle a little below its middle, TURN
    # AND PUSH TO OPEN under it (xs726_11; fanakit 33)
    dz = (S.DOOR_Z[0] + S.DOOR_Z[1]) / 2
    # its seam: a fine groove round the outline (fanakit 33 shows it plainly)
    dyc = (S.DOOR_Y[0] + S.DOOR_Y[1]) / 2
    seam = [R_FUS.px(dz + a, dyc + b) for a, b in (S.door_outline(2 * math.pi * k / 160) for k in range(160))]
    P.groove(seam + seam[:1], 1.3)
    hx, hy = R_FUS.px(dz, DOOR_HANDLE_Y)
    for rr, col in ((0.24, (150, 22, 28)), (0.215, (120, 18, 22)), (0.13, (95, 14, 18)), (0.035, (60, 60, 62))):
        R = rr * PPF
        P.fill("ellipse", [hx - R, hy - R, hx + R, hy + R], col, PBR["red"])
    R = 0.24 * PPF
    P.dh.ellipse([hx - R, hy - R, hx + R, hy + R], outline=95, width=max(1, int(2 * K)))
    R = 0.2 * PPF
    P.dh.ellipse([hx - R, hy - R, hx + R, hy + R], fill=112)
    P.fill("rectangle", [hx - 0.15 * PPF, hy - 0.025 * PPF, hx + 0.15 * PPF, hy + 0.025 * PPF], (70, 70, 72), PBR["red"])
    P.text(R_FUS, dz, DOOR_HANDLE_Y - 0.38, "TURN AND PUSH", 0.1, (228, 168, 24))
    P.text(R_FUS, dz, DOOR_HANDLE_Y - 0.55, "TO OPEN", 0.1, (228, 168, 24))

    # ---- fin (port side, then starboard)
    def le_z(y):
        return S.FIN_ROOT_LE_Z + (y - S.FIN_ROOT_Y) / (S.FIN_TIP_Y - S.FIN_ROOT_Y) * (S.FIN_TIP_LE_Z - S.FIN_ROOT_LE_Z)

    def fin_chord(y):
        f = (y - S.FIN_ROOT_Y) / (S.FIN_TIP_Y - S.FIN_ROOT_Y)
        return S.FIN_ROOT_CHORD + f * (S.FIN_TIP_CHORD - S.FIN_ROOT_CHORD)

    def hinge_z(y):
        return le_z(y) + 0.68 * fin_chord(y)

    def band(reg, y0, y1, name, z1=None):
        z1 = z1 or hinge_z
        _fill(P, reg, [(le_z(y0) - 1, y0), (z1(y0), y0), (z1(y1), y1), (le_z(y1) - 1, y1)], name)

    for reg in (R_FIN, R_FIN_S):
        if L["scheme"] == "civil":
            paint_civil_fin(P, reg, L, le_z, hinge_z, fin_chord)
        elif L["scheme"] == "initial":
            # dayglo orange, the fin flash's bars upright near the top
            P.fill("rectangle", reg.box(), *_c("dayglo"))
            zc = (le_z(7.0) + hinge_z(7.0)) / 2 + 0.2
            for k, col in enumerate(("red", "white", "roundel_blue")):
                za = zc - 0.75 + 0.5 * k
                _fill(P, reg, [(za, 6.2), (za + 0.5, 6.2), (za + 0.5, 7.2), (za, 7.2)], col)
        elif L["scheme"] == "black":
            # black; the flash, white code and serial; the squadron's disc above the tailplane
            P.fill("rectangle", reg.box(), *_c("gloss_black"))
            f0, f1 = 6.0, 7.3
            span = [le_z(f0) - 1.0, hinge_z(f0)]
            wd = (span[1] - span[0]) / 3.0
            sweep = (le_z(f1) - le_z(f0))
            for k, col in enumerate(("red", "white", "roundel_blue")):
                za, zb = span[0] + k * wd, span[0] + (k + 1) * wd
                _fill(P, reg, [(za, f0), (zb, f0), (zb + sweep, f1), (za + sweep, f1)], col)
            if L["code_fin"]:
                P.text(reg, (le_z(5.4) + hinge_z(5.4)) / 2 + 0.1, 5.4, L["code_fin"], 0.7, WHITE)
            P.text(reg, (le_z(4.1) + hinge_z(4.1)) / 2 + 0.3, 4.1, L["serial"], 0.62, WHITE)
            if L["fin_badge"]:
                yb = (S.HSTAB_Y + S.FIN_TIP_Y) / 2 + 0.15
                draw, n = EMBLEMS[L["fin_badge"]](0.95 * PPF)
                stamp(P, reg, le_z(yb) + 0.5 * fin_chord(yb), yb, _supersample(n, draw), LV.MAT["white"])
        else:
            P.fill("rectangle", reg.box(), *_c("white"))
            if L["fin_base"]:
                base, edge = L["fin_base"]
                band(reg, 1.5, 4.75, base, lambda y: le_z(y) + 1.2 * fin_chord(y))
                band(reg, 4.75, 4.85, edge, lambda y: le_z(y) + 1.2 * fin_chord(y))
            band(reg, 5.0, 6.25, "red")                    # the code panel
            # the flash: red forward, white, blue aft, its edges parallel to the leading edge
            f0, f1 = 6.25, 7.4
            span = [le_z(f0) - 1.0, hinge_z(f0)]
            wd = (span[1] - span[0]) / 3.0
            sweep = (le_z(f1) - le_z(f0))
            for k, col in enumerate(("red", "white", "roundel_blue")):
                za = span[0] + k * wd
                zb = span[0] + (k + 1) * wd
                _fill(P, reg, [(za, f0), (zb, f0), (zb + sweep, f1), (za + sweep, f1)], col)
            if L["fin_top_red"]:
                band(reg, S.HSTAB_Y + 0.35, 10.0, "red", lambda y: le_z(y) + 1.2 * fin_chord(y))
            if L["code_fin"]:
                P.text(reg, (le_z(5.62) + hinge_z(5.62)) / 2, 5.62, L["code_fin"], 0.8, WHITE)
            P.text(reg, (le_z(4.1) + hinge_z(4.1)) / 2 + 0.3, 4.1, L["serial"], 0.62, SW_COL["black"])
        if L["metal_trim"]:                # the rudder, polished metal
            ys = [S.FIN_ROOT_Y - 0.6, S.HSTAB_Y - 0.5]
            _fill(P, reg, [(hinge_z(ys[0]), ys[0]), (hinge_z(ys[0]) + 4, ys[0]), (hinge_z(ys[1]) + 4, ys[1]),
                           (hinge_z(ys[1]), ys[1])], "metal")
        if L["metal_trim"] or L["metal_le"]:     # the leading edge
            _fill(P, reg, [(le_z(1.5) - 1, 1.5), (le_z(1.5) + 0.06 * fin_chord(1.5), 1.5),
                           (le_z(10.0) + 0.06 * fin_chord(10.0), 10.0), (le_z(10.0) - 1, 10.0)], "metal")
        for y in (3.2, 5.0, 6.9, 8.6):
            P.groove([reg.px(le_z(y), y), reg.px(hinge_z(y) - 0.15, y)], 1.0)
        _grime(P, reg.box(), 3, 6)

    # ---- nacelle: white crown, red below (aluminium in 1965), the jet pipe bare steel
    if L["scheme"] == "civil":
        top, low = L["nacelle"]
        P.fill("rectangle", R_NAC.box(), *_c(low))
        P.fill("rectangle", [R_NAC.x0, R_NAC.y0, R_NAC.x0 + R_NAC.w, R_NAC.px(0, 0.35)[1]], *_c(top))
    elif L["scheme"] in ("initial", "black"):
        P.fill("rectangle", R_NAC.box(), *_c("aluminium" if L["scheme"] == "initial" else "gloss_black"))
    else:
        P.fill("rectangle", R_NAC.box(), *_c("red"))
        P.fill("rectangle", [R_NAC.x0, R_NAC.y0, R_NAC.x0 + R_NAC.w, R_NAC.px(0, 0.35)[1]], *_c("white"))
    if L["metal_trim"]:
        P.fill("rectangle", [R_NAC.px(31.4, 0)[0], R_NAC.y0, R_NAC.px(33.0, 0)[0], R_NAC.y0 + R_NAC.h], *_c("metal"))
    # the jet pipe: unpainted stainless steel (the user), polished and fully metallic forward,
    # heat-tinted aft through straw and bronze to blue, sooty and dull at the nozzle; fine
    # brushing marks run along it and two circumferential welds cross it
    import random
    rnd = random.Random(7)
    xs = R_NAC.px(33.0, 0)[0]
    x1 = R_NAC.x0 + R_NAC.w
    ya, yb = R_NAC.y0, R_NAC.y0 + R_NAC.h
    tint = [(0.0, (204, 202, 198)), (0.35, (198, 190, 172)), (0.6, (184, 158, 118)), (0.78, (150, 116, 92)),
            (0.9, (104, 104, 124)), (0.97, (78, 74, 70)), (1.0, (52, 50, 48))]

    def tint_at(f):
        for (f0, c0), (f1, c1) in zip(tint, tint[1:]):
            if f <= f1:
                t = (f - f0) / (f1 - f0)
                return tuple(int(a + t * (b - a)) for a, b in zip(c0, c1))
        return tint[-1][1]
    for i in range(int(x1 - xs) + 1):
        f = i / max(1, x1 - xs)
        d.line([(xs + i, ya), (xs + i, yb)], fill=tint_at(f))
        P.df.line([(xs + i, ya), (xs + i, yb)], fill=255)
        P.dg.line([(xs + i, ya), (xs + i, yb)], fill=int(222 - 40 * max(0.0, f - 0.75) / 0.25))
    for _ in range(int((yb - ya) / (1.5 * K))):           # brushing: streaks along the pipe
        y = rnd.uniform(ya, yb)
        xa = rnd.uniform(xs, x1)
        xb = min(x1, xa + rnd.uniform(0.3, 2.5) * PPF)
        dv = rnd.randint(-10, 10)
        c = tint_at((xa - xs) / max(1, x1 - xs))
        d.line([(xa, y), (xb, y)], fill=tuple(max(0, min(255, v + dv)) for v in c), width=max(1, K // 2))
        P.dg.line([(xa, y), (xb, y)], fill=200 + rnd.randint(-25, 15), width=max(1, K // 2))
    for z in (34.1, 36.3):                                # welds: a raised bead, darker
        x, _ = R_NAC.px(z, 0)
        d.rectangle([x - 2 * K, ya, x + 2 * K, yb], fill=(120, 108, 96))
        P.dg.rectangle([x - 2 * K, ya, x + 2 * K, yb], fill=150)
        P.dh.rectangle([x - 1.5 * K, ya, x + 1.5 * K, yb], fill=170)
    for z in (26.75, 28.6, 33.0, 35.2):
        x, _ = R_NAC.px(z, 0)
        P.groove([(x, R_NAC.y0), (x, R_NAC.y0 + R_NAC.h)], 1.6)
        P.rivets((x + 4 * K, R_NAC.y0), (x + 4 * K, R_NAC.y0 + R_NAC.h), 0.1)
    P.groove([R_NAC.px(26.75, 0.35), R_NAC.px(33.0, 0.35)], 1.4)       # cowl split
    # the intake lip: a polished bare-metal ring round the leading edge (dominie_port_engine)
    lx0, lx1 = R_NAC.px(S.NACELLE_Z0 - 0.1, 0)[0], R_NAC.px(S.NACELLE_Z0 + 0.32, 0)[0]
    P.fill("rectangle", [R_NAC.x0, R_NAC.y0, lx1, R_NAC.y0 + R_NAC.h], (206, 208, 212), (250, 225))
    if L["scheme"] == "black":                                       # red intake lips (xs709_15)
        P.fill("rectangle", [R_NAC.x0, R_NAC.y0, lx1, R_NAC.y0 + R_NAC.h], *_c("red"))
    P.groove([(lx1, R_NAC.y0), (lx1, R_NAC.y0 + R_NAC.h)], 1.2)
    for z in (28.0, 29.7, 31.4):                                     # yellow latch marks
        x, y = R_NAC.px(z, 0.15)
        P.fill("rectangle", [x - 2 * K, y - 9 * K, x + 2 * K, y + 9 * K], (230, 190, 30), PBR["red"])


    # ---- tailplane and wings (light aircraft grey above and below; the user); roundels, and the
    # liveries' polished trim, dayglo panels (1965) and serials under the wings
    P.fill("rectangle", R_HST.box(), *_c(L["tail"]))

    def hst_le(x):
        f = x / S.HSTAB_SEMISPAN
        return S.HSTAB_LE_Z0 + f * (S.HSTAB_LE_Z_TIP - S.HSTAB_LE_Z0), S.HSTAB_ROOT_CHORD + f * (S.HSTAB_TIP_CHORD - S.HSTAB_ROOT_CHORD)

    def chord_poly(reg, xs, f0, f1, name, le=None):
        le = le or (lambda x: (S.wing_le_z(x), S.wing_chord(x)))
        pts = [(x, le(x)[0] + f0 * le(x)[1]) for x in xs] + [(x, le(x)[0] + f1 * le(x)[1]) for x in xs[::-1]]
        _fill(P, reg, pts, name)

    if L["metal_trim"]:
        chord_poly(R_HST, [0.35, S.HSTAB_SEMISPAN], 0.62, 1.05, "metal", hst_le)       # elevators
    if L["metal_trim"] or L["metal_le"]:
        chord_poly(R_HST, [0.0, S.HSTAB_SEMISPAN], -0.1, 0.07, "metal", hst_le)        # leading edge
    P.groove([R_HST.px(0, S.HSTAB_LE_Z0 + 0.62 * S.HSTAB_ROOT_CHORD),
              R_HST.px(10, S.HSTAB_LE_Z_TIP + 0.62 * S.HSTAB_TIP_CHORD)], 1.6)
    tip = S.SPAN / 2
    base = L["wing"] or ("aluminium" if L["scheme"] == "initial" else "lag")
    for reg in (R_WTOP, R_WBOT, R_WBOT_S):
        P.fill("rectangle", reg.box(), *_c(base))
        if L["scheme"] == "initial":            # the dayglo outer panels
            chord_poly(reg, [17.0, S.AILERON_OUTER_X], -0.1, 0.75, "dayglo")
            chord_poly(reg, [S.AILERON_OUTER_X, tip + 0.3], -0.1, 1.1, "dayglo")
        if L["metal_trim"]:
            chord_poly(reg, [S.FLAP_OUTER_X, S.AILERON_OUTER_X], 0.75, 1.1, "metal")     # ailerons
            if L["scheme"] == "initial":
                chord_poly(reg, [0.0, S.FLAP_OUTER_X], 0.72, 1.1, "metal")               # flaps
        if L["metal_trim"] or L["metal_le"]:
            chord_poly(reg, [0.0, 6.0, 12.0, 18.0, tip + 0.3], -0.1, 0.07, "metal")      # leading edge
        for xa, xb, frac in ((S.WING_ROOT_X, S.FLAP_OUTER_X, 0.72), (S.FLAP_OUTER_X, S.AILERON_OUTER_X, 0.75)):
            pa = reg.px(xa, S.wing_le_z(xa) + frac * S.wing_chord(xa))
            pb = reg.px(xb, S.wing_le_z(xb) + frac * S.wing_chord(xb))
            P.groove([pa, pb], 1.6)
        for frac in (0.15, 0.65):                                    # spars: rivet rows
            P.rivets(reg.px(S.WING_ROOT_X, S.wing_le_z(S.WING_ROOT_X) + frac * S.wing_chord(S.WING_ROOT_X)),
                     reg.px(tip - 0.3, S.wing_le_z(tip - 0.3) + frac * S.wing_chord(tip - 0.3)), 0.14)
        for x in (5.0, 8.5, 12.0, 15.5, 19.0):                       # skin joints
            P.groove([reg.px(x, S.wing_le_z(x) + 0.05 * S.wing_chord(x)), reg.px(x, S.wing_le_z(x) + 0.7 * S.wing_chord(x))], 1.0)
        under = reg is not R_WTOP
        xr = 20.0 if (under and L["underwing_serial"]) else 16.5
        if L["roundels"]:
            P.roundel(reg, xr, S.wing_le_z(xr) + 0.45 * S.wing_chord(xr), 1.25 if xr < 18 else 1.0)
        if under and L["underwing_serial"]:
            # along the span, its letters' feet aft under the starboard wing and forward under the
            # port, the first letter outboard on each (the sheets' lower views)
            xc = 11.0
            ch = S.wing_chord(xc)
            slope = (S.wing_le_z(xc + 1) + 0.45 * S.wing_chord(xc + 1)) - (S.wing_le_z(xc) + 0.45 * ch)
            ang = -math.degrees(math.atan(slope))
            img = text_img(L["serial"], 0.36 * ch, SW_COL["black"])
            if reg is R_WBOT:
                stamp(P, reg, xc, S.wing_le_z(xc) + 0.45 * ch, img, LV.MAT["black"], angle=ang + 180)
            else:
                stamp(P, reg, xc, S.wing_le_z(xc) + 0.45 * ch, img, LV.MAT["black"], mirror=True, angle=ang)
        _grime(P, reg.box(), {R_WTOP: 4, R_WBOT: 5, R_WBOT_S: 15}[reg], 12 if under else 7, streak=under)
    # lower airbrake plates: grey, a row of large lightening holes (fanakit 22, 29)
    paint_intake(P)
    P.fill("rectangle", R_PERF.box(), (60, 62, 66), PBR["dark"])
    for i in range(int(8.0 / 0.42)):
        a = 0.3 + i * 0.42
        cx, cy = R_PERF.px(a, 0.6)
        r = 0.13 * PPF
        P.fill("ellipse", [cx - r, cy - r, cx + r, cy + r], (14, 14, 16), (10, 20))
        P.dh.ellipse([cx - r - 2 * K, cy - r - 2 * K, cx + r + 2 * K, cy + r + 2 * K], outline=150, width=2 * K)
    # the lamp windows' frames (lamp_window): a riveted metal band round each opening, on the
    # lower surface aft of it and on the upper along its top edge (fanakit 25, 28)
    for x0, x1, ft, fb, kind in LAMP_WINDOWS:
        fw = 0.09 if kind == "landing" else 0.05          # ft wide
        for reg, f_edge in ((R_WBOT, fb), (R_WBOT_S, fb), (R_WTOP, ft)):
            zb = lambda x, f=f_edge: S.wing_le_z(x) + f * S.wing_chord(x)
            le = lambda x: S.wing_le_z(x) - 0.05
            outer = [(x0 - fw, le(x0 - fw)), (x1 + fw, le(x1 + fw)), (x1 + fw, zb(x1 + fw) + fw), (x0 - fw, zb(x0 - fw) + fw)]
            inner = [(x0, le(x0)), (x1, le(x1)), (x1, zb(x1)), (x0, zb(x0))]
            P.poly(reg, outer, "metal")
            P.poly(reg, inner, "dark")
            P.dh.polygon([reg.px(*q) for q in outer], outline=96)
            pa, pb = reg.px(x0 - fw / 2, zb(x0) + fw / 2), reg.px(x1 + fw / 2, zb(x1) + fw / 2)
            P.rivets(pa, pb, 0.1)
            for xe in (x0 - fw / 2, x1 + fw / 2):
                P.rivets(reg.px(xe, le(xe) + 0.05), reg.px(xe, zb(xe) + fw / 2), 0.1)

    for name, k in SWATCH.items():
        P.fill("rectangle", [k * 80 * K, 1400 * K, (k * 80 + 79) * K, 1479 * K], SW_COL[name], PBR[name])
    P.im.save(path)
    P.normal(nml_path)
    if lit:
        window_glow(path.replace(".png", "_LIT.png"))


CABIN_GLOW_DREF = "sim/cockpit2/switches/instrument_brightness_ratio[9]"     # the cabin lights (cabin.py)


def window_glow(path):
    """The lit texture: the cabin's light falling through each window onto the wing's upper
    surface, a soft warm patch outboard and below it (a light map: X-Plane's spill lights pass
    through walls and lit the whole wing and the ground, the user).  Both wings share R_WTOP."""
    from PIL import ImageFilter
    mask = Image.new("L", (TEX, TEX_H), 0)
    md = ImageDraw.Draw(mask)
    for zc in S.CABIN_WINDOWS_Z:
        # the window (y 1.03, the skin at x 3.17) shines out and down onto the wing (y about
        # -2.4): its patch centred near x 5, spread outward, as wide as the window and a little aft
        for k in range(6):
            x0, x1 = 3.3 + 0.25 * k, 7.4 - 0.45 * k
            w = 0.38 + 0.03 * k
            box = [*R_WTOP.px(x0, zc + 0.15 - w), *R_WTOP.px(x1, zc + 0.15 + w)]
            md.ellipse([min(box[0], box[2]), min(box[1], box[3]), max(box[0], box[2]), max(box[1], box[3])],
                       fill=18 + 12 * k)
    mask = mask.filter(ImageFilter.GaussianBlur(18 * K))
    lit = Image.merge("RGB", [mask.point(lambda v, f=f: int(v * f)) for f in (1.0, 0.86, 0.62)])
    lit.save(path)


# ------------------------------------------------------------------ geometry helpers
def spline(stations, n):
    """Catmull-Rom resample of (z, a, b, c) rows, n points, denser where stations are dense."""
    out = []
    m = len(stations)
    for k in range(n):
        t = k / (n - 1) * (m - 1)
        i = min(int(t), m - 2)
        f = t - i
        p0, p1, p2, p3 = stations[max(i - 1, 0)], stations[i], stations[i + 1], stations[min(i + 2, m - 1)]
        row = []
        for c in range(4):
            a = 2 * p1[c]
            b = p2[c] - p0[c]
            cc = 2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]
            dd = -p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]
            v = 0.5 * (a + b * f + cc * f * f + dd * f * f * f)
            lo, hi = min(p1[c], p2[c]), max(p1[c], p2[c])
            row.append(min(max(v, lo), hi))     # no overshoot
        out.append(tuple(row))
    return out


def thickness(c, t):
    """NACA 4-digit half thickness at chord fraction c (closed trailing edge)."""
    return 5 * t * (0.2969 * math.sqrt(c) - 0.1260 * c - 0.3516 * c ** 2 + 0.2843 * c ** 3 - 0.1036 * c ** 4)


def cosine(n, c0=0.0, c1=1.0):
    return [c0 + (c1 - c0) * 0.5 * (1 - math.cos(math.pi * k / (n - 1))) for k in range(n)]


def surface(m, stations, fracs, t_of, uv_top, uv_bot, camber=0.0, keep_t=None, keep_b=None):
    """Upper and lower skins of a lifting surface between chord fractions `fracs`.
    stations: list of (le_point, chord_vector, up_vector, tc).  keep_t / keep_b(p): whether the
    upper / lower skin's quad centred at p is drawn (the lamp windows' openings)."""
    top, bot = [], []
    for le, chord, up, tc in stations:
        c_len = math.sqrt(sum(v * v for v in chord))
        rt, rb = [], []
        for c in fracs:
            base = add(le, mul(chord, c))
            cam = camber * 4 * c * (1 - c)
            h = thickness(c, tc)
            rt.append(add(base, mul(up, (cam + h) * c_len)))
            rb.append(add(base, mul(up, (cam - h) * c_len)))
        top.append(rt)
        bot.append(rb)
    up0 = stations[0][2]
    m.grid(top, lambda i, j, p: uv_top(p), out_hint=lambda c: up0, keep=keep_t)
    m.grid(bot, lambda i, j, p: uv_bot(p), out_hint=lambda c: mul(up0, -1), keep=keep_b)
    return top, bot


def cap(m, top_row, bot_row, uv, outward):
    """Close an open end (tip or cut) between a top and bottom row of points."""
    n = norm(outward)
    for k in range(len(top_row) - 1):
        quad = [top_row[k], top_row[k + 1], bot_row[k + 1], bot_row[k]]
        if sum(cross(sub(quad[1], quad[0]), sub(quad[2], quad[0]))[i] * n[i] for i in range(3)) < 0:
            quad.reverse()
        m.poly(quad, [uv(p) for p in quad], n)


# ------------------------------------------------------------------ parts
def fuselage():
    """The fuselage skin.  Round the flight deck it is exactly the cockpit's outer skin (its
    straight-line sections, flattened onto the windscreen and side windows: cockpit.flat_point),
    blending to the smooth spline loft fore and aft, and it is cut open along the panes' own
    outlines (cockpit.glass_field), so the frames, glass and flight deck show from outside."""
    m = Mesh()
    rows = spline(S.FUSELAGE, 46)
    from . import cockpit as C
    # finer rows round the flight deck, interpolated between the spline's
    fine = []
    for r0, r1 in zip(rows, rows[1:]):
        fine.append(r0)
        if 2.0 < r1[0] and r0[0] < 12.5:
            n = max(1, int((r1[0] - r0[0]) / 0.06))
            for i in range(1, n):
                f = i / n
                fine.append(tuple(a + f * (b - a) for a, b in zip(r0, r1)))
    fine.append(rows[-1])
    nseg = 240
    fine.sort()
    ths = [2 * math.pi * j / nseg for j in range(nseg + 1)]
    dth = 2 * math.pi / nseg

    def sect_at(z):
        for r0, r1 in zip(fine, fine[1:]):
            if r0[0] <= z <= r1[0]:
                f = (z - r0[0]) / max(1e-9, r1[0] - r0[0])
                return tuple(u + f * (v - u) for u, v in zip(r0, r1))

    # the cabin windows are holes, each in its own patch of skin: a rectangle in (z, th) on
    # grid lines, filled by rings from the window's outline out to the rectangle's border, so the
    # outline is smooth without refining the whole fuselage.  Its rows are added to the grid;
    # the cells beside its sides take the border's extra vertices (no cracks).
    patches = []
    holes = [(zc, side, S.CABIN_WINDOW_Y, S.CABIN_WINDOW_A, S.CABIN_WINDOW_B, S.cabin_window)
             for zc, side in S.cabin_windows()]
    holes.append(((S.DOOR_Z[0] + S.DOOR_Z[1]) / 2, -1, (S.DOOR_Y[0] + S.DOOR_Y[1]) / 2,
                  (S.DOOR_Z[1] - S.DOOR_Z[0]) / 2, (S.DOOR_Y[1] - S.DOOR_Y[0]) / 2, S.door_outline))
    for zc, side, yw, ha, hb, outline in holes:
        za, zb = zc - ha - 0.2, zc + ha + 0.2
        for zr in (za, zb):
            if not any(abs(r[0] - zr) < 1e-9 for r in fine):
                fine.append((zr,) + sect_at(zr)[1:])
        fine.sort()
        yt, yb, hw = sect_at(zc)[1:]
        yc0, hh = (yt + yb) / 2, (yt - yb) / 2
        t_hi = math.acos(max(-1.0, min(1.0, (yw + hb + 0.2 - yc0) / hh)))
        t_lo = math.acos(max(-1.0, min(1.0, (yw - hb - 0.2 - yc0) / hh)))
        ia, ib = int(math.floor(t_hi / dth)), int(math.ceil(t_lo / dth))
        i0, i1 = (ia, ib) if side > 0 else (nseg - ib, nseg - ia)
        patches.append(dict(zc=zc, za=za, zb=zb, i0=i0, i1=i1, side=side, yc=yc0, hh=hh, yw=yw,
                            outline=outline, door=outline is S.door_outline))
    zs_all = sorted(set(r[0] for r in fine))
    for P_ in patches:
        n = 8
        inner = set(P_["za"] + (P_["zb"] - P_["za"]) * k / n for k in range(1, n))
        inner |= set(z for z in zs_all if P_["za"] < z < P_["zb"])
        P_["ez"] = sorted(inner)

    def smooth(t):
        t = min(1.0, max(0.0, t))
        return t * t * (3 - 2 * t)

    def belly(z):
        """The ventral fairing round the wing's centre section (xs726_9): up to 0.5 ft deep."""
        return 0.5 * smooth((z - 13.5) / 4.5) * (1 - smooth((z - 28.0) / 5.0))

    def spline_sect(z):
        for r0, r1 in zip(fine, fine[1:]):
            if r0[0] <= z <= r1[0]:
                f = (z - r0[0]) / max(1e-9, r1[0] - r0[0])
                return [u + f * (v - u) for u, v in zip(r0[1:], r1[1:])]
        return list(fine[-1][1:])

    def wt(z):          # 1 where the skin is the cockpit's
        return smooth((z - 2.5) / 1.5) * (1 - smooth((z - 10.3) / 1.7))

    cache = {}

    def pos(z, th):
        key = (round(z, 6), round(th, 7))
        if key in cache:
            return cache[key]
        tt = th if th <= math.pi else th - 2 * math.pi
        yt, yb, hw = spline_sect(z)
        yc, hh = (yt + yb) / 2, (yt - yb) / 2
        p = (hw * math.sin(th), yc + hh * math.cos(th), z)
        w = wt(z)
        if w > 0:
            q = C.flat_point(z, tt, 1.0)
            p = tuple(u + w * (v - u) for u, v in zip(p, q))
        low = max(0.0, -math.cos(th)) ** 2
        bz = belly(z)
        p = (p[0] + 0.3 * bz * low * math.sin(th), p[1] - bz * low, p[2])
        cache[key] = p
        return p

    gcache = {}

    def skin(z, th):
        """Positive where there is skin (outside the flight deck's panes)."""
        if not (4.3 < z < 10.6):
            return 1.0
        key = (round(z, 6), round(th, 7))
        if key not in gcache:
            tt = th if th <= math.pi else th - 2 * math.pi
            gcache[key] = -C.glass_field(z, tt, 1.0)
        return gcache[key]

    vid = {}

    def skin_normal(z, th):
        p = pos(z, th)
        e = 1e-3
        dz = sub(pos(z + e, th), pos(max(0.0, z - e), th))
        dt = sub(pos(z, th + e), pos(z, th - e))
        n = cross(dt, dz)
        yc = sum(spline_sect(z)[:2]) / 2
        out = (p[0], p[1] - yc, -0.3 if z < 1.0 else 0.0)
        if dot(n, out) < 0:
            n = mul(n, -1)
        L = math.sqrt(dot(n, n))
        return mul(n, 1 / L) if L > 1e-9 else (0.0, 0.0, -1.0)

    def vert(z, th, reg=R_FUS):
        key = (round(z, 6), round(th, 7), reg is R_FUS_S)
        if key not in vid:
            p = pos(z, th)
            vid[key] = m.vert(p, skin_normal(z, th), reg.uv(p[2], p[1]))
        return vid[key]

    def emit(poly):
        zm = sum(z for z, _ in poly) / len(poly)
        tm = sum(th for _, th in poly) / len(poly)
        reg = R_FUS_S if 0.0 < tm < math.pi else R_FUS
        ids = [vert(z, th, reg) for z, th in poly]
        pts = [pos(z, th) for z, th in poly]
        c = mul(add(add(pts[0], pts[1]), pts[2]), 1 / 3)
        # the polygon's whole (Newell) normal: its first three points can lie in a line (a
        # window patch's extra edge vertices), which turned some cells inside out (holes above
        # the door, the user)
        nn = (0.0, 0.0, 0.0)
        for pa, pb in zip(pts, pts[1:] + pts[:1]):
            nn = add(nn, cross(pa, pb))
        yc = sum(spline_sect(c[2])[:2]) / 2
        if dot(nn, (c[0], c[1] - yc, -0.3 if c[2] < 1.0 else 0.0)) < 0:
            ids = ids[::-1]
        for k in range(1, len(ids) - 1):
            m.tri(ids[0], ids[k], ids[k + 1])

    def in_patch(z, th):
        for P_ in patches:
            if P_["za"] - 1e-6 < z < P_["zb"] + 1e-6 and ths[P_["i0"]] - 1e-9 < th < ths[P_["i1"]] + 1e-9:
                return True
        return False

    def edge_points(pa, pb):
        """Extra vertices along a constant-th cell edge that is also a window patch's side."""
        if abs(pa[1] - pb[1]) > 1e-12:
            return []
        for P_ in patches:
            if (abs(pa[1] - ths[P_["i0"]]) < 1e-9 or abs(pa[1] - ths[P_["i1"]]) < 1e-9) and \
                    P_["za"] - 1e-6 < min(pa[0], pb[0]) and max(pa[0], pb[0]) < P_["zb"] + 1e-6:
                lo, hi = sorted((pa[0], pb[0]))
                pts = [(z, pa[1]) for z in P_["ez"] if lo + 1e-9 < z < hi - 1e-9]
                return pts if pa[0] < pb[0] else pts[::-1]
        return []

    def y_th(y, P_):
        t = math.acos(max(-1.0, min(1.0, (y - P_["yc"]) / P_["hh"])))
        return t if P_["side"] > 0 else 2 * math.pi - t

    for P_ in patches:          # the window patches
        za, zb, zc = P_["za"], P_["zb"], P_["zc"]
        ta, tb = ths[P_["i0"]], ths[P_["i1"]]
        border = [(za, ths[i]) for i in range(P_["i0"], P_["i1"])]
        border += [(z, tb) for z in [za] + P_["ez"]]
        border += [(zb, ths[i]) for i in range(P_["i1"], P_["i0"], -1)]
        border += [(z, ta) for z in [zb] + P_["ez"][::-1]]
        yw = P_["yw"]
        ys = lambda th: P_["yc"] + P_["hh"] * math.cos(th)
        hz, hy = zb - zc, max(abs(ys(ta) - yw), abs(ys(tb) - yw))
        rings = []
        for z, th in border:
            phi = math.atan2((ys(th) - yw) / hy, (z - zc) / hz)
            dz, dy = P_["outline"](phi)
            rings.append(((zc + dz, y_th(yw + dy, P_)), (z, th)))
        P_["rim"] = [a0 for a0, _ in rings]          # the hole's edge (the door plug shares it)
        T = (0.0, 0.3, 0.65, 1.0)
        for (a0, a1), (b0, b1) in zip(rings, rings[1:] + rings[:1]):
            for t0, t1 in zip(T, T[1:]):
                lerp = lambda p, q, t: (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
                q = [lerp(a0, a1, t0), lerp(b0, b1, t0), lerp(b0, b1, t1), lerp(a0, a1, t1)]
                if t1 == 1.0:
                    q[2], q[3] = b1, a1        # exactly the border's own vertices
                emit(q)

    zs = [r[0] for r in fine]
    for z0, z1 in zip(zs, zs[1:]):
        for t0, t1 in zip(ths, ths[1:]):
            if in_patch((z0 + z1) / 2, (t0 + t1) / 2):
                continue
            sq = [(z0, t0), (z1, t0), (z1, t1), (z0, t1)]
            vals = [skin(a, b) for a, b in sq]
            if all(v >= 0 for v in vals) and skin((z0 + z1) / 2, (t0 + t1) / 2) >= 0:
                poly = []
                for pa, pb in zip(sq, sq[1:] + sq[:1]):
                    poly.append(pa)
                    poly += edge_points(pa, pb)
                emit(poly)
                continue
            if all(v < 0 for v in vals):
                continue
            poly = []
            for (pa, va), (pb, vb) in zip(zip(sq, vals), zip(sq[1:] + sq[:1], vals[1:] + vals[:1])):
                if va >= 0:
                    poly.append(pa)
                if (va >= 0) != (vb >= 0):
                    f = va / (va - vb)
                    poly.append((pa[0] + f * (pb[0] - pa[0]), pa[1] + f * (pb[1] - pa[1])))
            if len(poly) >= 3:
                emit(poly)
    # the entry door: a plug of skin filling its hole, 0.08 ft thick, lined inside.  Its rim is
    # the hole's own edge, vertex for vertex, and its outer face takes the skin's positions and
    # normals, so the shut door is flush and shaded as the skin round it (the user saw a seam
    # where a separately sampled, mesh-shaded plug met the hole)
    door = Mesh()
    P_ = [q for q in patches if q["door"]][0]
    zc, yw = P_["zc"], P_["yw"]
    thc = y_th(yw, P_)
    rim = P_["rim"]
    T = [0.15, 0.35, 0.55, 0.72, 0.86, 0.95, 1.0]
    grid_zt = [[(zc + t * (z - zc), thc + t * (th - thc)) for z, th in rim] for t in T]
    outer = [[pos(z, th) for z, th in row] for row in grid_zt]

    def dvert(z, th):
        p = pos(z, th)
        return door.vert(p, skin_normal(z, th), R_FUS.uv(p[2], p[1]))

    def dtri(a, b, c, pa, pb, pc):
        nn = cross(sub(pb, pa), sub(pc, pa))
        if dot(nn, (pa[0], pa[1] - P_["yc"], 0.0)) < 0:
            b, c = c, b
        door.tri(a, b, c)
    cid, cp = dvert(zc, thc), pos(zc, thc)
    ids = [[dvert(z, th) for z, th in row] for row in grid_zt]
    n_ = len(rim)
    for k in range(n_):
        k1 = (k + 1) % n_
        dtri(cid, ids[0][k], ids[0][k1], cp, outer[0][k], outer[0][k1])
        for r in range(len(T) - 1):
            a, b, c, d = ids[r][k], ids[r][k1], ids[r + 1][k1], ids[r + 1][k]
            pa, pb, pc, pd = outer[r][k], outer[r][k1], outer[r + 1][k1], outer[r + 1][k]
            dtri(a, b, c, pa, pb, pc)
            dtri(a, c, d, pa, pc, pd)
    outer = [[cp] * n_] + outer
    inner = [[(p[0] * (1 - 0.08 / math.hypot(p[0], p[1])), p[1] * (1 - 0.08 / math.hypot(p[0], p[1])), p[2])
              for p in row] for row in outer]
    door.grid(inner, lambda i, j, p: sw("white"), out_hint=lambda q: (-q[0], -q[1], 0.0), closed_j=True)
    door.grid([outer[-1], inner[-1]], lambda i, j, p: sw("grey"),
              out_hint=lambda q: (0.0, q[1] - yw, q[2] - zc), closed_j=True)
    # its inside handle, aft, at waist height (cabin.DOOR_HANDLE)
    hz, hy = S.DOOR_Z[1] - 0.45, -0.25
    hx = -math.sqrt(3.09 ** 2 - hy ** 2)
    door.box((hx, hy - 0.2, hz - 0.03), (hx + 0.03, hy + 0.2, hz + 0.03), sw("metal"))
    door.box((hx + 0.03, hy - 0.04, hz - 0.03), (hx + 0.1, hy + 0.04, hz + 0.03), sw("metal"))
    m.door = door
    # close the tail end (inside the tail cone fairing, but visible from astern): a flat fan
    # with its own vertices facing aft
    z_end = zs[-1]
    ring = [pos(z_end, t) for t in ths[:-1]]
    c = tuple(sum(p[k] for p in ring) / len(ring) for k in range(3))
    ci = m.vert(c, (0.0, 0.0, 1.0), R_FUS.uv(c[2], c[1]))
    ids = [m.vert(p, (0.0, 0.0, 1.0), R_FUS.uv(p[2], p[1])) for p in ring]
    for a, b, pa, pb in zip(ids, ids[1:] + ids[:1], ring, ring[1:] + ring[:1]):
        if cross(sub(pa, c), sub(pb, c))[2] >= 0:
            m.tri(ci, a, b)
        else:
            m.tri(ci, b, a)
    return m


def wing_station(x, sx):
    le = (sx * x, S.wing_y(x), S.wing_le_z(x))
    tc = 0.14 - 0.03 * x / (S.SPAN / 2)
    return (le, (0.0, 0.0, S.wing_chord(x)), (0.0, 1.0, 0.0), tc)


def control(parent, name, stations, c0, uv_top, uv_bot, dref, sign=1.0, lo=-30, hi=60, wicks=()):
    """Trailing-edge surface from chord fraction c0, hinged on its own leading edge; `wicks`, the
    span fractions of static dischargers on its trailing edge."""
    hinge_a = add(stations[0][0], mul(stations[0][1], c0))
    hinge_b = add(stations[-1][0], mul(stations[-1][1], c0))
    axis = norm(sub(hinge_b, hinge_a))
    if axis[0] < 0 or (abs(axis[0]) < 1e-6 and axis[1] < 0):
        axis = mul(axis, -1)            # always +x (or +y for the rudder)
    m = Mesh()
    top, bot = surface(m, stations, cosine(5, c0, 1.0), None, uv_top, uv_bot)
    cap(m, [r[0] for r in top], [r[0] for r in bot], uv_top, (0, 0, -1))
    te_a, te_b = add(stations[0][0], stations[0][1]), add(stations[-1][0], stations[-1][1])
    for f in wicks:
        static_wick(m, add(te_a, mul(sub(te_b, te_a), f)))
    n = Node(name, m.translated(mul(hinge_a, -1)))
    n.at(hinge_a).rot(axis, sign * lo, sign * hi, lo, hi, dref)
    parent.add(n)
    return n


# Lamp windows in the wing's leading edge: (x0, x1, top, bottom, kind).  The skin is open from
# the leading edge back to chord fraction `top` above and `bottom` below, between spans x0 and x1;
# a clear cover in its place (exterior_glass.obj), a recess behind it.  The landing and taxy lamps
# share one moulded cover in the lower leading edge, a metal frame round it (fanakit 25); the
# navigation light is a bulb under a clear cover in the leading edge at the tip (fanakit 28).
LAMP_WINDOWS = ((S.TAXI_LAMP_X - 0.5, S.LANDING_LAMP_X + 0.55, 0.012, 0.09, "landing"),
                (22.35, 23.4, 0.07, 0.10, "nav"))
LAMP_R = 0.15                      # the landing and taxy lamps' reflectors' radius, ft
NAV_X = 22.9                       # the navigation light's bulb


def _wfrac(p):
    """(|x|, chord fraction) of a point on the wing."""
    x = abs(p[0])
    return x, (p[2] - S.wing_le_z(x)) / S.wing_chord(x)


def _in_window(p, upper):
    x, f = _wfrac(p)
    return any(x0 < x < x1 and f < (ft if upper else fb) for x0, x1, ft, fb, _k in LAMP_WINDOWS)


def _fracs(base):
    """Chord fractions `base` plus the lamp windows' edges (so the openings fall on grid lines)."""
    out = sorted(set(base) | {w[2] for w in LAMP_WINDOWS} | {w[3] for w in LAMP_WINDOWS})
    return [f for k, f in enumerate(out) if f <= base[-1] and (k == 0 or f - out[k - 1] > 1e-4)]


def _xs(xs):
    """Span stations `xs` plus the lamp windows' ends inside them."""
    extra = [x for w in LAMP_WINDOWS for x in w[:2] if xs[0] < x < xs[-1]]
    return sorted(set(xs) | set(extra))


def wing_point(x, f, sx, upper):
    """The wing's skin at span |x|, chord fraction f, as surface() lofts it."""
    le, chord, up, tc = wing_station(x, sx)
    c = S.wing_chord(x)
    return add(add(le, mul(chord, f)), mul(up, (1 if upper else -1) * thickness(f, tc) * c))


def lamp_window(sx, win, fracs):
    """The recess behind one lamp window (dark walls, the lamps in it) and its clear cover.
    Returns (mesh, glass mesh)."""
    x0, x1, ft, fb, kind = win
    m, g = Mesh(), Mesh()
    fb_ = max(ft, fb)
    tops = [f for f in fracs if f <= ft]
    bots = [f for f in fracs if f <= fb]

    def profile(x):
        """The opening's edge round the nose: upper skin from ft forward, lower back to fb."""
        return [wing_point(x, f, sx, True) for f in reversed(tops)] + [wing_point(x, f, sx, False) for f in bots[1:]]

    def centre(x):
        return wing_point(x, 0.5 * fb_, sx, True)[:1] + (S.wing_y(x), S.wing_le_z(x) + 0.5 * fb_ * S.wing_chord(x))

    xs = (x0, x1)
    # the cover: exactly the skin it replaces
    g.grid([profile(x) for x in xs], lambda i, j, p: GLASS_UV,
           out_hint=lambda c: sub(c, centre(abs(c[0]))))
    dk = sw("dark")
    inward = lambda c: sub(centre(abs(c[0])), c)
    # inside of the skin left between the opening's edge and the back wall
    for upper, fr in ((True, [f for f in fracs if ft <= f <= fb_]), (False, [f for f in fracs if fb <= f <= fb_])):
        if len(fr) > 1:
            m.grid([[wing_point(x, f, sx, upper) for f in fr] for x in xs], lambda i, j, p: dk, out_hint=inward)
    # the back wall, and the ends
    back = [wing_point(x, fb_, sx, True) for x in xs] + [wing_point(x, fb_, sx, False) for x in reversed(xs)]
    _poly_facing(m, back, dk, (0.0, 0.0, -1.0))
    for x, d in ((x0, 1.0), (x1, -1.0)):
        sec = [wing_point(x, f, sx, True) for f in reversed([f for f in fracs if f <= fb_])] + \
              [wing_point(x, f, sx, False) for f in [f for f in fracs if f <= fb_][1:]]
        _poly_facing(m, sec, dk, (sx * d, 0.0, 0.0))
    if kind == "landing":
        # two reflectors, each a shallow chrome bowl with its bulb, looking forward and a little down
        for xc in (S.TAXI_LAMP_X, S.LANDING_LAMP_X):
            rim = (sx * xc, S.wing_y(xc) - 0.07, S.wing_le_z(xc) + 0.3)
            reflector(m, rim, norm((0.0, -0.12, -1.0)), LAMP_R, 0.13)
    else:
        # the coloured bulb on a stub from the back wall
        c = (sx * NAV_X, S.wing_y(NAV_X), S.wing_le_z(NAV_X) + 0.2)
        back_z = S.wing_le_z(NAV_X) + fb_ * S.wing_chord(NAV_X)
        m.cylinder((c[0], c[1], back_z), (c[0], c[1], c[2] + 0.04), 0.035, 0.035, sw("metal"), segs=8)
        lens = sw("lens_red" if sx < 0 else "lens_green")
        m.cylinder((c[0], c[1], c[2] + 0.05), (c[0], c[1], c[2] - 0.03), 0.065, 0.065, lens, segs=12, caps=False)
        m.cylinder((c[0], c[1], c[2] - 0.03), (c[0], c[1], c[2] - 0.1), 0.065, 0.015, lens, segs=12)
    return m, g


def reflector(m, rim, axis, r, depth, segs=20, rings=5):
    """A lamp's reflector: a paraboloid bowl, its rim centred at `rim` facing along `axis` (its
    inside the visible side, chrome), and the bulb at its focus."""
    ref = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
    u = norm(cross(axis, ref))
    w = cross(axis, u)
    pts = []
    for i in range(rings + 1):
        rr = r * max(i, 0.02 * rings) / rings
        back = depth * (1 - (rr / r) ** 2)
        pts.append([add(add(rim, mul(axis, -back)), add(mul(u, rr * math.cos(2 * math.pi * k / segs)),
                                                        mul(w, rr * math.sin(2 * math.pi * k / segs))))
                    for k in range(segs)])
    m.grid(pts, lambda i, j, p: sw("chrome"), out_hint=lambda c: axis, closed_j=True)
    focus = add(rim, mul(axis, -(depth - r * r / (4 * depth)) if r * r / (4 * depth) < depth else -depth * 0.5))
    m.cylinder(add(focus, mul(axis, -0.04)), add(focus, mul(axis, 0.03)), 0.035, 0.03, sw("lens_clear"), segs=10)


def _poly_facing(m, pts, uv, n):
    """A flat polygon (a fan from its first point) wound to face along n."""
    a = (0.0, 0.0, 0.0)
    for k in range(1, len(pts) - 1):
        a = add(a, cross(sub(pts[k], pts[0]), sub(pts[k + 1], pts[0])))
    if dot(a, n) < 0:
        pts = pts[::-1]
    m.poly(pts, [uv] * len(pts), norm(n))


def static_wick(m, te):
    """A static discharger: a thin dark rod trailing from the trailing edge (xs709_5)."""
    m.cylinder(add(te, (0.0, 0.0, -0.06)), add(te, (0.0, 0.0, 0.42)), 0.014, 0.01, sw("dark"), segs=5)


def wing(root, sx, glass=None):
    side = 0 if sx < 0 else 1
    uv_t = lambda p: R_WTOP.uv(abs(p[0]), p[2])
    uv_b = lambda p: (R_WBOT_S if sx > 0 else R_WBOT).uv(abs(p[0]), p[2])
    half = S.SPAN / 2
    xs_flap = _xs([0.0, 1.5, S.WING_ROOT_X, 5.5, S.WING_BREAK_X, S.FLAP_OUTER_X])
    xs_ail = _xs([S.FLAP_OUTER_X, 15.0, 18.5, S.AILERON_OUTER_X])
    xs_tip = _xs([S.AILERON_OUTER_X, 22.8, half])
    m = Mesh()
    st = lambda xs: [wing_station(x, sx) for x in xs]
    kt, kb = (lambda p: not _in_window(p, True)), (lambda p: not _in_window(p, False))
    fr_flap, fr_ail, fr_tip = _fracs(cosine(12, 0.0, 0.72)), _fracs(cosine(12, 0.0, 0.75)), _fracs(cosine(14, 0.0, 1.0))
    surface(m, st(xs_flap), fr_flap, None, uv_t, uv_b, keep_t=kt, keep_b=kb)
    surface(m, st(xs_ail), fr_ail, None, uv_t, uv_b, keep_t=kt, keep_b=kb)
    top, bot = surface(m, st(xs_tip), fr_tip, None, uv_t, uv_b, keep_t=kt, keep_b=kb)
    cap(m, top[-1], bot[-1], uv_t, (sx, 0, 0))
    for win in LAMP_WINDOWS:
        lm, lg = lamp_window(sx, win, fr_tip if win[4] == "nav" else fr_flap)
        m.merge(lm)
        if glass is not None:
            glass.merge(lg)
    wn = root.add(Node("wing%d" % side, m))
    wn.light = (0, 1, CABIN_GLOW_DREF)                 # the cabin windows' light on it (window_glow)
    # flaps: inner panel is flight-model wing 0/1, the part beyond the break is wing 2/3
    # the airbrake DUMP takes the flaps a further 23 deg (panel script), on top of X-Plane's 50
    for fn in (control(root, "flap_in%d" % side, st([S.WING_ROOT_X + 1.2, 5.5, S.WING_BREAK_X]), 0.72, uv_t, uv_b,
                       "sim/flightmodel2/wing/flap1_deg[%d]" % side, lo=0, hi=75),
               control(root, "flap_out%d" % side, st([S.WING_BREAK_X, S.FLAP_OUTER_X]), 0.72, uv_t, uv_b,
                       "sim/flightmodel2/wing/flap1_deg[%d]" % (2 + side), lo=0, hi=75)):
        ax = fn.anim[-1][1]
        fn.rot(ax, 0, 23, 0, 23, "hs125/ind/dump_deg")
        fn.light = (0, 1, CABIN_GLOW_DREF)
    control(root, "aileron%d" % side, st(xs_ail), 0.75, uv_t, uv_b,
            "sim/flightmodel2/wing/aileron1_deg[%d]" % (2 + side), wicks=(0.35, 0.95))
    # fixed trailing edge under the fuselage / pylon
    m2 = Mesh()
    surface(m2, st([0.0, S.WING_ROOT_X + 1.2]), cosine(5, 0.72, 1.0), None, uv_t, uv_b)
    root.add(Node("wing_te%d" % side, m2))


def tailplane(root, sx):
    side = 0 if sx < 0 else 1
    uv = lambda p: R_HST.uv(abs(p[0]), p[2])

    def stn(x):
        f = x / S.HSTAB_SEMISPAN
        le = (sx * x, S.HSTAB_Y, S.HSTAB_LE_Z0 + f * (S.HSTAB_LE_Z_TIP - S.HSTAB_LE_Z0))
        ch = S.HSTAB_ROOT_CHORD + f * (S.HSTAB_TIP_CHORD - S.HSTAB_ROOT_CHORD)
        return (le, (0.0, 0.0, ch), (0.0, 1.0, 0.0), 0.10)

    xs = [0.0, 0.5, 5.0, S.HSTAB_SEMISPAN]
    m = Mesh()
    top, bot = surface(m, [stn(x) for x in xs], cosine(10, 0.0, 0.62), None, uv, uv)
    cap(m, top[-1], bot[-1], uv, (sx, 0, 0))
    root.add(Node("hstab%d" % side, m))
    control(root, "elevator%d" % side, [stn(x) for x in (0.35, 5.0, S.HSTAB_SEMISPAN)], 0.62, uv, uv,
            "sim/flightmodel2/wing/elevator1_deg[%d]" % (8 + side), wicks=(0.55, 0.95))


def fin(root):
    uv_s = lambda p: R_FIN_S.uv(p[2], p[1])     # +x, the top of the section: starboard
    uv = lambda p: R_FIN.uv(p[2], p[1])

    def stn(y):
        f = (y - S.FIN_ROOT_Y) / (S.FIN_TIP_Y - S.FIN_ROOT_Y)
        le = (0.0, y, S.FIN_ROOT_LE_Z + f * (S.FIN_TIP_LE_Z - S.FIN_ROOT_LE_Z))
        ch = S.FIN_ROOT_CHORD + f * (S.FIN_TIP_CHORD - S.FIN_ROOT_CHORD)
        return (le, (0.0, 0.0, ch), (1.0, 0.0, 0.0), 0.09)

    ys = [1.2, S.FIN_ROOT_Y, 5.0, S.HSTAB_Y, S.FIN_TIP_Y]
    m = Mesh()
    top, bot = surface(m, [stn(y) for y in ys], cosine(10, 0.0, 0.68), None, uv_s, uv)
    cap(m, top[-1], bot[-1], uv, (0, 1, 0))
    # the fixed rear of the fin above the rudder, through the tailplane to the tip (xs726_6)
    top, bot = surface(m, [stn(y) for y in (S.HSTAB_Y - 0.5, S.HSTAB_Y, S.FIN_TIP_Y)], cosine(8, 0.68, 1.0),
                       None, uv_s, uv)
    cap(m, top[-1], bot[-1], uv, (0, 1, 0))
    cap(m, top[0], bot[0], uv, (0, -1, 0))
    # tailplane bullet fairing
    m.cylinder((0, S.HSTAB_Y, S.HSTAB_LE_Z0 - 0.9), (0, S.HSTAB_Y, S.HSTAB_LE_Z0 + 1.2), 0.05, 0.42, sw("white"), caps=False)
    m.cylinder((0, S.HSTAB_Y, S.HSTAB_LE_Z0 + 1.2), (0, S.HSTAB_Y, 45.6), 0.42, 0.36, sw("white"), caps=False)
    m.cylinder((0, S.HSTAB_Y, 45.6), (0, S.HSTAB_Y, 47.4), 0.36, 0.04, sw("white"), caps=False)
    root.add(Node("fin", m))
    # rudder: X-Plane reports positive = trailing edge left; +y rotation moves it right
    control(root, "rudder", [stn(y) for y in (S.FIN_ROOT_Y - 0.6, 5.0, S.HSTAB_Y - 0.5)], 0.68, uv_s, uv,
            "sim/flightmodel2/wing/rudder1_deg[10]", sign=-1.0, lo=-30, hi=30, wicks=(0.1, 0.85))


def nacelle(root, sx):
    m = Mesh()
    cx, cy = sx * S.ENGINE_X, S.ENGINE_Y
    r, L = S.NACELLE_R, S.NACELLE_Z1 - S.NACELLE_Z0
    prof = [(0.0, 0.70), (0.012, 0.80), (0.05, 0.90), (0.12, 0.97), (0.25, 1.0), (0.55, 1.0),
            (0.70, 0.93), (0.82, 0.80), (0.90, 0.66), (1.0, 0.50)]
    nseg = 40
    pts = [[(cx + r * k * math.sin(2 * math.pi * j / nseg), cy + r * k * math.cos(2 * math.pi * j / nseg),
             S.NACELLE_Z0 + f * L) for j in range(nseg)] for f, k in prof]
    m.grid(pts, lambda i, j, p: R_NAC.uv(p[2], p[1] - cy), out_hint=lambda c: (c[0] - cx, c[1] - cy, 0.0),
           closed_j=True)
    # intake duct and compressor face, jet pipe
    # the duct: its own texture (R_ENG: AO by depth), seam duplicated so it can wrap once
    ds = [0.0, 0.04, 0.12, 0.3, 0.55, 0.8, 1.05, 1.3, 1.5, INTAKE_DEPTH]
    duct = [[(cx + r * (0.70 - 0.15 * d / INTAKE_DEPTH) * math.sin(2 * math.pi * j / nseg),
              cy + r * (0.70 - 0.15 * d / INTAKE_DEPTH) * math.cos(2 * math.pi * j / nseg), S.NACELLE_Z0 + d)
             for j in range(nseg + 1)] for d in ds]
    m.grid(duct, lambda i, j, p: R_ENG.uv(ds[i], 2.0 * j / nseg), out_hint=lambda c: (cx - c[0], cy - c[1], 0.0))
    m.cylinder((cx, cy, S.NACELLE_Z0 + 1.55), (cx, cy, S.NACELLE_Z0 + 1.6), r * 0.56, r * 0.56, R_ENG.uv(5.75, 1.0), segs=nseg)
    m.cylinder((cx, cy, S.NACELLE_Z1 - 0.05), (cx, cy, S.NACELLE_Z1), r * 0.5, r * 0.5, sw("black"), segs=nseg)
    # inlet guide vanes: 20 fixed radial plates ahead of the first stage
    zf = S.NACELLE_Z0 + 1.55                      # the compressor face
    for k in range(20):
        a = 2 * math.pi * (k + 0.5) / 20
        ca, sa = math.cos(a), math.sin(a)
        p = [(cx + r * rr * ca, cy + r * rr * sa, zf - 0.32 + dz) for rr, dz in ((0.25, 0.0), (0.55, 0.0), (0.55, 0.1), (0.25, 0.1))]
        t = (-sa * 0.012, ca * 0.012, 0.0)
        uvs = [R_ENG.uv(3.2, 0.2), R_ENG.uv(4.2, 0.2), R_ENG.uv(4.2, 0.8), R_ENG.uv(3.2, 0.8)]
        m.poly(p, uvs)
        m.poly([add(q, t) for q in p[::-1]], uvs[::-1])
    root.add(Node("nacelle", m))
    # the first compressor stage and spinner, turning with the engine (19 twisted blades)
    f = Mesh()
    # the spinner: an ogive from its tip back to the blade roots (R_ENG: polished, darker aft)
    ts = [0.0, 0.08, 0.2, 0.35, 0.5, 0.7, 0.85, 1.0]
    sp = [[(r * 0.24 * max(0.04, math.sin(t * math.pi / 2)) ** 0.8 * math.cos(2 * math.pi * j / 24),
            r * 0.24 * max(0.04, math.sin(t * math.pi / 2)) ** 0.8 * math.sin(2 * math.pi * j / 24), -0.75 + 0.73 * t)
           for j in range(25)] for t in ts]
    f.grid(sp, lambda i, j, p: R_ENG.uv(4.4 + ts[i], 2.0 * j / 24), out_hint=lambda q: (q[0], q[1], -0.2))
    f.cylinder((0, 0, -0.02), (0, 0, 0.0), r * 0.24, r * 0.24, R_ENG.uv(5.3, 1.0), segs=16)
    nb = 19
    for k in range(nb):
        a0 = 2 * math.pi * k / nb
        rows = []
        for rr in (0.24, 0.32, 0.40, 0.48, 0.545):
            pitch = math.radians(58 - 55 * (rr - 0.24))       # flatter at the tip
            ch = 0.16 + 0.1 * (rr - 0.24)
            row = []
            for t in (-0.5, 0.5):
                da = t * ch * math.cos(pitch) / (r * rr)       # sweep round
                dz = t * ch * math.sin(pitch)
                row.append((r * rr * math.cos(a0 + da), r * rr * math.sin(a0 + da), -0.12 + dz))
            rows.append(row)
        buv = lambda i, j, p: R_ENG.uv(2.0 + i / 4, 0.2 + 0.6 * j)     # root to tip, leading edge first
        f.grid(rows, buv, out_hint=lambda q: (0, 0, -1))
        f.grid(rows, buv, out_hint=lambda q: (0, 0, 1))
    fn = root.add(Node("fan%d" % (0 if sx < 0 else 1), f))
    fn.at((cx, cy, zf)).rot((0.0, 0.0, 1.0), 0, 360, 0, 360, "hs125/eng/fan_deg[%d]" % (0 if sx < 0 else 1))
    # pylon: a thick aerofoil from the fuselage side into the nacelle (xs726_10)
    p = Mesh()
    g = sw("grey")
    stations = []
    for x in (2.2, 2.9, S.ENGINE_X - 0.9):
        c = 6.8 - 0.5 * (x - 2.2)
        stations.append(((sx * x, cy - 0.05, 28.0 + 0.3 * (x - 2.2)), (0.0, 0.0, c), (0.0, 1.0, 0.0), 0.11))
    surface(p, stations, cosine(10, 0.0, 1.0), None, lambda q: g, lambda q: g)
    root.add(Node("pylon", p))


def lathe(m, c, axis, prof, r, w, uv, segs=40):
    """A solid of revolution about `axis` through c: prof [(axial fraction of w, radius fraction of
    r)] round the section; faced away from the section's middle."""
    u = (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9 else (1.0, 0.0, 0.0)
    v = cross(axis, u)
    rings = []
    for f, k in prof:
        base = add(c, mul(axis, f * w))
        rings.append([add(base, add(mul(u, r * k * math.cos(2 * math.pi * j / segs)), mul(v, r * k * math.sin(2 * math.pi * j / segs))))
                      for j in range(segs)])
    fa = sum(f for f, _ in prof) / len(prof)
    ka = sum(k for _, k in prof) / len(prof)

    def hint(q):
        d = sub(q, c)
        a = dot(d, axis)
        rv = sub(d, mul(axis, a))
        L = math.sqrt(dot(rv, rv)) or 1.0
        return add(mul(axis, a / w - fa), mul(rv, (L / r - ka) / L))
    m.grid(rings, lambda i, j, p: uv, out_hint=hint, closed_j=True)


# a mainwheel tyre's section (axial, radial fractions): rounded shoulders, a bulging sidewall, and
# four circumferential grooves in the crown (aircraft tyres: ribbed tread, fanakit 24)
TYRE_PROF = [(-0.5, 0.63), (-0.52, 0.72), (-0.53, 0.82), (-0.5, 0.9), (-0.44, 0.955), (-0.36, 0.985), (-0.29, 0.997)]
for g in (-0.2, -0.065, 0.065, 0.2):                # groove centres
    TYRE_PROF += [(g - 0.032, 1.0), (g - 0.022, 0.972), (g + 0.022, 0.972), (g + 0.032, 1.0)]
TYRE_PROF += [(-f, k) for f, k in reversed(TYRE_PROF[:7])]
# the wheel: a flange each side, a recessed dish, the hub boss and its cap; the inboard half
# mirrors it (a closed solid: no holes)
RIM_HALF = [(0.5, 0.0), (0.5, 0.12), (0.47, 0.2), (0.3, 0.22), (0.27, 0.3), (0.3, 0.5), (0.44, 0.6), (0.5, 0.635),
            (0.5, 0.66)]
RIM_PROF = RIM_HALF + [(-f, k) for f, k in reversed(RIM_HALF)]


def wheel(m, c, axis_x, r, w, hub_uv):
    """A tyre and its split-hub wheel, the axle along x: lathed solids, the tyre's crown ribbed,
    eight bolts round the hub."""
    ax = (1.0, 0.0, 0.0)
    lathe(m, c, ax, TYRE_PROF, r, w, sw("tyre"), segs=40)
    lathe(m, c, ax, RIM_PROF, r, w, hub_uv, segs=40)
    for s_ in (-1, 1):                                # bolt heads round the hub
        for k in range(8):
            a = 2 * math.pi * (k + 0.5) / 8
            p = (c[0] + s_ * 0.29 * w, c[1] + 0.38 * r * math.cos(a), c[2] + 0.38 * r * math.sin(a))
            m.cylinder(p, (p[0] + s_ * 0.05 * w, p[1], p[2]), 0.018, 0.018, hub_uv, segs=6)


def gear(root, idx, attach, leg, tyre_r, tyre_w, axis, retract_deg, twin_gap, door=None, q=None):
    """Leg and wheels modelled hanging from the attachment point, swung up on retraction:
    a painted upper leg, a chrome oleo, torque links ahead of it, twin wheels on one axle
    (fanakit 24, 26), and on the main legs the fairing carried on the leg (main_door_and_well)."""
    m, w = Mesh(), Mesh()                 # m: the leg's upper part; w: what rides up as the oleo closes
    g, ch = sw("grey"), sw("chrome")
    oleo = leg * 0.45
    m.cylinder((0, 0.2, 0), (0, -leg + oleo, 0), 0.16, 0.15, g, segs=14)
    w.cylinder((0, -leg + oleo + 0.1, 0), (0, -leg + 0.12, 0), 0.105, 0.105, ch, segs=14)
    w.box((-0.13, -leg - 0.05, -0.12), (0.13, -leg + 0.2, 0.12), g)                       # axle housing
    w.cylinder((-twin_gap - tyre_w, -leg, 0), (twin_gap + tyre_w, -leg, 0), 0.06, 0.06, ch, segs=8)
    # torque links: two arms meeting ahead of the oleo (the upper on the leg, the lower on the axle)
    up, lo, fwd = -leg + oleo + 0.05, -leg + 0.15, -0.32
    for k, (y0, y1) in enumerate(((up, (up + lo) / 2), ((up + lo) / 2, lo))):
        (m if k == 0 else w).box((-0.03, min(y0, y1), fwd), (0.03, max(y0, y1), -0.1), g)
    m.box((-0.035, (up + lo) / 2 - 0.04, fwd - 0.03), (0.035, (up + lo) / 2 + 0.04, fwd + 0.03), ch)
    for s_ in (-1, 1):
        wheel(w, (s_ * (twin_gap + tyre_w / 2), -leg, 0), 1, tyre_r, tyre_w, sw("metal"))
    if door:                    # the leg's fairing, outboard of the leg (fanakit 20)
        m.merge(main_door_and_well(root, q, idx, attach, leg, retract_deg, door[0], door[1]))
    n = Node("gear%d" % idx, m)
    dref = "sim/flightmodel2/gear/deploy_ratio[%d]" % idx
    n.at(attach).rot(axis, retract_deg, 0, 0, 1, dref).hide(0, 0.03, dref)
    # the oleo closes under the aircraft's weight (the user: the wheels sank into the ground): the
    # wheels, axle and chrome slide up the leg by X-Plane's strut deflection (metres)
    wn = Node("gear%d_oleo" % idx, w)
    wn.trans((0.0, 0.0, 0.0), (0.0, 1.0 / 0.3048, 0.0), 0.0, 1.0, "sim/flightmodel2/gear/tire_vertical_deflection_mtr[%d]" % idx)
    n.add(wn)
    root.add(n)


# ------------------------------------------------------------------ undercarriage doors
class SkinQuery:
    """The underside of the static skin (fuselage, wings): for a point (x, z) in plan, the lowest
    triangle above or below it, its height and its texture coordinates there, so a door can take
    the skin's shape and paint (the livery's) exactly."""

    def __init__(self, nodes, cell=0.5):
        self.cell = cell
        self.tris = []
        self.grid = {}
        for n in nodes:
            m = n.mesh
            # a control surface's mesh is about its hinge: the node's first, fixed translation
            off = n.anim[0][1] if n.anim and n.anim[0][0] == "trans" and n.anim[0][1] == n.anim[0][2] else (0.0, 0.0, 0.0)
            for t in m.t:
                v = [(add(m.v[k][0], off), m.v[k][1], m.v[k][2]) for k in t]
                k = len(self.tris)
                self.tris.append(v)
                xs = [p[0][0] for p in v]
                zs = [p[0][2] for p in v]
                for i in range(int(math.floor(min(xs) / cell)), int(math.floor(max(xs) / cell)) + 1):
                    for j in range(int(math.floor(min(zs) / cell)), int(math.floor(max(zs) / cell)) + 1):
                        self.grid.setdefault((i, j), []).append(k)

    def low(self, x, z):
        """(y, uv) of the lowest skin at (x, z), or None."""
        best = None
        for k in self.grid.get((int(math.floor(x / self.cell)), int(math.floor(z / self.cell))), ()):
            (a, _, ua), (b, _, ub), (c, _, uc) = self.tris[k]
            d = (b[0] - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (b[2] - a[2])
            if abs(d) < 1e-12:
                continue
            l1 = ((x - a[0]) * (c[2] - a[2]) - (c[0] - a[0]) * (z - a[2])) / d
            l2 = ((b[0] - a[0]) * (z - a[2]) - (x - a[0]) * (b[2] - a[2])) / d
            l0 = 1 - l1 - l2
            if min(l0, l1, l2) < -1e-6:
                continue
            y = l0 * a[1] + l1 * b[1] + l2 * c[1]
            if best is None or y < best[0]:
                best = (y, (l0 * ua[0] + l1 * ub[0] + l2 * uc[0], l0 * ua[1] + l1 * ub[1] + l2 * uc[1]))
        return best


def _opoly(m, pts, uvs, out, to_local=None):
    """A flat polygon facing `out` (world), its points then mapped by to_local (a rigid motion)."""
    n = norm(cross(sub(pts[1], pts[0]), sub(pts[2], pts[0])))
    if dot(n, out) < 0:
        pts, uvs, n = pts[::-1], uvs[::-1], mul(n, -1)
    if to_local:
        o = to_local((0.0, 0.0, 0.0))
        n = sub(to_local(n), o)
        pts = [to_local(p) for p in pts]
    m.poly(pts, uvs, normal=n)


def skin_panel(m, q, pts_xz, gap, thick, inner_uv, to_local=None):
    """A door: a grid of plan points pts_xz[i][j] = (x, z), its outer face `gap` ft under the
    skin's underside with the skin's own texture there, its inner face `thick` above that
    (inner_uv), and edges round it.  to_local maps a world point into the door's frame."""
    outer, inner = [], []
    last = (-3.2, sw("grey"))
    for row in pts_xz:
        o, n = [], []
        for x, z in row:
            y, uv = q.low(x, z) or last
            last = (y, uv)
            o.append(((x, y - gap, z), uv))
            n.append((x, y - gap + thick, z))
        outer.append(o)
        inner.append(n)
    ni, nj = len(outer), len(outer[0])
    for i in range(ni - 1):
        for j in range(nj - 1):
            q4 = [outer[i][j], outer[i + 1][j], outer[i + 1][j + 1], outer[i][j + 1]]
            _opoly(m, [p for p, _ in q4], [uv for _, uv in q4], (0.0, -1.0, 0.0), to_local)
            _opoly(m, [inner[i][j], inner[i + 1][j], inner[i + 1][j + 1], inner[i][j + 1]], [inner_uv] * 4,
                   (0.0, 1.0, 0.0), to_local)
    cx = sum(p[0][0] for row in outer for p in row) / (ni * nj)
    cz = sum(p[0][2] for row in outer for p in row) / (ni * nj)
    ring = [(i, 0) for i in range(ni)] + [(ni - 1, j) for j in range(1, nj)] + \
           [(i, nj - 1) for i in range(ni - 2, -1, -1)] + [(0, j) for j in range(nj - 2, 0, -1)]
    for (i0, j0), (i1, j1) in zip(ring, ring[1:] + ring[:1]):
        a, b = outer[i0][j0][0], outer[i1][j1][0]
        mid = ((a[0] + b[0]) / 2 - cx, 0.0, (a[2] + b[2]) / 2 - cz)
        _opoly(m, [a, inner[i0][j0], inner[i1][j1], b], [inner_uv] * 4, mid, to_local)


NOSE_BAY = (0.42, 3.15, 7.25)        # half-width and z range of the nosewheel bay (it retracts forward)
NOSE_DOOR_DEG = 84.0                 # how far the nose doors open: hanging down beside the leg (fanakit 26)
# the gear's travel (deploy ratio) over which they swing: the wheel only clears the belly in the
# last few per cent of the leg's travel, so they close behind it there (open at 0.5, they shut
# before the wheel was in: the user) and, lowering, open before the leg drops
NOSE_DOOR_OPEN = 0.05


def nose_doors(root, q):
    """The nosewheel's two doors (PN Pt I Ch 5: 'faired, in the up position, by two doors hinged
    to the nose structure and attached to the retracting mechanism'): each the belly's own skin
    from the centreline out to its hinge at the bay's side, opening outward and down at the start
    of the leg's travel (NOSE_DOOR_OPEN) and open while it is down (fanakit 26: beside the leg).
    While the gear is down the bay shows as a dark well."""
    hw, z0, z1 = NOSE_BAY
    dref = "sim/flightmodel2/gear/deploy_ratio[0]"
    zs = [z0 + (z1 - z0) * k / 10 for k in range(11)]
    for sx in (-1, 1):
        y_h = sum(q.low(sx * hw, z)[0] for z in zs) / len(zs) - 0.015
        hinge = (sx * hw, y_h, 0.0)
        m = Mesh()
        pts = [[(sx * (hw - 0.004) * f, z) for z in zs] for f in (0.0, 0.25, 0.5, 0.75, 1.0)]
        pts = [[(x if abs(x) > 1e-9 else sx * 0.004, z) for x, z in row] for row in pts]
        skin_panel(m, q, pts, 0.015, 0.035, sw("grey"), to_local=lambda p: (p[0] - hinge[0], p[1] - hinge[1], p[2]))
        n = Node("nose_door%d" % (0 if sx < 0 else 1), m)
        ang = sx * NOSE_DOOR_DEG             # the free (inboard) edge swings down and out
        n.at(hinge).rot_keys((0, 0, 1), [(0.0, 0.0), (NOSE_DOOR_OPEN, ang), (1.0, ang)], dref)
        root.add(n)
    well = Mesh()
    pts = [[(x, z) for z in zs] for x in (-hw + 0.02, -hw / 2, 0.0, hw / 2, hw - 0.02)]
    _well(well, q, pts)
    root.add(Node("nose_well", well)).hide(0.0, 0.02, dref)


def _well(m, q, pts):
    """A dark well's roof: a sheet just under the skin, shown only while the gear is down."""
    for i in range(len(pts) - 1):
        for j in range(len(pts[0]) - 1):
            c = [pts[i][j], pts[i + 1][j], pts[i + 1][j + 1], pts[i][j + 1]]
            ps = []
            for x, z in c:
                h = q.low(x, z)
                ps.append((x, (h[0] if h else -3.2) - 0.012, z))
            _opoly(m, ps, [sw("tyre")] * 4, (0.0, -1.0, 0.0))


def main_door_and_well(root, q, idx, attach, leg, retract_deg, sx, width):
    """A main leg's fairing (PN: 'covered, in the up position, by a fairing hinged to the wing and
    attached to the leg'): the patch of the wing's underside the leg lies against when it is up,
    carried on the leg (so it closes flush as the leg folds in), and the dark well it covers."""
    t = math.radians(retract_deg)
    c, s_ = math.cos(t), math.sin(t)

    def leg_to_world(p):          # the retracted pose
        x, y, z = p
        return (attach[0] + x * c - y * s_, attach[1] + x * s_ + y * c, attach[2] + z)

    def world_to_leg(p):
        x, y, z = p[0] - attach[0], p[1] - attach[1], p[2] - attach[2]
        return (x * c + y * s_, -x * s_ + y * c, z)

    oleo = leg * 0.45
    ys = [0.1 - (0.1 + leg - oleo * 0.9) * k / 8 for k in range(9)]           # down the leg
    zs = [-width / 2 + width * k / 6 for k in range(7)]
    pts = [[leg_to_world((sx * 0.2, y, z))[0::2] for z in zs] for y in ys]
    m = Mesh()
    skin_panel(m, q, pts, 0.012, 0.035, sw("grey"), to_local=world_to_leg)
    well = Mesh()
    _well(well, q, pts)
    # and the wheels' (PN: retracting, 'the gear twists to bring the inner wheel directly over the
    # outer wheel': they lie flat, one over the other, at the leg's inboard end)
    wx, _, wz = leg_to_world((0.0, -leg, 0.0))
    R = 1.0
    disc = [[(wx + R * f * math.cos(2 * math.pi * k / 40), wz + R * f * math.sin(2 * math.pi * k / 40)) for k in range(41)]
            for f in (0.02, 0.25, 0.5, 0.75, 1.0)]
    _well(well, q, disc)
    dref = "sim/flightmodel2/gear/deploy_ratio[%d]" % idx
    root.add(Node("main_well%d" % idx, well)).hide(0.0, 0.02, dref)
    return m


def airbrakes(root, sx):
    """Airbrakes above and below each wing ahead of the flaps (HS125-S p145: 'Airbrakes are
    fitted on the wing upper and lower surfaces forward of slotted flaps'): the upper a plain
    plate, the lower a perforated one (fanakit 22, 29), each hinged at its leading edge and
    opened by X-Plane's speedbrake on the inner wing panel."""
    side = 0 if sx < 0 else 1
    x0, x1 = S.WING_ROOT_X + 1.4, S.WING_BREAK_X - 0.4
    dref = "sim/flightmodel2/wing/speedbrake1_deg[%d]" % side

    def pt(x, c, upper):
        le = (sx * x, S.wing_y(x), S.wing_le_z(x))
        ch = S.wing_chord(x)
        tc = 0.14 - 0.03 * x / (S.SPAN / 2)
        h = thickness(c, tc) * ch
        return (le[0], le[1] + (h + 0.01 if upper else -h - 0.01), le[2] + c * ch)

    for upper, c0, c1, ang in ((True, 0.60, 0.71, -45.0), (False, 0.58, 0.71, 50.0)):
        q = [pt(x0, c0, upper), pt(x1, c0, upper), pt(x1, c1, upper), pt(x0, c1, upper)]
        hinge = q[0]
        local = [sub(v, hinge) for v in q]
        up = (0.0, 1.0 if upper else -1.0, 0.0)
        span = math.hypot(*sub(q[1], q[0]))
        depth = math.hypot(*sub(q[3], q[0]))
        if upper:
            uvs = [sw("grey")] * 4
        else:
            uvs = [R_PERF.uv(0, 0.0), R_PERF.uv(span, 0.0), R_PERF.uv(span, min(1.2, depth)), R_PERF.uv(0, min(1.2, depth))]
        m = Mesh()
        inner = [add(v, mul(up, -0.035)) for v in local]
        nrm = cross(sub(local[1], local[0]), sub(local[2], local[0]))
        if dot(nrm, up) < 0:                 # wind each face counter-clockwise seen from its side
            local, inner, uvs = local[::-1], inner[::-1], uvs[::-1]
        m.poly(local, uvs, up)
        m.poly(inner[::-1], uvs[::-1], mul(up, -1))
        n = Node("airbrake_%s%d" % ("up" if upper else "lo", side), m)
        axis = norm(sub(q[1], q[0]))
        if axis[0] < 0:
            axis = mul(axis, -1)
        n.at(hinge).rot(axis, 0, ang, 0, 45, dref)
        root.add(n)


def belly_y(z):
    """The fuselage's underside at z, ventral fairing included (as fuselage())."""
    sm = lambda t: min(1.0, max(0.0, t)) ** 2 * (3 - 2 * min(1.0, max(0.0, t)))
    return fus_bottom(z) - 0.5 * sm((z - 13.5) / 4.5) * (1 - sm((z - 28.0) / 5.0))


def top_y(z):
    return _lerp([(r[0], r[1]) for r in S.FUSELAGE], z)


def blade(m, x, y, z, up, h, c_root, c_tip, sweep, t, uv):
    """A swept blade aerial standing on the skin at (x, y, z), `up` +1 above or -1 below:
    its root chord along z, tapering, its leading edge swept back `sweep` ft over its height."""
    def sec(f):
        c = c_root + f * (c_tip - c_root)
        z0 = z - c_root / 2 + f * sweep
        yy = y + up * f * h
        return [(x - t / 2, yy, z0), (x - t / 2, yy, z0 + c), (x + t / 2, yy, z0 + c), (x + t / 2, yy, z0)]
    a, b = sec(-0.05), sec(1.0)
    for k in range(4):
        q = [a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]]
        cc = tuple(sum(p[i] for p in q) / 4 for i in range(3))
        mid = (x, y + up * h / 2, z)
        n = norm(sub(cc, mid))
        if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), n) < 0:
            q = q[::-1]
        m.poly(q, [uv] * 4, n)
    tip = b if up > 0 else b[::-1]
    m.poly(tip[::-1] if up > 0 else tip, [uv] * 4, (0, up, 0))


def aerials(root):
    """The aerials (Dominie manual p141, "Layout of navigation components"; XS726, xs726_8):
    on the spine a swept VHF/UHF blade (z 20) and the long rail aerial on two posts over the
    engines (z 26.6-32.4); the two ADF loop aerials' low fairings and the upper IFF stub ahead
    of them; the VOR/LOC dipole on the fin's tip; under the belly the lower IFF and ADF sense
    blades and the marker aerial's plate."""
    m = Mesh()
    w, g, dk = sw("white"), sw("grey"), sw("dark")
    blade(m, 0.0, top_y(20.1) - 0.02, 20.1, 1, 0.85, 0.75, 0.3, 0.45, 0.06, w)
    blade(m, 0.0, top_y(5.6) - 0.02, 5.6, 1, 0.3, 0.3, 0.15, 0.12, 0.04, w)            # IFF upper
    for z0, z1 in ((26.6, 32.4),):                                                       # rail aerial
        for z in (z0, z1):
            y = top_y(z) - 0.02
            blade(m, 0.0, y, z, 1, 0.62, 0.22, 0.1, 0.12, 0.05, w)
        m.cylinder((0.0, top_y(z0) + 0.57, z0 + 0.05), (0.0, top_y(z1) + 0.57, z1 + 0.05), 0.025, 0.025, w, segs=8)
    for z in (11.2, 12.9):                                                               # ADF loops
        y = top_y(z)
        rbox_ext(m, (0.0, y + 0.015, z), (0.32, 0.06, 0.55), w)
    # the fin top's VOR/LOC dipole: two rods splayed forward from the tip's leading edge
    tip = (0.0, S.FIN_TIP_Y + 0.05, S.FIN_TIP_LE_Z + 0.35)
    for sx in (-1, 1):
        m.cylinder(tip, (sx * 0.75, S.FIN_TIP_Y + 0.12, S.FIN_TIP_LE_Z - 0.9), 0.025, 0.02, w, segs=6)
    m.cylinder((0.0, S.FIN_TIP_Y - 0.1, S.FIN_TIP_LE_Z + 0.35), tip, 0.04, 0.04, w, segs=8)
    # the periscopic sextant's mounting in the roof over the cabin's walkway (cabin.sextant; the
    # user): a flush ring, and the periscope's head standing in it, a short dome with its window
    # facing forward
    z = S.SEXTANT_Z
    y = top_y(z)
    rbox_ext(m, (0.0, y - 0.005, z), (0.36, 0.035, 0.36), g)
    m.cylinder((0.0, y + 0.02, z), (0.0, y + 0.16, z), 0.15, 0.14, dk, segs=16)
    m.cylinder((0.0, y + 0.16, z), (0.0, y + 0.24, z), 0.14, 0.06, dk, segs=16)
    rbox_ext(m, (0.0, y + 0.07, z - 0.12), (0.07, 0.07, 0.035), sw("lens_clear"))
    # under the belly
    blade(m, 0.0, belly_y(24.5) + 0.02, 24.5, -1, 0.6, 0.55, 0.25, 0.3, 0.05, g)       # IFF lower
    blade(m, 0.0, belly_y(15.2) + 0.02, 15.2, -1, 0.45, 0.6, 0.3, 0.35, 0.05, g)       # ADF No 2 sense
    rbox_ext(m, (0.0, belly_y(8.0) + 0.01, 8.0), (0.28, -0.05, 0.5), g)                 # marker (dome down)
    # the outside air temperature bulb under the nose (54): a short strut, its bulb pointing aft
    z = 4.6
    y = belly_y(z)
    m.cylinder((0.0, y + 0.03, z), (0.0, y - 0.16, z + 0.05), 0.03, 0.022, sw("metal"), segs=8)
    m.cylinder((0.0, y - 0.16, z - 0.03), (0.0, y - 0.16, z + 0.22), 0.025, 0.012, sw("metal"), segs=8)
    root.add(Node("aerials", m))


def rbox_ext(m, c, half, uv):
    """A low rounded fairing (a squashed superellipsoid), flat side down."""
    rows = []
    for i in range(7):
        v = math.pi / 2 * i / 6
        row = []
        for j in range(24):
            u = 2 * math.pi * j / 24
            cv, sv = math.cos(v), math.sin(v)
            e = 0.5
            f = lambda a, k: math.copysign(abs(a) ** k, a)
            row.append((c[0] + half[0] * f(cv, e) * f(math.cos(u), e), c[1] + half[1] * f(sv, e),
                        c[2] + half[2] * f(cv, e) * f(math.sin(u), e)))
        rows.append(row)
    m.grid(rows, lambda i, j, p: uv, out_hint=lambda q: (q[0] - c[0], q[1] - c[1] + 0.01, q[2] - c[2]), closed_j=True)


GLASS_UV = (0.5, 0.5)               # exterior_glass.png is one clear swatch
ICE_LIGHT = (9.95, -1.73)           # (z, y) of the ice inspection lights: one each side, below the
                                    # roundel ahead of the door (fanakit 33; the user), lighting the
                                    # leading edges
ICE_AIM_X = 8.0                     # where along the leading edge their beam is centred


def skin_hit(mesh, o, d):
    """The first point where the ray o + t d (t > 0) meets the mesh, and that triangle's normal
    turned to face back along the ray: (point, normal) or None."""
    best = None
    for a, b, c in mesh.t:
        p0, p1, p2 = mesh.v[a][0], mesh.v[b][0], mesh.v[c][0]
        e1, e2 = sub(p1, p0), sub(p2, p0)
        h = cross(d, e2)
        det = dot(e1, h)
        if abs(det) < 1e-12:
            continue
        f = 1.0 / det
        sv = sub(o, p0)
        u = f * dot(sv, h)
        if u < 0 or u > 1:
            continue
        q = cross(sv, e1)
        v = f * dot(d, q)
        if v < 0 or u + v > 1:
            continue
        t = f * dot(e2, q)
        if t > 1e-6 and (best is None or t < best[0]):
            n = norm(cross(e1, e2))
            best = (t, n if dot(n, d) < 0 else mul(n, -1))
    if best is None:
        return None
    return add(o, mul(d, best[0])), best[1]


def ice_light_at(fus, sx):
    """The ice inspection light's centre on the skin and the skin's outward normal there."""
    z, y = ICE_LIGHT
    return skin_hit(fus, (0.0, y, z), (float(sx), 0.0, 0.0))


def fittings(root, glass, fus):
    """Light fittings: the beacons on the fin's tip and the belly (a clear dome, white or red as
    selected, over a lamp and its reflector), the ice inspection lights in the fuselage's sides
    and the tail light.  The clear domes and lenses go in `glass` (exterior_glass.obj); the lamp
    windows in the wings are built with the wings (lamp_window)."""
    m = Mesh()
    dk, ch = sw("dark"), sw("chrome")

    def dome(base, up, r, h, k=10):
        """A clear dome on a ring at `base`, rising h along up (the glass), as rings of a half
        superellipse."""
        ref = (1.0, 0.0, 0.0) if abs(up[0]) < 0.9 else (0.0, 0.0, 1.0)
        u = norm(cross(up, ref))
        w = cross(up, u)
        rows = []
        for i in range(k + 1):
            a = 0.5 * math.pi * i / k
            rr, hh = r * math.cos(a) ** 0.7, h * math.sin(a)
            rows.append([add(add(base, mul(up, hh)), add(mul(u, max(rr, 1e-3) * math.cos(2 * math.pi * j / 20)),
                                                          mul(w, max(rr, 1e-3) * math.sin(2 * math.pi * j / 20))))
                         for j in range(20)])
        glass.grid(rows, lambda i, j, p: GLASS_UV, out_hint=lambda c: sub(c, base), closed_j=True)

    # the beacons: a dark base ring, inside the dome a lamp in a chrome reflector
    for p, up, r_base, r_dome, h_dome in (((0.0, -3.17, LOWER_BEACON_Z), (0.0, -1.0, 0.0), 0.26, 0.2, 0.22),
                                          ((0.0, S.FIN_TIP_Y - 0.03, UPPER_BEACON_Z), (0.0, 1.0, 0.0), 0.16, 0.13, 0.19)):
        top = add(p, mul(up, 0.08))
        m.cylinder(p, top, r_base, r_base * 0.93, dk, segs=20)
        m.cylinder(top, add(top, mul(up, 0.04)), r_dome * 0.85, r_dome * 0.55, ch, segs=16)
        m.cylinder(add(top, mul(up, 0.04)), add(top, mul(up, h_dome * 0.6)), r_dome * 0.22, r_dome * 0.2,
                   sw("lens_clear"), segs=10)
        dome(top, up, r_dome, h_dome)
    # the ice inspection lights: a chrome ring flush in the skin, the lamp's reflector behind a
    # flat clear lens
    for sx in (-1, 1):
        hit = ice_light_at(fus, sx)
        if hit is None:
            continue
        c, n = hit
        m.cylinder(add(c, mul(n, -0.01)), add(c, mul(n, 0.025)), 0.2, 0.185, ch, segs=20)
        m.cylinder(add(c, mul(n, 0.02)), add(c, mul(n, 0.027)), 0.15, 0.15, dk, segs=20, caps=True)
        m.cylinder(add(c, mul(n, 0.027)), add(c, mul(n, 0.03)), 0.13, 0.11, sw("chrome"), segs=20)
        m.cylinder(add(c, mul(n, 0.03)), add(c, mul(n, 0.06)), 0.04, 0.035, sw("lens_clear"), segs=10)
        dome(add(c, mul(n, 0.025)), n, 0.165, 0.045)
    # the tail light: a lamp under a clear lens at the end of the tail cone
    z_end = S.FUSELAGE[-1][0]
    y_mid = (S.FUSELAGE[-1][1] + S.FUSELAGE[-1][2]) / 2
    m.cylinder((0, y_mid, z_end - 0.05), (0, y_mid, z_end + 0.03), 0.12, 0.11, dk, segs=16)
    m.cylinder((0, y_mid, z_end + 0.03), (0, y_mid, z_end + 0.07), 0.04, 0.035, sw("lens_clear"), segs=10)
    dome((0, y_mid, z_end + 0.03), (0.0, 0.0, 1.0), 0.11, 0.08)
    root.add(Node("fittings", m))


UPPER_BEACON_Z = S.FIN_TIP_LE_Z + 0.9    # on the fin's tip, a quarter of its chord back
LOWER_BEACON_Z = 13.5
TAXI_INDEX = (5, 6)                 # generic_lights_switch: left and right taxy lamps (one switch each)
ACOLL_INDEX = ((1, 2), (3, 4))      # generic_lights_switch: (red, white) of the Upper and Lower beacons


def exterior_lights(o, fus):
    """X-Plane 12 parametric lights (as Laminar's own aircraft: a _pm and a _bb of each, colour,
    switch index, intensity in candela, beam direction and the cosine of its half-angle); the
    landing and taxy lamps light the ground themselves.  Positions in feet."""
    def light(kind, p, rgb, idx, cd, d, half_deg):
        from math import cos, radians, sqrt
        L = sqrt(sum(c * c for c in d))
        d = [c / L for c in d]
        for suffix in ("pm", "bb"):
            o.lights.append("LIGHT_PARAM airplane_%s_%s %.4f %.4f %.4f %g %g %g %d %dcd %.5f %.5f %.5f %.5f" % (
                kind, suffix, p[0] * FT, p[1] * FT, p[2] * FT, rgb[0], rgb[1], rgb[2], idx, cd,
                d[0], d[1], d[2], cos(radians(half_deg))))
    warm = (1.0, 0.92, 0.76)
    for sx, idx in ((-1, 0), (1, 1)):
        # landing lamp: a narrow beam, a little down; taxy lamp beside it, wider and toed in
        x = sx * S.LANDING_LAMP_X           # at the reflectors' bulbs (lamp_window)
        light("landing", (x, S.wing_y(abs(x)) - 0.08, S.wing_le_z(abs(x)) + 0.2), warm, idx, 400000,
              (sx * 0.03, -0.07, -1.0), 9)
        x = sx * S.TAXI_LAMP_X
        light("generic", (x, S.wing_y(abs(x)) - 0.08, S.wing_le_z(abs(x)) + 0.2), warm, TAXI_INDEX[idx], 50000,
              (-sx * 0.12, -0.12, -1.0), 22)
        # navigation lights in the wingtips: port red, starboard green, 110 degrees from ahead
        light("nav", (sx * NAV_X, S.wing_y(NAV_X), S.wing_le_z(NAV_X) + 0.12), (1, 0, 0) if sx < 0 else (0, 1, 0.1), 0, 400,
              (sx * 0.906, 0.0, -0.423), 62)
        # the WING (ice inspection) light: in the fuselage's side ahead of the door, shining
        # aft along the leading edge
        hit = ice_light_at(fus, sx)
        if hit:
            c = add(hit[0], mul(hit[1], 0.05))
            aim = (sx * ICE_AIM_X, S.wing_y(ICE_AIM_X), S.wing_le_z(ICE_AIM_X))
            light("generic", c, warm, 0, 2500, sub(aim, c), 14)
    # the white tail light, on the tail cone
    z_end, y_mid = S.FUSELAGE[-1][0], (S.FUSELAGE[-1][1] + S.FUSELAGE[-1][2]) / 2
    light("nav", (0.0, y_mid, z_end + 0.05), (1, 1, 1), 0, 250, (0.0, 0.0, 1.0), 85)
    # anti-collision: a beacon on the fin's tip (Upper) and one on the belly (Lower), each showing
    # white or red as its own WHITE / OFF / RED selector is set (the user).  Each colour is a
    # generic light; the panel script flashes generic_lights_switch[ACOLL_INDEX ...] as a
    # rotating beacon.
    for k, (y, z, up) in enumerate(((S.FIN_TIP_Y + 0.12, UPPER_BEACON_Z, 1.0), (-3.45, LOWER_BEACON_Z, -1.0))):
        red, white = ACOLL_INDEX[k]
        light("generic", (0.0, y, z), (1.0, 0.08, 0.04), red, 3000, (0.0, up, 0.0), 88)
        light("generic", (0.0, y, z), (1.0, 0.97, 0.92), white, 6000, (0.0, up, 0.0), 88)


DOOR_HANDLE_Y = -0.95                # the door's outside handle (fanakit 33)
DOOR_DREF = "hs125/door/ratio"      # 0 shut, 1 open (panel script)
DOOR_SLIDE_DEG = -85.0              # how far round the fuselage the door slides: up over the roof,
                                    # its lower edge clear of the opening
DOOR_IN = 0.2                       # ft it first moves inward: inside the vestibule's lining (radius
                                    # 3.0), so it slides up under the ceiling, never through the skin
                                    # (aft of the cockpit the sections are flatter than its circle)


def entry_door(root, door_mesh):
    """The plug-type entry door (PN Pt I Chap 8 para 1): it moves inward, then slides up and over
    on its tracks, under the vestibule's ceiling; and the folding ladder, hooked
    under the brackets on the vestibule floor while the door is open (para 2)."""
    zc = (S.DOOR_Z[0] + S.DOOR_Z[1]) / 2
    yc = (S.DOOR_Y[0] + S.DOOR_Y[1]) / 2
    xc = -math.sqrt(max(0.0, 3.17 ** 2 - yc ** 2))
    L = math.hypot(xc, yc)
    inward = (-xc / L * DOOR_IN, -yc / L * DOOR_IN, 0.0)
    n = root.add(Node("entry_door", door_mesh))
    # rotate first, about the fuselage's axis (it passes through the origin), so the inward
    # move is along the door's own normal wherever it has slid to
    # (keyframed, so each holds still outside its part of the travel: a two-value ANIM_rotate
    # over 0.3-1 extrapolated, turning the shut door 26 deg down, the user)
    n.rot_keys((0.0, 0.0, 1.0), [(0.0, 0.0), (0.3, 0.0), (1.0, DOOR_SLIDE_DEG)], DOOR_DREF)
    n.trans_keys([(0.0, (0.0, 0.0, 0.0)), (0.3, inward), (1.0, inward)], DOOR_DREF)
    # the ladder: two rails from the sill to the ground, six treads, rollers on the feet
    lad = Mesh()
    top_x, top_y = -1.7, S.DOOR_Y[0] + 0.05
    ground = -S.AXIS_HEIGHT
    bot_x = top_x - (top_y - ground) / math.tan(math.radians(66))
    al = sw("metal")
    for z in (zc - 0.55, zc + 0.55):
        lad.cylinder((top_x, top_y, z), (bot_x, ground + 0.12, z), 0.045, 0.045, al, segs=8)
        lad.cylinder((top_x + 0.05, top_y + 0.02, z), (top_x + 0.3, top_y + 0.02, z), 0.03, 0.03, al, segs=6)   # hooks
        lad.cylinder((bot_x - 0.05, ground + 0.12, z - 0.06), (bot_x - 0.05, ground + 0.12, z + 0.06), 0.12, 0.12,
                     sw("tyre"), segs=12)
    for k in range(1, 6):
        f = k / 6
        x, y = top_x + f * (bot_x - top_x), top_y + f * (ground + 0.12 - top_y)
        lad.box((x - 0.14, y - 0.03, zc - 0.55), (x + 0.14, y + 0.01, zc + 0.55), al)
    ln = root.add(Node("ladder", lad))
    # only once fully open; gone as it starts to shut.  (ANIM_show alone never hides: the part
    # is drawn unless something hides it, so it was always there, the user)
    ln.hide(-1.0, 0.999, DOOR_DREF).show(0.999, 1.0, DOOR_DREF)


def _glow_levels(node):
    """Everything on the wings' upper-surface area of the atlas (wings, flaps, ailerons,
    airbrakes, fixed trailing edges) takes the cabin lights' level for its lit texture; nothing
    else has any lit texture to show."""
    if node.mesh is not None and node.light is None and node.name.startswith(("wing", "flap", "aileron", "abrk", "airbrake")):
        node.light = (0, 1, CABIN_GLOW_DREF)
    for ch in node.children:
        _glow_levels(ch)


# ------------------------------------------------------------------ ambient occlusion
_ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
EXT_SCENE = os.path.join(_ROOT, ".cache", "bake", "exterior_scene.bin")
EXT_BAKED = os.path.join(_ROOT, "src", "baked")
# what the bake darkens: the wings' upper and lower surfaces, the fuselage and the fin, each side
# with texels of its own (the tailplane's upper and lower skins, and each nacelle's inner and
# outer sides, share theirs, so they only occlude)
AO_REGIONS = ("R_WTOP", "R_WBOT", "R_WBOT_S", "R_FUS", "R_FUS_S", "R_FIN", "R_FIN_S")
AO_KEEP = 0.25                         # full occlusion leaves this much of the paint's light
AO_KEEP_BODY = 0.5                     # on the fuselage and fin: the nacelles stand close beside the
                                       # fuselage, and at the wings' 0.25 their shade read as grime


def bake_scene(root):
    """The exterior's static triangles for tools/bake_exterior_ao.py: 15 floats each (xyz x3, uv
    x3) and a tag, 1 for a triangle wholly inside one of AO_REGIONS (baked onto its own atlas
    texels), 0 an occluder.
    Moving parts (gear, doors, ladder, fans, airbrakes) are left out.  Returns the hash."""
    import array
    import hashlib
    data, tags = array.array("f"), array.array("b")

    def walk(node, off):
        for a in node.anim:
            if a[0] == "trans" and a[1] == a[2]:
                off = add(off, a[1])
            elif node.name.startswith(("flap", "aileron", "wing", "elev", "rudder")):
                pass                                # control surfaces: as rest
            else:
                return
        if node.name.startswith(("gear", "door", "ladder", "fan", "airbrake", "entry_door", "aerials")):
            return
        m = node.mesh
        if m is not None and m.t:
            for t in m.t:
                vs = [m.v[i] for i in t]
                for v in vs:
                    data.extend(add(v[0], off))
                for v in vs:
                    data.extend(v[2])
                tags.append(1 if any(all(inside(b, v[2]) for v in vs) for b in boxes) else 0)
        for ch in node.children:
            walk(ch, off)

    def inside(b, uv):
        x, y = uv[0] * TEX, (1 - uv[1]) * TEX_H
        return b[0] <= x <= b[2] and b[1] <= y <= b[3]
    boxes = [globals()[n].box() for n in AO_REGIONS]
    walk(root, (0.0, 0.0, 0.0))
    os.makedirs(os.path.dirname(EXT_SCENE), exist_ok=True)
    with open(EXT_SCENE, "wb") as f:
        data.tofile(f)
    with open(EXT_SCENE.replace(".bin", "_tags.bin"), "wb") as f:
        tags.tofile(f)
    h = hashlib.sha1(data.tobytes() + tags.tobytes()).hexdigest()
    with open(EXT_SCENE.replace(".bin", ".json"), "w") as f:
        f.write('{"hash": "%s"}' % h)
    return h


def apply_ao(tex_path, h):
    """Darken the wings' paint by the baked occlusion (src/baked/exterior_ao.png), when the bake
    is of this geometry.  Returns whether it was applied."""
    import json
    meta = os.path.join(EXT_BAKED, "exterior_ao.json")
    img = os.path.join(EXT_BAKED, "exterior_ao.png")
    if not (os.path.exists(meta) and os.path.exists(img)) or json.load(open(meta)).get("hash") != h:
        return False
    from PIL import ImageChops
    im = Image.open(tex_path).convert("RGB")
    raw = Image.open(img).convert("L").resize(im.size)
    for name in AO_REGIONS:
        keep = AO_KEEP_BODY if name.startswith(("R_FUS", "R_FIN")) else AO_KEEP
        box = [int(v) for v in globals()[name].box()]
        ao = raw.crop(box).point(lambda v, k=keep: int(255 * (k + (1 - k) * v / 255)))
        part = ImageChops.multiply(im.crop(box), Image.merge("RGB", (ao,) * 3))
        im.paste(part, box[:2])
    im.save(tex_path)
    return True


def build(obj_path, tex_path, tex_name):
    paint(tex_path, tex_path.replace(".png", "_NML.png"))
    o = Obj(tex_name, texture_lit=tex_name.replace(".png", "_LIT.png"), texture_normal=tex_name.replace(".png", "_NML.png"))
    # GLOBAL_specular 1.0 as Laminar's own exteriors (Citation X fuselage.obj): without it the
    # specular is off, and the gloss paint looked flat matt (the user, the black scheme)
    o.header = ["GLOBAL_specular 1.0", "NORMAL_METALNESS"]
    r = o.root
    fus = fuselage()
    r.add(Node("fuselage", fus))
    entry_door(r, fus.door)
    glass = Mesh()                          # the lamps' clear covers (exterior_glass.obj, blended)
    for sx in (-1, 1):
        wing(r, sx, glass)
        tailplane(r, sx)
        nacelle(r, sx)
    fin(r)
    q = SkinQuery([n for n in r.children if n.name in ("fuselage", "wing0", "wing1", "wing_te0", "wing_te1", "flap_in0",
                                                      "flap_in1", "flap_out0", "flap_out1")])
    gear(r, 0, (0.0, -2.6, S.NOSE_GEAR_Z), 2.85, S.NOSE_TYRE_R, 0.22, (1, 0, 0), 95.0, 0.10)
    gear(r, 1, (-S.TRACK / 2, -2.9, S.MAIN_GEAR_Z), 2.35, S.MAIN_TYRE_R, 0.27, (0, 0, 1), 85.0, 0.14, door=(-1, 1.1), q=q)
    gear(r, 2, (S.TRACK / 2, -2.9, S.MAIN_GEAR_Z), 2.35, S.MAIN_TYRE_R, 0.27, (0, 0, 1), -85.0, 0.14, door=(1, 1.1), q=q)
    nose_doors(r, q)
    for sx in (-1, 1):
        airbrakes(r, sx)
    fittings(r, glass, fus)
    aerials(r)
    exterior_lights(o, fus)
    _glow_levels(r)
    h = bake_scene(r)
    global AO_APPLIED, AO_HASH
    AO_HASH = h
    AO_APPLIED = apply_ao(tex_path, h)
    write_glass(glass, os.path.join(os.path.dirname(obj_path), "exterior_glass.obj"))
    return o.write(obj_path)


def write_glass(m, path):
    """The lamps' clear covers and domes: one faintly blue clear swatch, very glossy, blended."""
    d = os.path.dirname(path)
    Image.new("RGBA", (16, 16), (225, 232, 240, 38)).save(os.path.join(d, "exterior_glass.png"))
    Image.new("RGBA", (16, 16), (128, 128, 12, 252)).save(os.path.join(d, "exterior_glass_NML.png"))
    o = Obj("exterior_glass.png", texture_normal="exterior_glass_NML.png")
    o.header = ["GLOBAL_specular 1.0", "NORMAL_METALNESS"]
    n = o.root.add(Node("glass", m))
    n.attrs = ["ATTR_no_shadow"]
    return o.write(path)


def _paint_livery(args):
    L, acf_dir, h = args
    d = os.path.join(acf_dir, "liveries", L["name"], "objects")
    os.makedirs(d, exist_ok=True)
    tex = os.path.join(d, "exterior.png")
    paint(tex, tex.replace(".png", "_NML.png"), L, lit=False)
    if h:
        apply_ao(tex, h)
    return L["name"]


def build_liveries(acf_dir):
    """Each scheme after the first (liveries.py) as an X-Plane livery: liveries/<name>/objects/
    exterior.png and its _NML (the lit texture is the aircraft's own).  After build()."""
    from multiprocessing import Pool
    jobs = [(L, acf_dir, AO_HASH if AO_APPLIED else None) for L in LV.LIVERIES[1:]]
    with Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        return pool.map(_paint_livery, jobs)
