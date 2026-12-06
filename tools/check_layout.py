#!/usr/bin/env python3
"""Check the instrument panel layout: every instrument inside the panel outline, and no two
bezels overlapping (dials at their painted bezel, horizon and compass cards at theirs).

    python3 tools/check_layout.py
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import cockpit as C  # noqa: E402

BEZEL = {"dial": 1.1, "horizon": 1.1, "compass": 1.12}


def main():
    items = [(d["id"], d["a"], d["b"], d["r"] * BEZEL["dial"]) for d in C.DIALS if d["fr"] is C.MAIN]
    items += [(h[0], h[1], h[2], h[3] * BEZEL["horizon"]) for h in C.HORIZONS]
    items += [(c[0], c[1], c[2], c[3] * BEZEL["compass"]) for c in C.COMPASSES]
    bad = 0
    for n, a, b, r in items:
        for ang in range(0, 360, 15):
            x, y = a + r * math.cos(math.radians(ang)), b + r * math.sin(math.radians(ang))
            if not (-2.55 <= x <= 2.55 and 0.1 <= y <= C.panel_top(x)):
                print("outside the panel: %s" % n)
                bad += 1
                break
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            n1, a1, b1, r1 = items[i]
            n2, a2, b2, r2 = items[j]
            gap = math.hypot(a1 - a2, b1 - b2) - r1 - r2
            if gap < 0.0:
                print("bezels overlap: %-12s %-12s by %.3f ft" % (n1, n2, -gap))
                bad += 1
    print("%d instruments, %d problems" % (len(items), bad))
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
