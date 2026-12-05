#!/usr/bin/env python3
"""Original 2560x1440 wallpapers for Auxo 5.6: calmer pictures for work and every day, and a few
for gaming. Everything is drawn from code here: no outside images, no AI art.

  python3 branding/gen-wallpapers-56.py [OUTDIR]   (default: the auxo-tools wallpaper folder)

  work:   Slate, Contour, Paper (light)
  daily:  Ridge, Aurora, Dunes
  gaming: Synthwave, Hexgrid, Nebula
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 2560, 1440
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers")
RNG = np.random.default_rng(56)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def vgrad(stops, h=H, w=W):
    y = np.linspace(0, 1, h, dtype=np.float32)
    out = np.zeros((h, 3), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (y >= p0) & (y <= p1)
        t = ((y[m] - p0) / max(1e-6, p1 - p0))[:, None]
        out[m] = rgb(c0) * (1 - t) + rgb(c1) * t
    return np.repeat(out[:, None, :], w, axis=1)


def noise(scale, octaves=4, h=H, w=W, seed=0):
    """Smooth fractal noise in 0..1 (bicubic-upsampled random grids)."""
    r = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gw, gh = max(2, int(w / scale * 2 ** o)), max(2, int(h / scale * 2 ** o))
        g = (r.random((gh, gw)) * 255).astype(np.uint8)
        acc += np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC), np.float32) / 255 * amp
        tot += amp
        amp *= 0.5
    return acc / tot


def grain(img, amount=4.0, seed=1):
    r = np.random.default_rng(seed)
    return img + r.normal(0, amount, img.shape[:2])[..., None]


def vignette(img, strength=0.35):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2) / math.sqrt(2)
    return img * (1 - strength * d ** 2)[..., None]


def save(img, name, q=90):
    a = np.clip(img, 0, 255).astype(np.uint8)
    Image.fromarray(a).save(os.path.join(OUT, name), quality=q, optimize=True, progressive=True)
    print("wrote", name)


def ridge_line(base, amp, seed, rough=6):
    """A mountain ridge: y for every x."""
    x = np.linspace(0, 1, W)
    r = np.random.default_rng(seed)
    y = np.zeros(W)
    for k in range(1, rough + 1):
        y += np.sin(x * math.pi * (k * 1.7 + r.random()) + r.random() * 6) / k ** 1.1
    y = (y - y.min()) / (y.max() - y.min())
    return base - amp * y


def layers(img, top_c, bottom_c, n, base0, base1, amp, seed, haze=None):
    """Mountain layers from far (light) to near (dark)."""
    yy = np.arange(H)[:, None]
    for i in range(n):
        t = i / max(1, n - 1)
        c = rgb(top_c) * (1 - t) + rgb(bottom_c) * t
        ridge = ridge_line(H * (base0 + (base1 - base0) * t), H * amp * (1 - 0.35 * t), seed + i * 7, rough=5 + i)
        mask = yy >= ridge[None, :]
        img[mask] = c if haze is None else c * (0.85 + 0.15 * haze[mask][:, None])
    return img


# ── work ────────────────────────────────────────────────────────────────
def slate():
    """Charcoal with a soft light from the top left. Nothing to look at, which is the point."""
    img = vgrad([(0, "#24262b"), (1, "#121316")])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((x - W * 0.18) / (W * 0.55)) ** 2 + ((y - H * 0.05) / (H * 0.7)) ** 2))
    img += glow[..., None] * rgb("#3a3f4a") * 0.35
    img = vignette(img, 0.25)
    save(grain(img, 2.5), "auxo-slate.jpg")


def contour():
    """Topographic lines on deep navy, like a hiking map at night (Auxo is a climb, after all)."""
    img = vgrad([(0, "#141b26"), (1, "#0b0f16")])
    n = noise(1300, 4, seed=11)
    n = np.asarray(Image.fromarray((n * 65535).astype(np.uint16)).filter(ImageFilter.GaussianBlur(4)), np.float32) / 65535 \
        if False else np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR)
                                 .filter(ImageFilter.GaussianBlur(2)).resize((W, H), Image.BICUBIC), np.float32) / 255
    lv = n * 70
    gy, gx = np.gradient(lv)
    g = np.sqrt(gx ** 2 + gy ** 2) + 1e-4
    dist = np.abs(((lv + 0.5) % 1.0) - 0.5) / g                               # pixels to the nearest level line
    line = np.clip(1.2 - dist, 0, 1)
    major = (np.round(lv).astype(int) % 5 == 0)
    a = line * np.where(major, 0.30, 0.13)
    img = img * (1 - a[..., None]) + rgb("#7c93b3")[None, None, :] * a[..., None]
    img = vignette(img, 0.3)
    save(grain(img, 2.0), "auxo-contour.jpg")


def paper():
    """Light mode: warm off-white with big, soft overlapping shapes."""
    img = vgrad([(0, "#f1eee9"), (1, "#e4e0d8")])
    layer = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(layer)
    shapes = [((-300, 700, 1500, 2300), 90), ((1400, -500, 3200, 1100), 70), ((900, 900, 2300, 2300), 55)]
    out = img.copy()
    for box, a in shapes:
        layer = Image.new("L", (W, H), 0)
        ImageDraw.Draw(layer).ellipse(box, fill=255)
        m = np.asarray(layer.filter(ImageFilter.GaussianBlur(140)), np.float32) / 255 * a / 255
        out = out * (1 - m[..., None]) + rgb("#c9c1b4") * m[..., None]
    save(grain(out, 2.0), "auxo-paper.jpg")


# ── every day ───────────────────────────────────────────────────────────
def ridge():
    """Blue-hour mountains in layers: the Auxo peak, quiet enough to work over."""
    img = vgrad([(0, "#1c2537"), (0.45, "#3a4560"), (0.62, "#6b6f86"), (1, "#2a2f40")])
    haze = noise(1400, 2, seed=3)
    img = layers(img, "#59607a", "#141824", 6, 0.50, 0.86, 0.20, 21, haze)
    save(grain(vignette(img, 0.2), 2.5), "auxo-ridge.jpg")


def aurora():
    """Northern lights over dark hills."""
    img = vgrad([(0, "#060a14"), (0.6, "#0b1726"), (1, "#0a0f18")])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    n = noise(1100, 3, seed=8)
    c1 = noise(60, 2, h=8, w=W, seed=9)                                      # varies along x only
    curtains = np.asarray(Image.fromarray((c1 * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
                          .filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
    for k, (col, off, wid, amp) in enumerate([("#3ee0a1", 0.30, 0.10, 0.75), ("#4fb6ff", 0.22, 0.07, 0.45),
                                               ("#9b7bff", 0.16, 0.05, 0.30)]):
        cy = H * (off + 0.08 * np.sin(x / W * math.pi * 2.2 + k) + 0.05 * (n - 0.5))
        band = np.exp(-((y - cy) / (H * wid)) ** 2)
        streak = 0.55 + 0.45 * curtains                                      # soft vertical curtains
        fall = np.clip((y - cy + H * 0.02) / (H * 0.25), 0, 1)               # light fades downwards
        img += (band * streak * (1 - 0.6 * fall) * amp)[..., None] * rgb(col) * 0.55
    stars = (RNG.random((H, W)) > 0.9993) * (y < H * 0.7)
    img[stars] = 200
    img = layers(img, "#101722", "#05080d", 3, 0.74, 0.90, 0.12, 31)
    save(grain(img, 2.0), "auxo-aurora.jpg")


def dunes():
    """Warm desert dunes at sunset, smooth bands of colour."""
    img = vgrad([(0, "#2b1b2e"), (0.35, "#7a3d45"), (0.55, "#d9825b"), (0.62, "#f0b77a"), (1, "#3a2128")])
    yy = np.arange(H)[:, None]
    cols = ["#c46f4f", "#a95744", "#86433b", "#5f2f2f", "#3b1f22"]
    x = np.linspace(0, 1, W)
    for i, c in enumerate(cols):
        base = H * (0.60 + i * 0.08)
        crest = base - H * 0.07 * (np.sin(x * math.pi * (1.2 + i * 0.35) + i * 1.3) * 0.5 + 0.5) ** 1.6
        mask = yy >= crest[None, :]
        shade = np.clip((yy - crest[None, :]) / (H * 0.12), 0, 1)
        sub = rgb(c) * (1.12 - 0.25 * shade[..., None])
        img = np.where(mask[..., None], sub, img)
    save(grain(img, 3.0), "auxo-dunes.jpg")


# ── gaming ──────────────────────────────────────────────────────────────
def synthwave():
    """A retro sun over a neon grid."""
    img = vgrad([(0, "#0b0618"), (0.45, "#2a0b3d"), (0.58, "#5b1550"), (0.585, "#120720"), (1, "#07030d")])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    hz = H * 0.585
    # the sun: a striped disc
    cx, cy, r = W / 2, H * 0.43, H * 0.22
    d = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
    sun = (d < r) & (y < hz)
    t = np.clip((y - (cy - r)) / (2 * r), 0, 1)
    stripes = ~((t > 0.55) & (((y - cy) / (r * 0.11)) % 1.6 < (0.25 + t * 0.9)))
    scol = rgb("#ffd36b")[None, None, :] * (1 - t[..., None]) + rgb("#ff3d8b")[None, None, :] * t[..., None]
    img = np.where((sun & stripes)[..., None], scol, img)
    glow = np.exp(-((d - r) / (H * 0.12)) ** 2) * (y < hz) * (d >= r)
    img += glow[..., None] * rgb("#ff3d8b") * 0.25
    # the grid
    below = y > hz
    z = 1.0 / np.maximum(1e-3, (y - hz) / (H - hz))                           # depth
    gx = ((x - W / 2) / W * z * 9) % 1.0
    gz = (z * 1.4) % 1.0
    lw = 0.035 * z ** 0.15
    lines = (np.minimum(gx, 1 - gx) < lw) | (np.minimum(gz, 1 - gz) < 0.06)
    fade = np.clip((y - hz) / (H * 0.45), 0, 1) ** 0.7
    img = np.where((below & lines)[..., None], img * 0.3 + rgb("#ff4fd8") * (0.35 + 0.65 * fade[..., None]), img)
    img += (np.exp(-((y - hz) / 6) ** 2))[..., None] * rgb("#ff7ae0") * 0.8
    stars = (RNG.random((H, W)) > 0.9994) & (y < hz * 0.8) & ~sun
    img[stars] = 230
    save(grain(img, 2.0), "auxo-synthwave.jpg")


def hexgrid():
    """Dark honeycomb with an RGB light sweeping across it."""
    img = vgrad([(0, "#0c0d11"), (1, "#07080a")])
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    s = 46.0                                                                  # hex size
    q = (x * math.sqrt(3) / 3 - y / 3) / s
    r = (y * 2 / 3) / s
    # nearest hex centre (axial rounding)
    cx, cz = q, r
    cy = -cx - cz
    rx, ry, rz = np.round(cx), np.round(cy), np.round(cz)
    dx, dy, dz = np.abs(rx - cx), np.abs(ry - cy), np.abs(rz - cz)
    rx = np.where((dx > dy) & (dx > dz), -ry - rz, rx)
    rz = np.where(~((dx > dy) & (dx > dz)) & ~(dy > dz), -rx - ry, rz)
    hx = s * math.sqrt(3) * (rx + rz / 2)
    hy = s * 1.5 * rz
    dist = np.maximum(np.abs(x - hx) * 2 / math.sqrt(3), np.abs(x - hx) / math.sqrt(3) + np.abs(y - hy)) / s
    edge = np.clip(1 - np.abs(dist - 0.94) / 0.05, 0, 1)
    # the light: a soft diagonal band whose colour runs through the rainbow
    band = np.exp(-(((x * 0.8 + y) - W * 0.75) / (W * 0.28)) ** 2)
    hue = ((x + y * 0.5) / (W * 1.3)) % 1.0
    k = hue[..., None] * 6
    rainbow = np.clip(np.stack([np.abs(k[..., 0] - 3) - 1, 2 - np.abs(k[..., 0] - 2), 2 - np.abs(k[..., 0] - 4)], -1), 0, 1)
    cell = (np.sin(rx * 12.9898 + rz * 78.233) * 43758.5453) % 1.0           # a few cells lit up
    lit = (cell > 0.965) * band
    img += (edge * (0.08 + 0.9 * band))[..., None] * rainbow * 200
    img += lit[..., None] * rainbow * 40
    img = vignette(img, 0.35)
    save(grain(img, 1.5), "auxo-hexgrid.jpg")


def nebula():
    """Deep space: soft clouds of gas and a lot of stars."""
    img = np.zeros((H, W, 3), np.float32) + rgb("#05060b")
    n1, n2 = noise(700, 5, seed=21), noise(500, 5, seed=22)
    m = np.clip((n1 - 0.42) * 3.0, 0, 1) ** 1.6
    m2 = np.clip((n2 - 0.48) * 3.0, 0, 1) ** 1.8
    img += m[..., None] * rgb("#3b2b7a") * 0.9 + m2[..., None] * rgb("#1f6f8b") * 0.7
    img += (m * m2)[..., None] * rgb("#e0558a") * 0.9
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    for th, sz in ((0.9990, 0.6), (0.99975, 1.0), (0.99995, 1.6)):
        st = RNG.random((H, W)) > th
        lay = Image.fromarray((st * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(sz))
        a = np.asarray(lay, np.float32) / 255 * (3.0 if sz > 1 else 1.6)
        img += np.clip(a, 0, 1)[..., None] * 255
    img = vignette(img, 0.3)
    save(grain(img, 2.0), "auxo-nebula.jpg")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for f in (slate, contour, paper, ridge, aurora, dunes, synthwave, hexgrid, nebula):
        f()
