# HS125 Dominie T1 for X-Plane 12

A payware-quality RAF Dominie T.1 built entirely by Python generators from the Pilot's Notes
(AP 4941A-PN) and the photographs in `reference/`.  Published on GitHub under MIT; commit only when
the user asks.  `reference/` (scans, OCR text, web photos) and `docs/shape-brief/photos/` are
third-party copyright and git-ignored: never commit them, nor copy their pages or photos into
tracked files (renders and our own notes are fine).

**Before any cockpit modelling or painting, read `docs/design-guide.md`.**  It covers colours,
white legends, sheet-metal fillets, pivot depths and instrument mounting.  Record in it any new
fact the user gives about the aircraft.  Project skills are in `.claude/skills/`: `ref-lookup`,
`cockpit-part` and `visual-check`.

## Build and test
- `python3 build.py --install`: builds `build/HS125 Dominie T1/` and copies it into X-Plane 12
  (default `/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12`, or `XPLANE_ROOT`).
- Tests: `for t in tools/test_*.py; do .venv/bin/python $t; done` (they need lupa, in `.venv`).  Layout check: `python3 tools/check_layout.py`.
  Lateral card results (after `hs125/test/auto_start_lat`): `python3 tools/analyse_lateral.py`;
  zero reader card (`hs125/test/auto_start_zr`): `python3 tools/analyse_zr.py`.
  Click spots covered by other geometry: `.venv/bin/python tools/check_clicks.py [regex]`.
  Legend check (no legend under a control or another legend; about 2 min): `.venv/bin/python tools/check_legends.py [--png]`.
- Manual figures: `python3 tools/manual_figs.py` (writes `docs/img/`); manual text: `docs/pilots-manual.md`.
- Shape brief (gridded orthographic views of the pedestal and consoles for the user to mark up):
  `python3 tools/shape_brief.py [regex]` writes `docs/shape-brief/`; `tools/preview.py` takes `PREVIEW_CLIP`.
- Printable check lists (A5 kneeboard cards): `.venv/bin/python tools/checklists.py` writes `docs/checklists.pdf`
  and the in-cockpit cards' pages (`src/cards/`, used by `src/dominie/kneecards.py`; build after);
  the cards are data in the tool, condensed from the manual's sections 2, 5, 6 and 7: change both together.
- Ambient occlusion: after geometry changes, `python3 build.py` then `blender -b -P tools/bake_ao.py`
  (cockpit; about 6 min), `tools/bake_cabin_ao.py` (cabin) or `tools/bake_exterior_ao.py` (exterior);
  they write `src/baked/`.  Then build again.  The build warns when a bake is stale.
- Picker icons (flight configuration): after paint or shape changes, `python3 build.py` then
  `blender -b -P tools/render_icons.py [-- <serial>]` (about 2 min; writes `src/icons/`), then build again.
  The same script's `--check` mode renders any view with gear or door datarefs set (see design guide 2h).
- After every install, tell the user to reload in X-Plane: **Developer → Reload the Current
  Aircraft (and Art)**.
- XLua (LuaJIT, Lua 5.1) wraps any bare table assigned to a script global: indexing works, but `ipairs`,
  `pairs` and `#` see nothing.  Keep tables that are looped over or counted `local`.  `tools/xlua_stub.py`
  does the same, so the tests catch it.  (It had silently broken the station box's facility commands, the
  cabin's seat views, the scripted auto-start and the cards' pencilled speeds.)
- System `python3` has PIL but no numpy.  `.venv/` has numpy, scipy, lupa, pymupdf and rapidocr.
- Photo match: `.venv/bin/python tools/photo_match.py render <photo stem>` fits the camera to the
  marks in `reference/photomatch/<stem>.json` and overlays the render on the photo
  (`.cache/match/<stem>.png`).  `markpage` writes a click-to-mark page for the user.
- Blender 4.0.2 (`blender -b`): Cycles needs `scene.cycles.use_denoising = False` (no OIDN).
  Previews: `PREVIEW_LENS=.. blender -b -P tools/preview.py -- obj out.png "cam:target" width`
  (metres; rest pose, colour only).  Keep preview widths small (≤ 900 px) to save context.

## Source layout (`src/dominie/`)
- `cockpit.py` (~3200 lines): the flight deck.  **Don't read it whole**: grep for the function
  (`grep -n "^def \|^class \|^# ---" src/dominie/cockpit.py`) and read that range.
  - X-Plane axes in feet: x right, y up, z aft.  `Frame(name, origin, right, up, a0, a1, b0, b1,
    tex_x, tex_y)` maps panel (a, b) feet to the 4096² atlas at `PPF` = 760 px/ft.
  - `PED` is a `Bent` frame (upright face, shelf, quadrant arc, aft face); `loc(fr, b)` and
    `PED.at(b)` give the flat tangent frame; quadrant levers pivot at `PED_CY, PED_CZ`, `ped_b(phi)`.
  - Tables (instruments, `LEVERS`, `COCKS`, `GANGS`, lamps…) drive texture art, geometry and the
    manual's callout figures together.  Swatches: `sw(name)` from `COL`.
  - Textures: baked tiles in `src/textures/` (from `tools/bake_textures.py`), pasted into the
    atlas (`TILES`); `normal_map()` writes `cockpit_NML.png` (alpha = specular).
- `acf.py` takes only the key names from X-Plane's Citation X .acf: it resets every value, then writes
  `acf_settings.py` (the general settings, as flight-tested) and the aeroplane.  Never read a value back
  from the carrier; a new key needs its value in one of the two.  `airfoil.py` generates the wing
  sections (analytic model, fitted to the flight-tested stall).  `tools/release.py [version]` builds and
  zips the aircraft for a GitHub release (`dist/`), refusing anything of the builder's or the carrier's.
- `exterior.py`, `rainglass.py`, `spec.py`, `sounds.py` (the build rewrites the .snd
  from its table, so a new trigger needs no FMOD rebuild; new events or audio need `tools/build_sound.py`), `obj8.py`
  (OBJ8 writer: `Mesh`, `Node`, `Obj`); `src/lua/` XLua scripts; `src/fmod/` sound bank.

## Reference material: search, don't open
The PDFs in `reference/` are image scans (no text layer).  Use the OCR'd text first:
- `reference/INDEX.md`: topic → document/page/figure; start here.
- `reference/FIGURES.md`: every "Fig." caption found, with its PDF page.
- `python3 tools/ref.py find "<regex>" [-d pn] [-C 2]`: grep the OCR text (`reference/text/<doc>/`).
- `python3 tools/ref.py page pn 01-12`: one page's text.
- `.venv/bin/python tools/ref.py show pn <page> --box x0,y0,x1,y1 --width 800`: render only the
  crop you need to look at (fractions of the page); output in `.cache/ref/`.
- Docs: `pn` Pilot's Notes (the authority), `dom` DominieT1-S, `hs125` HS125-S, `dh125`/`b800`/`fi800` brochures.
- OCR is imperfect (tables, numbers): confirm any figure you rely on with a cropped `show`.
- Rebuild: `.venv/bin/python tools/ref_build.py ocr` (cached, about an hour), then `text`, then `index`.
- Photographs: see the photo list in `reference/INDEX.md`; view them downscaled or cropped.
