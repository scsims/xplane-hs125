#!/usr/bin/env python3
"""Check the scan-view script (src/lua/Dominie_view) against stubbed datarefs.

    <venv>/bin/python tools/test_view.py

The toggle sets the user's chosen view (eye, pitch, field of view), then puts the old one
back; it does nothing outside the 3D cockpit, and leaving the cockpit puts the field of
view back.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []
V = "sim/graphics/view/"


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def main():
    x = XLua(quiet=True)
    x.load(os.path.join(LUA, "Dominie_view", "Dominie_view.lua"))
    g, s = x.get, x.set
    s(V + "view_type", 1026)
    for k, v in (("pilots_head_x", -0.35), ("pilots_head_y", 1.2), ("pilots_head_z", -4.0),
                 ("pilots_head_psi", 20.0), ("pilots_head_the", 3.0), ("pilots_head_phi", 0.0),
                 ("field_of_view_deg", 70.0)):
        s(V + k, v)
    x.call("flight_start")
    x.step(0.05)
    x.command("hs125/view/scan_toggle", 0)
    x.step(0.05)
    check(g("hs125/view/scan") == 1, "the toggle starts the scan view")
    check(abs(g(V + "pilots_head_the") + 22.1) < 1e-4 and abs(g(V + "pilots_head_psi")) < 1e-6,
          "it looks ahead, pitched down 22 deg (the user's view)")
    check(abs(g(V + "field_of_view_deg") - 80.0) < 1e-6, "the field of view 80 deg")
    check(abs(g(V + "pilots_head_z") + 4.4615) < 1e-4 and abs(g(V + "pilots_head_y") - 0.7668) < 1e-4,
          "the eye where the user had it")
    x.command("hs125/view/scan_toggle", 0)
    x.step(0.05)
    check(g("hs125/view/scan") == 0, "pressed again, it ends")
    check(abs(g(V + "pilots_head_psi") - 20.0) < 1e-6 and abs(g(V + "pilots_head_the") - 3.0) < 1e-6
          and abs(g(V + "pilots_head_z") + 4.0) < 1e-6 and abs(g(V + "field_of_view_deg") - 70.0) < 1e-6,
          "the view, eye and field of view put back")
    x.command("hs125/view/scan_toggle", 0)
    x.step(0.05)
    s(V + "view_type", 1023)                           # an outside view
    x.step(0.05)
    check(g("hs125/view/scan") == 0 and abs(g(V + "field_of_view_deg") - 70.0) < 1e-6,
          "leaving the cockpit ends it, the field of view put back")
    x.command("hs125/view/scan_toggle", 0)
    x.step(0.05)
    check(g("hs125/view/scan") == 0 and abs(g(V + "field_of_view_deg") - 70.0) < 1e-6,
          "outside the 3D cockpit the toggle does nothing")
    print("%d failures" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
