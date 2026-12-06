# Dominie T Mk 1 — Pilot's Manual for the X-Plane 12 simulation

Prototype issue 1 · covers aircraft build `HS125 Dominie T1` as produced by `build.py`

![Three-view of the simulated aircraft](img/three-view.png)

---

## 0. Read this first

This manual describes **the simulated aircraft as it is built today**, not the complete real aeroplane. It is written in the style of the RAF Pilot's Notes (AP 4941A-PN, June 1966) and takes its limits, speeds and drills from that document wherever the simulation has the equipment to follow them.

Three things you must know before relying on it:

1. **The flight model has been tuned against the book, but not everywhere.** Eight automatic test flights (docs/flight-test-1.md) have brought thrust, cruise, descent, the clean stall and trim into line with the Pilot's Notes; section 0.4 lists where the model still differs. Handling statements elsewhere describe the real aircraft.
2. **Book figures are for the real aircraft.** Speeds come from the Dominie Pilot's Notes. Runway lengths, sector fuel, holding and diversion fuel come from the Hawker Siddeley DH 125 performance brochure, which is for the civil Series 1A with Viper 522 engines (3,310 lb thrust). The Dominie's Viper 301 gives 3,000 lb, so apply the margins given in Part 7.
3. **Much of the aircraft is not built yet.** Section 0.2 lists what is missing. Where a real drill calls for a control that does not exist, the drill in this manual has been rewritten for the controls that do.

### 0.1 What is simulated

| Area | State |
|---|---|
| Flight model | Geometry measured from the Pilot's Notes three-view; weights, limits and flap settings from the Notes; engines as 3,000 lb single-spool turbojets. Tuned from automatic flight tests (see 0.4). |
| Flying controls | Ailerons, elevator, rudder, four-position flaps, airbrakes, retractable undercarriage, nosewheel steering |
| Electrical | Battery switch, two generator CLOSE/TRIP switches, two inverter switches, voltmeter, two ammeters, GEN FAIL and BUS LOW VOLTS lights, INV 1 / ESS / INV 2 failure lights |
| Engine starting | ENG 1 / ENG 2 selector, START switch, automatic 25-second cycle, STARTER SELECTED and STARTER OPERATING lights, RELIGHT switches |
| Fuel | Two wing tanks, LP cocks, HP cocks, LP booster pump switches, FUEL LOW PRESS lights, contents gauges, fuel flow indicators and FUEL GONE counter, X-FEED/TRANSFER lever and FUEL TRANSFER indicator |
| Warnings | Central attention-getting lights (CAGS), oil low-pressure lights, undercarriage position lights |
| Flight instruments | ASI, Machmeter, altimeter, climb/descent, artificial horizon, compass repeater, turn-and-slip (1st pilot); ASI, altimeter, horizon, compass, climb/descent (co-pilot) |
| Radio navigation | 1st pilot's station box selecting what is heard (VHF, VOR and ADF idents, marker tones) and the transmitter; one VHF comm (COM 1); UHF through COM 2, with 18 preset channels; VOR/ILS with power switch; two ADFs; radio magnetic selector (RMI with facility switches and course window); ILS indicator; marker receiver and lights; IFF Mk 10 worked through X-Plane's transponder (section 4.7) |
| Flying controls | Elevator, aileron and rudder trim handwheels with indicators; stick shaker with STALL TEST switches; rudder bias with its ON/OFF switch; airbrake DUMP (flaps to 73°) |
| Hydraulics | SUPPLY and BRAKES pressure indicator, two FLOW indicators, STBY HYD low-pressure light |
| Electrical (more) | Battery selector lever (INT START / NORMAL / EMERG) and INT START AVAILABLE light; X-Plane ground power for starting |
| Brakes and emergency | Handbrake NORMAL / STANDBY / PARK with SBY BRAKE indicators; EMERG UC handle and auxiliary handpump |
| Oxygen | OXYGEN COCKPIT valve beside the LOX pack in the vestibule, a Mk 17F regulator box on the rear bulkhead behind each pilot (Figs E and F) with its SUPPLY ON/OFF and NORMAL/100% levers, the pressure gauge on the console, OXY FLOW indicators; LOX contents gauge; portable oxygen set with CYL PRESS and selector; hand fire extinguisher |
| Ice and rain | Windscreen wipers with PARK; hot-rod ice detector vane with ICE IND LIGHT/off/HEAT; windscreen heat: spring-loaded POWER SUPPLY switch for the alternator on No 2 engine, L and R switches, POWER FAIL and SCREEN OVERHEAT lights; methanol handpump; WING and TAIL fluid de-icing with contents gauge, ICE DET switch and ICE WARN light |
| Pressurisation | Cabin height, differential and rate of climb indicators, CABIN PRES CONTROLLER, AUTO/MANUAL and CLIMB/DESCEND switches, VALVE CLOSED and CABIN ALT lights, cabin altitude horn and HORN ISOLATE, DOOR OPEN light, PRESSN O'RIDE lever, DUMP VALVE lever |
| Fire | ENG 1 and ENG 2 FIRE lights, two extinguisher bottles with SHOT selectors and FIRED indicators, BELL ISOLATE, FIRE WARNING TEST |
| Flight instruments (more) | Mk 7A compass system (COMP, SLAVED/DG on the navigators' latitude controller, synchronisation, TRUE/MAG indicator, DG flag), horizon gyro with OFF flag and fast erection, T & S switch and OFF flag, accelerometer, outside air temperature, elapsed-time clock, E2B standby compass (section 4.17) |
| Air conditioning and lighting | AIR VALVES L and R with indicators, cabin temperature AUTO/MANUAL with INCREASE/DECREASE and selector, CABIN TEMP and INLET AIR indicators, IN DUCT HOT, fans; STORM, EMERGENCY LIGHTS (the dimmers are on the dimmer switch panel, section 3.4); ammeter GEN/BATT selector and 0-35 AMPS button, BUS NOT TIED light (sections 4.18 and 4.1) |
| Overheat and crash | GEN 1/2 HOT, TURB 1/2 HOT and R/BAY HOT press-to-test lights on the CAGS; crash services trip with CRASH SERVICES light and isolation switch; W/S DEMIST / FOOT WARM; EMERG AIR handle (section 4.20) |
| Zero reader | Flight director indicator, ZR ON/OFF switch, selector FLT INST / INBOUND / GLIDE PATH, PITCH control and ALT switch (section 4.16) |
| Auto-pilot | SEP 2C: master switches, control panel, heading selector, magnetic indicators, remote trim indicator, cut-out buttons; attitude, height lock, bank, pre-selected heading, VOR and ILS coupling, yaw damper (section 4.9) |
| Lighting, ice | Landing, taxi, navigation, anti-collision and panel lights; pitot head heat; engine anti-icing |

### 0.2 What is not simulated yet

Windscreen misting (the DEMIST setting has no effect) · the HF radio (controller present, not worked), crew intercom, the co-pilot's station box (present but not worked) · the student navigators' instruments (Decca, Doppler, ground position indicator, search radar: modelled and lit, not working).

### 0.3 Installing and updating

The simplest way is to download the zip from the project's GitHub **Releases** page and unzip it into `X-Plane 12/Aircraft/`. To update, delete the old `HS125 Dominie T1` folder first (keep `Dominie_T1_prefs.txt` from it if you want your saved settings) and unzip the new one.

You can also build the aircraft from the scripts in this project:

```bash
python3 build.py --install
```

That writes `build/HS125 Dominie T1/` and copies it to `X-Plane 12/Aircraft/HS125 Dominie T1/`. In X-Plane choose **Hawker Siddeley Dominie T.1**. Besides its own paint (XS726 "T", No. 6 FTS), the aircraft comes with ten liveries, chosen in X-Plane's flight configuration: XS710 in the 1965 aluminium and dayglo finish, XS738 "L" of No. 1 ANS (1967), XS735 of the College of Air Warfare (1968), XS733 of the RAF College, Cranwell (1975), XS709 "M" of No. 6 FTS (1982) and XS728 "E" of 55(R) Squadron in the final black scheme. Four civil schemes are also included: G-ARYA, the first DH.125, in its 1962 Farnborough factory finish, and three fictional training schemes with made-up registrations: BOAC in its 1960s Speedbird style (G-AXTB), and British Airways in the Negus (G-BBAT) and Landor (G-BLAN) styles. Installing again keeps X-Plane's saved settings for the aircraft (`Dominie_T1_prefs.txt`). The build reads the list of flight-model settings from an aircraft that comes with X-Plane, but every value in the built file is the project's own; the wing sections are generated too. The XLua plugin is copied from X-Plane and goes with its MIT licence (`plugins/xlua/LICENSE.txt`). So the built folder may be shared: `tools/release.py` packs it as a zip for a GitHub release, after checking it carries nothing of the builder's.

---

### 0.4 How closely the model matches the book

From the eighth automatic test flight, at about 16,000–17,800 lb in standard conditions:

| Item | Simulation | Book |
|---|---|---|
| Static thrust, each engine | 3,000 lb | 3,000 lb |
| Climb, 230 kt then M0.56 | 4,400 ft/min at 5,000 ft, 2,200 at 20,000 ft | — |
| Cruise, 30,000 ft, 93.5% RPM | M0.725, 427 kt TAS | 410–435 kt |
| Descent, throttles closed, 240 kt / M0.58 | 2,500–2,600 ft/min | 2,000–2,500 ft/min |
| Stall, clean | 93 kt | 95 kt |
| Stall, flaps 50°, gear down | about 88 kt | 83 kt |
| Hold, 175 kt at 10,000 ft | 1,560 lb/h | about 1,720 lb/h |
| Trim | within range in every configuration | — |

Known differences:

- **Landing-flap stall about 5–6 knots fast.** X-Plane would not give the double-slotted flaps more lift at the stall without making the wing stall earlier, so this has been accepted. Don't fly the approach below the book speeds expecting the book's margin: at the 105-knot target threshold you have about 17 knots above the stall, not 22.
- **Holding fuel about 10% low.** The fuel figures in Part 7 are the book's. The simulation will burn a little less than they predict.
- **Flat approach attitude.** Level with landing flap at 116 knots the nose is about 3° up, so on a 3° glide path it sits near the horizon.
- Thrust at height, gear drag and the closed-throttle RPM schedule are corrections made by the systems script, since X-Plane has no direct setting for them.

## 1. The aircraft

The Dominie T Mk 1 is the RAF's navigation-trainer version of the de Havilland / Hawker Siddeley 125: a low-wing, twin-jet monoplane with the engines in pods on the rear fuselage and the tailplane mounted part-way up the fin. Two pilots sit side by side; in the real aircraft two student navigators and an instructor work at a station in the cabin.

### 1.1 Leading particulars

| | |
|---|---|
| Span | 47 ft 0 in |
| Length | 47 ft 5 in |
| Height | 16 ft 0 in |
| Fuselage diameter | 6 ft 4 in |
| Wing area | 353 sq ft |
| Sweepback at quarter chord | 20° |
| Tailplane span | 20 ft 0 in |
| Wheelbase / track | 18 ft 9.3 in / 9 ft 2 in |
| Nosewheel steering | 45° each side |
| Engines | Two Bristol Siddeley Viper Mk 301, 3,000 lb static thrust each |
| 100% RPM | 13,760 rev/min |
| Fuel | Two integral wing tanks, 513 imp gal each; about 8,200 lb usable with AVTUR |
| Tyre pressures | Main 90–102 psi, nose 68–80 psi |
| Cabin differential | 8.25 psi maximum controlled |

### 1.2 Weights used by the simulation

| | lb |
|---|---|
| Basic weight, no crew (estimate) | 11,000 |
| Maximum zero-fuel weight | 12,500 |
| Maximum take-off weight | 20,500 |
| Maximum ramp weight | 20,800 |
| Normal maximum landing weight | 17,500 |
| Emergency maximum landing weight | 20,500 |
| Maximum fuel | 8,200 |

The basic weight is an estimate; the Pilot's Notes do not quote one. Crew and equipment (X-Plane's *payload* slider) may therefore total up to 1,500 lb.

---

## 2. Limitations

### 2.1 Speeds

| | IAS (knots) | Mach |
|---|---|---|
| Maximum speed | 297 | 0.735 |
| With airbrakes out | 297 | 0.735 |
| Flaps TAKE-OFF (15°), extending or extended | 210 | — |
| Flaps APPROACH (25°) | 160 | — |
| Flaps LANDING (50°) | 145 | — |
| Undercarriage, operating or down | 210 | — |
| Turbulence | 190–220 | 0.63 |
| Windscreen heating failed, below 6,000 ft | 220 | — |

Minimum speed in general flying: the stall warning up to 25,000 ft; 165 knots above 25,000 ft.

### 2.2 Manoeuvre

Maximum accelerometer reading 2.0 g; 1.5 g with aileron applied; in either case not beyond the onset of stall warning or buffet. Aerobatics and spinning are prohibited. Intentional stalling is prohibited except clean, in straight flight at idling RPM, between 16,000 and 20,000 ft, recovering at the first sign of the stall.

### 2.3 Engines — Viper Mk 301

| Condition | RPM % | JPT max °C | Time limit |
|---|---|---|---|
| Maximum | 100 | 690 | 5 minutes |
| Intermediate | 100 | 665 | 35 minutes |
| Maximum continuous | 96 | 630 | Unrestricted |
| Ground idling | 40–41 | 610 | — |
| Overspeed | 103 | — | 20 seconds, overshoot and emergency only |
| Starting | — | 800 | Close the HP cock if JPT rises rapidly towards this |

Oil temperature maximum 125°C. Oil pressure normally 27–38 psi; at least 7 psi at idle after starting; 5 psi minimum to complete a flight. An engine-driven fuel pump may run without its LP booster pump for no more than one minute at a time.

### 2.4 Other

- Centre of gravity: 2.7 in forward to 9.0 in aft of datum with the undercarriage down; 4.5 in forward permitted in flight with it up.
- Fuel out-of-balance between tanks: not more than 500 lb in flight.
- Cross-wind component for take-off and landing: 25 knots recommended maximum.
- Airbrakes must not be opened in flight with flaps down. They may be opened on the runway.
- Instrument approach minima: manual ILS 250 ft AGL.
- Maximum persons on board: six.
- Cleared to a ground-level shade temperature of +45°C.

---

## 3. Flight deck

![View from the 1st pilot's seat](img/cockpit-view.png)

*View from the 1st pilot's seat as rendered from the generated model. Needles are shown in their rest position.*

The flight deck has five working panels. The diagrams below are produced from the same data that builds the cockpit, so the numbers always match the aircraft. Pointers are not drawn on the diagrams, and the artificial-horizon and compass openings appear blank because their moving cards are separate parts.

**Windows.** The windscreen and side windows follow the three-view in the Pilot's Notes (Leading Particulars), checked against the brochure photograph. There are six windows: two large forward panes either side of a slim centre post, each wrapping round the corner to a slim pillar at the end of the glareshield. Each side then has a direct-vision panel, a parallelogram whose forward edge follows the corner pillar, and a small upright rear window. Each is its own opening with well-rounded corners, framed apart, as in the Main Dimensions side view. The two forward panes are flat and meet at the straight centre post in a V, seen from above; the nose is faired into them. The centre post and corner pillars are straight bars, as in the photographs. The rain glass, the wipers' swept area and the outside paint all come from the same outline. The instrument panel and glareshield sit low in that glazing, as in the photographs, and the pilot's eye point is about 0.55 ft above the glareshield ahead, about 13° over the nose. Instrument sizes are the photographs' outer bezels; `tools/check_layout.py` checks that none overlap or leave the panel.

**Scan view.** From the seat, the flight instruments and the windscreen don't fit on one monitor at once, as in the aircraft. Bind **hs125/view/scan_toggle** to a key or joystick button (X-Plane: Settings → Keyboard or Joystick, search "scan"). It changes to a view looking 22° down with an 80° field of view, so the instruments and the lower half of the windscreen show together. Press it again to return to the view you had. It works only in the 3D cockpit. Your field of view is put back when you leave the scan view, change to an outside view or unload the aircraft, so other aircraft keep your setting.

**Flight reference cards.** The check-list cards (also printable: `docs/checklists.pdf`) hang by the clipboard's bulldog clip from the port windscreen strut, under the coaming's end, swung up to face you. They're A5, as printed. While they're out they cover the battery selector and the left edge of your panel; stow them when you need those.
- **Turning the cards:** click the card's right half for the next card, its left half for the previous one. You can also bind **hs125/card/next** and **hs125/card/prev**.
- **Stowing:** clicking the clip stows the board; click the pocket on the sill beside them, where the cards' edges then show, or use **hs125/card/stow**, to bring it back.
- **Live speeds:** the strip at the foot of every card is pencilled in with the speeds for the aircraft's actual weight, interpolated from card 10:
  - VR and V2 for take-off flap 15°, the setting the Pilot's Notes recommend (card 10 prints the flap 0° speeds as well);
  - approach, target and maximum threshold speeds;
  - en-route climb speeds for two engines and one.

**Fittings.**
- **Lettering:** every legend is engraved in a monoline face (the period pantograph style, from the roof panel photograph). Switch and lamp legends are in mixed case.
- **Instruments:** each has a black bezel and glass. The roof panel's gauges are recessed behind its face, with solid red warning sectors.
- **Magnetic indicators:** venetian-blind units standing about 8 mm proud, in black housings with clear windows. Their slats turn together to show each state; the off state is black and white diagonal stripes.
- **Toggle switches:** they pivot inside their bodies and swing through slots. The tips are bulbous, cream on the roof panel.

**Default view.** Pressing **w** (*Go to default view*) pitches the view 12° down, so the lower instruments are in sight. Change `VIEW_PITCH` in the panel script to adjust it.

**Control columns.** Click a column's floor boot to hide that yoke, so it doesn't block the panel. Click the boot again to bring it back.

**Footwell.** Under the instrument panel is an open footwell. In it, each pilot's rudder pedals slide fore and aft with the rudder and tip forward with toe-brake pressure.

**Battery selector.** This is the black walking-cane lever on the dark half-disc, on the moulding left of the 1st pilot's instrument panel.
- **Use:** drag it up for INT START, or down through NORMAL to EMERG.  Or click a legend on the half-disc (INT START, NORMAL or EMERG) and the lever moves there.
- **Movement:** between positions it pulls out of the gate on the disc's rim, turns 90°, swings, turns back and drops into the gate.
- **Small panel below:** the Standby Relay.  The INT START AVAILABLE light is on the small sloping panel at the front of the port console (section 3.10).

**Undercarriage.**
- **Operating lever:** the lever with the white wheel-shaped knob, right of the engine group (Fig C item 20). It runs UP and DOWN in its slot.
- **Override lever:** the dark override lever beside it (item 18) must be down before the operating lever will come up on the ground.

**POWER LOSS indicators.** These are the third row of the engine group (Fig C item 33).
- **What they read:** each is a pressure gauge connected to a pitot head in its own engine's jet pipe, so it rises steeply with power. It needs no electrical supply.
- **How to use them:** with both engines set to the same power the two should read alike. A lower reading means that engine has lost power (PN Pt I Ch 4).

**Windows.** Inside, every window has a dark frame with a ring of bolt heads, and a wide frame separates the two forward panes.

**Air vents.** At each end of the glareshield is a white eyeball vent. Click it to twist it open or shut, and drag across its bezel to swivel it.

**Radio console.** The radio console (Fig G) is a panel tilted back to about 75°, as wide as the centre panel. It runs from below the centre panel's lights down to the pedestal.
- **Left side:** the SEP 2C auto-pilot is in the top left quarter. Below it are the VHF controller, the VOR controller, and ADF 1 and ADF 2 (on the real aircraft these two are at the navigators' station). Each controller has a concentric tuning knob (outer ring coarse, centre fine) and a VOL knob. At the foot is the radio switch panel (Fig G item 1): the **I/C** master, the **MKR** HI/OFF/LO and the **IFF** master switches, with the square **VERT GYRO** light beside it (item 2), which is also the PUSH FAST ERECTION button.
- **Right side:** the Decca flight log controller, the UHF controller, the Mk 7 compass controller and, at the foot, the HF controller (Fig G item 10). The compass controller carries compass sync and the MARKER switch; the flight control selector is beside the HF controller.
- **UHF** works through X-Plane's COM 2 (section 4.7). **HF and Decca** are drawn but not worked.

**Airspeed indicator.** The long pointer goes round once for each 100 kt, read against the 0–9 outer ring in tens of knots. The short pointer gives the hundreds on the inner scale. For example, short pointer just past 200 and long pointer on 5 is 250 kt.

**Hover text.** Every gauge, light, switch, lever and knob shows a short description when the mouse rests on it, provided *Settings → General → Show instrument instructions in the cockpit* is ticked in X-Plane.

**Using the mouse.** Switches toggle with a click. The throttle and airbrake levers drag. The flap lever steps one notch per drag: pull aft for more flap. The radio knobs turn with the mouse wheel or by click-and-hold either side. HP cocks, LP cocks and the parking brake toggle with a click.

### 3.1 1st pilot's instrument panel

![1st pilot's panel](img/panel-pilot.png)

1. Elapsed-time knob
2. Mk 5A elapsed-time clock
3. EMERGENCY LIGHTS (No 2 battery)
4. AIRWAYS marker light (white): click to test
5. MIDDLE marker light (amber): click to test
6. OUTER marker light (blue): click to test
7. RMS facility switch: single pointer shows VOR or ADF 1
8. RMS course window (VOR radial)
9. RMS facility switch: double pointer shows ADF 2
10. Horizon gyro unit: OFF flag without power; FAST ERECT knob at lower left
11. YAW DAMPER magnetic indicator
12. AUTO-PILOT magnetic indicator
13. Radio magnetic selector (RMS): single pointer VOR or ADF 1, double pointer ADF 2; course window above
14. RMS course knob
15. Machmeter, red mark at 0.735
16. Airspeed indicator (knots), red mark at 297
17. Horizon FAST ERECT knob
18. Altimeter: pointers for 10,000, 1,000 and 100 ft
19. ILS indicator: vertical pointer localiser or VOR course, horizontal pointer glide path
20. Zero reader: fly to keep both pointers central
21. Turn-and-slip indicator
22. Heading repeater, Mk 7A compass system: DG flag in DG mode
23. Climb and descent indicator (1000 ft/min)
24. Auto-pilot remote trim indicator: load on the elevator servo, centre before ENGAGE
25. OXY FLOW magnetic indicator
26. Accelerometer PUSH TO SET
27. Accelerometer, -2 to +5 g, with maximum and minimum pointers
28. No 1 oil temperature (C), maximum 125
29. COMPASS magnetic indicator
30. No 1 oil pressure (psi), normal 27-38
31. No 2 oil pressure (psi), normal 27-38
32. SBY BRK L magnetic indicator
33. SBY BRK R magnetic indicator
34. FLOW 1 magnetic indicator
35. FLOW 2 magnetic indicator
36. No 2 oil temperature (C), maximum 125
37. Hydraulic SUPPLY (long pointer) and BRAKES (short pointers) pressure, x1000 psi

Every round instrument sits behind the panel in a black bezel with four mounting screws. The legends are white on the grey panels, as in the aircraft. Toggle switches pivot inside their bodies, about 20 mm behind the panel, so each lever swings through a short slot rather than hinging on the surface.

### 3.2 Centre instrument panel

![Centre panel](img/panel-centre.png)

1. No 1 engine RPM (%): idle 40-41, maximum 100
2. No 2 engine RPM (%): idle 40-41, maximum 100
3. Flap position (degrees): 15 take-off, 25 approach, 50 landing, 73 with airbrake DUMP
4. Zero reader PITCH control
5. Zero reader ALT: hold the present height
6. Zero reader selector (FLT INST / INBOUND / GLIDE PATH)
7. No 1 jet pipe temperature (x100 C): 690 max, 630 continuous
8. No 2 jet pipe temperature (x100 C): 690 max, 630 continuous
9. Undercarriage unlocked (red)
10. Undercarriage locked down (green)
11. Undercarriage unlocked (red)
12. Undercarriage locked down (green)
13. Undercarriage unlocked (red)
14. Undercarriage locked down (green)
15. ALTER HEADING button (hold 2 s)
16. Heading selector: set the heading pointer with the knob, hold ALTER HEADING 2 s to turn onto it
17. SET HEADING knob
18. No 1 POWER LOSS indicator: jet-pipe pressure; compare with No 2 at the same power
19. No 2 POWER LOSS indicator: jet-pipe pressure; compare with No 1 at the same power
20. L magnetic indicator
21. R magnetic indicator
22. STBY HYD accumulator low pressure light
23. R/BAY HOT: rear equipment bay overheat; click and hold to test light (red)
24. IN DUCT HOT warning light
25. TURB 1 HOT light (red)
26. OIL 1 LP light (red)
27. W/S DEMIST / FOOT WARM: where the warm air goes
28. OIL 2 LP light (red)
29. TURB 2 HOT light (red)
30. Pressure DOOR OPEN warning light: the entry door is not shut
31. CABIN ALT warning light: cabin above 10,000 ft
32. HORN ISOLATE: silences the cabin altitude horn

The layout follows the Dominie photographs rather than the Pilot's Notes (Pt V Fig C): there is no Decca flight log, so the instrument block sits directly under the CAGS panel, the engine gauges in a yellow surround, and the auto-pilot control panel and radio stack run down below it (section 3.6). The real panel also has an undercarriage override lever, which is not modelled.

Above the centre panel, set into the face of the glareshield, is the CAGS and FIRE panel (section 3.8).

### 3.3 Co-pilot's instrument panel

![Co-pilot's panel](img/panel-copilot.png)

1. LP PUMP 1 switch (OFF / ON)
2. FUEL DE-ICE switch (AUTO / OFF / MANUAL)
3. LP PUMP 2 switch (OFF / ON)
4. FUEL GONE LB counter
5. FUEL GONE reset button
6. FUEL TRANSFER magnetic indicator
7. FUEL TEMP: fuel in the port feed line (C)
8. Outside air temperature (C)
9. No 1 engine fuel flow, x1000 lb/h
10. No 2 engine fuel flow, x1000 lb/h
11. Airspeed indicator (knots)
12. Artificial horizon
13. Altimeter
14. Port tank fuel contents (lb x1000)
15. Starboard tank fuel contents (lb x1000)
16. Turn-and-slip indicator (co-pilot)
17. FUEL 1 LP light (amber)
18. FILTER ICE 1 light (amber; press to test)
19. FILTER ICE 2 light (amber; press to test)
20. FUEL 2 LP light (amber)
21. Machmeter (co-pilot)
22. Compass heading repeater (magnetic)
23. Climb and descent indicator (1000 ft/min)
24. AIR L magnetic indicator
25. AIR R magnetic indicator
26. OXY FLOW magnetic indicator
27. AIR CONDITIONING selector: cabin temperature, 16 to 27 C
28. CABIN PRES CONTROLLER: selected cabin height
29. CABIN RATE OF CLIMB indicator (x1000 ft/min)
30. CABIN PRES differential gauge (psi), maximum 8.25
31. CABIN HEIGHT altimeter (x1000 ft)
32. CABIN TEMP indicator
33. CABIN PRES CONTROLLER knob

**Fuel temperature and filter icing** (PN Pt I Ch 2 paras 12-14). The FUEL TEMP gauge reads the fuel in the port feed line; it needs DC, and its pointer lies at the bottom stop without it. In flight the fuel in the wings slowly cools toward the total air temperature (about 40 minutes to settle). Below 0 C, water in the fuel freezes on each engine's LP filter. When a filter is about 60% blocked its pressure switch lights FILTER ICE. With FUEL DE-ICE at AUTO, the methanol pump then runs until the ice clears and the light goes out, a few minutes later. MANUAL runs a pump continuously, and empties the tank in about 25 minutes. The 1-gallon methanol tank is shared with the windscreen handpump. On AUTO it lasts about 3-4 hours in steady icing. Pressing a FILTER ICE light tests it, and on AUTO also runs the pump. Leave the switch at AUTO. A fully blocked filter has no effect on the engine here; the Pilot's Notes don't describe one. The icing and methanol rates are estimates.

### 3.4 Roof panel

![Roof panel](img/panel-roof.png)

The layout follows the photograph of XS709's roof panel, section by section: LIGHTS, ELECTRICAL POWER with AC SUPPLIES, ENG START with SCREEN HEAT, ICE PROTECTION, TEST with INSTRUMENTS and the auto-pilot masters, WIPERS, and PRESS & AIR COND.

As in the photograph, some switches are ganged. Each of the T & S and HORIZON switches is one of a pair joined by a black bar across the lever tips, and the auto-pilot master switches are joined by a yellow-and-black striped bar, so that they move together. The warning and indicator lights here and on the panels are domed, faceted lenses in black bezels. They look dull when off and glow when lit.

1. BATTERY switch (OFF / ON)
2. GEN 1 switch (TRIP / CLOSE)
3. Busbar voltmeter: 27-29 V with a generator on line
4. GEN 2 switch (TRIP / CLOSE)
5. BUS NOT TIED light: no generator linking the busbars
6. STARTER SELECTED light (green)
7. START: press once to begin the 25 second starting cycle
8. STARTER OPERATING light (amber)
9. Airframe de-icing fluid contents (2.75 gal, about an hour)
10. WING and TAIL fluid de-icing pump
11. PITOT MASTS switch (OFF / ON)
12. ICE IND LIGHT / off / HEAT (HEAT spring-loaded)
13. FIRE 1 TEST switch (hold)
14. FIRE 2 TEST switch (hold)
15. STALL 1 TEST switch (hold)
16. STALL 2 TEST switch (hold)
17. MACH/ASI TEST switch (hold)
18. AIR VALVES L: engine bleed to the cabin
19. AIR VALVES R: engine bleed to the cabin
20. WING switch (OFF / ON)
21. CABIN ST'BY switch (OFF / ON)
22. STORM: instrument lighting full bright
23. O/HT light (amber)
24. GEN 1 FAIL light (amber)
25. No 1 generator ammeter
26. BUS LOW VOLTS light (amber)
27. GEN 2 FAIL light (amber)
28. No 2 generator ammeter
29. O/HT light (amber)
30. Engine start selector: ENG 1 / off / ENG 2
31. RELIGHT 1 switch (OFF / ON)
32. RELIGHT 2 switch (OFF / ON)
33. T & S ON / OFF: turn-and-slip indicators
34. COMP ON / OFF: Mk 7A compass system
35.  switch (OFF / ON)
36. Zero reader ZR ON / OFF
37. HORIZON ON / OFF: 1st pilot's horizon gyro
38.  switch (OFF / ON)
39. CABIN ALT AUTO / MANUAL switch
40. CABIN ALT CLIMB / DESCEND switch (spring-loaded)
41. Discharge VALVE CLOSED light
42. L TAXI switch (OFF / ON)
43. NAV switch (OFF / ON)
44. L LANDING switch (OFF / ON)
45. TAXI R switch (OFF / ON)
46. LANDING R switch (OFF / ON)
47. 26 VOLT ADF/VOR-ON switch: AC for the RMI bearing pointers and the auto-pilot roll monitor
48. INV 1 failure light: No 1 inverter not running
49. INV 1 switch (OFF / ON)
50. ESS: essential AC services failed (No 1 inverter); set INV 1 off and No 2 takes them over
51. INV 2 failure light: No 2 inverter not running
52. INV 2 switch (OFF / ON)
53. Ammeters read the generators or the batteries
54. 0-35 AMPS button
55. W/SCREEN HEAT L: left panel
56. W/SCREEN HEAT POWER FAIL: no output from the alternator light (amber)
57. SCREEN OVERHEAT L: panel heating isolated light (amber)
58. W/SCREEN HEAT POWER SUPPLY ON / - / OFF (spring-loaded)
59. W/SCREEN HEAT R: right panel
60. SCREEN OVERHEAT R: panel heating isolated light (amber)
61. L switch (OFF / ON)
62. ENG 1 switch (OFF / ON)
63. R switch (OFF / ON)
64.  magnetic indicator
65. ICE DET switch (the detector also works automatically once airborne)
66.  magnetic indicator
67. ENG 2 switch (OFF / ON)
68. ICE WARN light: ice detected
69. AUTO-PILOT master switch (one of three gang-linked)
70. AUTO-PILOT master switch (one of three gang-linked)
71. WIPERS L PARK (spring-loaded)
72. AUTO-PILOT master switch (one of three gang-linked)
73. WIPERS L FAST / OFF / SLOW
74. AUTO-PILOT master switch, the independent fourth: the safety relay's earth. ON as well as the three before POWER will stay pulled; the gang bar takes it off with them
75. CABIN TEMP AUTO / MANUAL
76. WIPERS R PARK (spring-loaded)
77. CABIN TEMP INCREASE / DECREASE (spring-loaded)
78. WIPERS R FAST / OFF / SLOW

**Dimmer switch panel.** A shallow box hangs under the roof panel's lower edge, centred above the windscreen. Its legends are on the upright face towards you, and the six rotary dimmers are underneath it (diagram below, numbered left to right): CHART (1st pilot's chart lamps), Red and White (the instrument lamps: in the wall mouldings beside each pilot's panel, and under the CAGS panel for the centre panel), ROOF (the roof lamp and the CAGS and pedestal pillar lamps), CONTROLLERS (the radio controllers' lamps) and CHART (co-pilot's chart lamp).

![Dimmer switch panel](img/panel-roofedge.png)

### 3.5 Control pedestal

The control pedestal, as PN Pt V Fig G and the photographs taken between the seats. The radio console's foot rests on the front of its short top. On the top, a throttle plate (a flat sheet, very slightly arched, screwed over a cutout) carries, from port to starboard:
- the airbrake lever, its black bar at the front, right beside throttle 1;
- the two throttles;
- the flaps indicator, a narrow window between throttle 2 and the handbrake;
- the handbrake's grey T-handle.

These levers pivot under the plate, so their knobs follow its arch. The airbrake, the throttles and the handbrake share their forward stop. The airbrake's travel is about 15% longer than a throttle's, and the handbrake's about two-thirds of a throttle's.

Behind the plate the top curves down, on a radius of about 180 mm, into a long slope nearly to the floor. The pedestal narrows on the starboard side towards the back, and bulges out round the rudder trim handwheel on the port side.
- **Top, port:** the RUDDER BIAS override switch, under a red flip-up guard. Click the guard to lift it.
- **The slope:** the flap lever (white knob) to starboard; the two HP cocks beside it in long slots, OPEN at the top and SHUT at the bottom; and at port the trim column: the RUDDER TRIM handwheel with its straight strip indicator, then the AILERON TRIM indicator and its handwheel.
- **Front of the top, port:** the EMERG UC handle, and beside it the auxiliary hydraulic handpump's handle standing in its socket.
- **Foot of the slope:** a rounded housing carrying the LP cocks and the fuel and pressurisation levers (section 3.9).

The diagram is the top and the slope laid flat, from the front of the top (at the top of the diagram) down the slope.

![Pedestal](img/panel-pedestal.png)

1. EMERG UC handle: pull, then use the auxiliary handpump
2. Handbrake lever
3. Airbrake lever
4. Throttle 1 lever
5. Throttle 2 lever
6. RUDDER BIAS ON / OFF (normally guarded ON)
7. Flaps indicator (UP / 15 / 25 / 50)
8. Airbrake DUMP (lift the lever past OPEN)
9. RUDDER TRIM indicator (strip: L - R)
10. RUDDER TRIM handwheel
11. Flaps lever
12. AILERON TRIM indicator (strip: L - R)
13. HP Cock 1 lever
14. HP Cock 2 lever
15. AILERON TRIM handwheel

The trim indicators are strip indicators (PN Pt I Ch 5 paras 3 and 4): a white line on an indicator wheel shows through a narrow window. The AILERON TRIM window runs across the slope above its handwheel. The RUDDER TRIM window is straight too, running across the slope beside its handwheel.

On the real aircraft the ADF controllers are at the student navigators' stations. They are here so that you can tune them.

### 3.6 Radio console

The radio stack, running down the centre instrument panel below the engine instruments as in the Dominie photographs, carries the auto-pilot control panel (PN Pt I Ch 7 fig 1) and the flight control selector.

![Radio console](img/panel-console.png)

1. BEAM (pull on, push off)
2. ENGAGE pushbutton
3. A channel switch (IN / OUT)
4. DAMPER (pull on, push off)
5. E channel switch (IN / OUT)
6. POWER (pull on, push off)
7. GLIDE (pull on, push off)
8. BANK control (centre detent)
9. HEIGHT (pull on, push off)
10. PITCH control (DOWN forward, UP aft; two rates)

The control panel is a unit standing proud of the console, as drawn in PN Pt I Ch 7 Fig 1. It has a raised rim and a round mounting lug with a screw at each corner. The pull switches are large plain cylinders with a bar across a dished face. The ENGAGE button sits in a deep bezel, and the channel switches on knurled ring nuts. The PITCH rocker lies across a landscape frame, DOWN forward and UP aft, and the BANK control is a pointer knob over a scale. The four small knurled knobs in their collars, IAS among them, are not described in the Pilot's Notes and do nothing in the Dominie. DAMPER, BEAM and GLIDE have magnetic hold-on: until the magnetic indicator shows RDY (the masters on, an inverter running, POWER pulled and about 60 seconds), DAMPER and BEAM spring back in when pulled. The pull knobs stand proud of the panel when on. The cut-out buttons are the red buttons on top of the outboard horn of each control column.

**Radio console, left column: radio controllers and radio switch panel**

![Radio console, left column: radio controllers and radio switch panel](img/panel-rleft.png)

1. VHF controller: tuning knob (outer coarse, inner fine)
2. VOR controller: tuning knob (outer coarse, inner fine)
3. ADF 1 controller: tuning knob (outer coarse, inner fine)
4. ADF 2 controller: tuning knob (outer coarse, inner fine)
5. I/C switch (ON / OFF)
6. MKR switch (HI / OFF / LO)
7. IFF switch (ON / OFF)
8. VERT GYRO light / PUSH FAST ERECTION: steady while erecting, flashing when erect

**Radio console, right column: Decca, UHF, compass and HF controllers**

![Radio console, right column: Decca, UHF, compass and HF controllers](img/panel-rright.png)

1. Decca flight log controller (not worked)
2. UHF MANUAL frequency knob, hundreds (window above)
3. UHF MANUAL frequency knob, tens (window above)
4. UHF MANUAL frequency knob, units (window above)
5. UHF MANUAL frequency knob, tenths (window above)
6. UHF CHAN selector: 1-18 presets, G, M
7. UHF VOL
8. UHF function switch: OFF / T/R / T/R+G / ADF
9. Compass synchronisation L pushbutton
10. Compass synchronisation pointer: press L or R to centre it
11. Compass synchronisation R pushbutton
12. HF frequency knob 1 (not worked)
13. HF function switch (not worked)
14. HF frequency knob 2 (not worked)
15. HF frequency knob 3 (not worked)
16. HF RF SENS (not worked)
17. HF frequency knob 4 (not worked)
18. Flight control selector (TRUE / MAG / MAG VOR / MAG ILS)

### 3.7 Co-pilot's side console

The starboard console has the same shape as the port one (section 3.10).  Its controls are placed as in PN Pt V Fig F, from front to rear:
- **Front panel:** the small sloping panel at its front, with the INLET DUCT temperature gauge, the AIRFRAME DE-ICE time switch and the FAN ON switch (items 1-3).
- **Station box:** the co-pilot's station box on the down-slope (item 4).  It is not worked: the co-pilot is not modelled.
- **IFF controller and coder:** aft of the station box (items 5 and 6; PN Pt I Ch 14 para 7).
- **Cup holder:** where the top flattens (item 7).
- **Switch plate:** carries the co-pilot's oxygen pressure gauge. (The regulator's own levers are on its box behind the seat, and the DUMP VALVE lever is beside the seat: PN Pt I Chs 9 and 10.)
- **Chart stowage:** behind the switch plate (item 8).

Each diagram below is drawn looking down on its panel, forward at the top.

![Front panel](img/panel-sidef.png)

1. INLET AIR duct temperature (IN DUCT HOT above 95 C)
2. AIRFRAME DE-ICE time switch (0-8 min: runs the pump to prime it)
3. Punkah louvre FAN

![IFF controller and coder](img/panel-sidei.png)

1. IFF controller left switch (OFF / STD BY / NORM)
2. IFF controller right switch (OUT / MODE 2 / EMERG)
3. MODE 3 switch (OUT / MODE 3)
4. I/P switch (spring-loaded)
5. Coder: Mode 3 code wheels (click above or below a digit)

![Switch plate](img/panel-side.png)

1. Co-pilot's oxygen regulator pressure (150-210 psi when on)

### 3.8 FIRE panel

The CAGS and FIRE panel, the face of the glareshield's centre section above the centre instrument panel (PN Pt I Ch 12 para 1; Pt V Fig C).

The panel stands on the glareshield's bare metal, and the vinyl roll tapers into its ends.  The plate behind the fire controls is red.  Each extinguisher selector has a hinged guard with yellow and black stripes.  Click the guard to lift it before moving the selector.  Click it again to close it; it closes only with the selector at OFF.

![FIRE panel](img/panel-fire.png)

1. CAGS attention light (click to cancel)
2. ENG 1 FIRE warning light
3. Engine 1 fire BELL ISOLATE switch
4. Engine 1 extinguisher selector (SHOT 1 / OFF / SHOT 2)
5. Extinguisher bottle 1 FIRED indicator light (amber)
6. FIRE panel lamp
7. Extinguisher bottle 2 FIRED indicator light (amber)
8. Engine 2 extinguisher selector (SHOT 1 / OFF / SHOT 2)
9. Engine 2 fire BELL ISOLATE switch
10. ENG 2 FIRE warning light
11. CAGS attention light (click to cancel)

### 3.9 Pedestal: elevator trim and the LP cocks' housing

**Elevator trim.** The elevator trim handwheel (PN Pt I Ch 5 para 2; Pt V Fig G item 25) is a chunky three-spoke casting, inset beside the pedestal's port side by your right knee, with its rim standing a little above the top. Drag it fore and aft, or use the mouse wheel over it. Its indicator sits on the top directly above the wheel's axle, in a long narrow window running fore and aft in a small curved housing. A white line on the indicator wheel behind it sits at the forward end (NOSE DN) at full nose-down trim and at the aft end (NOSE UP) at full nose-up, with 0 marked between.

**The foot of the slope.** At the bottom of the slope, a rounded housing (a quarter-cylinder, its curve facing aft and up) carries, read from the seats:
- the PRESSN O'RIDE lever, at port;
- the X-FEED/TRANSFER lever;
- the two LP cocks, each swinging round the housing's curve: OPEN up, SHUT down and aft.

Beside the housing, on the pedestal's aft face, is the FUEL TRANSFER magnetic indicator. In the Pilot's Notes it is on the co-pilot's panel (Pt V Fig D item 12).

![Pedestal, LP cocks' housing](img/panel-plp.png)

1. PRESSN O'RIDE lever: down shuts the cabin discharge valve mechanically (normally wire-locked up)
2. X-FEED/TRANSFER lever (OFF / X-FEED / TRANSFER)
3. LP Cock 1 lever
4. LP Cock 2 lever

### 3.10 1st pilot's port console

A shelf by the left seat (PN Pt I Ch 1 para 4; Pt V Fig E).  The diagram is drawn looking outboard, forward to the right.

Its top follows Fig E:
- **Aft half:** flat, carrying this switch plate and, behind it, a recess for a folded chart.
- **Next third:** slopes down going forward.  The large nosewheel steering handwheel sits on a raised housing whose face tilts aft at about 60°; in the simulator you steer with the rudder pedals or a tiller axis.  Forward of it, on the slope, is the 1st pilot's intercom station box (Fig E item 7).
- **Front:** slopes up again, carrying the oxygen pressure gauge (outboard; Fig E item 8, 150–210 psi when the regulator is on) and the OXYGEN CONTENTS gauge (inboard; item 9, the LOX pack, 0 to FULL).  It then meets the small sloping panel at the front (Fig E items 10–13):

![Front panel](img/panel-portf.png)

1. CRASH SERVICES: inertia switches have tripped the generators light (amber)
2. Crash services ISOLATE: lets the generators be closed again
3. INT START AVAILABLE light
4. Punkah louvre FAN

![Port console](img/panel-port.png)

1. Windscreen methanol de-icing handpump

The oxygen regulators stand on the rear bulkhead behind each seat, facing forward, with their mask hoses and mic/tel leads.  There is a cup holder on each console.

The E2B standby compass hangs on a bracket under the dimmer box, at the top of the windscreen between the WHITE and ROOF knobs. It is a liquid-filled bowl with a floating ball card, read against a lubber line. Read from behind, the headings run right to left, so a heading of 030 appears to the left of N.


### 3.11 Controls that were on the aft roof panel

Earlier versions had an invented panel aft of the roof panel. Its controls are now where the Pilot's Notes put them:

- **GEN 1 and GEN 2 O/HT lights** (amber; generator at 200°C, press to test, section 4.20): on the roof panel under each GEN switch (Fig H items 5 and 15). On XS709 these positions are blanked with pale discs.
- **Zero reader switch:** on the roof panel, beside the COMPASS switch (Fig H item 27).
- **Rudder bias override switch:** on the pedestal (Fig G item 23), normally guarded ON (section 4.4).
- **FAN ON switches:** one on each side console (Fig E item 10, Fig F item 1).
- **INLET DUCT temperature gauge** (°C, red mark at 95): on the starboard console (Fig F item 2).
- **Not modelled:**
  - EMERG AIR PULL is at the student navigator's console (PN Pt I Ch 10 para 2), outside the modelled cockpit.
  - The PANEL lights switch isn't on the aircraft. The radio controllers' lighting is worked by the CONTROLLERS dimmer on the roof panel's lip.

---

## 4. Systems

Each section says first how the real aircraft works, then exactly what the simulation does.

### 4.1 Electrical system

**Real aircraft.** Each engine drives a 9 kW, 28 volt starter-generator feeding two tied DC busbars: PE (essential services) and PS (general services). Two main batteries and a small third battery for ignition are controlled by a BATTERY switch and a three-position battery selector lever. Two inverters supply 115 volt AC for the flight instruments and radio.

**Simulation.**

```
   No 1 ENGINE                                   No 2 ENGINE
        │                                             │
  ┌─────┴─────┐                                 ┌─────┴─────┐
  │ STARTER-  │                                 │ STARTER-  │
  │ GENERATOR │                                 │ GENERATOR │
  └─────┬─────┘                                 └─────┬─────┘
   (AMPS 1)                                      (AMPS 2)
        │                                             │
   GEN 1 switch                                  GEN 2 switch
   CLOSE / TRIP ──► GEN 1 FAIL             GEN 2 FAIL ◄── CLOSE / TRIP
        │                                             │
        └──────────────────┬──────────────────────────┘
                           │
   BATTERY ── BATTERY ─────┤ DC BUSBAR ── (VOLTS) ── BUS LOW VOLTS below 25 V
              switch       │
            ┌──────────────┼───────────────┬───────────────┐
            │              │               │               │
         INV 1          INV 2        lamps, pumps,     starter and
        switch          switch      radio, lighting     igniters
```

- One busbar is modelled. All warning lights, booster pumps and the starter need it above 18 volts; with the battery off the cockpit is dead.
- A GEN FAIL light is on whenever that generator's switch is at TRIP or its engine is below about 35% RPM. Expect both on before start and each to go out as its engine reaches idle with the switch at CLOSE.
- BUS LOW VOLTS lights below 25 volts, which is normal on battery alone.
- The inverter switches operate X-Plane's inverters; leave both ON in flight.
- **INV 1, ESS and INV 2** failure lights (roof, AC SUPPLIES; PN Pt I Ch 1 paras 21-22) show an inverter not running (switched off, no busbar, or failed in X-Plane's failures). No 1 feeds the essential AC busbars: if it fails, INV 1 and ESS light with the CAGS. Switch INV 1 OFF and No 2 takes the essential busbars over: ESS goes out, INV 1 stays on.
- **Battery selector lever** (port console), as PN Pt I Ch 1 para 5:
  - **INT START** puts the two batteries in series for the starter and lights INT START AVAILABLE. In the simulation the starter only turns the engine with the lever at INT START, or with ground power connected. Without either, the starting cycle runs but the engine does not turn.
  - **NORMAL** is the flight position.
  - **EMERG** connects No 1 battery to the essential services when both generators have failed. In the simulation it behaves as NORMAL: there is only one busbar, fed by X-Plane's battery.
- **Ammeters:** with the AMMETERS switch (aft roof panel) at BATT they show the batteries' charge, half each. Hold 0-35 AMPS to read small currents on an expanded scale.
- **BUS NOT TIED** lights when no generator is on line to link the busbars, or the battery selector is away from NORMAL.
- **Ground power:** X-Plane's ground power unit (ground services menu, or the `sim/electrical/GPU_toggle` command) feeds the busbar and the starter, with the selector at NORMAL.

### 4.2 Fuel system

**Real aircraft.** Each wing is an integral tank feeding its own engine through an LP cock, a booster pump and the engine's HP cock. A cross-feed and transfer cock lets either pump feed both engines or move fuel between wings.

**Simulation.**

```
      PORT WING TANK                         STARBOARD WING TANK
      about 4,100 lb                           about 4,100 lb
      (contents gauge 10)                      (contents gauge 11)
            │                                        │
       LP PUMP 1 ── off or no volts ─► FUEL 1    LP PUMP 2 ─► FUEL 2
            │                         LOW PRESS      │       LOW PRESS
       LP COCK 1                                 LP COCK 2
            │                                        │
       HP COCK 1                                 HP COCK 2
            │                                        │
       No 1 ENGINE                               No 2 ENGINE
```

- An engine receives fuel only when both its LP cock and its HP cock are open. Closing the HP cock is the normal way to stop an engine.
- A FUEL LOW PRESS light comes on when that side's LP pump is off, its LP cock is shut, or the busbar is dead. The engine keeps running on suction; the one-minute limit in 2.3 is yours to observe, as nothing fails if you exceed it.
- **X-FEED/TRANSFER lever** (pedestal, X-shaped knob):
  - At **X-FEED** the cross-feed cock opens, so either booster pump can feed both engines. Use it after a booster pump failure.
  - At **TRANSFER** the transfer cock opens too, and the FUEL TRANSFER indicator shows OPEN. With only one booster pump running, fuel is drawn from the other wing into the tank with the running pump, at about 1,000 lb/h (an estimate). To move fuel to the low side, switch off the pump on the high side.
  - Keep the tanks within 500 lb of each other.
- **Fuel flow** indicators (0–4 × 1,000 lb/h) and the **FUEL GONE LB** counter, on the co-pilot's panel, work from No 2 inverter. Without it the pointers fall to zero and the counter stops. The counter shows fuel used in tens of pounds since it was last reset; press RESET to zero it, normally at the start of the take-off.

### 4.3 Engine starting

**Real aircraft.** Starting is automatic. With the selector at the engine required, the START switch is held for two seconds; a time-delay switch then runs the starter, brings in the igniters and primer, and ends the cycle after 25 seconds. An overspeed relay drops the starter off as the engine accelerates.

**Simulation.** The cycle is the same, except that a single click of START stands in for the two-second hold.

```
 seconds   0    0.5        2                                         25
           │     │         │                                          │
 START ────┘ pressed (ENG selector at 1 or 2, busbar live)
 STARTER OPERATING light   ├──────────────────────────────────────────┤ out
 Starter motor             ├───────────────┤ drops out as RPM passes about 35%
 Igniters and primer                 ├────────────────────────────────┤
 Engine                              light-up near 12% ──► idle 40–41%
```

- The engine lights only if the HP cock and LP cock are open.
- The RELIGHT switches energise the igniters directly for as long as they are on and light STARTER OPERATING. They are not spring-loaded: switch them off after use.
- The starter drops out at about 38% RPM; this figure is an estimate.
- **Idle governing.** The fuel control unit holds ground idle at 40–41% with the throttle closed. The simulation does this with a governor that trims the idle fuel during the first idle after loading; expect RPM to settle over the first 20–30 seconds. In flight the closed-throttle RPM rises with height, from about 41% near the ground to about 65% at 25,000 ft, as the fuel control's minimum-flow stop does on the real engine; the exact figures are estimates matched to the book's descent rate.
- **JPT.** The jet pipe temperature gauges show a modelled temperature calculated from fuel flow and RPM, calibrated to 690°C at 100% RPM. X-Plane's own exhaust temperature is not used because it does not match the Viper.

### 4.4 Flying controls, flaps and airbrakes

The primary controls are manual. Flaps are double-slotted with four positions: UP, TAKE-OFF 15°, APPROACH 25°, LANDING 50°. Airbrakes open above and below each wing ahead of the flaps and may be set anywhere between SHUT and OPEN.

**Trim.** The ELEVATOR TRIM and AILERON TRIM handwheels are on the port side of the pedestal, and RUDDER TRIM on top of it, each with its indicator. Wheels and indicators show the trim however it was set, so your joystick or keyboard trim commands still work and the wheels turn with them.

**Stall warning.** A stick shaker shakes both control columns as the stall approaches; it uses X-Plane's stall warning, which comes on at about 12° angle of attack. Either STALL TEST switch on the roof runs it.

**Airbrake DUMP** (PN Pt I Ch 5 para 6(b)). With LANDING flap set and the airbrake lever at OPEN, lifting the lever to DUMP lowers the flaps from 50° to 73° for the landing run. The flap indicator and the flaps outside show the extra travel, which takes about 4 seconds. In the simulation DUMP adds drag and takes away lift (estimates: drag coefficient +0.08, lift coefficient −0.35), putting the weight on the wheels for braking. Moving the airbrake lever forward cancels it. Use it only on the ground.

**Rudder bias** (PN Pt I Ch 5 para 4(c)). A pneumatic strut, fed with bleed air from both engines, moves the rudder against any difference in engine thrust, which eases the foot load after an engine failure. The RUDDER BIAS switch on the roof is normally guarded ON; OFF isolates the system. In the simulation the bias is a yaw moment opposing 70% of the yaw from the thrust difference (an estimate). It needs the busbar and either engine running, and works whatever the rudder pedals are doing. You will still need some rudder or bank to hold the heading on one engine.

### 4.5 Undercarriage and brakes

The nosewheel retracts forward and the twin mainwheels retract inward. Three green lights show locked down; red lights show a leg unlocked or in transit; no lights show locked up. Toe brakes are X-Plane's own; the handbrake is described in 4.13. Nosewheel steering follows the rudder pedals (the real aircraft has a separate handwheel).

### 4.6 Central attention-getting system

Two red lights at the top of the centre panel flash whenever a new warning appears among: GEN 1 FAIL, GEN 2 FAIL, BUS LOW VOLTS, FUEL 1 or 2 LOW PRESS, OIL 1 or 2 LOW PRESS. Click either light to cancel; the individual warning stays on until its cause is cleared, and any further warning starts the flashing again.

### 4.7 Flight instruments and radio

- **Altimeter pressure setting:** each altimeter has a knurled setting knob at the lower left of its case. Each click or scroll step changes the setting by 1 mb, and the setting shows in the MB window below the altimeter's centre. Set QFE for circuits, QNH en route, or 1013 for flight levels. X-Plane's own barometer commands work too. On the 1st pilot's altimeter, the drums above the centre show the thousands; read the hundreds from the pointer.
- The 1st pilot's heading repeater and the RMS card are driven by the Mk 7A compass system (section 4.17); the co-pilot's repeater by X-Plane's own gyro.

**Real aircraft** (PN Pt I Ch 14). An AD 260 VOR/ILS receiver with marker receiver, two ADFs (ARI 5877) and an IFF Mk 10 with SIF serve the pilots. Decca, Doppler, the ground position indicators and the air search radar are for the student navigators. The radio magnetic selector (RMS) on the 1st pilot's panel combines the RMI with a course selector. Its two facility switches put either the VOR or ADF 1 on the single-barred pointer, and ADF 2 on the double-barred pointer. The bearing pointers need No 1 inverter and the roof 26 VOLT ADF/VOR-ON switch.

**Simulation:**

- **VOR/ILS:** switch on with the VOL-OFF cap on the FINE knob of the VOR/ILS counter (it needs only the DC busbar). Tune with the COARSE and FINE knobs.
- **VOR:** set the radial in the RMS course window with the CRS knob below the RMS. The ILS indicator's vertical pointer shows deviation from it. With the facility switch at VOR, the single RMS pointer shows the bearing to the station.
- **ILS:** the vertical pointer shows localiser and the horizontal pointer glide path. The glide-path pointer moves up when you are below the glide path.
- **ADF 1 and ADF 2:** switch on with the cap on each FINE knob and tune. The bearings show on the RMS: ADF 1 on the single pointer with the facility switch at ADF 1, ADF 2 on the double pointer with its switch on. Without No 1 inverter and the 26 VOLT ADF/VOR-ON switch the pointers park at 90°.
- **Marker:** MKR switch on the radio switch panel, at the foot of the radio console's left column: HI and LO set X-Plane's marker sensitivity, and OFF silences the receiver. The three lights under the ILS indicator show AIRWAYS (X-Plane's inner or fan marker), MIDDLE and OUTER. Click any of them to test all three. The marker tones are heard with the switch at HI or LO and MKR selected on the station box.
- **Station box** (PN Pt I Ch 13 para 3; section 3.12). What you hear, and on what you transmit:

  | Push-switch | You hear |
  |---|---|
  | VHF | X-Plane's COM 1: ATC and other traffic |
  | VOR | NAV 1's Morse ident (VOR or ILS), on 1020 Hz |
  | ADF 1, ADF 2 | Each ADF's NDB ident, on 400 Hz (EST) |
  | MKR | The marker tones |
  | UHF | X-Plane's COM 2, through the UHF controller (below) |
  | HF, IC | Nothing: there is no HF radio or crew intercom here |

  - X-Plane plays no idents for an aircraft with its own sound bank, so the aircraft keys them itself. It keys NAV 1's ident from X-Plane's own data. For each ADF it uses the nearest NDB on that frequency, from X-Plane's navigation data (Custom Data first, then the default data), out to twice the beacon's published range (at least 25 nm), as X-Plane's ADFs receive well beyond it. Beyond the published range the ident fades to a third of full volume. Idents repeat about every 10 seconds (ADF 1 every 9, ADF 2 every 11, so that two NDBs on the same tone drift apart), at about 9 words a minute.
  - Each switch's ring sets that service's volume.
  - The station box needs the DC busbar and the **I/C** master switch ON (radio switch panel; PN Pt I Ch 13 para 2: no audio is heard without it).
  - At the start of a flight VHF, VOR and MKR are selected at about two-thirds volume.
  - **TRANSMITTERS:** at VHF you transmit on COM 1, at UHF on COM 2 (and hear it whatever its push-switch). At OFF or HF you can't talk to X-Plane's ATC.
  - The co-pilot's station box and the IC/TRANS switches on the control wheels are not modelled.
- **UHF** (PN Pt I Ch 13 paras 5-8; radio console, right column). The real set (ARC 52) works on 225-400 MHz, outside X-Plane's ATC band, so here it works through X-Plane's **COM 2**:
  - **Function switch:** OFF; T/R on after a 30-second warm-up; T/R+G the same (X-Plane has no guard receiver); ADF does nothing, as in the Pilot's Notes.
  - **CHAN 1-18:** preset channels. Each holds a VHF frequency that COM 2 tunes. They are kept in `uhf_channels.txt` in the aircraft folder (channel, frequency in MHz, a name), which the aircraft writes the first time it loads. Channels 1 and 2 start as Cambridge Tower (125.905) and Approach (120.965); the rest start at 121.5. To set a channel, select it and tune COM 2 in X-Plane, by its radio window or the ATC window: the channel keeps the new frequency. Updating the aircraft keeps the file.
  - **G:** COM 2 on 121.5.
  - **M:** the MANUAL frequency, set on the four knobs (hundreds, tens, units, tenths) and shown in the windows above them: a true UHF frequency, 225.0-399.9 MHz, so COM 2 falls silent.
  - **VOL** with the station box's UHF ring sets the level. Listen with the UHF push-switch, or transmit and listen with TRANSMITTERS at UHF.
  - Needs the DC busbar.
- **HF** (618T-3, PN Pt I Ch 13 para 10): the controller at the foot of the console's right column (four frequency knobs under their window, the function switch, RF SENS) is drawn but not worked.
- **IFF** (controller and coder on the side console, the IFF master switch on the radio switch panel; worked through X-Plane's transponder; needs No 2 inverter):

  | Setting | Transponder |
  |---|---|
  | IFF switch OFF, or left switch OFF | Off |
  | STD BY | Standby |
  | NORM with MODE 3 in | Mode A, replying with the code on the coder |
  | NORM with MODE 3 OUT | Standby (Mode 1 and Mode 2 are military modes X-Plane does not have) |
  | Right switch at EMERG | Squawks 7700 |
  | I/P | Sends an ident |

  The Mk 10 has no altitude reporting (Mode C), so controllers see no height from you.
- There is no DME. The comms controller (VHF COMM) is as before.

### 4.8 Ice protection and lighting

PITOT HEAD and the two engine anti-icing switches operate X-Plane's pitot and intake heating. PANEL LTS lights the instrument faces, pointers and counters.

### 4.9 Auto-pilot SEP 2C

**Real aircraft** (PN Pt I Ch 7). Three rate gyros on a platform drive electric servos in the aileron, elevator and rudder runs. An elevator trim servo relieves sustained load on the elevator servo, and the remote trim indicator shows that load. The rudder channel works as a yaw damper and can be engaged on its own. Torque limiters on the elevator and aileron servos, and a g switch at ±0.71 g, disengage the auto-pilot. The rudder has a slipping clutch instead. A cut-out button on each control column disengages it by hand.

**Simulation.** All of the above, with these modes:

| Mode | How you select it | What it does |
|---|---|---|
| Attitude hold | ENGAGE | Holds the pitch attitude at engagement. With wings level (under 5°) it holds the heading; otherwise it rolls level first, then holds the heading it reaches |
| PITCH control | Hold DOWN or UP | First pressure changes the attitude slowly (about 0.5°/s); hold past one second for the fast rate (about 1.5°/s). The slow rate does nothing with HEIGHT on; the fast rate takes HEIGHT out |
| HEIGHT lock | Pull HEIGHT | Holds the pressure height at the moment of selection; levels off if climbing or descending |
| BANK | Turn BANK off the detent | Holds the selected bank until the knob is moved again. Back at the detent, it rolls level and holds the new heading |
| Pre-selected turn | Set the heading pointer, hold ALTER HEADING 2 s | Turns onto the pointer at up to 25° of bank, rolling out as the heading comes up. Inoperative with BANK off its detent. Don't turn more than 90° at a time |
| Auto-VOR | Selector MAG VOR, pointer on the track (with drift allowance), pull BEAM | Turns to intercept and holds the radial set on the COURSE counter. With the wrong drift set it settles on a neighbouring radial, as the Notes say |
| Auto-ILS | Selector MAG ILS, pointer on the localiser QDM, pull BEAM; pull GLIDE as the glide-path pointer centres | Captures the localiser at up to 20° of bank, then the glide path. GLIDE takes HEIGHT out and makes the PITCH control inoperative. Bank is limited to 10° once the glide path is coupled |
| Yaw damper | Pull DAMPER (after RDY) | Damps yaw independently of ENGAGE. Your pedals still work through it |

Sequence and indications:

- **Supplies:** the three gang-linked master switches and the fourth all on, the busbar live, and an inverter on. POWER is a pull-on switch that drops out if any of these fail. **RDY** shows about 60 seconds after POWER is pulled on.
- **ENGAGE** engages whichever of A and E are switched in. The AUTO-PILOT indicator shows **IN** with both channels, **RDY and IN** with only one, and **RDY** when ready but not engaged.
- Switching one channel out frees that control, and switching it back in re-engages it. With both channels out the auto-pilot disengages, and ENGAGE must be pressed again. Switching E out also releases HEIGHT.
- **Disengagement:** the cut-out button on either column, the g switch, either channel switch, the master switches, or POWER. It also disengages if you move the stick firmly while it is engaged (the torque limiters). That needs a joystick: keyboard pitch and roll inputs are ignored while the auto-pilot holds the controls. Use the cut-out button.
- The flight control selector chooses the heading reference: TRUE uses true heading for the selector card and the heading hold; the other positions use magnetic. BEAM works only at MAG VOR or MAG ILS, and GLIDE only at MAG ILS.
- The 26 VOLT ADF/VOR-ON switch powers the RMS bearing pointers (section 4.7); the auto-pilot does not need it in the simulation.
- The automatic test pilot and the auto-pilot can't both fly: engaging the test pilot disengages the auto-pilot.

**Limitations** (PN Pt I Ch 7 para 10):

| | |
|---|---|
| Maximum speed | 297 knots / M0.735 |
| Minimum speed, except coupled approach | 150 knots up to 25,000 ft; 165 knots above |
| Maximum altitude | 42,000 ft |
| Minimum height | 1,000 ft above ground; 300 ft for a coupled ILS approach |
| Turbulence | Not in severe turbulence; the yaw damper may be used |
| Channels | Not with either or both of the aileron and rudder channels out, except briefly in straight and level flight to adjust trim |
| ILS coupling | Not above the approach speeds (PN Pt III Ch 2 para 12), or the 20° bank limit will be exceeded |

The simulation does not enforce these limits; it is up to you to observe them.

**Checked in X-Plane** by the automatic test pilot's auto-pilot card: every mode above, the cut-out button, and a coupled ILS approach to 400 ft that finished within 0.02 dots of both beams. **Not yet checked:** the torque-limit cut-out when you move a joystick against the auto-pilot. It relies on X-Plane's joystick axis numbering, which hasn't been tried. Fly your first coupled approach in good weather, ready to press the cut-out, or let the automatic test pilot fly its auto-pilot card first (`hs125/test/auto_start_ap`, described in docs/flight-test-1.md).

The zero reader is not built yet.

### 4.10 Hydraulic system

**Real aircraft** (PN Pt I Ch 3). An engine-driven pump on each engine supplies the main system, held at 2,900–3,050 psi by a cut-out that cuts in again at 2,450–2,500 psi. It works the undercarriage, flaps, airbrakes, nosewheel steering and brakes. Each pump's suction valve is linked to its HP cock, so shutting the HP cock stops that pump. A main accumulator backs the system, and a standby accumulator keeps pressure for the brakes alone.

**Simulation.**

- The SUPPLY pointer rises to about 3,000 psi within a few seconds of either engine running with its HP cock open. It then cycles slowly between about 2,475 and 3,000 psi as the cut-out works. Each movement of the gear, flaps, airbrakes or parking brake draws it down a little.
- With no pump running, pressure leaks away over about 25 minutes.
- The two BRAKES pointers show the pressure applied to each side, up to about 1,300 psi at full pedal or with the parking brake on. They are supplied from the standby accumulator when the main system is low.
- The FLOW indicators show NORM while their pump is delivering, which in the simulation means that engine above 30% with its HP cock open. Otherwise they show FAIL, or diagonal lines with no DC power.
- The STBY HYD LOW PRESS light comes on below about 2,300 psi in the standby accumulator.
- The pressures are display only: X-Plane's gear, flaps and brakes work regardless of them.

### 4.11 Engine fire protection

**Real aircraft** (PN Pt I Ch 12). A firewire round each engine lights its ENG FIRE light, rings a bell and starts the CAGS. Two single-shot extinguisher bottles can each be fired into either engine by that engine's SHOT 1–OFF–SHOT 2 selector, so one engine can have two shots, or each engine one. An EXT FIRED indicator turns amber when a bottle has gone.

**Simulation.**

- An engine fire, from X-Plane's failures menu, lights that engine's ENG FIRE light and the CAGS. FIRE WARNING TEST does the same while held; don't test in flight.
- Moving a SHOT selector to SHOT 1 or SHOT 2 fires the next full bottle into that engine. Its EXT FIRED indicator turns amber, and X-Plane's extinguisher puts out the fire.
- After both bottles have gone, the selectors do nothing.
- The bottles are refilled when a new flight starts.
- The bell rings with either FIRE light; each engine's BELL ISOLATE switch silences it for that engine.

### 4.12 Pressurisation

**Real aircraft** (PN Pt I Ch 10). Engine bleed air pressurises the cabin. An electrically actuated discharge valve holds the cabin height selected on the CABIN PRES CONTROLLER, with the CABIN ALT switch at AUTO; at MANUAL the CLIMB/DESCEND switch drives the valve directly. Maximum differential 8.25 psi.

**Simulation** (X-Plane's own pressurisation model):

- Bleed comes from whichever engines are running above 35%.
- **AUTO:** the controller sets the cabin height, from −1,000 to 10,000 ft in 500 ft clicks. The cabin climbs or descends towards it at about 500 ft/min.
- **MANUAL:** holding CLIMB or DESCEND moves the cabin at about 500 ft/min, starting from where it is. MANUAL is also what you get if the busbar fails.
- VALVE CLOSED lights while the discharge valve is shut.
- The **CABIN ALT** light, the CAGS and the warning horn come on above 9,300 ft cabin height (PN Pt I Ch 10 para 12). **HORN ISOLATE** (centre panel, right of CABIN ALT) silences the horn; the light stays on, and the horn is ready again once the cabin is back below the warning height.
- **DOOR OPEN** (centre panel) lights while the entry door is not shut.
- The **PRESSN O'RIDE** lever, bottom left of the pedestal, normally up: down shuts the discharge valve mechanically, whatever the controller asks (VALVE CLOSED lights).
- The **DUMP VALVE** lever, at the left-hand side of the co-pilot's seat, opens the cabin to outside pressure.
- Temperature control and the cockpit fans are not modelled.

### 4.13 Brakes and emergency undercarriage

**Real aircraft** (PN Pt I Ch 5 paras 13–15).
- The handbrake lever on the starboard side of the pedestal has three positions:
  - **NORMAL**, fully forward: the toe brakes work from the main system through the Maxaret anti-skid units.
  - **STANDBY**, the first notch: the toe brakes work from the standby accumulator, with no anti-skid. About 15 applications remain once STBY HYD lights.
  - **PARK**, aft: the brakes are held on from the standby accumulator.
- Two SBY BRAKE indicators show ON when 1,000 psi reaches each brake through the standby lines.
- If the main hydraulics fail, the EMERG UC handle and the auxiliary handpump lower the undercarriage, then the flaps to LAND, once only. They cannot raise anything.

**Simulation.**
- **PARK** sets X-Plane's parking brake. X-Plane's own parking-brake key moves the handbrake lever, so either works.
- **STANDBY** draws on the standby accumulator with each toe-brake application, and the SBY BRAKE indicators come on. X-Plane's brakes themselves work the same in every position.
- **Emergency lowering:**
  - Pull the EMERG UC handle, then click the handpump.
  - About 40 strokes lower the undercarriage; a further 20 take the flaps to LAND.
  - After that the undercarriage selector stays down.
  - Clicking the handpump with the handle in does nothing.

### 4.14 Oxygen

**Real aircraft** (PN Pt I Ch 9). A 10-litre liquid oxygen pack feeds a Mk 17F regulator at each crew station through the OXYGEN COCKPIT valve. Each regulator has an ON/OFF valve, a NORMAL/100% OXYGEN switch and a pressure gauge (150–210 psi when on). An OXY FLOW magnetic indicator on each pilot's panel goes white as the user breathes in.

**Simulation.**
- The OXYGEN COCKPIT valve is beside the LOX pack in the vestibule (walk back to it); it starts each flight ON. The SUPPLY and NORMAL/100% levers are on each regulator box behind the seat. The COCKPIT valve and your own (1st pilot's) regulator together switch on X-Plane's crew oxygen: 100% gives undiluted oxygen, NORMAL the usual demand setting.
- The co-pilot's regulator, gauge and indicator work the same way, but have no effect on X-Plane.
- **LOX contents.** X-Plane's crew oxygen bottle stands for the 10-litre LOX pack. That's about 8,600 litres of gas (EST), many hours for the two pilots. The **O2 CONTENTS** gauge on the port console reads it from 0 to F and needs the busbar. If the pack runs dry, the regulators lose their pressure and X-Plane's oxygen stops.
- **Portable oxygen set** (para 8; section 3.13). A Mk 4 set on the cockpit rear bulkhead, port side; on the real aircraft it is just behind that bulkhead, inside the entrance door.
  - Set the **MASK** switch to ON SET to breathe from it instead of the regulator; X-Plane's oxygen then comes from the set. That works even with the LOX exhausted.
  - It holds 150 litres at 450 psi (CYL PRESS gauge), which lasts 20 to 35 minutes. The supply selector sets the rate: **NORMAL** is diluted, and lasts longest at low cabin heights; **30,000**, **42,000** and **EMER** give 100% oxygen and use it faster. These durations are estimates within the Notes' range.
  - Switch MASK back to REGULATOR when you're done.
- **Hand fire extinguisher** (PN Pt I Ch 12 para 13). A red extinguisher stands beside the portable set. Hold it on, by clicking and holding, to fight a fire in the flight compartment. About 5 seconds puts out the fire behind X-Plane's *smoke in cockpit* failure. It holds about 12 seconds of discharge (EST).
- Turn your regulator ON before take-off, as in the checks. With the pressurisation working you won't need it, but after a depressurisation (CABIN ALT light) X-Plane's hypoxia model will start to dim your vision without it.

### 4.15 Ice and rain protection

**Real aircraft** (PN Pt I Ch 11).
- Gold-film elements heat the two windscreen panels, fed by an alternator on No 2 engine.
- Fluid from a 2¾-gallon tank is pumped through porous panels on the wing, fin and tailplane leading edges, by the WING and TAIL switch. A full tank lasts about an hour.
- A rotary ice detector, switched by ICE DET and also working automatically once airborne, lights ICE WARN and the CAGS.

**Simulation.**
- **Windscreen heating** (PN Pt I Ch 11 paras 8, 13, 17-19).
  - Start the alternator by holding the spring-loaded **POWER SUPPLY** switch to ON with No 2 engine running, until the **POWER FAIL** light goes out. Hold it to OFF to stop it.
  - The alternator also stops if No 2 engine runs down or the crash services trip; start it again the same way.
  - **POWER FAIL** is on whenever the alternator gives no output, and it brings on the CAGS.
  - The **L** and **R** switches heat each panel. On the ground the control unit gives only a third of full heat, and the Notes limit ground running of the alternator to 15 minutes.
  - Each panel has an overheat relay and a **SCREEN OVERHEAT** light. If the light cycles on and off, the regulator has failed and the relay is controlling the heat: leave the switch ON. If it stays on, that panel has no heat: switch it OFF (section 6.13).
  - X-Plane's windscreen heat is on while either panel is heating.
- **Wipers** (PN Pt I Ch 11 para 10). Each forward panel has a wiper with a WIPERS FAST / OFF / SLOW switch.
  - Switching OFF stops the blade where it is. Holding the PARK switch beside it, with the wiper switch OFF, runs the blade back to its parked position, low on the inboard side of the glass. Each blade sweeps through about 150°, from low inboard over the top to low outboard.
  - About one sweep there and back a second at FAST (EST).
  - The wipers clear X-Plane's rain from the two forward panels (section 4.15). Their switches are on the aft roof panel, because the main roof panel is full; on the real aircraft they are on the roof panel.
- **Hot-rod ice detector** (para 4). A small vane stands just ahead of the port windscreen, where the 1st pilot can see it over the coaming. Use the **ICE IND** switch on the aft roof panel:
  - **off** (the normal position): ice builds up on the vane in icing conditions, in three visible stages over about 5 minutes. Its build-up shows how severe the icing is.
  - **HEAT**: spring-loaded; hold it to shed the ice, which takes a few seconds. Then return to off and watch how fast it forms again.
  - **LIGHT**: lights the vane for night use. With LIGHT or off selected the heater is off.
- **Methanol handpump** on the port console: each stroke sprays fluid on the windscreen and clears some of X-Plane's windscreen ice. The tank holds about 1.5 gallons (EST), about 150 strokes.
- **WING and TAIL** turns on X-Plane's airframe de-icing while the fluid lasts. The contents gauge empties in about an hour.
- **AIRFRAME DE-ICE time switch** (starboard console's front panel): turn it to 1-8 minutes to run the pump and prime the system before taxying (PN Pt III).  It winds back to 0 and the pump stops.
- **ICE WARN** follows X-Plane's ice detection. It needs AC (either inverter) and the ICE DET switch, or the aircraft airborne. The light stays on for 30 seconds after the ice stops forming.
- The engine anti-icing and pitot heater switches are as before.

### 4.16 Zero reader

**Real aircraft** (PN Pt I Ch 6 para 17). The zero reader is a flight director. It combines heading from the compass system, attitude from the horizon gyro, the ILS receivers and the height unit into one indicator with a vertical and a horizontal pointer. You fly the aircraft so as to keep both pointers at zero, using the normal flight instruments and the ILS indicator as references.

**Simulation.**

- **Power:** ZR ON on the roof, with the busbar and an inverter. Without power two red OFF flags show.
- **Heading:** the zero reader shares the auto-pilot's heading selector pointer. TRUE or MAG heading comes through the flight control selector, as for the auto-pilot.
- **Vertical pointer** (steering), by selector position:
  - **FLT INST:** shows the bank needed to turn onto the heading pointer, up to 25°. Turns of more than 165° need an intermediate selection.
  - **INBOUND** (flight control selector at MAG ILS, localiser received): steers onto and along the localiser, up to 20° of bank. Set the localiser QDM on the heading pointer.
  - **GLIDE PATH:** as INBOUND laterally.
- **Horizontal pointer** (pitch):
  - normally, the pitch attitude set on the **PITCH** control, in half-degree clicks;
  - with **ALT** ON, the height at the moment ALT was switched on;
  - at **GLIDE PATH** (glide path received), a 3° descent corrected onto the glide path. Selecting GLIDE PATH switches ALT off and returns PITCH to zero.
- Each pointer reaches full scale at 10° of bank error or 5° of pitch error. A full-scale needle means "a lot more", not a precise amount.

**Using it** (PN 17(d)):

- **Climb and cruise:**
  1. Flight control selector MAG or TRUE, zero reader at FLT INST, ZR ON.
  2. Set the heading on the heading selector, and zero the pointers.
  3. Once steady, set the pitch you want on PITCH and keep the horizontal pointer at zero.
  4. To hold height, switch ALT ON and reset PITCH. In severe turbulence leave ALT OFF.
- **ILS approach:**
  1. Fly FLT INST to intercept the localiser, with MAG ILS on the flight control selector.
  2. When the ILS vertical pointer leaves full deflection, select INBOUND and set the localiser QDM on the heading selector.
  3. At the initial approach height, ALT ON.
  4. When the glide-path pointer comes off its full fly-up deflection to zero, select GLIDE PATH, then zero the pointers and adjust power.

The offline test flies this procedure with a simple simulated pilot zeroing the needles. It reaches 400 ft on the localiser and within 0.6 dots of the glide path. The automatic test pilot's zero reader card (`hs125/test/auto_start_zr`, docs/flight-test-1.md) flew the whole procedure in X-Plane by the pointers alone: at 400 ft it was within 0.01 dots of the localiser and 0.02 of the glide path.

### 4.17 Compass system and flight instruments

**Mk 7A compass** (PN Pt I Ch 6 para 14). A gyro-magnetic compass drives the 1st pilot's heading repeater, the RMS card, the auto-pilot heading control and the zero reader.

- **SLAVED/DG** is on the compass latitude controller at the student navigators' console (PN Pt I Ch 6 para 14; Fig J item 28), not in the cockpit. Each flight starts SLAVED.
- **Switching on:** COMP ON, with the busbar and an inverter. When switched on, the system is usually out of synchronisation, by up to 60° in the simulation.
- **Synchronising:** the pointer on the synchronisation panel (radio console) deflects towards X or O. Hold **L** to increase the heading or **R** to decrease it. In SLAVED mode the drive stops by itself at alignment. Once synchronised, SLAVED keeps the compass on magnetic north at about 2° a minute.
- **DG mode:** the system is a free directional gyro. The DG flag shows on the heading repeater, the heading wanders with earth rate and gyro drift (a few degrees an hour), and L and R move it for as long as they are held.
- **TRUE/MAG:** the flight control selector picks true or magnetic heading for the repeater, the auto-pilot and the zero reader. The magnetic indicator by the repeater shows which.
- Because the auto-pilot and zero reader take their heading from this system, an unsynchronised compass gives them a wrong heading too.

**Vertical reference gyro** (Ch 14 para 2(e)(ii)): it erects slowly once No 1 inverter and the 26 VOLT switch are on. Hold the **VERT GYRO** button on the radio console: its light is steady while the gyro erects, faster while held, and flashes once it is erect.

**MACH/ASI TEST** (roof, TEST; Ch 6 para 7): hold to sound the overspeed horn.

**Horizon gyro unit** (para 13): the 1st pilot's horizon. HORIZON ON powers it, with an inverter.
- At switch-on it is tumbled by up to 40° and erects at about 12° a minute.
- The FAST ERECT knob erects it at about 2° a second, but has no effect in the first 40 seconds. Don't hold it for more than 60 seconds, or in accelerating flight.
- Without power the OFF flag shows. The co-pilot's horizon is X-Plane's own.

**Turn-and-slip** (para 18): T & S ON powers the turn pointer. Off, the pointer centres and an OFF flag shows; the slip ball still works.

**Accelerometer** (para 19): −2 to +5 g. The thin pointers hold the greatest and least g since PUSH TO SET was pressed.

**Outside air temperature** (para 20): on the co-pilot's panel, −60 to +60°C.

**Elapsed-time clock** (para 21): the main hands show local time. Press the elapsed-time knob once to start the centre second hand and the small 15-minute dial, again to stop them, and a third time to return them.

**Standby compass** (para 15): the E2B hanging below the dimmer box reads magnetic heading directly, swinging and settling after a turn.

### 4.17a Exterior lights

The LIGHTS section of the roof panel works them all.

| Lights | Where | Switch |
|---|---|---|
| Landing lamps | One in each wing's lower leading edge, about half span | L LANDING and LANDING R, each its own lamp |
| Taxy lamps | Beside each landing lamp, a wider beam toed in | L TAXI or TAXI R (either lights both) |
| Navigation lights | Red port wingtip, green starboard, white tail cone | NAV |
| Anti-collision | A rotating beacon on the top of the fin (Upper) and one on the belly (Lower), each showing white or red | Anti Coll Upper and Lower, each WHITE, OFF or RED for its own beacon |
| Wing light | Each side of the fuselage below the roundel, ahead of the door, shining aft along the leading edge (ice inspection) | WING |

### 4.18 Air conditioning and cockpit lighting

**Air conditioning** (PN Pt I Ch 10 paras 3–5).
- Hot air tapped from each engine's compressor passes the **AIR VALVES** (one switch each) to a mass flow controller.
- A temperature control valve then mixes it with air cooled by a heat exchanger and a cold air unit.
- At **AUTO** the cabin is held at the temperature set on the selector (16–27°C), with the duct kept between 5 and 80°C.
- At **MANUAL**, INCREASE and DECREASE move the valve directly, with no duct limit. Above 95°C the **IN DUCT HOT** light and the CAGS come on.

**Simulation.**
- The AIR VALVES also feed X-Plane's pressurisation: with both closed the cabin does not pressurise.
- The cabin warms or cools towards the duct air over a few minutes, and towards the outside air slowly through the skin.
- The fans are switches only.

**Cockpit lighting** (PN Pt I Ch 8 App A). There is no panel backlighting: lamps flood the panels, each group on its own dimmer, and each lamp lights whatever is in its beam.

| Lamps | Where | Control |
|---|---|---|
| Instrument panel red and white lamps | For each pilot's panel, a red and a white lamp in the oval in the cockpit wall moulding beside it, shining across the panel; for the centre panel, a pair under the CAGS panel | Red and White dimmers |
| Cockpit roof lamp | On the roof aft of the roof panel, aimed at it | ROOF dimmer |
| Fire-warning pillar lamp | On the CAGS panel, under the No 2 extinguisher guard | ROOF dimmer |
| Pedestal pillar lamps | At the front corners of the pedestal shelf, aimed aft along the quadrant | ROOF dimmer |
| Chart lamps | High on the rear bulkhead: two outboard of the 1st pilot, one outboard of the co-pilot, aimed at your lap | CHART dimmers |
| Radio controllers lamps | On each wall under the glareshield's outboard end, aimed at the console and station box | CONTROLLERS dimmer |
| High-intensity anti-dazzle lamps | On the bulkhead behind the co-pilot, and at each outboard edge of the instrument panels | STORM switch |
| Emergency lamps (3) | Under the 1st pilot's coaming | EMERGENCY LIGHTS switch, from No 2 battery with the BATTERY switch on |

- All but the emergency lamps need the busbar live.
- Nothing painted glows: the panels aren't backlit. Each warning lamp, when lit, throws a soft glow on the paint round it.

### 4.19 Sounds

The aircraft has its own FMOD sound bank (in the `fmod` folder). All sounds are synthesised, and their levels are first estimates.

From the cockpit, everything outside is heard through the skin: quieter and muffled. X-Plane's own rain, wind, hail and thunder are muffled more lightly than the engines (about 8 dB quieter, the highs above 2.5 kHz rolled off), so rain still patters on the skin.

| Sound | Plays when |
|---|---|
| Engines, outside | Each engine, from its own position: a strong compressor whine and jet roar, pitch following N1; full level within 15 m, fading beyond |
| Engines, in the cockpit | Whine and rumble, quieter, following N1 |
| Starter | While a starter is turning the engine: the DC starter-generator's commutator and gear whine, rising with the engine. At cut-out the contactor clunks and the whine sags away over about a second |
| Airflow | Rises with IAS above 15 kt: a dull cabin roar, and a bright skin-friction hiss that grows quickly above 150 kt |
| Undercarriage and airbrake buffet | Gear not up, or airbrakes out, above 60 kt |
| Ground roll and touchdown | Rolling on the ground; a thump on each touchdown |
| Undercarriage and flaps | Hydraulic: fluid rushing and the jacks groaning while they move; a thunk as the gear locks up or down |
| Fire bell | An electric trembler bell, while a FIRE warning light is on, until **BELL ISOLATE** is pressed |
| Horn | One raspy electric diaphragm horn, shared (PN Pt I Ch 6 para 7): flaps at APPROACH or LAND with the undercarriage not all locked down; or above 300 kt or M 0.735 (the MACH/ASI TEST switch on the roof sounds it); cabin above 9,300 ft until HORN ISOLATE |
| Stick shaker | Stall warning: the knocking of the shaker motor's out-of-balance weight in the column |
| Marker tones | Outer, middle and inner markers, with the MKR switch on, as heard through a valve receiver and headset |
| Switch clicks | Any cockpit switch moves |
| Endings | When the fire bell stops, the gong rings on for a second or two. The horn runs down, and the hydraulic flow dies away as the gear or flaps reach their stops |

The warnings are made to sound like the aircraft's electro-mechanical equipment of the 1960s, as the Pilot's Notes describe it. There are no electronic tones or voices. The Notes say the fire wire "rings a bell" (Pt I Ch 12), that one warning horn serves both the undercarriage and the Mach/airspeed switch (Ch 5 para 10, Ch 6 para 7), and that a "stick shaker motor" sits on the 1st pilot's column (Ch 6 para 6).

Inside and outside are mixed by camera position, using the cabin's sound space.
- From inside, the outside sounds are 16 dB quieter and muffled through the skin. The engines are heard mainly through their own cabin loops, and in cruise air noise dominates.
- From outside, cockpit sounds (switches, warnings, cabin noise) are silent. The starter is heard faintly from the engine. The hydraulics, gear thunk and touchdown are heard at reduced level.

Engine tones and the cabin spectra were measured from recordings of a DH.125 and a Dominie.


### 4.20 Overheat warnings, crash services, cabin air

**Generator overheat** (PN Pt I Ch 1 para 14). A temperature switch in each generator lights its amber **GEN HOT** light on the roof panel at 200°C, and the CAGS flashes.
- **Simulation.** The generator's temperature follows its load. At the 300 A red line it settles about 160°C above the outside air after a few minutes, so a hot day and one generator carrying everything can reach the limit. Reduce the electrical load, or TRIP that generator (section 6.11).

**Turbine overheat** (PN Pt I Ch 12 para 12). A thermocouple in the cooling air of each turbine's rear main bearing lights that engine's red **TURB HOT** light on the centre panel, and the CAGS. The drill is to shut the engine down at once (section 6.11). After an overheat the engine must not be restarted.

**Rear equipment bay overheat** (para 14). The red **R/BAY HOT** light and the CAGS. Close the throttles, descend, and close both AIR VALVES at 35,000 ft (section 6.12).

All five lights are press-to-test: click and hold.

**Simulation of the failures.** Nothing in normal flying overheats a turbine bearing or the rear bay, so these come only from failures you can set (in DataRefEditor or similar):

| Dataref | Effect |
|---|---|
| `hs125/fail/gen_hot[0]` and `[1]` | The generator keeps heating until GEN HOT comes on |
| `hs125/fail/turb_hot[0]` and `[1]` | TURB HOT within a few seconds while the engine runs. It goes out about a minute after shutdown |
| `hs125/fail/rbay_hot` | R/BAY HOT while either AIR VALVE is open. It goes out a minute or so after both are closed |
| `hs125/fail/screen[0]` and `[1]` | 1: the windscreen regulator fails and SCREEN OVERHEAT cycles. 2: the relay stays open and the light stays on |

**Crash services** (PN Pt I Ch 1 para 19).
- **Real aircraft.** Inertia switches operate at 3 g, as do crash switches at the wing tips and under the fuselage. They trip both generators and the windscreen alternator off line and light the **CRASH SERVICES** warning on the 1st pilot's console. If they trip through a fault, the isolation switch alongside lets the generators be restored by the normal drill.
- **Simulation.** A load factor over 3 g, held for about a tenth of a second, or a crash trips both generators and the windscreen alternator. Set the isolation switch to **ISOLATE** to put the generators back on line. Restart the windscreen alternator with POWER SUPPLY ON. The light stays on until the next flight.

**W/S DEMIST / FOOT WARM** (PN Pt I Ch 10 para 6(a)). Directs warm air from the right-hand duct to the windscreen and direct-vision panels, or to the pilots' foot wells. X-Plane does not mist the windscreen, so this has no effect.

**EMERG AIR PULL** (para 6(a)(iii)). With the cabin unpressurised in flight, pulling the handle opens a non-return valve and lets ram air from the dorsal intake into the cabin. The cabin temperature then moves quickly towards the outside air. Once pulled it can only be locked again on the ground.

---

### 4.20a Fuse and circuit-breaker panels

**Real aircraft** (PN Pt I Ch 1 Figs 2–5; Fig. 2 is drawn looking aft from the glareshield). The panels are on the forward faces of the bulkhead behind the pilots' seats.

- **Behind the co-pilot** (starboard): radio fuse panel A (five rows of 14) is on a face standing forward of the bulkhead, with the panel lights switch at its inboard top corner and the fuse panel lamp under its sloping underside. Below, on the bulkhead itself, are the fuse test lamp and the fuse and circuit-breaker panel C (eight strips of 12, each turned a little inboard).
- **Behind the 1st pilot** (port): the general services fuse panel G, 120 fuses in ten rows of 6 to 17. The short rows are at the top, where the fuselage curves in.

**Simulation.** All three panels are modelled, but none of them works: fuses cannot be pulled or tested.

### 4.21 Main cabin, entry door and cabin lighting

**Real aircraft** (PN Pt I Ch 8 paras 1–11; main cabin general layout, PN p6).
- **Vestibule**, between the flight deck and the main cabin. It holds:
  - the entry door, to port;
  - a curtained wardrobe, aft of the door;
  - the liquid oxygen pack and a chemical closet, to starboard opposite the door;
  - the emergency escape hatch, above them.

  Sliding curtains screen the flight deck and the cabin.
- **Main cabin.** Four rearward-facing seats:
  - to port, the supernumerary's, the navigation instructor's and the 1st student's;
  - to starboard, the 2nd student's;
  - a swivelling stool in the walkway for the periscopic sextant in the roof.

  The main radio rack is to starboard at the forward end.
- **Student navigators' console** (Fig. J), across the aft end of the cabin. It has:
  - the students' full navigation instrument display above a plotting table: ground position indicators, ADF, Decca, Doppler, search radar, compass, and the flight instruments;
  - map stowages, each with an anglepoise lamp, on the sidewalls at both ends.
- **Entry door.** A plug-type door. It moves inward, then slides up and over into the roof. A folding ladder hooks under brackets on the vestibule floor; in flight it is stowed on the back of the supernumerary's seat.
- **Cabin lighting.** The main controls are on the console:
  - CENTRE TABLE LAMP switch (7);
  - CABIN LIGHTS dimmer (8);
  - PANEL LIGHTS dimmer (9);
  - a TABLE LAMP dimmer for each anglepoise lamp (24).

  Standby lighting comes from the CABIN STANDBY switch on the cockpit roof panel.

**Simulation.**
- **The cabin is modelled in full and can be seen through the windows** (six a side, plus the emergency hatch's). The console's instruments are painted from Fig. J and do not work.
- **Entry door.** Click anywhere on it (from the vestibule), or bind the command `hs125/door/toggle`.
  - It opens or shuts in about 5 seconds, and only on the ground and stopped.
  - Once it is fully open, the ladder hangs from the sill and is gone from the supernumerary's seat. It is put away as soon as the door starts to shut.
  - A cold-and-dark start begins with the door open.
- **Curtains.** Click a curtain to draw or open it.
  - The flight deck's doorway curtain is drawn at the start; the cabin's and the window curtains are open.
- **Cabin lighting.**
  - The five console controls work. Click the switch; drag or use the scroll wheel on the dimmers.
  - The lamps need the busbar.
  - With the busbar dead, CABIN STANDBY (on the battery) lights the two standby lamps.
- **Views.** Bind these commands to look round the cabin; each puts your head at that seat:
  - `hs125/view/vestibule`, `hs125/view/supernumerary`, `hs125/view/instructor`;
  - `hs125/view/sextant`, at the stool, facing forward;
  - `hs125/view/student1` (port) and `hs125/view/student2` (starboard);
  - `hs125/view/pilot` brings you back to the 1st pilot's seat.
- **Cabin floor height.** The cabin floor is raised over the wing's centre section, so the headroom is about 4 ft 9 in, not the brochure's 5 ft 9 in.

## 5. Normal drills

The drills in this section and section 6, with the speed tables of section 7, are also printed as ten A5 kneeboard cards in `docs/checklists.pdf`. Print at 100% on A5, or two pages to an A4 sheet.

Speeds marked ▲ come from the tables in Part 7 for your actual weight.

### 5.1 Before starting

| | |
|---|---|
| Handbrake | PARK |
| Throttles | Closed (fully aft) |
| HP cocks | SHUT |
| LP cocks | OPEN |
| Undercarriage selector | DOWN |
| Flaps | UP |
| Airbrakes | SHUT |
| BATTERY | ON — voltmeter about 24 V, BUS LOW VOLTS on |
| CAGS | Cancel |
| Undercarriage lights | Three greens |
| Fuel contents | Sufficient, balanced within 500 lb |
| LP PUMP 1 and 2 | ON — FUEL LOW PRESS lights out |
| INV 1, INV 2 | ON |
| PANEL LTS, NAV, ANTI-COLL | As required |

### 5.2 Starting the engines

Start the starboard (No 2) engine first. Without ground power, set the battery selector lever to **INT START** first (INT START AVAILABLE light on). Return it to NORMAL when both engines are running.

1. Engine start selector to **ENG 2** — STARTER SELECTED light on.
2. HP COCK 2 — **OPEN**.
3. Press **START**. STARTER OPERATING comes on within half a second.
4. RPM rises to about 12%, the engine lights and accelerates slowly to idle. Watch JPT: if it rises rapidly towards 800°C, close the HP cock at once.
5. STARTER OPERATING goes out at 25 seconds. If it has not gone out by 30 seconds, close the HP cock.
6. At idle (40–41%): JPT below 610°C, OIL 2 LOW PRESS out, oil pressure above 7 psi.
7. **GEN 2 — CLOSE.** GEN 2 FAIL goes out, voltmeter rises to 27–29 V.
8. Wait at least 15 seconds after STARTER OPERATING goes out, then select **ENG 1** and repeat with HP COCK 1 and GEN 1.
9. Engine start selector **off** — STARTER SELECTED out.

**Failure to start:** if the engine has not lit within 15 seconds of pressing START, close the HP cock, return the selector to off and wait one minute before trying again. After two failed attempts, stop and find out why.

### 5.3 After starting

| | |
|---|---|
| GEN 1, GEN 2 | CLOSE, both FAIL lights out |
| Battery selector | NORMAL; INT START AVAILABLE out |
| Compass | Synchronised (pointer central), agrees with the standby compass and runway heading; horizon erect, no OFF flags |
| Pressurisation | CABIN ALT AUTO, controller set (normally 0 to 2,000 ft for the climb), PRESSN O'RIDE up, DUMP VALVE SHUT |
| Voltmeter | 27–29 V |
| Ammeters | Loads roughly equal |
| Oil pressures and temperatures | Normal |
| CAGS | Out |
| PITOT HEAD | ON |
| FIRE WARNING TEST | Both: ENG FIRE lights and CAGS on, then out (on the ground only) |
| STALL TEST | Both: stick shaker runs |
| Handbrake | PARK: SBY BRAKE L and R show ON |
| EMERG UC handle | In |
| Oxygen | COCKPIT valve ON (vestibule), regulator SUPPLY ON, NORMAL; gauge 150–210 psi, OXY FLOW blinking |
| Hydraulics | SUPPLY 2,500–3,000 psi, FLOW NORM, STBY HYD light out, brake pressures with pedals |
| FUEL GONE | Reset |
| Flight instruments | COMP, HORIZON and T & S ON; compass SLAVED (navigators' latitude controller); VERT GYRO: hold until the light flashes |
| Air conditioning | AIR VALVES OPEN after start; CABIN TEMP AUTO, selector about 20°C |
| Auto-pilot | Master switches ON, 26 VOLT AC ON, POWER pulled on (RDY in about a minute); DAMPER, BEAM, GLIDE and HEIGHT in; selector MAG |
| Altimeters | Set |
| VOR/ILS and ADFs | On (caps on the FINE knobs), tuned, identified; RMS facility switches and course set |
| 26 VOLT ADF/VOR-ON | ON |
| MARKER lights | Tested |
| Radio switch panel | I/C ON, MKR LO, IFF ON |
| IFF | Left switch STD BY, code set; NORM and MODE 3 before take-off |

### 5.4 Taxying

Release the parking brake and add a little power to move off; idle is enough to keep the aircraft rolling on level ground and it tends to accelerate, so check it on the brakes. Test the brakes as soon as you are moving. Steer with the nosewheel.

### 5.5 Before take-off

| | |
|---|---|
| Flaps | TAKE-OFF (15°), indicator checked |
| Airbrakes | SHUT |
| Trim | Set for take-off |
| Fuel | Contents, both LP pumps ON, lights out |
| HP and LP cocks | OPEN |
| Engine anti-icing | ON if outside air is +4°C or below and the runway is wet or visibility is poor; RELIGHT switches ON as well |
| Generators | Both on line |
| Instruments | Horizons erect, compasses agree with runway heading |
| Auto-pilot | Disengaged, DAMPER pushed in |
| Ice protection | W/SCREEN HEAT: POWER SUPPLY held ON (10 minutes before take-off if possible), L and R ON, POWER FAIL out; WING and TAIL as required |
| Speeds | VR ▲ and V2 ▲ noted |

### 5.6 Take-off

1. Line up with the nosewheel straight. Hold the aircraft on the toe brakes and open the throttles fully.
2. Check RPM 100%, JPT within 690°C, oil pressures normal.
3. Release the brakes. Acceleration is moderate. Keep straight with nosewheel steering until the rudder takes effect at about 60 knots.
4. At **VR ▲** raise the nosewheel and fly the aircraft off with a positive movement.
5. When safely airborne: undercarriage **UP** (three reds, then no lights).
6. Accelerate to **150 knots** and hold it until clear of obstacles.
7. Flaps **UP** below 210 knots, then accelerate to climbing speed.
8. RELIGHT switches OFF at a safe height if they were used.

### 5.7 Climb

Climb at 100% RPM within the JPT limits: 690°C for the first 5 minutes, then 665°C for up to 35 minutes, then reduce to 96% and 630°C. Fly **230 knots** until Mach **0.56** is reached at about 25,000 ft, then hold 0.56. In severe turbulence climb at 210 knots. Above 15,000 ft pull the yaw DAMPER on if you wish, and engage the auto-pilot (5.12) once above 1,000 ft and 150 knots.

### 5.8 Cruise

| Cruise | Height | Setting | Speed |
|---|---|---|---|
| High speed | 30,000 ft | 93.5% RPM | about 435 knots TAS (near Mach 0.735) |
| Long range | 38,000 ft | As required | about 375 knots TAS (Mach 0.65) |

Every 15 minutes or so check fuel contents and balance, oil pressures and temperatures, JPT, voltmeter and ammeters. Do not exceed 297 knots or Mach 0.735.

### 5.9 Descent

Close the throttles and descend at **Mach 0.67 / 240 knots** with airbrakes in; this gives 2,000–2,500 ft/min. Allow about 2½ nautical miles per 1,000 ft of height to lose (an estimate, to be confirmed by flight test). Airbrakes may be used to steepen the descent, but only with the flaps up.

Before joining: altimeters set, fuel at least **1,600 lb**, auto-pilot set for the approach or disengaged, radio aids tuned and course set.

### 5.10 Circuit, approach and landing

**Visual circuit**

1. Below 210 knots: flaps **TAKE-OFF**, undercarriage **DOWN** — three greens.
2. Downwind at about 80% RPM, slowing to **150 knots** by the end of the leg.
3. On the final turn lower flaps to **APPROACH** below 160 knots, then **LANDING** below 145 knots. Landing flap pitches the nose down and needs a marked change of trim.
4. Fly the approach at the **approach speed ▲**; about 75% RPM is needed.
5. Reduce to the **target threshold speed ▲** as the threshold approaches. Do not continue if above the **maximum threshold speed ▲**.
6. Check the descent and fly the aircraft gently on at about 10 knots below target threshold speed.
7. Lower the nosewheel at once, pull the airbrake lever fully aft, and brake progressively.

**Instrument approach**

| | RPM | Undercarriage | Flaps | IAS |
|---|---|---|---|---|
| Pattern | 80% | DOWN | TAKE-OFF | 155 |
| Base leg | 80% | DOWN | APPROACH | 145 |
| Glide path | 80–83% | DOWN | LANDING | Approach speed ▲ |

Decision height for a manual ILS is 250 ft above ground.

**Cross-wind.** Use the crab technique and fly the aircraft firmly on. After touchdown the aircraft yaws *out of* wind; be ready with rudder. The yaw damper must be off (DAMPER pushed in).

**Overshoot.** Full power, flaps to TAKE-OFF, undercarriage up when climbing, then flaps up and proceed as for take-off.

### 5.11 After landing and shut-down

| | |
|---|---|
| Airbrakes | SHUT |
| Flaps | UP |
| PITOT HEAD, anti-icing, ICE DET, W/SCREEN HEAT (POWER SUPPLY held OFF), landing lamps | OFF |
| Wipers | OFF and PARKED (PN Pt I Ch 11 para 15) |
| Handbrake | PARK when stopped |
| Throttles | Closed; let the engines idle briefly |
| HP cocks | SHUT — engines run down |
| LP PUMP 1 and 2 | OFF |
| GEN 1, GEN 2 | TRIP |
| INV 1, INV 2 | OFF |
| Lights | OFF |
| Auto-pilot | POWER pushed in, master switches OFF |
| BATTERY | OFF |

### 5.12 Using the auto-pilot

From PN Pt I Ch 7 paras 13–15. Observe the limitations in section 4.9.

**Engaging.**

1. Master switches and 26 VOLT AC on, POWER pulled on, and **RDY** showing.
2. A and E channel switches IN.
3. Trim the aircraft by hand and check that the remote trim indicator is central.
4. Press **ENGAGE**. The indicator shows **IN**. The heading may wander by up to 10° at first.
5. Pull **DAMPER** on: YAW DAMPER shows **IN**.

**Climbing and descending.** Hold PITCH UP or DOWN until the attitude you want is reached, then let go. For an adequate rate of change you need the fast rate: hold for more than a second.

**Holding a height.** Pull **HEIGHT**. In a climb or descent the aircraft levels at the height it had when you pulled. To leave it, push HEIGHT in, or hold PITCH to the fast rate. After a long climb or descent with the auto-pilot off, wait one minute per 5,000 ft of height change before pulling HEIGHT.

**Turning.**
- *Pre-selected heading:* set the heading pointer with SET HEADING and hold **ALTER HEADING** for two seconds. Turn no more than 90° at a time.
- *By bank angle:* set the heading pointer, turn BANK in the direction wanted, and bring it slowly back to the detent as the heading comes up.

**Following a VOR radial.**

1. Selector to **MAG VOR**.
2. Tune and identify the station.
3. Set the wanted track on the COURSE counter, and check that the ILS indicator's localiser pointer shows a signal.
4. Set the heading pointer to the track, allowing for drift.
5. Pull **BEAM**. The aircraft intercepts the radial and steadies on it.
6. If it settles on a heading different from the pointer, the drift was wrong. Set the pointer to the heading being flown and it settles on the radial itself.
7. Push BEAM in when close to overhead the station, so that the auto-pilot does not chase the radial.

**Coupled ILS approach.** Fly it at the approach speeds of section 7.11, not faster.

1. Selector to **MAG ILS**. Tune and identify the ILS, and check the flags.
2. With the auto-pilot engaged, fly the QDR outbound. Set the heading pointer to the localiser QDM, allowing for drift.
3. Do the pre-landing checks. Use BANK to start the turn onto the localiser, then set APPROACH flap.
4. At 90° to the localiser, pull **BEAM** and centre BANK. The aircraft turns towards the localiser and settles on an intercept.
5. Established on the localiser, check the elevator trim.
6. As the glide-path pointer nears the centre, pull **GLIDE** and select LANDING flap. HEIGHT drops out and the aircraft follows the glide path.
7. By 300 ft above the ground at the latest, press the cut-out, take over, and push DAMPER in.

**If it misbehaves.** If the auto-pilot engages when you didn't select it, or won't disengage:

1. Hold the cut-out button in.
2. Master switches OFF.
3. A, E and DAMPER OFF.
4. POWER in.
5. Release the cut-out button.

Do not re-engage it for the rest of the flight.

---

## 6. Abnormal and emergency drills

Only drills that the present simulation can exercise are given.

### 6.1 Engine failure during take-off

- **Before VR:** abandon the take-off. Close both throttles, pull the airbrake lever fully aft, apply maximum wheel brake. Leave the flaps where they are.
- **At or after VR:** continue. Keep straight with rudder, climb away at **V2 ▲** until clear of obstacles, raise the undercarriage, then accelerate to the single-engine en-route climb speed ▲ and raise the flaps. Close the dead engine's HP cock.

On the ground the aircraft tends to swing further out of wind, so the engine on the downwind side is the critical one.

### 6.2 Engine failure in flight

1. Throttle of the failed engine closed; HP cock SHUT.
2. Trim out the yaw. Fly at the single-engine en-route climb speed ▲ if height must be held or gained.
3. Generator of the failed engine to TRIP; reduce electrical load if the remaining ammeter is high.
4. Watch fuel balance: without cross-feed the live engine's tank empties while the other stays full. Plan the landing before the difference becomes unmanageable; the 500 lb limit cannot be kept on one engine in this build.

### 6.3 Relighting

1. HP cock of the dead engine SHUT, throttle closed.
2. RELIGHT switch for that engine ON — STARTER OPERATING lights.
3. HP cock OPEN. Watch for RPM and JPT rising.
4. When the engine is running steadily, RELIGHT OFF and open the throttle slowly.

The relight envelope chart in the Pilot's Notes has not yet been transcribed; as a working rule attempt relights at moderate speed and below 25,000 ft.

### 6.4 Generator failure

One GEN FAIL light with CAGS: cancel CAGS, set that generator's switch to TRIP then CLOSE once. If the light stays on, leave it at TRIP and carry on with the other generator. With both failed, the battery is all you have: switch off everything not needed and land as soon as practicable.

### 6.5 Fuel low pressure

FUEL LOW PRESS with CAGS: check that side's LP pump switch and LP cock. If the light stays on, the engine is feeding by suction; descend and reduce power, and treat the one-minute limit as a reason to land soon.

### 6.6 Oil low pressure

OIL LOW PRESS light, confirmed by the gauge below 5 psi: close that throttle and shut the engine down with its HP cock.

### 6.7 Emergency descent

Throttles closed, airbrakes OPEN, descend at **297 knots / Mach 0.735**.

### 6.8 Single-engine approach and landing

| | RPM | Undercarriage | Flaps | IAS |
|---|---|---|---|---|
| Pattern | 92% | DOWN | TAKE-OFF | 155 |
| Base leg | 92% | DOWN | TAKE-OFF | 145 |
| Glide path | 80% | DOWN | APPROACH | Approach speed ▲ |

Use about 92% on the live engine in the circuit and do not select more than APPROACH flap until the landing is certain. Hold the approach speed to the threshold rather than reducing to the two-engine target threshold speed.

### 6.9 Flapless landing

Make a shallow approach at 15 knots above the maximum threshold speed ▲ and reduce to cross the threshold at the maximum threshold speed.

### 6.10 Engine fire

1. Throttle of the affected engine — closed.
2. HP cock — SHUT.
3. LP pump and LP cock — OFF and SHUT.
4. If the ENG FIRE light stays on, extinguisher selector to **SHOT 1**.
5. If it is still on after 30 seconds, **SHOT 2** into the same engine (this uses the other bottle).
6. GEN switch of the dead engine — TRIP. Land as soon as possible; see 6.8.

### 6.11 Generator or turbine overheat

**GEN HOT** (PN Pt I Ch 1 para 14): reduce the electrical load. If the light stays on, TRIP that generator and continue on the other.

**TURB HOT** (PN Pt I Ch 12 para 12), for the affected engine, as quickly as possible:
1. HP cock — SHUT.
2. LP cock — SHUT.
3. Electrical load — check on the remaining generator.

Do not restart the engine. Continue as in 6.8.

### 6.12 Rear equipment bay overheat

**R/BAY HOT** (PN Pt I Ch 12 para 14):
1. Throttles — closed.
2. Start an emergency descent; cancel the CAGS.
3. At 35,000 ft — both AIR VALVES CLOSE.
4. Continue the descent and complete the flight at 15,000 ft or below.

### 6.13 Windscreen heating failures

- **SCREEN OVERHEAT cycling on and off**: leave that W/SCREEN HEAT switch ON.
- **SCREEN OVERHEAT steady**: that switch OFF.
- **POWER FAIL** (alternator failure): briefly hold POWER SUPPLY to ON. If the light stays on, hold it to OFF.

With a panel unheated, do not exceed 220 kt below 6,000 ft (birdstrike). Clear ice with the methanol handpump. When descending into humid air, anticipate misting: AIR CONDITIONING fully HOT, W/S DEMIST, and 85% on one engine.


### 6.14 Fire in the flight compartment

From PN Pt I Ch 12 para 13:
1. Take the hand extinguisher from its bracket (rear bulkhead) and operate it intermittently or continuously as needed.
2. If practicable, switch off electrical equipment near the fire.
3. All crew: oxygen masks on, regulator SUPPLY on.
4. If fumes or smoke are dense, regulator to 100% OXYGEN.
5. Inch the DUMP VALVE open to clear smoke while keeping an acceptable cabin pressure. At low altitude, open it fully and open the direct-vision panels.

---

## 7. Performance and flight planning

### 7.1 Where the figures come from

| Data | Source | Applies to the Dominie |
|---|---|---|
| Take-off, climb, stalling, approach and threshold speeds | Dominie Pilot's Notes, Part III | Directly |
| Take-off and landing field lengths | DH 125 performance brochure (Series 1A, Viper 522) | Add 15% to take-off lengths for the lower thrust |
| Sector fuel and time, holding, diversion | Same brochure | Add 5% to fuel as a margin |

All chart values were read from scanned graphs by eye and are good to about ±2 knots, ±200 ft of runway and ±100 lb of fuel. None has been checked against the simulation.

### 7.2 Loading

```
  Basic weight                         11,000 lb
+ Crew and equipment (payload)        ________      at most 1,500
= Zero-fuel weight                    ________      at most 12,500
+ Fuel at start-up                    ________      at most 8,200
= Ramp weight                         ________      at most 20,800
- Start and taxi fuel                      100
= Take-off weight                     ________      at most 20,500
- Sector fuel (7.6)                   ________
= Landing weight                      ________      normally at most 17,500
```

With 1,500 lb of crew and equipment the tanks cannot be filled: fuel is limited to 8,000 lb at take-off. A full-fuel take-off therefore lands above 17,500 lb unless at least 3,000 lb has been burned; shorter flights need less fuel loaded.

### 7.3 Take-off speeds (knots IAS)

| Weight (lb) | Flaps 15°: VR | Flaps 15°: V2 | Flaps 0°: VR | Flaps 0°: V2 |
|---|---|---|---|---|
| 14,000 and below | 100 | 105 | 99 | 103 |
| 15,000 | 100 | 105 | 102 | 107 |
| 16,000 | 101 | 105 | 106 | 110 |
| 17,000 | 104 | 108 | 109 | 114 |
| 18,000 | 106 | 111 | 112 | 117 |
| 19,000 | 109 | 114 | 116 | 121 |
| 20,000 | 112 | 117 | 119 | 124 |
| 20,500 | 114 | 118 | 120 | 126 |

Initial climb after take-off: 150 knots.

### 7.4 Take-off field length (ft), flaps 15°, still air, standard temperature

Series 1A brochure values. **For the Dominie add 15%**, and add a further 10% for each 10°C above standard.

| Weight (lb) | Sea level | 2,000 ft | 4,000 ft | 6,000 ft |
|---|---|---|---|---|
| 14,000 | 2,150 | 2,300 | 2,500 | 2,850 |
| 16,000 | 2,250 | 2,600 | 2,950 | 3,400 |
| 18,000 | 2,800 | 3,150 | 3,650 | 4,300 |
| 20,000 | 3,400 | 3,850 | 4,500 | 5,300 |
| 20,500 | 3,600 | 4,050 | 4,750 | 5,500 |

The brochure chart is a two-stage nomogram and these values are the least certain in this manual. The temperature allowance is a rule of thumb, not a brochure figure.

### 7.5 Climb

| Weight (lb) | En-route climb, two engines | En-route climb, one engine |
|---|---|---|
| 13,000 | 145 | 136 |
| 14,000 | 150 | 140 |
| 15,000 | 155 | 145 |
| 16,000 | 160 | 150 |
| 17,000 | 164 | 155 |
| 18,000 | 169 | 159 |
| 19,000 | 174 | 164 |
| 20,000 | 179 | 169 |

These are the speeds for best gradient. The normal climb is 230 knots / Mach 0.56 (5.7). Time, fuel and distance to height are included in the sector figures below; a separate climb table has not yet been transcribed from the crew manual.

### 7.6 Sector fuel and time

From brake release to touchdown at maximum take-off weight, still air, standard atmosphere, including take-off, climb, cruise, descent, approach and landing. Series 1A brochure values converted to nautical miles; **add 5% to the fuel for the Dominie.**

| Distance (nm) | High speed, 30,000 ft: fuel (lb) | time | Long range, 38,000 ft: fuel (lb) | time |
|---|---|---|---|---|
| 100 | 1,250 | 0:25 | 1,250 | 0:22 |
| 200 | 1,950 | 0:41 | 1,900 | 0:40 |
| 300 | 2,650 | 0:55 | 2,500 | 0:57 |
| 400 | 3,300 | 1:10 | 3,000 | 1:14 |
| 500 | 3,950 | 1:25 | 3,550 | 1:30 |
| 600 | 4,600 | 1:39 | 4,000 | 1:46 |
| 700 | 5,300 | 1:54 | 4,450 | 2:03 |
| 800 | 5,950 | 2:08 | 4,900 | 2:19 |
| 900 | 6,600 | 2:22 | 5,350 | 2:35 |
| 1,000 | 7,250 | 2:37 | 5,800 | 2:51 |
| 1,100 | 7,850 | 2:52 | 6,250 | 3:07 |
| 1,200 | — | — | 6,700 | 3:24 |
| 1,300 | — | — | 7,100 | 3:40 |
| 1,400 | — | — | 7,550 | 3:57 |
| 1,500 | — | — | 7,950 | 4:13 |

With full tanks and no reserve the still-air limit is about 1,150 nm at high speed and 1,560 nm at long range.

**Wind.** Work out the still-air equivalent distance and enter the table with that:

```
  equivalent distance = ground distance × TAS ÷ (TAS ± wind component)
                        TAS 435 knots high speed, 375 knots long range
                        subtract a headwind, add a tailwind
```

### 7.7 Holding

Hold clean at 160 knots up to 15,000 lb and 175 knots above. Total fuel flow, both engines (lb per hour):

| Height | 12,000 lb | 14,000 lb | 16,000 lb | 18,000 lb |
|---|---|---|---|---|
| Sea level | 1,860 | 1,960 | 2,120 | 2,230 |
| 10,000 ft | 1,500 | 1,560 | 1,720 | 1,800 |
| 20,000 ft | 1,230 | 1,290 | 1,480 | 1,600 |
| 30,000 ft | 1,130 | 1,240 | 1,440 | 1,570 |

### 7.8 Diversion

Fuel to climb from 1,000 ft at the destination, cruise at 30,000 ft and descend to 1,000 ft over the alternate:

| Distance (nm) | 50 | 100 | 150 | 200 | 250 | 300 | 400 | 500 |
|---|---|---|---|---|---|---|---|---|
| Fuel (lb) | 600 | 900 | 1,200 | 1,450 | 1,700 | 2,000 | 2,500 | 2,950 |

### 7.9 Fuel required

```
  Start and taxi                                     100 lb
+ Sector fuel (7.6) × 1.05                       ________
+ Diversion fuel (7.8) × 1.05                    ________
+ Holding, 30 min at 10,000 ft (7.7 ÷ 2)         ________
+ Minimum on joining the circuit                   1,600 lb
= Fuel to load                                   ________   at most 8,200 lb
```

The 1,600 lb circuit minimum is from the Pilot's Notes; the reserve policy above it (diversion plus 30 minutes' hold) is a suggestion, not an RAF rule.

### 7.10 Stalling speeds (knots IAS, power off)

| Weight (lb) | Clean | Flaps 15°, gear up | Flaps 25°, gear down | Flaps 50°, gear down |
|---|---|---|---|---|
| 13,000 | 84 | 80 | 76 | 75 |
| 14,000 | 87 | 83 | 80 | 78 |
| 15,000 | 90 | 86 | 82 | 80 |
| 16,000 | 94 | 89 | 85 | 83 |
| 17,000 | 97 | 92 | 88 | 86 |
| 18,000 | 100 | 95 | 91 | 89 |
| 19,000 | 103 | 98 | 94 | 91 |
| 20,000 | 107 | 101 | 97 | 94 |

Clean, the stall comes suddenly as moderate buffet with a nose drop and usually a wing drop. With flaps down the wing drop is sharper and there is less warning.

### 7.11 Approach and threshold speeds (knots IAS, flaps LANDING)

| Weight (lb) | Approach | Target threshold | Maximum threshold |
|---|---|---|---|
| 13,000 | 105 | 95 | 110 |
| 14,000 | 108 | 98 | 113 |
| 15,000 | 112 | 102 | 117 |
| 16,000 | 115 | 105 | 120 |
| 17,000 | 118 | 108 | 123 |
| 17,500 | 120 | 110 | 125 |
| 19,000 (overweight) | 125 | 115 | 129 |
| 20,500 (emergency) | 129 | 119 | 133 |

### 7.12 Landing field length (ft)

Series 1A brochure, scheduled (factored) landing distance, still air:

| Landing weight (lb) | Sea level | 2,000 ft | 4,000 ft | 6,000 ft | 8,000 ft |
|---|---|---|---|---|---|
| 13,000 | 3,600 | 3,750 | 4,000 | 4,200 | 4,450 |
| 15,000 | 3,900 | 4,100 | 4,350 | 4,550 | 4,850 |
| 17,500 | 4,300 | 4,500 | 4,750 | 5,000 | 5,300 |
| 19,500 | 4,650 | 4,900 | 5,150 | 5,400 | 5,750 |

### 7.13 Worked example

*Brize Norton to Kinloss, 370 nm, 30 knots headwind, high-speed cruise; alternate Lossiemouth, 10 nm; crew and equipment 800 lb.*

1. Equivalent distance: 370 × 435 ÷ (435 − 30) = **397 nm**.
2. Sector fuel from 7.6 at 400 nm: 3,300 lb, × 1.05 = **3,465 lb**; time about 1 h 10 min.
3. Diversion: under 50 nm, take 600 lb × 1.05 = **630 lb**.
4. Holding, 30 minutes at 10,000 ft at about 14,000 lb: 1,560 ÷ 2 = **780 lb**.
5. Fuel to load: 100 + 3,465 + 630 + 780 + 1,600 = **6,575 lb**; load 6,600 lb.
6. Zero-fuel weight 11,000 + 800 = 11,800 lb. Ramp 18,400 lb. Take-off **18,300 lb**.
7. Take-off speeds, flaps 15°, 18,300 lb: **VR 107, V2 112**. Field length at sea level about 2,900 ft, plus 15% = **3,350 ft**.
8. Landing weight 18,300 − 3,465 ≈ **14,850 lb**. Approach **111**, target threshold **101**, maximum threshold **116**. Landing field length about 3,900 ft.

---

## 8. Using the aircraft in X-Plane

### 8.0a AI Flies Your Aircraft

**Flight → AI Flies Your Aircraft** is available. X-Plane's AI only takes over after a ramp, take-off or final-approach start; after any other start it disengages with an alert saying so. It works X-Plane's own stick, throttles, flap and gear, so set the cockpit up first (engines running, generators on), for example with **Start Engines to Running**. It doesn't work the Dominie's own switches.

### 8.0 X-Plane's start-up menu items

X-Plane's **Flight** menu items work on the Dominie's own switches:

- **Prep Electrical System for Boarding** (`sim/operation/auto_board`), one switch about every second:
  - parking brake on;
  - battery ON, battery selector NORMAL, inverters on;
  - panel lights, CABIN ST'BY and the cabin lights on;
  - compass, horizon and turn-and-slip on;
  - beacons off;
  - entry door opened, if on the ground and stopped.
- **Start Engines to Running** (`sim/operation/auto_start`), in real time:
  - the same switches, door shut and beacons RED;
  - then the starting drill of sections 5.1–5.3: battery selector INT START, No 2 engine, then No 1;
  - each start: STARTER SELECTED, HP cock, START, generator on line when STARTER OPERATING goes out;
  - a start that does not light, or runs hot, is abandoned and tried once more after a minute;
  - finally, battery selector NORMAL;
  - it takes about two minutes; progress is written to X-Plane's Log.txt.
- **Quick start** (`sim/operation/quick_start`): the switches are set for running engines before X-Plane starts them instantly.

Selecting a sequence while it is running stops it. Starting a flight with engines running (X-Plane's flight configuration) also sets every switch as for running engines.


### 8.1 Controls you will want to assign

X-Plane's standard commands work for pitch, roll, yaw, throttles, toe brakes, flaps up/down one notch, undercarriage, speedbrakes, and elevator, aileron and rudder trim. The aircraft adds commands of its own, found under `hs125/` in the keyboard and joystick settings:

| Command | Action |
|---|---|
| `hs125/start/press` | START switch |
| `hs125/start/sel_left` | Start selector towards ENG 1 |
| `hs125/start/sel_right` | Start selector towards ENG 2 |
| `hs125/cags/cancel` | Cancel the attention lights |
| `hs125/door/toggle`, `open`, `shut` | Entry door (opens on the ground only) |
| `hs125/ap/cutout` | Auto-pilot cut-out (the control column button: worth a joystick button) |
| `hs125/ap/engage` | Auto-pilot ENGAGE |
| `hs125/ap/pitch_up`, `pitch_down` | PITCH control: hold; held over a second gives the fast rate |
| `hs125/ap/pitch_up_fast`, `pitch_down_fast` | PITCH control straight to the fast rate |
| `hs125/ap/bank_left`, `bank_right` | BANK knob, one 5° click |
| `hs125/ap/hdg_up`, `hdg_down` | SET HEADING knob, 1° |
| `hs125/ap/alter_heading` | ALTER HEADING (hold 2 s) |
| `hs125/ap/fcs_left`, `fcs_right` | Flight control selector |
| `hs125/stall/test1`, `test2` | STALL TEST switches (hold) |
| `hs125/fire/test1`, `test2` | FIRE WARNING TEST switches (hold) |
| `hs125/fire/shot1_up`, `shot1_down`, `shot2_up`, `shot2_down` | Extinguisher selectors |
| `hs125/fuel/gone_reset` | FUEL GONE reset |
| `hs125/comp/sync_l`, `sync_r` | Compass synchronisation (hold) |
| `hs125/temp/increase`, `decrease` | CABIN TEMP INCREASE / DECREASE (hold) |
| `hs125/temp/sel_up`, `sel_down` | Cabin temperature selector |
| `hs125/lights/dim_up`, `dim_down` | Instruments RED dimmer |
| `hs125/elec/amps_35` | 0-35 AMPS button (hold) |
| `hs125/hgu/fast_erect` | Horizon FAST ERECT (hold) |
| `hs125/accel/reset` | Accelerometer PUSH TO SET |
| `hs125/clock/et` | Elapsed-time knob |
| `hs125/zr/mode_cw`, `mode_ccw` | Zero reader selector |
| `hs125/zr/pitch_up`, `pitch_down` | Zero reader PITCH control |
| `hs125/brake/dump` | Airbrake DUMP (toggle) |
| `hs125/brake/handbrake_aft`, `handbrake_fwd` | Handbrake lever (X-Plane's parking brake command works too) |
| `hs125/gear/handpump` | Auxiliary hydraulic handpump, one stroke |
| `hs125/elec/batsel_up`, `batsel_down` | Battery selector lever |
| `hs125/fuel/xfeed_up`, `xfeed_down` | X-FEED/TRANSFER lever |
| `hs125/cabin/set_up`, `set_down` | CABIN PRES CONTROLLER |
| `hs125/cabin/climb`, `descend` | CABIN ALT CLIMB / DESCEND (hold) |
| `hs125/rad/marker_up`, `marker_down` | MARKER switch |
| `hs125/rad/marker_test` | Marker lights press-to-test |
| `hs125/iff/left_cw`, `left_ccw`, `right_cw`, `right_ccw` | IFF controller switches |
| `hs125/iff/ip` | IFF I/P |
| `hs125/iff/code1_up` … `code4_down` | IFF coder wheels |

More under `hs125/test/` belong to the flight-test tools, not the real aircraft: `mark` (write a numbered data point to Log.txt), and `auto_start`, `auto_start_ap`, `auto_start_lat`, `auto_start_zr`, `auto_stop` and `auto_skip` for the automatic test pilot and its four cards, described in `docs/flight-test-1.md`. While the automatic test pilot is engaged it holds the stick, rudder, trims, flap, gear, airbrakes and throttles, and your own controls have no effect.

The battery, generator, inverter, cock and pump switches are driven by the cockpit; X-Plane's own key commands for those items are overridden every frame, so operate them with the mouse.

### 8.2 Starting with engines running

If X-Plane is set to start with engines running, the aircraft loads with the battery, generators, inverters, pumps and all cocks already on. For a cold start, untick that option and follow Part 5 from 5.1.

### 8.3 Things to check on the first flight

Most of these have now been checked by the automatic test flights (0.4). They remain worth a look after any rebuild:

- the aircraft loads without an error box, and the Log.txt shows no missing files;
- the cockpit appears from the pilot's seat and the outside is visible through the window openings;
- pointers move the right way, especially the glide-path pointer and the control-surface and undercarriage animations on the outside model;
- idle RPM is near 40% and 100% is reached at full throttle;
- the stall, clean at about 16,500 lb, comes near 93–95 knots;
- the aircraft trims hands-off at 230 knots in the climb and at the approach speed with landing flap.

Report what you see and the model will be corrected and this manual re-issued.
