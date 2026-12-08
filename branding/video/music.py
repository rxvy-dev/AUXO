"""Music for Auxo's videos, synthesized from nothing (no samples, no one else's music).
--style smooth (the default): calm dark synthwave with a melody. --style phonk: the busy one.

  python3 music.py OUT.wav --bars 16 [--bpm 128] [--drop 4] [--hits 9.5,22.1] [--seed 5]

A minor (Am - F - C - G). The intro is a filtered pad and arp; at bar --drop the drums and the sidechained
bass come in. --hits puts an impact (a boom and a crash) at those seconds: line them up with the cuts.
"""
import argparse
import wave

import numpy as np
from scipy import signal

SR = 44100


def env(n, a=0.005, d=0.2, s=0.0, r=0.05, length=None):
    """An ADSR envelope, n samples long (sustain until length, then release)."""
    t = np.arange(n) / SR
    length = length if length is not None else n / SR
    e = np.where(t < a, t / max(a, 1e-6), s + (1 - s) * np.exp(-(t - a) / max(d, 1e-6)))
    rel = t > length
    e[rel] *= np.exp(-(t[rel] - length) / max(r, 1e-6))
    return e


def lp(x, cutoff, q=0.707):
    b, a = signal.iirfilter(2, min(cutoff, SR / 2 - 100) / (SR / 2), btype="low", ftype="butter")
    return signal.lfilter(b, a, x)


def hp(x, cutoff):
    b, a = signal.iirfilter(2, cutoff / (SR / 2), btype="high", ftype="butter")
    return signal.lfilter(b, a, x)


def bp(x, lo, hi):
    b, a = signal.iirfilter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band", ftype="butter")
    return signal.lfilter(b, a, x)


def saw(f, n, detune=0.0, rng=None):
    t = np.arange(n) / SR
    ph = (rng.random() if rng is not None else 0.0)
    return 2 * ((t * f * (1 + detune) + ph) % 1.0) - 1


def square(f, n, pw=0.5):
    t = np.arange(n) / SR
    return np.where((t * f) % 1.0 < pw, 1.0, -1.0)


def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def kick(n=int(0.45 * SR)):
    t = np.arange(n) / SR
    f = 45 + 110 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.sin(ph) * np.exp(-t * 9)
    click = np.random.default_rng(1).normal(0, 1, n) * np.exp(-t * 400) * 0.3
    return np.tanh((body + click) * 1.8) * 0.95


def clap(rng, n=int(0.3 * SR)):
    t = np.arange(n) / SR
    noise = bp(rng.normal(0, 1, n), 900, 5000)
    e = np.exp(-t * 18)
    for d in (0.0, 0.011, 0.022):                       # a clap is a few hands, not one
        e += np.where(t > d, np.exp(-(t - d) * 120), 0) * 0.6
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 30) * 0.4
    return (noise * e * 0.5 + tone) * 0.8


def hat(rng, open_=False):
    n = int((0.25 if open_ else 0.05) * SR)
    t = np.arange(n) / SR
    return hp(rng.normal(0, 1, n), 7000) * np.exp(-t * (12 if open_ else 90)) * 0.35


def cowbell(n=int(0.25 * SR)):                          # the phonk bell
    t = np.arange(n) / SR
    x = square(587, n, 0.5) + square(845, n, 0.5)
    return bp(x, 500, 3000) * np.exp(-t * 14) * 0.18


def impact(rng, n=int(2.5 * SR)):
    t = np.arange(n) / SR
    f = 30 + 70 * np.exp(-t * 6)
    boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2)
    crash = hp(rng.normal(0, 1, n), 3000) * np.exp(-t * 2.6) * 0.35
    return np.tanh((boom * 1.4 + crash)) * 0.9


def riser(rng, seconds):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    x = rng.normal(0, 1, n)
    out = np.zeros(n)
    steps = 24
    for i in range(steps):                               # a noise sweep, opening up
        a, b = i * n // steps, (i + 1) * n // steps
        c = 300 + (9000 - 300) * (i / steps) ** 2
        out[a:b] = lp(x, c)[a:b]
    return out * (t / seconds) ** 2 * 0.35


def place(track, sound, at, gain=1.0):
    i = int(at * SR)
    if i >= len(track):
        return
    m = min(len(sound), len(track) - i)
    track[i:i + m] += sound[:m] * gain


def make(bars=16, bpm=128, drop=4, hits=(), seed=5, fade_in=True):
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = 4 * beat
    total = bars * bar + 2.5
    n = int(total * SR)
    drums, bass, synth, fx = (np.zeros(n) for _ in range(4))
    side = np.ones(n)                                     # the sidechain: everything ducks under the kick
    chords = [(57, (69, 72, 76)), (53, (65, 69, 72)), (48, (67, 72, 76)), (55, (67, 71, 74))]   # Am F C G
    k = kick()
    for b in range(bars):
        t0 = b * bar
        root, notes = chords[b % 4]
        drops = b >= drop
        # pad: detuned saws, filtered (opens at the drop)
        ln = int(bar * SR)
        pad = sum(saw(midi(m), ln, d, rng) for m in notes for d in (-0.004, 0.004))
        pad = lp(pad, 1400 if drops else 500 + 140 * b) * env(ln, 0.25, 2.0, 0.8, 0.3, bar - 0.1) * 0.05
        place(synth, pad, t0)
        # arp: 16ths over the chord, a square with a delay
        for s in range(16):
            m = notes[[0, 1, 2, 1, 2, 0, 2, 1][s % 8]] + (12 if s % 8 == 4 else 0)
            ln2 = int(beat / 4 * SR)
            note = square(midi(m), ln2, 0.3) * env(ln2, 0.002, 0.07, 0.0)
            note = lp(note, 2600 if drops else 900 + 120 * b) * (0.055 if drops else 0.04)
            at = t0 + s * beat / 4
            place(synth, note, at)
            place(synth, note * 0.35, at + beat * 0.75)          # the delay
        if not drops:
            continue
        # drums
        for q in range(4):
            place(drums, k, t0 + q * beat, 0.9)
            i0 = int((t0 + q * beat) * SR)
            dk = np.minimum(1, 0.25 + np.arange(int(0.3 * SR)) / (0.3 * SR) * 0.75)
            side[i0:i0 + len(dk)] = np.minimum(side[i0:i0 + len(dk)], dk[:max(0, n - i0)])
        for q in (1, 3):
            place(drums, clap(rng), t0 + q * beat, 0.7)
        for s in range(16):
            vel = 0.5 + 0.5 * (s % 2 == 0) + rng.uniform(-0.1, 0.1)
            place(drums, hat(rng, open_=(s % 8 == 6)), t0 + s * beat / 4, vel * 0.6)
            if s in (3, 6, 10, 14):
                place(drums, cowbell(), t0 + s * beat / 4, 0.8)
        if b % 4 == 3:                                     # a roll into the next bar
            for s in range(8):
                place(drums, clap(rng), t0 + 3 * beat + s * beat / 8, 0.15 + s * 0.05)
        # bass: 8ths on the root, an octave jump on the off-beat, a saw through a low-pass
        for e8 in range(8):
            m = root - 12 + (12 if e8 % 4 == 3 else 0)
            ln3 = int(beat / 2 * SR)
            note = (saw(midi(m), ln3) + 0.6 * square(midi(m) / 2, ln3)) * env(ln3, 0.003, 0.12, 0.25, 0.03, beat / 2 - 0.05)
            place(bass, lp(note, 360) * 0.22, t0 + e8 * beat / 2)
    # the build into the drop
    if drop > 0:
        place(fx, riser(rng, bar * 1.0), (drop - 1) * bar)
        place(fx, impact(rng), drop * bar, 0.8)
    for h in hits:
        place(fx, impact(rng), h, 0.9)
    mix = drums + (bass + synth) * side + fx
    # a touch of glue: soft clip and a high-pass for the mud
    mix = hp(mix, 30)
    mix /= max(1e-9, np.abs(mix).max())
    mix = np.tanh(mix * 1.5) / np.tanh(1.5)          # gentle: it only rounds off the loudest hits
    if fade_in:
        mix[:int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))
    end = int(bars * bar * SR)
    tail = n - end
    mix[end:] *= np.exp(-np.arange(tail) / SR * 2.2)
    mix /= max(1e-9, np.abs(mix).max()) / 0.9
    stereo = np.stack([mix, np.roll(mix, int(0.0007 * SR)) * 0.98], axis=1)   # a little width
    return stereo


def tri(f, n):
    t = np.arange(n) / SR
    return 2 * np.abs(2 * ((t * f) % 1.0) - 1) - 1


def space(x, mix=0.25):
    """A soft room: a few spread echoes, darkened (a cheap reverb)."""
    out = x.copy()
    for d, g in ((0.031, 0.5), (0.047, 0.42), (0.071, 0.35), (0.113, 0.27), (0.167, 0.2), (0.241, 0.14)):
        k = int(d * SR)
        out[k:] += x[:-k] * g
    return x * (1 - mix) + lp(out, 3500) * mix


def make_smooth(bars=16, bpm=128, drop=2, hits=(), seed=9):
    """Smooth dark synthwave: half-time drums, a warm pad, a soft plucked arp, a sub bass and a melody.
    Calmer than make(): nothing busy in the highs, so it doesn't wear on you."""
    rng = np.random.default_rng(seed)
    beat = 60 / bpm
    bar = 4 * beat
    total = bars * bar + 3.0
    n = int(total * SR)
    drums, bass, pad_t, keys, lead, fx = (np.zeros(n) for _ in range(6))
    side = np.ones(n)
    chords = [(57, (57, 60, 64, 69)), (53, (53, 57, 60, 65)), (48, (52, 55, 60, 64)), (55, (55, 59, 62, 67))]
    # the melody: two bars, answered by two more (beats from the bar start, MIDI note, beats long)
    tune = [[(0, 76, 1.5), (1.5, 74, 0.5), (2, 72, 2)], [(0, 69, 3), (3, 72, 1)],
            [(0, 72, 1.5), (1.5, 74, 0.5), (2, 76, 1), (3, 79, 1)], [(0, 74, 4)]]
    k = kick()
    k = lp(k, 2500)
    for b in range(bars):
        t0 = b * bar
        root, notes = chords[b % 4]
        on = b >= drop
        ln = int(bar * SR)
        # pad: slow, warm, detuned; it opens up at the drop
        pad = sum(saw(midi(m), ln, d, rng) for m in notes for d in (-0.005, 0.0, 0.005))
        pad = lp(pad, 1100 if on else 600 + 120 * b) * env(ln, 0.35, 3.0, 0.85, 0.4, bar - 0.05) * 0.035
        place(pad_t, pad, t0)
        # keys: a soft pluck on the 8ths, going up and down the chord
        order = [0, 2, 1, 3, 2, 1, 3, 2]
        for e8 in range(8):
            m = notes[order[e8]] + 12
            ln2 = int(beat * 1.5 * SR)
            note = (tri(midi(m), ln2) * 0.7 + saw(midi(m), ln2) * 0.3) * env(ln2, 0.003, 0.22, 0.0)
            place(keys, lp(note, 2200 if on else 1300) * (0.06 if on else 0.045), t0 + e8 * beat / 2)
        if not on:
            continue
        # drums, half-time: kick on 1 and the "and" of 2, the clap on 3, quiet swung hats
        for kb in (0, 1.5):
            place(drums, k, t0 + kb * beat, 0.85)
            i0 = int((t0 + kb * beat) * SR)
            dk = np.minimum(1, 0.35 + np.arange(int(0.35 * SR)) / (0.35 * SR) * 0.65)
            side[i0:i0 + len(dk)] = np.minimum(side[i0:i0 + len(dk)], dk[:max(0, n - i0)])
        place(drums, lp(clap(rng), 6000), t0 + 2 * beat, 0.55)
        for e8 in range(8):
            swing = 0.06 * beat if e8 % 2 else 0.0
            place(drums, lp(hat(rng, open_=(e8 == 7)), 11000), t0 + e8 * beat / 2 + swing, 0.32 if e8 % 2 else 0.22)
        # sub bass: the root, held, a soft sine with a little grit
        ln3 = int(bar * SR)
        tt = np.arange(ln3) / SR
        sub = np.sin(2 * np.pi * midi(root - 24) * tt) + 0.25 * np.tanh(2 * np.sin(2 * np.pi * midi(root - 12) * tt))
        place(bass, sub * env(ln3, 0.02, 2.0, 0.8, 0.1, bar - 0.08) * 0.3, t0)
        # the melody, from the drop on, then every other phrase lifted an octave
        phrase = tune[(b - drop) % 4]
        up = 12 if ((b - drop) // 4) % 2 else 0
        for st, m, dur in phrase:
            ln4 = int(dur * beat * SR)
            tt4 = np.arange(ln4) / SR
            f = midi(m + up) * (1 + 0.004 * np.sin(2 * np.pi * 5.2 * tt4) * np.clip(tt4 * 3, 0, 1))   # a gentle vibrato
            ph = 2 * np.pi * np.cumsum(f) / SR
            tone = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph))
            tone = tone * env(ln4, 0.04, 0.6, 0.6, 0.12, dur * beat - 0.06) * 0.07
            place(lead, tone, t0 + st * beat)
    if drop > 0:
        place(fx, riser(rng, bar * 1.0) * 0.6, (drop - 1) * bar)
        place(fx, lp(impact(rng), 5000) * 0.7, drop * bar)
    for h in hits:
        place(fx, lp(impact(rng), 6000) * 0.85, h)
    mix = drums + (bass + space(pad_t, 0.35) + space(keys, 0.3)) * side + space(lead, 0.3) + fx
    mix = hp(mix, 30)
    mix /= max(1e-9, np.abs(mix).max())
    mix = np.tanh(mix * 1.3) / np.tanh(1.3)
    mix[:int(0.5 * SR)] *= np.linspace(0, 1, int(0.5 * SR))
    end = int(bars * bar * SR)
    mix[end:] *= np.exp(-np.arange(n - end) / SR * 1.8)
    mix /= max(1e-9, np.abs(mix).max()) / 0.85
    left = mix
    right = np.roll(mix, int(0.0009 * SR)) * 0.98
    return np.stack([left, right], axis=1)


def save(path, stereo):
    data = (np.clip(stereo, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--bars", type=int, default=16)
    ap.add_argument("--bpm", type=float, default=128)
    ap.add_argument("--drop", type=int, default=4)
    ap.add_argument("--hits", default="")
    ap.add_argument("--seed", type=int, default=5)
    ap.add_argument("--style", choices=("smooth", "phonk"), default="smooth")
    a = ap.parse_args()
    hits = [float(x) for x in a.hits.split(",") if x]
    save(a.out, (make_smooth if a.style == "smooth" else make)(a.bars, a.bpm, a.drop, hits, a.seed))
    print(a.out, f"{a.bars * 4 * 60 / a.bpm:.2f}s")


if __name__ == "__main__":
    main()
