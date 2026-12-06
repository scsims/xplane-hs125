#!/usr/bin/env python3
"""Draws back the user's pedestal drawing (docs/shape-brief/hs125_pedestal.svg) as understood, in
millimetres, with the user's answers and the controls placed from PN Pt V Fig. G and the
photographs taken between the seats (dominie_cockpit_5, hs125_dominie_cockpit_3, dominie_cockpit_4,
dominie_cockpit_pedestal_rear), for confirmation before modelling:
docs/shape-brief/pedestal_interpretation.png.

    python3 tools/pedestal_sketch.py
"""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "shape-brief", "pedestal_interpretation.png")

# Sizes (the user): as high as the radio console's foot, as wide as the console at the front,
# and about 120% longer aft than the first reading (about the drawing's own proportions)
HEIGHT, WIDTH, LENGTH = 433.0, 378.0, 790.0
SX = LENGTH / (166.35 - 23.16)      # along, mm per drawing unit
SY = WIDTH / (99.93 - 8.59)         # across
SZ = HEIGHT / (193.75 - 118.14)     # up
FRONT, FLOOR, CL = 23.16, 193.75, (8.59 + 99.93) / 2
WHEEL_D = 0.9 * HEIGHT              # the elevator trim wheel (the user): 90% of the height ...
WHEEL_TOP = HEIGHT + 20             # ... standing a little above the top
WHEEL_X = None                      # its centre along (set below from the drawing)

# Each control: (label, along mm, across mm (+ starboard), height mm, where, colour key).  Across
# positions from the photographs between the seats, as fractions of the width from port (0) to
# starboard (1) (dominie_cockpit_5: port edge x 105, starboard 455 in its 480 px crop), heights
# and along positions from Fig. G and the drawing.  where: "top" (on the top), "aft" (on the aft
# end's curve or face), "side" (port side)
def frac(f):
    return (f - 0.5) * WIDTH


def bez(p0, p1, p2, p3, n=24):
    return [tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t ** 2 * c + t ** 3 * d
                  for a, b, c, d in zip(p0, p1, p2, p3)) for t in [i / n for i in range(n + 1)]]


def along(x): return (x - FRONT) * SX
def across(y): return (CL - y) * SY
def height(y): return (FLOOR - y) * SZ


PLATE = (along(58.88), along(115.19))          # the throttle plate's cutout, along
CURVE0 = along(141.92)                         # where the top starts curving down aft
AFT = along(166.35)                            # the aft face
AFT_TOP = height(147.01)                       # the aft face's top (the curve's foot)

ITEMS = [
    # on the top
    ("27 flight control selector switch", 60, frac(0.20), HEIGHT, "top", "misc"),
    ("26 aux. hydraulic handpump socket", 40, frac(0.07), HEIGHT, "top", "misc"),
    ("12 airbrake selector lever (black bar)", PLATE[0] + 20, frac(0.30), HEIGHT, "top", "lever"),
    ("9 throttle 1", PLATE[0] + 150, frac(0.55), HEIGHT, "top", "lever"),
    ("9 throttle 2", PLATE[0] + 150, frac(0.63), HEIGHT, "top", "lever"),
    ("11 handbrake lever (T-handle)", PLATE[0] + 120, frac(0.79), HEIGHT, "top", "lever"),
    ("24 elevator trim indicator", PLATE[1] - 40, frac(0.12), HEIGHT, "top", "trim"),
    ("23 rudder bias override switch (red guard)", PLATE[1] - 10, frac(0.25), HEIGHT, "top", "misc"),
    ("14 flaps indicator", CURVE0 - 40, frac(0.72), HEIGHT, "top", "flap"),
    # on the aft end
    ("13 flap selector lever", CURVE0 + 60, frac(0.72), HEIGHT - 40, "aft", "flap"),
    ("22 rudder trim handwheel", CURVE0 + 90, frac(0.17), HEIGHT - 80, "aft", "trim"),
    ("21 aileron trim indicator", AFT, frac(0.20), 250, "aft", "trim"),
    ("20 aileron trim handwheel", AFT, frac(0.20), 150, "aft", "trim"),
    ("15 HP cock levers", AFT, frac(0.57), 200, "aft", "cock"),
    ("19 pressurisation override lever", AFT, frac(0.27), 55, "aft", "cock"),
    ("18 fuel off / crossfeed / transfer lever", AFT, frac(0.45), 55, "aft", "cock"),
    ("16, 17 LP cock levers", AFT, frac(0.67), 55, "aft", "cock"),
]
COLS = {"misc": (90, 90, 90), "lever": (0, 0, 0), "trim": (20, 60, 160), "flap": (0, 120, 140), "cock": (160, 30, 20)}


def main():
    global WHEEL_X
    WHEEL_X = along(77.2)
    # plan outline: the drawing's (its starboard step removed: the user, it is flat)
    top = [(23.42, 8.59), (23.42, 99.93)]
    top += bez((23.42, 99.93), (25.73, 83.54), (35.05, 87.0), (42.94, 86.40))[1:]
    top += [(113.42, 86.21)]
    p = (113.42, 86.21); top += bez(p, (p[0] + 10.61, p[1] + 1.05), (p[0] + 10.44, p[1] + 5.14), (p[0] + 18.50, p[1] + 4.88))[1:]
    p = top[-1]; top += bez(p, (p[0] + 9.77, p[1] + 0.24), (p[0] + 9.61, p[1] - 4.40), (p[0] + 18.50, p[1] - 4.69))[1:]
    p = top[-1]; top += [(p[0] + 17.44, p[1] - 8.33), (p[0] + 17.44, 39.04), (115.81, 8.59)]
    plan = [(along(x), across(y)) for x, y in top]
    prof = [(0, 0), (0, HEIGHT), (PLATE[0], HEIGHT)]
    prof += [(PLATE[0] + (PLATE[1] - PLATE[0]) * k / 20, HEIGHT + 10 * (1 - ((2 * k / 20) - 1) ** 2)) for k in range(21)]
    prof += [(CURVE0, HEIGHT)]
    q = bez((141.92, 118.14), (155.14, 118.51), (166.53, 130.58), (166.35, 147.01))
    prof += [(along(x), height(y)) for x, y in q[1:]] + [(AFT, 0)]

    S = 0.62                                   # px per mm
    W, H = 1780, 1000
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
    GREY, ORANGE = (110, 110, 110), (200, 110, 0)

    def rect(box, **kw):
        (x0, y0), (x1, y1) = box
        d.rectangle([min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)], **kw)

    def dot(pt, col, r=5):
        d.ellipse([pt[0] - r, pt[1] - r, pt[0] + r, pt[1] + r], fill=col)

    # ---- top view
    ox, oyt = 230, 230
    T = lambda a, c: (ox + a * S, oyt - c * S)
    d.text((20, 10), "TOP VIEW: forward to the left, starboard at the top (mm from the front face and the centreline)",
           font=fb, fill=(0, 0, 0))
    d.polygon([T(a, c) for a, c in plan], outline=(0, 0, 0), fill=(236, 238, 240))
    rect([T(0, WIDTH / 2), T(60, -WIDTH / 2)], outline=GREY)
    d.text(T(-215, 185), "radio console's foot\non the front flat", font=f, fill=GREY)
    rect([T(PLATE[0], 125), T(PLATE[1], -120)], outline=(0, 0, 0), width=2)
    d.text(T(PLATE[0] + 5, 147), "throttle plate over its cutout", font=f, fill=(0, 0, 0))
    rect([T(WHEEL_X - WHEEL_D / 2, -WIDTH / 2 + 12), T(WHEEL_X + WHEEL_D / 2, -WIDTH / 2 - 6)], outline=COLS["trim"],
         fill=(215, 225, 250))
    d.text(T(WHEEL_X - WHEEL_D / 2, -WIDTH / 2 - 14), "25 elevator trim handwheel, inset in the port side: %.0f mm across"
           % WHEEL_D, font=f, fill=COLS["trim"])
    d.text(T(-215, -120), "port side flares\nout at the front,\nfloor to top, to clear\nthe inset wheel", font=f, fill=GREY)
    n = 0
    for label, a, c, h, where, k in ITEMS:
        if where != "top":
            continue
        n += 1
        dot(T(a, c), COLS[k])
        d.text(T(a, c), " " + label.split(" ")[0], font=f, fill=COLS[k])
    d.text(T(AFT + 20, 140), "the aft end: see the\naft view below", font=f, fill=GREY)
    # ---- side view
    oxs, oys = 230, 900
    Sd = lambda a, h: (oxs + a * S, oys - h * S)
    d.text((20, 445), "SIDE VIEW (from port): forward to the left (mm above the floor)", font=fb, fill=(0, 0, 0))
    d.polygon([Sd(a, h) for a, h in prof], outline=(0, 0, 0), fill=(236, 238, 240))
    d.line([Sd(-60, 0), Sd(LENGTH + 80, 0)], fill=GREY)
    d.line([Sd(0, HEIGHT), Sd(-60, HEIGHT + 220)], fill=GREY, width=2)
    d.line([Sd(60, HEIGHT), Sd(0, HEIGHT + 220)], fill=GREY, width=2)
    d.text(Sd(-215, HEIGHT + 200), "radio console", font=f, fill=GREY)
    wc = (WHEEL_X, WHEEL_TOP - WHEEL_D / 2)
    x, y = Sd(*wc); R = WHEEL_D / 2 * S
    d.ellipse([x - R, y - R, x + R, y + R], outline=COLS["trim"], width=2)
    d.text(Sd(wc[0] - 120, wc[1] + 20), "25 elevator trim handwheel:\n%.0f mm across (90%% of the height),\n"
           "its rim 20 mm above the top" % WHEEL_D, font=f, fill=COLS["trim"])
    d.text(Sd(PLATE[0], HEIGHT + 40), "throttle plate: flat sheet, very slightly arched", font=f, fill=(0, 0, 0))
    for label, a, c, h, where, k in ITEMS:
        dot(Sd(a, h), COLS[k], 4)
    d.text(Sd(AFT + 15, 40), "LP cock, crossfeed and\npressn. override levers", font=f, fill=COLS["cock"])
    d.text((20, oys + 30), "%.0f mm long to the aft face (about 120%% longer than before), %.0f mm wide at the front, %.0f mm high"
           % (LENGTH, WIDTH, HEIGHT), font=f, fill=GREY)
    # ---- aft view (looking forward from between the seats)
    oxa, oya = 1080, 900
    A = lambda c, h: (oxa + c * S, oya - h * S)      # port on the left, as seen from the seats
    d.text((870, 445), "AFT VIEW (from between the seats, looking forward)", font=fb, fill=(0, 0, 0))
    rect([A(-WIDTH / 2, 0), A(WIDTH / 2, HEIGHT)], outline=(190, 190, 190))
    rect([A(-WIDTH / 2, 0), A(WIDTH / 2, AFT_TOP)], outline=(0, 0, 0), fill=(236, 238, 240))
    d.text(A(-WIDTH / 2 + 10, HEIGHT + 40), "the top's edge (outline), the aft face (filled)", font=f, fill=GREY)
    rect([A(-WIDTH / 2 - 22, WHEEL_TOP), A(-WIDTH / 2 - 6, WHEEL_TOP - WHEEL_D)], outline=COLS["trim"], fill=(215, 225, 250))
    d.text(A(-WIDTH / 2 - 160, WHEEL_TOP + 22), "elevator trim\nwheel (port)", font=f, fill=COLS["trim"])
    d.line([A(0, 0), A(0, HEIGHT)], fill=(220, 220, 220))
    ys = 0
    for label, a, c, h, where, k in ITEMS:
        dot(A(c, h), COLS[k], 5)
        d.text(A(c, h), " " + label.split(" ")[0], font=f, fill=COLS[k])
    d.text(A(-WIDTH / 2, -14), "port", font=f, fill=GREY)
    d.text(A(WIDTH / 2 - 50, -14), "starboard", font=f, fill=GREY)
    # key
    ky = 470
    for label, a, c, h, where, k in ITEMS:
        d.text((1330, ky), "%s  (%s, %+.0f mm)" % (label, where, c), font=f, fill=COLS[k])
        ky += 17
    d.text((1330, ky + 6), "PN Pt V Fig. G numbers.  Across: from the\nphotographs between the seats.  Heights on\n"
           "the aft end: estimates.", font=f, fill=ORANGE)
    d.text((20, H - 30), "Orange: still to be confirmed.  The photographs show the aft end nearly as wide as the front; "
           "the drawing tapers it.", font=f, fill=ORANGE)
    im.save(OUT)
    print("written", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
