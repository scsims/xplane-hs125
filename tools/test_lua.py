#!/usr/bin/env python3
"""Run the XLua systems script outside X-Plane against stubbed datarefs, to catch runtime
errors (nil globals, bad arithmetic) before the user loads it.

    <venv>/bin/python tools/test_lua.py [path/to/DataRefs.txt]

Needs the `lupa` package.  Dataref types (scalar or array) are read from X-Plane's DataRefs.txt
so the stubs behave like the real thing.  The scenario: battery on, start engine 2 and let it
"light", idle, full throttle, idle, start engine 1, then shut both down with the HP cocks.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from xlua_stub import XLua  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUA = os.path.join(ROOT, "src", "lua")


def main():
    x = XLua(quiet=True)
    for d in ("Dominie_autopilot", "Dominie_cabin", "Dominie_flight_test", "Dominie_instruments", "Dominie_panel", "Dominie_radio", "Dominie_startup", "Dominie_systems", "Dominie_test_pilot", "Dominie_zero_reader"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    x.call("flight_start")
    g = x.envs["Dominie_systems.lua"]
    store = {k: x.arr(k) for k in ("sim/cockpit2/engine/indicators/N1_percent",
                                   "sim/flightmodel2/engines/engine_is_burning_fuel",
                                   "sim/cockpit2/engine/indicators/fuel_flow_kg_sec",
                                   "sim/cockpit2/engine/actuators/throttle_ratio",
                                   "sim/cockpit2/electrical/bus_volts",
                                   "sim/cockpit2/engine/actuators/mixture_ratio")}
    commands = {"hs125/start/press": lambda ph, d: x.command("hs125/start/press", ph),
                "hs125/test/mark": lambda ph, d: x.command("hs125/test/mark", ph)}
    fdr_after = lambda: None  # noqa: E731  (x.step runs every script's callbacks)

    n1, burning, ff = store["sim/cockpit2/engine/indicators/N1_percent"], \
        store["sim/flightmodel2/engines/engine_is_burning_fuel"], \
        store["sim/cockpit2/engine/indicators/fuel_flow_kg_sec"]
    lever, volts = store["sim/cockpit2/engine/actuators/throttle_ratio"], store["sim/cockpit2/electrical/bus_volts"]
    mixture = store["sim/cockpit2/engine/actuators/mixture_ratio"]

    for k in ("battery", "lp_cock1", "lp_cock2", "lp_pump1", "lp_pump2", "hp_cock1", "hp_cock2"):
        x.set("hs125/sw/" + k, 1)
    volts[0] = 24.0
    x.set("sim/cockpit2/temperature/outside_air_temp_degc", 15.0)

    last_sel = [0]

    def run(seconds, eng=None, target=None):
        for _ in range(int(seconds / 0.05)):
            if x.get("hs125/sw/eng_start_sel"):
                last_sel[0] = x.get("hs125/sw/eng_start_sel")
            for e in (0, 1):
                if mixture[e] >= 0.5 and n1[e] > 8:
                    burning[e] = 1
                if mixture[e] < 0.5:
                    burning[e] = 0
                crank = eng == e or (eng == "auto" and x.get("hs125/lt/starter_operating") == 1
                                     and last_sel[0] == e + 1)
                goal = (40.5 + 59.5 * lever[e]) if burning[e] else (27 if crank else 0)
                n1[e] += (goal - n1[e]) * 0.05
                ff[e] = (0.056 + 0.33 * lever[e]) * min(1.0, n1[e] / 40.0) ** 2 if burning[e] else 0
            x.step(0.05)

    x.set("hs125/sw/eng_start_sel", 2)
    commands["hs125/start/press"](0, 0)
    commands["hs125/start/press"](2, 0)
    run(45, eng=1)
    assert burning[1] == 1, "engine 2 did not light in the stub"
    lever[1] = 1.0
    run(20)
    lever[1] = 0.0
    run(10)
    x.set("hs125/sw/eng_start_sel", 1)
    commands["hs125/start/press"](0, 0)
    commands["hs125/start/press"](2, 0)
    run(45, eng=0)
    x.set("hs125/sw/hp_cock1", 0)
    x.set("hs125/sw/hp_cock2", 0)
    run(10)
    jpt = x.arr("hs125/ind/jpt")
    commands["hs125/test/mark"](0, 0)
    # X-Plane's Flight > Start Engines to Running (Dominie_startup.lua): from shut down, both run
    x.command("sim/operation/auto_start", 0)
    run(240, eng="auto")
    print("\n".join(l for l in x.log if "start-up" in l))
    assert burning[0] == 1 and burning[1] == 1, "auto start: engines %d/%d" % (burning[0], burning[1])
    assert x.get("sim/flightmodel2/misc/auto_start_in_progress") == 0, "auto start still in progress"
    assert x.get("hs125/sw/bat_sel") == 1 and x.get("hs125/sw/gen1") == 1 and x.get("hs125/sw/gen2") == 1
    x.command("sim/operation/auto_board", 0)
    run(15)
    assert x.get("sim/flightmodel2/misc/auto_board_in_progress") == 0, "boarding still in progress"
    print("ok: auto start and boarding")
    print("ok: ran %d commands, final N1 %.1f/%.1f, JPT %.0f/%.0f, mixture %d/%d" % (
        len(list(x.g.CMDS)), n1[0], n1[1], jpt[0], jpt[1], mixture[0], mixture[1]))


if __name__ == "__main__":
    main()
