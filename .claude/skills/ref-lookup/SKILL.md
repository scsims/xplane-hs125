---
name: ref-lookup
description: Find facts, figures or photographs in the HS125/Dominie reference manuals cheaply. Use whenever a task needs the Pilot's Notes, the system manuals, the brochures or the cockpit photographs in reference/ — before opening any PDF page or photo as an image.
---

# Looking things up in reference/

The PDFs are image scans.  Opening a page costs far more context than reading its text, so use the
OCR text first, and look at pixels only to confirm a detail.

1. **Start at the index.**  Read the relevant section of `reference/INDEX.md` (topic → doc and
   page).  For drawings, grep `reference/FIGURES.md`: `grep -i "pedestal\|fig g" reference/FIGURES.md`.
2. **Search the text.**  Run `python3 tools/ref.py find "<regex>" -d pn -C 2`.
   - Use alternations for OCR variants, e.g. `"cross.?feed|x.?feed"`.
   - OCR loses spaces ("OFGERMANY") and confuses 0/O and 1/l, so keep patterns loose.
3. **Read one page.**  Run `python3 tools/ref.py page pn 01-14`; a PDF page number works too.
4. **Look only at what you need.**  Run
   `.venv/bin/python tools/ref.py show pn <page> --box x0,y0,x1,y1 --width 700`.
   - The box is in fractions of the page.  Take the rough position from the word coordinates in
     `reference/ocr/<doc>/<page>.json` (pixels; the JSON holds the page `w` and `h`).
   - Then Read the PNG it prints.  Use widths of 500–900 px; that is enough for typewritten
     text and line drawings.
5. **Numbers.**  Limits, dimensions and table values must be confirmed with a cropped `show`,
   because OCR misreads digits.  Quote the PN reference (Part, Chap, para) in code comments and
   in docs/pilots-manual.md.
6. **Photographs.**  Never Read a full-size photo.  Downscale or crop it first:
   ```bash
   python3 -c "from PIL import Image; im=Image.open('reference/X.jpg'); im.crop((x0,y0,x1,y1)).resize((w,h)).save('.cache/ref/x.png')"
   ```
   The photo list in INDEX.md says which areas each photograph shows clearly.
7. **Save what you learn.**  When a lookup took effort, add a line to INDEX.md (topic → doc/page/
   figure) so it never has to be found again.
