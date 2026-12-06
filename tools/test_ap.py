#!/usr/bin/env python3
"""Exercise the SEP 2C auto-pilot script against the crude flight model of test_autopilot.py.

    <venv>/bin/python tools/test_ap.py [--quiet]

Follows the Pilot's Notes in-flight sequence: masters, POWER, wait for RDY, A and E in,
ENGAGE, then attitude hold, HEIGHT lock, the PITCH control's two rates, a BANK-knob turn,
a pre-selected turn with ALTER HEADING, the g-switch and the cut-out button.  Checks that
each mode does what the Notes say; says nothing about how well it flies in X-Plane.
"""
import argparse
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402
from test_autopilot import Model, KT, FT  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")
FAILS = []


def check(cond, what):
    print(("  ok    " if cond else "  FAIL  ") + what)
    if not cond:
        FAILS.append(what)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args()

    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_instruments", "Dominie_panel", "Dominie_radio", "Dominie_systems"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    x.set("sim/operation/prefs/startup_running", 1)
    burning = x.arr("sim/flightmodel2/engines/engine_is_burning_fuel")
    mix = x.arr("sim/cockpit2/engine/actuators/mixture_ratio")
    burning[0] = burning[1] = 1
    mix[0] = mix[1] = 1
    x.arr("sim/cockpit2/electrical/bus_volts")[0] = 28
    x.call("flight_start")
    for k in ("battery", "lp_cock1", "lp_cock2", "lp_pump1", "lp_pump2", "hp_cock1", "hp_cock2", "gen1", "gen2",
              "inv1", "inv2"):
        x.set("hs125/sw/" + k, 1)
    x.arr("sim/flightmodel/weight/m_fuel")[0] = x.arr("sim/flightmodel/weight/m_fuel")[1] = 1360.8
    thr = x.arr("sim/cockpit2/engine/actuators/throttle_ratio")
    thr[0] = thr[1] = 0.55
    x.set("sim/flightmodel/weight/m_fixed", 362.9)

    # in the air at 10,000 ft and 230 kt, clean, wings level, roughly trimmed
    m = Model(x, 0.0)
    m.ground, m.flap, m.gear = False, 0.0, 0.0
    m.h, m.V, m.th, m.psi = 10000 * FT, 230 / KT * 1.15, 1.5, 90.0
    x.set("sim/cockpit2/controls/flap_ratio", 0)
    x.set("sim/cockpit2/controls/gear_handle_down", 0)
    for k in ("speedbrake_ratio", "parking_brake_ratio", "aileron_trim", "rudder_trim"):
        x.set("sim/cockpit2/controls/" + k, 0)
    x.set("sim/cockpit2/controls/elevator_trim", -0.05)
    t = [0.0]
    freeze = [True]
    hist = []

    def run(sec, each=None):
        n = int(sec / 0.05)
        for _ in range(n):
            m.step(0.05)
            x.set("sim/flightmodel/position/mag_psi", (m.psi - 2.0) % 360)
            n_load = 1.0 + m.q * math.radians(1) * m.V / 9.81
            x.set("sim/flightmodel/forces/g_nrml", n_load)
            x.step(0.05)
            # a released axis goes back to the pilot, whose hands are off
            for ov, ax in (("pitch", "yoke_pitch_ratio"), ("roll", "yoke_roll_ratio"), ("heading", "yoke_heading_ratio")):
                if x.get("sim/operation/override/override_joystick_" + ov) != 1:
                    x.set("sim/joystick/" + ax, 0)
            if freeze[0]:
                m.h, m.V, m.th, m.gam, m.q, m.phi, m.p = 10000 * FT, 230 / KT * 1.15, 1.5, 0.0, 0.0, 0.0, 0.0
            t[0] += 0.05
            if each:
                each()
        hist.append((t[0], m.h / FT, m.th, m.phi, m.psi, m.V * KT))

    g = lambda k: x.get("hs125/ap/" + k)  # noqa: E731
    s = lambda k, v: x.set("hs125/ap/" + k, v)  # noqa: E731

    print("power and engagement")
    s("master", 1); s("master4", 1); s("ac26", 1); s("power", 1)
    run(30)
    check(g("mi_ap") == 0, "no RDY after 30 s")
    run(35)
    check(g("mi_ap") == 1, "RDY after 65 s")
    freeze[0] = False
    s("a", 1); s("e", 1)
    th_eng = m.th
    x.once("hs125/ap/engage")
    run(1)
    check(g("mi_ap") == 2 and g("engaged") == 1, "IN with both channels")
    x.set("hs125/ap/damper", 1)
    run(1)
    check(g("mi_yd") == 1, "YAW DAMPER IN")

    print("attitude hold")
    th0, psi0 = th_eng, x.get("sim/flightmodel/position/mag_psi")
    run(60)
    check(abs(m.th - th0) < 1.0, "pitch held at engagement value: %.1f -> %.1f deg" % (th0, m.th))
    check(abs(m.phi) < 2, "wings level: %.1f deg" % m.phi)
    hdg = x.get("sim/flightmodel/position/mag_psi")
    check(abs((hdg - psi0 + 180) % 360 - 180) < 3, "heading held: %.0f -> %.0f" % (psi0, hdg))
    check(abs(x.get("hs125/ap/trim_ind")) < 0.3, "trim indicator near centre: %.2f" % x.get("hs125/ap/trim_ind"))

    print("pitch control and height lock")
    th0 = m.th
    x.command("hs125/ap/pitch_up", 0)
    run(0.8)
    x.command("hs125/ap/pitch_up", 2)
    run(20)
    check(m.th > th0 + 0.2, "slow rate raised the nose: %.1f -> %.1f" % (th0, m.th))
    s("height", 1)
    run(5)
    h_lock = m.h / FT
    run(60)
    check(abs(m.h / FT - h_lock) < 150, "height lock holds %.0f ft (now %.0f)" % (h_lock, m.h / FT))
    x.command("hs125/ap/pitch_down", 0)
    run(0.8)
    x.command("hs125/ap/pitch_down", 2)
    check(g("height") == 1, "first pressure leaves the height lock in")
    x.command("hs125/ap/pitch_down", 0)
    run(1.5)
    x.command("hs125/ap/pitch_down", 2)
    check(g("height") == 0, "second pressure takes the height lock out")
    s("height", 1)
    run(60)

    print("BANK knob")
    for _ in range(4):
        x.once("hs125/ap/bank_right")
    run(25)
    check(abs(m.phi - 20) < 3, "bank knob 4 clicks right holds 20 deg: %.1f" % m.phi)
    for _ in range(4):
        x.once("hs125/ap/bank_left")
    run(40)
    check(abs(m.phi) < 2, "back to the detent: wings level %.1f" % m.phi)
    psi_a = x.get("sim/flightmodel/position/mag_psi")
    run(40)
    psi_b = x.get("sim/flightmodel/position/mag_psi")
    check(abs((psi_b - psi_a + 180) % 360 - 180) < 2, "new heading held: %.0f -> %.0f" % (psi_a, psi_b))

    print("ALTER HEADING")
    bug = (psi_b + 60) % 360
    x.set("sim/cockpit2/autopilot/heading_dial_deg_mag_pilot", bug)
    x.command("hs125/ap/alter_heading", 0)
    run(1.0)
    x.command("hs125/ap/alter_heading", 2)
    run(5)
    check(abs(m.phi) < 2, "a 1 s press does nothing")
    x.command("hs125/ap/alter_heading", 0)
    run(2.5)
    x.command("hs125/ap/alter_heading", 2)
    maxbank = [0.0]
    run(90, lambda: maxbank.__setitem__(0, max(maxbank[0], abs(m.phi))))
    hdg = x.get("sim/flightmodel/position/mag_psi")
    check(abs((hdg - bug + 180) % 360 - 180) < 2, "settled on %.0f (now %.0f)" % (bug, hdg))
    check(maxbank[0] < 26, "bank stayed within 25 deg: %.1f" % maxbank[0])
    check(abs(m.h / FT - h_lock) < 300, "height held through the turn: %.0f ft" % (m.h / FT))

    print("cut-outs")
    s("e", 0)
    run(2)
    check(g("mi_ap") == 3 and g("height") == 0, "E out: RDY and IN, height lock released")
    s("e", 1)
    run(2)
    check(g("mi_ap") == 2, "E back in: IN")
    x.once("hs125/ap/cutout")
    run(1)
    check(g("engaged") == 0 and g("mi_ap") == 1, "cut-out button: disengaged, RDY")
    check(x.get("sim/operation/override/override_joystick_pitch") == 0, "pitch axis released")
    check(g("mi_yd") == 1, "yaw damper stays in")
    x.once("hs125/ap/engage")
    run(1)
    s("master4", 0)
    run(1)
    check(g("engaged") == 0 and g("power") == 0 and g("mi_ap") == 0, "single master off: all off")

    if not args.quiet:
        for ln in x.log:
            if ln.startswith("HS125 ap"):
                print("   ", ln)
    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
