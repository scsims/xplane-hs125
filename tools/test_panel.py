#!/usr/bin/env python3
"""Check the cockpit-detail script (src/lua/Dominie_panel) against stubbed datarefs.

    <venv>/bin/python tools/test_panel.py

Stick shaker, fuel flow and FUEL GONE, hydraulic pressures and flow indicators, the engine
fire warning, the CAGS and the extinguisher bottles.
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
    x.call("flight_start")
    for k in ("battery", "inv1", "inv2", "lp_cock1", "lp_cock2", "lp_pump1", "lp_pump2"):
        s("hs125/sw/" + k, 1)
    volts[0] = 28
    s("hs125/eng/thrust_k", 1.0)

    def run(sec):
        for _ in range(int(sec / 0.05)):
            x.step(0.05)

    print("hydraulics")
    run(1)
    hp = a("hs125/ind/hyd_psi")
    flow = a("hs125/ind/hyd_flow")
    check(hp[0] == 0 and flow[0] == 2, "engines stopped: no pressure, FLOW FAIL")
    check(g("hs125/lt/stby_hyd_lp") == 1, "STBY HYD LP light on")
    n1 = a("sim/cockpit2/engine/indicators/N1_percent")
    n1[0] = 40.5
    s("hs125/sw/hp_cock1", 1)
    run(10)
    check(hp[0] >= 2900 and flow[0] == 1 and flow[1] == 2, "No 1 running: %.0f psi, FLOW 1 NORM, FLOW 2 FAIL" % hp[0])
    check(g("hs125/lt/stby_hyd_lp") == 0, "STBY HYD LP light out")
    s("sim/cockpit2/controls/left_brake_ratio", 1.0)
    run(0.5)
    check(1000 < hp[1] < 1400 and hp[2] == 0, "port brake applied: %.0f psi" % hp[1])
    s("sim/cockpit2/controls/left_brake_ratio", 0.0)
    volts[0] = 0
    run(0.5)
    check(flow[0] == 0, "no DC: FLOW indicators striped")
    volts[0] = 28

    print("fuel flow")
    ff = a("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
    ff[0] = ff[1] = 0.1                       # 794 lb/h each
    run(5)
    fl = a("hs125/ind/fuel_flow")
    check(abs(fl[0] - 794) < 5, "fuel flow 1: %.0f lb/h" % fl[0])
    x.once("hs125/fuel/gone_reset")
    run(360)                                  # 6 min at 1,587 lb/h = 159 lb
    d = a("hs125/ind/fuel_gone_digits")
    shown = (d[0] * 100 + d[1] * 10 + d[2]) * 10
    check(150 <= shown <= 160, "FUEL GONE after 6 min: %d lb" % shown)
    s("hs125/sw/inv2", 0)
    run(5)
    check(fl[0] == 0, "No 2 inverter off: fuel flow reads zero")
    s("hs125/sw/inv2", 1)

    print("stall warning")
    x.command("hs125/stall/test1", 0)
    vals = []
    for _ in range(20):
        x.step(0.01)
        vals.append(g("hs125/ind/shaker"))
    check(max(vals) - min(vals) > 1.0, "STALL TEST shakes the column")
    x.command("hs125/stall/test1", 2)
    run(0.1)
    check(g("hs125/ind/shaker") == 0, "released: still")

    print("fire")
    fire = a("hs125/lt/fire")
    x.command("hs125/fire/test2", 0)
    run(1)
    check(fire[1] == 1 and fire[0] == 0, "FIRE 2 TEST: ENG 2 FIRE light")
    x.command("hs125/fire/test2", 2)
    run(0.5)
    check(fire[1] == 0, "released: out")
    a("sim/cockpit2/annunciators/engine_fires")[0] = 1
    run(0.5)
    check(fire[0] == 1, "engine 1 fire: ENG 1 FIRE light")
    ext = a("sim/cockpit2/engine/actuators/fire_extinguisher_on")
    fired = a("hs125/ind/ext_fired")
    x.once("hs125/fire/shot1_down")          # guard down: the selector cannot move
    check(a("hs125/sw/fire_shot")[0] == 1, "guard closed: SHOT selector locked at OFF")
    x.once("hs125/fire/guard1"); x.once("hs125/fire/guard2")
    check(a("hs125/ui/fire_guard")[0] == 1, "guard lifted")
    x.once("hs125/fire/shot1_down")          # OFF -> SHOT 1
    run(0.2)
    check(ext[0] == 1 and fired[0] == 1 and fired[1] == 0, "SHOT 1: bottle 1 into engine 1")
    x.once("hs125/fire/shot1_up"); x.once("hs125/fire/shot1_up")     # -> SHOT 2
    run(0.2)
    check(fired[1] == 1, "SHOT 2: bottle 2 as well")
    x.once("hs125/fire/shot2_down")
    run(0.2)
    check(ext[1] == 0, "both bottles gone: nothing left for engine 2")

    print("batch 2: battery selector, cross-feed and transfer, pressurisation")
    s("hs125/sw/bat_sel", 0)
    run(0.2)
    check(g("hs125/lt/int_start") == 1, "INT START: INT START AVAILABLE light")
    s("hs125/sw/bat_sel", 1)
    run(0.2)
    check(g("hs125/lt/int_start") == 0, "NORMAL: light out")
    tanks = a("sim/flightmodel/weight/m_fuel")
    tanks[0], tanks[1] = 1000.0, 1000.0
    s("hs125/sw/lp_pump2", 0)
    x.once("hs125/fuel/xfeed_down")
    run(0.5)
    check(g("sim/cockpit2/fuel/fuel_tank_selector_left") == 4 and g("sim/cockpit2/fuel/fuel_tank_selector_right") == 4,
          "X-FEED: both engines on both tanks")
    check(g("hs125/ind/fuel_transfer") == 1, "FUEL TRANSFER shows SHUT at X-FEED")
    x.once("hs125/fuel/xfeed_down")
    ff[0] = ff[1] = 0.0
    run(60)
    moved = (tanks[0] - 1000.0) * 2.20462
    check(g("hs125/ind/fuel_transfer") == 2 and 14 < moved < 19,
          "TRANSFER with only No 1 pump: %.0f lb into the port tank in a minute" % moved)
    s("hs125/sw/lp_pump2", 1)
    x.once("hs125/fuel/xfeed_up"); x.once("hs125/fuel/xfeed_up")
    run(0.5)
    check(g("sim/cockpit2/fuel/fuel_tank_selector_left") == 1, "lever OFF: each engine on its own tank")
    for _ in range(16):
        x.once("hs125/cabin/set_up")
    run(0.5)
    check(g("sim/cockpit2/pressurization/actuators/cabin_altitude_ft") == 8000, "AUTO: controller sets cabin 8,000 ft")
    s("hs125/sw/cabin_auto", 0)
    s("sim/cockpit2/pressurization/indicators/cabin_altitude_ft", 5000)
    run(0.1)
    x.command("hs125/cabin/climb", 0)
    run(60)
    x.command("hs125/cabin/climb", 2)
    tgt = g("sim/cockpit2/pressurization/actuators/cabin_altitude_ft")
    check(5400 < tgt < 5600, "MANUAL CLIMB held a minute: cabin target %.0f ft" % tgt)
    s("sim/cockpit2/pressurization/indicators/cabin_altitude_ft", 11000)
    run(0.5)
    check(g("hs125/lt/cabin_alt") == 1 and g("hs125/lt/cags") in (0, 1), "cabin 11,000 ft: CABIN ALT light")

    print("batch 3: brakes, emergency undercarriage, oxygen, ice and rain")
    sby = a("hs125/ind/sby_brake")
    s("hs125/sw/handbrake", 2)
    run(0.5)
    check(g("sim/cockpit2/controls/parking_brake_ratio") == 1 and sby[0] == 1 and sby[1] == 1, "PARK: brakes on, SBY BRAKE L and R ON")
    s("hs125/sw/handbrake", 1)
    run(0.5)
    check(g("sim/cockpit2/controls/parking_brake_ratio") == 0 and sby[0] == 0, "STANDBY, pedals off: blank")
    s("sim/cockpit2/controls/left_brake_ratio", 1.0)
    run(0.5)
    check(sby[0] == 1 and sby[1] == 0, "STANDBY, left pedal: SBY BRAKE L ON")
    s("sim/cockpit2/controls/left_brake_ratio", 0.0)
    s("hs125/sw/handbrake", 0)
    s("sim/cockpit2/controls/parking_brake_ratio", 1)
    run(0.5)
    check(g("hs125/sw/handbrake") == 2, "X-Plane's parking brake moves the handbrake to PARK")
    s("sim/cockpit2/controls/parking_brake_ratio", 0)
    run(0.5)
    s("sim/cockpit2/controls/gear_handle_down", 0); s("sim/cockpit2/controls/flap_ratio", 0)
    for _ in range(45):
        x.once("hs125/gear/handpump"); run(0.1)
    check(g("sim/cockpit2/controls/gear_handle_down") == 0, "handpump without EMERG UC: nothing")
    s("hs125/sw/emerg_uc", 1)
    for _ in range(45):
        x.once("hs125/gear/handpump"); run(0.1)
    check(g("sim/cockpit2/controls/gear_handle_down") == 1 and g("sim/cockpit2/controls/flap_ratio") == 0,
          "EMERG UC and 45 strokes: gear down, flaps not yet")
    for _ in range(20):
        x.once("hs125/gear/handpump"); run(0.1)
    check(g("sim/cockpit2/controls/flap_ratio") == 1, "20 more: flaps to LAND")
    s("sim/cockpit2/controls/gear_handle_down", 0)
    run(0.2)
    check(g("sim/cockpit2/controls/gear_handle_down") == 1, "selector held down once the auxiliary system is used")
    s("sim/aircraft/overflow/acf_o2_bottle_cap_liters", 8600.0)
    s("sim/cockpit2/oxygen/indicators/o2_bottle_rem_liter", 8600.0)     # X-Plane's bottle (the LOX) full
    oxp, oxf = a("hs125/ind/oxy_press"), a("hs125/ind/oxy_flow")
    a("hs125/sw/oxy_reg")[0] = 1
    flows = []
    for _ in range(100):
        x.step(0.05); flows.append(oxf[0])
    check(150 <= oxp[0] <= 210 and 0 < sum(flows) < 100, "pilot's regulator on: %.0f psi, OXY FLOW blinking" % oxp[0])
    check(g("sim/cockpit2/oxygen/actuators/o2_valve_on") == 1 and oxp[1] == 0, "X-Plane oxygen on; co-pilot's regulator off")
    n1[1] = 0
    ws = a("hs125/sw/ws_side")
    ws[0] = ws[1] = 1
    x.command("hs125/ws/power_on", 0); run(0.5); x.command("hs125/ws/power_on", 2)
    run(0.5)
    check(g("hs125/lt/altr_fail") == 1 and g("sim/cockpit2/ice/ice_window_heat_on") == 0,
          "POWER SUPPLY ON with No 2 stopped: POWER FAIL stays on")
    n1[1] = 40.5
    run(0.5)
    check(g("hs125/lt/altr_fail") == 1, "No 2 running but alternator not latched: POWER FAIL")
    x.command("hs125/ws/power_on", 0); run(0.5); x.command("hs125/ws/power_on", 2)
    run(0.5)
    check(g("hs125/lt/altr_fail") == 0 and g("sim/cockpit2/ice/ice_window_heat_on") == 1,
          "POWER SUPPLY held ON: alternator latched, windscreen heat on")
    s("hs125/sw/wing_tail", 1)
    run(600)
    q = g("hs125/ind/deice_fluid")
    check(g("sim/cockpit2/ice/ice_surfce_heat_on") == 1 and 2.2 < q < 2.35, "WING and TAIL 10 min: %.2f gal left" % q)
    s("hs125/sw/wing_tail", 0)
    x.once("hs125/deice/prime_up"); x.once("hs125/deice/prime_up")       # time switch to 2 min
    run(60)
    check(g("sim/cockpit2/ice/ice_surfce_heat_on") == 1 and 0.9 < g("hs125/sw/deice_prime") < 1.1,
          "AIRFRAME DE-ICE time switch: pump priming, 1 min left")
    run(70)
    check(g("sim/cockpit2/ice/ice_surfce_heat_on") == 0 and g("hs125/sw/deice_prime") == 0, "time switch run down: pump off")
    s("sim/cockpit2/annunciators/ice", 1); s("hs125/sw/ice_det", 1)
    run(1)
    check(g("hs125/lt/ice_warn") == 1, "ice detected: ICE WARN")
    s("sim/cockpit2/annunciators/ice", 0)
    run(20)
    check(g("hs125/lt/ice_warn") == 1, "still on 20 s after the ice stops")
    run(15)
    check(g("hs125/lt/ice_warn") == 0, "out after 30 s")

    print("sixth batch: windscreen overheat, methanol, TURB HOT, R/BAY HOT, crash services, EMERG AIR")
    fs = a("hs125/fail/screen")
    fs[0] = 1
    lsc = a("hs125/lt/screen_overheat")
    seen = []
    for _ in range(int(240 / 0.05)):
        x.step(0.05); seen.append(lsc[0])
    flips = sum(1 for i in range(1, len(seen)) if seen[i] != seen[i - 1])
    check(flips >= 3 and lsc[1] == 0, "L regulator fault: SCREEN OVERHEAT L cycles (%d changes), R out" % flips)
    fs[0] = 2
    run(1)
    check(lsc[0] == 1, "L relay stuck open: SCREEN OVERHEAT L steady")
    fs[0] = 0
    run(120)
    check(lsc[0] == 0 and g("sim/cockpit2/ice/ice_window_heat_on") == 1, "fault cleared: light out, heating")
    x.command("hs125/ws/power_off", 0); run(0.5); x.command("hs125/ws/power_off", 2)
    run(0.5)
    check(g("hs125/lt/altr_fail") == 1 and g("sim/cockpit2/ice/ice_window_heat_on") == 0, "POWER SUPPLY held OFF: alternator off")
    s("sim/flightmodel/failures/window_ice", 0.5)
    for _ in range(4):
        x.once("hs125/ws/methanol"); run(0.3)
    wi = g("sim/flightmodel/failures/window_ice")
    check(0.15 < wi < 0.25, "four methanol strokes: window ice 0.50 -> %.2f" % wi)
    lt = a("hs125/lt/turb_hot")
    x.command("hs125/test/turb2", 0); run(0.2)
    check(lt[1] == 1 and lt[0] == 0, "TURB 2 HOT press-to-test")
    x.command("hs125/test/turb2", 2); run(0.2)
    a("hs125/fail/turb_hot")[0] = 1
    run(6)
    check(lt[0] == 1 and g("hs125/lt/cags") + 0 >= 0, "No 1 bearing overheating: TURB 1 HOT")
    n1[0] = 0
    run(20)
    check(lt[0] == 1, "engine shut down: still hot after 20 s")
    run(30)
    check(lt[0] == 0, "cooled: out")
    av = a("hs125/sw/air_valve")
    av[0] = av[1] = 1
    s("hs125/fail/rbay_hot", 1)
    run(10)
    check(g("hs125/lt/rbay_hot") == 1, "rear bay overheating: R/BAY HOT")
    av[0] = av[1] = 0
    run(60)
    check(g("hs125/lt/rbay_hot") == 0, "both AIR VALVES closed: cools, out")
    s("hs125/fail/rbay_hot", 0)
    gh = a("hs125/lt/gen_hot")
    x.command("hs125/test/gen_hot1", 0); run(0.2)
    check(gh[0] == 1, "GEN 1 HOT press-to-test")
    x.command("hs125/test/gen_hot1", 2); run(0.2)
    check(gh[0] == 0, "GEN 1 HOT out")
    s("hs125/sw/gen1", 1); s("hs125/sw/gen2", 1)
    s("sim/flightmodel/forces/g_nrml", 3.4)
    run(0.5)
    s("sim/flightmodel/forces/g_nrml", 1.0)
    run(0.5)
    check(g("hs125/lt/crash") == 1 and g("hs125/lt/gen1_fail") == 1 and g("hs125/lt/gen2_fail") == 1
          and a("sim/cockpit2/electrical/generator_on")[0] == 0, "3.4 g: crash services trip both generators")
    s("hs125/sw/crash_isolate", 1)
    run(0.5)
    check(a("sim/cockpit2/electrical/generator_on")[0] == 1, "crash services isolated: generators back")
    s("sim/flightmodel/failures/onground_any", 0)
    s("hs125/sw/emerg_air", 1); run(0.2)
    s("hs125/sw/emerg_air", 0); run(0.2)
    check(g("hs125/sw/emerg_air") == 1, "EMERG AIR cannot be locked again in the air")
    s("sim/flightmodel/failures/onground_any", 1)
    s("hs125/sw/emerg_air", 0); run(0.2)
    check(g("hs125/sw/emerg_air") == 0, "locked again on the ground")

    print("seventh batch: wipers and the hot-rod ice detector")
    wd, wsw = a("hs125/ind/wiper_deg"), a("hs125/sw/wiper")
    x.once("hs125/wiper/l_up")
    seen = []
    for _ in range(int(3 / 0.05)):
        x.step(0.05); seen.append(wd[0])
    check(max(seen) > 75 and min(seen[10:]) < 5 and wd[1] == 0, "WIPERS L FAST: sweeps 0-80 deg, R parked")
    run(0.25)
    x.once("hs125/wiper/l_down")
    run(0.1)
    stopped = wd[0]
    run(2)
    check(wsw[0] == 0 and stopped > 5 and wd[0] == stopped, "switch OFF mid-sweep: blade stops at %.0f deg" % stopped)
    x.command("hs125/wiper/l_park", 0); run(2.5); x.command("hs125/wiper/l_park", 2)
    check(wd[0] < 0.5, "PARK held: blade back to park (%.1f deg)" % wd[0])
    x.once("hs125/wiper/r_down")
    run(1.6)
    check(wsw[1] == -1 and wd[1] > 1, "WIPERS R SLOW: running")
    x.once("hs125/wiper/r_up"); x.command("hs125/wiper/r_park", 0); run(3); x.command("hs125/wiper/r_park", 2)
    s("sim/cockpit2/annunciators/ice", 1)
    run(150)
    ri = g("hs125/ind/rod_ice")
    check(0.45 < ri < 0.55, "2.5 min in icing: ice on the vane %.2f" % ri)
    x.command("hs125/icerod/heat", 0); run(0.2)
    check(g("hs125/sw/ice_rod") == -1, "ICE IND held to HEAT")
    run(5); x.command("hs125/icerod/heat", 2); run(0.1)
    check(g("hs125/ind/rod_ice") < 0.05 and g("hs125/sw/ice_rod") == 0, "HEAT sheds the ice; switch back to off")
    s("sim/cockpit2/annunciators/ice", 0)
    x.once("hs125/icerod/light"); run(0.1)
    check(g("hs125/lt/ice_rod") == 1, "LIGHT: vane lit")
    x.once("hs125/icerod/light")

    print("ninth batch: LOX contents, portable oxygen, hand extinguisher")
    cap = "sim/aircraft/overflow/acf_o2_bottle_cap_liters"; rem = "sim/cockpit2/oxygen/indicators/o2_bottle_rem_liter"
    s(cap, 8600.0); s(rem, 6450.0)
    run(0.2)
    check(abs(g("hs125/ind/lox") - 0.75) < 0.01, "OXYGEN CONTENTS reads 3/4 (%.2f)" % g("hs125/ind/lox"))
    a("hs125/sw/oxy_reg")[0] = 1; s("hs125/sw/oxy_cockpit", 1)
    run(3)
    check(g("sim/cockpit2/oxygen/actuators/o2_valve_on") == 1, "regulator on: X-Plane's oxygen on")
    s(rem, 0.0)
    run(5)
    check(a("hs125/ind/oxy_press")[0] < 5 and g("sim/cockpit2/oxygen/actuators/o2_valve_on") == 0,
          "LOX empty: regulator pressure gone, no oxygen")
    x.once("hs125/o2/port_use")
    run(0.2)
    check(g("sim/cockpit2/oxygen/actuators/o2_valve_on") == 1 and g("hs125/ind/port_o2_psi") > 440,
          "mask on the portable set: oxygen again, CYL PRESS %.0f psi" % g("hs125/ind/port_o2_psi"))
    s("sim/cockpit2/pressurization/indicators/cabin_altitude_ft", 0.0)
    run(600)
    p10 = g("hs125/ind/port_o2_psi")
    check(300 < p10 < 340, "10 min at NORMAL, cabin at sea level: %.0f psi (35 min to empty)" % p10)
    for _ in range(3):
        x.once("hs125/o2/port_sel_right")
    run(0.2)
    check(g("hs125/sw/port_o2_sel") == 3 and g("sim/cockpit2/oxygen/actuators/demand_flow_setting") == 1, "EMER: 100%")
    run(1300)
    check(g("hs125/ind/port_o2_psi") == 0 and g("sim/cockpit2/oxygen/actuators/o2_valve_on") == 0, "portable set exhausted")
    x.once("hs125/o2/port_use"); s(rem, 6000.0)
    s("sim/operation/failures/rel_smoke_cpit", 6)
    x.command("hs125/fire/hand_ext", 0); run(3)
    check(g("sim/operation/failures/rel_smoke_cpit") == 6, "3 s of extinguisher: fire not yet out")
    run(3); x.command("hs125/fire/hand_ext", 2)
    check(g("sim/operation/failures/rel_smoke_cpit") == 0, "6 s: out (%.0f%% of the extinguisher left)" % (100 * g("hs125/ind/extinguisher")))

    print("rudder bias and DUMP")
    th = a("sim/flightmodel/engine/POINT_thrust")
    th[0], th[1] = 10000.0, 2000.0               # No 1 (port) stronger: yaws the nose right
    n1[0] = n1[1] = 60.0
    s("hs125/eng/thrust_k", 1.0)
    run(0.2)
    m = g("hs125/ind/rudder_bias_nm")
    check(-8000 < m < -7600, "bias ON: %.0f N m, yawing left against the asymmetry" % m)
    s("hs125/sw/rudder_bias", 0)
    run(0.2)
    check(g("hs125/ind/rudder_bias_nm") == 0, "bias OFF: nothing")
    s("hs125/sw/rudder_bias", 1)
    th[0] = th[1] = 0.0
    fd = a("sim/flightmodel2/wing/flap1_deg")
    for i in range(4):
        fd[i] = 25.0
    s("sim/cockpit2/controls/speedbrake_ratio", 1.0)
    x.once("hs125/brake/dump")
    run(5)
    check(g("hs125/ind/dump_deg") == 0, "DUMP with APPROACH flap: no effect")
    for i in range(4):
        fd[i] = 50.0
    run(5)
    check(g("hs125/ind/dump_deg") == 23 and g("hs125/ind/flap_deg") == 73, "DUMP with LANDING flap: flaps to 73 deg")
    s("sim/flightmodel/position/indicated_airspeed", 100.0)
    s("sim/flightmodel/forces/faxil_plug_acf", 0.0); s("sim/flightmodel/forces/fnrml_plug_acf", 0.0)
    x.step(0.05)
    fa, fn = g("sim/flightmodel/forces/faxil_plug_acf"), g("sim/flightmodel/forces/fnrml_plug_acf")
    check(fa > 3000 and fn < -14000, "at 100 kt: %.0f N more drag, %.0f N less lift" % (fa, -fn))
    s("sim/cockpit2/controls/speedbrake_ratio", 0.5)
    run(6)
    check(g("hs125/sw/dump") == 0 and g("hs125/ind/dump_deg") == 0, "airbrake lever forward: DUMP cancelled, flaps back to 50")

    print("battery selector lever")
    s("hs125/sw/bat_sel", 1)
    run(1)
    x.command("hs125/elec/batsel_up")
    run(0.2)
    check(g("hs125/sw/bat_sel") == 0 and g("hs125/anim/bat_sel_out") > 0.5 and g("hs125/anim/bat_sel_pos") == 1,
          "INT START selected: lever pulled out of its gate before it swings")
    run(0.4)
    check(g("hs125/anim/bat_sel_turn") == 1, "then turned 90 deg")
    run(0.4)
    check(g("hs125/anim/bat_sel_pos") == 0 and g("hs125/anim/bat_sel_turn") < 1, "swung to INT START, turning back")
    run(1)
    check(g("hs125/anim/bat_sel_out") == 0 and g("hs125/anim/bat_sel_turn") == 0, "back in its gate")

    print("MACH/ASI test, cabin altitude horn, PRESSN O'RIDE, inverter lights")
    volts[0] = 28
    s("sim/flightmodel/position/indicated_airspeed", 200.0); s("sim/flightmodel/misc/machno", 0.4)
    s("sim/cockpit2/controls/flap_ratio", 0.0)
    gd = a("sim/flightmodel2/gear/deploy_ratio")
    gd[0] = gd[1] = gd[2] = 1.0
    run(0.5)
    horn0 = g("hs125/snd/horn")
    x.command("hs125/test/mach_asi", 0); run(0.3)
    check(horn0 == 0 and g("hs125/snd/horn") == 1, "MACH/ASI TEST held: horn sounds (silent before: %d)" % (1 - horn0))
    x.command("hs125/test/mach_asi", 2); run(0.3)
    s("sim/cockpit2/pressurization/indicators/cabin_altitude_ft", 9800.0); run(0.5)
    check(g("hs125/lt/cabin_alt") == 1 and g("hs125/snd/horn") == 1, "cabin 9,800 ft: CABIN ALT light and horn")
    x.command("hs125/cab/horn_isolate", 0); x.command("hs125/cab/horn_isolate", 2); run(0.5)
    check(g("hs125/lt/cabin_alt") == 1 and g("hs125/snd/horn") == 0, "HORN ISOLATE: horn silenced, light stays on")
    s("sim/cockpit2/pressurization/indicators/cabin_altitude_ft", 2000.0); run(0.5)
    s("hs125/sw/pressn_oride", 1); run(0.5)
    check(g("sim/cockpit2/pressurization/actuators/cabin_altitude_ft") < -1000, "PRESSN O'RIDE down: discharge valve shut")
    s("hs125/sw/pressn_oride", 0)
    s("hs125/sw/inv1", 1); s("hs125/sw/inv2", 1); run(0.5)
    check(g("hs125/lt/inv1") == 0 and g("hs125/lt/ess") == 0 and g("hs125/lt/inv2") == 0, "both inverters on: INV and ESS lights out")
    s("sim/operation/failures/rel_invert0", 6); run(0.5)
    check(g("hs125/lt/inv1") == 1 and g("hs125/lt/ess") == 1, "No 1 inverter failed: INV 1 and ESS on")
    s("hs125/sw/inv1", 0); run(0.5)
    check(g("hs125/lt/inv1") == 1 and g("hs125/lt/ess") == 0, "INV 1 OFF: No 2 takes the essential busbars, ESS out")
    s("sim/operation/failures/rel_invert0", 0); s("hs125/sw/inv1", 1); run(0.5)

    print("fuel temperature and filter de-icing")
    volts[0] = 28
    s("sim/flightmodel/failures/onground_any", 0)
    s("sim/cockpit2/temperature/outside_air_temp_degc", -45.0)
    s("sim/flightmodel/misc/machno", 0.6)
    ffk = a("sim/cockpit2/engine/indicators/fuel_flow_kg_sec")
    ffk[0] = ffk[1] = 0.17
    s("hs125/sw/fuel_deice", 1)                               # OFF
    meth0 = g("hs125/ind/methanol_gal")
    x.command("hs125/test/filter_ice1", 0); run(0.5)
    check(g("hs125/lt/filter_ice1") == 1 and g("hs125/lt/filter_ice2") == 0, "FILTER ICE 1 pressed: lit")
    x.command("hs125/test/filter_ice1", 2); run(0.5)
    check(g("hs125/lt/filter_ice1") == 0, "released: out")
    run(3600)
    ft = g("hs125/ind/fuel_temp")
    check(-35 < ft < -15, "an hour at -45 C, M 0.6: fuel %.0f C" % ft)
    ice = a("hs125/ind/filter_ice")
    check(g("hs125/lt/filter_ice1") == 1 and g("hs125/lt/filter_ice2") == 1 and ice[0] > 0.6,
          "switch OFF: both filters iced, FILTER ICE lit (%.2f)" % ice[0])
    x.command("hs125/fuel/deice_up", 0); x.command("hs125/fuel/deice_up", 2)
    check(g("hs125/sw/fuel_deice") == 2, "switch to AUTO")
    run(300)
    check(g("hs125/lt/filter_ice1") == 0 and g("hs125/lt/filter_ice2") == 0, "AUTO: methanol clears them, lights out")
    hours = 0.0
    while g("hs125/ind/methanol_gal") > 0 and hours < 6:
        run(600)
        hours += 600 / 3600
    check(2.5 <= hours <= 4.5, "AUTO in steady icing (fuel -22 to -31 C): methanol lasts %.1f h (PN: 3-4 h)" % hours)
    volts[0] = 0
    run(5)
    check(g("hs125/ind/fuel_temp") < -60 and g("hs125/lt/filter_ice1") == 0, "no DC: gauge at its stop, lights out")
    volts[0] = 28

    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
