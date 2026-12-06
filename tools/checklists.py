#!/usr/bin/env python3
"""Printable check lists for the simulated Dominie T.1: A5 kneeboard cards, one or two stages a
page, written to docs/checklists.pdf.

    .venv/bin/python tools/checklists.py

The Pilot's Notes refer the checks to the Flight Reference Cards, which are not in reference/,
so these are condensed from docs/pilots-manual.md sections 2, 5, 6 and 7 (themselves from the
Pilot's Notes and the simulation as built).  Change the manual first, then the CARDS below.
Print at 100% on A5, or two to an A4 sheet ("2 pages per sheet").

The same cards are shown in the cockpit (the user: an A5 card on a clipboard on the 1st pilot's
sill, leafed through by clicking).  This tool also writes them for the sim: src/cards/
page_NN.png (each page, with a speeds strip at its foot whose boxes the sim fills in for the
actual weight and flap) and src/cards/fields.json (where those boxes are).  Run it after changing
the cards, then build.

    .venv/bin/python tools/checklists.py
"""
import json
import math
import os

import pymupdf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "docs", "checklists.pdf")
SIM_DIR = os.path.join(ROOT, "src", "cards")
SIM_PX = 768                        # a page's width in the sim's texture
# the sim's speeds strip: the fields the sim fills in, in this order (Dominie_cards.lua's FIELDS),
# each (name, digits, label before it, text after it); two rows
STRIP_ROWS = [[("weight", 5, "Weight", "lb"), ("flap", 2, "T/O flap", "\u00b0"), ("vr", 3, "VR", ""), ("v2", 3, "V2", "")],
              [("app", 3, "Approach", ""), ("tgt", 3, "Threshold", ""), ("max", 3, "max", ""),
               ("cl2", 3, "Climb 2 eng", ""), ("cl1", 3, "1 eng", "")]]
STRIP_H = 44                        # pt

# A card: (title, [blocks]); a block is ("checks", heading, [(item, action)]) (tick boxes), ("ref",
# heading, [(item, value)]) (the same without boxes: limits, actions for a warning), ("steps", heading,
# [text]), ("table", heading, [header], [[cells]]) or ("note", text).  "▲" marks a speed from
# the speed card for the actual weight.
CARDS = [
    ("1. Before starting", [
        ("checks", "Before starting", [
            ("Handbrake", "PARK"), ("Throttles", "Closed"), ("HP cocks", "SHUT"), ("LP cocks", "OPEN"),
            ("Undercarriage selector", "DOWN"), ("Flaps", "UP"), ("Airbrakes", "SHUT"),
            ("BATTERY", "ON, about 24 V, BUS LOW VOLTS on"), ("CAGS", "Cancel"),
            ("Undercarriage lights", "Three greens"), ("Fuel contents", "Sufficient, within 500 lb"),
            ("LP PUMP 1 and 2", "ON, FUEL LP lights out"), ("FUEL DE-ICE", "AUTO"), ("INV 1, INV 2", "ON"),
            ("Panel lights, NAV, ANTI-COLL", "As required")]),
        ("steps", "Starting: No 2 (starboard) first", [
            "No ground power: battery selector INT START (INT START AVAILABLE on)",
            "Start selector ENG 2: STARTER SELECTED on",
            "HP COCK 2 OPEN",
            "START pressed: STARTER OPERATING on",
            "About 12% the engine lights. JPT rising fast towards 800 °C: HP cock SHUT",
            "STARTER OPERATING out by 25 s (by 30 s, or HP cock SHUT)",
            "Idle 40-41%: JPT below 610 °C, OIL LP out, oil above 7 psi",
            "GEN 2 CLOSE: GEN 2 FAIL out, 27-29 V",
            "15 s after STARTER OPERATING out: ENG 1, HP COCK 1, START, GEN 1",
            "Start selector OFF: STARTER SELECTED out",
            "No light-up within 15 s: HP cock SHUT, selector OFF, wait 1 min. Two failures: stop"]),
    ]),
    ("2. After starting", [
        ("checks", "After starting", [
            ("GEN 1, GEN 2", "CLOSE, FAIL lights out"), ("Battery selector", "NORMAL"),
            ("Voltmeter, ammeters", "27-29 V, loads about equal"), ("Oil pressures and temperatures", "Normal"),
            ("CAGS", "Out"), ("PITOT HEAD", "ON"),
            ("FIRE WARNING TEST 1 and 2", "FIRE lights and CAGS, then out"), ("STALL TEST 1 and 2", "Shaker runs"),
            ("Hydraulics", "2,500-3,000 psi, FLOW NORM, STBY HYD out"),
            ("Handbrake", "PARK: SBY BRAKE L and R ON"), ("EMERG UC handle", "In"),
            ("Oxygen", "COCKPIT valve ON (vestibule), regulator SUPPLY ON, NORMAL, flow blinking"), ("FUEL GONE", "Reset"),
            ("COMP, HORIZON, T & S", "ON; compass SLAVED (nav console)"),
            ("VERT GYRO", "Held until the light flashes"),
            ("Compass", "Synchronised, agrees with runway and standby"),
            ("Pressurisation", "CABIN ALT AUTO, controller set, PRESSN O'RIDE up, DUMP SHUT"),
            ("Air conditioning", "AIR VALVES OPEN, TEMP AUTO, about 20 °C"),
            ("Auto-pilot", "4 masters ON, 26 V AC ON, POWER pulled (RDY ~1 min); selector MAG"),
            ("Altimeters", "Set"), ("VOR/ILS, ADFs", "On, tuned, identified; RMS and course set"),
            ("26 VOLT ADF/VOR-ON", "ON"), ("Radio switch panel", "I/C ON, MKR LO, IFF ON"),
            ("Marker lights", "Tested"),
            ("UHF", "T/R (30 s warm-up), channel set"),
            ("IFF", "STD BY, code set")]),
    ]),
    ("3. Taxi and take-off", [
        ("note", "Taxi: idle is enough and the aircraft accelerates; check it on the brakes. Test the brakes "
                 "on moving off. Steer with the nosewheel; don't turn the wheel when stopped. Open each "
                 "throttle in turn: rudder bias deflects the rudder towards the faster engine."),
        ("checks", "Before take-off", [
            ("Flaps", "TAKE-OFF (15°), indicator checked"), ("Airbrakes", "SHUT"), ("Trim", "Set for take-off"),
            ("Fuel", "Contents; LP pumps ON, lights out"), ("HP and LP cocks", "OPEN"),
            ("Engine anti-icing", "ON at +4 °C or below with wet runway or poor visibility; RELIGHT ON too"),
            ("Generators", "Both on line"), ("Instruments", "Horizons erect, compasses agree"),
            ("Auto-pilot", "Disengaged, DAMPER in"),
            ("W/SCREEN HEAT", "POWER SUPPLY held ON, L and R ON, POWER FAIL out"),
            ("WING and TAIL de-icing", "As required"), ("IFF", "NORM, MODE 3"),
            ("Speeds", "VR ▲ and V2 ▲ noted")]),
        ("steps", "Take-off", [
            "Nosewheel straight; toe brakes on; throttles fully open",
            "RPM 100%, JPT within 690 °C, oil pressures normal",
            "Release brakes; nosewheel steering until the rudder bites at about 60 kt",
            "VR ▲: raise the nosewheel, fly it off positively",
            "Safely airborne: undercarriage UP",
            "150 kt until clear of obstacles; flaps UP below 210 kt",
            "RELIGHT switches OFF at a safe height if used"]),
    ]),
    ("4. Climb, cruise and descent", [
        ("ref", "Climb", [
            ("Power", "100%: JPT 690 °C 5 min, 665 °C to 35 min, then 96% / 630 °C"),
            ("Speed", "230 kt to Mach 0.56 (about 25,000 ft), then 0.56"),
            ("Turbulence", "210 kt"), ("Pressurisation", "Cabin climbing normally"),
            ("Auto-pilot", "If wanted: above 1,000 ft and 150 kt; DAMPER above 15,000 ft")]),
        ("table", "Cruise", ["", "Height", "Setting", "Speed"],
         [["High speed", "30,000 ft", "93.5%", "about 435 kt TAS"], ["Long range", "38,000 ft", "As required", "Mach 0.65"]]),
        ("checks", "Every 15 minutes", [
            ("Fuel", "Contents and balance (500 lb max)"), ("Engines", "Oil pressures and temperatures, JPT"),
            ("Electrics", "Voltmeter, ammeters"), ("FUEL TEMP, FILTER ICE", "Lights out (FUEL DE-ICE AUTO)"),
            ("Limits", "297 kt / Mach 0.735")]),
        ("checks", "Descent and before joining", [
            ("Descent", "Throttles closed, Mach 0.67 / 240 kt: 2,000-2,500 ft/min"),
            ("Distance", "About 2.5 nm per 1,000 ft"), ("Airbrakes", "Only with flaps up"),
            ("Altimeters", "Set"), ("Fuel", "At least 1,600 lb"),
            ("Auto-pilot", "Set for the approach, or disengaged"), ("Radio aids", "Tuned, identified, course set"),
            ("Misting likely", "AIR CONDITIONING HOT, W/S DEMIST")]),
    ]),
    ("5. Circuit, approach and landing", [
        ("steps", "Visual circuit", [
            "Below 210 kt: flaps TAKE-OFF, undercarriage DOWN, three greens",
            "Downwind about 80%, slowing to 150 kt",
            "Final turn: APPROACH below 160 kt, then LANDING below 145 kt (nose-down trim change)",
            "Approach at the approach speed ▲, about 75%",
            "Target threshold speed ▲ over the threshold; not above maximum threshold ▲",
            "Fly it on about 10 kt below target threshold",
            "Nosewheel down, airbrake lever fully aft (DUMP), brake progressively"]),
        ("table", "Instrument approach", ["", "RPM", "Gear", "Flaps", "IAS"],
         [["Pattern", "80%", "DOWN", "TAKE-OFF", "155"], ["Base leg", "80%", "DOWN", "APPROACH", "145"],
          ["Glide path", "80-83%", "DOWN", "LANDING", "Approach ▲"]]),
        ("note", "Manual ILS decision height 250 ft. Cross-wind (25 kt max): crab, fly it firmly on; after "
                 "touchdown it yaws out of wind. Yaw damper OFF for landing."),
        ("note", "Overshoot: full power, flaps TAKE-OFF, gear up when climbing, then as after take-off."),
        ("checks", "After landing", [
            ("Airbrakes", "SHUT"), ("Flaps", "UP"),
            ("PITOT HEAD, anti-icing, ICE DET", "OFF"), ("W/SCREEN HEAT", "POWER SUPPLY held OFF"),
            ("Landing lamps", "OFF"), ("Wipers", "OFF, PARKED"), ("IFF", "STD BY")]),
    ]),
    ("6. Shut-down", [
        ("checks", "Shut-down", [
            ("Handbrake", "PARK"), ("Throttles", "Closed; idle briefly"), ("HP cocks", "SHUT"),
            ("LP PUMP 1 and 2", "OFF"), ("GEN 1, GEN 2", "TRIP"), ("INV 1, INV 2", "OFF"),
            ("Radios, UHF, IFF", "OFF"), ("Lights", "OFF"),
            ("Auto-pilot", "POWER in, masters OFF"), ("Oxygen", "Regulator SUPPLY OFF"), ("BATTERY", "OFF")]),
    ]),
    ("7. Auto-pilot (SEP 2C)", [
        ("steps", "Engaging", [
            "4 masters ON (the fourth, independent, too), 26 V AC ON, POWER pulled: RDY",
            "A and E channel switches IN",
            "Trim by hand: remote trim indicator central",
            "ENGAGE: indicator IN (heading may wander up to 10°)",
            "DAMPER pulled: YAW DAMPER IN"]),
        ("ref", "Modes", [
            ("PITCH", "Hold UP or DOWN; past 1 s the fast rate"),
            ("HEIGHT", "Pull: levels at the height when pulled"),
            ("Heading", "Set pointer, hold ALTER HEADING 2 s (90° at a time)"),
            ("BANK", "Turn for bank; back to detent for wings level"),
            ("VOR radial", "MAG VOR, course set, pointer on track + drift, BEAM")]),
        ("steps", "Coupled ILS (approach speeds, not faster)", [
            "MAG ILS; ILS tuned, identified, flags clear",
            "Heading pointer on the localiser QDM, allowing for drift",
            "Pre-landing checks; BANK to start the turn in; APPROACH flap",
            "At 90° to the localiser: BEAM pulled, BANK centred",
            "Established: check the elevator trim",
            "Glide-path pointer near centre: GLIDE pulled, LANDING flap",
            "By 300 ft: cut-out, take over, DAMPER in"]),
        ("steps", "Runaway or won't disengage", [
            "Cut-out button held", "Masters OFF", "A, E, DAMPER OFF", "POWER in", "Cut-out released",
            "Do not re-engage this flight"]),
    ]),
    ("8. Emergencies: engines", [
        ("steps", "Engine failure on take-off", [
            "Before VR: abandon. Throttles closed, airbrake lever fully aft, maximum braking; flaps as set",
            "At or after VR: continue. Keep straight, V2 ▲ to clear obstacles, gear UP, accelerate to "
            "single-engine climb speed ▲, flaps UP, dead engine's HP cock SHUT"]),
        ("steps", "Engine failure in flight", [
            "Failed engine: throttle closed, HP cock SHUT",
            "Trim out the yaw; single-engine climb speed ▲ if height must be held",
            "Its GEN TRIP; reduce load if the ammeter is high",
            "Watch the fuel balance; plan an early landing"]),
        ("steps", "Relight", [
            "HP cock SHUT, throttle closed", "RELIGHT ON: STARTER OPERATING on", "HP cock OPEN: RPM and JPT rise",
            "Running steadily: RELIGHT OFF, throttle open slowly",
            "Working rule: moderate speed, below 25,000 ft"]),
        ("steps", "Engine fire", [
            "Throttle closed", "HP cock SHUT", "LP pump OFF, LP cock SHUT",
            "Light still on: SHOT 1", "Still on after 30 s: SHOT 2", "GEN TRIP; land as soon as possible"]),
        ("ref", "Warnings", [
            ("TURB HOT", "HP cock SHUT, LP cock SHUT; do not restart"),
            ("OIL LP (gauge below 5 psi)", "Throttle closed, HP cock SHUT"),
            ("FUEL LP", "Check LP pump and cock; on suction: descend, reduce power, land soon"),
            ("FILTER ICE", "FUEL DE-ICE AUTO (or MANUAL); light out in a few minutes")]),
    ]),
    ("9. Emergencies: systems", [
        ("ref", "Electrical", [
            ("GEN FAIL", "Cancel CAGS; TRIP then CLOSE once; still on: TRIP"),
            ("INV 1 and ESS", "INV 1 OFF: No 2 takes the essential AC (ESS out)"),
            ("GEN HOT", "Reduce load; still on: TRIP that generator"),
            ("Both generators failed", "Shed load, land as soon as practicable")]),
        ("checks", "Emergency descent", [("Throttles", "Closed"), ("Airbrakes", "OPEN"), ("Speed", "297 kt / Mach 0.735")]),
        ("steps", "R/BAY HOT", [
            "Throttles closed", "Emergency descent; cancel CAGS", "At 35,000 ft: both AIR VALVES CLOSE",
            "Finish the flight at 15,000 ft or below"]),
        ("ref", "Windscreen heating", [
            ("SCREEN OVERHEAT cycling", "Leave that switch ON"), ("SCREEN OVERHEAT steady", "That switch OFF"),
            ("POWER FAIL", "POWER SUPPLY briefly ON; still on: held OFF"),
            ("Unheated panel", "220 kt max below 6,000 ft; methanol handpump for ice")]),
        ("steps", "Fire in the flight compartment", [
            "Hand extinguisher (rear bulkhead)", "Electrics near the fire OFF if practicable",
            "Oxygen masks on, SUPPLY on; dense smoke: 100%",
            "DUMP VALVE inched open; low down: fully open, DV panels open"]),
        ("table", "Single-engine approach", ["", "RPM", "Gear", "Flaps", "IAS"],
         [["Pattern", "92%", "DOWN", "TAKE-OFF", "155"], ["Base leg", "92%", "DOWN", "TAKE-OFF", "145"],
          ["Glide path", "80%", "DOWN", "APPROACH", "Approach ▲"]]),
        ("note", "Single engine: no more than APPROACH flap until landing is certain; hold the approach speed "
                 "to the threshold. Flapless: shallow approach at maximum threshold ▲ + 15 kt, crossing at "
                 "maximum threshold ▲."),
    ]),
    ("10. Speeds and limits", [
        ("table", "Take-off (kt IAS)", ["Weight lb", "VR 15°", "V2 15°", "VR 0°", "V2 0°"],
         [["14,000-", "100", "105", "99", "103"], ["15,000", "100", "105", "102", "107"],
          ["16,000", "101", "105", "106", "110"], ["17,000", "104", "108", "109", "114"],
          ["18,000", "106", "111", "112", "117"], ["19,000", "109", "114", "116", "121"],
          ["20,000", "112", "117", "119", "124"], ["20,500", "114", "118", "120", "126"]]),
        ("table", "Approach and threshold, flaps LANDING (kt IAS)", ["Weight lb", "Approach", "Target", "Maximum"],
         [["13,000", "105", "95", "110"], ["14,000", "108", "98", "113"], ["15,000", "112", "102", "117"],
          ["16,000", "115", "105", "120"], ["17,000", "118", "108", "123"], ["17,500", "120", "110", "125"],
          ["19,000", "125", "115", "129"], ["20,500", "129", "119", "133"]]),
        ("table", "En-route climb, best gradient (kt IAS)", ["Weight lb", "Two engines", "One engine"],
         [["13,000", "145", "136"], ["15,000", "155", "145"], ["17,000", "164", "155"], ["19,000", "174", "164"],
          ["20,000", "179", "169"]]),
        ("ref", "Limits", [
            ("Maximum", "297 kt / Mach 0.735 (airbrakes too)"),
            ("Flaps 15° / 25° / 50°", "210 / 160 / 145 kt"), ("Undercarriage", "210 kt"),
            ("Turbulence", "190-220 kt / Mach 0.63"), ("Above 25,000 ft", "165 kt minimum"),
            ("g", "2.0 (1.5 with aileron)"), ("Engines", "100% 690 °C 5 min; 665 °C 35 min; 96% 630 °C"),
            ("Overspeed", "103% for 20 s"), ("Oil", "125 °C; 5 psi minimum"),
            ("Fuel imbalance", "500 lb"), ("Cross-wind", "25 kt")]),
    ]),
]

FONTS = {"reg": "DejaVuSansCondensed.ttf", "bold": "DejaVuSansCondensed-Bold.ttf",
         "ital": "DejaVuSansCondensed-Oblique.ttf"}
FONT_DIR = "/usr/share/fonts/truetype/dejavu"
NAVY = (0.11, 0.15, 0.2)


def raf_badge(page, f, c, R):
    """A simplified drawing of the RAF badge (the user): a ring bearing the motto PER ARDUA AD
    ASTRA round a spread eagle, a crown above.  Drawn here in one ink, not the official artwork.
    c is the centre, R the ring's outer radius (points)."""
    ink, field = NAVY, BUFF
    X = lambda x, y: (c[0] + x * R, c[1] + y * R)

    def poly(pts, fill=ink):
        sh = page.new_shape()
        sh.draw_polyline([X(*p) for p in pts] + [X(*pts[0])])
        sh.finish(color=None, fill=fill, closePath=True)
        sh.commit()

    # the ring and the motto round it, a gap at the foot
    page.draw_circle(c, R, color=None, fill=ink)
    page.draw_circle(c, R * 0.76, color=None, fill=field)
    page.draw_circle(c, R * 0.97, color=field, width=0.5)
    page.draw_circle(c, R * 0.79, color=field, width=0.5)
    motto = "PER \u00b7 ARDUA \u00b7 AD \u00b7 ASTRA"
    size = R * 0.145
    widths = [f["bold"].text_length(ch, fontsize=size) for ch in motto]
    rr = R * 0.825                                 # the letters' baseline radius
    span = sum(widths) * 1.12 / rr                 # radians the motto covers
    a = -span / 2
    for ch, w in zip(motto, widths):
        mid = a + w * 0.56 / rr                    # the letter's centre, clockwise from the top
        x, y = c[0] + rr * math.sin(mid), c[1] - rr * math.cos(mid)
        # baseline start: back half the width along the tangent
        p0 = pymupdf.Point(x - math.cos(mid) * w / 2, y - math.sin(mid) * w / 2)
        page.insert_text(p0, ch, fontname="bold", fontsize=size, color=field,
                         morph=(p0, pymupdf.Matrix(-math.degrees(mid))))
        a += w * 1.12 / rr
    # the eagle, wings spread and raised, head turned to the right; unit coordinates, y down
    k = 1.04
    S = lambda pts: [(x * k, y * k + 0.04) for x, y in pts]
    wing = [(0.04, -0.10), (0.16, -0.22), (0.30, -0.34), (0.46, -0.44), (0.60, -0.50),
            (0.57, -0.40), (0.52, -0.41), (0.49, -0.30), (0.43, -0.32), (0.40, -0.20), (0.33, -0.23),
            (0.30, -0.10), (0.23, -0.13), (0.19, -0.01), (0.12, -0.03), (0.08, 0.08)]
    for sx in (1, -1):
        poly(S([(sx * x, y) for x, y in wing]))
    poly(S([(-0.09, -0.12), (0.0, -0.18), (0.09, -0.12), (0.11, 0.06), (0.06, 0.20), (-0.06, 0.20),
            (-0.11, 0.06)]))                                                   # the body
    poly(S([(-0.08, 0.17), (0.08, 0.17), (0.17, 0.40), (0.09, 0.35), (0.04, 0.43), (0.0, 0.36),
            (-0.04, 0.43), (-0.09, 0.35), (-0.17, 0.40)]))                    # the tail
    poly(S([(0.0, -0.15), (0.03, -0.26), (0.10, -0.31), (0.17, -0.29), (0.25, -0.24), (0.17, -0.22),
            (0.13, -0.18), (0.08, -0.12)]))                                    # the head and beak
    for sx in (1, -1):                                                         # the legs and talons
        poly(S([(sx * 0.05, 0.12), (sx * 0.14, 0.22), (sx * 0.18, 0.21), (sx * 0.16, 0.25),
                (sx * 0.12, 0.25), (sx * 0.03, 0.17)]))
    page.draw_circle(X(0.13 * k, -0.255 * k + 0.04), R * 0.018, color=None, fill=field)   # the eye
    for sx in (1, -1):                                                         # feather lines
        for (x0, y0), (x1, y1) in (((0.10, -0.06), (0.44, -0.36)), ((0.14, 0.02), (0.38, -0.17))):
            page.draw_line(X(sx * x0 * k, y0 * k + 0.04), X(sx * x1 * k, y1 * k + 0.04), color=field, width=0.5)
    # the crown over the ring
    top = -1.0
    poly([(-0.34, top - 0.02), (0.34, top - 0.02), (0.36, top - 0.16), (-0.36, top - 0.16)])     # the band
    for x in (-0.22, -0.07, 0.07, 0.22):
        page.draw_circle(X(x, top - 0.09), R * 0.028, color=None, fill=field)                    # its jewels
    arch = [(-0.36, top - 0.18)]
    arch += [(-0.36 + 0.72 * t / 16, top - 0.18 - 0.30 * math.sin(math.pi * t / 16)) for t in range(1, 16)]
    arch += [(0.36, top - 0.18)]
    poly(arch)                                                                 # the cap and arches
    for x in (-0.18, 0.0, 0.18):
        page.draw_line(X(x, top - 0.18), X(x * 0.7, top - 0.18 - 0.28 * (1 - abs(x) * 1.6)), color=field, width=0.6)
    page.draw_circle(X(0, top - 0.52), R * 0.055, color=None, fill=ink)       # the orb
    poly([(-0.025, top - 0.56), (0.025, top - 0.56), (0.025, top - 0.62), (0.07, top - 0.62), (0.07, top - 0.67),
          (0.025, top - 0.67), (0.025, top - 0.73), (-0.025, top - 0.73), (-0.025, top - 0.67), (-0.07, top - 0.67),
          (-0.07, top - 0.62), (-0.025, top - 0.62)])                         # the cross
GREY = (0.78, 0.8, 0.82)
SIZE, LEAD = 8.4, 10.6               # body text pt, line pitch
MARGIN = 26

FOOT = ("HS125 Dominie T.1 for X-Plane 12. For simulation only; condensed from the aircraft's manual "
        "(docs/pilots-manual.md) and AP 4941A Pilot's Notes. \u25b2: from card 10 for the actual weight.")


class Card:
    """Draws one card onto as many A5 pages as it needs, top to bottom."""

    def __init__(self, doc, title, sim=False):
        self.doc, self.title, self.sim = doc, title, sim
        self.f = {k: pymupdf.Font(fontfile=os.path.join(FONT_DIR, v)) for k, v in FONTS.items()}
        self.pages = 0
        self.new_page()

    def new_page(self):
        r = pymupdf.paper_rect("a5")
        self.page = self.doc.new_page(width=r.width, height=r.height)
        for k, v in FONTS.items():
            self.page.insert_font(fontname=k, fontfile=os.path.join(FONT_DIR, v))
        self.x0, self.x1 = MARGIN, r.width - MARGIN
        self.bottom = r.height - MARGIN - 16 - (STRIP_H + 4 if self.sim else 0)
        self.pages += 1
        if self.sim:
            self.fields = speeds_strip(self.page, self.f, self.x0, self.x1, r.height - MARGIN - 16 - STRIP_H)
        title = self.title + ("  (continued)" if self.pages > 1 else "")
        self.page.draw_rect(pymupdf.Rect(self.x0, MARGIN, self.x1, MARGIN + 20), color=None, fill=NAVY)
        self.page.insert_text((self.x0 + 6, MARGIN + 14.5), title, fontname="bold", fontsize=12, color=(1, 1, 1))
        self.foot(r)
        self.y = MARGIN + 30

    def foot(self, r):
        lines = self.wrap(FOOT, "ital", 6.2, self.x1 - self.x0)
        y = r.height - MARGIN - 4
        for ln in lines:
            self.page.insert_text((self.x0, y), ln, fontname="ital", fontsize=6.2, color=(0.4, 0.4, 0.4))
            y += 7.4

    def wrap(self, text, font, size, width):
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if self.f[font].text_length(t, fontsize=size) <= width or not cur:
                cur = t
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def need(self, h):
        if self.y + h > self.bottom:
            self.new_page()

    def heading(self, text):
        self.need(14 + LEAD * 2)
        self.y += 4
        self.page.insert_text((self.x0, self.y + 8), text, fontname="bold", fontsize=9.6, color=NAVY)
        self.y += 11
        self.page.draw_line((self.x0, self.y), (self.x1, self.y), color=NAVY, width=0.8)
        self.y += 3

    def check(self, item, act, box=True):
        wi = (self.x1 - self.x0) * 0.42
        xa = self.x0 + 12 + wi + 4
        li = self.wrap(item, "reg", SIZE, wi)
        la = self.wrap(act, "bold", SIZE, self.x1 - xa)
        n = max(len(li), len(la))
        self.need(n * LEAD + 2)
        base = self.y + SIZE
        if box:
            self.page.draw_rect(pymupdf.Rect(self.x0 + 1, base - 6.6, self.x0 + 7.6, base), color=NAVY, width=0.6)
        for k, ln in enumerate(li):
            self.page.insert_text((self.x0 + 12, base + k * LEAD), ln, fontname="reg", fontsize=SIZE)
        for k, ln in enumerate(la):
            self.page.insert_text((xa, base + k * LEAD), ln, fontname="bold", fontsize=SIZE)
        self.y += n * LEAD + 2
        self.page.draw_line((self.x0, self.y - 1), (self.x1, self.y - 1), color=GREY, width=0.4)

    def step(self, k, text):
        lines = self.wrap(text, "reg", SIZE, self.x1 - self.x0 - 14)
        self.need(len(lines) * LEAD + 1)
        base = self.y + SIZE
        self.page.insert_text((self.x0, base), "%d." % k, fontname="bold", fontsize=SIZE, color=NAVY)
        for j, ln in enumerate(lines):
            self.page.insert_text((self.x0 + 14, base + j * LEAD), ln, fontname="reg", fontsize=SIZE)
        self.y += len(lines) * LEAD + 1

    def note(self, text):
        lines = self.wrap(text, "ital", SIZE, self.x1 - self.x0)
        self.need(len(lines) * LEAD + 4)
        self.y += 3
        for j, ln in enumerate(lines):
            self.page.insert_text((self.x0, self.y + SIZE + j * LEAD), ln, fontname="ital", fontsize=SIZE)
        self.y += len(lines) * LEAD + 1

    def table(self, header, rows):
        n = len(header)
        w = (self.x1 - self.x0) / n
        self.need(LEAD * (len(rows) + 1) + 2)
        self.page.draw_rect(pymupdf.Rect(self.x0, self.y, self.x1, self.y + LEAD + 1), color=None, fill=(0.89, 0.91, 0.93))
        for j, c in enumerate(header):
            self.page.insert_text((self.x0 + 3 + j * w, self.y + SIZE), c, fontname="bold", fontsize=SIZE - 0.6)
        self.y += LEAD + 1
        for row in rows:
            for j, c in enumerate(row):
                self.page.insert_text((self.x0 + 3 + j * w, self.y + SIZE), c, fontname="bold" if j == 0 else "reg",
                                      fontsize=SIZE)
            self.y += LEAD
            self.page.draw_line((self.x0, self.y), (self.x1, self.y), color=GREY, width=0.4)
        self.y += 1


BUFF = (0.93, 0.89, 0.78)            # the cover board
RAF_BLUE, RAF_RED = (0.0, 0.19, 0.45), (0.80, 0.07, 0.14)


def cover(doc):
    """A front cover in the manner of an RAF Flight Reference Card set (the user): buff board,
    ROYAL AIR FORCE over the service's badge (raf_badge, a simplified drawing),
    the type and the contents, and a line saying it is not an official publication."""
    r = pymupdf.paper_rect("a5")
    page = doc.new_page(width=r.width, height=r.height)
    for k, v in FONTS.items():
        page.insert_font(fontname=k, fontfile=os.path.join(FONT_DIR, v))
    f = {k: pymupdf.Font(fontfile=os.path.join(FONT_DIR, v)) for k, v in FONTS.items()}
    page.draw_rect(r, color=None, fill=BUFF)
    page.draw_rect(r + (14, 14, -14, -14), color=(0.1, 0.1, 0.1), width=1.2)
    page.draw_rect(r + (18, 18, -18, -18), color=(0.1, 0.1, 0.1), width=0.4)
    cx = r.width / 2

    def centred(y, text, font="bold", size=10, color=(0.08, 0.08, 0.08), spacing=0.0):
        if spacing:
            text = (" " * 1).join(text)                     # letter-spaced capitals
        w = f[font].text_length(text, fontsize=size)
        page.insert_text((cx - w / 2, y), text, fontname=font, fontsize=size, color=color)

    page.insert_text((30, 40), "AP 4941A-FRC", fontname="bold", fontsize=9)
    w = f["reg"].text_length("1st Edition, November 2026", fontsize=8)
    page.insert_text((r.width - 30 - w, 40), "1st Edition, November 2026", fontname="reg", fontsize=8)
    centred(86, "ROYAL AIR FORCE", size=17, spacing=1)
    raf_badge(page, f, (cx, 186), 50)
    centred(274, "FLIGHT REFERENCE CARDS", size=16)
    centred(306, "DOMINIE T. Mk. 1", size=22)
    centred(324, "(Hawker Siddeley HS 125 Series 2)  \u00b7  Two Viper Mk. 301 engines", font="reg", size=8.5)
    page.draw_line((60, 340), (r.width - 60, 340), color=(0.1, 0.1, 0.1), width=0.6)
    for k, t in enumerate(("These cards are to be used in conjunction with the Pilot's Notes,",
                           "AP 4941A-PN. Speeds marked \u25b2 are from Card 10 for the actual weight.")):
        centred(356 + 11 * k, t, font="ital", size=8)
    # contents
    y = 396
    centred(y, "CONTENTS", size=9, spacing=1)
    y += 16
    half = (len(CARDS) + 1) // 2
    for k, (title, _b) in enumerate(CARDS):
        col, row = divmod(k, half)
        x = 52 + col * (r.width - 104) / 2
        page.insert_text((x, y + row * 13), title.replace(". ", ".  ", 1), fontname="reg", fontsize=8.6)
    centred(r.height - 42, "NOT AN OFFICIAL PUBLICATION", size=8, spacing=1, color=(0.35, 0.3, 0.25))
    centred(r.height - 30, "Prepared for the HS125 Dominie T.1 for X-Plane 12; for simulation use only.",
            font="ital", size=7, color=(0.35, 0.3, 0.25))


def speeds_strip(page, f, x0, x1, top):
    """The sim's speeds strip: a ruled box at the foot of the card, labels printed, the boxes for
    the figures left blank (the sim writes them in, as a pilot would in pencil).  Returns each
    field's box: name -> (x, y, w, h) in pt from the page's top left."""
    page.draw_rect(pymupdf.Rect(x0, top, x1, top + STRIP_H), color=NAVY, width=0.8)
    page.insert_text((x0 + 4, top + 8.5), "SPEEDS FOR THE ACTUAL WEIGHT AND FLAP (kt IAS)", fontname="bold",
                     fontsize=6.4, color=NAVY)
    out = {}
    dw, h = 8.2, 12.0
    for k, row in enumerate(STRIP_ROWS):
        y = top + 12 + k * 15.5
        x = x0 + 4
        for name, n, label, after in row:
            page.insert_text((x, y + 9), label, fontname="reg", fontsize=7.4)
            x += f["reg"].text_length(label, fontsize=7.4) + 3
            box = (x, y, n * dw, h)
            page.draw_rect(pymupdf.Rect(x, y, x + n * dw, y + h), color=GREY, width=0.5)
            out[name] = box
            x += n * dw + 2
            if after:
                page.insert_text((x, y + 9), after, fontname="reg", fontsize=7.4)
                x += f["reg"].text_length(after, fontsize=7.4) + 2
            x += 7
    return out


def draw(doc, title, blocks, sim=False):
    c = Card(doc, title, sim)
    for b in blocks:
        if b[0] in ("checks", "ref"):
            c.heading(b[1])
            for item, act in b[2]:
                c.check(item, act, box=b[0] == "checks")
        elif b[0] == "steps":
            c.heading(b[1])
            for k, t in enumerate(b[2], 1):
                c.step(k, t)
        elif b[0] == "table":
            c.heading(b[1])
            c.table(b[2], b[3])
        elif b[0] == "note":
            c.note(b[1])
    return c.pages


def sim_pages():
    """The cards for the sim: the same pages with the speeds strip, as images, and the strip's
    fields (identical on every card page; the cover has none)."""
    doc = pymupdf.open()
    cover(doc)
    fields = None
    for title, blocks in CARDS:
        c = Card(doc, title, sim=True)
        for b in blocks:
            if b[0] in ("checks", "ref"):
                c.heading(b[1])
                for item, act in b[2]:
                    c.check(item, act, box=b[0] == "checks")
            elif b[0] == "steps":
                c.heading(b[1])
                for k, t in enumerate(b[2], 1):
                    c.step(k, t)
            elif b[0] == "table":
                c.heading(b[1])
                c.table(b[2], b[3])
            elif b[0] == "note":
                c.note(b[1])
        fields = c.fields
    os.makedirs(SIM_DIR, exist_ok=True)
    for f in os.listdir(SIM_DIR):
        if f.startswith("page_"):
            os.remove(os.path.join(SIM_DIR, f))
    r = pymupdf.paper_rect("a5")
    zoom = SIM_PX / r.width
    for k, page in enumerate(doc):
        page.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False).save(os.path.join(SIM_DIR, "page_%02d.png" % k))
    order = [fld[0] for row in STRIP_ROWS for fld in row]
    digits = {fld[0]: fld[1] for row in STRIP_ROWS for fld in row}
    with open(os.path.join(SIM_DIR, "fields.json"), "w") as fh:
        json.dump({"pages": doc.page_count, "page_pt": [r.width, r.height], "order": order, "digits": digits,
                   "boxes": fields}, fh, indent=1)
    print("checklists: %d pages for the sim -> %s" % (doc.page_count, os.path.relpath(SIM_DIR, ROOT)))


def main():
    sim_pages()
    doc = pymupdf.open()
    cover(doc)
    over = []
    for title, blocks in CARDS:
        n = draw(doc, title, blocks)
        if n > 1:
            over.append("%s (%d pages)" % (title, n))
    doc.subset_fonts()
    doc.save(OUT, garbage=3, deflate=True)
    print("checklists: cover and %d cards, %d A5 pages -> %s" % (len(CARDS), doc.page_count, os.path.relpath(OUT, ROOT)))
    for o in over:
        print("  runs over a page:", o)


if __name__ == "__main__":
    main()
