#!/usr/bin/env python3
"""Check the flight-instruments script (src/lua/Dominie_instruments) against stubbed datarefs.

    <venv>/bin/python tools/test_instruments.py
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


def wrap(a):
    return (a + 180) % 360 - 180


def main():
    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_instruments"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    g, s, a = x.get, x.set, x.arr
    volts = a("sim/cockpit2/electrical/bus_volts")
    volts[0] = 0
    s("sim/flightmodel/position/mag_psi", 100.0); s("sim/flightmodel/position/psi", 98.0)
    s("sim/flightmodel/position/latitude", 52.0)
    s("sim/flightmodel/forces/g_nrml", 1.0)
    x.call("flight_start")
    volts[0] = 28
    s("hs125/sw/inv1", 1)

    def run(sec):
        for _ in range(int(sec / 0.05)):
            x.step(0.05)

    print("compass")
    run(1)
    check(g("hs125/ind/comp_mode") == 0, "COMP off: mode indicator striped")
    s("hs125/sw/comp", 1); s("hs125/sw/slaved", 1); s("hs125/ap/fcs", 1)
    run(1)
    err = wrap(100 - g("hs125/ind/comp_hdg"))
    check(abs(err) > 1 and g("hs125/ind/comp_mode") == 2, "switched on unsynchronised (%.0f deg out), mode MAG" % err)
    sync = g("hs125/ind/comp_sync")
    check((sync > 0) == (err > 0) and sync != 0, "sync pointer shows which way: %.2f" % sync)
    cmd = "hs125/comp/sync_l" if err > 0 else "hs125/comp/sync_r"
    x.command(cmd, 0)
    run(8)
    x.command(cmd, 2)
    check(abs(wrap(100 - g("hs125/ind/comp_hdg"))) < 0.2 and abs(g("hs125/ind/comp_sync")) < 0.02,
          "holding %s synchronises and stops at alignment" % cmd[-6:])
    s("sim/flightmodel/position/mag_psi", 160.0); s("sim/flightmodel/position/psi", 158.0)
    run(1)
    check(abs(g("hs125/ind/comp_hdg") - 160) < 0.2, "follows a turn")
    s("hs125/ap/fcs", 0)
    run(0.5)
    check(abs(g("hs125/ind/comp_hdg") - 158) < 0.2 and g("hs125/ind/comp_mode") == 1, "selector TRUE: true heading, TRUE shown")
    s("hs125/ap/fcs", 1)
    s("hs125/sw/slaved", 0)
    run(1800)
    drift = wrap(g("hs125/ind/comp_hdg") - 160)
    check(g("hs125/ind/dg_flag") == 1 and 3 < abs(drift) < 12, "DG half an hour: DG flag, %.1f deg wander" % drift)
    s("hs125/sw/slaved", 1)
    run(1)
    check(g("hs125/ind/dg_flag") == 0, "SLAVED: flag clears")

    print("horizon gyro")
    s("sim/flightmodel/position/theta", 3.0); s("sim/flightmodel/position/phi", 0.0)
    run(0.5)
    check(g("hs125/ind/hgu_off") == 1, "HORIZON off: OFF flag")
    s("hs125/sw/horizon", 1)
    run(0.5)
    e0 = abs(g("hs125/ind/hgu_roll"))
    check(g("hs125/ind/hgu_off") == 0 and e0 > 1, "switched on tumbled: %.0f deg of roll error" % e0)
    x.command("hs125/hgu/fast_erect", 0)
    run(10)
    e1 = abs(g("hs125/ind/hgu_roll"))
    check(abs((e0 - e1) - 2.0) < 0.5, "fast erection does nothing in the first 40 s (%.1f deg in 10 s)" % (e0 - e1))
    run(55)
    x.command("hs125/hgu/fast_erect", 2)
    check(abs(g("hs125/ind/hgu_roll")) < 0.1 and abs(g("hs125/ind/hgu_pitch") - 3) < 0.1, "fast erection after 40 s: erect")

    print("turn and slip, accelerometer, clock, standby compass")
    s("sim/cockpit2/gauges/indicators/turn_rate_heading_deg_pilot", 3.0)
    s("hs125/sw/ts", 0)
    run(2)
    check(g("hs125/ind/ts_off") == 1 and g("hs125/ind/ts_turn") == 0, "T & S off: OFF flag, pointer central")
    s("hs125/sw/ts", 1)
    run(0.2)
    check(g("hs125/ind/ts_turn") == 3, "T & S on: rate 1 turn")
    acc = a("hs125/ind/accel")
    s("sim/flightmodel/forces/g_nrml", 2.4); run(0.2)
    s("sim/flightmodel/forces/g_nrml", -0.5); run(0.2)
    s("sim/flightmodel/forces/g_nrml", 1.0); run(0.2)
    check(acc[1] == 2.4 and acc[2] == -0.5 and acc[0] == 1.0, "accelerometer keeps +2.4 and -0.5")
    x.once("hs125/accel/reset"); run(0.1)
    check(acc[1] == 1.0 and acc[2] == 1.0, "PUSH TO SET resets them")
    clk = a("hs125/ind/clock")
    s("sim/time/local_time_sec", 3 * 3600 + 30 * 60)
    run(0.1)
    check(abs(clk[0] - 105) < 0.1 and abs(clk[1] - 180) < 0.1, "03:30: hour hand 105 deg, minute 180 deg")
    x.once("hs125/clock/et"); run(90); x.once("hs125/clock/et")
    et = (clk[2], clk[3])
    run(10)
    check(abs(et[0] - 180) < 1 and abs(et[1] - 36) < 1 and clk[2] == et[0], "ET 90 s: second hand 180, minute 36 deg; stopped")
    x.once("hs125/clock/et"); run(0.1)
    check(clk[2] == 0 and clk[3] == 0, "third press: back to waiting")
    s("sim/flightmodel/position/mag_psi", 250.0)
    run(1)
    mid = g("hs125/ind/stby_hdg")
    run(15)
    check(160 < mid < 245 and abs(g("hs125/ind/stby_hdg") - 250) < 1, "standby compass swings round (%.0f after 1 s) and settles" % mid)

    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
