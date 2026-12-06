#!/usr/bin/env python3
"""Generate the numbered panel diagrams for docs/pilots-manual.md from the cockpit tables.

    python3 tools/manual_figs.py            # writes docs/img/panel-*.png and prints the keys
"""
import os
import sys
import tempfile

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import cockpit as C  # noqa: E402

NAMES = C.TIPS


def describe(item_id, label=""):
    if item_id in NAMES:
        return NAMES[item_id]
    return " ".join(label.split())


def items_for(frame):
    out = []
    for d in C.DIALS:
        if d["fr"] is frame:
            out.append((d["id"], d["a"], d["b"], d["r"], describe(d["id"])))
    if frame is C.MAIN:
        for hid, a, b, r, _w in C.HORIZONS:
            out.append((hid, a, b, r, describe(hid)))
        for cid, a, b, r, _d in C.COMPASSES:
            out.append((cid, a, b, r, describe(cid)))
    for lid, fr, a, b, colour, _d, label in C.LAMPS:
        if fr is frame:
            name = describe(lid, label) or {"lt_gear_red": "Undercarriage unlocked (red)",
                                            "lt_gear_grn": "Undercarriage locked down (green)"}.get(lid[:-1]) \
                or C.TIPS.get(lid) or {"lt_fire": "ENG %s FIRE warning light" % lid[-1],
                                       "lt_ext": "Extinguisher %s FIRED indicator" % lid[-1]}.get(lid[:-1], lid)
            if lid.startswith("lt_cags"):
                name = "CAGS attention light (click to cancel)"
            out.append((lid, a, b, 0.03, "%s light (%s)" % (name, colour) if "light" not in name and "(" not in name else name))
    for sid, fr, a, b, _d, label, pos in C.SWITCHES:
        if fr is frame:
            out.append((sid, a, b, 0.03, NAMES[sid] if sid in NAMES else "%s switch (%s / %s)" % (label, pos[0], pos[1])))
    for tup in (C.START_SEL, C.START_BTN):
        if tup[1] is frame:
            out.append((tup[0], tup[2], tup[3], 0.03, describe(tup[0])))
    if frame is C.PED:
        for lid, a, ph0, ph1, _d, _v0, _v1, label, _k, _m in C.LEVERS:
            out.append((lid, a, C.lever_b(lid, (ph0 + ph1) / 2), 0.05, label.title() + " lever"))
        out.append(("flap_ind", C.FLAP_IND[0], C.top_b(C.FLAP_IND[1]), 0.03, "Flaps indicator (UP / 15 / 25 / 50)"))
        for lid, a, b, _d, label in C.COCKS:
            if b is None:
                out.append((lid, a, C.ped_b(sum(C.HP_DEG) / 2), 0.03, label.title().replace("Hp", "HP") + " lever"))
    if frame is C.PLP:
        for lid, a, b, _d, label in C.COCKS:
            if b is not None:
                out.append((lid, a, b, 0.03, label.title().replace("Hp", "HP").replace("Lp", "LP") + " lever"))
    for mi in C.AP_MIS:
        mid, a, b, _d, label, _st = mi[:6]
        if (mi[6] if len(mi) > 6 else C.MAIN) is frame and label is not None:
            out.append((mid, a, b, 0.04, " ".join(label.replace("-\n", "-").split()).replace("- ", "-")
                        + " magnetic indicator"))
    if frame is C.MAIN:
        out.append(("ap_alter", C.HDGSEL_ALTER[0], C.HDGSEL_ALTER[1], 0.02, "ALTER HEADING button (hold 2 s)"))
        out.append(("ap_set_hdg", C.HDGSEL_KNOB[0], C.HDGSEL_KNOB[1], 0.02, "SET HEADING knob"))
        out.append(("rms_crs", C.COURSE_WIN[0] + C.DIGIT_PITCH, C.COURSE_WIN[1], 0.03, "RMS course window (VOR radial)"))
        out.append(("rms_crs_knob", C.COURSE_KNOB[0], C.COURSE_KNOB[1], 0.02, "RMS course knob"))
    if frame is C.SIDEI:
        for rid, a, b, _d, _u, _n, names in C.IFF_ROTARIES:
            out.append((rid, a, b, 0.03, "IFF controller %s switch (%s)" % ("left" if rid == "iff_left" else "right",
                                                                            " / ".join(names))))
        for sid, a, b, _d, name, (off, on) in C.IFF_SWITCHES:
            out.append((sid, a, b, 0.03, "%s switch (%s / %s)" % (name, off, on)))
        out.append(("sw_iff_ip", C.IFF_IP[0], C.IFF_IP[1], 0.03, "I/P switch (spring-loaded)"))
        out.append(("iff_code", C.IFF_CODE[0] + 1.5 * C.IFF_CODE_PITCH, C.IFF_CODE[1], 0.04,
                    "Coder: Mode 3 code wheels (click above or below a digit)"))
    for wid, fr, a, b, r, _d, _v, tip in C.TRIM_WHEELS:
        if fr is frame:
            out.append((wid, a, b, r * 0.5, tip.split(":")[0] + " handwheel" if "handwheel" not in tip.split(":")[0] else tip.split(":")[0]))
    if frame is C.FIREP:
        for sid, a, _d, _u, _n in C.FIRE_SHOTS:
            out.append((sid, a, 0.0, 0.03, "Engine %s extinguisher selector (SHOT 1 / OFF / SHOT 2)" % sid[-1]))
    if frame is C.ROOF:
        for tid, a, b, _c, _h, label in C.ROOF_TESTS:
            out.append((tid, a, b, 0.03, "%s TEST switch (hold)" % label))
    if frame is C.MAIN:
        out.append(("fuel_gone", C.FUEL_GONE[0] + C.DIGIT_PITCH, C.FUEL_GONE[1], 0.03, "FUEL GONE LB counter"))
        out.append(("fuel_gone_reset", C.FUEL_GONE_RESET[0], C.FUEL_GONE_RESET[1], 0.02, "FUEL GONE reset button"))

    if frame is C.MAIN:
        out.append(("zr_sel", C.ZR_SEL[0], C.ZR_SEL[1], 0.025, "Zero reader selector (FLT INST / INBOUND / GLIDE PATH)"))
        out.append(("zr_pitch", C.ZR_PITCH[0], C.ZR_PITCH[1], 0.02, "Zero reader PITCH control"))
    if frame is C.PED:
        out.append(("abrk_dump", C.DUMP_ZONE[0], C.DUMP_ZONE[1], 0.03, "Airbrake DUMP (lift the lever past OPEN)"))
    if frame is C.PED:
        a_, b_, _l, _w = C.AIL_STRIP
        out.append(("ail_strip", a_, b_, 0.03, "AILERON TRIM indicator (strip: L - R)"))
    if frame is C.PED:
        out.append(("rud_strip", C.RUD_STRIP[0], C.RUD_STRIP[1], 0.03, "RUDDER TRIM indicator (strip: L - R)"))
    if frame is C.SIDEF:
        out.append(("deice_prime", C.SIDEF_PRIME[0], C.SIDEF_PRIME[1], 0.03,
                    "AIRFRAME DE-ICE time switch (0-8 min: runs the pump to prime it)"))
    if frame is C.MAIN:
        out.append(("fast_erect", C.FAST_ERECT_AB[0], C.FAST_ERECT_AB[1], 0.015, "Horizon FAST ERECT knob"))
        out.append(("et_knob", C.ET_KNOB_AB[0], C.ET_KNOB_AB[1], 0.015, "Elapsed-time knob"))
        out.append(("accel_set", C.ACCEL_SET_AB[0], C.ACCEL_SET_AB[1], 0.015, "Accelerometer PUSH TO SET"))
    if frame is C.RLEFT:
        for rid, label, b_, *_r in C.RADIOS:
            out.append((rid, C.RADIO_TUNE_A, b_, 0.03, "%s controller: tuning knob (outer coarse, inner fine)" % label))
        for sid, a_, _d, label, states in C.RADIO_SW:
            out.append((sid, a_, C.RSP_B, 0.025, "%s switch (%s)" % (label, " / ".join(states[::-1]))))
        out.append(("vert_gyro", C.VERT_GYRO[0], C.VERT_GYRO[1], 0.03,
                    "VERT GYRO light / PUSH FAST ERECTION: steady while erecting, flashing when erect"))
    if frame is C.MAIN:
        out.append(("horn_isolate", C.HORN_ISO_AB[0], C.HORN_ISO_AB[1], 0.02, "HORN ISOLATE: silences the cabin altitude horn"))
    if frame is C.FIREP:
        out.append(("fire_lamp", C.FIRE_LAMP_AB[0], C.FIRE_LAMP_AB[1], 0.02, "FIRE panel lamp"))
    if frame is C.RRIGHT:
        for a_, b_, _c, label in C.SYNC_BTN:
            out.append(("sync_" + label, a_, b_, 0.015, "Compass synchronisation %s pushbutton" % label))
    if frame is C.STN:
        for (label, a_, b_), cmd in zip(C.STN_FAC, C.STN_CMDS):
            out.append(("stn_" + cmd, a_, b_, 0.03, "%s facility push-switch, with its volume ring" % label))
        out.append(("stn_tx", C.STN_TX[0], C.STN_TX[1], 0.03, "TRANSMITTERS selector (OFF / UHF / VHF / HF)"))
    if frame is C.PORTO2:
        out.append(("port_sel", C.PORT_SEL[0], C.PORT_SEL[1], 0.025, "Supply selector (NORMAL / 30,000 / 42,000 / EMER)"))
    if frame is C.TEMP_FR:
        out.append(("temp_incdec", C.TEMP_INCDEC[0], C.TEMP_INCDEC[1], 0.025, "CABIN TEMP INCREASE / DECREASE (spring-loaded)"))
    if frame is C.ROOF2:
        pass
    if frame is C.AMPS_FR:
        out.append(("amps_35", C.AMPS_35[0], C.AMPS_35[1], 0.02, "0-35 AMPS button"))
    if frame is C.PORT:
        pass                        # (the battery selector is on the moulding left of the 1st pilot's panel)
    if frame is C.PLP:
        out.append(("xfeed", C.XFEED[0], C.XFEED[1], 0.03, "X-FEED/TRANSFER lever (OFF / X-FEED / TRANSFER)"))
    if frame is C.ROOF:
        out.append(("ws_power", C.WS_POWER[0], C.WS_POWER[1], 0.03, "W/SCREEN HEAT POWER SUPPLY ON / - / OFF (spring-loaded)"))
    if frame is C.PORT:
        out.append(("methanol", C.METHANOL[0], C.METHANOL[1], 0.025, "Windscreen methanol de-icing handpump"))
    if frame is C.ROOF:
        out.append(("cab_climb", C.CAB_CLIMB[0], C.CAB_CLIMB[1], 0.03, "CABIN ALT CLIMB / DESCEND switch (spring-loaded)"))
    if frame is C.MAIN:
        out.append(("temp_sel", C.TEMP_SEL[0], C.TEMP_SEL[1], 0.025, "AIR CONDITIONING selector: cabin temperature, 16 to 27 C"))
        out.append(("fuel_deice", C.FUEL_DEICE_SW[0], C.FUEL_DEICE_SW[1], 0.025,
                    "FUEL DE-ICE switch (AUTO / OFF / MANUAL)"))
    if frame is C.FIREP:
        out.append(("cags_cancel", -0.86, 0.0, 0.02, "CAGS CANCEL"))
    if frame is C.DIMF:
        for a_, label, _d, tip in C.DIMMERS:
            out.append(("dim_" + label, a_, 0.0, 0.03, tip))
    if frame is C.WIPER_FR:
        for a_, b_, _i, side in C.WIPER_SW:
            out.append(("wiper_" + side, a_, b_, 0.025, "WIPERS %s FAST / OFF / SLOW" % side))
            out.append(("park_" + side, a_ + C.WIPER_PARK_DA, b_, 0.025, "WIPERS %s PARK (spring-loaded)" % side))
        out.append(("ice_ind", C.ICE_IND[0], C.ICE_IND[1], 0.025, "ICE IND LIGHT / off / HEAT (HEAT spring-loaded)"))
    if frame is C.MAIN:
        out.append(("cab_knob", C.CAB_KNOB[0], C.CAB_KNOB[1], 0.02, "CABIN PRES CONTROLLER knob"))
    if frame is C.RRIGHT:
        out.append(("decca", C.DECCA[0], C.DECCA[1], 0.03, "Decca flight log controller (not worked)"))
        for k, (a_, b_) in enumerate(C.UHF_MANUAL):
            out.append(("uhf_man%d" % k, a_, b_, 0.02, "UHF MANUAL frequency knob, %s (window above)"
                        % ("hundreds", "tens", "units", "tenths")[k]))
        out.append(("uhf_chan", C.UHF_CHAN[0], C.UHF_CHAN[1], 0.03, "UHF CHAN selector: 1-18 presets, G, M"))
        out.append(("uhf_mode", C.UHF_MODE[0], C.UHF_MODE[1], 0.025, "UHF function switch: OFF / T/R / T/R+G / ADF"))
        out.append(("uhf_vol", C.UHF_VOL[0], C.UHF_VOL[1], 0.02, "UHF VOL"))
        out.append(("ap_fcs", C.AP_FCS[0], C.AP_FCS[1], 0.03, "Flight control selector (TRUE / MAG / MAG VOR / MAG ILS)"))
        for k, (a_, b_) in enumerate(C.HF_FREQ):
            out.append(("hf_f%d" % k, a_, b_, 0.015, "HF frequency knob %d (not worked)" % (k + 1)))
        out.append(("hf_func", C.HF_FUNC[0], C.HF_FUNC[1], 0.02, "HF function switch (not worked)"))
        out.append(("hf_sens", C.HF_SENS[0], C.HF_SENS[1], 0.02, "HF RF SENS (not worked)"))
    if frame is C.CONSOLE:
        for pid, a, b, _d, label, _t in C.AP_PULLS:
            out.append((pid, a, b, 0.025, label + " (pull on, push off)"))
        for tid, a, b, _d, label, _t in C.AP_TOGGLES:
            out.append((tid, a, b, 0.025, "%s channel switch (IN / OUT)" % label))
        out.append(("ap_engage", C.AP_ENGAGE[0], C.AP_ENGAGE[1], 0.03, "ENGAGE pushbutton"))
        out.append(("ap_pitch", C.AP_PITCH[0], C.AP_PITCH[1], 0.03, "PITCH control (DOWN forward, UP aft; two rates)"))
        out.append(("ap_bank", C.AP_BANK[0], C.AP_BANK[1], 0.03, "BANK control (centre detent)"))
    return out


def figure(art, frame, a0, a1, name, title, out_dir):
    x0, y0 = frame.px(a0, frame.b1)
    x1, y1 = frame.px(a1, frame.b0)
    crop = art.crop((int(x0), int(y0), int(x1), int(y1)))
    scale = min(1.0, 1500.0 / crop.width)
    crop = crop.resize((int(crop.width * scale), int(crop.height * scale)), Image.LANCZOS)
    d = ImageDraw.Draw(crop)
    font = ImageFont.truetype(C.FONT, 20)
    items = [it for it in items_for(frame) if a0 <= it[1] <= a1]
    items.sort(key=lambda it: (-round(it[2] / 0.2), it[1]))
    lines = []
    for n, (iid, a, b, r, text) in enumerate(items, 1):
        px, py = frame.px(a - r * 0.75, b + r * 0.75)
        cx, cy = (px - x0) * scale, (py - y0) * scale
        d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=(255, 214, 10), outline=(0, 0, 0))
        d.text((cx, cy), str(n), font=font, fill=(0, 0, 0), anchor="mm")
        lines.append("%d. %s" % (n, text))
    path = os.path.join(out_dir, "panel-%s.png" % name)
    crop.save(path)
    print("\n### %s  (img/panel-%s.png)\n" % (title, name))
    print("\n".join(lines))


def main():
    out_dir = os.path.join(ROOT, "docs", "img")
    os.makedirs(out_dir, exist_ok=True)
    tmp = tempfile.mkdtemp()
    C.paint(tmp, "c.png", "c_lit.png")
    art = Image.open(os.path.join(tmp, "c.png"))
    bg = Image.new("RGBA", art.size, (8, 8, 9, 255))
    art = Image.alpha_composite(bg, art).convert("RGB")
    figure(art, C.MAIN, -2.6, -0.62, "pilot", "1st pilot's instrument panel", out_dir)
    figure(art, C.MAIN, -0.62, 0.62, "centre", "Centre instrument panel", out_dir)
    figure(art, C.MAIN, 0.62, 2.6, "copilot", "Co-pilot's instrument panel", out_dir)
    figure(art, C.ROOF, C.ROOF.a0, C.ROOF.a1, "roof", "Roof panel", out_dir)
    figure(art, C.DIMF, C.DIM_A[0], C.DIM_A[1], "roofedge", "Dimmer switch panel", out_dir)
    figure(art, C.PED, C.PED.a0, C.PED.a1, "pedestal", "Control pedestal", out_dir)
    figure(art, C.CONSOLE, C.CONSOLE.a0, C.CONSOLE.a1, "console", "Radio console: auto-pilot control panel", out_dir)
    figure(art, C.RLEFT, C.RLEFT.a0, C.RLEFT.a1, "rleft", "Radio console, left column: radio controllers and radio switch panel", out_dir)
    figure(art, C.RRIGHT, C.RRIGHT.a0, C.RRIGHT.a1, "rright", "Radio console, right column: Decca, UHF, compass and HF controllers", out_dir)
    figure(art, C.SIDE, C.SIDE_PLATE_A[0], C.SIDE_PLATE_A[1], "side", "Co-pilot's side console", out_dir)
    figure(art, C.SIDEI, C.SIDEI.a0, C.SIDEI.a1, "sidei", "Co-pilot's console: IFF controller and coder", out_dir)
    figure(art, C.SIDEF, C.SIDEF.a0, C.SIDEF.a1, "sidef", "Co-pilot's console: front panel", out_dir)
    figure(art, C.PORTF, C.PORTF.a0, C.PORTF.a1, "portf", "1st pilot's console: front panel", out_dir)
    figure(art, C.PLP, C.PLP.a0, C.PLP.a1, "plp", "Pedestal: LP cocks' housing", out_dir)
    figure(art, C.FIREP, C.FIREP.a0, C.FIREP.a1, "fire", "FIRE panel", out_dir)
    figure(art, C.PORT, C.PORT.a0, C.PORT.a1, "port", "1st pilot's port console", out_dir)
    # (the aft roof panel is gone: its controls are where PN Pt V puts them)
    figure(art, C.STN, C.STN.a0, C.STN.a1, "stnbox", "1st pilot's station box", out_dir)
    figure(art, C.PORTO2, C.PORTO2.a0, C.PORTO2.a1, "porto2", "Portable oxygen set", out_dir)


if __name__ == "__main__":
    main()
