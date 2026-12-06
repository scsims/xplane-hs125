#!/usr/bin/env python3
"""Summarise the lateral stability card (hs125/test/auto_start_lat) from X-Plane's Log.txt.

    python3 tools/analyse_lateral.py [Log.txt]

Prints the card's points, then for each Dutch roll its period and damping fitted from the yaw
rate's swings, and for each spiral the time to half or double bank.  The log defaults to the
X-Plane installation's (XPLANE_ROOT, as build.py).
"""
import math
import os
import re
import sys

XP = os.environ.get("XPLANE_ROOT", "/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12")
LAT = re.compile(r"HS125 auto lat (.+?): t=([-\d.]+) beta=([-\d.]+) phi=([-\d.]+) p=([-\d.]+) r=([-\d.]+)"
                 r".*? ail=([-\d.]+)")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(XP, "Log.txt")
    lines = open(path, errors="replace").read().splitlines()
    # only the last lateral card flown
    start = max((i for i, ln in enumerate(lines) if "row 1: " in ln or "engaged;" in ln), default=0)
    lines = lines[start:]
    series = {}
    for ln in lines:
        if "HS125 auto point" in ln and (" ft " in ln or "trimmed" in ln):
            print(ln.split("HS125 auto point", 1)[1].split(": ias=")[0].strip())
        m = LAT.search(ln)
        if m:
            series.setdefault(m.group(1), []).append(tuple(float(m.group(k)) for k in range(2, 8)))
    slips = []
    spirals = {}
    for name, s in series.items():
        if name.endswith("dutch"):
            # swings of the sideslip, after the doublet, down to a tenth of the largest (below that
            # the spiral's slow drift and the stick's trim error swamp them)
            r = [(t, b) for t, b, _p, _pp, _r, _a in s]
            pk = [r[k] for k in range(1, len(r) - 1)
                  if (r[k][1] - r[k - 1][1]) * (r[k + 1][1] - r[k][1]) <= 0]
            big = max((abs(v) for _, v in pk), default=0)
            k0 = next((k for k, (_, v) in enumerate(pk) if abs(v) == big), 0)
            pk = [x for x in pk[k0:] if abs(x[1]) > 0.1 * big]
            phi_beta = max(abs(x[2]) for x in s) / big if big else 0
            if len(pk) >= 3:
                per = 2 * (pk[-1][0] - pk[0][0]) / (len(pk) - 1)
                rat = abs(pk[-1][1] / pk[0][1]) ** (2.0 / (len(pk) - 1))
                z = -math.log(rat) / math.sqrt(4 * math.pi ** 2 + math.log(rat) ** 2) if 0 < rat < 1 else float("nan")
                print("%s: %d swings of sideslip, period %.2f s, ratio per cycle %.2f, damping ratio %.3f, peak bank/sideslip %.1f"
                      % (name, len(pk), per, rat, z, phi_beta))
            else:
                print("%s: fewer than 3 swings (heavily damped)" % name)
        elif "sideslip" in name:
            # from the stick actually used (the card's own figure, before 2026-11-27, read only its integrator)
            w = [x for x in s if x[0] > 25]
            if w:
                b, ph, a, r = (sum(x[k] for x in w) / len(w) for k in (1, 2, 5, 4))
                print("%s: sideslip %.2f deg, bank %.1f, aileron %.3f, yaw rate %.2f deg/s" % (name, b, ph, a, r))
                slips.append((b, a))
        elif "spiral" in name:
            t0, phi0 = s[0][0], s[0][2]
            t1, phi1 = s[-1][0], s[-1][2]
            if abs(phi1) > 0.1 and abs(phi0) > 0.1 and t1 > t0:
                k = math.log(abs(phi1 / phi0)) / (t1 - t0)
                what = "time to double %.0f s" % (math.log(2) / k) if k > 0 else "time to half %.0f s" % (math.log(2) / -k)
                print("%s: bank %.1f -> %.1f in %.0f s, %s" % (name, phi0, phi1, t1 - t0, what))
                spirals.setdefault(name.split(": spiral")[0], []).append((phi0, phi1, t1 - t0))
    for k in range(0, len(slips) - 1, 2):
        (b1, a1), (b2, a2) = slips[k], slips[k + 1]
        if b1 != b2:
            print("aileron per degree of sideslip: %.4f (both ways)" % ((a1 - a2) / (b1 - b2)))
    # the two spirals together: their mean rate is a roll the fixed stick puts in (its trim is
    # learnt, not exact), the difference the aircraft's own return toward (or away from) level
    for tag, sp in spirals.items():
        if len(sp) == 2:
            (a0, a1, ta), (b0, b1, tb) = sp
            ra, rb = (a1 - a0) / ta, (b1 - b0) / tb
            drift, ret = (ra + rb) / 2, (ra - rb) / 2 * (1 if a0 > 0 else -1)
            mean = (abs(a0) + abs(a1) + abs(b0) + abs(b1)) / 4
            k = ret / mean
            what = ("time to double %.0f s" % (math.log(2) / k)) if k > 0 else ("time to half %.0f s" % (math.log(2) / -k))
            print("%s spiral (both ways): %s; stick trim drift %+.2f deg/s" % (tag, what, drift))


if __name__ == "__main__":
    main()
