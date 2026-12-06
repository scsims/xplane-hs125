#!/usr/bin/env python3
"""Play the Dominie's FMOD bank offline through X-Plane's own FMOD runtime and measure it.

    python3 tools/sound_check.py                     # the standard scenarios, levels in dBFS
    python3 tools/sound_check.py --wav out.wav       # also keep the rendered audio

X-Plane 12 ships the Linux FMOD libraries (Resources/dlls/64/libfmod*.so.13); this loads them with
ctypes, loads src/fmod/out/Master Bank.bank, and renders each scenario with the non-real-time WAV
writer: an event, its parameters (as X-Plane would set them from datarefs) and where the listener
is.  Each scenario is rendered to its own file and its level measured, so mixing faults (an event
that is silent, a cabin that is too quiet) show up without flying.
"""
import argparse
import ctypes as C
import os
import re
import subprocess
import sys
import tempfile
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
XP_DEFAULT = "/mnt/c/Program Files (x86)/Steam/steamapps/common/X-Plane 12"
OUT = os.path.join(ROOT, "src", "fmod", "out")
N1 = "sim.flightmodel2.engines.N1_percent[#]"
INSIDE = "sim.operation.sound.inside_ratio[0]"
IAS = "sim.flightmodel.position.indicated_airspeed"

# name: [(event, {parameter: value}, listener distance m from the event (0 = at it))], seconds
SCENARIOS = {
    "outside, idle, 20 m": ([("/engines/exterior_1", {N1: 41, INSIDE: 0}, 20)], 3),
    "outside, idle, 50 m": ([("/engines/exterior_1", {N1: 41, INSIDE: 0}, 50)], 3),
    "outside, idle, 200 m": ([("/engines/exterior_1", {N1: 41, INSIDE: 0}, 200)], 3),
    "outside, both idle 20 m": ([("/engines/exterior_1", {N1: 40.6, INSIDE: 0}, 20),
                                 ("/engines/exterior_2", {N1: 41.0, INSIDE: 0}, 20)], 4),
    "cabin, both idle": ([("/engines/interior_1", {N1: 40.6, INSIDE: 1}, 0),
                          ("/engines/interior_2", {N1: 41.0, INSIDE: 1}, 0)], 4),
    "outside, full, 20 m": ([("/engines/exterior_1", {N1: 98, INSIDE: 0}, 20)], 3),
    "cabin ext part, idle": ([("/engines/exterior_1", {N1: 41, INSIDE: 1}, 6)], 3),
    "cabin int part, idle": ([("/engines/interior_1", {N1: 41, INSIDE: 1}, 0)], 3),
    "cabin, idle (both)": ([("/engines/exterior_1", {N1: 41, INSIDE: 1}, 6),
                            ("/engines/interior_1", {N1: 41, INSIDE: 1}, 0)], 3),
    "cabin, starter alone": ([("/engines/starter", {N1: 20, INSIDE: 1}, 0)], 3),
    "cabin, starter 20%": ([("/engines/starter", {N1: 20, INSIDE: 1}, 0),
                            ("/engines/interior_1", {N1: 20, INSIDE: 1}, 0),
                            ("/engines/exterior_1", {N1: 20, INSIDE: 1}, 6)], 3),
    "cabin, full (both)": ([("/engines/exterior_1", {N1: 98, INSIDE: 1}, 6),
                            ("/engines/interior_1", {N1: 98, INSIDE: 1}, 0)], 3),
    "cabin, cruise air": ([("/environment/airflow", {IAS: 250, INSIDE: 1}, 0)], 3),
    "cabin, light rain": ([("/environment/rain", {"sim.weather.precipitation_on_aircraft_ratio": 0.2, INSIDE: 1}, 0)], 3),
    "cabin, heavy rain": ([("/environment/rain", {"sim.weather.precipitation_on_aircraft_ratio": 0.9, INSIDE: 1}, 0)], 3),
        "outside, click": ([("/cockpit/click", {INSIDE: 0}, 0)], 1),
    "cabin, click": ([("/cockpit/click", {INSIDE: 1}, 0)], 1),
}


class Vec(C.Structure):
    _fields_ = [("x", C.c_float), ("y", C.c_float), ("z", C.c_float)]


class Attr3D(C.Structure):
    _fields_ = [("position", Vec), ("velocity", Vec), ("forward", Vec), ("up", Vec)]


class Guid(C.Structure):
    _fields_ = [("d1", C.c_uint32), ("d2", C.c_uint16), ("d3", C.c_uint16), ("d4", C.c_ubyte * 8)]


def load_libs(xp):
    d = os.path.join(xp, "Resources", "dlls", "64")
    core = C.CDLL(os.path.join(d, "libfmod.so.13"), mode=C.RTLD_GLOBAL)
    studio = C.CDLL(os.path.join(d, "libfmodstudio.so.13"))
    return core, studio


def check(r, what):
    if r != 0:
        raise RuntimeError("%s: FMOD error %d" % (what, r))


def guids():
    g = {}
    for line in open(os.path.join(OUT, "GUIDs.txt")):
        m = re.match(r"(\{[0-9a-f-]+\}) (event|snapshot):(\S+)", line.strip())
        if m:
            g[m.group(3) if m.group(2) == "event" else "snapshot:" + m.group(3)] = m.group(1)
    return g


def render(xp, items, seconds, wav):
    """Child process: render one scenario to wav (FMOD's WAV writer is one file per system)."""
    core, studio = load_libs(xp)
    sysp = C.c_void_p()
    for minor in range(0x00, 0x40):     # the header version must match the library's
        r = studio.FMOD_Studio_System_Create(C.byref(sysp), 0x00020200 | minor)
        if r == 0:
            break
    check(r, "Studio_System_Create")
    corep = C.c_void_p()
    check(studio.FMOD_Studio_System_GetCoreSystem(sysp, C.byref(corep)), "GetCoreSystem")
    check(core.FMOD_System_SetOutput(corep, 5), "SetOutput WAVWRITER_NRT")   # 4 is NOSOUND_NRT
    check(core.FMOD_System_SetSoftwareFormat(corep, 48000, 3, 0), "SetSoftwareFormat stereo")
    check(studio.FMOD_Studio_System_Initialize(sysp, 256, 0, 0, C.c_char_p(wav.encode())), "Initialize")
    bank = C.c_void_p()
    check(studio.FMOD_Studio_System_LoadBankFile(sysp, os.path.join(OUT, "Master Bank.bank").encode(), 0,
                                                 C.byref(bank)), "LoadBankFile")
    # load all the audio now, as X-Plane would have long since done, not in the background
    check(studio.FMOD_Studio_Bank_LoadSampleData(bank), "LoadSampleData")
    check(studio.FMOD_Studio_System_FlushSampleLoading(sysp), "FlushSampleLoading")
    g = guids()
    listener = Attr3D(Vec(0, 0, 0), Vec(0, 0, 0), Vec(0, 0, 1), Vec(0, 1, 0))
    check(studio.FMOD_Studio_System_SetListenerAttributes(sysp, 0, C.byref(listener), None), "listener")
    insts = []
    # the cabin snapshot, as the .snd attaches it: playing whenever the camera is inside at all,
    # its intensity the inside ratio (NO_CABIN_SNAPSHOT=1 leaves it out, to compare)
    inside = max([p.get(INSIDE, 0) for _path, p, _d in items] + [0])
    if inside > 0 and "snapshot:/in_cockpit" in g and not os.environ.get("NO_CABIN_SNAPSHOT"):
        items = [("snapshot:/in_cockpit", {INSIDE: inside}, 0)] + list(items)
    for path, params, dist in items:
        gid = Guid()
        check(studio.FMOD_Studio_ParseID(g[path].encode(), C.byref(gid)), "ParseID " + path)
        desc, inst = C.c_void_p(), C.c_void_p()
        check(studio.FMOD_Studio_System_GetEventByID(sysp, C.byref(gid), C.byref(desc)), "GetEvent " + path)
        check(studio.FMOD_Studio_EventDescription_CreateInstance(desc, C.byref(inst)), "CreateInstance")
        for k, v in params.items():
            r = studio.FMOD_Studio_EventInstance_SetParameterByName(inst, k.encode(), C.c_float(v), 0)
            if r != 0:
                print("    (%s has no parameter %s: error %d)" % (path, k, r))
        a = Attr3D(Vec(dist * 0.6, 0, dist * 0.8), Vec(0, 0, 0), Vec(0, 0, 1), Vec(0, 1, 0))
        studio.FMOD_Studio_EventInstance_Set3DAttributes(inst, C.byref(a))
        check(studio.FMOD_Studio_EventInstance_Start(inst), "Start")
        insts.append(inst)
    blocks = int(seconds * 48000 / 1024) + 1
    for _ in range(blocks):
        check(studio.FMOD_Studio_System_Update(sysp), "Update")
    studio.FMOD_Studio_System_Release(sysp)


def level(wav):
    with wave.open(wav) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16 if w.getsampwidth() == 2 else np.float32)
        if w.getsampwidth() == 2:
            x = x / 32768.0
    x = x[len(x) // 4:] if len(x) > 4 * 48000 else x       # skip the start of the loops
    rms = np.sqrt(np.mean(x.astype(float) ** 2)) if len(x) else 0
    return 20 * np.log10(rms + 1e-9), 20 * np.log10(np.max(np.abs(x)) + 1e-9) if len(x) else -180


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xplane", default=os.environ.get("XPLANE_ROOT", XP_DEFAULT))
    ap.add_argument("--wav", help="directory to keep the rendered scenarios in")
    ap.add_argument("--child", nargs=2, help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.child:
        name, wav = args.child
        items, sec = SCENARIOS[name]
        render(args.xplane, items, sec, wav)
        return
    keep = args.wav
    tmp = keep or tempfile.mkdtemp()
    os.makedirs(tmp, exist_ok=True)
    print("%-24s %8s %8s" % ("scenario", "rms dB", "peak dB"))
    for name in SCENARIOS:
        wav = os.path.join(tmp, re.sub(r"\W+", "_", name).strip("_") + ".wav")
        r = subprocess.run([sys.executable, __file__, "--xplane", args.xplane, "--child", name, wav],
                           capture_output=True, text=True)
        if r.returncode != 0 or not os.path.exists(wav):
            print("%-24s FAILED %s" % (name, (r.stderr or r.stdout).strip().splitlines()[-1:]))
            continue
        if r.stdout.strip():
            print(r.stdout.rstrip())
        rms, pk = level(wav)
        print("%-24s %8.1f %8.1f" % (name, rms, pk))


if __name__ == "__main__":
    main()
