# Shape brief: pedestal, side consoles and wall mouldings

The current model, drawn square-on with a millimetre grid, for marking up.  Draw the real
outline over any view (any colour but red; rough is fine), write on heights and widths you know,
and send the image back.  A photograph of a printout with pen on it works just as well.

Made by `python3 tools/shape_brief.py` (after `python3 build.py`); rerun it after any change to
these parts.

## The grid
- Red lines every 50 mm, numbered every 100 mm.
- **Along the aircraft:** mm aft of the instrument panel's face.
- **Up:** mm above the cockpit floor.
- **Across:** mm from the centreline, starboard positive.
- Each view is cut to a box so the seats and walls in front don't hide the part.  Levers are
  drawn at rest; textures are the current ones.

## The views

| File | What it shows |
|---|---|
| `pedestal_side.png` | Pedestal and radio console from the port side, forward to the left |
| `pedestal_aft.png` | Pedestal from behind, looking forward, port on the left |
| `pedestal_top.png` | Pedestal from above, forward at the top |
| `port_console_wall.png` | Port console and the wall above it from inboard, forward to the right |
| `port_console_top.png` | Port console from above, forward at the top |
| `stbd_console_wall.png` | Starboard console and wall from inboard, forward to the left |
| `stbd_console_top.png` | Starboard console from above, forward at the top |

`photos/` holds the reference photographs I'd work from, cropped or downscaled.  They don't
show these parts from the side or above.

## What the model is now
- **Pedestal:** one bent sheet 378 mm wide from the radio console down to the floor: an upright
  face, a level shelf about 290 mm above the floor, then the quadrant arc curving down aft to
  about 60 mm above the floor, 450 mm aft of the panel.  Its sides are flat.  The trim wheel stands out of the
  port side.
- **Consoles:** a swept profile from the panel to about 1 m aft, 616–800 mm out from the
  centreline, its top falling gently going aft and sweeping up into the panel.  Nothing is
  modelled where the consoles meet the wall: no fibreglass mouldings.

## What I can't tell from the photographs
**Pedestal** (`photos/pedestal_rear.jpg` shows it out of the aircraft):
1. **The side profile.**
   - Does the aft face run in one curve from the quadrant to the floor?
   - Or is the lower part a separate box?  The photo shows a box carrying PRESSN O/RIDE,
     X FEED/TRANSFER and LP COCKS.
   - If it's a box: where does it start, and how far aft does it stand?
2. **Widths.** Is the quadrant section narrower than the lower box, or narrower than the radio
   console above?  The photo suggests the top is narrower than 378 mm and stepped.
3. **The trim-wheel housing.** What is the shape of the bulge on the port side: how far it
   stands out, and its outline seen from the side?
4. **The sides.** Flat sheet, or flanges, ribs and cast bosses like the photo's?  Where do the
   cable looms run?
5. **The ends.** How does it meet the radio console above and the floor below: a plinth, a
   flange or a fillet?

**Consoles and wall mouldings:**
6. **Which mouldings.**
   - Where does each start and end, fore and aft?
   - How high up the wall does it go?
   - How far does it stand off the wall?
   - What is its cross-section: a quarter-round, a stepped shelf, or a box with rounded edges?
7. **The battery selector.** Does a moulding wrap round it?  What shape are the handle and its
   gate?
8. **Finish.** Colour and texture of the fibreglass: smooth painted, or a textured gel coat?
   Visible joints or fasteners?

## Most useful in return, best first
1. Marked-up copies of these views: the side views (`pedestal_side`,
   `port_console_wall`, `stbd_console_wall`) matter most.
2. Photographs, if you can get to an aircraft: side-on and square to the centreline, from
   above, and three-quarter from behind, with a tape measure in the shot.
3. Hand sketches of a side profile, a plan view and one or two cross-sections, with a few
   dimensions written on.
