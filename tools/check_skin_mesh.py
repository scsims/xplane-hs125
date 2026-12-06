"""Cockpit vertices that reach the real exterior fuselage mesh (exterior.fuselage(), including the
straight-line flight-deck sections), so nothing inside z-fights or shows through the paint.

    python3 tools/check_skin_mesh.py [obj ...] [--gap 0.03]

The skin is sampled as its distance from the section's centre line, binned by z (0.05 ft) and
angle (1 deg); a vertex closer to the skin than --gap ft (or outside it) is listed.  Bins with no
skin (the glazing openings) are skipped.  Static translations applied, animated parts flagged.
"""
import sys, os, math, collections
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from dominie import exterior as E, spec as S
FT = 0.3048
args = sys.argv[1:]
gap = 0.03
if "--gap" in args:
    k = args.index("--gap"); gap = float(args[k + 1]); del args[k:k + 2]
paths = args or ["build/HS125 Dominie T1/objects/cockpit.obj"]
rows = E.spline(S.FUSELAGE, 400)
def yc(z):
    for r0, r1 in zip(rows, rows[1:]):
        if r0[0] <= z <= r1[0]:
            f = (z - r0[0]) / (r1[0] - r0[0] + 1e-9)
            return ((r0[1] + f * (r1[1] - r0[1])) + (r0[2] + f * (r1[2] - r0[2]))) / 2
    return 0.0
ZB, AB = 0.05, 1.0
def polar(p):
    x, y, z = p
    a = math.degrees(math.atan2(x, y - yc(z)))
    return z, a, math.hypot(x, y - yc(z))
m = E.fuselage()
skin = {}
for t in m.t:
    P = [m.v[i][0] for i in t]
    # sample each triangle densely enough for the bins
    n = 8
    for i in range(n + 1):
        for j in range(n + 1 - i):
            u, v = i / n, j / n
            p = [P[0][c] + u * (P[1][c] - P[0][c]) + v * (P[2][c] - P[0][c]) for c in range(3)]
            z, a, r = polar(p)
            key = (round(z / ZB), round(a / AB))
            if r < skin.get(key, 1e9):
                skin[key] = r
for path in paths:
    verts, idx, tris, stack, cur, dyn = [], [], [], [], (0, 0, 0), 0
    names, name = [], ""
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
        elif w[0] == "TRIS": tris.append((int(w[1]), int(w[2]), cur, dyn))
    out = collections.Counter(); worst = {}
    for first, count, off, d_ in tris:
        for k in range(first, first + count):
            i = idx[k]
            p = [(verts[i][c] + off[c]) / FT for c in range(3)]
            z, a, r = polar(p)
            rs = skin.get((round(z / ZB), round(a / AB)))
            if rs is None: continue
            d = r - rs
            if d > -gap:
                out[(round(z * 2) / 2, "top" if abs(a) < 45 else "bot" if abs(a) > 135 else ("stbd" if a > 0 else "port"), "anim" if d_ else "")] += 1
                key = (round(p[0], 2), round(p[1], 2), round(p[2], 2))
                worst[key] = max(worst.get(key, (-9, 0))[0], d), first
    print(path, sum(out.values()), "vertex uses within %.2f ft of the skin or outside" % gap)
    for k, v in sorted(out.items()):
        print("  z %5.1f %-4s %-4s %d" % (k[0], k[1], k[2], v))
    for (x, y, z), (d, f) in sorted(worst.items(), key=lambda kv: -kv[1][0])[:25]:
        print("  %+.3f ft at (%.2f, %.2f, %.2f) tris@%d" % (d, x, y, z, f))
