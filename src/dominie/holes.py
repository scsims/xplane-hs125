"""A surface on a (z, th) grid with holes cut in it: each hole sits in its own patch, a rectangle
of grid cells filled with rings from the hole's outline out to the rectangle's border.  The cells
beside a patch's sides take its border's extra vertices, so there are no cracks, and the outline
is smooth without refining the whole grid.  Used for the cabin lining (cabin.py); the fuselage
skin (exterior.fuselage) cuts its windows the same way."""
import math

from .obj8 import add, sub, mul, cross, dot, norm


def holed_grid(m, zs, ths, pos, uv, outward, holes, n_side=8, rings=(0.0, 0.3, 0.65, 1.0)):
    """m: Mesh.  zs, ths: the grid's rows and columns (ascending).  pos(z, th) -> point;
    uv(p) -> (u, v); outward(p) -> the side the surface faces.  holes: dicts with za, zb (z rows
    added to zs here), i0, i1 (column indices of the patch's sides), zc, thc (centre) and
    outline(phi) -> (z, th) on the hole's edge.  Returns, per hole, its outline's (z, th) points."""
    zs = sorted(set(zs) | {h["za"] for h in holes} | {h["zb"] for h in holes})
    for h in holes:
        inner = {h["za"] + (h["zb"] - h["za"]) * k / n_side for k in range(1, n_side)}
        inner |= {z for z in zs if h["za"] < z < h["zb"]}
        h["ez"] = sorted(inner)
    vid = {}

    def vert(z, th):
        key = (round(z, 6), round(th, 7))
        if key not in vid:
            p = pos(z, th)
            e = 1e-4
            n = cross(sub(pos(z, th + e), pos(z, th - e)), sub(pos(z + e, th), pos(z - e, th)))
            if dot(n, outward(p)) < 0:
                n = mul(n, -1)
            vid[key] = m.vert(p, norm(n), uv(p))
        return vid[key]

    def emit(poly):
        ids = [vert(z, th) for z, th in poly]
        pts = [pos(z, th) for z, th in poly]
        c = mul(add(add(pts[0], pts[1]), pts[2]), 1 / 3)
        nn = (0.0, 0.0, 0.0)
        for k in range(1, len(pts) - 1):
            nn = add(nn, cross(sub(pts[k], pts[0]), sub(pts[k + 1], pts[0])))
        if dot(nn, outward(c)) < 0:
            ids = ids[::-1]
        for k in range(1, len(ids) - 1):
            m.tri(ids[0], ids[k], ids[k + 1])

    def in_patch(z, th):
        return any(h["za"] - 1e-6 < z < h["zb"] + 1e-6 and ths[h["i0"]] - 1e-9 < th < ths[h["i1"]] + 1e-9
                   for h in holes)

    def edge_points(pa, pb):
        if abs(pa[1] - pb[1]) > 1e-12:
            return []
        for h in holes:
            if (abs(pa[1] - ths[h["i0"]]) < 1e-9 or abs(pa[1] - ths[h["i1"]]) < 1e-9) and \
                    h["za"] - 1e-6 < min(pa[0], pb[0]) and max(pa[0], pb[0]) < h["zb"] + 1e-6:
                lo, hi = sorted((pa[0], pb[0]))
                pts = [(z, pa[1]) for z in h["ez"] if lo + 1e-9 < z < hi - 1e-9]
                return pts if pa[0] < pb[0] else pts[::-1]
        return []

    outlines = []
    for h in holes:
        za, zb, zc, thc = h["za"], h["zb"], h["zc"], h["thc"]
        ta, tb = ths[h["i0"]], ths[h["i1"]]
        border = [(za, ths[i]) for i in range(h["i0"], h["i1"])]
        border += [(z, tb) for z in [za] + h["ez"]]
        border += [(zb, ths[i]) for i in range(h["i1"], h["i0"], -1)]
        border += [(z, ta) for z in [zb] + h["ez"][::-1]]
        hz, ht = zb - zc, max(abs(ta - thc), abs(tb - thc))
        pairs = []
        for z, th in border:
            phi = math.atan2((th - thc) / ht, (z - zc) / hz)
            pairs.append((h["outline"](phi), (z, th)))
        outlines.append([a for a, _ in pairs])
        lerp = lambda p, q, t: (p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1]))
        for (a0, a1), (b0, b1) in zip(pairs, pairs[1:] + pairs[:1]):
            for t0, t1 in zip(rings, rings[1:]):
                q = [lerp(a0, a1, t0), lerp(b0, b1, t0), lerp(b0, b1, t1), lerp(a0, a1, t1)]
                if t1 == rings[-1]:
                    q[2], q[3] = b1, a1
                emit(q)

    for z0, z1 in zip(zs, zs[1:]):
        for t0, t1 in zip(ths, ths[1:]):
            if in_patch((z0 + z1) / 2, (t0 + t1) / 2):
                continue
            sq = [(z0, t0), (z1, t0), (z1, t1), (z0, t1)]
            poly = []
            for pa, pb in zip(sq, sq[1:] + sq[:1]):
                poly.append(pa)
                poly += edge_points(pa, pb)
            emit(poly)
    return outlines


def patch_columns(ths, t_lo, t_hi):
    """Column indices just outside the th range [t_lo, t_hi]."""
    i0 = max(i for i, t in enumerate(ths) if t <= t_lo)
    i1 = min(i for i, t in enumerate(ths) if t >= t_hi)
    return i0, i1
