#!/usr/bin/env python3
"""Orthographic views of the pedestal and the side consoles with a millimetre grid, for the user
to mark up (docs/shape-brief/).  Each view is clipped to a box so seats and walls in front don't
hide the part.

    python3 tools/shape_brief.py            # after python3 build.py

Grid: a line every 50 mm, labelled every 100 mm: along the fuselage from the instrument panel's
face (aft +), up from the cockpit floor, across from the centreline (starboard +).
"""
import os
import re
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import cockpit as C  # noqa: E402

FT = 0.3048
OBJ = os.path.join(ROOT, "build", "HS125 Dominie T1", "objects", "cockpit.obj")
OUT = os.path.join(ROOT, "docs", "shape-brief")
PANEL_M, FLOOR_M = C.PANEL_Z * FT, C.FLOOR_Y * FT
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# name, view, clip box (x0, y0, z0, x1, y1, z1 metres), title
VIEWS = [
    ("pedestal_side", "side", (-0.21, FLOOR_M + 0.01, 2.10, 0.21, 0.05, 2.80),
     "Pedestal and radio console from the port side (forward to the left)"),
    ("pedestal_aft", "front", (-0.26, FLOOR_M + 0.01, 2.10, 0.26, 0.05, 2.80),
     "Pedestal from behind, looking forward (port on the left)"),
    ("pedestal_top", "top", (-0.26, FLOOR_M + 0.01, 2.10, 0.26, -0.05, 2.80),
     "Pedestal from above (forward at the top)"),
    ("port_console_wall", "port", (-1.25, FLOOR_M + 0.01, 2.05, -0.60, 0.75, 3.35),
     "Port console and wall from inboard, looking outboard (forward to the right)"),
    ("port_console_top", "top", (-1.25, FLOOR_M + 0.01, 2.05, -0.55, 0.0, 3.35),
     "Port console from above (forward at the top)"),
    ("stbd_console_wall", "side", (0.60, FLOOR_M + 0.01, 2.05, 1.25, 0.75, 3.35),
     "Starboard console and wall from inboard, looking outboard (forward to the left)"),
    ("stbd_console_top", "top", (0.55, FLOOR_M + 0.01, 2.05, 1.25, 0.0, 3.35),
     "Starboard console from above (forward at the top)"),
]
PX = 1400          # long side of each render


def axes(view, box):
    """(horizontal, vertical) as (name, lo, hi, origin, flipped) in metres for the image's axes:
    lo..hi the box's extent along it; origin the zero of the labels; flipped if the axis runs
    right to left (or top to bottom)."""
    x0, y0, z0, x1, y1, z1 = box
    along = ("aft of panel", z0, z1, PANEL_M)
    up = ("above floor", y0, y1, FLOOR_M)
    across = ("from centreline", x0, x1, 0.0)
    return {"side": (along + (False,), up + (False,)),     # aft to the right
            "port": (along + (True,), up + (False,)),      # forward to the right
            "front": (across + (False,), up + (False,)),
            "top": (across + (False,), along + (True,))}[view]   # forward at the top


def render(name, view, box):
    w = PX
    ex = {"side": (box[5] - box[2], box[4] - box[1]), "port": (box[5] - box[2], box[4] - box[1]),
          "front": (box[3] - box[0], box[4] - box[1]), "top": (box[3] - box[0], box[5] - box[2])}[view]
    if ex[1] > ex[0]:
        w = int(PX * ex[0] / ex[1])
    out = os.path.join(OUT, name + "_raw.png")
    env = dict(os.environ, PREVIEW_CLIP=",".join("%.4f" % v for v in box), PREVIEW_NORMALS="1")
    r = subprocess.run(["blender", "-b", "-P", os.path.join(ROOT, "tools", "preview.py"), "--", OBJ, out, view, str(w)],
                       env=env, capture_output=True, text=True)
    if "ortho:" not in r.stdout:
        sys.exit(r.stdout[-2000:] + r.stderr[-2000:])
    return out


def grid(raw, view, box, title, dest):
    im = Image.open(raw).convert("RGB")
    W, H = im.size
    pad_l, pad_b, pad_t = 70, 50, 44
    canvas = Image.new("RGB", (W + pad_l + 20, H + pad_b + pad_t), (255, 255, 255))
    canvas.paste(im, (pad_l, pad_t))
    d = ImageDraw.Draw(canvas, "RGBA")
    f, fs = ImageFont.truetype(FONT, 15), ImageFont.truetype(FONT, 12)
    (hn, hlo, hhi, hor, hflip), (vn, vlo, vhi, vor, vflip) = axes(view, box)
    for k in range(-60, 61):
        v = k * 0.05
        # horizontal axis
        pos = hor + v
        if hlo <= pos <= hhi:
            t = (pos - hlo) / (hhi - hlo)
            x = pad_l + (1 - t if hflip else t) * W
            major = k % 2 == 0
            d.line([(x, pad_t), (x, pad_t + H)], fill=(255, 0, 0, 110 if major else 45), width=1)
            if major:
                d.text((x, pad_t + H + 4), "%d" % round(v * 1000), font=fs, fill=(0, 0, 0), anchor="mt")
        pos = vor + v
        if vlo <= pos <= vhi:
            t = (pos - vlo) / (vhi - vlo)
            y = pad_t + (t if vflip else 1 - t) * H
            major = k % 2 == 0
            d.line([(pad_l, y), (pad_l + W, y)], fill=(255, 0, 0, 110 if major else 45), width=1)
            if major:
                d.text((pad_l - 6, y), "%d" % round(v * 1000), font=fs, fill=(0, 0, 0), anchor="rm")
    d.text((pad_l, 8), title, font=f, fill=(0, 0, 0))
    d.text((pad_l + W / 2, pad_t + H + 24), "mm " + hn, font=fs, fill=(0, 0, 0), anchor="mt")
    d.text((8, pad_t - 18), "mm %s" % vn, font=fs, fill=(0, 0, 0))
    canvas.save(dest)
    os.remove(raw)


def main():
    os.makedirs(OUT, exist_ok=True)
    only = sys.argv[1] if len(sys.argv) > 1 else None
    for name, view, box, title in VIEWS:
        if only and not re.search(only, name):
            continue
        raw = render(name, view, box)
        grid(raw, view, box, title, os.path.join(OUT, name + ".png"))
        print("written", name)


if __name__ == "__main__":
    main()
