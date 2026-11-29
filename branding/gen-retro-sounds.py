#!/usr/bin/env python3
"""The retro layout's sounds, synthesised from scratch (no samples, nobody else's tunes).

  python3 branding/gen-retro-sounds.py    → packages/auxo-tools/files/share/sounds/auxo-retro/

startup   a warm rising chord with a sparkle on top (played when the retro desktop starts)
click     a short soft tick (the Start button, menus)
ding      a two-note bell (notifications)
error     a low double knock (something went wrong)
shutdown  the startup chord falling back down

Also a freedesktop sound theme (index.theme + the standard names: desktop-login, bell,
message-new-instant, dialog-error, desktop-logout), so apps that play theme sounds use these.
"""
import array
import math
import os
import random
import wave

RATE = 22050
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../packages/auxo-tools/files/share/sounds/auxo-retro")


def note(n):
    """MIDI note number → Hz."""
    return 440.0 * 2 ** ((n - 69) / 12)


def tone(buf, start, dur, freq, vol, attack=0.02, decay=None, kind="soft"):
    """Add one note into buf (a list of floats) at `start` seconds."""
    i0, n = int(start * RATE), int(dur * RATE)
    decay = decay or dur
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / attack) * math.exp(-3.2 * t / decay)
        ph = 2 * math.pi * freq * t
        if kind == "soft":          # sine with a little warmth (2nd and 3rd harmonics)
            s = math.sin(ph) + 0.22 * math.sin(2 * ph) + 0.08 * math.sin(3 * ph)
        elif kind == "bell":        # bell-ish: inharmonic partials
            s = math.sin(ph) + 0.5 * math.sin(2.76 * ph) * math.exp(-6 * t) + 0.25 * math.sin(5.4 * ph) * math.exp(-9 * t)
        else:                       # "square", softened
            s = math.tanh(3 * math.sin(ph)) * 0.6
        j = i0 + i
        if j < len(buf):
            buf[j] += vol * env * s


def echo(buf, delay=0.19, feedback=0.32, times=4):
    d = int(delay * RATE)
    out = buf[:]
    for k in range(1, times + 1):
        g = feedback ** k
        for i in range(len(buf) - d * k):
            out[i + d * k] += buf[i] * g
    return out


def write(name, buf, also=()):
    peak = max(1e-9, max(abs(x) for x in buf))
    data = array.array("h", (int(max(-1, min(1, x / peak * 0.85)) * 32767) for x in buf))
    with wave.open(os.path.join(OUT, "stereo", f"{name}.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(data.tobytes())
    for n in also:                  # the freedesktop names point at ours
        link = os.path.join(OUT, "stereo", f"{n}.wav")
        if os.path.lexists(link):
            os.remove(link)
        os.symlink(f"{name}.wav", link)


def startup():
    b = [0.0] * int(4.2 * RATE)
    # Eb major 9 rising (Eb3 Bb3 G4 D5 F5), each note entering after the last
    for k, n in enumerate((51, 58, 67, 74, 77)):
        tone(b, 0.18 * k, 3.6 - 0.18 * k, note(n), 0.55 if k < 2 else 0.4, attack=0.12, decay=2.8)
    # a sparkle on top
    random.seed(5)
    for k, n in enumerate((86, 89, 93, 98)):
        tone(b, 0.95 + 0.11 * k, 1.4, note(n), 0.12, attack=0.005, decay=0.7, kind="bell")
    return echo(b, 0.23, 0.28)


def shutdown():
    b = [0.0] * int(3.2 * RATE)
    for k, n in enumerate((77, 74, 67, 58, 51)):
        tone(b, 0.16 * k, 2.6 - 0.16 * k, note(n), 0.4 if k < 3 else 0.55, attack=0.08, decay=1.9)
    return echo(b, 0.21, 0.25)


def click():
    b = [0.0] * int(0.06 * RATE)
    tone(b, 0, 0.05, 1900, 0.5, attack=0.0008, decay=0.012, kind="square")
    tone(b, 0, 0.05, 900, 0.4, attack=0.0008, decay=0.02)
    return b


def ding():
    b = [0.0] * int(1.3 * RATE)
    tone(b, 0.0, 1.2, note(84), 0.5, attack=0.003, decay=0.9, kind="bell")
    tone(b, 0.12, 1.1, note(91), 0.45, attack=0.003, decay=0.8, kind="bell")
    return b


def error():
    b = [0.0] * int(0.7 * RATE)
    tone(b, 0.0, 0.25, note(45), 0.7, attack=0.004, decay=0.16, kind="square")
    tone(b, 0.16, 0.4, note(44), 0.7, attack=0.004, decay=0.22, kind="square")
    return b


def main():
    os.makedirs(os.path.join(OUT, "stereo"), exist_ok=True)
    write("startup", startup(), also=("desktop-login",))
    write("shutdown", shutdown(), also=("desktop-logout",))
    write("click", click(), also=("button-pressed",))
    write("ding", ding(), also=("message-new-instant", "bell", "complete"))
    write("error", error(), also=("dialog-error",))
    with open(os.path.join(OUT, "index.theme"), "w") as f:
        f.write("[Sound Theme]\nName=Auxo Retro\nComment=Auxo's retro layout sounds (made for Auxo)\n"
                "Directories=stereo\n\n[stereo]\nOutputProfile=stereo\n")
    print("sounds in", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
