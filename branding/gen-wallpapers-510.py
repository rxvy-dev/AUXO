#!/usr/bin/env python3
"""Original 2560x1440 wallpapers for Auxo 5.10. Everything is drawn from code here: no outside images, no AI art.

  python3 branding/gen-wallpapers-510.py [OUTDIR] [NAME…]   (default: the auxo-tools wallpaper folder, all)

  Liquid    warm colours melting into each other behind glass (goes with Liquid Glass)
  Ribbon    a soft blue ribbon of light folding through the dark (goes with the Windows style)
  Hills     pastel hills fading into haze at dawn (goes with the Mac style)
  Lakeside  mountains at sunset, mirrored in a still lake
  Orbit     a ringed planet in a sea of stars
  Circuit   glowing red traces on a dark board (gaming)
  Lowpoly   a low-poly mountain range in the blue hour
  Waves     layered waves in sunset colours
  Bokeh     city lights out of focus, at night
  Monolith  minimal: a dark field split by one thin line of light, the Auxo peak in its glow
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 2560, 1440
HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [a for a in sys.argv[1:]]
OUT = ARGS.pop(0) if ARGS and os.path.isdir(ARGS[0]) else os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers")
ONLY = set(ARGS)
RNG = np.random.default_rng(510)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
U, V = XX / W, YY / H


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def lerp(a, b, t):
    t = np.clip(t, 0, 1)[..., None] if np.ndim(t) else np.clip(t, 0, 1)
    return a * (1 - t) + b * t


def ramp(t, stops):
    """Colour ramp: t (array 0..1) through [(pos, '#hex')…]."""
    t = np.clip(t, 0, 1)
    out = np.zeros(t.shape + (3,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (t >= p0) & (t <= p1)
        k = ((t[m] - p0) / max(1e-6, p1 - p0))[:, None]
        out[m] = rgb(c0) * (1 - k) + rgb(c1) * k
    return out


def noise(scale, octaves=4, seed=0, h=H, w=W):
    """Smooth fractal noise in 0..1."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        gs = max(2, int(scale * (2 ** o)))
        g = rng.random((gs, max(2, int(gs * w / h)))).astype(np.float32)
        img = Image.fromarray(g, "F").resize((w, h), Image.BICUBIC)   # float: no 8-bit steps
        acc += amp * np.asarray(img, np.float32)
        tot += amp
        amp *= 0.5
    return acc / tot


def grain(img, amount=5.0, seed=1):
    n = np.random.default_rng(seed).normal(0, amount, img.shape[:2]).astype(np.float32)[..., None]
    return img + n


def blur(arr, r):
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32)


def save(name, arr):
    if ONLY and name not in ONLY:
        return
    path = os.path.join(OUT, f"auxo-{name}.jpg")
    Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).save(path, quality=92, optimize=True, progressive=True)
    print("wrote", path)


def want(name):
    return not ONLY or name in ONLY


# ── Liquid: warm colours melting behind glass ──────────────────────────────────────────────────
def liquid():
    # a domain-warped field: big soft forms that fold into each other like paint under glass
    wx = (noise(1.6, 3, seed=7) - 0.5) * 0.55
    wy = (noise(1.6, 3, seed=8) - 0.5) * 0.55
    u, v = U + wx, V + wy
    f = 0.5 + 0.5 * np.sin(u * 4.2 + v * 2.6 + 0.6) * np.cos(v * 3.1 - u * 1.4)
    f = f * 0.75 + noise(1.2, 2, seed=9) * 0.25
    img = ramp(f, [(0, "#5b0f3f"), (0.22, "#c2185b"), (0.42, "#ff3d7f"), (0.6, "#ff6a3d"),
                   (0.78, "#ffa62b"), (0.92, "#ffd56b"), (1, "#fff3cf")])
    # glass: a light edge where the field folds, and a soft sheen from the top left
    gy, gx = np.gradient(f)
    fold = np.clip((-gx - gy * 0.7) * 900, 0, 1) ** 2
    img = img + fold[..., None] * np.array([255, 235, 220], np.float32) * 0.35
    sheen = np.exp(-(((U - 0.15) * W / H) ** 2 + (V - 0.05) ** 2) / 0.35)
    img = lerp(img, np.array([255, 245, 240], np.float32), sheen * 0.18)
    img = img * (1 - 0.35 * np.clip((V - 0.55) * 1.4, 0, 1) * (1 - U * 0.5))[..., None]
    return grain(blur(img, 1.5), 3)


# ── Ribbon: a soft folded ribbon of light ──────────────────────────────────────────────────────
def ribbon():
    img = ramp(V * 0.7 + U * 0.3, [(0, "#020617"), (0.6, "#06122e"), (1, "#0b1d4a")])
    glow = np.zeros((H, W), np.float32)
    for k in range(70):
        ph = k / 70
        y = 0.52 + 0.20 * np.sin(U * 5.2 + ph * 2.4) * (0.6 + 0.4 * np.sin(U * 2.1 + 1.3)) - (ph - 0.5) * 0.22
        y = y + 0.06 * np.sin(U * 11 + ph * 7)
        d = np.abs(V - y) * H
        glow += np.exp(-(d / (2.2 + 4 * ph)) ** 2) * (0.35 + 0.65 * np.sin(math.pi * ph))
    glow = blur(np.repeat(glow[..., None], 3, 2) * 40, 3)[..., 0] / 40
    col = ramp(np.clip(U * 0.9 + glow * 0.05, 0, 1), [(0, "#1d4ed8"), (0.45, "#3b82f6"), (0.7, "#60a5fa"), (1, "#a5f3fc")])
    img = img + col * np.clip(glow * 0.55, 0, 1.4)[..., None]
    img = img + blur(col * np.clip(glow, 0, 1)[..., None], 40) * 0.45
    return grain(img, 2.5)


# ── Hills: pastel hills in morning haze ────────────────────────────────────────────────────────
def hills():
    img = ramp(V, [(0, "#ffd6a5"), (0.35, "#fbc4ab"), (0.6, "#e7c6ff"), (1, "#bdb2ff")])
    sun = np.exp(-(((U - 0.68) * W / H) ** 2 + (V - 0.33) ** 2) / 0.006)
    img = img + sun[..., None] * np.array([90, 60, 30], np.float32)
    layers = [("#f4acb7", 0.50, 0.06, 1.3, 11), ("#c8a2e8", 0.58, 0.07, 1.8, 12), ("#9d8ad8", 0.66, 0.08, 2.4, 13),
              ("#7a6fc9", 0.75, 0.09, 3.1, 14), ("#5b54b0", 0.86, 0.10, 3.9, 15)]
    for i, (c, base, amp, freq, seed) in enumerate(layers):
        n = noise(2 + i, 3, seed=seed, h=1, w=W)[0] - 0.5
        top = base + amp * np.sin(U[0] * freq * math.pi + i) * 0.5 + n * 0.08
        mask = (V >= top[None, :]).astype(np.float32)
        mask = blur(np.repeat(mask[..., None], 3, 2) * 255, 1.2)[..., 0] / 255
        haze = np.clip(1 - (V - top[None, :]) * 3, 0, 1) * 0.35 * (1 - i / 6)
        col = lerp(rgb(c)[None, None, :] * np.ones((H, W, 1), np.float32), rgb("#fff0f5"), haze)
        img = lerp(img, col, mask)
    return grain(img, 3)


# ── Lakeside: mountains at sunset, mirrored ───────────────────────────────────────────────────
def lakeside():
    horizon = 0.62
    img = ramp(V / horizon, [(0, "#1e1b4b"), (0.45, "#7c2d12"), (0.8, "#f97316"), (1, "#fde68a")])
    sun = np.exp(-(((U - 0.5) * W / H) ** 2 + (V - horizon + 0.02) ** 2) / 0.0025)
    img = img + sun[..., None] * np.array([255, 200, 120], np.float32) * 0.8
    ridge = np.zeros(W, np.float32)
    for f, a in ((2, 0.10), (5, 0.05), (13, 0.02), (31, 0.008)):
        ridge += a * np.sin(np.arange(W) / W * f * math.pi + f)
    ridge += (noise(6, 4, seed=21, h=1, w=W)[0] - 0.5) * 0.06
    top = horizon - 0.12 - ridge
    far = horizon - 0.06 - ridge * 0.5 + (noise(9, 3, seed=22, h=1, w=W)[0] - 0.5) * 0.03
    for t, c in ((far, "#3b1d4e"), (top, "#140b22")):
        m = (V >= t[None, :]) & (V < horizon)
        img[m] = rgb(c)
    # the lake: the sky above, mirrored, darker, with ripples
    below = V >= horizon
    my = np.clip(2 * horizon - V, 0, horizon - 1e-3)
    rip = (noise(40, 2, seed=23) - 0.5) * 0.008
    src_y = np.clip(((my + rip) * H).astype(int), 0, int(horizon * H) - 1)   # never sample the lake itself
    src_x = np.clip((XX + (noise(30, 2, seed=24) - 0.5) * 12).astype(int), 0, W - 1)
    refl = img[src_y, src_x] * 0.62
    img[below] = refl[below]
    # the sun's path on the water: short horizontal glints, thinning out to the sides
    dash = np.random.default_rng(25).random((H // 5, 48)).astype(np.float32)
    dash = np.asarray(Image.fromarray(dash, "F").resize((W, H), Image.BILINEAR), np.float32)
    path = np.exp(-((U - 0.5) * W / H / (0.03 + (V - horizon) * 0.25)) ** 2)
    shimmer = np.clip((dash - 0.62) * 4, 0, 1) * path * below
    img = img + shimmer[..., None] * np.array([255, 190, 110], np.float32) * 0.5
    return grain(img, 2.5)


# ── Orbit: a ringed planet among the stars ─────────────────────────────────────────────────────
def orbit():
    img = ramp(V, [(0, "#02010a"), (1, "#0a0620")])
    neb = blur(noise(2.5, 6, seed=31)[..., None].repeat(3, 2) * 255, 6)[..., 0] / 255
    img = img + ramp(neb, [(0, "#000000"), (0.55, "#000000"), (0.75, "#3b0764"), (1, "#0e7490")]) * 0.7
    stars = RNG.random((H, W)) > 0.9985
    sv = np.zeros((H, W), np.float32)
    sv[stars] = RNG.random(stars.sum()) * 255
    img = img + blur(np.repeat(sv[..., None], 3, 2), 0.7)
    cx, cy, r = 0.62 * W, 0.55 * H, 0.26 * H
    d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2)
    planet = d < r
    nx, ny = (XX - cx) / r, (YY - cy) / r
    nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    light = np.clip(-0.6 * nx - 0.5 * ny + 0.62 * nz, 0, 1)
    bands = np.sin(ny * 18 + noise(8, 2, seed=32) * 3) * 0.5 + 0.5
    pc = ramp(bands, [(0, "#7c2d12"), (0.5, "#f59e0b"), (1, "#fde68a")])
    img[planet] = (pc * (0.08 + 0.95 * light[..., None]))[planet]
    # the rings: an ellipse, in front of the planet below its middle, hidden behind it above
    rx, ry = (XX - cx) / (r * 2.1), (YY - cy) / (r * 0.42)
    rr = np.sqrt(rx ** 2 + ry ** 2)
    ring = (rr > 0.62) & (rr < 1.0)
    rshade = (np.sin(rr * 60) * 0.25 + 0.75) * np.clip((rr - 0.62) * 8, 0, 1) * np.clip((1 - rr) * 8, 0, 1)
    front = ring & ((YY > cy) | ~planet)
    rc = ramp(np.clip(rr, 0, 1), [(0, "#fde68a"), (1, "#b45309")])
    img[front] = lerp(img, rc, rshade * 0.85)[front]
    return grain(img, 2)


# ── Circuit: glowing red traces ────────────────────────────────────────────────────────────────
def circuit():
    base = ramp(V * 0.5 + U * 0.5, [(0, "#060507"), (1, "#0d0a10")])
    lines = Image.new("L", (W, H), 0)
    vias = Image.new("L", (W, H), 0)
    dl, dv = ImageDraw.Draw(lines), ImageDraw.Draw(vias)
    rng = np.random.default_rng(41)
    step = 40
    for _ in range(170):
        x, y = int(rng.integers(0, W // step)) * step, int(rng.integers(0, H // step)) * step
        pts = [(x, y)]
        for _seg in range(int(rng.integers(2, 6))):
            n = int(rng.integers(2, 9)) * step
            k = int(rng.integers(0, 10))
            dx, dy = [(n, 0), (n, 0), (n, 0), (-n, 0), (0, n), (0, -n), (0, n), (0, -n),
                      (n // 2, n // 2), (n // 2, -n // 2)][k]
            x, y = x + dx, y + dy
            pts.append((x, y))
        dl.line(pts, fill=150, width=2, joint="curve")
        for px, py in (pts[0], pts[-1]):
            dv.ellipse([px - 6, py - 6, px + 6, py + 6], outline=255, width=2)
    tr = np.asarray(lines, np.float32) / 255 + np.asarray(vias, np.float32) / 255
    hot = np.exp(-(((U - 0.35) * W / H) ** 2 + (V - 0.55) ** 2) / 0.12)
    red = rgb("#e11d2e")
    img = base + tr[..., None] * (rgb("#3a0d12") + red * hot[..., None] * 0.9)
    img = img + blur(tr[..., None] * red * hot[..., None], 14) * 1.4
    return grain(img, 2)


# ── Lowpoly: a low-poly mountain range ─────────────────────────────────────────────────────────
def lowpoly():
    img = ramp(V, [(0, "#0b1026"), (0.5, "#1e3a8a"), (0.75, "#f472b6"), (1, "#fdba74")])
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(51)
    cols, rows = 34, 10
    gx = np.linspace(-80, W + 80, cols)
    for layer, (base, height, dark, light) in enumerate((
            (0.62, 0.30, "#24306b", "#6b78c9"), (0.74, 0.28, "#161d45", "#45509a"), (0.86, 0.24, "#0b0f28", "#283066"))):
        ridge = base * H - height * H * (0.5 + 0.5 * np.sin(gx / W * (3 + layer) * math.pi + layer * 1.7)) \
            * (0.6 + 0.4 * rng.random(cols))
        pts = []
        for r in range(rows + 1):
            t = r / rows
            row = []
            for c in range(cols):
                y = ridge[c] + (H + 40 - ridge[c]) * t
                row.append((gx[c] + (rng.random() - 0.5) * (W / cols) * 0.5 * (0 < r < rows), y + (rng.random() - 0.5) * 30 * (0 < r < rows)))
            pts.append(row)
        for r in range(rows):
            for c in range(cols - 1):
                for tri in ((pts[r][c], pts[r][c + 1], pts[r + 1][c]), (pts[r][c + 1], pts[r + 1][c + 1], pts[r + 1][c])):
                    (x1, y1), (x2, y2), (x3, y3) = tri
                    shade = 0.5 + 0.5 * math.tanh(((x2 - x1) * 0.002 - (y3 - y1) * 0.001) + (rng.random() - 0.5) * 0.8)
                    k = shade * (1 - r / rows * 0.7)
                    c0, c1 = rgb(dark), rgb(light)
                    col = tuple(int(v) for v in c0 * (1 - k) + c1 * k)
                    d.polygon(tri, fill=col)
    out = np.asarray(im, np.float32)
    return grain(out, 2.5)


# ── Waves: layered sunset waves ────────────────────────────────────────────────────────────────
def waves():
    img = ramp(V, [(0, "#2e1065"), (0.5, "#be185d"), (1, "#fb923c")])
    pal = ["#fdba74", "#fb7185", "#e11d48", "#9d174d", "#581c87", "#2e1065"]
    for i, c in enumerate(pal):
        base = 0.38 + i * 0.11
        y = base + 0.045 * np.sin(U[0] * (2.2 + i * 0.4) * math.pi + i * 1.1) + 0.02 * np.sin(U[0] * 9 + i)
        m = (V >= y[None, :]).astype(np.float32)
        edge = np.exp(-((V - y[None, :]) * H / 3) ** 2)
        col = rgb(c) * np.ones((H, W, 1), np.float32)
        img = lerp(img, col, m)
        img = img + edge[..., None] * 40
    return grain(img, 3)


# ── Bokeh: city lights out of focus ────────────────────────────────────────────────────────────
def bokeh():
    img = ramp(V, [(0, "#050816"), (0.6, "#0f172a"), (1, "#1e1b4b")])
    layer = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = np.random.default_rng(61)
    palette = ["#f59e0b", "#fb7185", "#38bdf8", "#a78bfa", "#fde68a", "#f97316"]
    for _ in range(70):
        x, y = rng.random() * W, (0.4 + rng.random() * 0.65) * H
        r = 26 + rng.random() ** 2 * 110
        c = rgb(palette[int(rng.integers(0, len(palette)))]) * (0.10 + 0.28 * rng.random())
        d.ellipse([x - r, y - r, x + r, y + r], fill=tuple(int(v) for v in c),
                  outline=tuple(int(min(255, v * 1.6)) for v in c), width=2)
    bk = np.asarray(layer.filter(ImageFilter.GaussianBlur(4)), np.float32)
    haze = ramp(np.clip((V - 0.45) * 1.8, 0, 1), [(0, "#000000"), (1, "#3b1d5e")]) * 0.6
    img = img + haze + bk + blur(bk, 45) * 0.5
    return grain(img, 2.5)


# ── Monolith: minimal, one line of light ───────────────────────────────────────────────────────
def monolith():
    img = ramp(V, [(0, "#050506"), (0.6, "#0c0b0f"), (1, "#141218")])
    y0 = 0.64
    line = np.exp(-((V - y0) * H / 1.2) ** 2) * np.exp(-((U - 0.5) / 0.38) ** 2)
    glow = np.exp(-((V - y0) * H / 90) ** 2) * np.exp(-((U - 0.5) / 0.32) ** 2)
    red = rgb("#e11d2e")
    img = img + line[..., None] * rgb("#ffd1d5") * 1.0 + glow[..., None] * red * 0.55
    # the Auxo peak, faint, standing on the line
    peak = Image.new("L", (W, H), 0)
    pd = ImageDraw.Draw(peak)
    cx, base, hgt = W / 2, y0 * H, 230
    pd.line([(cx - hgt * 0.62, base), (cx, base - hgt), (cx + hgt * 0.62, base)], fill=255, width=9, joint="curve")
    pd.line([(cx - 70, base - 50), (cx - 30, base - 95), (cx + 5, base - 62), (cx + 48, base - 118)], fill=255, width=6, joint="curve")
    pd.ellipse([cx - 9, base - hgt - 40, cx + 9, base - hgt - 22], fill=255)
    pk = np.asarray(peak.filter(ImageFilter.GaussianBlur(1)), np.float32) / 255
    img = img + pk[..., None] * (red * 0.35 + 18) + blur(pk[..., None] * red, 20) * 0.5
    return grain(img, 2)


ALL = {"liquid": liquid, "ribbon": ribbon, "hills": hills, "lakeside": lakeside, "orbit": orbit, "circuit": circuit,
       "lowpoly": lowpoly, "waves": waves, "bokeh": bokeh, "monolith": monolith}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for name, fn in ALL.items():
        if want(name):
            save(name, fn())
