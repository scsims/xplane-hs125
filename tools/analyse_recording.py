#!/usr/bin/env python3
"""Analyse a recording of X-Plane's sound (tools/record_pc.py) against reference recordings.

    <venv>/bin/python tools/analyse_recording.py rec.wav                    # timeline
    <venv>/bin/python tools/analyse_recording.py rec.wav --seg 80 105 --ref ref.wav 30 50
    <venv>/bin/python tools/analyse_recording.py rec.wav --morse 1020          # decode the idents

Timeline: per 10 s, rms and peak (dBFS), clipped samples, and the strongest tonal lines.
--seg a b: for that stretch, octave spectrum, level fluctuation by band (dB std: the engines'
beating, crackle) and the whine line's pitch drift; with --ref, the same for a reference stretch.
Needs numpy and scipy.
"""
import argparse

import numpy as np
import scipy.io.wavfile as wavfile
import scipy.signal as sg

OCTAVES = [31.5, 63, 125, 250, 500, 1000, 2000, 4000, 8000, 16000]


def load(path):
    sr, x = wavfile.read(path)
    x = x.astype(float)
    if x.dtype != np.float32 and np.max(np.abs(x)) > 2:
        x /= 32768.0
    return sr, (x.mean(1) if x.ndim > 1 else x)


def lines(sr, seg, lo, hi, k=4):
    f, P = sg.welch(seg, sr, nperseg=16384)
    m = (f > lo) & (f < hi)
    d = 10 * np.log10(P[m] + 1e-20)
    base = sg.medfilt(d, 151)
    pk, _ = sg.find_peaks(d - base, height=8, distance=8)
    pk = pk[np.argsort(-(d - base)[pk])][:k]
    return " ".join("%d(%.0f)" % (f[m][p], (d - base)[p]) for p in sorted(pk))


def octaves(sr, seg):
    f, P = sg.welch(seg, sr, nperseg=8192)
    L = np.array([10 * np.log10(P[(f >= c / 2 ** .5) & (f < c * 2 ** .5)].sum() + 1e-20) for c in OCTAVES])
    return L - L.max()


def fluctuation(sr, seg):
    out = []
    for lo, hi in ((200, 1000), (1500, 4000), (4000, 10000)):
        y = sg.sosfilt(sg.butter(4, [lo, hi], "bp", fs=sr, output="sos"), seg)
        e = np.sqrt(sg.resample_poly(y ** 2, 1, sr // 100).clip(1e-20))
        db = 20 * np.log10(e)[50:-50]          # trim the filter edges
        out.append(np.std(db - sg.medfilt(db, 201)))
    return out


def drift(sr, seg, lo, hi):
    n = int(0.25 * sr)
    fr = []
    for i in range(0, len(seg) - n, n // 2):
        X = np.abs(np.fft.rfft(seg[i:i + n] * np.hanning(n), 8 * n))
        f = np.fft.rfftfreq(8 * n, 1 / sr)
        m = (f > lo) & (f < hi)
        fr.append(f[m][np.argmax(X[m])])
    fr = np.array(fr)
    return np.median(fr), 100 * np.std(fr) / np.median(fr)


MORSE = {".-": "A", "-...": "B", "-.-.": "C", "-..": "D", ".": "E", "..-.": "F", "--.": "G", "....": "H",
         "..": "I", ".---": "J", "-.-": "K", ".-..": "L", "--": "M", "-.": "N", "---": "O", ".--.": "P",
         "--.-": "Q", ".-.": "R", "...": "S", "-": "T", "..-": "U", "...-": "V", ".--": "W", "-..-": "X",
         "-.--": "Y", "--..": "Z"}


def morse(sr, seg, f0, lo=10.0, hi=99.0):
    """Decode Morse keyed on f0 Hz: tone elements lo..hi dB over the band's floor (a window
    below the strongest station picks out a fainter one).  Returns the words heard, most common first."""
    y = sg.sosfiltfilt(sg.butter(4, [f0 - 25, f0 + 25], "bp", fs=sr, output="sos"), seg)
    db = 20 * np.log10(np.sqrt(sg.resample_poly(y ** 2, 1, sr // 200).clip(1e-20)))     # 5 ms frames
    db -= np.percentile(db, 20)
    on = sg.medfilt(((db > lo) & (db < hi)).astype(float), 9) > 0.5
    d = np.diff(np.r_[0, on.astype(int), 0])
    words, letters, cur, end = [], [], "", None
    for a, b in zip(np.where(d == 1)[0], np.where(d == -1)[0]):
        dur = (b - a) * 0.005
        if dur < 0.06:
            continue
        if end is not None:
            gap = (a - end) * 0.005
            if gap > 0.3:
                letters.append(cur); cur = ""
            if gap > 1.5:
                words.append("".join(MORSE.get(l, "?") for l in letters if l)); letters = []
        cur += "-" if dur > 0.25 else "."
        end = b
    letters.append(cur)
    words.append("".join(MORSE.get(l, "?") for l in letters if l))
    counts = {}
    for w in words:
        if w:
            counts[w] = counts.get(w, 0) + 1
    return sorted(counts.items(), key=lambda kv: -kv[1])


def report(name, sr, seg):
    print("%-10s octaves %s" % (name, " ".join("%5.0f" % v for v in octaves(sr, seg))))
    fl = fluctuation(sr, seg)
    print("%-10s fluctuation dB: 200-1k %.1f  1.5-4k %.1f  4-10k %.1f" % (name, *fl))
    c, d = drift(sr, seg, 2000, 3200)
    print("%-10s whine line %.0f Hz, pitch drift %.2f %%" % (name, c, d))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("wav")
    ap.add_argument("--seg", nargs=2, type=float)
    ap.add_argument("--ref", nargs=3)
    ap.add_argument("--morse", nargs="+", type=float, metavar="HZ [LO HI]",
                    help="decode Morse idents on HZ (1020 VOR/ILS, 400 NDB); LO HI picks a level window in dB")
    a = ap.parse_args()
    sr, x = load(a.wav)
    if a.morse:
        f0, lo, hi = (list(a.morse) + [10.0, 99.0])[:3]
        seg = x[int(a.seg[0] * sr):int(a.seg[1] * sr)] if a.seg else x
        print("Morse on %.0f Hz:" % f0, ", ".join("%s x%d" % kv for kv in morse(sr, seg, f0, lo, hi)[:8]))
        return
    if not a.seg:
        print("%5s %7s %7s %7s  lines 60-600 Hz | 1-9 kHz" % ("t s", "rms", "peak", "clip"))
        for s in range(0, int(len(x) / sr), 10):
            seg = x[s * sr:(s + 10) * sr]
            print("%5d %7.1f %7.1f %7d  %s | %s" % (s, 20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-9),
                                                 20 * np.log10(np.max(np.abs(seg)) + 1e-9),
                                                 int((np.abs(seg) > 0.98).sum()),
                                                 lines(sr, seg, 60, 600, 3), lines(sr, seg, 1000, 9000, 4)))
        return
    print("%-10s octaves %s" % ("Hz", " ".join("%5g" % b for b in OCTAVES)))
    report("sim", sr, x[int(a.seg[0] * sr):int(a.seg[1] * sr)])
    if a.ref:
        rsr, r = load(a.ref[0])
        report("real", rsr, r[int(float(a.ref[1]) * rsr):int(float(a.ref[2]) * rsr)])


if __name__ == "__main__":
    main()
