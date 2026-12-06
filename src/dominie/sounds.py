"""The Dominie's sounds: one table that drives both the FMOD Studio project (via the script
src/fmod/dominie_sounds.js, through tools/build_sound.py) and X-Plane's .snd file.

Each event: path (under event:/), audio tracks, the bus it plays on, whether it is 3D, the game
parameter its pitch and volume follow, and the .snd attachments that start and stop it.
Curves are lists of (parameter value, semitones) for pitch and (parameter value, dB) for volume.
Audio is synthesised by tools/make_sounds.py.  Levels and curves are first estimates, to be
balanced by ear in X-Plane.
"""
import math

N1 = ("sim.flightmodel2.engines.N1_percent[#]", 0, 110)
IAS = ("sim.flightmodel.position.indicated_airspeed", 0, 400)
RAIN = ("sim.weather.precipitation_on_aircraft_ratio", 0, 1)
ROLL = ("hs125.snd.roll_kt", 0, 180)
MKR_VOL = ("hs125.snd.mkr_vol", 0, 1)
IDENT = ("hs125.snd.ident_lvl[#]", 0, 1)      # keyed level from the radio script, per receiver

INTERIOR = "bus:/Master/Interior"
EXTERIOR = "bus:/Master/Exterior Processed/Aircraft"
RADIOS = "bus:/Master/Radios"

CAB_GAIN = -3.0    # dB on the cabin engine sounds: both engines at full power about -18 dB rms in X-Plane,
                   # peaks clear of full scale; idle still above the starter
EXT_GAIN = -12.0   # dB on the outside whine loops (track faders): -28 dB rms at 20 m, idle
ROAR_GAIN = 0.0    # dB on the jet roar: full power about 8 dB over idle, peaks clear of clipping
# outside, the engines are heard at full level out to MIN_DIST and fade beyond (FMOD's default of
# 1-20 m made a chase camera silent: in 2.02 the range is the event's, not the spatialiser's)
MIN_DIST, MAX_DIST = 15.0, 2000.0
ROLLOFF = 3        # FMOD spatialiser: 0 linear squared, 1 linear, 2 inverse, 3 inverse tapered
REF_LOW, REF_HIGH = 45.0, 85.0    # the engine loops are made at these N1s (tools/make_sounds.py)


def n1_pitch(ref):
    """Pitch in semitones that turns a loop made at ref % N1 into the current N1."""
    pts = []
    for n in (2, 5, 10, 20, 30, 40, 50, 60, 70, 80, 90, 100, 110):
        pts.append((n, max(-24.0, min(24.0, 12 * math.log2(n / ref)))))
    return pts


def track(audio, pitch=None, volume=None, gain=0.0, release=40):
    """release: ms the instrument takes to fade when X-Plane stops the event (if it allows a
    fade-out); a short one at least stops the loop ending with a click."""
    return {"audio": audio, "pitch": pitch or [], "volume": volume or [], "gain": gain, "release": release}


def tail(path, audio, dref, gain, bus=None):
    """A one-shot played as a looped sound stops: X-Plane starts it on the dataref falling."""
    return dict(path=path, bus=bus or INTERIOR, spatial=False, loop=False, param=None,
                tracks=[track(audio, gain=gain, release=0)],
                attach=[dict(part=("cockpit", 0), start=["DELTA=%s < -5" % dref])])


EVENTS = [
    # ---------------------------------------------------------------- engines
    # each engine: a loop made at idle and one at high power (tools/make_sounds.py), crossfaded and
    # bent in pitch with N1, plus jet roar that grows with power.  One event per engine, each with
    # its own loops, so the two engines do not beat like one sound played twice.
] + [ev for e in (0, 1) for ev in (
    dict(path="engines/exterior_%d" % (e + 1), bus=EXTERIOR, spatial=True, loop=True, param=N1, tracks=[
        track("eng_ext_low_%d" % (e + 1), pitch=n1_pitch(REF_LOW), gain=EXT_GAIN,
              volume=[(0, -80), (8, -36), (25, -8), (45, 0), (60, -3), (75, -18), (90, -40)]),
        track("eng_ext_high_%d" % (e + 1), pitch=n1_pitch(REF_HIGH), gain=EXT_GAIN,
              volume=[(0, -80), (40, -36), (55, -12), (70, -5), (85, -8), (110, -8)]),
        track("eng_roar_%d" % (e + 1), pitch=[(0, -12), (40, -5), (85, 0), (110, 2)], gain=ROAR_GAIN,
              volume=[(0, -80), (45, -30), (65, -12), (85, -2), (100, 0)])],
        attach=[dict(part=("engine", e), idx=e, ai=True,
                     start=["sim/flightmodel2/engines/N1_percent[%d] > 1" % e], auto_end=True)]),
    dict(path="engines/interior_%d" % (e + 1), bus=INTERIOR, spatial=False, loop=True, param=N1, tracks=[
        track("eng_cab_low_%d" % (e + 1), pitch=n1_pitch(REF_LOW), gain=CAB_GAIN,
              volume=[(0, -80), (10, -36), (25, -20), (45, -11), (60, -13), (75, -25), (90, -45)]),
        track("eng_cab_high_%d" % (e + 1), pitch=n1_pitch(REF_HIGH), gain=CAB_GAIN,
              volume=[(0, -80), (40, -47), (55, -25), (70, -12), (85, -9), (110, -8)])],
        attach=[dict(part=("cockpit", 0), idx=e,
                     start=["sim/flightmodel2/engines/N1_percent[%d] > 1" % e], auto_end=True)]))
] + [
    dict(path="engines/starter", bus=INTERIOR, spatial=False, loop=True, param=N1, tracks=[
        track("starter", pitch=n1_pitch(20.0), volume=[(0, -15), (25, -17), (45, -23)])],
        attach=[dict(part=("cockpit", 0), idx=e,
                     start=["sim/flightmodel2/engines/starter_making_torque[%d] == 1" % e], auto_end=True)
                for e in (0, 1)]),
] + [
    # starter cut-out: the contactor drops out and the starter's whine dies away
    dict(path="engines/starter_tail", bus=INTERIOR, spatial=False, loop=False, param=None,
         tracks=[track("starter_tail", gain=-6, release=0)],
         attach=[dict(part=("cockpit", 0), start=["DELTA=sim/flightmodel2/engines/starter_making_torque[%d] < -5" % e])
                 for e in (0, 1)]),
] + [
    # ---------------------------------------------------------------- airframe
    dict(path="environment/airflow", bus=INTERIOR, spatial=False, loop=True, param=IAS, tracks=[
        # the cabin in cruise is mostly air noise (Dominie cabin recording)
        track("airflow", pitch=[(0, -5), (250, 0), (400, 3)], gain=3,
              volume=[(0, -80), (30, -40), (80, -20), (150, -9), (250, -2), (350, 0), (400, 1)]),
        track("air_hiss", pitch=[(0, -4), (250, 0), (400, 3)],
              volume=[(0, -80), (60, -40), (150, -18), (250, -8), (350, -3), (400, -1)])],
        attach=[dict(part=("cockpit", 0), start=["sim/flightmodel/position/indicated_airspeed > 15"], auto_end=True)]),
    # rain drumming on the skin over the cockpit (the user; X-Plane leaves impact sounds to the
    # aircraft): a sparse patter in light rain, a dense drumming in a downpour
    dict(path="environment/rain", bus=INTERIOR, spatial=False, loop=True, param=RAIN, tracks=[
        track("rain_light", gain=10, volume=[(0, -80), (0.03, -30), (0.25, -12), (0.55, -14), (1, -26)]),
        track("rain_heavy", gain=2, volume=[(0, -80), (0.2, -42), (0.5, -16), (0.8, -6), (1, -2)])],
        attach=[dict(part=("cockpit", 0), start=["sim/weather/precipitation_on_aircraft_ratio > 0.01"], auto_end=True)]),
    dict(path="environment/gear_airflow", bus=INTERIOR, spatial=False, loop=True, param=IAS, tracks=[
        track("roar_low", pitch=[], volume=[(0, -80), (80, -24), (200, -12)])],
        attach=[dict(part=("cockpit", 0), start=["sim/flightmodel2/gear/deploy_ratio[0] > 0.1",
                                                  "sim/flightmodel/position/indicated_airspeed > 60"], auto_end=True)]),
    dict(path="environment/airbrake", bus=INTERIOR, spatial=False, loop=True, param=IAS, tracks=[
        track("roar_low", pitch=[(0, -6), (300, 2)], volume=[(0, -80), (80, -26), (250, -10)])],
        attach=[dict(part=("cockpit", 0), start=["sim/flightmodel2/controls/speedbrake_ratio > 0.05",
                                                  "sim/flightmodel/position/indicated_airspeed > 60"], auto_end=True)]),
    dict(path="environment/ground_roll", bus=INTERIOR, spatial=False, loop=True, param=ROLL, tracks=[
        track("ground_roll", pitch=[(0, -8), (140, 4)], volume=[(0, -80), (5, -26), (60, -12), (140, -6)])],
        attach=[dict(part=("cockpit", 0), start=["hs125/snd/roll_kt > 1"], auto_end=True)]),
    dict(path="environment/touchdown", bus=INTERIOR, spatial=False, loop=False, param=None,
         tracks=[track("touchdown")],
         attach=[dict(part=("cockpit", 0), start=["DELTA=sim/flightmodel/failures/onground_any > 5",
                                                  "sim/time/total_flight_time_sec > 5"])]),
    # ---------------------------------------------------------------- mechanical
    dict(path="mechanical/gear_motor", bus=INTERIOR, spatial=False, loop=True, param=None,
         tracks=[track("gear_motor", gain=-8, release=500)],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/gear_moving == 1"], auto_end=True)]),
    dict(path="mechanical/flap_motor", bus=INTERIOR, spatial=False, loop=True, param=None,
         tracks=[track("flap_motor", gain=-10, release=400)],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/flap_moving == 1"], auto_end=True)]),
    dict(path="mechanical/gear_thunk", bus=INTERIOR, spatial=False, loop=False, param=None,
         tracks=[track("gear_thunk", gain=-4)],
         attach=[dict(part=("cockpit", 0), start=[c, "sim/time/total_flight_time_sec > 5"])
                 for c in ("sim/flightmodel2/gear/deploy_ratio[0] > 0.999", "sim/flightmodel2/gear/deploy_ratio[0] < 0.001")]),
    # ---------------------------------------------------------------- warnings
    dict(path="warnings/fire_bell", bus=INTERIOR, spatial=False, loop=True, param=None, tracks=[track("fire_bell", gain=-4, release=60)],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/fire_bell == 1"], auto_end=True)]),
    dict(path="warnings/horn", bus=INTERIOR, spatial=False, loop=True, param=None, tracks=[track("horn", gain=-6, release=60)],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/horn == 1"], auto_end=True)]),
    dict(path="warnings/stick_shaker", bus=INTERIOR, spatial=False, loop=True, param=None, tracks=[track("shaker", gain=-2, release=200)],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/shaker == 1"], auto_end=True)]),
    # tails: the gong rings on, the horn runs down, the hydraulic flow dies away
    tail("warnings/bell_tail", "bell_tail", "hs125/snd/fire_bell", -4),
    tail("warnings/horn_tail", "horn_tail", "hs125/snd/horn", -6),
    tail("mechanical/gear_tail", "gear_tail", "hs125/snd/gear_moving", -8),
    tail("mechanical/flap_tail", "flap_tail", "hs125/snd/flap_moving", -10),
] + [
    # marker tones: with MKR selected on the station box (radio script), at its volume
    dict(path="radio/" + name, bus=RADIOS, spatial=False, loop=True, param=MKR_VOL,
         tracks=[track(name, volume=[(0, -80), (0.1, -32), (0.5, -18), (1, -10)])],
         attach=[dict(part=("cockpit", 0), start=["hs125/snd/marker_aud[%d] == 1" % idx], auto_end=True)])
    for name, idx in (("marker_outer", 2), ("marker_middle", 1), ("marker_inner", 0))
]

# Morse idents: the radio script keys each receiver's level (0 between elements); the station
# box's volume rides on it.  NAV 1 (VOR/ILS) on 1020 Hz, the two ADFs on 400 Hz
_IDENT_VOL = [(0, -80), (0.05, -40), (0.3, -22), (0.7, -14), (1, -10)]
EVENTS += [
    dict(path="radio/ident_nav", bus=RADIOS, spatial=False, loop=True, param=IDENT,
         tracks=[track("ident_1020", volume=_IDENT_VOL, release=15)],
         attach=[dict(part=("cockpit", 0), idx=0, start=["hs125/snd/ident_on[0] == 1"], auto_end=True)]),
    dict(path="radio/ident_adf", bus=RADIOS, spatial=False, loop=True, param=IDENT,
         tracks=[track("ident_400", volume=_IDENT_VOL, release=15)],
         attach=[dict(part=("cockpit", 0), idx=k, start=["hs125/snd/ident_on[%d] == 1" % k], auto_end=True)
                 for k in (1, 2)]),
]

# switch clicks: one event, started by any change of a cockpit switch
CLICK_DREFS = [
    "hs125/sw/" + n for n in (
        "battery", "gen1", "gen2", "inv1", "inv2", "relight1", "relight2", "hp_cock1", "hp_cock2", "lp_cock1",
        "lp_cock2", "lp_pump1", "lp_pump2", "panel_lights", "eng_start_sel", "start_held", "bat_sel", "xfeed",
        "cabin_auto", "dump_valve", "handbrake", "emerg_uc", "oxy_cockpit", "ws_side[0]", "ws_side[1]", "wing_tail", "ice_det",
        "rudder_bias", "dump", "comp", "horizon", "ts", "slaved", "temp_auto", "storm", "emerg_lights", "gen_batt",
        "ws_power", "crash_isolate", "demist", "emerg_air", "wiper[0]", "wiper[1]", "wiper_park[0]",
        "wiper_park[1]", "ice_rod", "port_o2_use", "port_o2_sel",
        # the external lights and the rest of the switches, levers and press-buttons
        "acoll[0]", "acoll[1]", "taxi[0]", "taxi[1]", "landing[0]", "landing[1]", "cabin_stby", "wing_light",
        "pitot_masts", "fire_shot[0]", "fire_shot[1]", "fire_test[0]", "fire_test[1]", "stall_test[0]",
        "stall_test[1]", "uc_override", "bell_isolate[0]", "bell_isolate[1]", "oxy_reg[0]", "oxy_reg[1]",
        "oxy_100[0]", "oxy_100[1]", "air_valve[0]", "air_valve[1]", "fan[0]", "fan[1]", "amps_35",
        "ws_power", "temp_incdec", "cabin_climb",
        # the controls added from the Pilot's Notes review
        "pressn_oride", "mach_test", "fuel_deice")
] + ["hs125/ap/" + n for n in ("master", "master4", "ac26", "power", "damper", "a", "e", "height", "beam", "glide")] + [
    "hs125/rad/" + n for n in ("nav_pwr", "adf1_pwr", "adf2_pwr", "rms_single", "rms_double", "marker", "ic",
                               "vg_held")] + [
    "hs125/cab/horn_iso_held", "hs125/ap/engage_held", "hs125/ap/alter_held"] + [
    "hs125/zr/on", "hs125/zr/alt", "hs125/iff/master", "hs125/iff/mode3", "hs125/audio/tx"] + [
    "hs125/audio/sel[%d]" % i for i in range(8)] + [
    "sim/cockpit2/controls/gear_handle_down", "sim/cockpit2/switches/navigation_lights_on",
    "sim/cockpit2/ice/ice_pitot_heat_on_pilot"]

EVENTS.append(dict(path="cockpit/click", bus=INTERIOR, spatial=False, loop=False, param=None, polyphonic=True,
                   tracks=[track("click", gain=-10)],
                   attach=[dict(part=("cockpit", 0), start=["ABS_DELTA=%s > 5" % d]) for d in CLICK_DREFS]))

# the cabin, for X-Plane's inside/outside blend (metres from the default CG: x right, y up, z aft)
SOUND_SPACE = (-0.94, -0.80, -5.6, 0.94, 1.15, 2.5)
# Inside/outside mix.  X-Plane leaves this to the aircraft: it publishes how far the camera is
# inside the sound space as sim/operation/sound/inside_ratio[0] (0 outside, 1 inside), and every
# event carries that as its own parameter, so its level (and, outside sounds, a muffling filter)
# follows the camera.
INSIDE = ("sim.operation.sound.inside_ratio[0]", 0, 1)
EXTERIOR_INSIDE_DB = -16.0      # outside sounds heard from inside: quieter ...
EXTERIOR_INSIDE_CUTOFF = 900.0  # ... and muffled through the skin (low-pass, Hz).  Both by the
                                # snapshot /in_cockpit on the Exterior Processed bus, so X-Plane's
                                # own rain, wind and thunder are muffled too (the user)
WEATHER_INSIDE_DB = -8.0        # X-Plane's weather heard from inside: lighter (the user: at the
WEATHER_INSIDE_CUTOFF = 2500.0  # engines' muffle rain was inaudible), so rain still patters
# cockpit sounds heard from outside, by event (default: inaudible)
INTERIOR_OUTSIDE_DB = -60.0
OUTSIDE_DB = {"engines/starter": -14.0, "engines/starter_tail": -14.0,     # on the engine itself
              "mechanical/gear_motor": -24.0, "mechanical/gear_tail": -24.0,
              "mechanical/flap_motor": -26.0, "mechanical/flap_tail": -26.0,
              "mechanical/gear_thunk": -12.0, "environment/touchdown": -10.0}


def spec():
    """The table as plain data for the FMOD script (JSON)."""
    evs = []
    for e in EVENTS:
        evs.append({"path": e["path"], "bus": e["bus"], "spatial": e["spatial"], "loop": e["loop"],
                    "param": list(e["param"]) if e["param"] else None,
                    "polyphonic": bool(e.get("polyphonic")),
                    "min_dist": MIN_DIST, "max_dist": MAX_DIST, "rolloff": ROLLOFF,
                    "outside_db": 0.0 if e["bus"] == EXTERIOR else OUTSIDE_DB.get(e["path"], INTERIOR_OUTSIDE_DB),
                    "inside_db": 0.0,              # (outside sounds: the cabin snapshot muffles them)
                    "inside_cutoff": None,
                    "tracks": e["tracks"]})
    return {"events": evs, "inside": list(INSIDE),
            "cabin": {"db": EXTERIOR_INSIDE_DB, "cutoff": EXTERIOR_INSIDE_CUTOFF,
                      "weather_db": WEATHER_INSIDE_DB, "weather_cutoff": WEATHER_INSIDE_CUTOFF}}


def snd_text(acf_name):
    out = ["A", "1000", "ACF_SOUNDS", "",
           "# HS125 Dominie T1 sounds.  GENERATED by tools/build_sound.py from src/dominie/sounds.py:",
           "# edit the table there, not this file.", "",
           "DISABLE_LEGACY_ALERT_SOUNDS", "",
           "BEGIN_SOUND_SPACE", "\tSOUND_INDEX 0", "\tBLEND_DEPTH 0.3",
           "\tAABB %.2f %.2f %.2f %.2f %.2f %.2f" % SOUND_SPACE, "END_SOUND_SPACE", "",
           "# the cabin: outside sounds, ours and X-Plane's, muffled through the skin",
           "BEGIN_SOUND_ATTACHMENT", "\tSNAPSHOT_NAME /in_cockpit", "\tVEH_XYZ 0.000 0.000 0.000",
           "\tPARAM_DREF_IDX 0", "\tEVENT_START_COND sim/operation/sound/inside_ratio[0] != 0",
           "\tEVENT_END_COND sim/operation/sound/inside_ratio[0] == 0", "END_SOUND_ATTACHMENT", ""]
    for e in EVENTS:
        for a in e["attach"]:
            out.append("BEGIN_SOUND_ATTACHMENT")
            out.append("\tEVENT_NAME /%s" % e["path"])
            out.append("\tVEH_PART %s %d" % a["part"])
            if "idx" in a:
                out.append("\tPARAM_DREF_IDX %d" % a["idx"])
            if a.get("ai"):
                out.append("\tEVENT_ALLOWED_FOR_AI")
            for c in a["start"]:
                out.append("\tEVENT_START_COND %s" % c)
            if a.get("auto_end"):
                out.append("\tEVENT_AUTO_END_FROM_START_COND")
            if e.get("polyphonic"):
                out.append("\tEVENT_POLYPHONIC")
            out.append("END_SOUND_ATTACHMENT")
            out.append("")
    return "\n".join(out) + "\n"
