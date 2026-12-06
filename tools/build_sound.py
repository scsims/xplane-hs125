#!/usr/bin/env python3
"""Build the Dominie's FMOD sound bank with FMOD Studio 2.02's command-line tool.

    python3 tools/build_sound.py            # build src/fmod/out/ (bank, GUIDs, .snd)
    python3 tools/build_sound.py --probe    # dump FMOD's object model, to check the script

Steps: copy the X-Plane starter project (src/fmod/template, which carries this aircraft's own
GUIDs) to build/fmod_project; write the sound table (src/dominie/sounds.py) as JSON; run
src/fmod/dominie_sounds.js on the project with fmodstudiocl to create the events; build the
banks and export GUIDs; copy "Master Bank.bank" and GUIDs.txt to src/fmod/out with the .snd file.
build.py then puts src/fmod/out in the aircraft's fmod folder.

X-Plane 12 loads banks from FMOD Studio 2.02 only: the tool refuses any other version.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from dominie import sounds  # noqa: E402

FMOD_GLOB = "/mnt/c/Program Files/FMOD SoundSystem/FMOD Studio 2.02*/fmodstudiocl.exe"
TEMPLATE = os.path.join(ROOT, "src", "fmod", "template")
PROJECT = os.path.join(ROOT, "build", "fmod_project")
FSPRO = os.path.join(PROJECT, "X-Plane Template.fspro")
OUT = os.path.join(ROOT, "src", "fmod", "out")
ACF = "Dominie_T1"


def winpath(p):
    return subprocess.check_output(["wslpath", "-w", p], text=True).strip()


def find_fmod():
    found = sorted(glob.glob(FMOD_GLOB), key=lambda p: [int(x) for x in re.findall(r"\d+", p.split("Studio")[-1])])
    if not found:
        sys.exit("FMOD Studio 2.02 not found (looked for %s). X-Plane 12 needs banks from 2.02." % FMOD_GLOB)
    return found[-1]


def run(cl, args):
    print("fmodstudiocl", " ".join(args[:-1]))
    r = subprocess.run([cl] + args, capture_output=True, text=True)
    out = (r.stdout + r.stderr).replace("\r", "")
    print(out)
    if r.returncode != 0 or re.search(r"(?m)^(Error|.*DOMINIE Error)", out):
        sys.exit("fmodstudiocl failed (exit %d)" % r.returncode)
    return out


def fresh_project():
    if os.path.isdir(PROJECT):
        shutil.rmtree(PROJECT)
    shutil.copytree(TEMPLATE, PROJECT)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--probe", action="store_true")
    args = ap.parse_args()
    cl = find_fmod()
    print("using", cl)
    fresh_project()
    if args.probe:
        script = os.path.join(ROOT, "src", "fmod", "probe.js")
        run(cl, ["-script", winpath(script), winpath(FSPRO)])
        return
    # the sound table and the audio folder, for the script
    data = sounds.spec()
    data["audio_dir"] = winpath(os.path.join(ROOT, "src", "fmod", "audio"))
    import wave
    data["lengths"] = {}
    for w in glob.glob(os.path.join(ROOT, "src", "fmod", "audio", "*.wav")):
        with wave.open(w) as wf:
            data["lengths"][os.path.basename(w)[:-4]] = wf.getnframes() / wf.getframerate()
    # the script gets the table as its first line (fmodstudiocl gives a script no arguments)
    with open(os.path.join(ROOT, "src", "fmod", "dominie_sounds.js")) as f:
        js = f.read()
    with open(os.path.join(PROJECT, "dominie_sounds.js"), "w", newline="\n") as f:
        f.write("var spec = " + json.dumps(data) + ";\n" + js)
    run(cl, ["-script", winpath(os.path.join(PROJECT, "dominie_sounds.js")), winpath(FSPRO)])
    run(cl, ["-build", "-export-guids", winpath(FSPRO)])
    os.makedirs(OUT, exist_ok=True)
    bank = glob.glob(os.path.join(PROJECT, "Build", "**", "Master Bank.bank"), recursive=True)
    guids = glob.glob(os.path.join(PROJECT, "**", "GUIDs.txt"), recursive=True)
    if not bank or not guids:
        sys.exit("build produced no Master Bank.bank / GUIDs.txt")
    shutil.copy(bank[0], os.path.join(OUT, "Master Bank.bank"))
    shutil.copy(guids[0], os.path.join(OUT, "GUIDs.txt"))
    with open(os.path.join(OUT, ACF + ".snd"), "w", newline="\n") as f:
        f.write(sounds.snd_text(ACF))
    print("written", OUT, os.listdir(OUT))


if __name__ == "__main__":
    main()
