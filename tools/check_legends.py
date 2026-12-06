#!/usr/bin/env python3
"""Check that no painted legend is covered by a control, or by another legend (the user).

    .venv/bin/python tools/check_legends.py [--png]

Builds the cockpit into .cache/legends/ (textures and OBJ), recording every legend the painter
writes (its box in the atlas).  Each painted frame's raised parts (lamp bezels, switch nuts, knobs,
guards: triangles standing up to 0.08 ft proud of the frame's surface, at their rest pose) are
drawn into a mask in the frame's own atlas area; a legend is reported when the mask covers more
than a few per cent of its box (shrunk a little, as the painted glyphs do not fill it).  Legends
whose boxes overlap each other are reported too.  --png writes .cache/legends/<frame>.png with
the mask (red) and the legend boxes (green, or yellow when reported) over the texture.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from PIL import Image, ImageDraw  # noqa: E402

from dominie import cockpit as C  # noqa: E402
from dominie import obj8  # noqa: E402

OUT = os.path.join(ROOT, ".cache", "legends")
SHRINK = 0.12            # of each box's width and height, off each side
COVER = 0.06             # fraction of a box the mask may cover
RAISE = (0.004, 0.08)    # ft: a triangle counts if it stands this far proud (its highest point)
TEXTS = []


def record_engrave(orig):
    def f(self, xy, s, px, col, lit):
        H = self.hershey()
        ch = 0.72 * px
        k = ch / 21.0
        lines = s.split("\n")
        lh = ch * 1.5
        w = max(sum(H.get(c, H[" "])["w"] for c in line) * k for line in lines)
        h = lh * (len(lines) - 1) + ch
        TEXTS.append((s, (xy[0] - w / 2, xy[1] - h / 2, xy[0] + w / 2, xy[1] + h / 2)))
        return orig(self, xy, s, px, col, lit)
    return f


def record_text(orig):
    def f(self, xy, s, px, col=None, lit=True, mixed=False):
        n = len(TEXTS)
        r = orig(self, xy, s, px, col, lit, mixed)
        if len(TEXTS) == n:                       # printed (TrueType), not engraved
            bb = self.d.raw.multiline_textbbox(xy, s, font=self.font(px), anchor="mm", align="center", spacing=1) \
                if hasattr(self.d, "raw") else None
            if bb:
                TEXTS.append((s, bb))
        return r
    return f


def walk(node, off, out):
    o = off
    for a in node.anim:
        if a[0] == "trans" and a[1] == a[2]:
            o = (o[0] + a[1][0], o[1] + a[1][1], o[2] + a[1][2])
    # needles and hubs sweep over their own dials' figures; the fire guards cover their
    # selectors' legends by design (lifted, they show them)
    if node.mesh is not None and not node.invisible and not any(k in node.name for k in ("needle", "_hub", "fire_guard")):
        m = node.mesh
        for tri in m.t:
            out.append((tuple(C.add(m.v[k][0], o) for k in tri), tuple(m.v[k][2] for k in tri)))
    for ch in node.children:
        walk(ch, o, out)


def main():
    png = "--png" in sys.argv
    os.makedirs(OUT, exist_ok=True)
    C.Painter.engrave = record_engrave(C.Painter.engrave)
    C.Painter.text = record_text(C.Painter.text)
    captured = {}
    orig_write = obj8.Obj.write

    def write(self, path):
        captured["root"] = self.root
        return orig_write(self, path)
    obj8.Obj.write = write
    C.build(os.path.join(OUT, "cockpit.obj"), OUT, "cockpit.png", "cockpit_LIT.png")
    tris = []
    walk(captured["root"], (0.0, 0.0, 0.0), tris)
    tex = Image.open(os.path.join(OUT, "cockpit.png")).convert("RGB") if png else None
    faces = {}
    for d in C.DIALS:
        faces.setdefault(d["fr"].name, []).append((d["a"], d["b"], d["r"] * 0.97))
    for h in list(C.HORIZONS) + list(C.COMPASSES):
        faces.setdefault("main", []).append((h[1], h[2], h[3] * 0.97))
    bad = 0
    for fr in C.paint_frames():
        x0, y0, x1, y1 = fr.box()
        W, H = int(math.ceil(x1 - x0)) + 1, int(math.ceil(y1 - y0)) + 1
        mask = Image.new("L", (W, H), 0)
        md = ImageDraw.Draw(mask)
        flats = [(fr.at(b), b) for b in [fr.b0 + (fr.b1 - fr.b0) * k / 40 for k in range(41)]] \
            if isinstance(fr, C.Bent) else [(fr, None)]
        for f, bk in flats:
            for t, uvs in tris:
                rel = [C.sub(p, f.origin) for p in t]
                d = [C.dot(r, f.normal) for r in rel]
                if not (RAISE[0] < max(d) < RAISE[1] and min(d) > -0.02):
                    continue
                ab = [(C.dot(r, f.right), C.dot(r, f.up)) for r in rel]
                if not any(fr.a0 <= a <= fr.a1 and fr.b0 <= b <= fr.b1 for a, b in ab):
                    continue
                # a raised plate carrying this frame's own art (its UVs are the art under it)
                if all(abs(u - fr.uv(a, b)[0]) * C.TEX < 3 and abs(v - fr.uv(a, b)[1]) * C.TEX < 3
                       for (u, v), (a, b) in zip(uvs, ab)):
                    continue
                # inside a dial's face: its needle and hub, which sweep over the dial's own figures
                if any(all(math.hypot(a - da, b - db) < dr for a, b in ab) for da, db, dr in faces.get(fr.name, ())):
                    continue
                if bk is not None:
                    # the pedestal: each tangent frame only where it touches the surface
                    if abs(sum(b for _, b in ab) / 3 - bk) > (fr.b1 - fr.b0) / 80:
                        continue
                pts = [(f.px(a, b)[0] - x0, f.px(a, b)[1] - y0) for a, b in ab]
                md.polygon(pts, fill=255)
        mine = []
        for s, (bx0, by0, bx1, by1) in TEXTS:
            cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2
            if x0 <= cx <= x1 and y0 <= cy <= y1:
                mine.append((s, (bx0, by0, bx1, by1)))
        flagged = []
        for s, (bx0, by0, bx1, by1) in mine:
            sx, sy = (bx1 - bx0) * SHRINK, (by1 - by0) * SHRINK
            box = (int(bx0 + sx - x0), int(by0 + sy - y0), int(bx1 - sx - x0), int(by1 - sy - y0))
            if box[2] <= box[0] or box[3] <= box[1]:
                continue
            crop = mask.crop(box)
            hist = crop.histogram()
            cov = sum(hist[128:]) / max(1, crop.size[0] * crop.size[1])
            if cov > COVER:
                a = fr.a0 + ((bx0 + bx1) / 2 - x0) / C.PPF
                b = fr.b1 - ((by0 + by1) / 2 - y0) / C.PPF
                print("%-9s covered %3d%%: %-24r at a %.3f b %.3f" % (fr.name, 100 * cov, s, a, b))
                flagged.append(s)
                bad += 1
        for i in range(len(mine)):
            for j in range(i + 1, len(mine)):
                (s1, b1), (s2, b2) = mine[i], mine[j]
                ix = min(b1[2], b2[2]) - max(b1[0], b2[0])
                iy = min(b1[3], b2[3]) - max(b1[1], b2[1])
                if ix > 0 and iy > 0:
                    small = min((b1[2] - b1[0]) * (b1[3] - b1[1]), (b2[2] - b2[0]) * (b2[3] - b2[1]))
                    if ix * iy > 0.15 * small:
                        a = fr.a0 + ((b1[0] + b1[2]) / 2 - x0) / C.PPF
                        b = fr.b1 - ((b1[1] + b1[3]) / 2 - y0) / C.PPF
                        print("%-9s legends overlap: %r / %r at a %.3f b %.3f" % (fr.name, s1, s2, a, b))
                        bad += 1
        if png:
            im = tex.crop((int(x0), int(y0), int(x0) + W, int(y0) + H))
            red = Image.new("RGB", im.size, (255, 0, 0))
            im = Image.composite(Image.blend(im, red, 0.5), im, mask)
            dr = ImageDraw.Draw(im)
            for s, (bx0, by0, bx1, by1) in mine:
                dr.rectangle((bx0 - x0, by0 - y0, bx1 - x0, by1 - y0), outline=(255, 220, 0) if s in flagged else (0, 200, 0))
            im.save(os.path.join(OUT, fr.name + ".png"))
    print("%d legends, %d problems" % (len(TEXTS), bad))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
