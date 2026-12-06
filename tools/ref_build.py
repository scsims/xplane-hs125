"""Build the searchable text of the scanned reference manuals (reference/*.pdf).

    .venv/bin/python tools/ref_build.py ocr  [doc ...]   OCR every page (cached, resumable)
    .venv/bin/python tools/ref_build.py text [doc ...]   write reference/text/<doc>/*.md and FIGURES.md
    .venv/bin/python tools/ref_build.py index            write reference/INDEX.md

The PDFs are scans with no text layer.  `ocr` renders each page to about 2300 px on its long side
and runs RapidOCR (pip: rapidocr_onnxruntime) on it, keeping the raw word boxes in
reference/ocr/<doc>/<page>.json, so the text can be rebuilt without OCRing again.

`text` groups the boxes into columns and lines and writes one markdown file a page, named by the
PDF's own bookmark where it has one (PN: 01-12.md = Part 0 page 1-12), each headed with the PDF page
number, so a grep hit leads straight to `tools/ref.py show <doc> <page>`.  Lines that start with
"Fig" are collected into reference/FIGURES.md, the figure catalogue.
"""
import json
import os
import re
import sys
from multiprocessing import Pool

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REF = os.path.join(ROOT, "reference")
LONG_PX = 2300

# id: (file, title)
DOCS = {
    "pn": ("BAE DOMINIE T.1 P.N..pdf", "Dominie T.1 Pilot's Notes, AP 4941A-PN (bookmarked by page: the authority)"),
    "dom": ("DominieT1-S.pdf", "Pilot's Notes AP 4941A-PN again, another scan and amendment state (no bookmarks)"),
    "hs125": ("HS125-S.pdf", "HS125 Series 1A/S-522 Crew Manual CM125 (civil; systems, panels, performance)"),
    "dh125": ("DE HAVILLAND 125 BROCHURE.pdf", "de Havilland 125 brochure"),
    "b800": ("BAE 125-800 BROCHURE.pdf", "BAe 125-800 brochure"),
    "fi800": ("BAE 125-800 FLIGHT INSPECTOR.pdf", "BAe 125-800 Flight Inspector brochure"),
}


def pdf(doc):
    import pymupdf
    return pymupdf.open(os.path.join(REF, DOCS[doc][0]))


def page_names(d):
    """PDF page index -> name from the deepest bookmark that starts on it (or p001)."""
    names = {}
    for level, title, page in d.get_toc():
        if page >= 1:
            names[(page - 1)] = (level, re.sub(r"[^\w.-]+", "_", title.strip()).strip("_"))
    out = []
    for i in range(len(d)):
        lv = names.get(i)
        out.append(lv[1] if lv and lv[0] >= max(l for l, _, _ in d.get_toc()) else "p%03d" % (i + 1))
    seen = {}
    for i, n in enumerate(out):                    # unique
        if n in seen:
            out[i] = "%s_p%03d" % (n, i + 1)
        seen[n] = 1
    return out


_ocr = None


def _ocr_page(args):
    global _ocr
    doc, i = args
    path = os.path.join(REF, "ocr", doc, "%03d.json" % (i + 1))
    if os.path.exists(path):
        return
    import numpy as np
    from rapidocr_onnxruntime import RapidOCR
    if _ocr is None:
        _ocr = RapidOCR()
    page = pdf(doc)[i]
    dpi = int(LONG_PX / (max(page.rect.width, page.rect.height) / 72.0))
    pix = page.get_pixmap(dpi=dpi)
    img = np.frombuffer(pix.samples, np.uint8).reshape(pix.h, pix.w, pix.n)[:, :, :3]
    res, _ = _ocr(img)
    words = [[round(min(p[0] for p in b)), round(min(p[1] for p in b)),
              round(max(p[0] for p in b)), round(max(p[1] for p in b)), t, round(c, 3)]
             for b, t, c in (res or [])]
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump({"w": pix.w, "h": pix.h, "dpi": round(dpi, 2), "words": words}, f)
    os.replace(tmp, path)
    print(doc, i + 1, len(words), flush=True)


def ocr(docs):
    jobs = []
    for doc in docs:
        os.makedirs(os.path.join(REF, "ocr", doc), exist_ok=True)
        jobs += [(doc, i) for i in range(len(pdf(doc)))]
    with Pool(2) as p:
        p.map(_ocr_page, jobs, chunksize=1)


def columns(words, width):
    """Split at vertical gutters (no word crosses them) in the middle 80 % of the page."""
    cover = [0] * (width + 1)
    for x0, y0, x1, y1, *_ in words:
        for x in range(max(0, x0), min(width, x1) + 1):
            cover[x] = 1
    cuts, run = [], None
    gap = int(0.012 * width)
    for x in range(int(0.1 * width), int(0.9 * width)):
        if not cover[x]:
            run = x if run is None else run
        else:
            if run is not None and x - run >= gap:
                cuts.append((run + x) // 2)
            run = None
    edges = [0] + cuts + [width + 1]
    cols = [[w for w in words if a <= (w[0] + w[2]) / 2 < b] for a, b in zip(edges, edges[1:])]
    return [c for c in cols if c]


def lines(words):
    out = []
    for w in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
        cy, h = (w[1] + w[3]) / 2, w[3] - w[1]
        if out and abs(cy - out[-1][0]) < 0.5 * max(h, out[-1][1]):
            out[-1][2].append(w)
        else:
            out.append([cy, h, [w]])
    text = []
    for cy, h, ws in out:
        ws.sort(key=lambda w: w[0])
        s = ws[0][4]
        for a, b in zip(ws, ws[1:]):
            s += ("    " if b[0] - a[2] > 2.5 * h else " ") + b[4]
        text.append(s)
    return text


def text(docs):
    figs = []
    for doc in docs:
        d = pdf(doc)
        names = page_names(d)
        out_dir = os.path.join(REF, "text", doc)
        os.makedirs(out_dir, exist_ok=True)
        for f in os.listdir(out_dir):
            os.remove(os.path.join(out_dir, f))
        for i, name in enumerate(names):
            path = os.path.join(REF, "ocr", doc, "%03d.json" % (i + 1))
            if not os.path.exists(path):
                continue
            with open(path) as f:
                o = json.load(f)
            words = [w for w in o["words"] if w[5] >= 0.5]
            body = []
            for col in columns(words, o["w"]):
                body += lines(col) + [""]
            with open(os.path.join(out_dir, name + ".md"), "w") as f:
                f.write("# %s %s (PDF page %d)\n\n" % (doc, name, i + 1))
                f.write("\n".join(body).strip() + "\n")
            for ln in body:
                if re.match(r"^\s*F[Ii][Gg]\.?\s*[\dA-Z]", ln):
                    figs.append((doc, i + 1, name, ln.strip()))
    if set(docs) == set(DOCS):
        with open(os.path.join(REF, "FIGURES.md"), "w") as f:
            f.write("# Figure catalogue (generated by tools/ref_build.py; OCR, so check the page)\n\n")
            f.write("| doc | PDF page | page | caption |\n|---|---|---|---|\n")
            for doc, pg, name, cap in figs:
                f.write("| %s | %d | %s | %s |\n" % (doc, pg, name, cap.replace("|", "/")))


PHOTOS = [
    ("hs125_dominie_cockpit.jpg", "Dominie, from the cabin door on the centreline, wide angle: whole panel, glareshield and FIRE panel, pedestal and quadrant, both seats, console fronts.  Later-mod panel (moving map, keypad).  Photo-matched: reference/photomatch/."),
    ("hs125_dominie_cockpit_2.jpg", "Dominie, similar view, less wide: centre panel, radio console, starboard console front with keypad."),
    ("hs125_dominie_cockpit_missing_gauges.jpg", "Dominie with instruments removed: the panel cut-outs and mountings, centre radio console, port seat."),
    ("hs125_dominie_cockpit_overhead_panel.jpg", "Dominie roof panel, face on: switch rows, the three gauges, lamp and dimmer layout."),
    ("hs125_dominie_cockpit_3.jpg", "Dominie, centreline, wide (1024 px): whole panel, glareshield, yellow engine-gauge surround, radio console, pedestal and quadrant, seat fronts.  Later-mod panel."),
    ("dominie_cockpit_4.jpg", "Dominie, centreline, wide (1024 px): as _3 from slightly lower; pedestal and starboard keypad console.  Later-mod panel."),
    ("dominie_cockpit_5.jpg", "Dominie, centreline, black and white, high resolution (2101 px): an earlier fit closer to the Pilot's Notes (PN Pt V Figs B-D); best for panel layout, yokes, pedestal and quadrant detail."),
    ("dominie_cockpit_bare_metalwork.jpg", "Dominie cockpit stripped to bare structure (634 px), from the cabin: window frames and pillars from inside, roof panel, glareshield frame, panel structure.  Construction and window shapes."),
    ("dominie_cockpit_pedestal_rear.jpg", "Pedestal removed from the aircraft, aft face (1200 px): HP cock levers with red knobs in their slots, fluted trim wheel, X-FEED/TRANSFER and LP COCKS legends, PRESSN OVERRIDE.  Pedestal aft face, lever slots, legends."),
    ("dominie_stbd_window_and_circuit_breaker_panel_profile.jpg", "Inside, starboard seat (video still, 1374 px): starboard side windows' shape from inside, the circuit breaker panel on the starboard wall, seat side.  Side window profile, wall panels."),
    ("dominie_triple_brake_pressure_gauge.jpg", "Hydraulic SUPPLY and BRAKES triple gauge, face on (1000 px): BRAKES P.S.I. x 1000, P and S pointers 0-2, SUPPLY 0-4.  Dial art reference."),
    ("dominie_nose_from_port_side.jpg", "Exterior: nose from port side, black scheme (1024 px): flight-deck side windows in profile, entrance door, roundel, nose gear."),
    ("dominie_view_from_nose.jpg", "Exterior: head-on at the windscreen (1024 px): windscreen panes, centre post, frames, white crown, pilots seen through the glass."),
    ("dominie_view_from_nose_starboard.jpg", "Exterior: three-quarter front, starboard (1024 px): whole aircraft, nose and window line, engine, tailplane, black and white scheme."),
    ("dominie_port_engine.jpg", "Exterior: port Viper nacelle and intake, rear fuselage (1024 px)."),
    ("dominie_flap_detail.jpg", "Exterior: wing trailing edge with flap lowered (800 px): flap, airbrake and wing root fairing."),
    ("hs125_1A_cockpit.jpg", "HS125-1A, centreline: dark panel, tall pedestal and quadrant, seat fronts.  Pedestal shape."),
    ("hs125_1A_cockpit_2.jpg", "HS125-1A, centreline: panel, pedestal, yoke shapes."),
    ("hs125_3A_cockpit.jpg", "HS125-3A, beige: whole panel, pedestal and quadrant, port and starboard consoles' fronts and walls."),
    ("hs125_400a_cockpit.jpg", "HS125-400, from further back: glareshield, roof panel edge, pedestal, consoles and side walls."),
    ("hs125_400b_cockpit.jpg", "HS125-400, beige: panel, pedestal, throttle quadrant close; consoles."),
]

PHOTO_TOPICS = {
    "instrument panel layout (PN-era fit)": ["dominie_cockpit_5.jpg"],
    "instrument panel (later fit, colour)": ["hs125_dominie_cockpit.jpg", "hs125_dominie_cockpit_3.jpg", "dominie_cockpit_4.jpg", "hs125_dominie_cockpit_2.jpg"],
    "panel cut-outs and mountings": ["hs125_dominie_cockpit_missing_gauges.jpg"],
    "roof panel, lettering style": ["hs125_dominie_cockpit_overhead_panel.jpg"],
    "pedestal and quadrant": ["dominie_cockpit_pedestal_rear.jpg", "dominie_cockpit_5.jpg", "hs125_1A_cockpit.jpg", "hs125_400b_cockpit.jpg"],
    "side consoles and walls": ["dominie_stbd_window_and_circuit_breaker_panel_profile.jpg", "hs125_3A_cockpit.jpg", "hs125_400a_cockpit.jpg"],
    "side windows, inside": ["dominie_stbd_window_and_circuit_breaker_panel_profile.jpg", "dominie_cockpit_bare_metalwork.jpg"],
    "side windows, outside": ["dominie_nose_from_port_side.jpg", "dominie_view_from_nose_starboard.jpg"],
    "windscreen and centre post": ["dominie_view_from_nose.jpg", "dominie_cockpit_bare_metalwork.jpg"],
    "cockpit structure (sheet metal)": ["dominie_cockpit_bare_metalwork.jpg"],
    "dial art": ["dominie_triple_brake_pressure_gauge.jpg"],
    "exterior paint and shape": ["dominie_view_from_nose_starboard.jpg", "dominie_nose_from_port_side.jpg", "dominie_port_engine.jpg", "dominie_flap_detail.jpg"],
}

TOPICS = {
    "airbrake": r"air.?brake", "flaps": r"\bflap", "throttle": r"throttle", "HP cock": r"H\.?P\.?\s*cock",
    "LP cock": r"L\.?P\.?\s*cock", "crossfeed": r"cross.?feed|x.?feed", "fuel": r"\bfuel\b", "trim": r"\btrim",
    "nosewheel steering": r"nose.?wheel steer", "brakes / handbrake": r"hand.?brake|parking brake|maxaret",
    "undercarriage": r"undercarriage", "hydraulic": r"hydraulic", "electrical / busbar": r"busbar|generator",
    "inverter": r"inverter", "engine start / relight": r"relight|start(ing)? (cycle|button)",
    "fire": r"\bfire\b", "de-icing / anti-icing": r"de-?ic|anti-?ic", "windscreen / wipers": r"wiper|windscreen",
    "oxygen": r"oxygen", "pressurisation / cabin": r"pressuri[sz]|cabin (alt|pressure)", "air conditioning": r"air.?condition",
    "autopilot": r"auto.?pilot", "compass": r"compass", "artificial horizon": r"horizon", "zero reader": r"zero.?reader",
    "radio / VHF / UHF": r"\bV\.?H\.?F|\bU\.?H\.?F", "ILS / VOR": r"\bILS\b|\bVOR\b", "ADF": r"\bADF\b",
    "intercom / station box": r"intercom|station box", "lighting": r"lighting|\blamps?\b|floodl|U\.?V\.?", "stall": r"\bstall",
    "limitations": r"limitation", "speeds": r"\bknots\b|\bIAS\b", "emergencies": r"emergenc", "ditching / abandoning": r"ditch|abandon",
    "seats / harness": r"\bseats?\b|harness", "roof panel": r"roof panel", "pedestal / console": r"pedestal|console",
}


def index():
    import glob
    out = ["# Reference index", "",
           "Generated by `tools/ref_build.py index` from the OCR text.  Search with",
           "`python3 tools/ref.py find <regex>`.  Page names are those in reference/text/<doc>/; `ref.py` takes",
           "either the name or the PDF page.  Drawings are in reference/FIGURES.md.", "",
           "## Documents", "", "| id | file | what |", "|---|---|---|"]
    for k, (f, t) in DOCS.items():
        out.append("| %s | %s | %s |" % (k, f, t))
    out += ["", "## Photographs (reference/*.jpg; view downscaled or cropped)", ""]
    out += ["- **%s**: %s" % (f, t) for f, t in PHOTOS]
    out += ["", "### Photographs by topic", ""]
    out += ["- %s: %s" % (k, ", ".join(v)) for k, v in PHOTO_TOPICS.items()]
    out += ["", "## Key figures (PN Part V: the cockpit)", "",
            "| Fig | what | PDF page |", "|---|---|---|"]
    with open(os.path.join(REF, "FIGURES.md")) as f:
        for ln in f:
            c = ln.split("|")
            if len(c) > 4 and c[1].strip() == "pn" and c[3].strip().startswith("05-"):
                out.append("| %s | %s |" % (" ".join(c[4].split()), c[2].strip()))
    # chapters, from the running heads of the Pilot's Notes
    out += ["", "## Pilot's Notes parts (pn bookmarks)", ""]
    out += ["- %s: from PDF page %d" % (t, pg) for lv, t, pg in pdf("pn").get_toc() if lv == 1]
    out += ["", "## Pilot's Notes chapters (pn, from the running heads; a chapter's first page may precede)", ""]
    heads, prev = [], None
    rx = re.compile(r"Part\s*([IVX]+)[,.]?\s*Chap\.?\s*(\d+)\s*[—–-]+\s*([A-Za-z][\w ,'&/()-]+)")
    for d_, n, f in sorted(_pages("pn")):
        with open(f) as fh:
            m = rx.search(fh.read())
        if m:
            key = (m.group(1), m.group(2))
            if key != prev:
                heads.append([m.group(1), m.group(2), m.group(3).strip(), n, n])
                prev = key
            else:
                heads[-1][4] = n
    for part, chap, title, a, b in heads:
        out.append("- Part %s Chap %s, %s: PDF pages %d-%d" % (part, chap, title, a, b))
    out += ["", "## Topics (pages with most mentions; pn first)", "",
            "| topic | pn | hs125 crew manual |", "|---|---|---|"]
    texts = {d: [(n, os.path.basename(f)[:-3], open(f).read()) for _d, n, f in _pages(d)] for d in ("pn", "hs125")}
    for topic, pat in TOPICS.items():
        r = re.compile(pat, re.I)
        cells = []
        for d in ("pn", "hs125"):
            hits = sorted(((len(r.findall(t)), n, name) for n, name, t in texts[d]), reverse=True)
            cells.append(", ".join(("p%d" % n) if name.startswith("p") else "%s (p%d)" % (name, n)
                                   for c, n, name in hits[:6] if c))
        out.append("| %s | %s | %s |" % (topic, cells[0], cells[1]))
    with open(os.path.join(REF, "INDEX.md"), "w") as f:
        f.write("\n".join(out) + "\n")


def _pages(doc):
    for f in glob_md(doc):
        with open(f) as fh:
            m = re.search(r"PDF page (\d+)", fh.readline())
        yield doc, int(m.group(1)), f


def glob_md(doc):
    import glob
    return glob.glob(os.path.join(REF, "text", doc, "*.md"))


if __name__ == "__main__":
    cmd, docs = sys.argv[1], sys.argv[2:] or list(DOCS)
    if cmd == "index":
        index()
    else:
        {"ocr": ocr, "text": text}[cmd](docs)
