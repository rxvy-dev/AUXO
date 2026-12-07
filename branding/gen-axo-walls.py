#!/usr/bin/env python3
"""Pixel-art wallpapers with Axo (Auxo 5.8), and the red background for auxolinux.com.

Drawn at 480×270 with a small fixed palette per scene and ordered (Bayer) dithering for every
gradient, then scaled up by whole pixels. No blurs, no glows, no outside images.

  python3 branding/gen-axo-walls.py [OUTDIR]
  python3 branding/gen-axo-walls.py --website DIR     the website background (PNG, 1920 and 3840)

  auxo-axo-stargazing   Axo and his cat on a hill under a big moon
  auxo-axo-campfire     a campfire in a pine forest at night
  auxo-axo-rooftop      a rainy city rooftop, Axo under an umbrella
  auxo-axo-desk         his room at night, the PC glowing
  auxo-axo-summit       (also the website background) a red sky over the Auxo peak, Axo on the summit
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "../packages/auxo-tools/files/lib"))
import auxo_axo_art as A  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers")
BW, BH = 480, 270
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16


def hexc(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.uint8)


class Canvas:
    def __init__(self, seed):
        self.a = np.zeros((BH, BW, 3), np.uint8)
        self.rng = random.Random(seed)

    def band_sky(self, colours, y0=0, y1=BH, curve=1.0):
        """A vertical gradient through a few flat colours, dithered between neighbours (no smooth blends)."""
        cols = [hexc(c) for c in colours]
        n = len(cols) - 1
        for y in range(y0, y1):
            t = ((y - y0) / max(1, y1 - y0 - 1)) ** curve * n
            i = min(n - 1, int(t))
            f = t - i
            row = np.where((BAYER[y % 4, np.arange(BW) % 4] < f)[:, None], cols[i + 1], cols[i])
            self.a[y] = row

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, int(x)), max(0, int(y))
        x1, y1 = min(BW, int(x + w)), min(BH, int(y + h))
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = hexc(c)

    def px(self, x, y, c):
        if 0 <= x < BW and 0 <= y < BH:
            self.a[int(y), int(x)] = hexc(c) if isinstance(c, str) else c

    def disc(self, cx, cy, r, c, shade=None, light=(-0.5, -0.6)):
        """A filled circle; `shade` dithers the far side darker (a lit moon)."""
        for y in range(int(cy - r), int(cy + r) + 1):
            for x in range(int(cx - r), int(cx + r) + 1):
                dx, dy = x - cx, y - cy
                if dx * dx + dy * dy <= r * r:
                    col = c
                    if shade:
                        k = (dx * light[0] + dy * light[1]) / r          # -1 lit … 1 dark
                        if k < -0.25 - 0.3 * BAYER[y % 4, x % 4]:
                            col = shade[0]
                        elif k > 0.35 + 0.3 * BAYER[y % 4, x % 4]:
                            col = shade[1]
                    self.px(x, y, col)

    def ridge(self, base, amp, c, seed, rough=0.5, peak=None):
        """A mountain line filled to the bottom: a few octaves of smooth noise (and an optional peak)."""
        r = random.Random(seed)
        oct_ = [(r.uniform(0, 6.3), f) for f in (1.0, 2.3, 5.1, 11.0)]
        for x in range(BW):
            t = x / BW
            v = sum(math.sin(t * 6.283 * f + ph) / (f ** rough) for ph, f in oct_)
            h = base - amp * (0.5 + v * 0.25)
            if peak:
                px_, ph_, pw_ = peak
                h -= ph_ * max(0, 1 - abs(x - px_) / pw_) ** 1.2
            self.rect(x, h, 1, BH - h, c)

    def stars(self, n, y1, cols=("#ffffff", "#c8c4d8", "#8a86a0")):
        for _ in range(n):
            x, y = self.rng.randrange(BW), self.rng.randrange(int(y1))
            self.px(x, y, self.rng.choice(cols))
            if self.rng.random() < 0.06:                       # a few bright ones get a cross
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    self.px(x + dx, y + dy, cols[-1])

    def axo(self, x, y, mood="idle", frame=0, accent="#e11d2e", accent2="#ff5a3c", outfit="none", scale=1):
        pal = A.colours(accent, accent2)
        fr = A.strips()[mood][frame % len(A.strips()[mood])]
        ox, oy = getattr(fr, "origin", (A.OX, A.OY))
        wear = {(ox + px_, oy + py_): c for px_, py_, c in A.outfit_pixels(outfit, pal)}
        for j, row in enumerate(fr):
            for i, ch in enumerate(row):
                c = wear.get((i, j)) or pal.get(ch)
                if c:
                    for sy in range(scale):
                        for sx in range(scale):
                            self.px(x + i * scale + sx, y + j * scale + sy, np.array(c[:3], np.uint8))

    def pet(self, x, y, kind="cat", frame=0, accent="#e11d2e", accent2="#ff5a3c"):
        pal = A.colours(accent, accent2)
        frames = A.PETS[kind][1]
        for j, row in enumerate(frames[frame % len(frames)]):
            for i, ch in enumerate(row):
                c = pal.get(ch)
                if c:
                    self.px(x + i, y + j, np.array(c[:3], np.uint8))

    def save(self, name, scales=(8,)):
        img = Image.fromarray(self.a, "RGB")
        out = []
        for s in scales:
            big = img.resize((BW * s, BH * s), Image.NEAREST)
            suffix = "" if s == scales[0] else f"-{BW * s}"
            path = os.path.join(OUT, f"{name}{suffix}.png")
            big.save(path, optimize=True)
            out.append(path)
        return out


def stargazing():
    c = Canvas(1)
    c.band_sky(["#05060f", "#0b1030", "#1a1a4a", "#3a2556", "#6a2f5a"], 0, 200, 1.1)
    c.stars(260, 170)
    c.disc(360, 70, 34, "#f2e6d8", shade=("#fffaf0", "#c9b8a8"))
    for (dx, dy, r) in ((-10, -8, 5), (8, 6, 4), (-4, 12, 3), (14, -12, 2)):          # craters
        c.disc(360 + dx, 70 + dy, r, "#d8c8b6")
    c.ridge(205, 40, "#1a1530", 3, peak=(110, 30, 90))
    c.ridge(228, 30, "#120f20", 7)
    for x in range(BW):                                                              # the hill they sit on
        h = 236 - 26 * math.exp(-((x - 300) / 70) ** 2)
        c.rect(x, h, 1, BH - h, "#0a0812")
    c.axo(278, 164, "watch", scale=2)
    c.pet(258, 200, "cat")
    return c.save("auxo-axo-stargazing")


def campfire():
    c = Canvas(2)
    c.band_sky(["#03040a", "#081020", "#0e1a2c", "#1c2238"], 0, 190, 1.2)
    c.stars(180, 140)
    r = random.Random(5)
    for layer, (col, base, n, tall) in enumerate((("#0d1622", 190, 34, 46), ("#08101a", 215, 26, 60))):
        for _ in range(n):                                                           # pine trees
            x, h = r.randrange(-10, BW + 10), tall * r.uniform(0.7, 1.3)
            for k in range(int(h)):
                w = (k / h) * (h * 0.32)
                c.rect(x - w, base - h + k, w * 2 + 1, 1, col)
    c.rect(0, 215, BW, BH - 215, "#0b0a10")
    fx, fy = 250, 236
    for k in range(90, 0, -6):                                                       # firelight on the ground, dithered rings
        for y in range(fy - k // 3, fy + k // 3):
            for x in range(fx - k, fx + k):
                d = ((x - fx) / k) ** 2 + ((y - fy) / (k / 3)) ** 2
                if d < 1 and BAYER[y % 4, x % 4] > 0.25 + k / 120:
                    c.px(x, y, "#2a1810" if k > 50 else "#4a2412" if k > 25 else "#7a3414")
    for i, (lx, ly) in enumerate(((fx - 10, fy + 2), (fx - 2, fy + 3))):                   # logs
        c.rect(lx, ly, 14, 3, "#4a2e1c")
    for (col, w, h) in (("#c0281c", 12, 16), ("#f0641e", 8, 12), ("#ffd25a", 4, 7)):       # flames
        for k in range(h):
            ww = w * (1 - k / h) ** 0.7
            c.rect(fx - ww / 2 + 1, fy - k, ww, 1, col)
    c.axo(fx + 16, fy - 44, "sleepy", scale=2)
    for k in range(26):                                                               # a tent, lit on the fire side
        w = 40 - k * 1.5
        c.rect(fx - 92 + k * 0.75, fy + 4 - k, w, 1, "#2a4a3a")
        c.rect(fx - 92 + k * 0.75 + w * 0.55, fy + 4 - k, w * 0.45, 1, "#3c6a4e")
    c.rect(fx - 74, fy - 8, 4, 12, "#0b0a10")
    c.pet(fx - 26, fy - 8, "cat")
    return c.save("auxo-axo-campfire")


def rooftop():
    c = Canvas(3)
    c.band_sky(["#07060c", "#120d20", "#22122e", "#3a1430"], 0, 200, 1.0)
    r = random.Random(9)
    x = -5
    while x < BW:                                                                      # the skyline
        w, h = r.randrange(18, 46), r.randrange(50, 150)
        col = r.choice(("#120e1c", "#16101f", "#0f0b18"))
        c.rect(x, 210 - h, w, h + 60, col)
        for wy in range(210 - h + 6, 205, 7):
            for wx in range(x + 3, x + w - 3, 6):
                if r.random() < 0.32:
                    c.rect(wx, wy, 3, 3, r.choice(("#ffcf6a", "#ff7a5c", "#7ad6ff", "#e11d2e")))
        x += w + r.randrange(2, 8)
    c.rect(0, 222, BW, BH - 222, "#1a1622")                                          # the roof
    c.rect(0, 222, BW, 2, "#2a2434")
    c.rect(60, 196, 26, 26, "#221c2c")                                                # a water tank
    for k in range(4):
        c.rect(62 + k * 6, 222, 2, 8, "#221c2c")
    for _ in range(900):                                                               # rain
        rx, ry = r.randrange(BW), r.randrange(BH)
        for k in range(4):
            c.px(rx - k // 2, ry + k, "#5a5a7a" if k < 3 else "#8a8aa8")
    ax, ay = 290, 174
    for k in range(14):                                                                # an umbrella in your accent
        w = int(34 * math.sqrt(max(0.0, 1 - ((13 - k) / 13) ** 2)))
        c.rect(ax + 22 - w, ay - 20 + k, w * 2, 1, "#e11d2e" if (k + 1) % 4 else "#a0101c")
    c.rect(ax + 22, ay - 6, 2, 30, "#3a3446")
    c.axo(ax, ay, "idle", scale=2)
    for k in range(30):                                                                # puddle shine
        c.px(ax - 10 + k * 2, 236 + (k % 3), "#3a3450")
    return c.save("auxo-axo-rooftop")


def desk():
    c = Canvas(4)
    c.band_sky(["#141018", "#1b1620", "#201a26"], 0, 200)
    for y in range(0, 200, 9):
        c.rect(0, y, BW, 1, "#1e1824")
    c.rect(40, 30, 140, 96, "#2e2836")                                                # window
    sub = Canvas(41)
    sub.band_sky(["#060a1c", "#0c1636", "#1c2050"], 0, 92)
    c.a[32:124, 42:178] = sub.a[0:92, 0:136]
    for _ in range(40):
        c.px(c.rng.randrange(44, 176), c.rng.randrange(34, 110), "#e8e6f0")
    c.disc(150, 58, 12, "#e11d2e", shade=("#ff5a3c", "#8a1018"))
    c.rect(109, 30, 3, 96, "#2e2836")
    c.rect(40, 76, 140, 3, "#2e2836")
    c.rect(34, 126, 152, 5, "#3a3242")
    c.rect(0, 200, BW, 70, "#2a1e16")                                                 # floor
    for x in range(0, BW, 24):
        c.rect(x, 200, 1, 70, "#22180f")
    c.rect(250, 150, 170, 6, "#5a4030")                                               # the desk
    c.rect(256, 156, 6, 46, "#4a3426")
    c.rect(408, 156, 6, 46, "#4a3426")
    c.rect(300, 104, 66, 42, "#222028")                                               # the PC, glowing
    c.rect(304, 108, 58, 34, "#2a0c12")
    for k, w in enumerate((30, 44, 20, 38, 26)):
        c.rect(308, 112 + k * 6, w, 2, "#e11d2e" if k % 2 == 0 else "#ff8a6a")
    c.rect(328, 146, 10, 4, "#222028")
    for k in range(60, 0, -8):                                                        # screen light on the desk
        for x in range(333 - k, 333 + k):
            if BAYER[150 % 4, x % 4] > k / 70:
                c.px(x, 150, "#7a3428")
    c.rect(110, 196, 110, 14, "#5a1a22")                                              # a rug
    c.rect(114, 199, 102, 8, "#7a2230")
    c.axo(140, 150, "think", scale=2)
    c.pet(196, 188, "cat")
    for i, col in enumerate(("#c0392b", "#2e86de", "#27ae60", "#e11d2e", "#f1c40f")):     # shelf
        c.rect(430 + i * 6, 70 + (i % 2) * 3, 5, 14 - (i % 2) * 3, col)
    c.rect(426, 84, 40, 3, "#5a4030")
    return c.save("auxo-axo-desk")


def summit(name="auxo-axo-summit", with_axo=True):
    """Red: a deep red sky banded down to a burnt-orange horizon, a big pale moon, the Auxo peak in
    three layers, and Axo small on the summit. Also the website background."""
    c = Canvas(5)
    c.band_sky(["#0a0204", "#1c0508", "#3a0a10", "#6a1218", "#9a2a1c", "#c4502a"], 0, 210, 1.25)
    c.stars(160, 110, cols=("#ffd8cc", "#d89a8e", "#8a4a48"))
    c.disc(338, 86, 44, "#f4d6c4", shade=("#fff0e4", "#d8a894"))
    for (dx, dy, r) in ((-14, -10, 6), (12, 8, 5), (-6, 16, 4), (18, -16, 3), (2, -2, 2)):
        c.disc(338 + dx, 86 + dy, r, "#e2b8a4")
    c.ridge(206, 36, "#3a0c12", 11)
    c.ridge(226, 30, "#250810", 21)
    pk, top = 176, 132                                                                # the Auxo peak
    rr = random.Random(77)
    jag = [0.0]
    for _ in range(BW):
        jag.append(max(-3.0, min(3.0, jag[-1] + rr.uniform(-0.9, 0.9))))
    for x in range(BW):
        d = abs(x - pk)
        h = top + d * (118 / 118) + jag[x] * min(1, d / 30)
        if h >= 250:
            continue
        for y in range(int(h), 250):
            # the moon is to the right: the right face is lit, dithered darker going down
            if x >= pk:
                k = (y - h) / 40
                col = "#5a1820" if k < 0.3 + BAYER[y % 4, x % 4] * 0.6 else "#3a0e14" if k < 1.2 + BAYER[y % 4, x % 4] else "#1e060c"
            else:
                col = "#12040a" if (y - h) > 2 else "#2a0a10"
            c.px(x, y, col)
    for k in range(3):                                                                # snow on the summit
        c.rect(pk - 6 + k * 2, top + k * 3, 12 - k * 4, 3, "#f4d6c4" if k < 2 else "#c89a8c")
    c.rect(0, 250, BW, 20, "#0c0306")
    if with_axo:
        c.axo(pk - 11, top - 22, "watch")
    return c.save(name)


def website(outdir):
    """auxolinux.com's background: the red summit, with and without Axo."""
    global OUT
    keep, OUT = OUT, outdir
    os.makedirs(outdir, exist_ok=True)
    made = []
    for axo, name in ((True, "auxo-site-red"), (False, "auxo-site-red-plain")):
        c_paths = summit(name, with_axo=axo)  # 3840×2160; a 1920 copy below
        big = Image.open(c_paths[0])
        small = c_paths[0][:-4] + "-1920.png"
        big.resize((1920, 1080), Image.NEAREST).save(small, optimize=True)
        c_paths = c_paths + [small]
        made += c_paths                     # PNG: smaller than WebP for flat pixel art, and lossless
    OUT = keep
    return made


if __name__ == "__main__":
    if "--website" in sys.argv:
        OUT = sys.argv[sys.argv.index("--website") + 1]
        for p in website(OUT):
            print(p)
        sys.exit(0)
    os.makedirs(OUT, exist_ok=True)
    for f in (stargazing, campfire, rooftop, desk, summit):
        for p in f():
            print(p)
