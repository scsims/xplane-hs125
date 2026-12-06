---
name: cockpit-part
description: Add, reshape or move a flight-deck part (instrument, switch, lever, console, panel structure, legend) in src/dominie/cockpit.py. Use for any cockpit modelling or texture-art change, so it follows the design guide and is verified in one pass.
---

# Changing a cockpit part

1. **Rules first.**  Read `docs/design-guide.md` (short).  It holds the colours, white legends,
   sheet-metal fillets, pivot depths and instrument mounting.  If the user states a new fact
   about the aircraft, add it to the guide in the same change.
2. **Evidence.**  Use the `ref-lookup` skill to get the PN figure and paragraph and the photo
   crop that show the part.  Note the PN item number and scale anchors before you write code.
3. **Write a short spec before the code.**  Two or three lines: the frame, the (a, b) position,
   the size, the pivot (point and depth behind the surface), the travel and the dataref.
   - If the shape is uncertain (a profile, a slope), ask the user for an annotated photo or
     sketch instead of guessing.  A wrong guess costs a full iteration.
4. **Find the code by grep, not by reading.**  Run
   `grep -n "^def \|^class \|^[A-Z_]* = " src/dominie/cockpit.py`, then read only the function
   and table you change.
5. **Table-driven.**  Positions live in the tables (DIALS, SWITCHES, LEVERS, COCKS, GANGS, LAMPS…).
   These feed the paint, the geometry, the manipulators and `tools/manual_figs.py`.  Add rows;
   reuse the generators:
   - toggles: `toggle_mesh`, with its pivot behind the panel;
   - round instruments: `bezel_mesh`;
   - wheels and knobs: `fluted_mesh`, `knob_mesh`, `pull_knob_mesh`, `wheel_mesh`;
   - straps and hoses: `_tube`, `_loft`;
   - fabric and lining: `tiled_quad` and `tiled_box`;
   - lamps: `dome_mesh`.
   If a shape is needed twice, make it a generator.
6. **Sheet metal.**  Build structure from 2-D profiles with filleted corners (3–6 mm), swept or
   extruded.  Single curvature only.  Cut edges show as thin returns.
7. **Verify, cheapest first:**
   - `python3 tools/check_layout.py` (overlaps and placement);
   - all `tools/test_*.py`;
   - `python3 tools/manual_figs.py`;
   - then the `visual-check` skill for one small render of the changed area.
8. **Install and hand back.**  Run `python3 build.py --install`.  Update the relevant section of
   `docs/pilots-manual.md`.  Tell the user to reload (Developer → Reload the Current Aircraft
   (and Art)) and say what can't be verified outside X-Plane (animation direction, lighting,
   normal maps).
