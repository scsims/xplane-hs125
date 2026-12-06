#!/usr/bin/env python3
"""The cabin script (src/lua/Dominie_cabin): the entry door opens and shuts on the ground only,
the cabin lamps follow their dimmers and the busbar, standby lighting runs off the battery, and
the view commands put the head at the cabin seats.

    <venv>/bin/python tools/test_cabin.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []
FT = 0.3048


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def main():
    x = XLua(quiet=True)
    for d in ("Dominie_cabin",):
        x.load(os.path.join(LUA, d, d + ".lua"))
    volts = x.arr("sim/cockpit2/electrical/bus_volts")
    volts[0] = 24.0
    x.set("sim/flightmodel/failures/onground_any", 1)
    x.set("sim/flightmodel/position/groundspeed", 0.0)
    eye = (-1.15, 1.85, 9.1)
    x.set("sim/graphics/view/pilots_head_x", eye[0] * FT + 0.5)        # the datum's offset
    x.set("sim/graphics/view/pilots_head_y", eye[1] * FT + 0.2)
    x.set("sim/graphics/view/pilots_head_z", eye[2] * FT - 7.0)
    x.call("flight_start")
    ratio = lambda: x.get("hs125/door/ratio")  # noqa: E731
    check(ratio() == 0, "powered at flight start: door shut (%.2f)" % ratio())

    def run(s):
        for _ in range(int(s / 0.05)):
            x.step(0.05)

    x.command("hs125/door/toggle")
    run(2.5)
    check(0.3 < ratio() < 0.7, "door half open after 2.5 s: %.2f" % ratio())
    run(3.0)
    check(ratio() == 1, "door open after 5 s: %.2f" % ratio())
    x.command("hs125/door/toggle")
    run(6.0)
    check(ratio() == 0, "door shut again: %.2f" % ratio())
    x.set("sim/flightmodel/failures/onground_any", 0)
    x.command("hs125/door/toggle")
    run(6.0)
    check(ratio() == 0, "airborne: the door stays shut: %.2f" % ratio())

    br = x.arr("sim/cockpit2/switches/instrument_brightness_ratio")
    x.set("hs125/cab/cabin_dim", 0.5)
    run(0.2)
    check(abs(br[9] - 0.5) < 1e-6, "CABIN LIGHTS dimmer at half: cabin lamps %.2f" % br[9])
    x.arr("hs125/cab/table_dim")[0] = 0.0
    x.arr("hs125/cab/table_dim")[1] = 0.9
    run(0.2)
    check(br[11] == 0 and abs(br[12] - 0.9) < 1e-6, "table lamps follow their own dimmers: %.2f %.2f" % (br[11], br[12]))
    volts[0] = 0.0
    x.set("hs125/sw/battery", 1)
    x.set("hs125/sw/cabin_stby", 1)
    run(0.2)
    check(br[9] == 0 and br[14] > 0.2, "busbar dead, CABIN STANDBY on: main lamps off, standby %.2f" % br[14])

    cur, cset = x.arr("hs125/cab/curtain"), x.arr("hs125/cab/curtain_set")
    check(cur[0] == 0 and cur[1] == 1 and cur[5] == 1, "flight deck's curtain drawn, the cabin's and the windows' open")
    cset[0] = 1
    cset[5] = 0
    run(0.6)
    check(0.3 < cur[0] < 0.7 and 0.3 < cur[5] < 0.7, "curtains half way after 0.6 s: %.2f %.2f" % (cur[0], cur[5]))
    run(1.0)
    check(cur[0] == 1 and cur[5] == 0, "flight deck's curtain open, window 3's drawn")

    x.command("hs125/view/student2")
    hz = x.get("sim/graphics/view/pilots_head_z")
    check(abs(hz - (26.1 * FT - 7.0)) < 1e-6 and x.get("sim/graphics/view/pilots_head_psi") == 180,
          "student 2's view: head at z 26.1 ft, facing aft")
    x.command("hs125/view/pilot")
    check(abs(x.get("sim/graphics/view/pilots_head_x") - (eye[0] * FT + 0.5)) < 1e-6, "back to the pilot's eye")
    if FAILS:
        print("FAIL: %d" % len(FAILS))
        sys.exit(1)
    print("ok")


if __name__ == "__main__":
    main()
