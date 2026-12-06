---
name: visual-check
description: Check cockpit or exterior geometry visually with the fewest, smallest images — Blender previews of the built OBJ, side-by-side with a photograph crop. Use after modelling changes, instead of many full-size renders.
---

# Visual check at low cost

Images are the most expensive thing to read.  Make each one count.

1. **One composite, not several renders.**  Render the changed area from the camera of the photo
   that shows it best:
   ```bash
   PREVIEW_LENS=.. blender -b -P tools/preview.py -- build/HS125\ Dominie\ T1/objects/cockpit.obj .cache/v.png "cx,cy,cz:tx,ty,tz" 700
   ```
   Coordinates are in metres, X-Plane axes.  Paste the render beside the matching photo crop at
   the same height (PIL) and Read the composite.  Width 700–1000 px in total.
2. **Use orthographic views for profiles.**  For a slope, a console or a quadrant arc, a side
   view (camera on the x axis) shows the profile unambiguously; a perspective view hides it.
3. **Check numbers without images.**  Positions, clearances and pivots are cheaper to check by
   printing coordinates from the generator (import `dominie.cockpit` with system python3) than by
   looking.
4. **Know what the preview hides.**  It shows the rest pose and colour only: no animation, no
   lit or normal textures.  Say so to the user, and list what to check in X-Plane.
5. **Photo match for structure.**  For proportions and positions, run
   `.venv/bin/python tools/photo_match.py render <stem>`.  It fits the photo's camera to the marks
   in `reference/photomatch/` and overlays the render with its edges.  Large residuals on trusted
   marks mean the model is out of proportion; say which points disagree, and by how much.
6. **Send only the final image.**  Use SendUserFile for the final composite.  Don't send each
   intermediate render.
