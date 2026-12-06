# Cockpit design guide

Read this before modelling or painting any part of the flight deck.  It records what the
photographs and the Pilot's Notes show, and how 1960s British airframes were built, so that each
part starts right instead of being corrected afterwards.  When a photograph contradicts this guide,
the photograph wins.  Correct the guide in the same change.

## 1. Sources, in order of authority
1. Dominie photographs, `reference/hs125_dominie_cockpit*.jpg`: what this airframe looks like.
2. PN AP 4941A, Part V figs B–H (`reference/FIGURES.md`): arrangement and legends.
3. Other HS125 photographs (1A, 3A, 400): only for structure that the Dominie photographs don't show.
4. Scale: no drawing is dimensioned, so use known sizes as rulers (section 6).

## 2. Colour and lettering
- **Panels:** light grey, matt with a slight sheen (`COL["panel"]`).
- **Legends on panels** (`Painter.text` default): **white**, upper-case, a plain sans face, on the grey.  The photographs
  show no black-on-grey legends.  Black text appears only on light placards and the autopilot's
  white function tiles.
- Legend height is about 3 mm (0.010 ft) for switch legends and about 4–5 mm for panel titles.
  Legends sit above their control, or above the switch as an ON/OFF pair.
- **Instrument faces:** black with white scales and pointers.  Bezels and cases are black.
- **Structure:** walls, linings and console sides are pale blue-grey crinkle paint (the `lining`
  tile).  The floor is dark grey.  The glareshield and coaming are black padded vinyl.
  The glareshield and the fire panel's pod are black vinyl over rubber (the user).  They use the
  seamless leather-grain `vinyl` tile (`tools/make_vinyl.py`, 0.5 ft repeat), at a slightly shiny
  specular level of 110, via `tiled_grid`.
- **Knobs:** black, except the cock knobs (red) and the throttle and flap knobs (white).
- **Lamps:** domed jewel lenses in black bezels.  They look like dull coloured glass when off.
  - **Halos** (`paint_halos`; the user: softer, `HALO_GAIN` 0.45; `halo_r`: up to `HALO_R` 2
    bezel radii, stopping short of neighbouring switches, lamps and instruments, since the disc
    of paint would cover a switch's slot; left out of the AO bake): a lit lamp throws a soft pool of its own
    colour on the paint round it.  The pool is drawn by a disc of the same paint a hair proud of
    the panel, lit with the lamp's own dataref, so it follows that lamp alone.  Shrouded lamps
    have none: the sleeve keeps the light in.

## 2a. Night lighting (PN Pt I Ch 8 App A; placed with the user)
- **No backlighting.**  Instruments and panels aren't internally lit, and legends aren't edge-lit.
- **No UV floods.**  The Pilot's Notes list none: the instrument panels are lit by red and white
  lamps under the coaming, on separate dimmers.  (The earlier ultraviolet assumption was wrong.)
- **The lamps** (`FLOODS`, `_flood_table`):

  | Group | Lamps | Placement |
  |---|---|---|
  | Instruments red and white | For each pilot's panel, a red and a white lens in the oval in the wall moulding beside it (the user), aimed across the panel; for the centre panel, a pair under the CAGS panel | Aimed at each panel's middle |
  | ROOF | Cockpit roof lamp | On the roof tunnel aft of the roof panel, aimed at it |
  | ROOF | Fire-warning pillar lamp | On the CAGS panel under the No 2 guard (the user's photograph), washing up across its face |
  | ROOF | Pedestal pillar lamps | At the front corners of the pedestal shelf, on short posts, aimed aft along the quadrant |
  | CHART | Chart lamps | High on the rear bulkhead (z 10.93): two outboard of the 1st pilot, one outboard of the co-pilot, aimed at each pilot's lap |
  | CONTROLLERS | Radio controllers lamps | On each wall under the glareshield's outboard end (the user, from PN Fig E), aimed down at the console and station box |
  | STORM | High-intensity anti-dazzle lamps | One on the bulkhead behind the co-pilot; one at each outboard edge of the instrument panels |
  | EMERGENCY | Emergency lamps (3) | Under the port coaming, from No 2 battery |

- **How they light:**
  - Each lamp is a hooded black housing with a lens that glows with its group.  Pillar lamps
    stand on posts; bulkhead and wall lamps are on brackets.
  - Each lamp also has an X-Plane 12 spill light (`LIGHT_PARAM airplane_inst_sp`, as Laminar's
    cockpits), with a reach and cone per lamp.  Spill lights add up, and they light moving
    parts too.
  - Baked light maps can't do this.  X-Plane dims one map per surface, and the red and white
    lamps light the same panels on separate dimmers.
- **Dimmers** (`DIMMERS`; PN Pt V key 39; overhead photograph): six rotaries under the dimmer
  switch panel, left to right CHART, Red, White, ROOF, CONTROLLERS, CHART.
  - **The dimmer switch panel:** a box under the roof panel's lower edge (`DIM_A`, from photo
    x 606 to 1526).  Its upright face `DIMF` (0.055 ft, facing the pilots) carries the
    legends in mixed case as on the aircraft; the knobs are on its underside `ROOFE`.
  - **Group brightness:** `instrument_brightness_ratio[1..8]` (Dominie_systems.lua): 1 White,
    2 Red, 3 ROOF, 4 and 5 CHART, 6 CONTROLLERS, 7 EMERGENCY, 8 STORM.
  - **No glowing legends** (the user): with no backlighting and no UV, nothing painted glows.
    `LIGHTS` is `hs125/lt/dark`, always 0.  The LIT texture holds only the lamps' jewels, the
    lit swatches (lamp lenses, the audio selector buttons, the ice vane) and the halos.

## 2b. Lettering
- **Typeface:** engraved, monoline, with round stroke ends and slightly condensed.  This is the
  Gorton style of pantograph engraving (overhead photograph).
  - The standard cockpit legend face is the public-domain Hershey Simplex sans
    (`src/fonts/hershey_futural.json`).  It is drawn as round-capped strokes by `Painter.text`.
  - Don't use TrueType fonts for legends.
- **Case:**
  - Switch and lamp legends are **mixed case**: "Battery", "Starter Selected", "Bus Not Tied".
  - Section titles are capitals ("ELECTRICAL POWER", "ICE PROTECTION"), set in a gap in an
    engraved bracket line.
  - Thin engraved lines divide the sections.
- **Colour:** off-white (about 225, 225, 215) on the grey panels.
- **Stroke weight:** about 1/9 of the cap height.

## 2c. Fittings seen in the photographs
- **Magnetic indicators:** venetian-blind type.  Behind the window is a set of horizontal slats
  that rotate through 90° together: one face shows the off state (black and white diagonal
  stripes), the other the on state (white, or the legend).
  - **Every** windowed MI shows the same black-and-white diagonal stripes when off (the user):
    never a plain black off face.  Flags inside instrument faces (DG, OFF) are not MIs.
  - The unit stands about 8 mm proud of the panel, with a black bezel and a clear plastic window.
- **Battery selector** (photographs): it sits on the fibreglass moulding left of the 1st pilot's
  instrument panel, in three parts:
  - **The half cheese round:** a dark half-disc standing out from the moulding's aft, slightly
    downward-facing flat on its cut edge.  Its D-shaped faces look in and out board, with the
    INT START, NORMAL and EMERG legends round the rim of the inboard face.
  - **The lever:** black.  It pivots at the middle of the D's straight edge on a chrome boss,
    runs out past the rim, and ends in a ribbed walking-cane grip that hangs down.  It swings in
    the D's plane: INT START up and aft, EMERG down.  To move it: pull it out of the gate, turn
    it 90°, swing it, turn it back.
  - **The small panel below:** INT START AVAILABLE light, Crash Isolate, Standby Relay, Fan, and
    a black knob.

  (The PN Fig E key lists it with the port console; the photographs win.)
- **Roof panel gauges:** recessed into the panel, behind its face.  Their warning ranges are
  solid red sectors, not thin arcs.
- **Toggle switches** (everywhere): grey metal levers with a white rubber boot over the top,
  running in slots.  The boot is **one width all the way up**, with a rounded end like a finger
  stall (the user's photograph): never swelling or bulbous.  The INSTRUMENTS group and the auto-pilot masters are ganged, four apiece (the auto-pilot's fourth is only caught by the bar going OFF: PN Pt I Ch 7 para 3, it is the safety relay's earth and is switched on by itself after the three),
  under black and yellow-and-black bars.
- **Pull handles:** grey (air valves, screen heat, wipers).
- **Shrouded lamps** (`SHROUDED`, `shroud_mesh`; the user's photograph):
  - **Look:** the lens sits down inside a metal sleeve on a black nut.  The sleeve is silvery
    (`COL["shroud"]`, not brass) and 0.027 ft (8 mm) tall, 7 mm lower than first built
    (the user, in two steps).
  - **Which lamps** (from reviewing the photographs):
    - the marker lights;
    - the roof's windscreen O'HEAT pair and ICE WARN;
    - the FIRE panel's ENG FIRE and EXT FIRED lights.
  - **Plain domes in black bezels:** all other lamps, including the CAGS warning row under
    the engine gauges, the roof's electrical lamps and the CAGS lights.
- **Yokes:** clicking the column's floor boot hides the yoke, and clicking again shows it.
  This is so the yokes don't block clicks on the panel.
- **Under the panel:** an open footwell with rudder pedals, not a solid surface.
- **CAGS and FIRE panel:** a thin strip, about 1.4 × 0.16 ft, on the glareshield's crown, tilted
  back towards the pilots and housed in a dark pod that runs down into the glareshield.  It has
  red CAGS and FIRE caps and yellow-and-black guards.
- **Windscreen and windows:** each opening has generously rounded corners.  Inside, each has a
  dark frame proud of the skin with a row of bolt heads holding the glass.  The two forward
  panes are separated by a wide centre frame, about 0.26 ft.
- **Undercarriage:** the operating lever has a white wheel-shaped knob.  It runs in a long
  vertical slot right of the engine group: UP at the top, DOWN at the foot.  Beside it are a
  LANDING GEAR placard and the dark override lever (Fig C items 20 and 18).
- **Instrument faces** (reference/dominie_cockpit_5.jpg):
  - each instrument's own layout, not one generic face: "MACH" across the middle; "KNOTS" set
    vertically; RATE OF CLIMB with UP and DOWN and zero at 9 o'clock; PER CENT RPM with a
    vernier sub-dial; °C × 100 JPTs;
  - the triple BRAKES gauge: P and S sectors either side, SUPPLY along the foot;
  - the A/P elevator servo load indicator with an aircraft silhouette;
  - the engine group and the pilot's oil gauges sit on yellow placards.

## 2d. Surfaces
- **Atlas resolution** (the user: sharper panels): `ATLAS_K` 2, so the atlas is 8192 px at
  PPF 1520.
  - **Units:** every atlas position in the code (frames' `tex_x`/`tex_y`, swatches, tiles,
    cards, glyphs, jewels, MI tiles, the guard stripes) is written in 4096-px units and scaled
    where it is defined.
  - **Line widths:** line and outline widths go through `ScaledDraw`; engraved legends take
    their stroke from the (scaled) font size.  Noise feature sizes are scaled in `_noise`.
  - **Bake:** the AO bake stays at 4096 and is resized up (`_atlas_size`).
- **Plate edges and fine relief** (the user; the normal map):
  - **Bevels:** each panel plate's edge is rounded over: `BEVEL_PX` (about 2 mm) inside the
    faces' footprint from the bake falls by `BEVEL_DEPTH`.
  - **Seams:** the joins between the three main panels are grooved.
  - **Knurling:** black turning knobs (`knob_mesh`, 24 or more facets) have knurled sides: their
    normals tilt ±28° alternately round the axis (`_knurl`).
  - **Stitching:** the glareshield vinyl is stitched along its top, just forward of the roll
    (`glareshield_stitching`), stopping where the vinyl tapers into the FIRE panel.
- **Baked ambient occlusion** (the user; `tools/bake_ao.py`, cockpit.py "baked ambient
  occlusion"):
  - **Pipeline:** the build exports every drawn triangle (`bake_scene`, `.cache/bake/`).
    Blender bakes it with Cycles: AO distance 0.7 ft, 128 samples, about 6 minutes.  The results
    go to `src/baked/`.  The build applies them at `AO_STRENGTH` 0.85.
  - **Panel faces** (each with its own frame area of the atlas, mapped at PPF): baked into
    `ao_panels.png` and multiplied into the painted frames (`ao_panels`).  Faces that only
    borrow a frame's edge pixels for colour count as structure.  Panel faces lying in front of
    another on the same pixels (raised plates) bake last (tag 3), so the hidden face's black does
    not overwrite them.
  - **Structure** (shell, glareshield, linings, consoles, floor, seats: tiles and the
    `STRUCT_SWATCHES`): welded, unwrapped onto a 2048 layout of its own, and baked.  It is drawn
    as `cockpit_ao.obj`, the same triangles in black with the occlusion as alpha, over the
    structure (`ATTR_poly_os 2`, `ATTR_no_shadow`, attached as interior, flags 13).  Triangles
    under 2.5e-4 ft² are occluders only.
  - **Moving parts** and invisible click spots never receive AO.  Moving parts are occluders at
    rest (rotations ignored); click spots are left out.
  - **Bake fixes:** baked surfaces are lifted 1.2 mm for the bake (coincident surfaces would
    block every ray), duplicate faces are dropped, and back faces pass rays through (X-Plane
    draws faces one-sided).
  - **Edge wear and grime** (the user; the same bake, `weather_panels`, `weather_overlay`):
    - **Panels:** a band `EDGE_W` (7 px, about 3 mm) inside each plate's outline is broken up
      by noise and rubbed through to the older coat (1.2% of it), here and there to bare alloy
      (metallic, gloss 125), a step lower in the normal map.  Grime (`GRIME`, brown-grey, up to
      `GRIME_K` 0.35) gathers tight in the crevices (the crevice mask cubed), with a little in
      deep AO; mottled; matt (down to −14 gloss).  The panel AO is `AO_PANEL` 0.7: softer than
      the overlay's, because halos round the switches read as stains.
    - **Structure overlay:** its RGBA is three layers composited "over": AO (black), grime
      (squared crevice mask, up to 0.35) and lighter scuffs (150, 150, 146) where the
      inward-ray mask finds an edge, broken up by noise.
  - **Staleness:** the bake stores hashes of the panel and structure triangles.  If the
    geometry has changed, the build says the bake is STALE and leaves the overlay out.  The
    panel AO is still applied, so rebake after modelling changes.
- **Materials (X-Plane 12 PBR; the user):** the cockpit OBJ declares `NORMAL_METALNESS`.  In
  `cockpit_NML.png`, red and green hold the normal, blue the reflectance F0 (10 for paint,
  plastic, rubber, glass and fabric; up to 255 for bare metal) and alpha the gloss (255 the
  glossiest).
  - **Per swatch:** `PBR` gives (F0, gloss) for every `COL` swatch.  Metals: `lever` (screws,
    bolts, shafts) 235/175, `shroud` 225/150, `alu` 200/105, `seatmetal` 170/95.  Lamp lenses
    205, knobs about 115–120, rubber boots 38, seats 25.
  - **Panel paint** (`spray_paint`): matt, gloss 58.  Touch-up patches +10, the older coat in
    the chips −6, primer 40, bare-alloy chips metallic (F0 200, gloss 125).  The user likes a
    worn cockpit: chips cover 2.1% of the paint, and the chips' wear field rubs it up to +34 where
    hands go, with a faint ±4 mottle.
  - **Fingerprints** (`fingerprints`): 1–4 soft oily ovals (+14 to +26 gloss) below and beside
    each switch, darkening the paint a few per cent.
  - **Worn controls** (`WORN`, `wear_mesh`; the user: years of oily hands): the `knob_blk`,
    `knob_red`, `lever`, `white`, `rubber` and `yoke` swatches each have a gradient column above
    them in the atlas (rows 4040 to 3955), from clean to worn.  Worn is darker or yellowed and
    glossy: black 205, red 195, steel 220, white 150, rubber 100.  Each control's vertices take
    their place on it from where hands hold the control:
    - knob tops (`knob_mesh`; `worn=0` for lamp bezels);
    - the fluted trim knobs all over;
    - the trim wheel's rim;
    - the quadrant levers' grips and the tops of their bars;
    - the gear lever's wheel;
    - the toggle boots' ends;
    - the yoke horns.
  - **Instruments:** dial faces matt (45), bezels satin (80).  The shine is the glass object's.
  - **Tiles:** the tile's `TILES` value is its gloss (vinyl 110, lining 70, fibreglass 30,
    sheepskin 12), with F0 10.
- **Mouldings and shell:** painted glass-fibre, slightly matt and rough.  This covers the cockpit
  shell, the bulkheads, the nose wall, the footwell walls and the battery moulding.  It uses the
  `fibreglass` tile (tools/bake_textures.py), pasted with a wrapped margin (`TILE_PAD`) so the
  shell's small cells can map onto it continuously.
- **Linings and console sides:** crinkle paint (`lining`).
- **Seats:** fabric.
- **Screws:**
  - **Roof panel:** large slotted fasteners at the photograph's positions (`ROOF_FASTENERS`).
  - **Instrument panel:** slotted screws along the foot and the seams between its three panels,
    every 0.3 ft.
  - **Plates:** a screw at each corner of the console, station box and moulding plates.
- **Wipers** (the user): each blade parks `WIPER_PARK_DEG` 15° above the glass foot on the
  inboard side and sweeps `WIPER_SWEEP` 150° to as far above it outboard.  The pivot sits near
  the middle of each pane's foot.  The Lua sweep, the rain glass's swept-area texture and the
  animation share the one value.
- **Windscreen and DV windows** (the user; reference/dominie_cockpit_bare_metalwork.jpg,
  dominie_view_from_nose.jpg and a photograph from the right seat):
  - **Centre post:** the two forward frames all but touch (`GLASS_FWD` inner x 0.085).
  - **Forward panes:** flat across the nose (the 64° plane), then wrapping round onto the
    curved side.  The rear edge runs from foot z 7.05, y 0.93 to head z 8.26, y 2.14 (`FWD_REAR`,
    45° from upright, parallel to the DV window's forward edge: the user).  Its foot is where the glareshield meets the cockpit side.  Between
    its ends the frame is straight (the user), not following the side-view line, with only the
    corners rounded.
  - **One outline:** the pane is laid out "unrolled" (`dev_u`, `dev_to3`, `fwd_poly`): u runs
    along the glass from the centreline across the flat pane, then round the skin aft of the
    crease.  The shell's opening, the bolted frame, the rain glass and the exterior paint all use
    this outline.  Behind the plane the skin stays round (`flat_dz` only moves skin aft).
  - **DV window** (`GLASS_SIDE["p2"]`, built by `_dv()`): as tall as the windscreen's side
    (y 0.93 to 2.14).  Its forward edge is raked `DV_RAKE` 45° from upright, parallel to the
    pane's rear edge and `DV_GAP` (0.35 ft) aft of it, so both frames show with an even, slim
    pillar.  The aft edge leans aft at the top: about 1.43 ft wide at the foot and 0.37 ft at
    the head.  There
    is no other window between it and the forward pane.
  - **Rear window:** `p3` is at z 9.18–9.87, y 0.88–2.18, a little taller than the DV window
    (the user).
  - **Its head** reaches round onto the roof's curve (`GLASS_SIDE_X` 1.4).
  - **Flattening:** the forward panes' flattening (`flat_weight`) fades out at the DV opening.

## 2e. Further fittings (photographs and PN drawings)
- **Window frames:** the forward panes have black bolted frames, which also form the corner
  pillars; there are no separate pillar bars.  The DV and rear windows have plain,
  unbolted frames, and the DV window has a latch rod along its forward edge.  The forward panes'
  feet reach nearly to the glareshield's ends (checked against
  reference/dominie_cockpit_bare_metalwork.jpg from midway between the seats, level with the
  glareshield top).
- **Air vents:** white plastic eyeball vents (punkah louvres) at the glareshield's ends.  The
  ball swivels in its bezel and the nozzle twists to open or shut.
- **Radio console:** two columns.  On the left: the auto-pilot, then the NAV and COMM
  controllers (frequency window, concentric tuning knob, VOL), then ADF 1 and ADF 2.  On the
  right: the UHF controller (MANUAL knobs under digit windows, CHAN ring 1-18 / G / M, function
  switch, VOL) and its channel card; at the foot of the right column, left of the flight control
  selector, the HF controller (Fig G item 10: a frequency window over four knobs, function switch,
  RF SENS; `HF_PLATE`), drawn but not worked (the user).
- **Radio switch panel** (PN Pt I Ch 13 figure; Fig G items 1, 2): at the foot of the left column
  (`RSP_B`), the I/C master, MKR HI/OFF/LO and IFF master toggles; beside it the square VERT GYRO
  light, which is the PUSH FAST ERECTION button.  To make room the four controllers above sit
  0.09 ft apart (`RADIO_PLATE_H`).  The ADF controllers stay on the console (the real ones are at
  the navigators' station).
- **Review against Figs B-H** (the user, 2026-11-28): added the DOOR OPEN light and HORN ISOLATE
  button (Fig C items 23, 21), the INV 1 / ESS / INV 2 lights and the MACH/ASI TEST switch (Fig H
  items 51, 25: both present in the overhead photograph, the second 26 V switch blanked there, so
  not added), the FIRE panel's own lamp (Fig C item 7), the stowed gust lock (Fig E item 15) and
  the PRESSN O'RIDE lever (Fig G item 19).  Moved where the PN puts them: each regulator's SUPPLY
  and NORMAL/100% levers onto its box, the OXYGEN COCKPIT valve to the LOX pack in the vestibule,
  SLAVED/DG to the navigators' latitude controller (Fig J 28), the DUMP VALVE lever to the
  left-hand side of the co-pilot's seat.  `tools/check_clicks.py` checks the click spots.
- **UHF works through X-Plane's COM 2** (the user: X-Plane's ATC is VHF only): presets 1-18 hold
  VHF frequencies in `uhf_channels.txt` in the aircraft folder, which the install never removes;
  G is 121.5; M is a true UHF frequency and silences COM 2.  The intercom stays unworked (the user).
- **ASI:** two pointers.  A long one goes once round for each 100 kt against the 0–9 outer ring,
  and a short one reads hundreds on the inner 100–500 scale.  KNOTS is set vertically.
- **Zero reader heading selector:** a heading scale across the top behind a big white course
  arrow, OUTBOUND and INBOUND either side, PITCH and the selector as white levers low down.
- **Co-pilot's fuel items** (Fig D items 4, 10, 13; PN Pt I Ch 2 paras 12-14): the FUEL TEMP gauge
  (`fuel_temp`, -60 to +60 C) left of the OAT gauge, the same size; the FUEL DE-ICE three-position
  toggle (`FUEL_DEICE_SW`: AUTO up, OFF, MANUAL down; dataref 2/1/0) between the LP PUMP switches;
  two FILTER ICE press-to-test lights between the FUEL LP lights (amber: colour not in the PN).
- **POWER LOSS indicators:** pressure gauges on each engine's jet pipe (PN Pt I Ch 4).  Each
  reads its own engine; compare the two at the same power setting.
- **Control columns** (PN Pt I Ch 5 Fig 1): the column is broad at the foot and tapers up.  The
  handwheel is a ram's horn with no stem: each arm curves up from the hub to an apex (0.28 ft
  out, 0.49 ft up), then runs out and slightly down to a tip (0.56 ft out).
- **Seats** (PN Pt I Ch 8 figure): grey painted metal, with a box pedestal, a rounded pan, folding
  armrests and a side lever.  The cushion is notched at the front.  The cushion and the tall
  round-topped back have sheepskin covers (the `sheepskin` tile).

## 2f. Settled decisions: do not regress
These have been corrected before.  Check them before changing anything nearby.
- **Magnetic indicators are always venetian blinds** (`venetian_mi`), never flat state tiles.
  They have:
  - a housing 8 mm (`MI_PROUD`) proud of the panel, with a clear window (cockpit_glass.obj);
  - five slats (`MI_SLATS`);
  - a near-square window (`MI_W` × `MI_H`, 0.064 × 0.058 ft) inside thin black walls (`MI_RIM`, about 1.5 mm) with slightly rounded
    corners, 8 mm deep, and a clear plastic cover across the front (photograph of the AIR VALVE
    indicators, Fig D; the user's description);
  - a slat face for each state, turned by the dataref.  The off face has a few broad black and
    white diagonal bands at 45°, about 3.5 periods across the window.  Only a hairline shows
    between the slats.

  Only the flags inside instrument faces (`label` None in `AP_MIS`) are tiles.  Every magnetic
  indicator, including the AIR BRAKE pair (Fig C item 19) and the roof's valve indicators, is
  this same part.  **The slats stand vertically**, side by side, each turning about its upright
  axis.
- **CAGS and FIRE panel:** a real-size frame, 1.4 × 0.16 ft, laid out by `FIRE_A`, with legends
  painted by `paint_fire` under and over each item.  Its parts get no automatic legends.  Never
  scale the frame (`ScaledFrame`): the legends would then be misplaced and run off the edge.
  - **Size and place** (checked against `dominie_cockpit_4.jpg`, scaled from the engine gauges
    under it; `reference/photomatch/dominie_cockpit_4.json`):
    - The plate is 1.37 × 0.23 ft (a -0.73..0.64, b ±0.115).
    - **Its top is level with the top of the glareshield's vinyl roll beside it**
      (`FIRE_TOP` = 1.48; the user).  The photograph's scaling had put it 0.21 ft higher.
    - Its frame is centred `FIRE_X` = 0.08 ft right of the centreline, the fire controls' centre
      in both colour photographs.
    - It runs further left (for CANCEL) than right.
    - Its face is at z 7.19 (`FIRE_Z`), half its depth nearer the nose than first built (the user).
    - Items (`FIRE_A`): CAGS ±0.565, ENG FIRE ±0.425, BELL ±0.305, SHOT ±0.18, EXT FIRED ±0.06,
      CANCEL -0.69.  Red plate |a| < 0.495.
    - Across, matched to within 2 px (sides, lamps, guards) at 186 px/ft.
  - **Mounting:** no shroud, pod or recess (the user, photograph).  The panel is a plate
    `FIRE_THICK` deep with slightly rounded corners (`FIRE_CORNER_R`).  It is mounted straight
    on the glareshield's bare metal (`COL["alu"]`).  The glareshield's vinyl, about 15 mm
    over the metal, steps down sharply into the panel's sides over `FIRE_TAPER`.  The metal
    under the panel meets the plate's foot: no gap.
  - **CAGS lights:** 2.1 × the usual lamp size (`LAMP_SCALE`): about 0.12 ft across, as
    measured in `dominie_cockpit_4.jpg`.  No legends, as in the photographs.
  - **Fire lamp sizes** (measured in `dominie_cockpit_4.jpg`): ENG FIRE 1.75 ×, about
    0.107 ft across the sleeve's nut.  EXT FIRED 1.15 ×, about 0.071 ft.
  - **Red plate:** the plate behind the fire controls (|a| < 0.47, `FIRE_RED`) is painted red.
    The CAGS lights and CANCEL switch sit on black.
  - **Face:** **upright, square to the floor** (`_FT` = 0; the user).  The pod's top runs
    forward, nearly level, into the glareshield, so that it clears the face.
  - **Guards:** each SHOT selector has a flip-up guard (`GUARD`), with yellow and black
    diagonal stripes (`GUARD_TILE`).  The guard is one piece of sheet (the user):
    - **Hinge:** just atop the plate, on its top edge (`GUARD_HINGE_D`), never floating in
      front of the face.
    - **Bend:** from the hinge the sheet bends out through a quarter circle about the panel's
      horizontal, radius 0.071 ft.  That is 25 % tighter than the first; never curved about the
      vertical.
    - **Flat:** below the bend it runs flat down the panel's full height (photograph: about
      0.128 × 0.235 ft).
    - **Slot:** a short slot (`GUARD_SLOT`) lets the selector's lever through when the guard
      is down.
    - **Sides:** open; never a folded box.
    - **Use:** it must be lifted (`hs125/fire/guardN`, `hs125/ui/fire_guard`) before the
      selector will move.  It closes only with the selector at OFF.
- **Radio console** (PN Pt V Fig G): one panel, 75° from the horizontal and as wide as the centre
  panel (`RC_W` 0.62).  It runs from just under the centre panel's lamp row down to the
  pedestal.  Its parts:
  - **Top left quarter:** the SEP 2C auto-pilot (`CONSOLE`).
    - Shapes from PN Pt I Ch 7 Fig 1 (the user asked for the drawing): pull switches `AP_PULL_R`
      0.046 ft, 0.04 proud, a bar across a dished face (`pull_knob_mesh`); small knurled knobs in
      collars (`knurled_trim_mesh`); BANK a pointer knob (`pointer_knob_mesh`, `AP_BANK_L`);
      PITCH a rocker across a landscape frame, DOWN and UP lettered downwards at its right;
      ENGAGE in a deep bezel kept below the button's face (they z-fought when level); round
      lugs past the face's corners.
  - **Below that:** the VHF (Fig G item 4), VOR (3) and ADF controllers (`RLEFT`).
  - **Right column** (`RRIGHT`): the Decca log controller (6), the UHF controller (7) and the
    Mk 7 compass controller (8), carrying compass sync, MARKER and the flight control selector.
- **Pedestal:**
  - **Width:** as wide as the radio console (`PED_W`).  The quadrant stands in the middle, with
    shoulders a step lower either side.  It starts at the console's foot (`PED_Z0`).
  - **Airbrake:** a flat bar that kinks diagonally right, with a horizontal black cylinder handle
    centred over the slot.
  - **Throttles:** flat bars with white plastic discs on top.
  - **Flap:** toward the rear and right of the quadrant, with a white wing-section handle (flat
    side down) and the button on top of the bar.
  - **Handbrake:** a round rod with a shrouded button; the shroud has a thumb recess at the rear.
  - **Cocks:** cylindrical handles (red).
  - **Aileron and rudder trims:** large fluted handwheels, like the nosewheel steering handle.
  - **Elevator trim:** a large 3-spoke wheel on the port side.
- **Panel paint:** one grey for all the panels (`COL["panel"]` 116, 120, 124), between the old
  roof and instrument panel greys.  Matt finish on sheet metal that has been repainted many
  times (the user): `spray_paint`, seeded so every build is the same.
  - **Even finish:** it should look evenly painted (the user).  The large-scale tone varies by
    only ±1.5 levels.  The grain is crisp single texels, faint.  Never blur the paint: it looked
    smeared.
  - **Patches:** touch-up patches with sharp edges, a shade lighter and slightly proud.
  - **Chips:** about 1.75 % of the area, toned down by half (the user): a chip's colour is
    halfway between the top coat and what it shows, and its step is half as deep.  They are
    ragged and clustered in worn areas, showing a bluer older coat.  A few go through to
    zinc-chromate primer, and rarely to bare alloy.
  - **Height:** each coat is a small height step in `P.height`.  The normal map is built from
    it at the full 4096 size, so the chip edges stay sharp.  Specular is low (matt).
- **Battery selector clicks:** its legends on the half-disc (INT START, NORMAL, EMERG) are
  invisible click spots (`ATTR_manip_radio` on `hs125/sw/bat_sel`), because the lever is hard
  to drag (the user).
- **Port console top** (PN Pt V Fig E, the red line; the user; `CONSOLE_PROFILE_PORT`):
  - **Aft half:** flat (z 8.6–10.4), with the switch plate PORT (z 8.6–10.0) and the chart
    recess (`CHART_RECESS`) behind it.
  - **Down-slope:** about a third (to z 7.62, y -0.90).  On it:
    - the nosewheel steering handwheel, 2.5 × its first diameter (`NWS_K`), on a raised housing
      whose face tilts aft at 60° (`NWS_HOUSING`);
    - forward of it, the 1st pilot's station box (Fig E item 7; `STN`), shrunk to 0.85
      (`STN_K`) to fit across the console.  It is never on the wall.
  - **Up-slope:** carrying the oxygen pressure gauge (item 8, outboard) and contents gauge
    (item 9, inboard) on `PORTG`, to the small sloping panel at the front (`PORTF`).  That panel carries items 10–13: the
    CRASH SERVICES light and ISOLATE switch, the INT START AVAILABLE light and FAN ON.  The
    battery moulding's small panel keeps only the Standby Relay and the knob.
  - **No wall lining** (the user): the slab above each console, sloping back to the wall, and its
    armrest moulding with the hand tray matched nothing in the photographs and got in the way.
    They are gone, and the shell wall runs down to the console.
- **Windscreen openings** (the user: the shell clipped some frame edges and fell short of
  others):
  - **Same surface:** `pane_fields(z, th, k)` measures each opening on the surface being cut
    (`k`), so the shell's cut lies under its frame.
  - **Forward pane:** its opening is exactly the bolted frame's inner outline, in the
    unrolled (u, y) layout (`fwd_poly`), never clipped at a fixed station.
  - **Wrap-round:** the forward pane itself wraps round the corner (no separate opening) and
    meets the DV window at a slim pillar.
  - **Shell near the windscreen:** round the forward panes the shell swells from the inside
    skin (0.955) to 0.995, so it meets the frames on the wrap-round.
  - **Shell near the side windows:** it swells the same way round the DV and rear windows
    (blending over 0.8 ft), because their heads reach the outer skin where the roof curves in.
    Their frames hug it, at 0.03–0.09 ft deep.  (The user saw sky between the wall and the
    frames' tops when the wall stayed at the inside skin.)
- **Windscreen struts** (the user; reference photograph from the seats; `windscreen_struts`):
  - **What they are:** folded, riveted sheet-metal channels, one each side.  The web faces aft
    and the flanges fold forward.
  - **Where they run:** from the cockpit wall 200 mm aft of the instrument panel
    (`STRUT_Z_WALL`), inboard and forward, parallel with the forward panes' foot, to an apex on
    the centreline forward of the centre panel.  That end is hidden under the glareshield.
  - **Why the panels are cut down:** outboard of |x| ≈ 1.3 the struts are aft of the panel
    plane.  So the side panels' tops are cut down under them while the glareshield runs
    straight.
  - **Size and height:** thin, a 0.09 ft web at y 0.83–0.92 (`STRUT_Y`) with 0.05 ft flanges.
    It sits clear above every side panel top: it must never clip the panels (the user).
  - **Gap:** there is an open gap between the side panels' tops and the glareshield.  The
    glareshield's wings are lifted (`lip_y` lo 1.66), with no dark backing, so the struts show
    behind the panels (the user).
  - **Sweep:** that of the pane plane (`flat_plane`), about 64° from the centreline.  The user
    estimated 50°.  But the three-view's corner pillar and the panels' cutout (kink at |x| 1.24)
    both fit about 64°.  At 50° the panes would meet the side skin up to 1 ft further aft, over
    the direct-vision windows.  **Settled: keep 64°** (the user).  Never re-angle the windscreen to 50°.
- **Starboard console** (PN Pt V Fig F; the user): **the same shape as the port console**.  From
  front to rear:
  - **Front panel** (`SIDEF`): INLET DUCT gauge, AIRFRAME DE-ICE time switch
    (`hs125/sw/deice_prime`, 0–8 min, runs the pump) and FAN ON.
  - **Station box:** the co-pilot's (`STN2`, decorative) on the down-slope.
  - **IFF controller and coder** (`SIDEI`): aft of the station box, the controller forward.
    Their art reuses SIDE's atlas area aft of `SIDE_PLATE_A`.
  - **Cup holder** where the top flattens.
  - **Switch plate** (`SIDE`, cut to a -0.05..0.7): oxygen switches and gauge, DUMP VALVE.
  - **Chart stowage** pocket aft (z 10.02–10.38).
- **Aileron and rudder trim indicators** (PN Pt I Ch 5 paras 3 and 4; the user): strip
  indicators, not dials.
  - **AILERON TRIM** (`AIL_STRIP`): a straight window across the pedestal above its handwheel,
    with the line sliding L–R.
  - **RUDDER TRIM** (`RUD_STRIP`): a window curved round the forward side of its handwheel,
    with the line swinging L–R.
- **Oxygen regulators** (PN Pt V Figs E item 2 and F item 9; the user): grey boxes on the rear
  bulkhead (z 11.0), outboard above each console's aft end (`REG_X`, `REG_Y`, `REG_Z`).  Their
  dial and knob face **forward**.  The mask hose runs down to the console and the lead runs off
  the top.  Never on the side lining facing inboard.
- **Trim indicators are strip indicators, not dials** (the user; photograph).  The elevator one
  is done first (`ELEV_STRIP`):
  - **Place:** on the **top of the pedestal's port shoulder**, just inboard of where the
    handwheel's rim rises above it (photograph from aft of the pedestal; the user).  Never on
    the pedestal's side.
  - **Housing:** a small one (`etrim_housing`), its top curved about the handwheel's axis
    (`ELEV_STRIP` radius 0.42).  On the top, a long narrow window runs fore and aft, with
    ELEVATOR TRIM printed along it and NOSE DN / 0 / NOSE UP beside it (art: `ETRIM`).
  - **Line:** a white line on the indicator wheel's edge shows in the window.  It is at the
    forward end at full nose-down trim and at the aft end at full nose-up.
- **Battery:** 4000 W·h (`acf/_battery_watt_hr_max`, 4 × the default; the user): a single
  start must not visibly pull the volts down.
- **Seats:**
  - **Width:** 1.5 × the earlier width (`SEAT_W`; cushion about 1.23 ft wide).  Each seat's
    outboard armrest is against the side console (`SEAT_X`), leaving the widest gap between the
    seats to climb through (the user).  The yokes, pedals and eye points stay at x ±1.15.
  - **Pan:** large enough to sit on.
  - **Back:** leans 18° aft (`SEAT_TILT`; positive tips the top aft).
  - **Covers:** sheepskin over grey metal.
- **Window frames:** bolted on the forward panes only; there are no pillar cylinders.
- **Flap lever handle:** a very fat wing section (3.4 × the profile's thickness; the user doubled it from 1.7), flat side down, its
  rounded leading edge forward.
- **Battery selector:** the lever is twice the first estimate (`BAT_LEVER_K`), and so is the half-disc housing (`BAT_K`; its legends are stretched to fit).
- **1st pilot's altimeter:** counter-pointer type.  One pointer goes once round each 1,000 ft
  against a 0–9 scale, with drums for the 10,000s, 1,000s and 100s (`ALT_DRUMS`).  The
  co-pilot's Mk 19F keeps three pointers.
- **Artificial horizons:** Mk 3, an all-black card with a thin white horizon bar, short pitch
  marks and the bank scale round its top, behind a fixed white W aircraft with a centre dot.
- **Undercarriage indicator:** a round housing with a bezel.  Six half-size lamps sit on a ring round
  the locking knob (white bar): reds across the top under UNLOCKED, greens across the bottom over
  LOCKED DOWN (`_gear_ring`, `LAMP_SCALE`).
- **Roof tunnel:** a fairing along the roof's centre line from the roof panel's housing to the
  rear bulkhead, blended into the roof (`TUNNEL`).
- **POWER LOSS gauges:** each reads its own engine's jet-pipe pressure.  They never show the
  difference between the engines.

## 2g. Exterior lights (PN Pt I Ch 1 circuit breakers; photographs; the user)
- **Model:** X-Plane 12 parametric lights in `exterior.obj` (`exterior_lights`): a `_pm` and a
  `_bb` of each, as Laminar's own aircraft.  The landing and taxy lamps light the ground
  themselves.
- **Landing and taxy lamps:** side by side in each wing's lower leading edge at about half span
  (`S.LANDING_LAMP_X` 10.4, `TAXI_LAMP_X` 9.8; dominie_view_from_nose_starboard.jpg).
  - Landing: 400,000 cd, a 9° half-angle, a little down.  The L and R switches each work their
    own lamp (`landing_lights_switch[0..1]`; never write `landing_lights_on`, which X-Plane ties
    to the first lamp, so the R switch lit both).
  - Taxy: 50,000 cd, 22°, toed in.  Each switch works its own lamp (the user): X-Plane has one
    taxi switch, so they are generic lights `generic_lights_switch[5]` (L) and `[6]` (R).
- **Switch clicks:** every cockpit switch dataref must be in `sounds.CLICK_DREFS`; the list only
  reaches X-Plane through `python3 tools/build_sound.py` (FMOD) and a rebuild.
- **Navigation lights:** port red and starboard green in the wingtips (400 cd, 110° from ahead),
  and a white tail light on the tail cone.
- **Anti-collision** (the user): a beacon on the fin's tip (Upper, `UPPER_BEACON_Z`, 0.9 ft aft
  of the tip's leading edge: the knob on the fin top in PN p12's side view) and one on the belly
  (z 13.5, Lower).  Each shows the colour its own WHITE / OFF / RED selector is set to; there
  are no separate strobes.  Each colour is an X-Plane generic light (`ACOLL_INDEX`:
  `generic_lights_switch[1]`, `[2]` Upper red and white, `[3]`, `[4]` Lower).  The panel
  script flashes them as rotating beacons, about 45 a minute, out of step.  X-Plane's own
  beacon switch is on when either is lit.
- **WING (ice inspection) lights** (the user; fanakit 33): a round lamp in each side of the
  fuselage, below the roundel and ahead of the door (`ICE_LIGHT`, z 9.95, y -1.73), shining aft
  along the leading edge, aimed at x 8 (`ICE_AIM_X`; `generic_lights_switch[0]`).  A flush chrome
  ring, a reflector and bulb, a flat clear lens (`fittings`; placed on the skin by `skin_hit`).
- **Lamp windows** (`LAMP_WINDOWS`, `lamp_window`): the wing's skin is open round the leading edge
  (back to chord fraction `top` above, `bottom` below), a dark recess behind, and the opening
  closed by a clear cover that is exactly the skin it replaces.
  - Landing and taxy lamps: one moulded cover in the lower leading edge for both (fanakit 25),
    x 9.3-10.95, back to 0.09 chord below; a chrome paraboloid reflector and bulb for each
    (`reflector`, radius `LAMP_R` 0.15 ft); a riveted metal frame painted round the opening.
  - Navigation lights: a red or green bulb under a clear cover in the leading edge at the tip
    (fanakit 28), x 22.35-23.4, bulb at `NAV_X` 22.9.
- **Beacons and tail light:** a dark base, a chrome reflector and lamp, and a clear dome.
- **Clear covers and domes** are in `exterior_glass.obj` (blended; its own 16 px texture, a faint
  blue clear swatch, gloss 252): the exterior atlas has no alpha.

## 2h. Exterior paint and shape (walkaround photographs; RAF Museum record; the user)
- **Scheme (the user):** the red/white/grey training scheme, worn by the fleet from 1965 to
  1997 (RAF Museum record of XS709: natural metal with dayglo bands only at delivery, "quickly
  replaced on the type during 1965 by the red/white/grey scheme"; black from c. 1997).  Pattern
  aircraft **XS726 "T"** (reference/walkaround/xs726_*.jpg), short pre-upgrade nose, six cabin
  windows a side.  Leave off the museum's 9273M maintenance serial.
- **Fuselage:** gloss white above.  A broad signal-red band down each side from the nose to the
  tail cone: its top edge just under the cabin windows, its bottom edge round the wing-root
  fairing.  Light aircraft grey belly below it.
- **Nose:** a black anti-glare panel from the windscreen forward, tapering to a point near the
  tip.  The red band sweeps up under it.  A white "T" on the red under the flight-deck windows.
- **Markings:** a type D roundel (red, white, blue) on the red band aft of the door; roundels on
  the wings.  A small red first-aid cross by the door; yellow latch marks on the nacelles.
- **Fin:** white, with a red band two-thirds of the way up carrying a white "T".  The fin flash
  (red, white, blue, swept) above it at the top.  The serial XS726 in black on the white below.
  White bullet fairing at the tailplane junction.
- **Nacelles:** white crown over the top third, red below.  The jet pipe and its fairing are
  bare steel with a joint ring, heat-stained.  Grey pylon.
- **Wings and tailplane:** light grey-white, the flaps the same; flap track beams with lightening
  holes under the flaps (xs726_2, _9).  **The wings are light aircraft grey above and below**
  (the user).  The tailplane is white.
- **How it is painted** (`exterior.paint`): a 4096 x 8192 atlas at 84 px/ft, projected per part
  (fuselage and nacelles from the side, wings and tailplane in plan).  The starboard side has
  its own mirrored regions, so lettering reads from both sides: the fuselage (`R_FUS_S`), the fin
  (`R_FIN_S`) and the wing's underside (`R_WBOT_S`).  The nacelles, tailplane and wings' upper
  surfaces are shared by both sides: only symmetrical markings there.  The band and anti-glare
  outlines are the `RED_TOP`, `RED_LOW` and `ANTIGLARE_LOW` tables.
- **Liveries** (`liveries.py`; the user's sheets in reference/liveries/, Mike Keep's "BAe HS.125 /
  Military and Dominie camouflage and markings" with the BS 381C colour key).  Each scheme is a
  table entry; the first, XS726 "T", is the aircraft's own texture, and the build paints the rest
  into `liveries/<name>/objects/` (exterior.png and _NML; the lit texture is the aircraft's own):
  - **XS710, 1965:** painted aluminium; dayglo orange fin, outer wing panels and nose band aft
    of the white radome; white roof fairing, light grey lower fuselage; serial black on the tail
    cone aft of the jet pipes; polished metal leading edges, flaps and flying controls.
  - **XS738 "L", No. 1 ANS, May 1967:** the revised training scheme (white, light aircraft grey,
    signal red); the 1 ANS crest aft of the door; a light blue panel of white stars above it.
  - **XS735, College of Air Warfare, 1968:** "ROYAL AIR FORCE COLLEGE OF AIR WARFARE" in black
    above the windows; the CAW emblem on the port side only.
  - **XS733, RAF College Cranwell, 1975:** the RAFC crest each side; a light aircraft grey stripe
    along the top of the red band; the fin's base arctic blue, edged roundel blue.
  - **XS709 "M", No. 6 FTS, 1982:** white code letters on the nose and fin.
  - **What the revised scheme adds to XS726's** (all four): a grey radome, the fin red above the
    tailplane, a grey tailplane, polished metal leading edges, flying controls and rear of the
    nacelles, and the serial in black under each wing.  Its letters run along the span, with the
    first letter outboard and the feet aft under the starboard wing and forward under the port.
    The roundels move outboard of the serial.
  - **XS728 "E", 55(R) Squadron, black scheme** (the user; not on the sheets; from walkaround_fanakit
    16-19, 36-38 and xs709_15, _16): gloss black, with a white roof from the windscreen's head to
    the fin.  Light grey wings with polished leading edges.  Black nacelles with red intake lips.
    Black fin and tailplane, the flash, a white code and serial, and the squadron's white disc above
    the tailplane (`sq55`, simplified).  The real aircraft in this scheme had the long upgraded nose.
  - **Left out:** the sheets' CC.1, CC.2, CC.3 and Series 1 aircraft, which are other airframes.
    The unit crests are simplified drawings (`EMBLEMS`), not copies of the badges.
  - **Picker icons** (the user): `tools/render_icons.py` renders each livery in Cycles, the
    aircraft ahead and to starboard, gear down, door shut, on a transparent background as
    Laminar's.  It writes `src/icons/<serial>.png` at 1600 x 900.  The build makes
    `Dominie_T1_icon11.png` (800 x 450) and `_icon11_thumb.png` (174 x 107, cropped to the
    aircraft) from each: in the aircraft folder for XS726, and in each livery folder for the rest.
- **Materials** (`exterior_NML.png`, NORMAL_METALNESS): gloss paint (gloss 190), the matt black
  anti-glare panel (45), bare steel jet pipes (F0 225, heat-tinted), glossy glass.  Panel lines are
  grooves in the height map, with rivet rows beside the frames, stringer laps and wing spars.
  Faint grime, with streaks running aft under the belly and wings.
- **Shape so far** (`exterior.py`):
  - **Ventral fairing** round the wing's centre section, up to 0.5 ft below the fuselage
    (z 13.5-33; xs726_9).
  - **Pylons:** thick aerofoils from the fuselage side into the nacelles (xs726_10).
  - **Airbrakes** above and below each inner wing ahead of the flaps (HS125-S p145).  The upper is a
    plain plate rising 45°, the lower a perforated one (fanakit 22, 29) dropping 50°.  Both hinge at
    their leading edges, driven by `speedbrake1_deg` of the inner panel.
  - **Gear:** painted upper legs, chrome oleos, torque links ahead, twin wheels with rounded tyres
    and hubs (fanakit 20, 24, 26).
  - **Gear doors** (the user; PN Pt I Ch 5 para "Undercarriage - general"):
    - **Nose:** the nosewheel retracts forward and is faired by two doors hinged to the nose
      structure and worked by the retracting mechanism.  Each is the belly's own skin (shape and
      paint, so every livery's) from the centreline out to its hinge at the bay's side
      (`NOSE_BAY`).  They open outward and down to 84° in the first 5 % of the leg's travel
      (`NOSE_DOOR_OPEN`: the wheel only clears the belly in the last few per cent, so retracting
      they close behind it), and hang open beside the leg while it is down (fanakit 26).
    - **Main:** each unit retracts inward into a well in the wing, covered by a fairing hinged to
      the wing and attached to the leg.  The fairing is the patch of skin the leg lies against
      when up, carried on the leg, so it closes flush as the leg folds in.  Retracting, the gear
      twists so that the inner wheel lies over the outer.
    - **Wells:** dark while the gear is down (hidden when up): the nose bay, each main leg's
      slot and a round well for its wheels.
    - `SkinQuery` gives the skin's underside (height and texture coordinates) at any point in plan,
      from the fuselage, wings and flaps at rest.
    - Check renders with the gear at any position: `blender -b -P tools/render_icons.py --
      --check out.png "x,y,z:tx,ty,tz" '{"sim/flightmodel2/gear/deploy_ratio[0]": 0.25}' [serial] [lens]`.
  - **Fittings:** clear beacon domes on the fin's tip and the belly, the wingtip lenses (red to port, green
    to starboard), the tail light's lens, and the landing and taxy lamp window in each wing's lower
    leading edge (fanakit 25).
  - **Flight-deck glazing:** round the flight deck (z 4-10.3, blending to the spline loft by
    z 2.5 and 12) the exterior skin is the cockpit's own outer skin (`cockpit.flat_point`,
    straight-line sections), cut open along the panes' outlines (`cockpit.glass_field`).  The
    cockpit's frames, shell swell, rain glass and flight deck fill the openings: never paint
    glass over them again.  The cabin windows stay painted (there is no cabin).
  - **Anti-glare panel:** back under the windscreen to its rear corner (z 7.25), no higher than
    the windscreen's head (`ANTIGLARE_LOW`).
  - **Nose:** the Pilot's Notes loft (47 ft 5 in, the short pre-upgrade nose).  The walkaround
    three-view is a generic HS125 with other windows: don't fit to it.
- **Nothing inside shows outside** (the user): cockpit structure is clipped to the inside of
  the skin (`inside_skin`, `clip_poly`, `clipped_quad`, `tiled_quad(clip=)`): floor, rear
  bulkhead, panel wall, footwell sides, coaming, console end caps, the roof panel's housing.
  The AO overlay leaves out faces within `AO_SKIN_GAP` (0.1 ft) of the skin, as its polygon
  offset drew it over the exterior paint.  Only the wipers are outside, as they should be.
  Check with `python3 tools/check_skin.py "build/HS125 Dominie T1/objects/cockpit.obj"`.
- **The cockpit is drawn in outside views too:** `cockpit.obj` is attached twice, as Laminar's
  737: flags 2061 (inside views) and 4100 (outside views, without the interior-lighting and
  shadow bits).  2061 alone hid it outside, so the flight-deck windows showed through the
  fuselage; 6157 (one copy for both) drew the whole cockpit over the exterior's paint (the
  user's screenshots).  The fuselage's tail end is capped.  The AO overlay and the instrument
  glass (flag 13, interior-lit) are hidden outside (`ANIM_hide` on `view_is_external`): the
  AO's polygon offset let its dark shading win over the paint round the flight deck.
  `python3 tools/check_skin_mesh.py` checks cockpit parts against the real exterior mesh (the
  flight-deck sections are straighter than the spline loft that `check_skin.py` uses).
- **Fin above the rudder** (xs726_6): the rudder stops below the tailplane; the fin's rear
  third from there to the tip is fixed structure.
- **Aerials** (`aerials`; dom p141 "Layout of navigation components"): every external item in its key
  is modelled except the flush ones (Decca aerial panel, Doppler dielectric panel), whose
  positions and finish are not known.  Also the outside air temperature bulb under the nose (54),
  and static dischargers on the trailing edges (two on each aileron and elevator, two on the
  rudder: xs709_5), which move with their surface (`control(..., wicks=)`).
- **Baked ambient occlusion** (`tools/bake_exterior_ao.py`, `AO_REGIONS`): the wings, fuselage and
  fin, each side on texels of its own.  The tailplane and nacelles share texels between upper and
  lower (inner and outer) skins, so they only occlude.  Moving parts are left out.  Full
  occlusion keeps `AO_KEEP` 0.25 of the paint's light on the wings, `AO_KEEP_BODY` 0.5 on the
  fuselage and fin (the nacelles' shade beside the fuselage read as grime at 0.25).  The bake
  takes about 25 minutes.  Rebake after any exterior geometry
  change: `python3 build.py`, `blender -b -P tools/bake_exterior_ao.py`, build again.

## 2i. Main cabin and vestibule (PN Pt I Ch 8; PN p6 cabin layout; Fig. J; DH.125 brochure)

- **Purpose** (the user): real cabin windows, so the cabin shows from outside; built in
  full, static, with the entry door, cabin views, cabin lighting and the emergency hatch.
  Code: `src/dominie/cabin.py` (cabin.obj, cabin_glass.obj, cabin.png and cabin_LIT.png);
  `src/dominie/holes.py`; `src/lua/Dominie_cabin`; `tools/test_cabin.py`.
- **Size** (DH.125 brochure):
  - main cabin 5 ft 11 in wide, 5 ft 9 in headroom, 19 ft 8 in long;
  - windows 15 × 10 in, upright rounded ovals (`S.cabin_window`, superellipse n 2.6);
  - door 51 × 36 in;
  - aisle 17 in wide.
- **Stations** (ft):
  - the cockpit's rear bulkhead at z 11.0, its aft face drawn by the cabin;
  - the doorway into the flight deck, x ±0.8, y −2.0 to 2.2;
  - the vestibule, z 11.0–14.3, floor at y −2.45 (the door's sill);
  - one step up to the cabin floor at y −1.8, clear of the wing's centre section (its top is at y −1.9);
  - the lining at radius 3.0, inside the 3.17 ft skin, following the taper aft of z 27;
  - the console's face at z 28.4, the table top at y 0.35, the table's front edge at z 27.3;
  - the rear pressure bulkhead at z 29.8.
- **Headroom compromise:** with the floor over the wing, headroom is about 4 ft 9 in, not 5 ft 9 in. The wing's chord plane, y −2.7 at the centre line, is set by the flight model.
- **Layout** (PN p6, Ch 8 paras 3 and 5):
  - **Vestibule:**
    - the entry door to port, z 11.1–14.0 (moved aft of the cockpit bulkhead);
    - the LOX pack, then the chemical closet, to starboard opposite the door, both below the emergency hatch;
    - the curtained wardrobe to port, aft of the door;
    - curtains drawn back at the flight-deck doorway and at the cabin.
  - **Cabin:**
    - the radio rack to starboard at its forward end;
    - rearward-facing seats: supernumerary (−1.45, z 16.7), instructor (−1.45, z 21.2), students (∓1.3, z 26.05);
    - the sextant in the roof, and its stool, at z 23.0–23.55 (`spec.SEXTANT_Z`); its stowage box to starboard; outside, its mounting ring and the periscope's short dome head (window forward) stand on the roof (`exterior.aerials`; the user);
    - air ducts above the windows, a dado rail below them.
- **Emergency hatch** (Ch 8 para 10; XS726 starboard, xs726_8): opposite the door, starboard, z 11.45–13.35, y 0.2–1.75.
  - It has an arched outline, EMERGENCY EXIT / PRESS BUTTON stencilled below, a window in it (`S.cabin_windows`), and a PULL handle inside.
  - The starboard forward fuselage, z 9–15.5, has its own mirrored copy of the paint (`R_FUS_S`) for these asymmetric markings. `R_FUS` itself is shared by both sides.
- **Holes, not paint:** windows, the hatch's window and the door are holes in the skin.
  - Each sits in a patch of rings (`exterior.fuselage`; `holes.holed_grid` for the lining), so the outlines are smooth and nothing cracks.
  - A reveal runs from skin to lining.
  - The glass is outer and inner panes in `cabin_glass.obj` (blended).
- **Fig. J console:**
  - Laid out in the figure's own pixels (`FIGJ`), painted into the atlas.
  - Raised bezels and units on top.
  - At a uniform 198 px/ft, so its square shoulders fit inside the curved section; Fig. J's photograph is a close perspective.
- **Entry door** (Ch 8 para 1):
  - A plug of skin 0.08 ft thick, in the exterior object.
  - It opens by first moving 0.2 ft inward, inside the lining (`hs125/door/ratio` 0–0.3).
  - It then slides 85° up round the fuselage's axis, under the vestibule's ceiling (0.3–1), clear of the opening. The vestibule's port roof lamp is left out and its starboard one moved outboard.
  - Both moves are keyframed (`rot_keys`, `trans_keys`). A two-value ANIM_rotate or ANIM_trans extrapolates beyond its range rather than holding, so the shut door hung 26° low (the user). Never key a partial range with the two-value form.
  - At 0.075 ft inward it slid between skin and lining, and poked out through the flatter sections just aft of the cockpit (the user saw holes above the door).
  - The ladder (para 2) shows only at ratio 0.999 or more, so it appears once the door is fully open and goes as it starts to shut. Its stowed twin, on the supernumerary's seat back, hides meanwhile.
  - Clickable over its whole face, inside and out (`cockpit.cabin_clicks`).
- **Doorway into the flight deck:** the cockpit's rear bulkhead has the doorway (x ±0.8, up to y 2.2). Its curtain, drawn by default, is seen from both sides (the user).
- **Curtains** (the user): every curtain slides (`cabin.curtain_table`, `curtains`), clickable, from `hs125/cab/curtain_set[i]` to `hs125/cab/curtain[i]` over 1.2 s.
  - Index 0 is the flight deck's doorway (drawn by default), 1 the main cabin's (open), 2 onwards each window, the hatch's included (open).
  - OBJ8 cannot stretch a mesh, so each 0.2 ft fold is its own node, translated to its place in the bunch.
  - The window curtains follow the wall 0.07 ft inboard, hang from a rail under the air duct, and bunch just forward of their window.
- **Console finish** (the user: like the pilots' panel):
  - painted with the cockpit's own painter (`CabinPainter` subclasses `cockpit.Painter`): its `spray_paint`, dial style, engraved Hershey legends and lit lettering;
  - 792 px/ft, as the flight deck's 760;
  - a NORMAL_METALNESS map (`cabin_NML.png`).
  - Facing aft, Fig. J's left is starboard (`figj_xy` mirrors it; at first it was mirrored the wrong way).
- **Ambient occlusion** (the user): `tools/bake_cabin_ao.py` bakes the static triangles that `cabin.bake_scene` exports.
  - Moving parts and lenses are left out.
  - The result is a black overlay with the occlusion as alpha (`cabin_ao.obj`, polygon offset, hidden outside).
  - It is stale whenever cabin geometry changes: run `python3 build.py`, then `blender -b -P tools/bake_cabin_ao.py`, then build again.
- **Outside views** (the user): the cockpit's outside copy is `cockpit_out.obj`, the cockpit with the exterior's flags (24), hidden inside, its manipulators and spill lights stripped.
  - Cockpit-flagged copies drawn outside (4100, 6157) still drew parts within inches of the skin over the paint.
  - `cockpit_click.obj` (4100) holds only the door's outside click zone. X-Plane does take cockpit clicks from outside views, and ignores the fuselage when picking, so inside zones must never be in an outside cockpit object.
- **Cabin light outside:** X-Plane's spill lights pass through walls, so the cabin's are short and aimed down (reach about 1.3 m).
  - The light through the windows onto the wings is a light map instead: `exterior_LIT.png`, a soft warm patch under each window on the wings' upper surface, at the cabin lights' level.
  - Everything on that texture area takes the same level (`exterior._glow_levels`).
- **Clicks:** X-Plane takes clicks only from the cockpit object. The cabin's controls are therefore invisible zones in `cockpit.obj` (`cockpit.cabin_clicks`), and the visible knobs animate in cabin.obj.
- **Lighting:** `instrument_brightness_ratio[9..14]` (`cabin.CAB_LIGHTS`) drive:
  - the lenses (`cabin_LIT.png`);
  - their `airplane_inst_sp` spill lights;
  - the console's lit markings (the light parts of its art).
- **Attachment:** `cabin.obj` and `cabin_glass.obj` use flags 24, the exterior's pass, so the cabin never draws over the paint.
- **Checks:** run `python3 tools/check_skin.py` on `cabin.obj`; it must list nothing.
  - Wall cabinets follow the lining (`wall_cabinet`).
  - Flat faces across the cabin are clipped to its section (`section_cells`).
- **Not done:**
  - the Fig. J instruments working;
  - the oxygen regulator boxes at each seat (Ch 9 para 4);
  - a DOOR OPEN light, which the cockpit lacks.

## 2j. Fuse panels, wheels, engines, aerials, exterior AO (the user)

- **Fuse and circuit-breaker panels** (PN Pt I Ch 1 Fig 2, drawn looking aft from the glareshield; the user; `cockpit.cb_panels`): on the forward faces of the rear bulkhead (z 11.0) behind each seat, from the doorway (x ±0.8) out to the skin. **Not** on the doorway's side faces (an earlier mistake).
  - Starboard, behind the co-pilot: radio fuse panel A sits on a face standing 0.2 ft proud of the bulkhead (y 1.28–2.12). Its underside slopes 0.2 ft down to the bulkhead; the user's photograph shows this contour. The panel lights switch is at its inboard top corner, and the fuse panel lamp under the slope.
  - Below that, on the bulkhead: the fuse test lamp (inboard), panel C (eight strips of 12, turned a little inboard), and a blank cover. The oxygen regulator is outboard of C.
  - Port, behind the 1st pilot: panel G, ten rows from 6 to 17 long, short at the top, starting at the doorway edge.
  - The chart lamp behind the co-pilot moved below panel A (y 0.9), and the STORM lamp above it (y 2.3).
  - All geometry, not working.
- **E2B standby compass** (photographs; the user; `cockpit.instruments2`): a ball card in a liquid-filled bowl, **not** a turning flat card.
  - It hangs on a bracket under the dimmer box at x 0, between the WHITE and ROOF knobs (0.2 ft below the dimmer box's underside: `STBY_C` follows `ROOFE`). An earlier box at the post's top was hidden behind the roof panel.
  - Black housing open aft, lubber line, ribbed corrector box above, lighting lead.
  - The heading band (STBYF) reads right to left from aft, as on a whisky compass. It turns about +y by `hs125/ind/stby_hdg`.
- **Entry door** (exterior):
  - Outline (`spec.door_outline`): straight sides, a semicircular top (radius the half-width, 1.45 ft), bottom corners 0.5 ft (PN p12's side view and p6's cutaway; the user). It was a squarish superellipse, then 1.0 ft top corners. Its seam is grooved in the normal map.
  - The plug's rim is the hole's own rim, vertex for vertex. Its face uses the skin's positions and analytic normals, so the shut door is flush and shades as the skin; the user saw a seam when it was sampled separately.
  - There is no window in the door: xs726_8 and _11 and fanakit 33 all show none. An earlier note claiming one was wrong.
  - The door does carry a round flush handle a little below its middle, with TURN AND PUSH / TO OPEN under it, painted on the port side only.
- **Skin cells** are oriented by their whole (Newell) normal. Window-patch edge vertices could make the first three points collinear, which turned cells inside out (holes above the door).
- **Show/hide:** `ANIM_show` alone never hides anything, because a part is drawn unless something hides it. Pair it with an `ANIM_hide` first: this applies to the ladder (`hide -1..0.999`, `show 0.999..1`) and the zero reader's OFF flags.
- **Shadows:** cockpit_out.obj and cabin.obj carry `GLOBAL_no_shadow`. Parts an inch or two inside the skin (bulkhead edges, consoles) were shadowing the sunlit paint through X-Plane's shadow-map bias, which showed as dark arcs and streaks.
- **Intake** (`exterior.paint_intake`, R_ENG):
  - The lip is a polished bare-metal ring (dominie_port_engine), painted on the nacelle's front 0.4 ft.
  - The duct, inlet guide vanes, blades, spinner and compressor face map onto R_ENG strips with *painted* ambient occlusion: the parts are solids of revolution, so AO depends only on depth and radius. The duct darkens to about 25 % at the compressor face, and the blades darken towards their roots. A Blender bake would need unique UVs for every blade and add nothing.
- **Jet pipe:** unpainted stainless, fully metallic. Polished forward, heat-tinted aft (straw, bronze, blue), sooty and dull at the nozzle, with brushing streaks and two weld beads.
- **X-Plane start-up commands** (`Dominie_startup.lua`): replace `sim/operation/auto_board` and `auto_start`, and wrap `quick_start`, as Laminar's A330 does. They work our switches, not X-Plane's.
  - Each engine step waits for STARTER OPERATING to go out before the next START; a START pressed during a cycle is ignored.
  - The Lua test runs auto-start from shut down.
- **Wheels** (`exterior.wheel`, `lathe`): closed solids of revolution, 40 segments.
  - The tyre has rounded shoulders, a bulging sidewall and four circumferential tread grooves.
  - The wheel has flanges, a recessed dish, a hub boss and eight bolts each side.
- **Engines:** 20 fixed inlet guide vanes and a 19-blade first stage with its spinner (`nacelle`), turning by `hs125/eng/fan_deg[e]` (systems script).
  - That shows the real speed (13,800 rpm at 100 %) while slow, and is capped near 6–10 rev/s where it would strobe.
- **Aerials** (Dominie manual p141, "Layout of navigation components"; xs726_8; `exterior.aerials`):
  - on the spine: a swept VHF/UHF blade at z 20, and the rail aerial on two posts over the engines (z 26.6–32.4);
  - the two ADF loop fairings at z 11.2 and 12.9, and the upper IFF stub at z 5.6;
  - the fin tip's VOR/LOC dipole;
  - under the belly: the lower IFF blade (z 24.5), the No 2 ADF sense blade (z 15.2) and the marker plate (z 8).
- **Exterior AO** (`tools/bake_exterior_ao.py`):
  - The wings, flaps and ailerons are baked on their own atlas areas; both wings share them, the aircraft being symmetric.
  - The rest of the airframe only occludes. Gear, doors, ladder, fans, aerials and airbrakes are left out.
  - `exterior.apply_ao` multiplies it into the wings' paint (full occlusion keeps 25 %) when the scene hash matches.
  - After exterior geometry changes: run `python3 build.py`, then the bake, then build again.

## 3. Sheet-metal construction
The panels, consoles, pedestal, linings and glareshield frame are aluminium sheet, about 1–1.6 mm thick.
- **Bends are radiused.**  Any edge that is a fold, not a cut, has an outside radius of about
  3–6 mm (0.01–0.02 ft).  Model it as an arc of 3–4 segments with smooth normals.
  - Only the cut edge of a sheet is sharp.  It is thin, so show it as a narrow edge band or a
    folded-back return flange, not as a thick block.
- **Single curvature only.**  A sheet can be rolled about one axis (a cylinder or cone, as on
  the pedestal quadrant), but never into a dome.
  - In code: `console_body` is the pattern, a filleted section swept along a profile table.  Compound curves come only from moulded or
  padded parts: the glareshield pad, the yoke, knobs, seats and lamp lenses.
- **Profiles, not boxes.**  A console is a folded section: a top, sides and flanges drawn as one
  2-D profile with filleted corners, then swept along a path.  Don't model it as an axis-aligned box.
- **Fixings.**  Panels are screwed or Dzus-fastened onto frames, with screw heads at about
  50–75 mm pitch round the edge and at each corner.  Panels lie flush with a hairline gap, or
  overlap with a visible edge.

## 4. Mechanisms: where things pivot
Each control pivots inside its housing, not on the surface.  Only the part that sticks out moves
visibly, and it moves through a slot or bush.
- **Toggle switches:** the pivot is about 20 mm (0.065 ft) behind the panel face (`TOGGLE_PIVOT`,
  `toggle_node`, `Pivoted`; `slots()` cuts the slot each lever sweeps).  The lever comes
  out through a threaded bush, held by a hex nut and a keyed washer on the panel.  The lever
  rocks about ±12–15° about the rear pivot, so its base slides across the bush hole instead of
  hinging at the face.
  - Ganged switches share a bar across their tips.
- **Quadrant levers (throttles, flap, airbrake, handbrake):** these pivot at the quadrant centre,
  well below the gate (`PED_CY`, `PED_CZ`).  Each runs through a slot in the gate cover.  Model
  the slot and its dark lining, with detents where the PN gives positions.
- **Cock levers:** the larger the lever, the deeper the pivot.  The HP cocks are long levers that
  pivot well inside the pedestal.  The LP cocks are shorter, with shallower pivots.  Each lever
  sweeps through its own slot in the aft face.
- **Rotary knobs:** a skirted knob on a shaft through a bush and nut.  Pointer knobs have a line
  or skirt index.
- **Push buttons and pulls:** these travel along their axis inside a bezel ring.
- **Trim wheels:** the wheel's rim stands out through a slot in the casing.  Its axle is inside.

## 5. Instruments
- **Mounting:** instruments are mounted from behind the panel.  What you see is:
  - the panel hole or bezel ring;
  - a lip 2–4 mm proud of the panel;
  - the glass recessed 3–6 mm behind the lip;
  - the face recessed about 10 mm behind the glass.
- **Case sizes:** 3 ATI (3⅛ in, about 80 mm) for the main flight instruments, and 2 ATI
  (2¼ in, about 57 mm) for the smaller ones.  A square-flanged case has four mounting screws
  near the corners.
- **One generator:** every round instrument uses one parametric bezel, `bezel_mesh(fr, r, kind)`,
  driven by the `DIALS` table.  It produces the lip ring, the recess wall, the glass disc (blended)
  and the screws.  A new instrument is a table row, not new geometry code.
  - Status: the glass is a disc in `cockpit_glass.obj` (blended), just inside the lip (`GLASS_D`).
- **Depth (the user: deeper bezels, faces not 2D):** the faces stay painted on the panel, so the
  depth is built forward of it.  The case front stands `BEZEL_H` 0.03 ft (9 mm) proud, with a
  rounded lip, a crisp inner chamfer and slotted screws.  Needles are solid (`needle_mesh`): a
  ridged white top `NEEDLE_D` 0.010 ft off the face (each further needle `NEEDLE_STEP` 0.003
  higher), with dark side walls; hubs are domed bosses (`hub_mesh`) standing above them.
- **Moving parts in relief:** the horizon cards are domed (`dome_card_mesh`, crown 0.018 ft) and
  sit back in a well behind the panel (`HORIZON_DEPTH`); the fixed aircraft is a raised bar.
  The compass and RMI cards are dished, the scale ring bevelled up to the rim
  (`dish_card_mesh`), under a raised white lubber wedge (`lubber_mesh`).  Every rotating card's
  bezel carries its wall down into the well (`CARD_WELL`).  Counter digits are curved like their
  drums (`DRUM_BULGE`) inside a raised black window frame with bars between drums
  (`counter_window`).
- **Scale numerals** (dominie_cockpit_5.jpg; the user): large and heavy, the condensed bold
  (`P.num`); a stroke of 1% of their height thickens only large ones (4% was a little too bold:
  the user asked for about 75% of that thickness).  Each is up to `NUM_MAX` 0.31 face radii high, but no wider
  than 70% of the gap to the next numbered mark (`num_px`); a dial's `FACE` entry can cap it
  (`num`: both altimeters 0.24, where the drum window and FEET leave no room).
- **The basic-T outline** (dominie_cockpit_5.jpg; the user): a 1.5 mm white line painted round
  each pilot's ASI, horizon and altimeter and down round the compass below the horizon; the Mach
  meter and VSI stay outside (`T_GROUPS`, `t_outline`).  Each edge sits `T_MARGIN` off the
  bezels or halfway to a closer neighbour; the pilot's foot runs along the top of the yellow
  oil-gauge placard.  To make room, the co-pilot's OAT and FUEL °C gauges went up (b 1.413,
  1.44) and the co-pilot's ASI and altimeter down 0.012 ft.
- **Night lighting spread** (the user: a little wider): the flood cones were opened by 10–17°
  and their reach by about 20% (`_flood_table`).

## 6. Scale anchors for photographs
Use these to scale a photograph or a PN figure before you measure anything from it:
- 3 ATI case: 3.125 in (0.260 ft) across the bezel opening.
- 2 ATI case: 2.25 in (0.188 ft).
- Toggle lever: about 25 mm (0.08 ft) proud of the panel.

## 7. Shapes recorded from the photographs (confirm with the user if unsure)
- **Side consoles:** these run from the rear of the cockpit to the instrument panel.  The top runs
  gently downhill going forward, then sweeps up where it meets the panel.  Model it as a profile
  swept along a path with that curve, not as a flat shelf.
  - Status: modelled from the `CONSOLE_PROFILE` table (`cockpit.py`) as described.  Not yet
    checked against a side-on photograph or sketch.
- **Roof panel:** tilted 35° down towards the pilots, centre (0, 2.41, 8.0).
  - Its forward edge (y 2.2, z 7.7) and the dimmer box under it are level with the top of the windscreen frame, so the whole windscreen shows below (dominie_cockpit_bare_metalwork; the user). At 40° and centre y 2.21 it hung into the glazing.
  - The roof curves down outboard, so its top corners stand up to 0.07 ft above the roof's lining. The panel is boxed into the roof: the lining has an opening over it (`ROOF_HOLE`, cut by `shell()` on grid lines of its own), and the housing's walls (`roof_back`) run from the panel's four edges up past the lining (to 0.07 ft above it, still inside the outer skin). Before that, the corners fought with the lining and the sides were open (the user). The roof tunnel starts at its top edge.
  - The dimmer box keeps its upright face and downward-facing knob face, so it is presented to the pilots as before.
  - The two forward rows of switches sit 0.035 and 0.015 ft further up the panel than the photograph's measure (`_roof`), so their legends clear the edge (the user).

## 8. Accuracy targets
- **Panels:** controls within about 5 mm of the PN figure position, once the figure is scaled by
  its instruments.
- **Structure:** within about 15 mm of where the photo-matched overlay puts it
  (`photo-match` skill, once that tool exists).

## Wing dihedral
- 4° on the chord plane (`spec.WING_DIHEDRAL`), in both the exterior and the flight model. It was 2°. Measured from PN p12's front view: the upper surface rises about 2.5° and the mid-plane about 4°, from root to tip, because the wing thins towards the tip (the user: the front view shows clear dihedral). No published figure was found.

## Legend collisions
- `tools/check_legends.py` builds the cockpit, records every legend the painter writes, and draws each painted frame's raised parts (triangles up to 0.08 ft proud, at rest) into a mask; it reports a legend the mask covers, or two legends that overlap (the user: no legend may clash with a control). Needles and hubs (they sweep their own dials) and the fire guards (they cover their selectors by design; lifted, they show them) are left out. Run it after moving any control or legend.
- Fixes it led to: lamp legends sit clear of their bezels by their own height (`lamp_label_off`; PWR FAIL's is over its lamp, `LABEL_ABOVE`); small roof moves (`ROOF_NUDGE`); the AUTO-PILOT title under its switches; the ZR ALT switch's legend beside it (`SW_LABEL_AT`); the flap dial's APP; DUMP clear of the dump tab; the battery selector's legends beside its lever (`BAT_LABEL_DEG`); the accelerometer and its PUSH TO SET button raised off the port console's end (which meets the panel at b 0.30); the centre coaming lamps lowered below the EXT FIRED legends; the co-pilot's oxygen hose across the console's aft end, not over the oxygen gauge; the roof tunnel rising into the roof at the panel's top edge, not hanging over ENG START and ICE PROTECTION.

## Cockpit wall mouldings (the user's screenshots, 2026-11-29; `wall_mouldings`)
- **Fibreglass mouldings on both cockpit walls**, from the instrument panel aft past the rear
  side window, the same grey as the wall.
- **Sill:** a rounded ledge under the direct-vision panel and the rear window (`SILL_Y`), its
  top a shelf into which the DV panel's two tracks are set.
- **The DV panel opens** from its handle at its rear lower corner, just above the shelf: pulled
  inboard there first, then slid aft once both runners are in the straight part of the track.
  The front runner's track curls up the DV's forward lower corner and kinks inboard; the rear
  runner's track starts at the DV's rear frame with a hook inboard, then runs straight aft
  along the rear window's sill.  (Modelled static: the panel doesn't open yet.)
- **Bulge below the sill** (`MOULD_OUTLINE`): starboard an L, shallow forward
  (down to about y 0.36) and deeper aft (to about -0.17), ending under the DV's rear.  Port: the
  battery selector's block is this moulding's forward lower lobe; its lower edge falls in steps
  aft towards the console.
- **Panel lamp:** an oval in the bulge's forward upper part, above and aft of the battery
  selector on the port side, holds that pilot's instrument-panel red and white lamps.
- **Frame cover:** a smooth vertical strip over the fuselage frame at the post between the DV
  and rear windows, from the sill down to the console (`FRAME_COVER`).
- **Cup holders:** an oval white plastic cup set into each console's top, both at the same
  station, about z 8.85 (`CUP_AB`).

## Altimeters and course window (the user, 2026-11-29)
- **Pressure setting:** both altimeters have a knurled setting knob at the case's lower left
  (`BARO`), 1 mb a click (`hs125/alt/baro_up_p` and the other commands in the instruments
  script).  A 4-digit MB window sits below the centre (`BARO_WIN`); FEET and MB are either side
  of the hub.
- **Counters clear of the numerals** (the user: they hid the cards): the 1st pilot's altitude
  drums are smaller and inside the numerals' ring above the centre (`ALT_DRUMS`).  The RMS
  course window is smaller (`CRS_DIGIT`), in the card's blank middle.

## Session notes (the user, 2026-11-29): gear, DV window, touchdown sound, civil liveries
- **Oleos:** the main and nose wheels, axles and chrome slide up their legs by X-Plane's
  `sim/flightmodel2/gear/tire_vertical_deflection_mtr` (the wheels had sunk into the ground).
- **DV window:** its aft edge is upright (`DV_AFT_Z` 8.99).  The pillar to the rear window is
  thin: the rear window's forward edge is at `REAR_FWD_Z` 9.14, so the two frames (`FRAME_W`
  0.075 each) just meet, a 0.15 ft pillar (it was 0.20 at the head, 0.35 at the foot).
- **Touchdown:** a rubber screech, not a pure tone (`make_sounds.touchdown_screech`): stick-slip
  sawtooth with jitter, falling in pitch, through the tyre's resonances, scrub noise at contact,
  two mains a fraction of a second apart, oleo thumps, the top rolled off.
- **Civil schemes** (`liveries.py`, scheme "civil"; no roundels or anti-glare panel):
  - G-ARYA, 1962 factory finish (the user's Farnborough photograph): ivory above, bare metal
    below; a slate cheat line through the cabin windows from behind the door to the tail cone, a
    diagonal band from it down behind the door to the belly, a thin line along the nose's metal
    edge; DE HAVILLAND 125 and BRISTOL SIDDELEY VIPER ENGINES on the nose; G-ARYA and D.H.125 on
    the fin; the rudder bare metal.
  - Fictional training schemes (made-up registrations): BOAC Speedbird style (G-AXTB),
    British Airways Negus style (G-BBAT) and Landor style (G-BLAN).

## Flight reference cards in the cockpit (the user, 2026-11-29; `kneecards.py`)
- **What:** the check-list cards of `tools/checklists.py`, A5, on a dark clipboard with a
  bulldog clip (steel back plate, sprung barrel, curved jaw with a rolled lip, wire handle).
- **Where** (the user): hung by the bulldog clip from the port windscreen strut (`strut_line`),
  the board's top along the strut `HANG_S0` 0.2 ft in from the wall end.  It is swung up about
  the strut `HANG_TILT` 15 deg, its foot aft, facing the default eye about 22 deg off square.
  When out, it hides the battery selector and the left of the panel (the user accepts this).
  More tilt meets the yoke's left horn; at 15 deg only with the column 75% or more forward.
  The stowage pocket stands on the sill's shelf just aft of the strut, outboard of the card and
  inboard of the DV tracks (`POCKET`).
- **Places tried before:** in the scan view it could not face the pilot, because the wall, the
  strut and the instruments were in the way; by the thigh it was awkward to look at.
- **Pages:** printed pages aged into period card stock: warm off-white, fibre grain, edges
  yellowed, corners grubby, a little foxing, the print soft dark grey.
- **Clicks:** the right half turns on a card, the left half back, the clip stows the board, and
  the arm's end brings it back.  The zones are invisible, in the cockpit object.
- **Speeds strip:** at every card's foot, its boxes filled in pencil (Hershey strokes, slanted
  and wobbled) by `Dominie_cards.lua`, from card 10's tables for the actual weight and the flap
  set (15° when the flap lever is past UP).
- **To change the cards:** edit `CARDS` in `tools/checklists.py`, run
  `.venv/bin/python tools/checklists.py` (it writes `docs/checklists.pdf` and `src/cards/`),
  then build.  The build sets the script's page count.

## Centre pedestal (the user's drawing docs/shape-brief/hs125_pedestal.svg, answers and screenshots, PN Pt V Fig G, the photographs from behind the seats; built 2026-12-04)
- **Size and shape** (`PED_*`, `ped_x`): its top flat at the radio console's foot (433 mm above
  the floor), which rests on its front; as wide as the console (378 mm) at the front.  About
  500 mm long, ending just aft of the seat cushions' front.  The top (1.05 ft) curves down at
  the aft end on a radius of 0.6 ft (183 mm; the user: 150-200 mm) into an upright aft face.
- **Plan** (the user's drawing): the starboard side narrows towards the aft end; the port side is
  set in behind a flare at the front (clear of the inset elevator trim wheel), bulges convexly
  round the rudder trim column, then comes in to the aft face.
- **Throttle plate:** a flat sheet, very slightly arched (`PLATE_*`), screwed over a cutout.  The
  throttles just starboard of centre, the airbrake immediately port of throttle 1 (its black bar
  short enough to clear it), the handbrake (grey T-handle) to starboard; all pivot at the
  plate's centre of curvature.  All three stop at the same forward limit; the handbrake travels
  2/3 of the throttles' travel, the airbrake 15% more than the throttles' (the user).
- **Flaps:** the indicator, narrow, between throttle 2's and the handbrake's slots, aft on the
  top; the flap lever (white knob) in line with it on the curve.
- **On the curve:** the HP cocks (centre-starboard), long levers pivoting at the curve's centre,
  OPEN up the slot, SHUT down it (`HP_DEG`); the trim column at port: the rudder trim
  handwheel near the top with its straight strip indicator above it (the user), the aileron
  trim indicator and handwheel below.  (The photographs show the trim column as a separate
  rounded housing standing proud: not modelled yet.)
- **The LP housing** (`LP_HOUSING`, frame `PLP`): a quarter cylinder along the aft face's foot.
  On its curve (the user): PRESSN O'RIDE, X-FEED/TRANSFER and the LP cocks.  The LP cocks
  pivot at its axis with long travel (`LP_DEG`).  The FUEL TRANSFER magnetic indicator is on the
  aft face above it (`PAFT`).
- **Elevator trim:** the handwheel half of 90% of the pedestal's height across (about 195 mm),
  its rim a little above the top, a chunky three-spoke casting (Fig G), inset beside the port
  side (`EWHEEL`); its indicator in a curved housing at the top's port edge, centred over the
  handwheel's axle (`ELEV_STRIP`).
- **Rudder bias override switch:** on the top at port, aft of the plate, under a red curved
  sheet-metal guard hinged aft, flipped up by a click (`hs125/ui/rud_bias_guard`).
- **EMERG UC** handle and the aux. hydraulic handpump's handle (standing in its socket) at the
  top's port front.
