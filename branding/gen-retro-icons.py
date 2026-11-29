#!/usr/bin/env python3
"""Auxo-Retro: a pixel icon theme in 16 colours, for the retro layout. Drawn here, pixel by pixel
(no one else's icons), at 32×32; 16×16 and 64×64 are made from them.

  python3 branding/gen-retro-icons.py [--preview FILE]  → packages/auxo-tools/files/share/icons/Auxo-Retro/

Anything without a retro icon falls back to the normal Auxo icons (Inherits=Papirus-Dark).
"""
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "../packages/auxo-tools/files/share/icons/Auxo-Retro")

# the 16 colours
K, MAROON, GREEN, OLIVE, NAVY, PURPLE, TEAL, SILVER = "#000000", "#800000", "#008000", "#808000", "#000080", "#800080", "#008080", "#c0c0c0"
GREY, RED, LIME, YELLOW, BLUE, FUCHSIA, AQUA, WHITE = "#808080", "#ff0000", "#00ff00", "#ffff00", "#0000ff", "#ff00ff", "#00ffff", "#ffffff"


def new():
    im = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def box(d, x0, y0, x1, y1, fill, line=K):
    d.rectangle((x0, y0, x1, y1), fill=fill, outline=line)


def bevel(d, x0, y0, x1, y1, face=SILVER):
    d.rectangle((x0, y0, x1, y1), fill=face)
    d.line((x0, y0, x1, y0), fill=WHITE)
    d.line((x0, y0, x0, y1), fill=WHITE)
    d.line((x0, y1, x1, y1), fill=K)
    d.line((x1, y0, x1, y1), fill=K)
    d.line((x0 + 1, y1 - 1, x1 - 1, y1 - 1), fill=GREY)
    d.line((x1 - 1, y0 + 1, x1 - 1, y1 - 1), fill=GREY)


def window(d, x0, y0, x1, y1, body=WHITE, title=NAVY):
    box(d, x0, y0, x1, y1, body)
    d.rectangle((x0 + 1, y0 + 1, x1 - 1, y0 + 4), fill=title)
    d.rectangle((x1 - 4, y0 + 2, x1 - 2, y0 + 3), fill=SILVER)


def folder(d, fill=YELLOW, dark=OLIVE, y=7):
    d.polygon([(2, y), (11, y), (13, y + 3), (29, y + 3), (29, 27), (2, 27)], fill=dark, outline=K)
    d.polygon([(2, y + 7), (29, y + 7), (29, 27), (2, 27)], fill=fill, outline=K)
    d.line((3, y + 8, 28, y + 8), fill=WHITE)


def page(d, x0=7, y0=3, x1=25, y1=29, fold=True):
    d.polygon([(x0, y0), (x1 - 5, y0), (x1, y0 + 5), (x1, y1), (x0, y1)], fill=WHITE, outline=K)
    if fold:
        d.polygon([(x1 - 5, y0), (x1 - 5, y0 + 5), (x1, y0 + 5)], fill=SILVER, outline=K)


def i_computer():
    im, d = new()
    bevel(d, 3, 3, 28, 21, "#d4d0c8")
    box(d, 6, 6, 25, 18, TEAL)
    d.line((8, 8, 12, 8), fill=AQUA)
    d.polygon([(10, 22), (21, 22), (24, 26), (7, 26)], fill="#d4d0c8", outline=K)
    bevel(d, 4, 26, 27, 29, "#d4d0c8")
    d.point((24, 19), fill=LIME)
    return im


def i_folder():
    im, d = new()
    folder(d)
    return im


def i_home():
    im, d = new()
    folder(d)
    d.polygon([(15, 13), (21, 18), (9, 18)], fill=MAROON, outline=K)
    box(d, 10, 18, 20, 24, WHITE)
    box(d, 14, 20, 16, 24, MAROON)
    return im


def emblem_folder(draw):
    def f():
        im, d = new()
        folder(d)
        draw(d)
        return im
    return f


def i_files():
    im, d = new()
    window(d, 1, 2, 30, 29, SILVER)
    d.polygon([(4, 10), (10, 10), (11, 12), (17, 12), (17, 20), (4, 20)], fill=YELLOW, outline=K)
    d.polygon([(15, 14), (21, 14), (22, 16), (27, 16), (27, 26), (15, 26)], fill=YELLOW, outline=K)
    return im


def i_terminal():
    im, d = new()
    window(d, 1, 3, 30, 28, K)
    d.rectangle((2, 8, 29, 27), fill=K)
    for x, y in ((4, 11), (5, 12), (6, 13), (5, 14), (4, 15)):
        d.point((x, y), fill=SILVER)
    d.line((8, 15, 12, 15), fill=SILVER)
    d.rectangle((14, 14, 16, 15), fill=LIME)
    d.line((4, 19, 18, 19), fill=GREY)
    d.line((4, 22, 13, 22), fill=GREY)
    return im


def i_browser():
    im, d = new()
    d.ellipse((3, 3, 28, 28), fill=BLUE, outline=NAVY)
    d.polygon([(9, 7), (15, 6), (17, 10), (13, 14), (14, 19), (10, 20), (7, 14), (6, 10)], fill=GREEN)
    d.polygon([(19, 15), (25, 14), (25, 20), (21, 25), (18, 21)], fill=GREEN)
    d.arc((3, 3, 28, 28), 200, 300, fill=AQUA)
    d.point((11, 9), fill=LIME)
    d.point((21, 17), fill=LIME)
    return im


def i_settings():
    im, d = new()
    c, r = 16, 11
    import math
    pts = []
    for k in range(16):
        a = k * math.pi / 8
        rr = r + (3 if k % 2 == 0 else 0)
        pts.append((c + rr * math.cos(a), c + rr * math.sin(a)))
    d.polygon(pts, fill=SILVER, outline=K)
    d.ellipse((9, 9, 23, 23), fill=SILVER, outline=GREY)
    d.ellipse((12, 12, 20, 20), fill=GREY, outline=K)
    d.ellipse((14, 14, 18, 18), fill=WHITE, outline=K)
    return im


def i_store():
    im, d = new()
    d.polygon([(4, 11), (16, 6), (28, 11), (16, 16)], fill="#d8a060", outline=K)
    d.polygon([(4, 11), (16, 16), (16, 29), (4, 24)], fill="#b07838", outline=K)
    d.polygon([(28, 11), (16, 16), (16, 29), (28, 24)], fill="#8c5a28", outline=K)
    d.line((10, 8, 22, 13), fill=WHITE)
    d.line((22, 13, 22, 17), fill=WHITE)
    return im


def i_texteditor():
    im, d = new()
    page(d, 6, 4, 26, 29, fold=False)
    d.rectangle((6, 4, 26, 7), fill=BLUE, outline=K)
    for x in range(8, 26, 3):
        d.point((x, 3), fill=K)
        d.point((x, 4), fill=SILVER)
    for y in range(11, 27, 3):
        d.line((9, y, 23 if y % 2 else 19, y), fill=GREY)
    return im


def i_text():
    im, d = new()
    page(d)
    for y in range(11, 26, 3):
        d.line((10, y, 22, y), fill=GREY)
    return im


def i_image():
    im, d = new()
    box(d, 2, 5, 29, 26, "#c8a050")
    box(d, 5, 8, 26, 23, AQUA)
    d.polygon([(5, 23), (13, 12), (16, 16), (19, 13), (26, 23)], fill=GREEN, outline=K)
    d.polygon([(11, 15), (13, 12), (15, 15)], fill=WHITE)
    d.ellipse((20, 9, 24, 13), fill=YELLOW)
    return im


def i_audio():
    im, d = new()
    d.ellipse((4, 4, 28, 28), fill=SILVER, outline=K)
    d.ellipse((13, 13, 19, 19), fill=WHITE, outline=K)
    d.arc((7, 7, 25, 25), 200, 250, fill=WHITE)
    d.line((22, 3, 22, 14), fill=K, width=2)
    d.ellipse((17, 12, 22, 16), fill=K)
    d.line((22, 3, 27, 6), fill=K, width=2)
    return im


def i_video():
    im, d = new()
    box(d, 2, 6, 29, 25, K)
    for x in range(4, 29, 4):
        d.rectangle((x, 7, x + 1, 8), fill=WHITE)
        d.rectangle((x, 23, x + 1, 24), fill=WHITE)
    box(d, 5, 10, 14, 21, TEAL)
    box(d, 17, 10, 26, 21, PURPLE)
    return im


def i_trash(full=False):
    def f():
        im, d = new()
        d.polygon([(7, 9), (25, 9), (23, 29), (9, 29)], fill=SILVER, outline=K)
        for x in (11, 14, 17, 20):
            d.line((x, 11, x + (1 if x > 15 else 0), 27), fill=GREY)
        box(d, 5, 6, 27, 9, SILVER)
        if full:
            d.polygon([(9, 7), (14, 2), (17, 6)], fill=WHITE, outline=K)
            d.polygon([(16, 6), (22, 1), (25, 5)], fill=YELLOW, outline=K)
        return im
    return f


def i_network():
    im, d = new()
    for x0 in (1, 17):
        bevel(d, x0, 4, x0 + 13, 14, "#d4d0c8")
        box(d, x0 + 2, 6, x0 + 11, 12, TEAL)
        bevel(d, x0 + 2, 15, x0 + 11, 17, "#d4d0c8")
    d.line((7, 18, 7, 24), fill=K)
    d.line((24, 18, 24, 24), fill=K)
    d.line((7, 24, 24, 24), fill=K)
    d.rectangle((14, 22, 17, 26), fill=YELLOW, outline=K)
    return im


def i_code():
    im, d = new()
    window(d, 1, 3, 30, 28, "#101018")
    rows = [(4, 10, 12, FUCHSIA), (6, 13, 20, AQUA), (6, 16, 16, YELLOW), (8, 19, 24, LIME), (6, 22, 14, AQUA),
            (4, 25, 8, FUCHSIA)]
    for x0, y, x1, col in rows:
        d.line((x0, y, x1, y), fill=col)
    return im


def i_calc():
    im, d = new()
    bevel(d, 6, 2, 25, 29, SILVER)
    box(d, 8, 4, 23, 9, "#90b090")
    for r in range(4):
        for c in range(4):
            x, y = 8 + c * 4, 12 + r * 4
            d.rectangle((x, y, x + 2, y + 2), fill=RED if (c == 3 and r == 3) else WHITE, outline=K)
    return im


def i_help():
    im, d = new()
    d.polygon([(5, 4), (24, 4), (27, 7), (27, 28), (8, 28), (5, 25)], fill=YELLOW, outline=K)
    d.line((8, 28, 8, 7), fill=OLIVE)
    d.line((5, 4, 8, 7), fill=K)
    d.line((8, 7, 27, 7), fill=K)
    # a ?
    d.arc((12, 10, 22, 19), 180, 30, fill=NAVY, width=2)
    d.line((18, 18, 17, 21), fill=NAVY, width=2)
    d.rectangle((16, 23, 18, 25), fill=NAVY)
    return im


def i_app():
    im, d = new()
    window(d, 2, 4, 29, 27, WHITE)
    d.rectangle((3, 9, 28, 10), fill=SILVER)
    return im


def i_disk():
    im, d = new()
    bevel(d, 2, 10, 29, 22, SILVER)
    d.line((5, 14, 20, 14), fill=GREY)
    d.line((5, 17, 20, 17), fill=GREY)
    d.rectangle((24, 15, 26, 16), fill=LIME)
    return im


def i_shutdown():
    im, d = new()
    d.ellipse((3, 3, 28, 28), fill=MAROON, outline=K)
    d.arc((9, 9, 22, 22), 300, 240, fill=WHITE, width=2)
    d.line((15, 6, 15, 15), fill=WHITE, width=2)
    return im


def i_search():
    im, d = new()
    d.ellipse((3, 3, 19, 19), fill=AQUA, outline=K)
    d.ellipse((5, 5, 17, 17), outline=SILVER)
    d.arc((6, 6, 16, 16), 190, 260, fill=WHITE)
    d.line((17, 17, 27, 27), fill=K, width=4)
    d.line((18, 18, 26, 26), fill=MAROON, width=2)
    return im


def i_games():
    im, d = new()
    d.ellipse((5, 20, 27, 29), fill=K)
    d.rectangle((6, 22, 26, 25), fill=GREY, outline=K)
    d.line((16, 6, 16, 22), fill=K, width=3)
    d.ellipse((12, 2, 20, 10), fill=RED, outline=K)
    d.point((14, 4), fill=WHITE)
    d.rectangle((20, 21, 22, 22), fill=RED)
    return im


def i_mail():
    im, d = new()
    box(d, 2, 7, 29, 25, WHITE)
    d.line((2, 7, 15, 17), fill=K)
    d.line((29, 7, 16, 17), fill=K)
    d.rectangle((23, 9, 27, 13), fill=RED, outline=K)
    return im


def i_auxo():
    """The Auxo peak, for the Auxo apps that have no other picture (welcome, fetch)."""
    im, d = new()
    d.polygon([(16, 4), (29, 28), (3, 28)], fill=K)
    d.polygon([(16, 8), (25, 26), (7, 26)], fill=MAROON)
    d.line((10, 24, 14, 19, 17, 21, 21, 16), fill=RED)
    d.point((16, 4), fill=RED)
    return im


def emb_docs(d):
    page(d, 13, 12, 24, 25, fold=False)


def emb_down(d):
    d.polygon([(12, 16), (20, 16), (20, 20), (23, 20), (16, 26), (9, 20), (12, 20)], fill=GREEN, outline=K)


def emb_pics(d):
    box(d, 11, 16, 23, 25, AQUA)
    d.polygon([(11, 25), (16, 19), (23, 25)], fill=GREEN)


def emb_music(d):
    d.line((19, 15, 19, 23), fill=K, width=2)
    d.ellipse((14, 21, 19, 25), fill=K)


def emb_video(d):
    box(d, 11, 16, 23, 25, K)
    d.polygon([(15, 18), (20, 20), (15, 23)], fill=WHITE)


ICONS = {
    "computer": i_computer, "folder": i_folder, "inode-directory": i_folder, "user-home": i_home,
    "folder-home": i_home, "folder-documents": emblem_folder(emb_docs), "folder-download": emblem_folder(emb_down),
    "folder-pictures": emblem_folder(emb_pics), "folder-music": emblem_folder(emb_music),
    "folder-videos": emblem_folder(emb_video),
    "system-file-manager": i_files, "auxo-files": i_files, "org.gnome.Nautilus": i_files, "thunar": i_files,
    "utilities-terminal": i_terminal, "kitty": i_terminal, "foot": i_terminal, "Alacritty": i_terminal,
    "org.wezfurlong.wezterm": i_terminal, "interstellar": i_terminal,
    "web-browser": i_browser, "firefox": i_browser, "auxo-browser": i_browser, "chromium": i_browser,
    "preferences-system": i_settings, "auxo-settings": i_settings, "preferences-desktop": i_settings,
    "auxo-store": i_store, "system-software-install": i_store, "org.gnome.Software": i_store,
    "accessories-text-editor": i_texteditor, "text-editor": i_texteditor, "org.gnome.TextEditor": i_texteditor,
    "mousepad": i_texteditor, "text-x-generic": i_text,
    "image-x-generic": i_image, "org.gnome.Loupe": i_image, "eog": i_image,
    "audio-x-generic": i_audio, "multimedia-audio-player": i_audio,
    "video-x-generic": i_video, "mpv": i_video, "vlc": i_video, "multimedia-video-player": i_video,
    "user-trash": i_trash(False), "user-trash-full": i_trash(True),
    "network-wired": i_network, "preferences-system-network": i_network, "network-workgroup": i_network,
    "aether": i_code, "io.github.aether.Editor": i_code, "code-oss": i_code, "accessories-development": i_code,
    "applications-development": i_code, "text-x-script": i_code,
    "accessories-calculator": i_calc, "org.gnome.Calculator": i_calc,
    "help-browser": i_help, "help-contents": i_help,
    "application-x-executable": i_app, "applications-other": i_app,
    "drive-harddisk": i_disk, "system-shutdown": i_shutdown, "system-search": i_search,
    "applications-games": i_games, "input-gaming": i_games, "steam": i_games,
    "mail-client": i_mail, "thunderbird": i_mail, "internet-mail": i_mail,
    "auxo-welcome": i_auxo, "auxo-fetch": i_auxo, "auxo": i_auxo,
}
SIZES = (16, 32, 64)


def wallpaper(path):
    """Teal, with the Auxo peak drawn big in pixels, a shade darker (2560×1440)."""
    w, h, px = 320, 180, 8
    im = Image.new("RGB", (w, h), TEAL)
    d = ImageDraw.Draw(im)
    dark, darker = "#006c6c", "#005a5a"
    d.polygon([(160, 52), (200, 122), (120, 122)], fill=dark)
    d.polygon([(160, 62), (192, 118), (128, 118)], fill=darker)
    d.line((136, 114, 150, 98, 158, 104, 172, 88), fill=dark, width=2)
    d.rectangle((159, 49, 161, 51), fill=dark)
    im.resize((w * px, h * px), Image.NEAREST).save(path, optimize=True)


def main():
    wallpaper(os.path.join(HERE, "../packages/auxo-tools/files/share/wallpapers/auxo-retro.png"))
    made = {}
    for name, fn in ICONS.items():
        made.setdefault(fn, fn())
    for size in SIZES:
        d = os.path.join(OUT, f"{size}x{size}", "apps")
        os.makedirs(d, exist_ok=True)
        first = {}
        for name, fn in ICONS.items():
            path = os.path.join(d, f"{name}.png")
            if os.path.lexists(path):
                os.remove(path)
            if fn in first:                     # the same picture under another name: a link
                os.symlink(first[fn], path)
                continue
            first[fn] = f"{name}.png"
            im = made[fn]
            if size != 32:                      # nearest: stays crisp (no blur)
                im = im.resize((size, size), Image.NEAREST)
            im.save(path, optimize=True)
    dirs = [f"{s}x{s}/apps" for s in SIZES]
    with open(os.path.join(OUT, "index.theme"), "w") as f:
        f.write("[Icon Theme]\nName=Auxo-Retro\nComment=Auxo's 16-colour pixel icons (the retro layout)\n"
                "Inherits=Auxo,Papirus-Dark,Papirus,hicolor\n" + f"Directories={','.join(dirs)}\n")
        for s, dd in zip(SIZES, dirs):
            f.write(f"\n[{dd}]\nSize={s}\nContext=Applications\nType=Fixed\n")
    if "--preview" in sys.argv:
        names = sorted({fn: n for n, fn in ICONS.items()}.values())
        cols = 8
        rows = (len(names) + cols - 1) // cols
        sheet = Image.new("RGBA", (cols * 80, rows * 80), (0, 128, 128, 255))
        for i, n in enumerate(names):
            sheet.alpha_composite(made[ICONS[n]].resize((64, 64), Image.NEAREST), ((i % cols) * 80 + 8, (i // cols) * 80 + 8))
        sheet.save(sys.argv[sys.argv.index("--preview") + 1])
    print(f"{len(ICONS)} icons in", os.path.normpath(OUT))


if __name__ == "__main__":
    main()
