#!/usr/bin/env python3
"""Fly the zero reader: a simple 'pilot' keeps both pointers at zero, against the crude flight
model of test_autopilot.py, and the checks are that doing so does what the Pilot's Notes say:
FLT INST turns onto the heading selector and holds the PITCH setting, ALT holds height, and
INBOUND then GLIDE PATH fly a synthetic ILS down to 400 ft.

    <venv>/bin/python tools/test_zr.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402
from test_autopilot import Model, ILS, KT, FT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def main():
    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_instruments", "Dominie_zero_reader"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    g, s = x.get, x.set
    x.arr("sim/cockpit2/electrical/bus_volts")[0] = 28
    s("hs125/sw/inv1", 1); s("hs125/sw/inv2", 1)
    s("sim/flightmodel/weight/m_fixed", 362.9)
    fuel = x.arr("sim/flightmodel/weight/m_fuel")
    fuel[0] = fuel[1] = 1360.8
    for k in ("speedbrake_ratio", "parking_brake_ratio", "aileron_trim", "rudder_trim", "flap_ratio",
              "gear_handle_down", "elevator_trim"):
        s("sim/cockpit2/controls/" + k, 0)
    x.call("flight_start")
    m = Model(x, 0.0)
    m.ground, m.flap, m.gear = False, 0.0, 0.0
    m.h, m.V, m.th, m.psi = 4000 * FT, 200 / KT * 1.06, 2.0, 90.0
    m.lat0 = m.lat
    burning = x.arr("sim/flightmodel2/engines/engine_is_burning_fuel")
    burning[0] = burning[1] = 1
    mix = x.arr("sim/cockpit2/engine/actuators/mixture_ratio")
    mix[0] = mix[1] = 1
    m.n1 = [75.0, 75.0]
    thro = x.arr("sim/flightmodel/engine/ENGN_thro_use")
    ils = [None]
    # the 'pilot': stick to centre the pointers, autothrottle on speed
    st = {"ail": 0.0, "ele": 0.0, "ele_i": 0.0, "ias": 170.0}

    def run(sec):
        for _ in range(int(sec / 0.05)):
            m.step(0.05)
            s("sim/flightmodel/position/mag_psi", m.psi)
            if ils[0]:
                ils[0].update()
            x.step(0.05)
            st["ail"] = max(-1, min(1, 0.6 * st["ail"] + 0.4 * (0.25 * g("hs125/zr/vert") - 0.02 * m.p)))
            hz = g("hs125/zr/horiz")
            st["ele_i"] = max(-1, min(1, st["ele_i"] + 0.05 * 0.04 * hz))
            st["ele"] = max(-1, min(1, st["ele_i"] + 0.25 * hz))
            s("sim/joystick/yoke_roll_ratio", st["ail"])
            s("sim/joystick/yoke_pitch_ratio", st["ele"] - 0.3 * math.radians(m.q))
            err = st["ias"] - g("sim/flightmodel/position/indicated_airspeed")
            thro[0] = thro[1] = max(0, min(1, thro[0] + 0.002 * err))

    print("power")
    s("hs125/zr/on", 0)
    run(1)
    check(g("hs125/zr/off") == 1, "ZR OFF: OFF flags in view")
    s("hs125/zr/on", 1)
    run(1)
    check(g("hs125/zr/off") == 0, "ZR ON: flags clear")

    print("FLT INST")
    s("hs125/ap/fcs", 1)
    s("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot", 150)
    for _ in range(10):
        x.once("hs125/zr/pitch_up")          # +5 degrees, about level at 170 kt
    run(150)
    check(abs((m.psi - 150 + 180) % 360 - 180) < 3, "flying the needles turns onto 150: %.0f" % m.psi)
    check(abs(m.th - 5.0) < 1.0, "and holds the PITCH setting, 5 deg: %.1f" % m.th)
    s("hs125/zr/alt", 1)
    run(5)
    h0 = m.h / FT
    run(120)
    check(abs(m.h / FT - h0) < 100, "ALT holds height: %.0f -> %.0f ft" % (h0, m.h / FT))

    print("ILS")
    # put the aircraft 12 nm out on a 45-degree intercept, ILS course 90 true
    m.lat, m.lon, m.psi = 50.0, -1.0, 90.0
    ils[0] = ILS(x, m)
    m.lon -= 12 / 60 / math.cos(math.radians(50)) + 2000 / 111120 / math.cos(math.radians(50))
    m.lat -= 3 / 60
    m.psi = 45.0
    m.h = 2500 * FT
    s("hs125/zr/alt", 0); s("hs125/zr/pitch", 1.0)
    s("hs125/ap/fcs", 3)
    s("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot", 90)
    s("hs125/zr/mode", 1)
    st["ias"] = 140
    s("sim/cockpit2/controls/flap_ratio", 2 / 3)
    run(20)
    s("hs125/zr/alt", 1)
    worst, gp, t = 9.0, False, 0.0
    while t < 900 and m.h / FT > 400:
        run(1)
        t += 1
        hd = g("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot")
        if abs(hd) < 0.3 and t > 60:
            worst = min(worst, abs(hd)) if worst == 9.0 else max(worst, abs(hd))
        vd = g("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot")
        if not gp and g("sim/cockpit2/radios/indicators/nav1_display_horizontal") == 1 and abs(vd) < 0.3:
            gp = True
            s("hs125/zr/mode", 2)
            s("sim/cockpit2/controls/flap_ratio", 1); s("sim/cockpit2/controls/gear_handle_down", 1)
            st["ias"] = 120
            check(g("hs125/zr/alt") == 1, "ALT on until GLIDE PATH is selected")
    check(gp, "glide path reached and GLIDE PATH selected")
    hd = g("sim/cockpit2/radios/indicators/nav1_hdef_dots_pilot")
    vd = g("sim/cockpit2/radios/indicators/nav1_vdef_dots_pilot")
    check(g("hs125/zr/alt") == 0 and g("hs125/zr/pitch") == 0, "GLIDE PATH: ALT off, PITCH back to zero")
    # within a dot of both: near the threshold a glide-path dot (0.28 deg) is only a few metres
    check(m.h / FT <= 450 and abs(hd) < 1.0 and abs(vd) < 1.0,
          "at %.0f ft: localiser %.2f, glide path %.2f dots" % (m.h / FT, hd, vd))

    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
