#!/usr/bin/env python3
"""Check the navigation radio script (src/lua/Dominie_radio) against stubbed datarefs.

    <venv>/bin/python tools/test_radio.py

Power switching, the RMS pointers and facility switches, the marker switch and lights, and
the IFF controller's effect on X-Plane's transponder.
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
    x.g.NDB_FILES = x.lua.table("/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12/Resources/default data/earth_nav.dat")
    for d in ("Dominie_autopilot", "Dominie_instruments", "Dominie_radio"):
        x.load(os.path.join(LUA, d, d + ".lua"))
    volts = x.arr("sim/cockpit2/electrical/bus_volts")
    volts[0] = 0
    x.set("sim/cockpit2/radios/actuators/transponder_code", 1200)
    x.call("flight_start")
    g, s = x.get, x.set
    R = "sim/cockpit2/radios/"

    def run(sec):
        for _ in range(int(sec / 0.05)):
            x.step(0.05)

    print("cold and dark")
    run(1)
    check(g(R + "actuators/nav1_power") == 0 and g(R + "actuators/transponder_mode") == 0, "everything off")
    check(x.arr("hs125/iff/code")[1] == 2, "coder picked up code 1200")

    print("power")
    volts[0] = 28
    for k in ("inv1", "inv2"):
        s("hs125/sw/" + k, 1)
    run(1)
    check(g(R + "actuators/nav1_power") == 0, "VOR/ILS stays off until its VOL-OFF switch is on")
    s("hs125/rad/ic", 1)                                     # radio switch panel I/C master
    s("hs125/rad/nav_pwr", 1); s("hs125/rad/adf1_pwr", 1); s("hs125/rad/adf2_pwr", 1)
    run(1)
    check(g(R + "actuators/nav1_power") == 1, "VOR/ILS on")
    check(g(R + "actuators/adf1_power") == 2 and g(R + "actuators/adf2_power") == 2, "both ADFs on")

    print("RMS")
    s(R + "indicators/nav1_relative_bearing_deg", 30)
    s(R + "indicators/nav1_display_vertical", 1)
    s(R + "indicators/adf1_relative_bearing_deg", 200)
    s(R + "indicators/adf2_relative_bearing_deg", 300)
    s("hs125/rad/rms_double", 1)
    run(5)
    check(abs(g("hs125/rad/rmi_single") - 90) < 1, "no 26 VOLT ADF/VOR: single pointer parked at 90")
    s("hs125/ap/ac26", 1)
    run(5)
    check(abs(g("hs125/rad/rmi_single") - 30) < 1, "single pointer on VOR: %.0f" % g("hs125/rad/rmi_single"))
    check(abs(g("hs125/rad/rmi_double") - 300) < 1, "double pointer on ADF 2: %.0f" % g("hs125/rad/rmi_double"))
    s("hs125/rad/rms_single", 1)
    run(5)
    check(abs(g("hs125/rad/rmi_single") - 200) < 1, "facility switch to ADF 1: %.0f" % g("hs125/rad/rmi_single"))

    print("marker")
    x.once("hs125/rad/marker_up")
    run(0.2)
    check(g("hs125/rad/marker") == 2 and g(R + "actuators/marker_sens") == 0, "HI: high sensitivity")
    x.once("hs125/rad/marker_down"); x.once("hs125/rad/marker_down")
    run(0.2)
    check(g("hs125/rad/marker") == 0 and g(R + "actuators/marker_sens") == 1, "LO: low sensitivity")
    s(R + "indicators/outer_marker_lit", 1)
    run(0.2)
    lt = x.arr("hs125/lt/marker")
    check(lt[2] == 1 and lt[0] == 0 and lt[1] == 0, "OUTER light with the outer marker")
    x.command("hs125/rad/marker_test", 0)
    run(0.2)
    check(all(lt[i] == 1 for i in range(3)), "press to test: all three")
    x.command("hs125/rad/marker_test", 2)
    s("hs125/rad/marker", 1)
    run(0.2)
    check(lt[2] == 0, "OFF: no light")

    print("station box")
    A = R + "actuators/"
    check(g(A + "audio_selection_com1") == 1 and x.arr("hs125/audio/sel")[5] == 1 and x.arr("hs125/audio/sel")[3] == 0,
          "start: VHF and VOR selected, ADF 1 not")
    check(abs(g(A + "audio_volume_nav1") - 0.7) < 1e-6 and g(A + "audio_com_selection_man") == 6, "volume 0.7; transmitting on VHF (COM 1)")
    x.once("hs125/audio/adf1"); x.once("hs125/audio/vor")
    run(0.2)
    check(x.arr("hs125/audio/sel")[3] == 1 and x.arr("hs125/audio/sel")[5] == 0, "ADF 1 in, VOR out")
    x.arr("hs125/audio/vol")[3] = 0.3
    run(0.2)
    check(abs(g(A + "audio_volume_adf1") - 0.3) < 1e-6, "ADF 1 volume ring: 0.3")
    s("hs125/rad/marker", 2)
    s(R + "indicators/outer_marker_lit", 1)
    run(0.2)
    sm = x.arr("hs125/snd/marker_aud")
    check(sm[2] == 1 and g(A + "audio_marker_enabled") == 1, "outer marker heard with MKR selected")
    x.once("hs125/audio/mkr")
    run(0.2)
    check(sm[2] == 0 and lt[2] == 1, "MKR out: no tone, light still on")
    x.once("hs125/audio/mkr")
    x.once("hs125/audio/tx_left")
    run(0.2)
    check(g("hs125/audio/tx") == 1 and g(A + "audio_com_selection_man") == 0, "TRANSMITTERS UHF: nothing on COM 1")
    x.once("hs125/audio/tx_right")
    s("hs125/sw/panel_lights", 1)
    run(0.2)
    check(x.arr("hs125/audio/lit")[1] == 1 and x.arr("hs125/audio/lit")[0] == 0, "selected switches lit with the panel lights")
    volts[0] = 0
    run(0.2)
    check(g(A + "audio_selection_com1") == 0, "no busbar: nothing heard")
    volts[0] = 28
    s(R + "indicators/outer_marker_lit", 0)

    print("Morse idents")
    # NAV 1 ident as X-Plane gives it (a byte array here), the CAM NDB on ADF 1 at Cambridge
    nid = x.arr(R + "indicators/nav1_nav_id")
    for i, c in enumerate(b"ICMG"):
        nid[i] = c
    s("sim/flightmodel/position/latitude", 52.205); s("sim/flightmodel/position/longitude", 0.175)
    s(A + "adf1_frequency_hz", 332); s(A + "adf2_frequency_hz", 999)
    sel = x.arr("hs125/audio/sel")
    sel[5] = 1; sel[3] = 1; sel[6] = 1
    on, lvl = x.arr("hs125/snd/ident_on"), x.arr("hs125/snd/ident_lvl")
    keys = [0]
    for _ in range(int(9.5 / 0.05)):
        x.step(0.05); keys.append(1 if lvl[0] > 0 else 0)
    marks = sum(1 for i in range(1, len(keys)) if keys[i] == 1 and keys[i - 1] == 0)
    check(on[0] == 1 and marks == 11, "ICMG keyed on NAV 1: %d tone elements in one ident (I.. C-.-. M-- G--. = 11)" % marks)
    check(on[1] == 1 and x.arr("hs125/rad/ndb_id")[0] == 1, "ADF 1 on 332 at Cambridge: CAM NDB found and keyed")
    check(on[2] == 0, "ADF 2 on an empty frequency: no ident")
    s(A + "adf2_frequency_hz", 345)
    peak = 0
    for _ in range(int(14 / 0.05)):
        x.step(0.05); peak = max(peak, lvl[2])
    check(on[2] == 1 and 0.2 < peak < 0.6, "ADF 2 on 345: LUT (listed 15 nm) heard 24 nm away, fainter: level %.2f" % peak)
    sel[5] = 0
    run(0.2)
    check(on[0] == 0 and lvl[0] == 0, "VOR deselected on the station box: no ident")
    sel[5] = 1

    print("IFF")
    xm = R + "actuators/transponder_mode"
    s("hs125/iff/master", 1); s("hs125/iff/left", 1)
    run(0.2)
    check(g(xm) == 1, "STD BY: transponder standby")
    x.once("hs125/iff/left_cw")
    s("hs125/iff/mode3", 0)
    run(0.2)
    check(g(xm) == 1, "NORM with MODE 3 out: no Mode A reply")
    s("hs125/iff/mode3", 1)
    for _ in range(3):
        x.once("hs125/iff/code2_up")       # 1200 -> 1500
    run(0.2)
    check(g(xm) == 2 and g(R + "actuators/transponder_code") == 1500, "NORM, MODE 3: Mode A 1500 (%d)" %
          g(R + "actuators/transponder_code"))
    x.once("hs125/iff/right_cw"); x.once("hs125/iff/right_cw")
    run(0.2)
    check(g(R + "actuators/transponder_code") == 7700, "EMERG: 7700")
    x.once("hs125/iff/right_ccw"); x.once("hs125/iff/right_ccw")
    run(0.2)
    check(g(R + "actuators/transponder_code") == 1500, "back from EMERG: code restored")
    for _ in range(3):
        x.once("hs125/iff/code4_down")     # 1500 -> 1505 (octal wheel wraps 0 -> 7 -> 6 -> 5)
    run(0.2)
    check(g(R + "actuators/transponder_code") == 1505, "coder wheels are octal: %d" % g(R + "actuators/transponder_code"))
    s("hs125/sw/inv2", 0)
    run(0.2)
    check(g(xm) == 0, "No 2 inverter off: IFF dead")

    print("radio switch panel and vertical gyro")
    s("hs125/rad/ic", 0); run(0.5)
    check(g(R + "actuators/audio_selection_com1") == 0, "I/C master OFF: nothing heard")
    s("hs125/rad/ic", 1); run(0.5)
    s("hs125/ap/ac26", 1); s("hs125/sw/inv1", 1)
    run(5)
    x.command("hs125/rad/vg_erect", 0); run(1)
    check(g("hs125/lt/vert_gyro") == 1, "VERT GYRO held while erecting: steady")
    run(40)
    lit = []
    for _ in range(40):
        run(0.05); lit.append(g("hs125/lt/vert_gyro"))
    x.command("hs125/rad/vg_erect", 2); run(0.1)
    check(0 < sum(lit) < len(lit), "VERT GYRO held when erect: the light flashes (%d of %d samples lit)" % (sum(lit), len(lit)))
    check(g("hs125/lt/vert_gyro") == 0, "released: out")

    print("UHF through COM 2")
    volts[0] = 28
    s("hs125/sw/inv2", 1)
    a = x.arr
    sel = a("hs125/audio/sel")
    s("hs125/uhf/mode", 0); run(1)
    check(g(R + "actuators/com2_power") == 0, "function OFF: COM 2 off")
    x.command("hs125/uhf/mode_cw"); run(10)
    check(g("hs125/uhf/mode") == 1 and g(R + "actuators/com2_power") == 0, "T/R, 10 s: still warming up")
    run(25)
    s("hs125/uhf/chan", 1); run(0.5)
    check(g(R + "actuators/com2_power") == 1 and g(R + "actuators/com2_frequency_hz_833") == 125905,
          "T/R after 35 s, CHAN 1: COM 2 on 125.905")
    x.command("hs125/uhf/chan_ccw"); run(0.5)
    check(g("hs125/uhf/chan") == 20 and g(R + "actuators/com2_power") == 0, "CHAN back past 1 wraps to M: COM 2 silent")
    x.command("hs125/uhf/chan_ccw"); run(0.5)
    check(g("hs125/uhf/chan") == 19 and g(R + "actuators/com2_frequency_hz_833") == 121500, "G: 121.5")
    s("hs125/uhf/chan", 2); run(0.5)
    check(g(R + "actuators/com2_frequency_hz_833") == 120965, "CHAN 2: 120.965")
    s(R + "actuators/com2_frequency_hz_833", 118300); run(0.5)
    s("hs125/uhf/chan", 1); run(0.5); s("hs125/uhf/chan", 2); run(0.5)
    check(g(R + "actuators/com2_frequency_hz_833") == 118300, "COM 2 retuned in X-Plane on CHAN 2: the preset keeps 118.3")
    sel[0] = 1; s("hs125/audio/tx", 2); run(0.5)
    check(g(R + "actuators/audio_selection_com2") == 1, "UHF push-switch in: COM 2 heard")
    sel[0] = 0; s("hs125/audio/tx", 1); run(0.5)
    check(g(R + "actuators/audio_selection_com2") == 1 and g(R + "actuators/audio_com_selection_man") == 7,
          "TRANSMITTERS UHF: COM 2 heard and transmitting")
    for _ in range(3):
        x.command("hs125/uhf/man2_cw")
    run(0.2)
    d3 = a("hs125/radio/digits3")
    check([d3[k] for k in range(4)] == [2, 7, 3, 0], "MANUAL tens knob 3 clicks: window 273.0")

    print("FAIL: %d checks" % len(FAILS) if FAILS else "ok")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
