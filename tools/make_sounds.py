#!/usr/bin/env python3
"""Synthesise the Dominie's sound files (src/fmod/audio/*.wav) for the FMOD project.

    <venv>/bin/python tools/make_sounds.py        # needs numpy

Everything is generated: there are no recordings.  Loops are made exactly periodic (tones with a
whole number of cycles, noise shaped in the frequency domain of a circular buffer) so that FMOD
can loop them without a click.  The engine loops are made at two reference N1s, from spectra
measured off real Viper recordings, and FMOD crossfades them and bends their pitch with N1.
"""
import os
import wave

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "src", "fmod", "audio")
SR = 44100
rng = np.random.default_rng(125)

# The Viper 301, measured from two recordings (a DH.125-1A taxying and departing, filmed from
# outside; a Dominie flight from RAF Cranwell, filmed in the cabin).  Tones lock to the shaft:
#   shaft line     95 Hz at idle (about 42 %), 166 Hz at high power      -> 229 Hz at 100 % (13 760 rpm)
#   whine          29 x shaft (2.75 kHz at idle, 4.9 kHz high) and 24 x shaft (2.3 / 4.05 kHz)
#   second harmonic of the 29 x line, weaker
# Broadband levels in third-octave bands (dB, 31.5 Hz .. 16 kHz), tones removed; the cameras
# lost the bass below about 60 Hz, which is put back by estimate (EST rows).
SHAFT_100 = 229.3
BLADES = (29, 24)
BANDS = [31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600,
         2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 12500, 16000]
ENV = {
    # outside, taxying at idle: hiss peaked at 1.25-2.5 kHz
    "ext_idle": [-30, -30, -29, -28, -28, -28, -28, -27, -25, -24, -23, -21, -18, -13, -11, -10, -4, -3,
                 -5, 0, -5, -7, -10, -17, -22, -30, -43, -48],
    # outside, take-off power: broad jet roar 300 Hz-1.6 kHz
    "ext_roar": [-20, -18, -16, -15, -14, -13, -12, -10, -9, -8, -5, -4, -3, -2, -2, -1, 0, 0,
                 -4, -6, -9, -13, -20, -27, -35, -40, -45, -49],
    # cabin, engines at idle
    "cab_idle": [-24, -22, -20, -19, -18, -16, -14, -11, -10, -9, -9, -8, -5, 0, 0, -4, -4, -7,
                 -9, -7, -15, -21, -23, -32, -38, -43, -61, -67],
    # cabin, cruise: almost all air noise (engines throttled back, whine faint)
    "cab_air": [-22, -20, -18, -17, -16, -13, -10, -6, -3, -2, -1, -1, -2, 0, 0, -5, -8, -11,
                -15, -19, -22, -27, -29, -32, -39, -42, -59, -68],
    # cabin, high power
    "cab_high": [-22, -20, -19, -18, -17, -16, -12, -9, -7, -6, -4, -2, 0, 0, -3, -5, -5, -8,
                 -10, -13, -17, -20, -18, -31, -37, -39, -58, -77],
}
# FMOD bends each loop's pitch with N1 from the N1 it was made at (src/dominie/sounds.py)
REF_LOW = 45.0
REF_HIGH = 85.0
ENGINE_LOOP = 6.0   # seconds: long enough that the loop is not heard repeating


def save(name, x, peak=0.8):
    x = np.asarray(x, dtype=float)
    m = np.max(np.abs(x)) or 1.0
    y = np.int16(np.clip(x / m * peak, -1, 1) * 32767)
    os.makedirs(OUT, exist_ok=True)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(y.tobytes())
    return len(y) / SR


def t_axis(sec):
    return np.arange(int(sec * SR)) / SR


def loop_noise(sec, shape):
    """Periodic noise: random phases with a magnitude given by shape(freq)."""
    n = int(sec * SR)
    f = np.fft.rfftfreq(n, 1 / SR)
    mag = shape(np.maximum(f, 1.0))
    spec = mag * np.exp(2j * np.pi * rng.random(len(f)))
    spec[0] = 0
    return np.fft.irfft(spec, n)


def tone(t, f, sec):
    """A sine with a whole number of cycles in the loop, so it loops cleanly."""
    f = round(f * sec) / sec
    return np.sin(2 * np.pi * f * t)


def band(f, lo, hi, slope=2.0):
    return 1.0 / (1 + (lo / f) ** slope) / (1 + (f / hi) ** slope)


def envelope(t, attack, decay):
    return np.minimum(t / attack, 1.0) * np.exp(-np.maximum(t - attack, 0) / decay)


def shaped(sec, env, smooth=True):
    """Periodic noise with a third-octave spectrum from ENV, interpolated on log frequency."""
    lb, db = np.log(BANDS), np.array(ENV[env], float)
    # per-Hz amplitude (third-octave bands widen with f), rolled off below 25 Hz
    return loop_noise(sec, lambda f: 10 ** (np.interp(np.log(f), lb, db, right=-90) / 20) / np.sqrt(f)
                      / (1 + (25 / f) ** 4))


def wander(sec, hz, n=1):
    """Slow periodic random modulation, mean 0, rms 1."""
    out = []
    for _ in range(n):
        m = loop_noise(sec, lambda f: 1.0 / (1 + (f / hz) ** 4))
        out.append(m / np.sqrt(np.mean(m ** 2)))
    return out


def fm_tone(sec, f0, depth, rate=1.5):
    """A tone that wanders in pitch by depth (fraction) and slightly in level, as a real
    shaft line does (pitch freely, level barely); made with a whole number of cycles so the loop is seamless."""
    fm, am = wander(sec, rate, 2)
    f = f0 * (1 + depth * fm)
    n = len(f)
    cycles = f.sum() / SR
    f *= round(cycles) / cycles
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * (1 + 0.07 * am)     # the real lines hold level within about 1 dB


def band_power(x, lo, hi):
    X = np.abs(np.fft.rfft(x)) ** 2
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    return X[(fr >= lo) & (fr < hi)].sum()


def engine(t, sec, env, ref, tone_db, harm_db):
    """One engine at ref % N1: the measured broadband bed, plus the two compressor lines and the
    shaft buzz, each tone set relative to the noise in its own third-octave band (the recordings
    show the lines standing a few dB over the band noise)."""
    bed = shaped(sec, env)
    fs = SHAFT_100 * ref / 100
    out = bed.copy()
    lines = [(BLADES[0] * fs, tone_db + 5), (BLADES[1] * fs, tone_db), (2 * BLADES[0] * fs, tone_db + harm_db),
             (2 * BLADES[1] * fs, tone_db + harm_db - 5), (3 * BLADES[0] * fs, tone_db + harm_db - 8),
             (fs, tone_db + 2), (2 * fs, tone_db - 3), (3 * fs, tone_db - 8)]
    for f0, rel in lines:
        if f0 > SR / 2 - 500:
            continue
        x = fm_tone(sec, f0, 0.003, 1.0)     # slow drift, 0.3-0.5 % as measured on the real whine
        nb = band_power(bed, f0 / 2 ** (1 / 6), f0 * 2 ** (1 / 6))
        nt = band_power(x, f0 / 2 ** (1 / 6), f0 * 2 ** (1 / 6))
        out += x * np.sqrt(nb / nt) * 10 ** (rel / 20)
    return out


def roar(t, sec):
    """Jet roar at high power: the take-off spectrum, with the slow turbulent surging heard in
    the recording (about 2 dB at 2-6 Hz).  No crackle: the recording has none, and synthetic
    bursts were heard as clicking."""
    x = shaped(sec, "ext_roar")
    surge, = wander(sec, 4.0)
    return x * 10 ** (2.0 * surge / 20)


def circ_filter(x, *resonances, lo=0.0, hi=None):
    """Filter a loop in the frequency domain (circular, so it still loops cleanly): a sum of
    resonant peaks (freq, Q, gain), optionally band-limited."""
    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    h = np.zeros_like(f)
    for f0, q, g in resonances:
        h += g / np.sqrt(1 + (q * (f / f0 - f0 / np.maximum(f, 1))) ** 2)
    if lo:
        h /= np.sqrt(1 + (lo / np.maximum(f, 1)) ** 4)
    if hi:
        h /= np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(np.fft.rfft(x) * h, n)


def strikes(sec, rate, jitter):
    """Times of a mechanical striker (trembler bell, buzzer armature): a nominal rate with
    cycle-to-cycle jitter, an exact whole number of strikes per loop."""
    k = max(1, round(sec * rate))
    d = (1 + jitter * rng.standard_normal(k)).clip(0.5, 1.5)
    return np.cumsum(d / d.sum() * sec) - d[0] / d.sum() * sec


def ring(t, sec, times, partials, amp=None):
    """Struck metal: each strike excites inharmonic partials (freq, level, decay s); the ring
    carries on round the loop's end."""
    out = np.zeros_like(t)
    for i, t0 in enumerate(times):
        a = 1.0 if amp is None else amp[i]
        d_ = (t - t0) % sec
        for f, lv, dec in partials:
            out += a * lv * np.sin(2 * np.pi * round(f * sec) / sec * d_) * np.exp(-d_ / dec)
    return out


def impulses(t, sec, times, width, amp=None):
    out = np.zeros_like(t)
    for i, t0 in enumerate(times):
        d_ = (t - t0 + sec / 2) % sec - sec / 2
        out += (1.0 if amp is None else amp[i]) * np.exp(-(d_ / width) ** 2)
    return out


def rain(sec, rate, wash=0.0):
    """Rain drumming on the skin (the user): random drops (Poisson in time, lognormal in size),
    each a broadband tick that rings the skin panels: a dull thud, a panel ring and a bright tick;
    made in the frequency domain of the loop, so it loops cleanly.  wash adds the hiss of a
    downpour too dense to hear as drops."""
    n = int(sec * SR)
    x = np.zeros(n)
    k = rng.poisson(rate * sec)
    idx = rng.integers(0, n, k)
    np.add.at(x, idx, rng.lognormal(0.0, 0.7, k) * rng.choice([-1.0, 1.0], k))
    x = circ_filter(x, (250, 2.0, 1.0), (650, 3.0, 0.6), (3500, 1.2, 0.45), lo=90, hi=9000)
    if wash:
        w = loop_noise(sec, lambda f: band(f, 800, 6000, 1.5))
        x += wash * w * np.sqrt(np.mean(x ** 2) / np.mean(w ** 2))
    return x


def touchdown_screech():
    """Touchdown (the user: the pure-tone squeak sounded synthetic): each main wheel's tyre,
    not turning, is dragged up to speed by the runway.  The rubber sticks and slips: a sawtooth
    relaxation oscillation, its period jittering, that falls in pitch as the slip dies, shaped by
    the tyre's resonances, with broadband scrub at the first contact and the oleo's thump; the
    two mains touch a fraction of a second apart, the second a little softer.  Heard through the
    floor, so the top is rolled off.  (Its own random generator, so the other sounds stay as
    they were.)"""
    g = np.random.default_rng(1964)
    sec = 1.1
    t = t_axis(sec)
    n = len(t)

    def smooth_noise(width):
        k = np.ones(width) / width
        x = np.convolve(g.standard_normal(n + width), k, "same")[:n]
        return x / (np.std(x) or 1.0)

    def chirp(t0, f0, f1, dur, amp):
        tt = t - t0
        on = tt >= 0
        f = f0 + (f1 - f0) * np.clip(tt / dur, 0, 1) ** 0.7
        f = f * (1 + 0.03 * smooth_noise(30) + 0.012 * g.standard_normal(n))        # stick-slip jitter
        ph = np.cumsum(np.where(on, f, 0.0)) / SR
        saw = 2 * (ph % 1.0) - 1
        env = np.where(on, np.minimum(np.maximum(tt, 0) / 0.004, 1)
                       * np.exp(-np.maximum(tt - 0.04, 0) / (dur * 0.4)), 0.0)
        rough = np.clip(1 + 0.45 * smooth_noise(400), 0.2, 2.0)                    # the grip comes and goes
        return amp * saw * env * rough, env

    s1, e1 = chirp(0.02, 1500, 1000, 0.34, 1.0)
    s2, e2 = chirp(0.11, 1420, 960, 0.30, 0.7)
    squeal = circ_filter(s1 + s2, (1150, 3, 1.0), (2350, 4, 0.75), (3650, 5, 0.45), (5300, 6, 0.2), lo=450, hi=6500)
    # rubber scrub: noise strongest at first contact, gone sooner than the squeal
    scrub = circ_filter(g.standard_normal(n), (1800, 0.7, 1.0), lo=500, hi=6000)
    scrub *= e1 ** 2.5 + 0.7 * e2 ** 2.5
    # the oleos' thumps
    thump = np.zeros(n)
    for t0, a in ((0.02, 1.0), (0.11, 0.8)):
        tt = np.maximum(t - t0, 0)
        on = t >= t0
        thump += on * a * (np.sin(2 * np.pi * 58 * tt) + 0.4 * np.sin(2 * np.pi * 37 * tt)) * envelope(tt + 1e-9, 0.003, 0.11)
    out = 0.6 * squeal / np.std(squeal) + 0.35 * scrub / np.std(scrub) + 1.4 * thump / np.max(np.abs(thump))
    out = circ_filter(out, (1000, 0.01, 1.0), hi=5000)                             # through the floor
    out *= np.minimum(np.maximum(sec - 0.05 - t, 0) / 0.05, 1)                     # no click at the end
    return out


def main():
    made = {}
    # ---------------------------------------------------------------- engines
    sec = ENGINE_LOOP
    t = t_axis(sec)
    # outside, in front, the inlet's blade tones dominate: "screaming"
    # Each engine gets its own loops, made with independent noise and pitch drift: two engines
    # playing one file a few Hz apart beat like a flanger, where real engines' beats smear out.
    for eng in (1, 2):
        for name, env, ref, tone_db, harm in (("eng_ext_low", "ext_idle", REF_LOW, 11.0, -3),
                                              ("eng_ext_high", "ext_idle", REF_HIGH, 10.0, -2),
                                              ("eng_cab_low", "cab_idle", REF_LOW, 5.0, -8),
                                              ("eng_cab_high", "cab_high", REF_HIGH, 3.0, -8)):
            n = "%s_%d" % (name, eng)
            made[n] = save(n, engine(t, sec, env, ref, tone_db, harm))
        made["eng_roar_%d" % eng] = save("eng_roar_%d" % eng, roar(t, sec))
    st_t = t_axis(2.0)
    t, sec = st_t, 2.0
    # DC starter-generator (PN Introduction para 2), geared to the engine, at 20 % N1 (pitch follows
    # N1 in FMOD).  Cranking it draws hundreds of amps: the commutator whines (bars x rev/s, EST 1.6
    # kHz here), the reduction gears sing, and the brushes and cooling fan hiss.
    st = loop_noise(sec, lambda f: band(f, 300, 4000, 2) / np.sqrt(f / 300))
    for f0, rel in ((1600, 8), (3200, 0), (4800, -6), (760, 2), (1520, -6), (95, -2)):
        x = fm_tone(sec, f0, 0.004, 4.0)
        st += x * np.sqrt(band_power(st, f0 / 1.12, f0 * 1.12) / band_power(x, f0 / 1.12, f0 * 1.12)) * 10 ** (rel / 20)
    st *= 1 + 0.12 * wander(sec, 8.0)[0]
    made["starter"] = save("starter", st, 0.6)
    # cut-out: the contactor clunks open, the current collapses and the whine sags and dies over
    # about a second (the machine keeps turning with the engine, now as a generator)
    tt = t_axis(1.4)
    idx = np.clip(np.cumsum(1 - 0.35 * (1 - np.exp(-tt / 0.4))), 0, len(st) - 1).astype(int)
    sag = st[idx] * np.exp(-tt / 0.3)
    clunk = circ_filter(np.exp(-((tt - 0.004) / 0.0008) ** 2), (220, 3, 1.0), (1800, 4, 0.4))
    made["starter_tail"] = save("starter_tail", sag / np.max(np.abs(sag)) + 0.5 * clunk / np.max(np.abs(clunk)), 0.6)

    # ---------------------------------------------------------------- airframe and ground
    sec = 3.0
    t = t_axis(sec)
    made["roar_low"] = save("roar_low", loop_noise(sec, lambda f: band(f, 30, 260, 2)))     # gear and airbrake buffet
    # cabin air noise in cruise, measured (Dominie cabin recording): a dull broad roar, 200 Hz to
    # 1.25 kHz, with slow buffeting
    sec = 8.0
    air = shaped(sec, "cab_air")
    air *= 10 ** (1.5 * wander(sec, 1.5)[0] / 20)
    made["airflow"] = save("airflow", air)
    # skin friction: the boundary layer hissing on the fuselage, close to the cockpit, a bright
    # rush of 1-8 kHz that grows quickly with speed
    hiss = loop_noise(sec, lambda f: band(f, 900, 7000, 1.5) * (1 + 0.6 * band(f, 2000, 3500, 2)))
    hiss *= 10 ** (1.0 * wander(sec, 3.0)[0] / 20)
    made["air_hiss"] = save("air_hiss", hiss)
    sec = 3.0
    roll = loop_noise(sec, lambda f: band(f, 20, 300, 2))
    for _ in range(18):                                # runway joints and bumps
        c = rng.random() * sec
        d_ = (t - c + sec / 2) % sec - sec / 2             # circular, so bumps near the ends wrap
        roll += 0.25 * np.max(np.abs(roll)) * np.exp(-(d_ / 0.012) ** 2) * np.sin(2 * np.pi * 60 * d_)
    made["ground_roll"] = save("ground_roll", roll)
    sec = 1.5
    t = t_axis(sec)
    # undercarriage and flaps are hydraulic (PN Introduction para 7): fluid rushing through the
    # selector valve and lines, with a groan from the jacks, not an electric motor
    sec = 3.0
    t = t_axis(sec)
    hiss = loop_noise(sec, lambda f: band(f, 500, 6000, 2))
    groan = circ_filter(loop_noise(sec, lambda f: band(f, 40, 300, 2)), (120, 6, 1.0), (175, 8, 0.6))
    surge = 1 + 0.2 * wander(sec, 2.0)[0]
    made["gear_motor"] = save("gear_motor", surge * (hiss / np.std(hiss) + 0.7 * groan / np.std(groan)), 0.5)
    hiss2 = loop_noise(sec, lambda f: band(f, 700, 5000, 2))
    groan2 = circ_filter(loop_noise(sec, lambda f: band(f, 50, 300, 2)), (150, 6, 1.0))
    made["flap_motor"] = save("flap_motor", surge * (hiss2 / np.std(hiss2) + 0.5 * groan2 / np.std(groan2)), 0.5)
    # when the jacks reach their stops the flow dies away over half a second or so
    tt = t_axis(1.2)
    n = len(tt)        # the loops are made peak-normalised, so the tails start at the loop's level
    for name, src, gain in (("gear_tail", surge * (hiss / np.std(hiss) + 0.7 * groan / np.std(groan)), 0.5),
                            ("flap_tail", surge * (hiss2 / np.std(hiss2) + 0.5 * groan2 / np.std(groan2)), 0.5)):
        env = np.exp(-tt / 0.3) * np.minimum(tt / 0.003, 1)
        made[name] = save(name, src[:n] * env, gain)
    t = t_axis(0.45)
    thunk = (np.sin(2 * np.pi * 70 * t) + 0.5 * rng.standard_normal(len(t)) * np.exp(-t / 0.02)) * envelope(t, 0.003, 0.09)
    made["gear_thunk"] = save("gear_thunk", thunk)
    made["touchdown"] = save("touchdown", touchdown_screech())
    # a 1960s toggle switch: a spring snaps the lever over; a sharp metallic tick and a dull
    # knock of the panel
    t = t_axis(0.08)
    click = (rng.standard_normal(len(t)) * np.exp(-t / 0.0007)
             + sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d) for f, a, d in
                   ((3350, 0.5, 0.004), (5900, 0.3, 0.002), (1450, 0.25, 0.006)))
             + 0.6 * np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.008))
    made["click"] = save("click", click, 0.6)

    # ---------------------------------------------------------------- warnings (loops)
    # 1960s warnings are electro-mechanical (PN: the fire wire "rings a bell"; one "warning horn"
    # serves the undercarriage and the Mach/airspeed switch; a "stick shaker motor" on the column).
    sec = 2.0
    t = t_axis(sec)
    # fire bell: a trembler bell, the hammer beating a steel gong about 18 times a second.  The gong
    # rings with inharmonic partials, each a close pair (an imperfect dome beats), and the
    # armature contact adds a dull clack at each blow.
    hits = strikes(sec, 18.0, 0.04)
    amp = 1 + 0.15 * rng.standard_normal(len(hits))
    partials = [(1180, 1.0, 0.35), (1187, 0.6, 0.35), (2830, 0.55, 0.18), (2851, 0.35, 0.18),
                (4920, 0.3, 0.08), (7310, 0.15, 0.04)]
    bell = ring(t, sec, hits, partials, amp)
    clack = circ_filter(impulses(t, sec, hits, 0.0004, amp), (900, 2, 1.0), (3200, 3, 0.6))
    bell += 0.8 * clack / np.max(np.abs(clack)) * np.max(np.abs(bell))
    buzz = loop_noise(sec, lambda f: band(f, 80, 400, 2))
    bell += 0.03 * np.max(np.abs(bell)) * buzz / np.std(buzz)          # armature buzz
    made["fire_bell"] = save("fire_bell", bell, 0.7)
    # when the power goes, the hammer stops and the gong rings on, its upper partials dying first
    tt = t_axis(2.5)
    tail = ring(tt, 100.0, [0.0], [(f, lv, dec * 3.5) for f, lv, dec in partials])
    tail *= np.minimum(tt / 0.002, 1)
    made["bell_tail"] = save("bell_tail", tail, 0.5)      # a single blow: below the loop's peak
    # warning horn: a vibrating-diaphragm (Klaxon-type) electric horn.  An interrupter drives the
    # diaphragm about 290 times a second with an irregular, raspy blow; the trumpet's resonances
    # shape it.
    blows = strikes(sec, 290.0, 0.012)
    amp = 1 + 0.08 * rng.standard_normal(len(blows))
    raw = impulses(t, sec, blows, 0.00018, amp) - impulses(t, sec, blows + 0.0011, 0.0004, amp) * 0.45
    horn = circ_filter(raw, (580, 4, 1.0), (1450, 5, 0.9), (2600, 6, 0.5), (3900, 8, 0.25), lo=250, hi=5500)
    horn = np.tanh(2.5 * horn / np.max(np.abs(horn)))       # overdriven diaphragm
    made["horn"] = save("horn", horn, 0.6)
    # the diaphragm runs down: a fifth of a second of the horn, falling in pitch and dying away
    tt = t_axis(0.25)
    idx = np.clip(np.cumsum(1 - 0.6 * tt / 0.25), 0, len(horn) - 1).astype(int)
    made["horn_tail"] = save("horn_tail", horn[idx] * np.exp(-tt / 0.05) * np.minimum(tt / 0.003, 1), 0.6)
    # stick shaker: an electric motor spinning an out-of-balance weight on the column at about
    # 22 Hz: knocks in the column and a motor whirr
    knocks = strikes(sec, 22.0, 0.03)
    shake = circ_filter(impulses(t, sec, knocks, 0.002, 1 + 0.2 * rng.standard_normal(len(knocks))),
                        (90, 2, 1.0), (240, 3, 0.6), (700, 4, 0.25), lo=40)
    shake /= np.max(np.abs(shake))
    whirr = loop_noise(sec, lambda f: band(f, 400, 2000, 2)) * (1 + 0.5 * np.sin(2 * np.pi * 22 * t))
    shake += 0.12 * whirr / np.max(np.abs(whirr))
    made["shaker"] = save("shaker", shake, 0.6)
    sec = 1.0
    t = t_axis(sec)
    for name, f, keying in (("marker_outer", 400, lambda p: (p % 0.5) < 0.375),
                            ("marker_middle", 1300, lambda p: ((p % 0.5) < 0.083) or (0.166 <= (p % 0.5) < 0.416)),
                            ("marker_inner", 3000, lambda p: (p % (1 / 6)) < 0.083)):
        key = np.array([1.0 if keying(p) else 0.0 for p in t])
        key = np.convolve(key, np.ones(88) / 88, mode="same")       # 2 ms edges, no clicks
        # the audio of a valve receiver and headset: some distortion, band-limited 300 Hz-3.5 kHz,
        # with a little hiss
        hiss = loop_noise(sec, lambda q: band(q, 300, 3500, 2))
        x = np.tanh(1.8 * tone(t, f, sec)) * key + 0.03 * hiss / np.std(hiss)
        made[name] = save(name, circ_filter(x, (1200, 0.4, 1.0), lo=300, hi=3500), 0.5)
    # Morse ident tones, keyed by the radio script: 1020 Hz for VOR and ILS, 400 Hz for NDBs (EST),
    # through the same valve receiver and headset as the marker tones
    sec = 1.0
    t = t_axis(sec)
    for name, f in (("ident_1020", 1020), ("ident_400", 400)):
        hiss = loop_noise(sec, lambda q: band(q, 300, 3500, 2))
        x = np.tanh(1.6 * tone(t, f, sec)) + 0.03 * hiss / np.std(hiss)
        made[name] = save(name, circ_filter(x, (1200, 0.4, 1.0), lo=300, hi=3500), 0.5)
    # ---------------------------------------------------------------- rain on the skin
    # (last, so the random draws for every earlier sound are unchanged)
    made["rain_light"] = save("rain_light", rain(4.0, 45))
    made["rain_heavy"] = save("rain_heavy", rain(4.0, 900, wash=0.6))
    for k, v in sorted(made.items()):
        print("%-14s %.2f s" % (k, v))


if __name__ == "__main__":
    main()
