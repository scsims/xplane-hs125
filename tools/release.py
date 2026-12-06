"""Build the aircraft and pack it as a zip for a GitHub release.

    python3 tools/release.py [version] [--no-build]   (version defaults to today's date, YYYY.MM.DD;
                                                      --no-build packs the existing build/)

Writes dist/HS125_Dominie_T1_<version>.zip, holding the folder "HS125 Dominie T1" ready to drop
into X-Plane 12/Aircraft/.  Before packing it checks that the built folder carries nothing that
mustn't be shared: no value from the carrier aircraft (acf.py resets them all), no stock airfoil,
no path from the builder's machine.
"""
import datetime
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAME = "HS125 Dominie T1"
SRC = os.path.join(ROOT, "build", NAME)
DIST = os.path.join(ROOT, "dist")

# text that would show the built folder carries something of the builder's or of the carrier's
FORBIDDEN = [
    (re.compile(r"Citation|Cessna", re.I), "the carrier aircraft"),
    (re.compile(r"Boeing (Root|Tip)"), "a stock airfoil"),
    (re.compile(r"/home/|/mnt/[a-z]/|[A-Za-z]:[\\/](Users|Program Files)", re.I), "a local path"),
]
TEXT = (".acf", ".lua", ".txt", ".snd", ".afl", ".obj")


def check(folder):
    problems = []
    for root, _dirs, files in os.walk(folder):
        for f in files:
            path = os.path.join(root, f)
            rel = os.path.relpath(path, folder)
            if f == "xplane_root.lua" or f.endswith("_prefs.txt"):
                problems.append("%s: a file of the builder's install" % rel)
                continue
            if not f.endswith(TEXT):
                continue
            with open(path, encoding="latin-1") as fh:
                text = fh.read()
            for rx, what in FORBIDDEN:
                m = rx.search(text)
                if m:
                    problems.append("%s: %s (%r)" % (rel, what, m.group(0)))
    if not os.path.isfile(os.path.join(folder, "plugins", "xlua", "LICENSE.txt")):
        problems.append("plugins/xlua/LICENSE.txt missing (XLua's MIT notice must go with it)")
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    version = args[0] if args else datetime.date.today().strftime("%Y.%m.%d")
    if "--no-build" not in sys.argv:
        subprocess.check_call([sys.executable, os.path.join(ROOT, "build.py")], cwd=ROOT)
    problems = check(SRC)
    if problems:
        print("not packed:\n  " + "\n  ".join(problems))
        sys.exit(1)
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "HS125_Dominie_T1_%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for root, _dirs, files in os.walk(SRC):
            for f in sorted(files):
                path = os.path.join(root, f)
                z.write(path, os.path.join(NAME, os.path.relpath(path, SRC)))
        z.write(os.path.join(ROOT, "LICENSE"), os.path.join(NAME, "LICENSE.txt"))
    print("release:  %s (%.0f MB)" % (os.path.relpath(out, ROOT), os.path.getsize(out) / 1e6))


if __name__ == "__main__":
    main()
