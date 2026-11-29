#!/usr/bin/env python3
"""AUXO 5.0 "Bloodmoon": the signature wallpaper, as pixel art. Drawn at 320×180 and scaled ×8
to 2560×1440 with hard pixel edges. Original artwork, made from code here.

  python3 branding/gen-bloodmoon.py [OUT.png]
  python3 branding/gen-bloodmoon.py --moods      also the mood wallpapers (auxo-tweak mood): the same
                                                 scene with the moon's colour turned (toxic, frost, …)
  python3 branding/gen-bloodmoon.py --occasions  the celebration scenes (birthday, New Year, Halloween,
                                                 Christmas, Valentine's): auxo-occasion puts them up on the day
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
sys.path.insert(0, os.path.join(HERE, "../packages/auxo-tools/files/lib"))
from auxo_accents import ACCENTS, SCENES, hex_to_rgb  # noqa: E402


def mood_params(accent):
    """(hue turn from Bloodmoon's red, saturation factor, seed) so the moon is the accent's colour."""
    h, _l, s = colorsys.rgb_to_hls(*(c / 255 for c in hex_to_rgb(ACCENTS[accent][0])))
    sat = 0.0 if s < 0.15 else min(1.0, 0.55 + s * 0.45)
    return h % 1, sat, list(SCENES).index(accent)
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
    im = render(0)
    save(im, OUT)
    if "--moods" in sys.argv:
        for accent, (name, _title, _d) in SCENES.items():
            if name == "bloodmoon":
                continue
            turn, sat, seed = mood_params(accent)
            save(turned(render(seed, name), turn, sat), os.path.join(WALL, f"auxo-mood-{name}.png"))
    if "--occasions" in sys.argv:
        for key in OCCASIONS:
            save(render_occasion(key), os.path.join(WALL, f"auxo-occasion-{key}.png"))


def render(seed=0, mood="bloodmoon"):
    """The scene. seed 0 is Bloodmoon; other seeds move the stars and reshape the far ridges
    (the moon, the Auxo peak and its trail stay where they are), and each mood adds its own
    signature (see FEATURES). Everything is drawn in Bloodmoon's reds; turned() recolours it."""
    rng = random.Random(5 + seed * 101)
    im = Image.new("RGB", (W, H))
    px = im.load()
    mx, my, mr = 226, 58, (38 if mood in ("dusk", "harvest") else 30)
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
    tops = []
    # mountain ridges; the nearest one is the Auxo peak
    for layer, (col, base, amp, rseed) in enumerate(zip(RIDGES, (112, 126, 140, 152), (26, 22, 18, 10), (3, 8, 13, 21))):
        r = random.Random(rseed + (seed * 37 if layer != 2 else 0))
        heights, hgt = [], base
        for x in range(W):
            hgt += r.choice((-1, 0, 0, 1)) * (1 if layer else 2)
            hgt = max(base - amp, min(base + amp // 2, hgt))
            heights.append(hgt)
        if layer == 2:                                    # the peak
            for x in range(W):
                peak = 92 + abs(x - 96) * 0.9
                heights[x] = min(heights[x], int(peak))
        tops.append(heights)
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
    if mood in FEATURES:
        FEATURES[mood](px, random.Random(seed * 7 + 1), tops, (mx, my, mr))
    return im


# ── each mood's signature (drawn on the 320×180 grid) ──────────────────────────────────────
def _dot(px, x, y, c):
    if 0 <= x < W and 0 <= y < H:
        px[x, y] = c


def f_void(px, rng, tops, moon):          # a ringed planet instead of a moon
    mx, my, mr = moon
    for t in range(0, 720):
        a = t / 720 * 2 * math.pi
        for k in (0, 1):
            x, y = mx + math.cos(a) * (mr + 16 + k * 3), my + math.sin(a) * (6 + k)
            front = math.sin(a) > 0
            if front or math.hypot(x - mx, y - my) > mr:
                _dot(px, round(x), round(y), MOON[0] if k == 0 else MOON[2])


def f_abyss(px, rng, tops, moon):         # bubbles rising from the deep
    for _ in range(34):                   # mostly low down, small and dim, a few bigger ones
        x, y = rng.randrange(W), int(H - rng.random() ** 0.7 * (H - 30))
        r = 1 if rng.random() < 0.7 else 2
        for t in range(16):
            a = t / 16 * 2 * math.pi
            _dot(px, round(x + math.cos(a) * r), round(y + math.sin(a) * r), MOON[3] if r == 1 else MOON[2])
        _dot(px, x - r // 2, y - r // 2, MOON[1])


def f_verdant(px, rng, tops, moon):       # pine trees along the near ridges
    for layer, col in ((1, RIDGES[2]), (3, RIDGES[3])):
        x = rng.randrange(0, 6)
        while x < W:
            top, h = tops[layer][x], rng.randrange(5, 12 if layer == 3 else 8)
            for i in range(h):
                half = i // 3
                for dx in range(-half, half + 1):
                    _dot(px, x + dx, top - h + i, col)
            x += rng.randrange(4, 11)


def f_dusk(px, rng, tops, moon):          # a glowing band low on the horizon
    for y in range(70, 120):
        for x in range(W):
            if px[x, y] in SKY and (y - 70) / 50 > bayer(x, y) * 1.4:
                px[x, y] = SKY[-1] if (y - 70) / 50 < 0.6 + bayer(x, y) * 0.3 else GLOW


def f_rosefall(px, rng, tops, moon):      # petals falling across the sky
    for _ in range(90):
        x, y = rng.randrange(W), rng.randrange(H - 20)
        c = rng.choice(MOON)
        _dot(px, x, y, c)
        _dot(px, x + 1, y + 1, c)
        if rng.random() < 0.4:
            _dot(px, x + 1, y, MOON[0])


def f_tide(px, rng, tops, moon):          # the sea, and the moon's path on it
    mx, _my, mr = moon
    sea = 148
    for y in range(sea, H):
        for x in range(W):
            px[x, y] = SKY[1] if (y + (x // 9)) % 5 else SKY[2]
        width = int(mr * (0.6 + (y - sea) / (H - sea)))
        for x in range(mx - width, mx + width):
            if (x * 7 + y * 13) % 11 < 4 - abs(x - mx) * 4 // max(1, width):
                _dot(px, x, y, MOON[1] if (y - sea) % 3 else MOON[0])


def f_eclipse(px, rng, tops, moon):       # a black disc with a burning ring
    mx, my, mr = moon
    for y in range(my - mr - 8, my + mr + 9):
        for x in range(mx - mr - 8, mx + mr + 9):
            d = math.hypot(x - mx, y - my)
            if d <= mr - 1:
                _dot(px, x, y, (6, 5, 8))
            elif d <= mr + 1:
                _dot(px, x, y, MOON[0])
            elif d <= mr + 7 and bayer(x, y) * 7 > d - mr:
                _dot(px, x, y, MOON[2] if d < mr + 4 else GLOW)


def f_toxic(px, rng, tops, moon):         # poison clouds drifting over the ridges
    for _ in range(9):
        cx, cy, rx, ry = rng.randrange(W), rng.randrange(95, 140), rng.randrange(20, 50), rng.randrange(4, 8)
        for y in range(cy - ry, cy + ry + 1):
            for x in range(cx - rx, cx + rx + 1):
                e = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
                if e < 1 and bayer(x, y) > e * 0.9 + 0.15:
                    _dot(px, x, y, GLOW if e > 0.4 else MOON[3])


def f_ember(px, rng, tops, moon):         # sparks rising from below
    for _ in range(120):
        x, y = rng.randrange(W), int(H - rng.random() ** 0.6 * H * 0.8)
        c = rng.choice((MOON[0], MOON[1], (255, 160, 90)))
        _dot(px, x, y, c)
        if rng.random() < 0.5:
            _dot(px, x - 1, y + 1, MOON[3])


def f_sakura(px, rng, tops, moon):        # a cherry tree in bloom, left foreground
    trunk = RIDGES[3]
    for y in range(95, H):
        w = 3 + (y - 95) // 18
        for x in range(40 - w // 2, 40 + w // 2 + 1):
            _dot(px, x + (y - 95) // 25, y, trunk)
    for (x0, y0, x1, y1) in ((40, 110, 12, 80), (40, 105, 72, 74), (41, 100, 38, 66), (30, 95, 6, 100), (55, 90, 92, 92)):
        for t in range(60):
            _dot(px, round(x0 + (x1 - x0) * t / 60), round(y0 + (y1 - y0) * t / 60), trunk)
    for _ in range(46):                                    # blossom clusters
        cx, cy, r = rng.randrange(0, 100), rng.randrange(58, 108), rng.randrange(4, 9)
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) <= r and bayer(x, y) < 0.75:
                    _dot(px, x, y, MOON[0] if bayer(x, y) < 0.25 else MOON[1] if bayer(x, y) < 0.5 else MOON[2])
    for _ in range(40):
        _dot(px, rng.randrange(W), rng.randrange(60, H), MOON[0])


def f_harvest(px, rng, tops, moon):       # a field of wheat in the foreground
    field = 158
    for y in range(field, H):             # the field: dark, a dithered warm haze at its top
        for x in range(W):
            px[x, y] = RIDGES[2] if bayer(x, y) * 10 > (y - field) else RIDGES[3]
    for x in range(0, W, 2):              # stalks with heavy heads, leaning in the wind
        h = rng.randrange(5, 11)
        base = H - rng.randrange(0, 12)
        for i in range(h):
            _dot(px, x + (1 if i > h * 0.6 else 0), base - (field - 150) - i, RIDGES[1])
        _dot(px, x + 1, base - (field - 150) - h, MOON[3])
        _dot(px, x + 1, base - (field - 150) - h - 1, MOON[2] if rng.random() < 0.5 else MOON[3])


def f_frost(px, rng, tops, moon):         # snow on the peaks, and falling
    snow = (230, 230, 236)
    # caps only on the high parts: the Auxo peak above the tree line, and the far range's summits
    for layer, line in ((2, 116), (0, 100)):
        for x in range(W):
            top = tops[layer][x]
            if top >= line or px[x, min(H - 1, top + 1)] != RIDGES[layer]:
                continue
            depth = (line - top) // (2 if layer == 2 else 3) + 1
            for d in range(depth):
                if bayer(x, top + d) < 1.0 - d / depth:
                    _dot(px, x, top + d, snow if d < depth / 2 else (150, 150, 162))
    for _ in range(90):
        _dot(px, rng.randrange(W), rng.randrange(H), (150, 150, 162) if rng.random() < 0.8 else snow)


FEATURES = {"void": f_void, "abyss": f_abyss, "verdant": f_verdant, "dusk": f_dusk, "rosefall": f_rosefall,
            "tide": f_tide, "eclipse": f_eclipse, "toxic": f_toxic, "ember": f_ember, "sakura": f_sakura,
            "harvest": f_harvest, "frost": f_frost}


# ── occasions: the scene dressed up for a day (drawn after the colour turn, in their own colours) ─
PARTY = [(255, 209, 72), (74, 222, 128), (56, 189, 248), (244, 114, 182), (167, 139, 250), (255, 255, 255)]


def _burst(px, cx, cy, r, col, rng):
    """A firework: rays of dots, brighter in the middle, a few sparks falling."""
    for k in range(18):
        a = k / 18 * 2 * math.pi
        for t in range(2, r + 1, 2):
            fade = col if t < r * 0.7 else tuple(v * 2 // 3 for v in col)
            _dot(px, round(cx + math.cos(a) * t), round(cy + math.sin(a) * t * 0.9), fade)
    _dot(px, cx, cy, (255, 255, 255))
    for _ in range(6):
        _dot(px, cx + rng.randint(-r, r), cy + r + rng.randint(1, 8), tuple(v // 2 for v in col))


def _heart(px, cx, cy, size, col, dark):
    for y in range(-size, size + 1):
        for x in range(-size - 1, size + 2):
            fx, fy = x / size, -y / size
            if (fx * fx + fy * fy - 0.55) ** 3 - fx * fx * fy ** 3 * 0.9 <= 0:
                _dot(px, cx + x, cy + y, col if (x + y) % 3 else dark)


def _balloon(px, cx, cy, col, rng):
    for y in range(-5, 6):
        for x in range(-4, 5):
            if (x / 4) ** 2 + (y / 5) ** 2 <= 1:
                _dot(px, cx + x, cy + y, col if (x > -2 or y > -2) else (255, 255, 255))
    _dot(px, cx, cy + 6, col)
    x = cx
    for y in range(cy + 7, cy + 22):              # the string, wobbling
        x += rng.choice((-1, 0, 0, 1)) if y % 2 else 0
        _dot(px, x, y, (180, 170, 175))


def _bat(px, cx, cy, c):
    for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (2, -1), (-2, -1), (3, -1), (-3, -1), (3, 0), (-3, 0),
                   (4, -2), (-4, -2), (1, -1), (-1, -1)):
        _dot(px, cx + dx, cy + dy, c)


def o_birthday(px, rng, tops, moon):
    for cx, cy, r, c in ((60, 40, 16, PARTY[0]), (130, 26, 12, PARTY[3]), (290, 110, 12, PARTY[2]), (170, 70, 10, PARTY[1])):
        _burst(px, cx, cy, r, c, rng)
    for i, x in enumerate((30, 44, 56, 268, 282)):  # balloons over the ridges
        _balloon(px, x, 88 + (i % 3) * 6, PARTY[i % len(PARTY)], rng)
    for _ in range(160):                          # confetti
        _dot(px, rng.randrange(W), rng.randrange(H), rng.choice(PARTY))


def o_newyear(px, rng, tops, moon):
    for cx, cy, r, c in ((50, 36, 18, (255, 209, 72)), (110, 22, 12, (255, 255, 255)), (160, 52, 15, (255, 160, 60)),
                         (290, 28, 13, (255, 209, 72)), (275, 105, 10, (255, 255, 255))):
        _burst(px, cx, cy, r, c, rng)
    for _ in range(40):                           # gold glitter
        _dot(px, rng.randrange(W), rng.randrange(120), (255, 220, 120))


def o_halloween(px, rng, tops, moon):
    mx, my, mr = moon
    for cx, cy in ((mx - 12, my - 6), (mx + 10, my + 8), (mx - 2, my + 16), (150, 40), (70, 30), (110, 60), (300, 20)):
        _bat(px, cx, cy, (8, 5, 8))
    for x in (40, 72, 150, 205, 262, 300):       # jack-o'-lanterns on the near ridge
        y = tops[3][x] - 3
        for dy in range(-2, 3):
            for dx in range(-3, 4):
                if (dx / 3.5) ** 2 + (dy / 2.6) ** 2 <= 1:
                    _dot(px, x + dx, y + dy, (232, 110, 20))
        for dx, dy in ((-1, -1), (1, -1), (0, 1), (-1, 1), (1, 1)):
            _dot(px, x + dx, y + dy, (255, 220, 90))
        _dot(px, x, y - 3, (60, 120, 40))


def o_christmas(px, rng, tops, moon):
    f_frost(px, rng, tops, moon)
    lights = [(239, 68, 68), (250, 204, 21), (74, 222, 128), (96, 165, 250)]
    for x in range(8, W, 22):                     # decorated trees on the nearest ridge
        top, h = tops[3][x], rng.randrange(14, 22)
        for i in range(h):
            half = i // 3 + 1
            for dx in range(-half, half + 1):
                _dot(px, x + dx, top - h + i, (14, 40, 26))
            if i > 2 and i % 3 == 0:
                _dot(px, x + rng.randint(-half, half), top - h + i, rng.choice(lights))
        _dot(px, x, top - h - 1, (255, 230, 120))  # a star on top
        for dx, dy in ((-1, 0), (1, 0), (0, -1)):
            _dot(px, x + dx, top - h - 1 + dy, (255, 200, 80))


def o_valentine(px, rng, tops, moon):
    for _ in range(14):
        size = rng.choice((2, 2, 3, 3, 4, 6))
        _heart(px, rng.randrange(10, W - 10), rng.randrange(10, 120), size, (244, 63, 128), (190, 24, 93))


# key: (hue turn, saturation, seed, base mood, the dressing)
OCCASIONS = {
    "birthday": (0.13, 0.9, 3, "bloodmoon", o_birthday),        # a golden moon
    "newyear": (0.62, 0.8, 4, "bloodmoon", o_newyear),          # deep blue night
    "halloween": (0.07, 1.0, 5, "dusk", o_halloween),           # a huge orange moon
    "christmas": (0.55, 0.5, 6, "bloodmoon", o_christmas),      # icy blue
    "valentine": (0.92, 0.9, 7, "rosefall", o_valentine),       # pink
}


def render_occasion(key):
    turn, sat, seed, base, dress = OCCASIONS[key]
    im = turned(render(seed, base), turn, sat)
    px = im.load()
    rng = random.Random(seed * 13 + 5)
    # the ridges again, for dressings that sit on them (render() keeps them to itself)
    tops = []
    for layer in range(4):
        tops.append([next((y for y in range(H) if px[x, y] == im.getpixel((x, H - 1))), H - 1) for x in range(W)]
                    if layer == 3 else [H - 1] * W)
    tops[1] = tops[3]
    mx, my = 226, 58
    dress(px, rng, tops, (mx, my, 38 if base == "dusk" else 30))
    return im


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
