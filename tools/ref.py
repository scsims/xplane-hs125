"""Look things up in the reference manuals without opening whole scanned pages.

    python3 tools/ref.py find <regex> [-d doc] [-C n]   search the OCR text (stdlib only)
    python3 tools/ref.py page <doc> <page>               print one page's OCR text
    .venv/bin/python tools/ref.py show <doc> <page> [--box x0,y0,x1,y1] [--width px] [--out file]
                                                       render a page, or a crop of it, to a PNG

<doc> is an id from tools/ref_build.py DOCS (pn dom hs125 dh125 b800 fi800); <page> is the PDF page
number (as printed in the text headers and FIGURES.md) or a page name such as 01-12.  --box is in
fractions of the page (0..1, origin top left), so a figure can be viewed at a legible size for a
fraction of the cost of the page.  Renders go to .cache/ref/.
"""
import argparse
import glob
import os
import re
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEXT = os.path.join(ROOT, "reference", "text")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def page_files(doc=None):
    docs = [doc] if doc else sorted(os.listdir(TEXT))
    out = []
    for d in docs:
        for f in glob.glob(os.path.join(TEXT, d, "*.md")):
            with open(f) as fh:
                head = fh.readline()
            m = re.search(r"PDF page (\d+)", head)
            out.append((d, int(m.group(1)) if m else 0, f))
    return sorted(out)


def resolve(doc, page):
    for d, n, f in page_files(doc):
        if page == str(n) or os.path.basename(f)[:-3] == page:
            return n, f
    sys.exit("no page %s in %s" % (page, doc))


def find(a):
    rx = re.compile(a.pattern, re.I)
    hits = 0
    for d, n, f in page_files(a.doc):
        with open(f) as fh:
            ls = fh.read().splitlines()
        for i, ln in enumerate(ls):
            if i and rx.search(ln):
                lo, hi = max(1, i - a.C), min(len(ls), i + a.C + 1)
                print("%s p%d %s:%d" % (d, n, os.path.basename(f)[:-3], i + 1))
                for j in range(lo, hi):
                    print("   " + ls[j])
                hits += 1
                if hits >= a.max:
                    print("... (more; narrow the pattern or raise --max)")
                    return


def page(a):
    n, f = resolve(a.doc, a.page)
    with open(f) as fh:
        sys.stdout.write(fh.read())


def show(a):
    import pymupdf
    from ref_build import DOCS, REF
    n, _ = resolve(a.doc, a.page)
    p = pymupdf.open(os.path.join(REF, DOCS[a.doc][0]))[n - 1]
    r = p.rect
    clip = r
    if a.box:
        x0, y0, x1, y1 = (float(v) for v in a.box.split(","))
        clip = pymupdf.Rect(r.x0 + x0 * r.width, r.y0 + y0 * r.height, r.x0 + x1 * r.width, r.y0 + y1 * r.height)
    zoom = a.width / clip.width
    pix = p.get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), clip=clip)
    out = a.out or os.path.join(ROOT, ".cache", "ref", "%s-p%d%s.png" % (a.doc, n, "-crop" if a.box else ""))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    pix.save(out)
    print(out, pix.width, "x", pix.height)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("find")
    f.add_argument("pattern")
    f.add_argument("-d", "--doc")
    f.add_argument("-C", type=int, default=1)
    f.add_argument("--max", type=int, default=40)
    g = sp.add_parser("page")
    g.add_argument("doc")
    g.add_argument("page")
    s = sp.add_parser("show")
    s.add_argument("doc")
    s.add_argument("page")
    s.add_argument("--box")
    s.add_argument("--width", type=int, default=1000)
    s.add_argument("--out")
    a = ap.parse_args()
    {"find": find, "page": page, "show": show}[a.cmd](a)
