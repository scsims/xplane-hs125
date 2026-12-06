"""Record what the PC is playing (Windows loopback of the default output) to a WAV file, to
analyse X-Plane's sound from a real session.  Runs under WINDOWS Python with `soundcard` and numpy:

    <win venv>\\Scripts\\python.exe tools\\record_pc.py <seconds> <out.wav>

Captures 48 kHz stereo from the default speaker's loopback, so whatever X-Plane sends to the
headphones is recorded exactly, with no microphone.
"""
import sys
import wave

import numpy as np
import soundcard as sc

SR = 48000


def main():
    sec = float(sys.argv[1])
    out = sys.argv[2]
    spk = sc.default_speaker()
    mic = sc.get_microphone(spk.name, include_loopback=True)
    print("recording %.0f s from %s" % (sec, spk.name), flush=True)
    chunks = []
    with mic.recorder(samplerate=SR, channels=2) as rec:
        for _ in range(int(sec)):
            chunks.append(rec.record(numframes=SR))
    x = np.concatenate(chunks)
    y = np.int16(np.clip(x, -1, 1) * 32767)
    with wave.open(out, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())
    print("written", out, "peak %.1f dBFS" % (20 * np.log10(np.max(np.abs(x)) + 1e-9)))


if __name__ == "__main__":
    main()
