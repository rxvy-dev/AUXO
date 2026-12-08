"""Auxo's TikToks (1080×1920, 30 fps), drawn frame by frame with PIL and cut to the music (128 bpm).

  python3 promo.py update OUT.mp4 ASSETS     the 5.10 update: what's new, cut to the beat
  python3 promo.py chess OUT.mp4 ASSETS      Axo's 3D table, salty, ending with the smash

ASSETS is a folder of the screenshots and renders the scenes use (see the names in each scene), plus
chess/f00000.jpg… (from chesscap.py). Each scene is encoded on its own, then joined and given the music
(music.py). Text stays inside TikTok's safe area (clear of the top bar, the caption and the side buttons).
"""
import math
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
BPM = 128
BEAT = 60 / BPM
BAR = 4 * BEAT
RED = (255, 38, 52)
RED2 = (255, 92, 60)
WHITE = (246, 240, 240)
BG = (10, 7, 8)
FONTS = "/usr/share/fonts/opentype/inter"
MONO = os.path.join(HERE, "..", "..", "packages", "auxo-tools", "files", "share", "fonts", "auxo", "DepartureMono-Regular.otf")


def font(weight, size):
    return ImageFont.truetype(os.path.join(FONTS, f"InterDisplay-{weight}.otf"), size)


def mono(size):
    return ImageFont.truetype(MONO, size)


# ── easing and drawing helpers ─────────────────────────────────────────────────────────────────────
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in_out(t):
    t = clamp(t)
    return 3 * t * t - 2 * t * t * t


def back_out(t):
    t = clamp(t)
    c = 1.7
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


def cover(img, w, h, zoom=1.0, fx=0.5, fy=0.5):
    """img cropped to w×h's shape around (fx, fy) (0–1), zoomed in by zoom, resized to w×h."""
    iw, ih = img.size
    scale = max(w / iw, h / ih) * zoom
    cw, ch = w / scale, h / scale
    x0 = clamp(fx * iw - cw / 2, 0, iw - cw)
    y0 = clamp(fy * ih - ch / 2, 0, ih - ch)
    return img.resize((w, h), Image.BICUBIC, box=(x0, y0, x0 + cw, y0 + ch))


def fit(img, maxw, maxh):
    s = min(maxw / img.width, maxh / img.height)
    return img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)


def rounded(img, r):
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, img.width - 1, img.height - 1), r, fill=255)
    out = img.convert("RGBA")
    out.putalpha(m)
    return out


def shadowed(canvas, img, xy, r=28, blur=40, alpha=170, glow=None):
    """Paste a rounded card with a soft shadow (or a coloured glow)."""
    card = rounded(img, r)
    pad = blur * 2
    sh = Image.new("RGBA", (card.width + 2 * pad, card.height + 2 * pad), (0, 0, 0, 0))
    col = (*glow, alpha) if glow else (0, 0, 0, alpha)
    ImageDraw.Draw(sh).rounded_rectangle((pad, pad + 18, pad + card.width, pad + card.height + 18), r, fill=col)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    canvas.alpha_composite(sh, (int(xy[0] - pad), int(xy[1] - pad)))
    canvas.alpha_composite(card, (int(xy[0]), int(xy[1])))


def text_block(canvas, lines, y, size=86, weight="Black", fill=WHITE, accent=RED, alpha=1.0, dy=0.0, spacing=1.08,
               stroke=0):
    """Centered lines of text; words wrapped in *stars* are red. alpha fades, dy slides it up."""
    if alpha <= 0:
        return
    f = font(weight, size)
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    yy = y + dy
    for line in lines:
        parts = line.split("*")
        widths = [d.textlength(p, font=f) for p in parts]
        x = (W - sum(widths)) / 2
        for i, p in enumerate(parts):
            col = accent if i % 2 else fill
            d.text((x + 3, yy + 5), p, font=f, fill=(0, 0, 0, 160))
            d.text((x, yy), p, font=f, fill=col, stroke_width=stroke, stroke_fill=(0, 0, 0))
            x += widths[i]
        yy += size * spacing
    if alpha < 1:
        a = layer.getchannel("A").point(lambda v: int(v * alpha))
        layer.putalpha(a)
    canvas.alpha_composite(layer)


def pop(t, t0, dur=0.35):
    """0 → 1 with a little overshoot, starting at t0 (for text popping in on a beat)."""
    return back_out((t - t0) / dur)


def vignette(canvas, strength=170):
    """Darken the edges and corners softly (a radial falloff), leaving the middle alone."""
    global _VIG
    key = strength
    if _VIG.get(key) is None:
        import numpy as np
        yy, xx = np.mgrid[0:H // 4, 0:W // 4]
        nx, ny = (xx / (W / 4) - 0.5) * 2, (yy / (H / 4) - 0.5) * 2
        r = np.sqrt(nx ** 2 * 1.0 + ny ** 2 * 0.8)
        a = np.clip((r - 0.55) / 0.75, 0, 1) ** 1.6 * strength
        m = Image.fromarray(a.astype("uint8"), "L").resize((W, H), Image.BILINEAR)
        black = Image.new("RGBA", (W, H), (0, 0, 0, 255))
        black.putalpha(m)
        _VIG[key] = black
    canvas.alpha_composite(_VIG[key])


_VIG = {}


def watermark(canvas, alpha=0.75):
    text_block(canvas, ["auxo linux *5.10*"], H - 300, size=40, weight="Bold", fill=(230, 220, 220), alpha=alpha)


# ── encoding ───────────────────────────────────────────────────────────────────────────────────────
class Scene:
    def __init__(self, name, seconds, draw):
        self.name, self.seconds, self.draw = name, seconds, draw


def encode(scene, path, t0):
    n = round(scene.seconds * FPS)
    tmp = path + ".part.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "veryfast",
                          "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for i in range(n):
        t = i / FPS
        frame = scene.draw(t, t0 + t)
        p.stdin.write(frame.convert("RGB").tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise SystemExit(f"ffmpeg failed on {scene.name}")
    os.replace(tmp, path)


def build(scenes, out, music, work, only=None):
    os.makedirs(work, exist_ok=True)
    files, t0 = [], 0.0
    for i, sc in enumerate(scenes):
        f = os.path.join(work, f"{i:02d}-{sc.name}.mp4")
        if only is None or sc.name in only or not os.path.exists(f):
            encode(sc, f, t0)
            print("scene", sc.name, f"{sc.seconds:.2f}s", flush=True)
        files.append(f)
        t0 += sc.seconds
    lst = os.path.join(work, "list.txt")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{os.path.abspath(f)}'\n" for f in files)
    joined = os.path.join(work, "joined.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined],
                   check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-i", music, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart",
                    out + ".part.mp4"], check=True)
    os.replace(out + ".part.mp4", out)
    print("wrote", out, f"{t0:.2f}s")


# ── the 5.10 update ────────────────────────────────────────────────────────────────────────────────
def update_scenes(A):
    def img(name):
        return Image.open(os.path.join(A, name)).convert("RGB")

    web = img("auxo-logo-web.jpg")
    walls = [(n, img(f"auxo-logo-{n}.jpg")) for n in ("obsidian", "glass", "chrome", "neon", "slate", "bar", "arcade")]
    walls.append(("pixel city", img("auxo-pixel-city.png")))
    blurred = {n: cover(im, W, H, 1.0).filter(ImageFilter.GaussianBlur(28)) for n, im in walls}
    launcher, control, power = img("crop-s58_launcher.png"), img("crop-s58_control.png"), img("crop-s58_power.png")
    menus, fetch_small, icons = img("qt-menus.png"), img("fetch-small.png"), Image.open(os.path.join(A, "appicons.png")).convert("RGB")
    chess = os.path.join(A, "chess")
    desk = img("s58_desk.png")
    desk_bg = cover(desk, W, H, 1.0, 0.5, 0.6).filter(ImageFilter.GaussianBlur(18))

    def base(bg, dim=0.55):
        c = bg.convert("RGBA").copy()
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * dim))))
        return c

    # 0 · intro (2 bars): the website render, pushing in; "new update" then 5.10 EMBER on the drop
    def intro(t, T):
        c = cover(web, W, H, 1.0 + 0.10 * t / (2 * BAR), 0.755, 0.42).convert("RGBA")
        vignette(c, 120)
        text_block(c, ["new update"], 250, 64, "Bold", alpha=ease_out((t - 0.2) / 0.5), dy=30 * (1 - ease_out((t - 0.2) / 0.5)))
        k = pop(t, BAR)
        if t >= BAR:
            text_block(c, ["AUXO LINUX"], 350, 110, "Black", alpha=clamp(k), dy=40 * (1 - clamp(k)))
            k2 = pop(t, BAR + BEAT)
            text_block(c, ["*5.10 EMBER*"], 480, 120, "Black", alpha=clamp(k2), dy=40 * (1 - clamp(k2)))
        return c

    # 1 · the overlay (1 bar)
    def overlay(t, T):
        c = base(blurred["neon"], 0.35)
        text_block(c, ["the *fps + temps*", "overlay works now"], 300, 88, "Black", alpha=clamp(pop(t, 0)))
        panel = Image.new("RGBA", (720, 430), (12, 10, 12, 230))
        d = ImageDraw.Draw(panel)
        f, fb = mono(54), mono(62)
        k = ease_out(t / (BAR * 0.8))
        rows = (("GPU", f"{int(61 * k)}°C", f"{int(72 * k)}%"), ("CPU", f"{int(54 * k)}°C", f"{int(38 * k)}%"),
                ("VRAM", f"{4.1 * k:.1f}G", ""), ("FPS", f"{int(144 * k)}", ""))
        for i, (a, b, cc) in enumerate(rows):
            y = 40 + i * 92
            d.text((50, y), a, font=f, fill=RED)
            d.text((280, y), b, font=fb if a == "FPS" else f, fill=WHITE)
            if cc:
                d.text((520, y), cc, font=f, fill=WHITE)
        y0 = int(820 + 40 * (1 - ease_out(t / 0.4)))
        shadowed(c, panel.convert("RGB"), ((W - 720) // 2, y0), r=30, glow=RED, alpha=120)
        text_block(c, ["steam · proton · gamescope"], 1330, 46, "Bold", fill=(220, 210, 210), alpha=clamp((t - 0.5) / 0.3))
        watermark(c)
        return c

    def showcase(title, shot, maxw, maxh, y):
        def draw(t, T):
            c = base(desk_bg, 0.45)
            text_block(c, title, 300, 88, "Black", alpha=clamp(pop(t, 0)))
            k = ease_out(t / 0.45)
            im = fit(shot, maxw, maxh)
            s = 0.9 + 0.1 * k + 0.03 * t / BAR
            im = im.resize((int(im.width * s), int(im.height * s)), Image.LANCZOS)
            shadowed(c, im, ((W - im.width) // 2, y + 60 * (1 - k)), r=26)
            watermark(c)
            return c
        return draw

    # 5 · themed icons: the rows (your accent, light, mono) one after another
    def iconscene(t, T):
        c = base(desk_bg, 0.55)
        text_block(c, ["app icons match", "*your theme*"], 300, 88, "Black", alpha=clamp(pop(t, 0)))
        rowh = icons.height // 5
        for i in range(4):
            k = ease_out((t - i * BEAT) / 0.3)
            if k <= 0:
                continue
            row = icons.crop((0, i * rowh, icons.width, (i + 1) * rowh))
            row = row.resize((1000, int(1000 * rowh / icons.width)), Image.LANCZOS)
            y = 640 + i * (row.height + 30)
            shadowed(c, row, ((W - row.width) // 2 + 80 * (1 - k), y), r=22)
        watermark(c)
        return c

    def menus_fetch(t, T):
        c = base(desk_bg, 0.55)
        text_block(c, ["nicer menus", "+ a new *auxo-fetch*"], 300, 88, "Black", alpha=clamp(pop(t, 0)))
        k = ease_out(t / 0.45)
        m = fit(menus, 980, 400)
        shadowed(c, m, ((W - m.width) // 2, 620 + 50 * (1 - k)), r=24)
        k2 = ease_out((t - BEAT) / 0.45)
        if k2 > 0:
            fs = fit(fetch_small, 1000, 400)
            shadowed(c, fs, ((W - fs.width) // 2, 1080 + 50 * (1 - k2)), r=24)
        watermark(c)
        return c

    # 7 · wallpapers: a new one on every beat (2 bars)
    def wallpapers(t, T):
        i = min(len(walls) - 1, int(t / BEAT))
        name, im = walls[i]
        lt = t - i * BEAT
        c = cover(im, W, H, 1.06 + 0.05 * lt / BEAT, 0.5, 0.5).convert("RGBA")
        vignette(c, 90)
        text_block(c, ["*new wallpapers*"], 300, 92, "Black")
        text_block(c, [name], 420, 56, "Bold", fill=(235, 228, 228))
        text_block(c, ["free download: github.com/rxvy-dev/AUXO"], 1440, 38, "Bold", fill=(230, 220, 220), alpha=0.9)
        return c

    # 8 · the chess smash, straight from the 3D table (same clock as chesscap.py)
    def chessclip(t, T):
        fi = int(round(T * FPS))
        p = os.path.join(chess, f"f{fi:05d}.jpg")
        fr = Image.open(p).convert("RGB") if os.path.exists(p) else Image.new("RGB", (720, 1280), BG)
        c = cover(fr, W, H, 1.0).convert("RGBA")
        hit = 20.625
        if T >= hit:                                                       # the fists land: a flash and a shake
            fl = clamp(1 - (T - hit) / 0.25)
            if fl > 0:
                c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * fl))))
            sh = int(24 * clamp(1 - (T - hit) / 0.5) * math.sin(T * 90))
            c = c.transform(c.size, Image.AFFINE, (1, 0, sh, 0, 1, sh // 2), Image.BICUBIC)
        text_block(c, ["axo chess is *3D* now"], 200, 80, "Black", alpha=clamp(pop(t, 0)))
        if T >= hit:
            text_block(c, ["*he rage quit*"], 330, 96, "Black", alpha=clamp(pop(T, hit, 0.25)))
        return c

    # 4b · wallpapers follow the theme: the neon logo in a new accent on every half-beat
    themes = [(a, img(f"theme-{a}.jpg")) for a in ("blood", "cyan", "emerald", "violet", "amber", "rose", "mono", "sakura")]
    swatch = {"blood": (225, 29, 46), "cyan": (34, 211, 238), "emerald": (52, 211, 153), "violet": (167, 139, 250),
              "amber": (251, 191, 36), "rose": (251, 113, 133), "mono": (229, 231, 235), "sakura": (249, 168, 212)}

    def themescene(t, T):
        i = min(len(themes) - 1, int(t / (BEAT / 2)))
        name, im = themes[i]
        c = cover(im, W, H, 1.0).filter(ImageFilter.GaussianBlur(30)).convert("RGBA")
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 110)))
        card = im.resize((1000, int(1000 * im.height / im.width)), Image.LANCZOS)
        shadowed(c, card, ((W - 1000) // 2, 700), r=24, glow=swatch[name], alpha=120)
        text_block(c, ["wallpapers follow", "*your theme*"], 330, 92, "Black", accent=swatch[name], alpha=clamp(pop(t, 0)))
        # the theme dots, the current one big
        d = ImageDraw.Draw(c)
        n = len(themes)
        for j, (a, _im) in enumerate(themes):
            x = W // 2 + (j - (n - 1) / 2) * 92
            r = 30 if j == i else 18
            d.ellipse((x - r, 1360 - r, x + r, 1360 + r), fill=swatch[a], outline=(255, 255, 255) if j == i else None, width=4)
        text_block(c, [name], 1420, 54, "Bold", fill=(240, 232, 232))
        return c

    def more(t, T):
        c = base(blurred["obsidian"], 0.3)
        lines = ["+ a new *power menu*", "+ volume popup always shows", "+ *salty axo* (he swears)",
                 "+ board smash physics"]
        text_block(c, ["and more"], 320, 92, "Black", alpha=clamp(pop(t, 0)))
        for i, ln in enumerate(lines):
            k = ease_out((t - 0.15 - i * BEAT * 0.5) / 0.3)
            text_block(c, [ln], 560 + i * 120, 58, "ExtraBold", alpha=k, dy=30 * (1 - k))
        watermark(c)
        return c

    def outro(t, T):
        c = cover(walls[3][1], W, H, 1.08 - 0.05 * t / (2 * BAR), 0.55, 0.45).convert("RGBA")
        c.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 120)))
        cmd = "sudo auxo-update"
        n = int(clamp(t / (BAR * 0.6)) * len(cmd))
        term = Image.new("RGB", (900, 170), (13, 12, 15))
        d = ImageDraw.Draw(term)
        d.text((40, 52), "$ ", font=mono(60), fill=RED)
        d.text((40 + d.textlength("$ ", font=mono(60)), 52), cmd[:n] + ("█" if int(t * 3) % 2 == 0 else " "),
               font=mono(60), fill=WHITE)
        shadowed(c, term, ((W - 900) // 2, 700), r=24, glow=RED, alpha=110)
        k = pop(t, BAR)
        text_block(c, ["update now"], 330, 96, "Black", alpha=clamp(pop(t, 0)))
        if t >= BAR:
            text_block(c, ["*Auxo Linux 5.10 Ember*"], 1000, 68, "Black", alpha=clamp(k))
            text_block(c, ["github.com/rxvy-dev/AUXO"], 1100, 46, "Bold", fill=(235, 228, 228), alpha=clamp(k))
        return c

    return [
        Scene("intro", 2 * BAR, intro),
        Scene("overlay", BAR, overlay),
        Scene("launcher", BAR, showcase(["a new *app launcher*"], launcher, 1000, 900, 560)),
        Scene("control", BAR, showcase(["redesigned", "*quick settings*"], control, 1000, 900, 640)),
        Scene("themes", BAR, themescene),
        Scene("icons", BAR, iconscene),
        Scene("menus", BAR, menus_fetch),
        Scene("walls", 2 * BAR, wallpapers),
        Scene("chess", 3 * BAR, chessclip),
        Scene("more", BAR, more),
        Scene("outro", 2 * BAR, outro),
    ]


# ── Axo's 3D table ─────────────────────────────────────────────────────────────────────────────────
def chess_scenes(A, seconds=30.0):
    chess = os.path.join(A, "chess")
    hit = 20.625
    caps = [   # (from, to, lines, size)
        (0.3, 3.7, ["my linux distro's", "chess bot is *3D* now"], 82),
        (3.75, 7.4, ["he talks trash"], 92),
        (7.5, 11.2, ["takes pieces", "*with his hands*"], 92),
        (11.25, 16.8, ["but then i found", "*the move*"], 92),
        (16.9, hit, ["checkmate."], 100),
        (hit, 26.2, ["*HE RAGE QUIT*"], 110),
        (26.25, 30.1, ["auxo linux *5.10*", "settings → *salty axo*"], 76),          # (the chess-only cut)
    ]

    def draw(t, T):
        fi = int(round(t * FPS))
        p = os.path.join(chess, f"f{fi:05d}.jpg")
        fr = Image.open(p).convert("RGB") if os.path.exists(p) else Image.new("RGB", (720, 1280), BG)
        c = cover(fr, W, H, 1.0).convert("RGBA")
        if t >= hit:
            fl = clamp(1 - (t - hit) / 0.25)
            if fl > 0:
                c.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * fl))))
            sh = int(26 * clamp(1 - (t - hit) / 0.55) * math.sin(t * 90))
            if sh:
                c = c.transform(c.size, Image.AFFINE, (1, 0, sh, 0, 1, sh // 2), Image.BICUBIC)
        for a, b, lines, size in caps:
            if a <= t < b:
                k = clamp(pop(t, a, 0.3))
                fade = clamp((b - t) / 0.12)
                text_block(c, lines, 1460, size, "Black", alpha=min(k, fade), dy=30 * (1 - k), stroke=3)
        return c

    return [Scene("table", seconds, draw)]


def all_scenes(A):
    """One video: what's new, then a whole game with Axo (it ends with the smash), then how to update."""
    up = {sc.name: sc for sc in update_scenes(A)}
    order = ["intro", "overlay", "launcher", "control", "themes", "icons", "menus", "walls"]
    game = chess_scenes(A, 26.25)[0]          # the game, up to just after he sulks (the end card follows)
    return [up[n] for n in order] + [game, up["more"], up["outro"]]


def main():
    kind, out, assets = sys.argv[1], sys.argv[2], sys.argv[3]
    only = set(sys.argv[4].split(",")) if len(sys.argv) > 4 else None
    work = os.path.join(os.path.dirname(os.path.abspath(out)), f"work-{kind}")
    scenes = {"update": update_scenes, "chess": chess_scenes, "all": all_scenes}[kind](assets)
    total = sum(s.seconds for s in scenes)
    music = os.path.join(work, "music.wav")
    os.makedirs(work, exist_ok=True)
    sys.path.insert(0, HERE)
    import music as M
    bars = round(total / BAR)
    # the impact lands with Axo's fists: 20.625 s into the game (and into the update cut's chess clip)
    start = 0.0
    for sc in scenes:
        if sc.name == "table":
            break
        start += sc.seconds
    hit = start + 20.625 if kind == "all" else 20.625
    M.save(music, M.make(bars=bars, drop=2, hits=[hit], seed={"update": 7, "chess": 11, "all": 9}[kind]))
    build(scenes, out, music, work, only)


if __name__ == "__main__":
    main()
