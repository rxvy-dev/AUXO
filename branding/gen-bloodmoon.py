#!/usr/bin/env python3
"""AUXO 5.0 "Bloodmoon": the signature wallpaper, as pixel art. Drawn at 320×180 and scaled ×8
to 2560×1440 with hard pixel edges. Original artwork, made from code here.

  python3 branding/gen-bloodmoon.py [OUT.png]
  python3 branding/gen-bloodmoon.py --moods      also the mood wallpapers (auxo-tweak mood): the same
                                                 scene with the moon's colour turned (toxic, frost, …)
"""
import colorsys
import math
import os
import random
import sys

from PIL import Image

W, H, SCALE = 320, 180, 8
HERE = os.path.dirname(os.path.abspath(__file__))
WALL = os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers")
# mood → hue turn (0..1) from Bloodmoon's red, and a saturation factor
MOODS = {"toxic": (0.30, 1.0), "frost": (0.55, 0.85), "ember": (0.07, 1.0), "void": (0.76, 0.9), "sakura": (0.90, 0.75)}
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers/auxo-bloodmoon.png")

# a small, limited palette keeps it looking like real pixel art
SKY = [(6, 5, 8), (10, 7, 11), (16, 8, 13), (26, 9, 15), (40, 10, 17)]
MOON = [(255, 92, 72), (232, 46, 46), (196, 28, 38), (150, 18, 30)]
GLOW = (90, 12, 22)
RIDGES = [(34, 10, 18), (22, 8, 13), (13, 6, 9), (5, 4, 6)]
STAR = [(120, 100, 110), (200, 180, 185), (255, 235, 235)]


def bayer(x, y):
    m = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]
    return m[y % 4][x % 4] / 16


def main():
    rng = random.Random(5)
    im = Image.new("RGB", (W, H))
    px = im.load()
    mx, my, mr = 226, 58, 30
    for y in range(H):
        for x in range(W):
            # sky: dark at the top, a red haze near the horizon and round the moon (ordered dither)
            t = y / H
            d = math.hypot(x - mx, y - my)
            v = t * 3.2 + max(0, 1 - d / 120) * 1.6
            i = int(v + bayer(x, y) * 0.999)
            px[x, y] = SKY[min(len(SKY) - 1, i)]
    for _ in range(260):                                  # stars, fewer near the moon
        x, y = rng.randrange(W), rng.randrange(int(H * 0.62))
        if math.hypot(x - mx, y - my) < mr + 18:
            continue
        px[x, y] = STAR[0] if rng.random() < 0.7 else STAR[1] if rng.random() < 0.85 else STAR[2]
    for y in range(H):                                    # the moon, shaded with a dithered terminator
        for x in range(W):
            dx, dy = x - mx, y - my
            d = math.hypot(dx, dy)
            if d <= mr:
                shade = (dx * -0.55 + dy * -0.65) / mr          # lit from the upper left
                level = 1.4 - shade * 1.6 + bayer(x, y) * 0.9
                px[x, y] = MOON[max(0, min(len(MOON) - 1, int(level)))]
            elif d <= mr + 2 and bayer(x, y) > 0.4:
                px[x, y] = GLOW
    for cx, cy, r in ((216, 52, 4), (234, 66, 3), (222, 72, 2), (240, 48, 2)):   # craters
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) <= r and px[x, y] in MOON[:2]:
                    px[x, y] = MOON[2]
    # mountain ridges; the nearest one is the Auxo peak
    for layer, (col, base, amp, seed) in enumerate(zip(RIDGES, (112, 126, 140, 152), (26, 22, 18, 10), (3, 8, 13, 21))):
        r = random.Random(seed)
        heights, hgt = [], base
        for x in range(W):
            hgt += r.choice((-1, 0, 0, 1)) * (1 if layer else 2)
            hgt = max(base - amp, min(base + amp // 2, hgt))
            heights.append(hgt)
        if layer == 2:                                    # the peak
            for x in range(W):
                peak = 92 + abs(x - 96) * 0.9
                heights[x] = min(heights[x], int(peak))
        for x in range(W):
            for y in range(heights[x], H):
                px[x, y] = col
        if layer == 2:                                    # a rim of moonlight on the peak's right side
            for x in range(97, 150):
                y = heights[x]
                if 0 < y < H:
                    px[x, y] = (120, 22, 30)
    # the trail up the peak (as in the logo), a few lit pixels
    for x, y in ((80, 132), (82, 130), (84, 128), (86, 129), (88, 131), (90, 129), (92, 127), (94, 125)):
        px[x, y] = (200, 40, 48)
    save(im, OUT)
    if "--moods" in sys.argv:
        for name, (turn, sat) in MOODS.items():
            save(turned(im, turn, sat), os.path.join(WALL, f"auxo-mood-{name}.png"))


def turned(im, turn, sat):
    """The scene with every colour's hue turned (greys stay grey), so it stays the same pixel art."""
    out = im.copy()
    px = out.load()
    cache = {}
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c not in cache:
                h, l, s = colorsys.rgb_to_hls(*(v / 255 for v in c))
                cache[c] = tuple(int(round(v * 255)) for v in colorsys.hls_to_rgb((h + turn) % 1, l, min(1, s * sat)))
            px[x, y] = cache[c]
    return out


def save(im, path):
    big = im.resize((W * SCALE, H * SCALE), Image.NEAREST)
    big.save(path, optimize=True)
    print(path, os.path.getsize(path) // 1024, "KB")


if __name__ == "__main__":
    main()
