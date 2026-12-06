#!/usr/bin/env python3
"""Summarise the zero reader card (hs125/test/auto_start_zr) from X-Plane's Log.txt.

    python3 tools/analyse_zr.py [Log.txt]

Prints the card's test points (only the text before the standard ias=... fields), then from the
approach's "HS125 auto zr" lines: the localiser and glide path deviations through the approach
and how far the pointers stood off zero.  The log defaults to the X-Plane installation's
(XPLANE_ROOT, as build.py).
"""
import os
import re
import sys

XP = os.environ.get("XPLANE_ROOT", "/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12")
ZR = re.compile(r"HS125 auto zr t=(\d+) d=([-\d.]+) hdef=([-\d.]+) vdef=([-\d.]+) loc=(\d) gs=(\d) .*? "
                r"agl=([-\d.]+) .*? mode=(\d) .*? vert=([-\d.]+) horiz=([-\d.]+)")


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(XP, "Log.txt")
    lines = open(path, errors="replace").read().splitlines()
    # only the last zero reader card flown
    start = max((i for i, ln in enumerate(lines) if "row 1: " in ln), default=0)
    lines = lines[start:]
    if not any("ZR" in ln and "HS125 auto point" in ln for ln in lines):
        print("no zero reader card in this log (hs125/test/auto_start_zr)")
        return
    for ln in lines:
        if "HS125 auto point" in ln:
            print(ln.split("HS125 auto point", 1)[1].split(": ias=")[0].strip())
        elif "HS125 auto: " in ln and ("skipping" in ln or "disengaged" in ln or "not " in ln):
            print("  (" + ln.split("HS125 auto: ", 1)[1] + ")")
    rows = [tuple(float(v) for v in m.groups()) for m in map(ZR.search, lines) if m]
    if not rows:
        return
    inb = [r for r in rows if r[7] == 1 and r[4] == 1]
    gp = [r for r in rows if r[7] == 2]
    print("approach: %d samples, %.0f s" % (len(rows), rows[-1][0]))
    if gp:
        settled = [r for r in gp if r[0] >= gp[0][0] + 30]
        if settled:
            print("  GLIDE PATH, from 30 s on: localiser worst %.2f dots, glide path worst %.2f dots; "
                  "pointers mean %.2f / %.2f of full scale" % (
                      max(abs(r[2]) for r in settled), max(abs(r[3]) for r in settled),
                      sum(abs(r[8]) for r in settled) / len(settled), sum(abs(r[9]) for r in settled) / len(settled)))
    if inb:
        print("  INBOUND: %d samples, localiser %.2f -> %.2f dots" % (len(inb), inb[0][2], inb[-1][2]))


if __name__ == "__main__":
    main()
