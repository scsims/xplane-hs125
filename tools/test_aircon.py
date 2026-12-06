#!/usr/bin/env python3
"""Check the air conditioning, lighting and ammeter additions against stubbed datarefs.

    <venv>/bin/python tools/test_aircon.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def main():
    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_instruments", "Dominie_panel", "Dominie_systems"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    g, s, a = x.get, x.set, x.arr
    volts = a("sim/cockpit2/electrical/bus_volts")
    volts[0] = 0
    s("sim/cockpit2/temperature/outside_air_temp_degc", 0.0)
    x.call("flight_start")
    for k in ("battery", "inv1", "inv2", "panel_lights"):
        s("hs125/sw/" + k, 1)
    volts[0] = 28

    def run(sec):
        for _ in range(int(sec / 0.05)):
            x.step(0.05)

    print("air conditioning")
    n1 = a("sim/cockpit2/engine/indicators/N1_percent")
    n1[0] = n1[1] = 60.0
    run(1)
    check(g("sim/cockpit2/pressurization/actuators/bleed_air_mode") == 0, "air valves closed: no bleed to the cabin")
    mi = a("hs125/ind/air_valve")
    check(mi[0] == 1 and mi[1] == 1, "AIR VALVE indicators SHUT")
    av = a("hs125/sw/air_valve")
    av[0] = av[1] = 1
    run(1)
    check(g("sim/cockpit2/pressurization/actuators/bleed_air_mode") == 2 and mi[0] == 2, "both open: bleed from both, OPEN")
    run(1800)
    t = g("hs125/ind/cabin_temp")
    check(abs(t - 20) < 1.5 and 5 <= g("hs125/ind/duct_temp") <= 80, "AUTO, selector 20: cabin %.1f C after 30 min" % t)
    s("hs125/sw/temp_auto", 0)
    x.command("hs125/temp/increase", 0)
    run(40)
    x.command("hs125/temp/increase", 2)
    run(60)
    check(g("hs125/lt/duct_hot") == 1 and g("hs125/lt/cags") in (0, 1), "MANUAL INCREASE held: duct %.0f C, IN DUCT HOT" % g("hs125/ind/duct_temp"))

    print("lighting and ammeters")
    br = a("sim/cockpit2/switches/instrument_brightness_ratio")
    for _ in range(4):
        x.once("hs125/lights/dim_down")
    run(0.2)
    check(abs(br[2] - 0.4) < 0.01, "RED dimmer down 4 clicks: red lamps %.2f" % br[2])
    a("hs125/sw/dimmer")[1] = 0.2; a("hs125/sw/dimmer")[2] = 0.7; run(0.2)
    check(abs(br[1] - 0.2) < 0.01 and abs(br[3] - 0.7) < 0.01, "WHITE and ROOF dimmers: %.2f %.2f" % (br[1], br[3]))
    check(abs(br[0] - 0.4) < 0.01, "legend glow follows the brighter instrument lamps: %.2f" % br[0])
    s("hs125/sw/storm", 1); run(0.2)
    check(br[0] == 1 and br[8] == 1, "STORM: anti-dazzle lamps on, full")
    s("hs125/sw/storm", 0)
    volts[0] = 0; s("hs125/sw/emerg_lights", 1); run(0.2)
    check(abs(br[0] - 0.35) < 0.01 and br[7] == 1 and br[1] == 0, "busbar dead, EMERGENCY LIGHTS: %.2f, emergency lamps %.0f" % (br[0], br[7]))
    volts[0] = 28
    s("hs125/sw/gen1", 1); s("hs125/sw/gen2", 1); run(0.2)
    check(g("hs125/lt/bus_not_tied") == 0, "generators on line: BUS NOT TIED out")
    s("hs125/sw/gen1", 0); s("hs125/sw/gen2", 0); run(0.2)
    check(g("hs125/lt/bus_not_tied") == 1, "both tripped: BUS NOT TIED")
    a("sim/cockpit2/electrical/battery_amps")[0] = 10.0
    s("hs125/sw/gen_batt", 1); run(0.2)
    check(abs(g("hs125/ind/amps1") - 5) < 0.01, "BATT: ammeter reads the battery (5 A each)")
    x.command("hs125/elec/amps_35", 0); run(0.2)
    check(abs(g("hs125/ind/amps1") - 5 * 300 / 35) < 0.1, "0-35 AMPS held: scale expanded")
    x.command("hs125/elec/amps_35", 2)

    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
