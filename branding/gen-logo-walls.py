#!/usr/bin/env python3
"""Auxo logo wallpapers (5.10): pixel art and dark minimal. The 3D ones are in walls3d/ (Blender).

  python3 branding/gen-logo-walls.py [OUTDIR]

  auxo-pixel-peak       night: the Auxo peak is the mountain, the trail a lantern-lit path up it, the dot the moon
  auxo-pixel-city       a rainy pixel city, the mark glowing on the tallest roof
  auxo-pixel-crt        an old monitor in a dark room, booting Auxo
  auxo-minimal-red      the mark small and sharp on near-black, a low red glow
  auxo-minimal-contour  the mark with contour lines rippling out from it, like a topographic map
"""
import importlib.util
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.affinity import scale as sscale, translate
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers")
spec = importlib.util.spec_from_file_location("axowalls", os.path.join(HERE, "gen-axo-walls.py"))
W = importlib.util.module_from_spec(spec)
_argv, sys.argv = sys.argv, sys.argv[:1]
spec.loader.exec_module(W)
sys.argv = _argv
Canvas, BAYER, BW, BH = W.Canvas, W.BAYER, W.BW, W.BH
PIXEL_FONT = os.path.join(HERE, "../packages/auxo-tools/files/share/fonts/auxo/PixelifySans-Bold.ttf")
MONO_FONT = os.path.join(HERE, "../packages/auxo-tools/files/share/fonts/auxo/DepartureMono-Regular.otf")


def mark(w_peak=13, w_trail=8, r_dot=6.5):
    """The Auxo mark's outline (SVG units: 128 wide, y down), from branding/logo/auxo-mark.svg."""
    peak = LineString([(16, 112), (64, 22), (112, 112)]).buffer(w_peak / 2, quad_segs=16)
    trail = LineString([(40, 96), (56, 78), (68, 90), (86, 68)]).buffer(w_trail / 2, quad_segs=16)
    return unary_union([peak, trail, Point(64, 9).buffer(r_dot, quad_segs=24)])


def fill(draw, geo, colour, hole=None):
    for poly in (geo.geoms if hasattr(geo, "geoms") else [geo]):
        if poly.is_empty:
            continue
        draw.polygon([(x, y) for x, y in poly.exterior.coords], fill=colour)
        for ring in poly.interiors:
            draw.polygon([(x, y) for x, y in ring.coords], fill=hole)


def placed(geo, size, cx, cy):
    """The mark `size` tall, centred on (cx, cy)."""
    k = size / 110
    g = sscale(geo, k, k, origin=(0, 0))
    return translate(g, cx - 64 * k, cy - 61 * k)


def mask(geo, w=BW, h=BH):
    im = Image.new("L", (w, h), 0)
    fill(ImageDraw.Draw(im), geo, 255, 0)
    return np.array(im) > 127


# ── pixel ─────────────────────────────────────────────────────────────────────────────────────
def pixel_peak():
    c = Canvas(41)
    c.band_sky(["#05030a", "#0e0614", "#200a1a", "#3a0e1c", "#5e1620", "#8a2a22"], 0, 230, 1.35)
    c.stars(220, 150, cols=("#ffe6dc", "#d8a8a0", "#7a4a58"))
    # the peak: the mark's two legs as one big mountain, lit from the moon (the dot) above it
    from shapely.geometry import Polygon
    ridge = mask(placed(Polygon([(64, 14), (4, 126), (124, 126)]), 230, 240, 166))
    c.ridge(232, 40, "#2a0a14", 3)
    for y in range(BH):
        for x in range(BW):
            if ridge[y, x] and y < 262:
                k = (x - 240) / 140                                  # the moon is above: the right face lit
                d = BAYER[y % 4, x % 4]
                col = "#4a1420" if k > 0.05 + d * 0.3 else "#2c0a14" if k > -0.35 + d * 0.3 else "#170610"
                c.px(x, y, col)
    # snow on the summit, following the legs
    apex = (240, round(166 - 230 * (61 - 14) / 110))
    slope = 60 / 112 * 230 / 110 / 2.09                                     # half-width per pixel down, in the triangle
    for k in range(16):
        half = int(k * slope)
        for dx in range(-half, half + 1):
            ragged = random.Random(k * 31 + dx).random() < 1.0 - max(0, k - 9) * 0.16
            if ragged:
                c.px(apex[0] + dx, apex[1] + k, "#f4dcd0" if dx >= -half // 3 else "#b8948c")
    # the trail: a path of lanterns up the mountain
    tr = placed(LineString([(40, 96), (56, 78), (68, 90), (86, 68)]), 230, 240, 166)
    pts = [tr.interpolate(t, normalized=True) for t in np.linspace(0, 1, 60)]
    for i, p in enumerate(pts):
        c.px(round(p.x), round(p.y), "#ff9a4c" if i % 3 == 0 else "#c0502e")
        c.px(round(p.x) + 1, round(p.y), "#8a3424")
        if i % 6 == 0:                                   # lanterns
            c.px(round(p.x), round(p.y) - 1, "#ffe0a0")
            c.px(round(p.x), round(p.y) - 2, "#ffb860")
    # the dot: the moon, right above the summit
    mx, my = 240, apex[1] - 26
    c.disc(mx, my, 16, "#f6dcc8", shade=("#fff2e6", "#d6a490"))
    for (dx, dy, r) in ((-5, -4, 3), (6, 3, 2), (-1, 7, 2)):
        c.disc(mx + dx, my + dy, r, "#e2baa4")
    c.ridge(258, 18, "#0e0408", 9)
    c.rect(0, 262, BW, 8, "#080306")
    return c.save("auxo-pixel-peak")


def pixel_city():
    c = Canvas(52)
    c.band_sky(["#04040a", "#0a0816", "#140c22", "#2a0e26", "#46122a"], 0, 200, 1.2)
    c.stars(60, 90, cols=("#d0c8e0", "#8a84a0"))
    rr = random.Random(5)
    x = -6
    tall_x = 300
    while x < BW + 10:                                   # far buildings
        w = rr.randrange(18, 34)
        h = rr.randrange(70, 130)
        c.rect(x, BH - h - 30, w, h + 30, "#120a1a")
        for wy in range(BH - h - 24, BH - 34, 7):
            for wx in range(x + 3, x + w - 3, 5):
                if rr.random() < 0.18:
                    c.rect(wx, wy, 2, 3, "#3a2a40")
        x += w + rr.randrange(1, 5)
    x = -10
    while x < BW + 10:                                   # near buildings, lit windows
        w = rr.randrange(30, 56)
        h = rr.randrange(60, 120)
        if abs(x + w / 2 - tall_x) < 40:
            continue_x = True
        else:
            continue_x = False
        if not continue_x:
            c.rect(x, BH - h, w, h, "#0a0610")
            for wy in range(BH - h + 6, BH - 6, 9):
                for wx in range(x + 4, x + w - 5, 7):
                    if rr.random() < 0.3:
                        c.rect(wx, wy, 3, 4, rr.choice(("#ffb86a", "#ff8a4a", "#ffd9a0", "#6a4a7a")))
        x += w + rr.randrange(2, 8)
    # the tallest tower and its sign: the mark in red neon on the roof
    tw, th = 64, 160
    c.rect(tall_x - tw // 2, BH - th, tw, th, "#0c0612")
    for wy in range(BH - th + 8, BH - 6, 9):
        for wx in range(tall_x - tw // 2 + 5, tall_x + tw // 2 - 5, 7):
            if rr.random() < 0.35:
                c.rect(wx, wy, 3, 4, rr.choice(("#ffb86a", "#ffd9a0", "#ff8a4a")))
    sign = mask(placed(mark(w_peak=13, w_trail=9, r_dot=7.5), 58, tall_x, BH - th - 40))
    halo = mask(placed(mark(w_peak=30, w_trail=26, r_dot=16), 58, tall_x, BH - th - 40))
    for y in range(BH):
        for x in range(BW):
            if halo[y, x] and not sign[y, x] and BAYER[y % 4, x % 4] < 0.45:
                c.px(x, y, "#4a0e18")
            if sign[y, x]:
                c.px(x, y, "#ff3a48" if BAYER[y % 4, x % 4] < 0.8 else "#ffb0a8")
    for sx in (tall_x - 20, tall_x + 20):                # the sign's legs on the roof
        c.rect(sx, BH - th - 10, 2, 10, "#2a1a2a")
    # rain
    for _ in range(420):
        x, y = rr.randrange(BW), rr.randrange(BH)
        for k in range(4):
            c.px(x - k // 2, y + k, "#3a3456")
    c.rect(0, BH - 4, BW, 4, "#050308")
    return c.save("auxo-pixel-city")


def pixel_crt():
    c = Canvas(63)
    c.band_sky(["#030306", "#07060c", "#0c0a12"], 0, BH, 1.0)
    # the desk
    c.rect(0, 206, BW, 64, "#120c0a")
    c.rect(0, 206, BW, 2, "#2a1a14")
    # the monitor: a beige-grey CRT, its screen glowing
    mx, my, mw, mh = 170, 64, 140, 120
    c.rect(mx - 6, my - 6, mw + 12, mh + 12, "#3a3532")
    c.rect(mx - 4, my - 4, mw + 8, mh + 8, "#55504a")
    c.rect(mx, my, mw, mh, "#050807")
    c.rect(mx + 30, my + mh + 6, mw - 60, 14, "#3a3532")
    c.rect(mx + 10, 198, mw - 20, 8, "#2c2826")
    # the glow on the desk and wall
    for y in range(40, 206):
        for x in range(60, 420):
            d = math.hypot((x - 240) / 1.6, y - 124) / 140
            if d < 1 and BAYER[y % 4, x % 4] < (1 - d) * 0.35 and not (mx - 6 <= x < mx + mw + 6 and my - 6 <= y < my + mh + 30):
                c.px(x, y, "#1a0a0c")
    # on screen: the mark and a boot prompt, in red phosphor
    scr = Image.new("RGB", (mw, mh), (5, 8, 7))
    d = ImageDraw.Draw(scr)
    fill(d, placed(mark(), 48, mw / 2, 36), (255, 64, 72))
    f = ImageFont.truetype(MONO_FONT, 11)
    d.text((8, 70), "AUXO LINUX 5.10", font=f, fill=(255, 120, 110))
    d.text((8, 84), "auxo login: _", font=f, fill=(220, 90, 84))
    a = np.array(scr)
    a[1::2] = a[1::2] // 2                               # scanlines
    c.a[my:my + mh, mx:mx + mw] = a
    # a keyboard and a mug
    c.rect(180, 214, 120, 14, "#2a2624")
    for kx in range(184, 296, 6):
        for ky in (217, 222):
            c.rect(kx, ky, 4, 3, "#3e3936")
    c.rect(340, 196, 16, 18, "#5a1a1e")
    c.rect(356, 200, 4, 8, "#5a1a1e")
    return c.save("auxo-pixel-crt")


# ── dark minimal (smooth: drawn at twice the size, then scaled down) ─────────────────────────
SW, SH = 3840, 2160


def grain(img, amount=6, seed=1):
    rng = np.random.default_rng(seed)
    a = np.asarray(img).astype(np.int16)
    a += rng.integers(-amount, amount + 1, a.shape[:2], dtype=np.int16)[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def radial(w, h, cx, cy, r, inner, outer=(6, 6, 7)):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    t = np.clip(np.hypot((x - cx) / r, (y - cy) / (r * 0.55)), 0, 1) ** 1.6
    a = np.empty((h, w, 3), np.float32)
    for i in range(3):
        a[..., i] = inner[i] * (1 - t) + outer[i] * t
    return Image.fromarray(a.astype(np.uint8))


def minimal_red():
    k = 2
    img = radial(SW * k // 4, SH * k // 4, SW * k / 8, SH * k / 4 * 1.05, SW * k / 4 * 0.75, (52, 4, 8))
    img = img.resize((SW * k, SH * k), Image.BICUBIC)
    d = ImageDraw.Draw(img)
    fill(d, placed(mark(), 380 * k, SW * k / 2, SH * k * 0.46), (232, 28, 44))
    d.line([(SW * k * 0.3, SH * k * 0.64), (SW * k * 0.7, SH * k * 0.64)], fill=(70, 10, 16), width=2 * k)
    f = ImageFont.truetype("/usr/share/fonts/opentype/inter/Inter-Medium.otf", 44 * k) if os.path.exists(
        "/usr/share/fonts/opentype/inter/Inter-Medium.otf") else ImageFont.truetype(PIXEL_FONT, 34 * k)
    d.text((SW * k / 2, SH * k * 0.685), "A  U  X  O", font=f, fill=(150, 140, 142), anchor="mm")
    img = img.resize((SW, SH), Image.LANCZOS)
    return save(grain(img, 4), "auxo-minimal-red")


def minimal_contour():
    k = 2
    img = Image.new("RGB", (SW * k, SH * k), (6, 6, 7))
    d = ImageDraw.Draw(img)
    cx, cy, size = SW * k * 0.66, SH * k * 0.56, 520 * k
    base = mark()
    for i in range(46, 0, -1):                     # contour lines, fading as they go out
        ring = placed(base.buffer(i * 2.6, quad_segs=12), size, cx, cy).boundary
        a = max(0.0, 1 - i / 46) ** 1.4
        col = (int(14 + 150 * a), int(8 + 12 * a), int(10 + 22 * a))
        for line in (ring.geoms if hasattr(ring, "geoms") else [ring]):
            d.line(list(line.coords), fill=col, width=int(3 * k))
    fill(d, placed(base, size, cx, cy), (232, 28, 44), (6, 6, 7))
    img = img.resize((SW, SH), Image.LANCZOS)
    return save(grain(img, 3, seed=2), "auxo-minimal-contour")


def save(img, name):
    """Smooth, grainy pictures as JPEG (a PNG of film grain is 6 MB; this is 1–2 MB and looks the same)."""
    path = os.path.join(OUT, f"{name}.jpg")
    img.save(path, quality=94, optimize=True, progressive=True, subsampling=0)
    return [path]


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    W.OUT = OUT
    for f in (pixel_peak, pixel_city, pixel_crt, minimal_red, minimal_contour):
        for p in f():
            print(p)
