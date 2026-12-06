"""The flight reference cards in the cockpit (the user): the A5 check-list cards of
tools/checklists.py on a clipboard hung from the port windscreen strut, swung up towards the
1st pilot's eye.  Clicking the right half of the card turns to the next
card, the left half to the previous one, the clip stows the board (and brings it back).  The speeds
strip at each card's foot is filled in, as a pilot would in pencil, for the actual weight and flap
(Dominie_cards.lua).

Made from src/cards/ (pages and the strip's boxes, written by tools/checklists.py): the pages are
aged into period card stock in one texture (kneecards.png) with pencilled digits; the board and
the pages are kneecards.obj; the click zones are in the cockpit object (cockpit.card_clicks).
"""
import json
import math
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from .obj8 import Mesh, Node, Obj, add, sub, mul, dot, cross, norm

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CARDS = os.path.join(ROOT, "src", "cards")
HERSHEY = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "hershey_futural.json")

PAGE_DREF = "hs125/card/page"
STOW_DREF = "hs125/card/stowed"
DIGIT_DREF = "hs125/card/digits[%d]"

# A5, in feet
A5_W, A5_H = 148.0 / 304.8, 210.0 / 304.8
# Placement (cockpit feet: x right, y up, z aft; the user): hung by its bulldog clip from the port
# windscreen strut (cockpit.strut_line, the channel that runs from the wall under the coaming),
# its top along the strut HANG_S0 in from the wall end, and swung up about the strut HANG_TILT deg,
# its foot aft towards the pilot, so it faces the pilot's eye (about 22 deg off square).  It
# hides the battery selector and the left of the panel from the seat (the user doesn't mind).
# More tilt meets the yoke's left horn; at 15 deg only with the column 75% or more forward and a
# little right roll.  (Earlier places, in the scan view or by the thigh, could not face the pilot
# well or were awkward to look at.)
DEFAULT_EYE = (-1.15, 1.85, 9.10)       # spec.PILOT_EYE
HANG_S0 = 0.20                           # ft along the strut from the wall to the board's outboard edge
HANG_TILT = 15.0                         # deg: the card swung up about the strut, its foot aft
HANG_OFF = 0.03                          # ft aft of the strut's web
# the stowage pocket: standing on the sill's shelf just aft of the strut, outboard of the card
# and inboard of the DV window's tracks: z from, to; inboard face, outboard face (ft inboard of
# the skin); height
POCKET = (7.72, 8.00, 0.15, 0.095, 0.15)
SCAN_EYE = (-1.15, 1.85 + 0.066, 9.10 + 0.262)
BOARD = (0.04, 0.035, 0.022)          # the board's margin round the card at the sides, top extra, thickness

TEX = 4096
PAGE_PX = (768, 1088)                 # a page's cell in the texture (tools/checklists.py SIM_PX)
COLS = 5
GLYPH_Y, GLYPH_CELL = 3300, (96, 144)  # the pencilled digits' cells, below the pages
SWATCH = {"board": (3500, 3300), "clip": (3600, 3300), "edge": (3700, 3300)}   # flat colours, 64 px squares
SWATCH_COL = {"board": (58, 46, 36), "clip": (196, 198, 200), "edge": (214, 204, 178)}


def frame():
    """The card's centre, right, up and normal (towards the pilot), unit vectors in cockpit feet:
    its top edge along the port windscreen strut, swung up HANG_TILT about it."""
    from . import cockpit as C
    (xw, zw), (xa, za) = C.strut_line(-1)
    right = norm((xa - xw, 0.0, za - zw))            # along the strut, inboard
    aft = (-right[2], 0.0, right[0])                 # square to it in plan, aft
    t = math.radians(HANG_TILT)
    n = norm(add(mul(aft, math.cos(t)), (0.0, math.sin(t), 0.0)))
    up = norm(cross(n, right))
    bm, bt, _th = BOARD
    top = add(add((xw, C.STRUT_Y[1] + 0.01, zw), mul(right, HANG_S0 + A5_W / 2 + bm)), mul(aft, HANG_OFF))
    return sub(top, mul(up, A5_H / 2 + bm + bt)), right, up, n


def card_point(u, v, d=0.0):
    """A point on the card: u ft right of its centre, v ft up, d ft out towards the eye."""
    c, r, up, n = frame()
    return add(add(add(c, mul(r, u)), mul(up, v)), mul(n, d))


def _uv(px, py):
    return (px / TEX, 1.0 - py / TEX)


def _quad(m, corners_uv, n):
    """A quad from four (point, (u, v)) pairs, wound to face n."""
    pts = [p for p, _ in corners_uv]
    uvs = [t for _, t in corners_uv]
    w = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
    if dot(w, n) < 0:
        pts, uvs = pts[::-1], uvs[::-1]
    m.poly(pts, uvs, n)


def _swatch_uv(name):
    x, y = SWATCH[name]
    return _uv(x + 32, y + 32)


def _box(m, lo, hi, name):
    """A box in the card's own axes: lo, hi as (u, v, d)."""
    c, r, up, n = frame()
    uv = _swatch_uv(name)
    P = lambda u, v, d: card_point(u, v, d)
    (u0, v0, d0), (u1, v1, d1) = lo, hi
    faces = [((u0, v0, d1), (u1, v0, d1), (u1, v1, d1), (u0, v1, d1), n),
             ((u0, v0, d0), (u0, v1, d0), (u1, v1, d0), (u1, v0, d0), mul(n, -1)),
             ((u0, v1, d0), (u0, v1, d1), (u1, v1, d1), (u1, v1, d0), up),
             ((u0, v0, d0), (u1, v0, d0), (u1, v0, d1), (u0, v0, d1), mul(up, -1)),
             ((u1, v0, d0), (u1, v1, d0), (u1, v1, d1), (u1, v0, d1), r),
             ((u0, v0, d0), (u0, v0, d1), (u0, v1, d1), (u0, v1, d0), mul(r, -1))]
    for a, b, cc, d, nrm in faces:
        _quad(m, [(P(*a), uv), (P(*b), uv), (P(*cc), uv), (P(*d), uv)], nrm)


def fields():
    with open(os.path.join(CARDS, "fields.json")) as f:
        return json.load(f)


# ------------------------------------------------------------------ texture
def _paper(w, h, seed):
    """Period card stock: warm off-white, a fine fibre grain, a slight yellowing towards the
    edges, the corners grubby from handling, a few foxing spots."""
    rnd = random.Random(seed)
    base = Image.new("RGB", (w, h), (234, 226, 203))
    grain = Image.effect_noise((w, h), 22).filter(ImageFilter.GaussianBlur(0.6))
    fib = Image.new("L", (w, h), 128)
    d = ImageDraw.Draw(fib)
    for _ in range(int(w * h / 900)):
        x, y = rnd.uniform(0, w), rnd.uniform(0, h)
        a, L = rnd.uniform(0, math.pi), rnd.uniform(4, 16)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=rnd.choice((112, 118, 140, 146)), width=1)
    tex = Image.blend(grain, fib, 0.5)                                  # both centred on 128
    shade = tex.point(lambda v: int(255 - max(0, 128 - v) * 0.3))      # the darker grain only
    out = ImageChops.multiply(base, Image.merge("RGB", (shade,) * 3))
    # yellowing and grime towards the edges and corners
    edge = Image.new("L", (w, h), 0)
    ed = ImageDraw.Draw(edge)
    for k in range(40):
        ed.rectangle([k, k, w - 1 - k, h - 1 - k], outline=int(60 * (1 - k / 40) ** 2))
    for cx, cy in ((0, 0), (w, 0), (0, h), (w, h)):
        r = rnd.uniform(70, 130)
        blot = Image.new("L", (w, h), 0)
        ImageDraw.Draw(blot).ellipse([cx - r, cy - r, cx + r, cy + r], fill=34)
        edge = ImageChops.lighter(edge, blot.filter(ImageFilter.GaussianBlur(40)))
    edge = edge.filter(ImageFilter.GaussianBlur(6))
    tint = Image.new("RGB", (w, h), (176, 150, 104))
    out = Image.composite(ImageChops.multiply(out, tint).point(lambda v: min(255, int(v * 1.35))), out, edge)
    # foxing
    fox = Image.new("L", (w, h), 0)
    fd = ImageDraw.Draw(fox)
    for _ in range(rnd.randint(3, 8)):
        x, y, r = rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(2, 7)
        fd.ellipse([x - r, y - r, x + r, y + r], fill=rnd.randint(30, 70))
    fox = fox.filter(ImageFilter.GaussianBlur(2.5))
    out = Image.composite(Image.new("RGB", (w, h), (160, 120, 70)), out, fox)
    return out


def _age_page(img, seed):
    """A printed page on the card stock: the print a little soft and not quite black, as
    letterpress or offset litho on board."""
    w, h = img.size
    ink = img.convert("RGB").filter(ImageFilter.GaussianBlur(0.55))
    ink = ink.point(lambda v: int(32 + v * (223.0 / 255.0)))            # black ink reads as dark grey
    return ImageChops.multiply(_paper(w, h, seed), ink)


def _pencil_glyphs(atlas):
    """Pencilled digits 0-9 (Hershey strokes, slanted, a wobble and a graphite grain), white-free:
    the glyph is the alpha."""
    with open(HERSHEY) as f:
        H = json.load(f)
    cw, ch = GLYPH_CELL
    ss = 4
    rnd = random.Random(1964)
    for dg in range(10):
        g = H[str(dg)]
        im = Image.new("L", (cw * ss, ch * ss), 0)
        d = ImageDraw.Draw(im)
        k = ch * ss * 0.62 / 21.0                       # cap height 62% of the cell
        ox = cw * ss / 2 - (g["l"] + g["w"] / 2) * k + 2 * ss
        oy = ch * ss * 0.18
        shear = 0.2
        for st in g["s"]:
            pts = []
            for x, y in st:
                yy = oy + (y + 12) * k
                xx = ox + x * k + shear * (ch * ss * 0.6 - yy)
                pts.append((xx + rnd.uniform(-1.2, 1.2) * ss, yy + rnd.uniform(-1.2, 1.2) * ss))
            d.line(pts, fill=245, width=int(5.5 * ss), joint="curve")
            for p in (pts[0], pts[-1]):
                r = 2.7 * ss
                d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=245)
        im = im.resize((cw, ch), Image.LANCZOS)
        grain = Image.effect_noise((cw, ch), 60).point(lambda v: 185 + v // 4)
        alpha = ImageChops.multiply(im, grain.convert("L"))
        cell = Image.new("RGBA", (cw, ch), (62, 62, 70, 0))
        cell.putalpha(alpha)
        atlas.paste(cell, (dg * cw, GLYPH_Y), cell)


def texture(path):
    meta = fields()
    atlas = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    for k in range(meta["pages"]):
        page = Image.open(os.path.join(CARDS, "page_%02d.png" % k)).resize(PAGE_PX, Image.LANCZOS)
        col, row = k % COLS, k // COLS
        atlas.paste(_age_page(page, 100 + k).convert("RGBA"), (col * PAGE_PX[0], row * PAGE_PX[1]))
    _pencil_glyphs(atlas)
    for name, (x, y) in SWATCH.items():
        atlas.paste(Image.new("RGBA", (64, 64), SWATCH_COL[name] + (255,)), (x, y))
    atlas.save(path)


# ------------------------------------------------------------------ object
def _page_uv(k, fx, fy):
    """UV of a point fx, fy (0-1 from the page's top left) of page k."""
    col, row = k % COLS, k // COLS
    return _uv(col * PAGE_PX[0] + fx * PAGE_PX[0], row * PAGE_PX[1] + fy * PAGE_PX[1])


def pocket_box():
    """The pocket on the sill's shelf: (z0, z1, d_in, d_out, y0, y1)."""
    from . import cockpit as C
    z0, z1, d_in, d_out, h = POCKET
    return z0, z1, d_in, d_out, C.SILL_Y, C.SILL_Y + h


def bulldog_mesh():
    """A bulldog clip across the board's top (the user: like a real clipboard's): the steel back
    plate behind the board, the sprung hinge barrel along the top, the curved front jaw pressing
    the cards with a rolled lip, and the wire handle looped up from the barrel's ends."""
    m = Mesh()
    bm, bt, th = BOARD
    vt = A5_H / 2 + bm + bt
    uv = _swatch_uv("clip")
    w = 0.105
    P = lambda u, v, d: card_point(u, v, d)
    c, r, up, n = frame()
    _box(m, (-w, vt - 0.075, -th - 0.005), (w, vt + 0.004, -th), "clip")                 # back plate
    # the barrel: a cylinder along the top edge
    m.cylinder(P(-w, vt + 0.006, -th / 2), P(w, vt + 0.006, -th / 2), 0.016, 0.016, uv, segs=12)
    # the front jaw: a curved plate from the barrel down onto the cards
    prof = [(vt + 0.012, 0.006), (vt + 0.002, 0.02), (vt - 0.025, 0.024), (vt - 0.055, 0.017), (vt - 0.08, 0.009)]
    rows = [[P(u, v, d) for u in (-w, -w / 2, 0.0, w / 2, w)] for v, d in prof]
    m.grid(rows, lambda i, j, p: uv, out_hint=lambda q: add(n, mul(up, 0.3)))
    m.cylinder(P(-w, vt - 0.082, 0.009), P(w, vt - 0.082, 0.009), 0.006, 0.006, uv, segs=8)   # the rolled lip
    # the wire handle, looped up and back from the barrel's ends
    for s_ in (-1, 1):
        m.cylinder(P(s_ * (w + 0.002), vt + 0.006, -th / 2), P(s_ * (w + 0.012), vt + 0.006, -th / 2), 0.007, 0.007, uv, segs=8)
    pts = [(-w - 0.012, vt + 0.006, -th / 2), (-w - 0.012, vt + 0.05, -th / 2 - 0.012), (-w + 0.01, vt + 0.085, -th / 2 - 0.02),
           (w - 0.01, vt + 0.085, -th / 2 - 0.02), (w + 0.012, vt + 0.05, -th / 2 - 0.012), (w + 0.012, vt + 0.006, -th / 2)]
    for a, b in zip(pts, pts[1:]):
        m.cylinder(P(*a), P(*b), 0.005, 0.005, uv, segs=8)
    return m


def pocket_mesh(with_cards):
    """The stowage pocket standing on the sill's shelf beside the card: a dark leather-board
    holder; with the cards in it, their top edges show above its rim."""
    from . import cockpit as C
    z0, z1, d_in, d_out, y0, y1 = pocket_box()
    if with_cards:
        lo, hi = (z0 + 0.03, y0 + 0.02, d_out + 0.012), (z1 - 0.03, y1 + 0.035, d_in - 0.012)
        name = "edge"
    else:
        lo, hi = (z0, y0, d_out), (z1, y1, d_in)
        name = "board"
    m = Mesh()
    uv = _swatch_uv(name)
    (za, ya, da), (zb, yb, db) = lo, hi
    W = lambda z, y, d: C._wall(z, y, -1, d)
    centre = W((za + zb) / 2, (ya + yb) / 2, (da + db) / 2)
    faces = [((za, ya, db), (zb, ya, db), (zb, yb, db), (za, yb, db)),          # inboard face
             ((za, ya, da), (za, yb, da), (zb, yb, da), (zb, ya, da)),
             ((za, yb, da), (zb, yb, da), (zb, yb, db), (za, yb, db)),          # top
             ((za, ya, da), (za, yb, da), (za, yb, db), (za, ya, db)),          # forward end
             ((zb, ya, da), (zb, ya, db), (zb, yb, db), (zb, yb, da))]          # aft end
    for f in faces:
        q = [W(*pt) for pt in f]
        fc = mul(add(add(q[0], q[1]), add(q[2], q[3])), 0.25)
        _quad(m, [(pt, uv) for pt in q], norm(sub(fc, centre)))
    return m


def build(path):
    """kneecards.obj: the board, its clip and arm, the pages (one shown at a time) and the
    pencilled speeds."""
    meta = fields()
    npages = meta["pages"]
    pw, ph = meta["page_pt"]
    o = Obj("kneecards.png")
    o.header = ["GLOBAL_specular 0.1"]
    top = Node("cards_board")
    top.hide(0.5, 1.5, STOW_DREF)
    c, r, up, n = frame()
    bm, bt, th = BOARD
    m = Mesh()
    _box(m, (-A5_W / 2 - bm, -A5_H / 2 - bm, -th), (A5_W / 2 + bm, A5_H / 2 + bm + bt, 0.0), "board")
    m.merge(bulldog_mesh())
    # the pages under the top one: a thin block of card edges
    _box(m, (-A5_W / 2, -A5_H / 2, 0.0), (A5_W / 2, A5_H / 2, 0.006), "edge")
    top.add(Node("cards_board_mesh", m))
    for k in range(npages):
        pm = Mesh()
        corners = [((-A5_W / 2, -A5_H / 2), (0, 1)), ((A5_W / 2, -A5_H / 2), (1, 1)), ((A5_W / 2, A5_H / 2), (1, 0)),
                   ((-A5_W / 2, A5_H / 2), (0, 0))]
        _quad(pm, [(card_point(u, v, 0.0065), _page_uv(k, fx, fy)) for (u, v), (fx, fy) in corners], n)
        pn = Node("card_page_%02d" % k, pm)
        pn.hide(-99, k - 0.5, PAGE_DREF).hide(k + 0.5, 99, PAGE_DREF)
        top.add(pn)
    # the pencilled figures: every card page has the strip in the same place (not the cover)
    figs = Node("cards_figures")
    figs.hide(-99, 0.5, PAGE_DREF)
    rnd = random.Random(7)
    sx, sy = A5_W / pw, A5_H / ph
    idx = 0
    cw, ch = GLYPH_CELL
    for name in meta["order"]:
        x, y, w, h = meta["boxes"][name]
        nd = meta["digits"][name]
        for j in range(nd):
            u0 = -A5_W / 2 + (x + w * j / nd) * sx
            u1 = -A5_W / 2 + (x + w * (j + 1) / nd) * sx
            v1 = A5_H / 2 - y * sy
            v0 = A5_H / 2 - (y + h) * sy
            uc, vc = (u0 + u1) / 2 + rnd.uniform(-0.002, 0.002), (v0 + v1) / 2 + rnd.uniform(-0.002, 0.002)
            hw, hh = (u1 - u0) * 0.62, (v1 - v0) * 0.72
            tilt = math.radians(rnd.uniform(-4, 4))
            ca, sa = math.cos(tilt), math.sin(tilt)
            pos = Node("card_fig_%d" % idx)
            for dg in range(10):
                gm = Mesh()
                q = []
                for (a, b), (fx, fy) in (((-hw, -hh), (0, 1)), ((hw, -hh), (1, 1)), ((hw, hh), (1, 0)), ((-hw, hh), (0, 0))):
                    u, v = uc + a * ca - b * sa, vc + a * sa + b * ca
                    q.append((card_point(u, v, 0.0075), _uv(dg * cw + fx * cw, GLYPH_Y + fy * ch)))
                _quad(gm, q, n)
                g = Node("card_fig_%d_%d" % (idx, dg), gm)
                g.hide(-99, dg - 0.5, DIGIT_DREF % idx).hide(dg + 0.5, 99, DIGIT_DREF % idx)
                pos.add(g)
            figs.add(pos)
            idx += 1
    top.add(figs)
    o.root.add(top)
    # the stowage pocket on the sill (always there), the cards' edges in it when stowed; the
    # board itself hangs from the strut by its clip
    o.root.add(Node("cards_pocket", pocket_mesh(False)))
    pk = Node("cards_pocket_cards", pocket_mesh(True))
    pk.hide(-99, 0.5, STOW_DREF)
    o.root.add(pk)
    o.write(path)
    return npages, idx


def click_zones(root, Node_, Mesh_):
    """The cards' click zones (in the cockpit object, invisible): the left half back a card, the
    right half on, the clip stows the board in the pocket on the sill; clicking the pocket brings
    it back."""
    c, r, up, n = frame()
    from . import cockpit as C
    z0, z1, d_in, d_out, y0, y1 = pocket_box()
    m = Mesh_()
    q = [C._wall(z, y, -1, d_in + 0.01) for z, y in ((z0, y0), (z1, y0), (z1, y1 + 0.05), (z0, y1 + 0.05))]
    pn = (1.0, 0.0, 0.0)
    if dot(cross(sub(q[1], q[0]), sub(q[2], q[0])), pn) < 0:
        q = q[::-1]
    m.poly(q, [(0.0, 0.0)] * 4, pn)
    z = Node_("cards_unstow", m)
    z.invisible = True
    z.manip = "ATTR_manip_command button hs125/card/stow Flight reference cards: take them out of the pocket"
    z.hide(-99, 0.5, STOW_DREF)
    root.add(z)
    tip = "Flight reference cards: right half next card, left half previous; the clip stows them"
    for name, (u0, u1, v0, v1), manip, stowed in (
            ("cards_prev", (-A5_W / 2, 0.0, -A5_H / 2, A5_H / 2 - 0.02), "hs125/card/prev", False),
            ("cards_next", (0.0, A5_W / 2, -A5_H / 2, A5_H / 2 - 0.02), "hs125/card/next", False),
            ("cards_stow", (-0.13, 0.13, A5_H / 2 - 0.02, A5_H / 2 + BOARD[0] + BOARD[1] + 0.1), "hs125/card/stow", False)):
        m = Mesh_()
        d = 0.02 if not stowed else -0.01
        pts = [card_point(u0, v0, d), card_point(u1, v0, d), card_point(u1, v1, d), card_point(u0, v1, d)]
        w = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
        if dot(w, n) < 0:
            pts = pts[::-1]
        m.poly(pts, [(0.0, 0.0)] * 4, n)
        z = Node_(name, m)
        z.invisible = True
        z.manip = "ATTR_manip_command button %s %s" % (manip, tip)
        if stowed:
            z.hide(-99, 0.5, STOW_DREF)
        else:
            z.hide(0.5, 1.5, STOW_DREF)
        root.add(z)
