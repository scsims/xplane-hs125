"""List the parts of built OBJs that stick out of the exterior fuselage loft, so nothing inside the
cockpit shows from outside (rest pose; static translations applied, rotating parts placed by
their translations only).  Only the wipers should be listed (z 5.5-6, top).

    python3 tools/check_skin.py "build/HS125 Dominie T1/objects/cockpit.obj" [more.obj ...]
"""
import sys, math, collections
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__file__), "..", "src"))
from dominie import spec as S, exterior as E
FT = 0.3048
rows = E.spline(S.FUSELAGE, 400)
def sect(z):
    for r0, r1 in zip(rows, rows[1:]):
        if r0[0] <= z <= r1[0]:
            f = (z - r0[0]) / (r1[0] - r0[0] + 1e-9)
            return [a + f * (b - a) for a, b in zip(r0, r1)]
for path in sys.argv[1:]:
    verts, idx, tris, stack, cur, dyn, hidden = [], [], [], [], (0, 0, 0), 0, False
    for ln in open(path):
        w = ln.split()
        if not w: continue
        if w[0] == "VT": verts.append([float(v) for v in w[1:4]])
        elif w[0] in ("IDX", "IDX10"): idx.extend(int(v) for v in w[1:])
        elif w[0] == "ANIM_begin": stack.append((cur, dyn))
        elif w[0] == "ANIM_end": cur, dyn = stack.pop()
        elif w[0] == "ANIM_trans":
            v = [float(x) for x in w[1:9]]
            cur = (cur[0] + v[0], cur[1] + v[1], cur[2] + v[2])
            if v[0:3] != v[3:6]: dyn = 1
        elif w[0] == "ANIM_rotate": dyn = 1
        elif w[0] == "ATTR_draw_disable": hidden = True
        elif w[0] == "ATTR_draw_enable": hidden = False
        elif w[0] == "TRIS" and not hidden: tris.append((int(w[1]), int(w[2]), cur, dyn))   # (click zones aren't drawn)
    out = collections.Counter(); worst = []
    for first, count, off, dyn in tris:
        for k in range(first, first + count, 3):
            for i in idx[k:k + 3]:
                x, y, z = [(verts[i][c] + off[c]) / FT for c in range(3)]
                s = sect(z)
                if not s: continue
                _, yt, yb, hw = s
                yc, hh = (yt + yb) / 2, (yt - yb) / 2
                if hw < 0.05 or hh < 0.05: continue
                d = (math.sqrt((x / hw) ** 2 + ((y - yc) / hh) ** 2) - 1.0) * min(hw, hh)
                if d > 0.01:
                    key = (round(z * 2) / 2, "top" if y > yc + hh * 0.5 else "bot" if y < yc - hh * 0.5 else ("stbd" if x > 0 else "port"), "anim" if dyn else "")
                    out[key] += 1
                    worst.append((round(d, 3), round(x, 2), round(y, 2), round(z, 2), first))
    print(path, sum(out.values()), "vertex uses outside")
    for k, v in sorted(out.items()):
        print("  z %5.1f %-4s %-4s %d" % (k[0], k[1], k[2], v))
    for wv in sorted(set(worst), reverse=True)[:15]:
        print("  %.3f ft out at (%.2f, %.2f, %.2f) tris@%d" % wv)
