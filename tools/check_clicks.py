#!/usr/bin/env python3
"""Find click spots that something else covers, in the built cockpit.obj.

    .venv/bin/python tools/check_clicks.py [dataref-or-command regex ...]

Poses the object at rest (every animation at 0), then casts rays from the pilots' eyes
(spec.PILOT_EYE and its mirror) to points on each click spot and reports the first triangle
hit when it is not the spot's own.  In X-Plane any triangle in the cockpit object stops a click,
with or without a manipulator, so a covered spot cannot be clicked.  Hidden parts are left out;
click-only (draw-disabled) triangles are kept.  With no arguments every click spot is checked.
"""
import math
import os
import re
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import spec as S  # noqa: E402

OBJ = os.path.join(ROOT, "build", "HS125 Dominie T1", "objects", "cockpit.obj")
FT = 0.3048
PARTIAL = os.environ.get("PARTIAL") == "1"   # also report spots only partly covered


def rot(axis, deg):
    a = np.asarray(axis, float)
    a = a / (np.linalg.norm(a) or 1)
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s],
                  [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                  [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4)
    M[:3, :3] = R
    return M


def interp(keys, v):
    if v <= keys[0][0]:
        return keys[0][1]
    for (v0, a0), (v1, a1) in zip(keys, keys[1:]):
        if v <= v1:
            return a1 if v1 == v0 else a0 + (a1 - a0) * (v - v0) / (v1 - v0)
    return keys[-1][1]


def load(path):
    verts, idx, tris = [], [], []
    stack, cur, hid = [], np.eye(4), False
    manip, rk, tk = None, None, None
    for ln in open(path):
        w = ln.split()
        if not w:
            continue
        k = w[0]
        if k == "VT":
            verts.append([float(v) for v in w[1:4]])
        elif k in ("IDX", "IDX10"):
            idx.extend(int(v) for v in w[1:])
        elif k == "ANIM_begin":
            stack.append((cur, hid))
        elif k == "ANIM_end":
            cur, hid = stack.pop()
        elif k == "ANIM_trans":
            v = [float(x) for x in w[1:9]]
            f = (0 - v[6]) / (v[7] - v[6]) if v[7] != v[6] else 0.0
            f = min(1.0, max(0.0, f)) if v[7] != v[6] else 0.0
            M = np.eye(4)
            M[:3, 3] = [v[i] + f * (v[3 + i] - v[i]) for i in range(3)]
            cur = cur @ M
        elif k == "ANIM_rotate":
            a1, a2, v1, v2 = (float(x) for x in w[4:8])
            ang = a1 + (0 - v1) / (v2 - v1) * (a2 - a1) if v2 != v1 else a1
            cur = cur @ rot([float(x) for x in w[1:4]], ang)
        elif k == "ANIM_rotate_begin":
            rk = ([float(x) for x in w[1:4]], [])
        elif k == "ANIM_rotate_key":
            rk[1].append((float(w[1]), float(w[2])))
        elif k == "ANIM_rotate_end":
            cur = cur @ rot(rk[0], interp(rk[1], 0.0))
        elif k == "ANIM_trans_begin":
            tk = []
        elif k == "ANIM_trans_key":
            tk.append((float(w[1]), [float(x) for x in w[2:5]]))
        elif k == "ANIM_trans_end":
            M = np.eye(4)
            ks = [(v, np.array(p)) for v, p in tk]
            M[:3, 3] = interp(ks, 0.0)
            cur = cur @ M
        elif k in ("ANIM_hide", "ANIM_show"):
            lo, hi = float(w[1]), float(w[2])
            if lo <= 0.0 <= hi:
                hid = k == "ANIM_hide"
            elif k == "ANIM_show":
                hid = True if not (lo <= 0.0 <= hi) else hid
        elif k == "ATTR_manip_none":
            manip = None
        elif k.startswith("ATTR_manip_"):
            manip = ln.strip()
        elif k == "TRIS" and not hid:
            tris.append((int(w[1]), int(w[2]), cur.copy(), manip))
    V = np.array(verts)
    P, owner, names = [], [], []
    for first, count, M, man in tris:
        ids = np.array(idx[first:first + count]).reshape(-1, 3)
        pts = V[ids]
        pts = pts @ M[:3, :3].T + M[:3, 3]
        P.append(pts)
        names.append(man)
        owner.extend([len(names) - 1] * len(ids))
    return np.concatenate(P), np.array(owner), names


def first_hit(P, o, d):
    """Index of the nearest triangle hit by o + t d (0 < t < 1), or -1, and its t."""
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1), 0)
    s = o - P[:, 0]
    u = inv * np.einsum("ij,ij->i", s, h)
    q = np.cross(s, e1)
    v = inv * (q @ d)
    t = inv * np.einsum("ij,ij->i", e2, q)
    hit = ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 + 1e-6)
    if not hit.any():
        return -1, None
    k = np.where(hit)[0][np.argmin(t[hit])]
    return k, t[k]


def main():
    pats = [re.compile(a) for a in sys.argv[1:]]
    P, owner, names = load(OBJ)
    eyes = [np.array(S.PILOT_EYE) * FT, np.array((-S.PILOT_EYE[0], S.PILOT_EYE[1], S.PILOT_EYE[2])) * FT]
    seen, bad = set(), 0
    for gi, man in enumerate(names):
        if man is None or man in seen or (pats and not any(p.search(man) for p in pats)):
            continue
        seen.add(man)
        ks = np.where(owner == gi)[0]
        own = set(np.where(np.array([n == man for n in names]))[0])
        pts = P[ks].mean(axis=1)
        for ei, eye in enumerate(eyes):
            blocked = {}
            for c in pts:
                d = c - eye
                d = d * (1 + 2e-4)
                k, _t = first_hit(P, eye, d)
                if k >= 0 and owner[k] not in own:
                    by = names[owner[k]] or "(no manipulator) tris near %s" % np.round(P[k].mean(axis=0) / FT, 2).tolist()
                    blocked[by] = blocked.get(by, 0) + 1
            if blocked and (PARTIAL or sum(blocked.values()) == len(pts)):
                bad += 1
                print("%s eye: COVERED %s" % (("pilot", "co-pilot")[ei], " ".join(man.split()[1:5])))
                for by, n in sorted(blocked.items(), key=lambda x: -x[1])[:3]:
                    print("      by %s (%d of %d points)" % (by[:110], n, len(pts)))
    print("%d click spots checked, %d covered from an eye" % (len(seen), bad))


if __name__ == "__main__":
    main()
