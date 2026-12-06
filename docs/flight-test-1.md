# Flight test 1 — handling and performance survey

About 45 minutes. The aim is to compare the simulated Dominie with the Pilot's Notes at a set of fixed points, so the flight model can be tuned from numbers rather than impressions.

## Automatic flight (recommended)

The aircraft carries an automatic test pilot that flies this whole card by itself. It holds each test point until speed and height have settled, writes the data to Log.txt, and moves on to the next. It does everything except taxi and land, and takes about 55 minutes.

1. In X-Plane's keyboard settings, bind `hs125/test/auto_start`, `hs125/test/auto_stop` and `hs125/test/auto_skip` (search for `hs125/test`).
2. Set calm, clear, standard-atmosphere weather, and load at the end of a sea-level runway of 2,000 m or more with open country ahead. It climbs out on the runway heading for about 100 nm before turning back.
3. Load cold and dark or with the engines running; either works. You don't need to set switches, flap, fuel or payload: the test pilot sets 6,000 lb of fuel and 800 lb of payload itself.
4. Press **auto_start**. If the engines are shut down, it first works through the before-start checks and starts them as in the Pilot's Notes, using the cockpit's own switches: battery, inverters, LP cocks and pumps on, then No 2 and No 1 in turn (selector, HP cock, START, generator on at idle, 15 seconds between engines). Each start is logged with its time to idle and peak JPT. It abandons a start that runs hot (JPT over 800°C), hasn't lit within 15 seconds, or leaves STARTER OPERATING on past 30 seconds. It then waits a minute and tries once more, and disengages if that fails too. With the engines running, it goes straight on: flap 15 and the parking brake, full power, then take-off.
5. Watch, at normal sim speed. You can't fly while it is engaged; your stick, rudder and throttle are ignored.
6. At the end it holds 6,000 ft and 200 kt heading home. After a minute it writes a suggested throttle setting to the log. Put your throttles about there, press **auto_stop**, and fly the circuit and landing yourself. Note how the circuit and landing felt; that is the one part it cannot judge.

Use **auto_stop** at any time to take over, and **auto_skip** to abandon a test point that is not settling. If it gets into an unusual attitude (bank over 60°, pitch beyond +35°/−25°, or over 310 kt), it recovers to wings level and repeats the row. After three upsets it disengages.

At 6,000 ft, before the drag points, it flies 70 seconds with No 1 throttle closed and No 2 holding 160 knots. It does this once with **rudder bias** ON and once OFF, logging the sideslip and the aileron needed for wings level each time. With LANDING flap, after the threshold-speed point, it opens the airbrakes, selects **DUMP** for 12 seconds and logs the deceleration and sink.

Besides the card's points, it makes two **hands-off roll checks**, one at cruise and one in the hold. It lets go of the ailerons and rudder for up to 20 seconds and logs how fast the aircraft rolls. It also logs the steady aileron it needed for wings level, and the aileron and rudder trim you had set when it engaged. That data shows what is behind a roll to one side.

Then tell me it's done; you don't need to send notes. If you abandon a flight, say roughly where.

**Short card.** `hs125/test/auto_start_short` flies only the low-level part of the main card, in about 25 minutes. It covers take-off, the rudder bias pair, the drag and flap points, DUMP, and the landing-flap stall. Use it to recheck those after a change. Engaged in the air, it starts at the rudder bias rows.

## Lateral stability card

Started with **`hs125/test/auto_start_lat`**, on the runway (it takes off) or in the air. About 30 minutes. It was added to re-check the lateral handling after the wing dihedral went from 2° to 4°. It flies two conditions with the yaw damper off: clean at 10,000 ft and 200 kt, then gear down and flap 15 at 5,000 ft and 140 kt. At each condition it flies:

- a trimmed point;
- a steady sideslip each way, with the rudder held and the wings held level (the aileron needed per degree of sideslip measures the dihedral effect);
- a rudder doublet, then stick and rudder held at trim for 30 s (the Dutch roll's period and damping);
- 15° of bank each way, let go with the stick at trim (spiral stability);
- a half-aileron step each way (roll rate).

It writes each disturbance to Log.txt every quarter second. Afterwards, `python3 tools/analyse_lateral.py` summarises the last lateral card in the log. Calm weather, as for the main card.

### Results, 2026-11-27 (4° dihedral, yaw damper off)

| | Clean, 10,000 ft, 200 kt | Gear down, flap 15, 5,000 ft, 140 kt |
|---|---|---|
| Aileron per degree of sideslip (dihedral effect) | 0.045 | 0.054 |
| Dutch roll period | 3.3 s | 4.4 s |
| Dutch roll damping ratio | 0.21 | 0.17 |
| Peak bank / peak sideslip in the Dutch roll | 3.0 | 2.9 |
| Spiral (both ways together) | stable, half in 83 s | stable, half in 114 s |
| Peak roll rate, half aileron | 32°/s | 20°/s |

Stable and well damped: Level 1 to MIL-F-8785C Class II (damping ratio at least 0.08), with the yaw damper off. The ±0.5 rudder doublet rolled it to 27°, the 4° dihedral's main effect; no change made.

Two faults in the card were found on this flight and fixed afterwards. The wings-level hold stopped learning its aileron trim when the bank error passed 5°, so the clean sideslips were flown at about 8° of bank, and the card's own sideslip line read that frozen trim. The Dutch roll fit counted tiny late wobbles in the yaw rate; it now fits the sideslip's swings down to a tenth of the largest. The spirals are judged from both runs together: their mean rate (about 0.2°/s here) is the fixed stick's trim error, and their difference is the aircraft's own return toward level. `analyse_lateral.py` does all three from the logged series, so it reads this flight correctly.

## Auto-pilot card

A second card, started with **`hs125/test/auto_start_ap`** instead of `auto_start`, tests the SEP 2C auto-pilot in X-Plane. It takes about 20 minutes, flown as a left-hand circuit to the departure runway. The test pilot keeps the throttles throughout. For each test it hands the stick, rudder and trim to the auto-pilot and works the auto-pilot's own switches, as in the Pilot's Notes Pt I Ch 7.

**Before starting:** load on a runway that has an ILS **in the take-off direction**, and tune **NAV 1** to that ILS. From **Cambridge (EGSC) runway 23** the test pilot tunes everything itself before start: NAV 1 to the ILS ICMG (111.30), ADF 1 to the CAM NDB (332), ADF 2 to LUT (345), COM 1 to Cambridge Tower (125.905, Approach 120.965 on standby). It also selects VHF, VOR, ADF 1, ADF 2 and MKR on the station box, and puts both ADFs on the RMI. At the line-up it logs the NAV 1 ident it is receiving and both ADF bearings. To add another airfield, add a line to `PRESETS` in `Dominie_test_pilot.lua`. At the line-up the test pilot checks that the localiser is being received. If it isn't, it does everything except the coupled approach. Calm weather, as for the main card. Allow about 6 nm of clear airspace to the left of the runway.

The card:

1. Engine start, as on the main card. The auto-pilot is powered up (masters, 26 V AC, POWER) during the start, and the time to **RDY** is logged.
2. Take-off, and a hand-flown climb to 4,000 ft above the field, turning left onto a downwind leg 5 nm abeam the runway at 180 knots.
3. Along the downwind leg:
   - **ENGAGE** with A and E in and DAMPER pulled on. Pitch, heading and height are logged after 30 s of attitude hold, with both magnetic indicators.
   - **HEIGHT** lock for 45 s; the spread of height is logged.
   - **PITCH** DOWN held to the fast rate: checks that HEIGHT drops out, then re-pulls it and checks that it levels.
   - **BANK** four clicks left: the bank held is logged. Then back to the detent: wings level and heading held.
   - Heading pointer on the downwind heading and **ALTER HEADING** held 2 s, turning back onto it: time to steady and greatest bank.
   - **Cut-out button:** checks that the auto-pilot disengages.
4. Hand-flown down to about 2,500 ft above the field with APPROACH flap and 130 knots. It turns onto base about 12 nm out, heading across the localiser.
5. Selector **MAG ILS**, heading pointer on the runway QDM, **ENGAGE**, HEIGHT and **BEAM**. It logs localiser capture. Once the glide-path pointer has held near the centre it pulls **GLIDE**, lowers LANDING flap and the gear, and slows to 120 knots. An `HS125 auto ils` line every 5 s records both deviations.
6. At **400 ft** above the ground it presses the cut-out, goes around and climbs back to the approach height, then holds for the hand back as on the main card.

If the localiser or glide path moves the wrong way, the approach is abandoned and logged with the reason, and the test pilot goes around:
- localiser not captured within five minutes, or the aircraft leaves its coverage;
- localiser beyond 2 dots after capture;
- glide path beyond 1.5 dots after coupling;
- the auto-pilot disengaging itself.

That would mean X-Plane's deviation signals run opposite to what the auto-pilot assumes, and it is what this card is mainly for.

## Zero reader card

A third card, started with **`hs125/test/auto_start_zr`**, tests the zero reader (flight director, PN Pt I Ch 6 para 17). It flies the same circuit as the auto-pilot card and needs the same set-up: a runway with an ILS in the take-off direction, NAV 1 tuned (automatic from Cambridge runway 23). It takes about 16 minutes. The auto-pilot stays off. The test pilot flies by hand, but on the zero reader's legs it does only what the pointers say. A full-scale vertical pointer means a 10° change of bank; a full-scale horizontal pointer means a 5° change of pitch. It keeps the throttles to hold the speed.

The card:

1. Engine start (if needed), take-off and the climb onto the downwind leg, as on the auto-pilot card.
2. Along the downwind leg:
   - **ZR ON**, FLT INST, MAG on the flight control selector, the heading selector on the present heading. **PITCH** set 1.5° above the present pitch: the pitch held over 20 s is logged.
   - **ALT** on for 60 s: the spread of height is logged.
   - **FLT INST turn:** the heading selector 30° left, then back onto the downwind heading. For each it logs the time to steady, the greatest bank and any overshoot.
   - Every point also logs how far the pointers stood off zero (mean, as a fraction of full scale).
3. Down to the base leg by the test pilot's own laws, as on the auto-pilot card.
4. On base: **MAG ILS**, the heading selector on the runway QDM, **INBOUND**, ALT on. It logs localiser capture. Once the glide-path pointer has held near the centre it selects **GLIDE PATH**, lowers LANDING flap and the gear, and slows to 120 knots. An `HS125 auto zr` line every 5 s records both deviations, the selector, ALT and both pointers.
5. At **400 ft** it logs the deviations (and the worst since capture), goes around and holds for the hand back.

The approach is abandoned for the same reasons as the auto-pilot card's. A localiser or glide path that runs away would mean the zero reader's signs are wrong.

Afterwards, `python3 tools/analyse_zr.py` prints the card's points from X-Plane's Log.txt, and a summary of the approach. The offline harness flies the same card: `.venv/bin/python tools/test_autopilot.py --zr`.

### Results, 2026-11-27 (X-Plane, Cambridge runway 23)

The zero reader's signs and gains are right in X-Plane: every leg flown by the pointers alone did what the Pilot's Notes say.

| Test | Result |
|---|---|
| PITCH 1.5° up (4.0 to 5.5) | pitch 5.4° held; pointers within 0.01 of zero |
| ALT, 60 s | height within -5 / +15 ft |
| FLT INST, 30° left and back | steady after 25 and 27 s, 22° greatest bank, no overshoot |
| INBOUND from base, 2.5 dots off | turned onto a 45° intercept, localiser captured after 141 s, 9.3 nm out; 0.29 dot overshoot |
| GLIDE PATH | selected at 2,585 ft, 7.6 nm out |
| At 400 ft | localiser -0.01 dots, glide path -0.02 dots (worst 0.12 after settling), 120 kt, 633 ft/min down |

The only blemish: just after INBOUND with ALT on, the aircraft sank about 100 ft while slowing from 153 to 125 kt, then climbed back. The horizontal pointer showed fly-up throughout, so the zero reader was right; the card's pilot was slow to follow it while the speed fell.

## Flying it by hand: before you start

**Mark key.** In X-Plane's keyboard settings, search for `hs125/test/mark` and bind it to a spare key. Press it once at every point marked **[M]** below, *after* the aircraft has settled. Each press writes a numbered data line to the log; count your presses as you go so your notes and my numbers line up. The recorder also logs automatically, every second on the runway and every 5 seconds in the air, so if you miss a mark nothing is lost.

**Notes to keep.** For each [M], a word or two on how it felt: "heavy in pitch", "needed lots of nose-up trim", "wing dropped". Those are what the numbers can't tell me.

**Set-up.**

| Item | Setting |
|---|---|
| Airfield | Any sea-level runway of 2,000 m or more |
| Weather | Clear, calm, standard temperature and pressure |
| Fuel | 6,000 lb total (2,720 kg), split evenly |
| Payload | 800 lb (365 kg) |
| Take-off weight | About 17,800 lb |
| Start | Cold, then follow the manual, Part 5 |

## Card

Book figures are from the Pilot's Notes unless marked (B), the brochure. "Note" means there is no book figure and I want the reading.

| # | Phase | Fly | Book | [M] |
|---|---|---|---|---|
| 1 | Taxi | Idle, brakes off, level ground | Keeps rolling at idle and tends to accelerate | — |
| 2 | Line-up | Flap 15, full power on the brakes | 100% RPM, JPT ≤ 690°C | M |
| 3 | Take-off | Release brakes; rotate at **VR 106**, climb at **V2 111** | Rudder effective about 60 kt | M at rotation |
| 4 | After take-off | Gear up, accelerate to 150 kt, flap up | — | — |
| 5 | Climb | 100% RPM, **230 kt**; at 5 min reduce to 96% | Note rate of climb | M at 5,000, 10,000 and 20,000 ft |
| 6 | Climb | Hold 230 kt until **Mach 0.56**, then hold Mach 0.56 | Reached at about 25,000 ft | M at changeover |
| 7 | Level | Level at 30,000 ft, set **93.5% RPM**, trim hands-off | About 435 kt TAS (B); Mach near 0.73 | M after 2 min steady |
| 8 | Level | Same height, Mach 0.65 | Long-range cruise (B) | M after 2 min steady |
| 9 | Descent | Throttles closed, airbrakes in, **Mach 0.67 / 240 kt** | 2,000–2,500 ft/min | M at 25,000 and 20,000 ft |
| 10 | Stall | Level at 18,000 ft, clean, throttles to idle, slow at about 1 kt/s, wings level | Stall about **97 kt** at 17,000 lb: buffet, nose drop, often a wing drop | M at first buffet, M at the stall |
| 11 | Recovery | Lower the nose, power on | Immediate | — |
| 12 | Hold | 10,000 ft, clean, **175 kt**, power to hold height | About 1,600–1,700 lb/h total (B) | M after 2 min steady |
| 13 | Circuit | Below 210 kt: flap 15, gear down; 80% RPM; 150 kt downwind | — | M downwind |
| 14 | Final | Flap 25 then 50; approach speed **116**, about 75% RPM | Landing flap needs a marked nose-up trim change | M on final, steady |
| 15 | Threshold | Target **106**, fly on at about 96 | — | M at touchdown |
| 16 | Landing roll | Nosewheel down, airbrakes fully aft, brakes | — | — |

The speeds in rows 14 and 15 are for about 16,000 lb, which is roughly what you will weigh after 40 minutes. If you land much heavier, use the tables in the manual, section 7.11.

## Things to watch throughout

- Does the aircraft trim out hands-off at each steady point, and how far did the trim have to move?
- Any pitch-up, wobble or oscillation, especially at Mach 0.7 and above.
- Engine figures: JPT should stay within 665°C after the first 5 minutes at 100%, and 630°C at 96%.
- Anything in the cockpit that does not behave: a pointer the wrong way, a light that never comes on.

## Afterwards

Just tell me you've finished and list your notes against the mark numbers. I'll read the data from X-Plane's log, compare it with the book, and tune the flight model.
