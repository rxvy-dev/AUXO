#!/usr/bin/env python3
"""Make auxo-fetch's logo and wordmark (lib/auxo_fetch_art.py) from the real logo.

The mark is drawn from the real logo, branding/logo/auxo-logo.png (the peak, the trail, the dot),
the wordmark from branding/logo/auxo-logo-wordmark.png. Each terminal character is 2×2 sub-pixels drawn
with a quadrant block (▘▝▖▗▚▞▛▜▙▟▀▄▌▐█), so a cell can hold two colours: the shape's
colour and the one behind it (the trail over the peak), or the terminal's own background.

Colours aren't stored: each sub-pixel keeps where it sits on the logo's purple → cyan gradient
(0 → 1), and auxo-fetch paints that with your accent's two colours. Edges keep how much of the cell they cover, for soft edges.

  branding/gen-fetch-art.py        rewrite packages/auxo-tools/files/lib/auxo_fetch_art.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = f"{HERE}/packages/auxo-tools/files/lib/auxo_fetch_art.py"
WORDMARK = f"{HERE}/branding/logo/auxo-logo-wordmark.png"
SS = 8                      # samples per sub-pixel, each way

LOGO_PNG = f"{HERE}/branding/logo/auxo-logo.png"
P0, P1 = np.array([0xa7, 0x8b, 0xfa], np.float32), np.array([0x22, 0xd3, 0xee], np.float32)   # its gradient
# one sub-pixel = half a character wide and half a character tall; a character is 1:2, so a
# sub-pixel is 1 wide : 2 tall. A mark ROWS rows tall is then 2×ROWS columns wide (square).
QUAD = {(0, 0, 0, 0): " ", (1, 0, 0, 0): "▘", (0, 1, 0, 0): "▝", (0, 0, 1, 0): "▖", (0, 0, 0, 1): "▗",
        (1, 1, 0, 0): "▀", (0, 0, 1, 1): "▄", (1, 0, 1, 0): "▌", (0, 1, 0, 1): "▐", (1, 0, 0, 1): "▚",
        (0, 1, 1, 0): "▞", (1, 1, 1, 0): "▛", (1, 1, 0, 1): "▜", (1, 0, 1, 1): "▙", (0, 1, 1, 1): "▟",
        (1, 1, 1, 1): "█"}


def mark_samples(rows, pad=12, bold=0.0):
    """Coverage and gradient position at every sample of a mark ROWS characters tall, from the
    real logo (auxo-logo.png): its colours all sit on the purple → cyan line, so each pixel's place
    on the gradient is read straight off its colour."""
    im = np.asarray(Image.open(LOGO_PNG).convert("RGBA")).astype(np.float32)
    a = im[..., 3] / 255
    t = np.clip(((im[..., :3] - P0) @ (P1 - P0)) / ((P1 - P0) @ (P1 - P0)), 0, 1)
    # the dot floats a little above the peak; keep at least ~1.3 sub-pixels of air between them at
    # this size (at small sizes the real gap is thinner than a sub-pixel and they'd merge)
    ink = np.nonzero((a > .5).any(axis=1))[0]
    gap0 = ink[np.argmax(np.diff(ink) > 1)] + 1           # first empty row under the dot
    gap1 = ink[ink > gap0][0]                              # where the peak starts
    side0 = max(np.ptp(np.nonzero(a > .02)[1]), np.ptp(ink)) + 2 * pad
    r_bold = (round(bold * 1024 / (2 * rows)) | 1) if bold else 0
    need = round(1.3 * side0 / (2 * rows)) + r_bold - (gap1 - gap0)
    if need > 0:
        top = np.zeros((need, a.shape[1]), np.float32)
        a = np.vstack([a[:gap0], top, a[gap0:]])
        t = np.vstack([t[:gap0], top, t[gap0:]])
    if bold:                                               # small sizes: thicker strokes, like a small icon
        grow = ImageFilter.MaxFilter(min(r_bold, 61))      # bold × a sub-pixel's height, in logo pixels
        a2 = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(grow)).astype(np.float32) / 255
        t2 = np.asarray(Image.fromarray((t * a * 255).astype(np.uint8)).filter(grow)).astype(np.float32) / 255
        t = np.where(a > .5, t, np.clip(t2 / np.maximum(a2, 1e-3), 0, 1))
        a = a2
    a, t = np.pad(a, 256), np.pad(t, 256)                  # room for the square around the ink
    ys, xs = np.nonzero(a > .02)
    side = max(np.ptp(xs), np.ptp(ys)) + 2 * pad           # a square around the ink
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    box = (round(cx - side / 2), round(cy - side / 2), round(cx + side / 2), round(cy + side / 2))
    cols = 2 * rows
    H, W = 2 * rows * SS, 2 * cols * SS                # sub-pixels are 1 wide : 2 tall → square

    def shrink(x):
        return np.asarray(Image.fromarray(x.astype(np.float32), "F").resize((W, H), Image.BOX, box=box))
    cov = shrink(a)
    tw = shrink(a * t)
    return cov, np.where(cov > 1e-4, tw / np.maximum(cov, 1e-4), 0), rows, cols


def wordmark_samples(rows):
    """The 'auxo' letters of the wordmark, ROWS characters tall (their colour is set by auxo-fetch)."""
    im = Image.open(WORDMARK).convert("RGBA")
    a = np.asarray(im)[..., 3].astype(float) / 255
    a[:, :560] = 0                                     # just the letters, not the mark beside them
    ys, xs = np.nonzero(a > .5)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape
    H = 2 * rows * SS
    W = round(w / h * H / SS) * 2 * SS               # sub-pixels are 1 wide : 2 tall
    big = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).resize((W, H), Image.LANCZOS)).astype(float) / 255
    py = np.mgrid[0:H, 0:W][0].astype(float)
    return big, 1 - (py + .5) / H, rows, W // (2 * SS)


def cells(cov, t, rows, cols):
    """Each character: (glyph, fg t, bg t or -1, strength 0-100), from SS×SS samples per sub-pixel."""
    # per sub-pixel: coverage and the mean t of what covers it
    c = cov.reshape(2 * rows, SS, 2 * cols, SS).mean(axis=(1, 3))
    tw = (cov * t).reshape(2 * rows, SS, 2 * cols, SS).sum(axis=(1, 3))
    n = cov.reshape(2 * rows, SS, 2 * cols, SS).sum(axis=(1, 3))
    st = np.where(n > 0, tw / np.maximum(n, 1e-9), 0)
    out = []
    for r in range(rows):
        line = []
        for k in range(cols):
            cs = [c[2 * r, 2 * k], c[2 * r, 2 * k + 1], c[2 * r + 1, 2 * k], c[2 * r + 1, 2 * k + 1]]
            ts = [st[2 * r, 2 * k], st[2 * r, 2 * k + 1], st[2 * r + 1, 2 * k], st[2 * r + 1, 2 * k + 1]]
            on = tuple(int(x >= .42) for x in cs)
            if not any(on):
                # a sliver: show the most-covered quarter faintly, so thin edges don't break
                i = int(np.argmax(cs))
                if cs[i] >= .3:
                    bits = [0, 0, 0, 0]
                    bits[i] = 1
                    line.append((QUAD[tuple(bits)], round(ts[i] * 100), -1, round(50 + 80 * cs[i])))
                else:
                    line.append((" ", 0, -1, 0))
                continue
            if all(on):
                # every quarter inked: split into the two colours that differ most (trail over peak)
                best = None
                for pat, g in QUAD.items():
                    if not any(pat) or all(pat):
                        continue
                    a_ = [ts[i] for i in range(4) if pat[i]]
                    b_ = [ts[i] for i in range(4) if not pat[i]]
                    err = np.var(a_) * len(a_) + np.var(b_) * len(b_)
                    if best is None or err < best[0]:
                        best = (err, g, np.mean(a_), np.mean(b_))
                if best and abs(best[2] - best[3]) > .06:
                    line.append((best[1], round(best[2] * 100), round(best[3] * 100), 100))
                else:
                    line.append(("█", round(np.mean(ts) * 100), -1, 100))
                continue
            sel = [i for i in range(4) if on[i]]
            strength = np.mean([cs[i] for i in sel])
            line.append((QUAD[on], round(np.mean([ts[i] for i in sel]) * 100), -1,
                         round(min(100, 70 + 45 * strength))))
        out.append(line)
    # trim empty edges, keeping the shape centred
    while out and all(g == " " for g, *_ in out[0]):
        out.pop(0)
    while out and all(g == " " for g, *_ in out[-1]):
        out.pop()
    while all(line[0][0] == " " for line in out) and all(line[-1][0] == " " for line in out):
        out = [line[1:-1] for line in out]
    return out


def dump(name, art, doc):
    glyphs = ["".join(g for g, *_ in line) for line in art]
    data = [[(f, b, s) for _g, f, b, s in line] for line in art]
    return (f"# {doc}\n{name} = {glyphs!r}\n{name}_PAINT = {data!r}\n\n").replace("), (", "),(")


def main():
    parts = ['"""auxo-fetch\'s logo and wordmark, made by branding/gen-fetch-art.py from the real logo.\n\n'
             'NAME holds the characters (plain, for when there\'s no colour); NAME_PAINT, for every character,\n'
             '(fg, bg, strength): where its colour(s) sit on the accent gradient (0-100; bg -1 = the terminal\'s\n'
             'own), and how strongly it\'s inked (100 = fully; less = a soft edge). Don\'t edit: run the script."""\n\n']
    for name, rows, bold in (("MARK_XL", 20, 0), ("MARK_L", 16, 0), ("MARK_M", 12, 0), ("MARK_S", 8, .25)):
        art = cells(*mark_samples(rows, bold=bold))
        parts.append(dump(name, art, f"the Auxo mark, {rows} rows"))
    for name, rows in (("WORD_L", 4), ("WORD_M", 3)):
        art = cells(*wordmark_samples(rows))
        parts.append(dump(name, art, f"the 'auxo' wordmark, {rows} rows"))
    src = "".join(parts).rstrip() + "\n"
    open(OUT, "w").write(src)
    print(f"wrote {OUT} ({len(src) // 1024} KB)")


if __name__ == "__main__":
    main()
