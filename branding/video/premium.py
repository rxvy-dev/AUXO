"""Auxo's calm promo (1080×1920, 30 fps): real screens, slow camera, clean type, soft crossfades.

  python3 premium.py OUT.mp4 ASSETS [--still T,T,…]

One timeline, drawn frame by frame and encoded in chunks (crossfades live inside the frames, so the
chunks join with -c copy). --still writes those moments as JPEGs instead, to check them first.

ASSETS holds: auxo-logo-obsidian.jpg, auxo-logo-glass.jpg, auxo-logo-web.jpg, crop-s58_launcher.png,
crop-s58_control.png, setup/hello.png, setup/look.png, setup/installing.png, setup/done.png, mark.png
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
INTER = "/usr/share/fonts/opentype/inter"
MONO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "packages", "auxo-tools", "files",
                    "share", "fonts", "auxo", "DepartureMono-Regular.otf")
WHITE = (244, 241, 240)
GREY = (150, 146, 148)
RED = (255, 46, 58)
BG = (6, 5, 6)


def F(weight, size, display=True):
    return ImageFont.truetype(os.path.join(INTER, f"Inter{'Display' if display else ''}-{weight}.otf"), size)


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(t):
    t = clamp(t)
    return t * t * t * (t * (6 * t - 15) + 10)       # smootherstep: no visible start or stop


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 4


def fade(t, a, b):
    """0 before a, 1 after b, smooth between."""
    return smooth((t - a) / (b - a)) if b > a else float(t >= a)


def window(t, t0, t1, fin=0.8, fout=0.8):
    return fade(t, t0, t0 + fin) * (1 - fade(t, t1 - fout, t1))


# ── drawing helpers ──────────────────────────────────────────────────────────────────────────────────
def cover(img, zoom=1.0, fx=0.5, fy=0.5, w=W, h=H):
    """img filling w×h, zoomed by zoom around (fx, fy): a float crop box, so slow moves don't step."""
    iw, ih = img.size
    s = max(w / iw, h / ih) * zoom
    cw, ch = w / s, h / s
    x0 = clamp(fx * iw - cw / 2, 0, iw - cw)
    y0 = clamp(fy * ih - ch / 2, 0, ih - ch)
    return img.resize((w, h), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def card(img, width, radius=26, border=True):
    """A screen as a floating card: rounded, a hairline edge, and a soft shadow. → (RGBA, pad)."""
    h = round(img.height * width / img.width)
    im = img.resize((width, h), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, width - 1, h - 1), radius, fill=255)
    im.putalpha(mask)
    if border:
        ImageDraw.Draw(im).rounded_rectangle((0, 0, width - 1, h - 1), radius, outline=(255, 255, 255, 34), width=2)
    pad = 90
    out = Image.new("RGBA", (width + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    sh = Image.new("L", out.size, 0)
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 24, pad + width, pad + h + 24), radius, fill=190)
    sh = sh.filter(ImageFilter.GaussianBlur(38))
    out.paste(Image.new("RGBA", out.size, (0, 0, 0, 255)), (0, 0), sh)
    out.alpha_composite(im, (pad, pad))
    return out


def place(canvas, layer, cx, cy, scale=1.0, alpha=1.0):
    """layer centred at (cx, cy) (floats), scaled and faded: sub-pixel, so drifting is smooth."""
    if alpha <= 0.002:
        return
    lw, lh = layer.size
    sw, sh = lw * scale, lh * scale
    x0, y0 = cx - sw / 2, cy - sh / 2
    ix, iy = math.floor(x0), math.floor(y0)
    ow, oh = math.ceil(sw) + 2, math.ceil(sh) + 2
    # an affine map from the output box back into the layer handles both the scale and the fraction of a pixel
    a = 1 / scale
    tile = layer.transform((ow, oh), Image.AFFINE, (a, 0, (ix - x0) * a, 0, a, (iy - y0) * a), Image.BICUBIC)
    if alpha < 1:
        r, g, b, al = tile.split()
        tile = Image.merge("RGBA", (r, g, b, al.point(lambda v: round(v * alpha))))
    canvas.alpha_composite(tile, (ix, iy)) if ix >= 0 and iy >= 0 else _paste_clipped(canvas, tile, ix, iy)


def _paste_clipped(canvas, tile, x, y):
    cx0, cy0 = max(0, -x), max(0, -y)
    tile = tile.crop((cx0, cy0, tile.width, tile.height))
    canvas.alpha_composite(tile, (max(0, x), max(0, y)))


def text_layer(lines, width=W):
    """[(text, font, colour, gap_after)] → one RGBA strip, centred lines; tracking tightened a touch."""
    hs = []
    for txt, f, _c, gap in lines:
        a, d = f.getmetrics()
        hs.append(a + d + gap)
    out = Image.new("RGBA", (width, sum(hs) + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    y = 0
    for (txt, f, c, _gap), h in zip(lines, hs):
        tw = d.textlength(txt, font=f)
        d.text(((width - tw) / 2, y), txt, font=f, fill=c)
        y += h
    return out


def titles(canvas, layer, cy, t, t0, t1, rise=26):
    """A title that rises a little as it fades in, and settles; fades out at t1."""
    a = window(t, t0, t1, 0.9, 0.7)
    if a <= 0:
        return
    dy = (1 - ease_out((t - t0) / 1.2)) * rise
    place(canvas, layer, W / 2, cy + dy, 1.0, a)


def grade(rgb, vignette):
    """Film-ish finish: a soft vignette and a breath of grain (it also keeps dark gradients from banding)."""
    a = np.asarray(rgb, dtype=np.float32)
    a *= vignette
    a += np.random.default_rng().normal(0, 2.2, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def make_vignette():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W * 0.62)) ** 2 + ((y - H / 2) / (H * 0.62)) ** 2)
    return (1 - 0.55 * np.clip(r - 0.35, 0, 1) ** 1.6)[..., None]


# ── the film ─────────────────────────────────────────────────────────────────────────────────────────
class Film:
    # scene times (s): each scene overlaps the next by XF for a crossfade
    XF = 0.9
    T = {"open": (0.0, 5.6), "install": (4.7, 12.6), "yours": (11.7, 18.6), "walls": (17.7, 24.4),
         "proof": (23.5, 30.2), "end": (29.3, 36.0)}
    LENGTH = 36.0

    def __init__(self, A):
        def img(n):
            return Image.open(os.path.join(A, n)).convert("RGB")
        self.obsidian = img("auxo-logo-obsidian.jpg")
        self.glass = img("auxo-logo-glass.jpg")
        self.web = img("auxo-logo-web.jpg").resize((2880, 1620), Image.LANCZOS)
        self.setup = [img(f"setup/{n}.png") for n in ("hello", "look", "installing", "done")]
        self.setup_cards = [card(s, 1000, 22) for s in self.setup]
        self.setup_bg = cover(self.setup[1], 1.0, 0.27, 0.5).filter(ImageFilter.GaussianBlur(60))
        self.launcher = card(img("crop-s58_launcher.png"), 900, 30)
        self.control = card(img("crop-s58_control.png"), 620, 30)
        self.glass_bg = cover(self.glass, 1.0, 0.5, 0.5).filter(ImageFilter.GaussianBlur(70))
        mark = Image.open(os.path.join(A, "mark.png")).convert("RGBA")
        self.mark = mark.resize((300, round(mark.height * 300 / mark.width)), Image.LANCZOS)
        self.vig = make_vignette()
        hl, sub = F("SemiBold", 92), F("Regular", 44, display=False)
        small = F("Medium", 34, display=False)
        self.t_open = text_layer([("Auxo", F("SemiBold", 150), WHITE, 18),
                                  ("Linux, made yours.", F("Regular", 52, display=False), GREY, 0)])
        self.t_install = text_layer([("Installs in", hl, WHITE, 0), ("five minutes.", hl, WHITE, 26),
                                     ("No terminal. Just a few choices.", sub, GREY, 0)])
        self.t_yours = text_layer([("Every detail,", hl, WHITE, 0), ("yours.", hl, WHITE, 26),
                                   ("Themes, fonts and wallpapers in one place.", sub, GREY, 0)])
        self.t_walls = text_layer([("Wallpapers rendered in 3D.", F("SemiBold", 64), WHITE, 14),
                                   ("Recoloured to match every theme.", sub, GREY, 0)])
        self.t_proof = text_layer([("Built in the open.", hl, WHITE, 0), ("Tested every build.", hl, WHITE, 0)])
        mono = ImageFont.truetype(MONO, 40)
        self.proof_rows = [text_layer([(s, F("Regular", 40, display=False), WHITE, 0)], 900) for s in
                           ("Every ISO built from source in public CI",
                            "600+ automated tests",
                            "Boot-tested in a VM before release",
                            "Linted and security-scanned")]
        self.tick = Image.new("RGBA", (40, 40), (0, 0, 0, 0))
        ImageDraw.Draw(self.tick).line([(6, 21), (16, 31), (34, 9)], fill=RED, width=5, joint="curve")
        self.mono = mono
        self.t_end = text_layer([("auxolinux.com", F("Medium", 64), WHITE, 16),
                                 ("Free and open source.", small, GREY, 0)])

    # each scene draws onto its own canvas; frame() blends overlapping scenes
    def s_open(self, t):
        c = Image.new("RGBA", (W, H), BG + (255,))
        z = 1.34 - 0.12 * smooth(t / 5.6)
        bg = cover(self.obsidian, z, 0.5, 0.47).convert("RGBA")
        c.alpha_composite(Image.blend(Image.new("RGBA", (W, H), BG + (255,)), bg, fade(t, 0.1, 1.8)))
        titles(c, self.t_open, 1330, t, 1.5, 99)
        return c

    def s_install(self, t):
        c = self.setup_bg.copy().convert("RGBA")
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 150)))
        titles(c, self.t_install, 330, t, 0.6, 99)
        # the screens dissolve one into the next as the card slowly comes forward
        s = 1.0 + 0.035 * smooth(t / 7.9)
        y = 1120 - 18 * smooth(t / 7.9)
        a0 = fade(t, 0.2, 1.2)
        marks = [0.0, 2.1, 4.0, 5.9]
        for i, card_ in enumerate(self.setup_cards):
            # each screen dissolves in over the one before (which it covers exactly)
            a = a0 * (fade(t, marks[i], marks[i] + 0.7) if i else 1.0)
            if a > 0:
                place(c, card_, W / 2, y, s, a)
        return c

    def s_yours(self, t):
        c = self.glass_bg.copy().convert("RGBA")
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 140)))
        titles(c, self.t_yours, 330, t, 0.6, 99)
        k = smooth(t / 6.9)
        a1 = fade(t, 0.4, 1.4)
        place(c, self.launcher, W / 2 - 20, 1080 + 50 * (1 - ease_out((t - 0.4) / 1.6)) - 16 * k, 1.0 + 0.02 * k, a1)
        a2 = fade(t, 1.6, 2.6)
        place(c, self.control, W / 2 + 230, 1420 + 60 * (1 - ease_out((t - 1.6) / 1.6)) - 30 * k, 1.0 + 0.03 * k, a2)
        return c

    def s_walls(self, t):
        # two renders, each a slow sideways drift, dissolving into each other
        c = Image.new("RGBA", (W, H), BG + (255,))
        k = t / 6.7
        a = cover(self.glass, 1.08, 0.40 + 0.20 * smooth(k * 1.6), 0.5).convert("RGBA")
        b = cover(self.web, 1.05, 0.62 + 0.14 * smooth(k), 0.5).convert("RGBA")
        c.alpha_composite(Image.blend(a, b, fade(t, 3.0, 4.0)))
        shade = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        g = np.zeros((H, W, 4), np.uint8)
        g[..., 3] = (np.clip((np.arange(H) - H * 0.58) / (H * 0.42), 0, 1) ** 1.4 * 200).astype(np.uint8)[:, None]
        shade = Image.fromarray(g, "RGBA")
        c.alpha_composite(shade)
        titles(c, self.t_walls, 1500, t, 0.8, 99)
        return c

    def s_proof(self, t):
        c = Image.new("RGBA", (W, H), (9, 7, 8, 255))
        glow = np.zeros((H, W, 4), np.uint8)
        y, x = np.mgrid[0:H:4, 0:W:4]
        r = np.sqrt(((x - W / 2) / 900) ** 2 + ((y - 1500) / 700) ** 2)
        small = np.clip(1 - r, 0, 1) ** 2 * 70
        glow[..., 0] = 255
        glow[..., 1] = 30
        glow[..., 2] = 40
        glow[..., 3] = np.kron(small, np.ones((4, 4)))[:H, :W].astype(np.uint8)
        c.alpha_composite(Image.fromarray(glow, "RGBA"))
        titles(c, self.t_proof, 520, t, 0.5, 99)
        for i, row in enumerate(self.proof_rows):
            t0 = 1.6 + 0.55 * i
            a = fade(t, t0, t0 + 0.7)
            dy = (1 - ease_out((t - t0) / 1.0)) * 18
            yy = 930 + i * 110 + dy
            place(c, self.tick, 150, yy + 22, 1.0, a)
            place(c, row, 190 + 450, yy + row.height / 2 - 4, 1.0, a)
        return c

    def s_end(self, t):
        c = Image.new("RGBA", (W, H), BG + (255,))
        # the command, typed at an even pace, then the mark
        cmd = "sudo auxo-update -y"
        n = int(clamp((t - 0.7) / 1.5) * len(cmd))
        term = Image.new("RGBA", (W, 120), (0, 0, 0, 0))
        d = ImageDraw.Draw(term)
        x0 = (W - d.textlength("$ " + cmd, font=self.mono)) / 2
        d.text((x0, 30), "$ ", font=self.mono, fill=RED)
        d.text((x0 + d.textlength("$ ", font=self.mono), 30), cmd[:n], font=self.mono, fill=WHITE)
        if (t * 2) % 2 < 1.2 and t < 3.4:
            cx = x0 + d.textlength("$ " + cmd[:n], font=self.mono) + 4
            d.rectangle((cx, 34, cx + 20, 74), fill=WHITE)
        a = window(t, 0.2, 3.9, 0.6, 0.6)
        place(c, term, W / 2, 900, 1.0, a)
        cap = text_layer([("Updates in one command.", F("Regular", 40, display=False), GREY, 0)])
        place(c, cap, W / 2, 1010, 1.0, window(t, 0.6, 3.9, 0.8, 0.6))
        k = fade(t, 3.9, 5.0)
        place(c, self.mark, W / 2, 800 - 20 * (1 - ease_out((t - 3.9) / 1.4)), 1.0, k)
        titles(c, self.t_end, 1090, t, 4.4, 99)
        return c

    def frame(self, t):
        out = None
        for name, (t0, t1) in self.T.items():
            if not (t0 <= t < t1 + 1e-6):
                continue
            # a scene fades in over the one before it
            a = 1.0 if name == "open" else fade(t, t0, t0 + self.XF)
            img = getattr(self, "s_" + name)(t - t0)
            out = img if out is None else Image.blend(out, img, a)
        if out is None:
            out = Image.new("RGBA", (W, H), BG + (255,))
        # the very end goes to black
        out = Image.blend(out, Image.new("RGBA", out.size, (0, 0, 0, 255)), fade(t, self.LENGTH - 0.9, self.LENGTH))
        return grade(out.convert("RGB"), self.vig)


def encode(film, path, t0, t1):
    tmp = path + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                          "-tune", "film", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(round(t0 * FPS), round(t1 * FPS)):
        p.stdin.write(film.frame(i / FPS).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit("ffmpeg failed")
    os.replace(tmp, path)


def main():
    out, assets = sys.argv[1], sys.argv[2]
    film = Film(assets)
    if "--still" in sys.argv:
        for s in sys.argv[sys.argv.index("--still") + 1].split(","):
            film.frame(float(s)).save(f"{os.path.splitext(out)[0]}-{float(s):05.2f}.jpg", quality=92)
        return
    work = os.path.join(os.path.dirname(os.path.abspath(out)), "work-premium")
    os.makedirs(work, exist_ok=True)
    cuts = [0, 6, 12, 18, 24, 30, film.LENGTH]
    only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
    files = []
    for i in range(len(cuts) - 1):
        f = os.path.join(work, f"{i:02d}.mp4")
        if only is None or str(i) in only or not os.path.exists(f):
            encode(film, f, cuts[i], cuts[i + 1])
            print("chunk", i, flush=True)
        files.append(f)
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{f}'\n" for f in files)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", out + ".part.mp4"], check=True)
    os.replace(out + ".part.mp4", out)
    print("wrote", out)


if __name__ == "__main__":
    main()
