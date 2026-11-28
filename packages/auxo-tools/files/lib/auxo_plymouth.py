"""The Plymouth boot splash, made for your accent (no image library needed).

Auxo runs Plymouth from runit stage 1 (etc/runit/core-services/03-auxo-splash.sh), not from the
initramfs: nothing on Void closes an initramfs splash, which is how a splash used to hang a boot.
Stage 1 starts it once the disks are up; 99-auxo-splash-quit.sh closes it at the end of stage 1,
and a watchdog closes it after 25 seconds whatever happens.

  write_theme(accent, root="")    the theme in /usr/share/plymouth/themes/auxo
  write_conf(root="")             /etc/plymouth/plymouthd.conf: Theme=auxo
"""
import os
import shutil
import struct
import zlib

from auxo_accents import ACCENTS, SCENES, DEFAULT, scene_file, hex_to_rgb

THEME = "/usr/share/plymouth/themes/auxo"
SHARE = "/usr/share/auxo/plymouth"
WALLPAPERS = "/usr/share/wallpapers"
CONF = "/etc/plymouth/plymouthd.conf"
FG = (236, 235, 238)
MUTED = (138, 133, 144)


def png(path, w, h, pixel):
    """Write an RGBA PNG; pixel(x, y) → (r, g, b, a)."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        for x in range(w):
            raw += bytes(pixel(x, y))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)


def read_mask(path):
    data = open(path, "rb").read()
    if data[:4] != b"AXMK":
        raise ValueError(f"{path}: not an Auxo mask")
    w, h = struct.unpack(">HH", data[4:8])
    return w, h, zlib.decompress(data[8:])


def mask_png(src, dst, rgb, scale=1):
    w, h, a = read_mask(src)
    png(dst, w * scale, h * scale, lambda x, y: (*rgb, a[(y // scale) * w + x // scale]))


def logo_bits():
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    from auxo_ui import logo_bits as lb
    return lb()


def logo_frames(d, accent, accent2, scale=6):
    """The peak drawn top to bottom: logo-0.png (the first row) … logo-N.png (all of it).
    Returns the number of frames."""
    bits = logo_bits()
    rows, cols = len(bits), len(bits[0])
    top, bot = hex_to_rgb(accent2), hex_to_rgb(accent)
    colour = [tuple(int(a + (b - a) * (r / max(1, rows - 1))) for a, b in zip(top, bot)) for r in range(rows)]
    for k in range(rows):
        def px(x, y, k=k):
            r = y // scale
            if r <= k and bits[r][x // scale]:
                # the newest row glows white for a frame, like it's being printed
                return (*(FG if r == k and k < rows - 1 else colour[r]), 255)
            return (0, 0, 0, 0)
        png(f"{d}/logo-{k}.png", cols * scale, rows * scale, px)
    return rows


def write_theme(accent=DEFAULT, root="", share=None, wallpapers=None):
    """Make the splash for this accent. Returns the theme folder."""
    acc = ACCENTS.get(accent, ACCENTS[DEFAULT])
    a1, a2 = acc
    rgb = hex_to_rgb(a1)
    share = share or root + SHARE
    d = root + THEME
    os.makedirs(d, exist_ok=True)
    n = logo_frames(d, a1, a2)
    script = open(f"{share}/auxo.script").read().replace("LOGO_FRAMES = 19;", f"LOGO_FRAMES = {n};")
    with open(f"{d}/auxo.script", "w") as f:
        f.write(script)
    shutil.copyfile(f"{share}/auxo.plymouth", f"{d}/auxo.plymouth")
    title = SCENES.get(accent, SCENES[DEFAULT])[1].lower()
    mask_png(f"{share}/title.mask", f"{d}/title.png", FG)
    mask_png(f"{share}/gnu.mask", f"{d}/gnu.png", MUTED)
    mask_png(f"{share}/scene-{title}.mask", f"{d}/scene.png", rgb)
    png(f"{d}/bar.png", 4, 4, lambda x, y: (*rgb, 255))
    png(f"{d}/track.png", 4, 4, lambda x, y: (*FG, 70))
    png(f"{d}/star.png", 3, 3, lambda x, y: (*FG, 255 if (x == 1 or y == 1) else 90))
    png(f"{d}/shade.png", 4, 4, lambda x, y: (4, 3, 5, 255))
    size = 220

    def glow(x, y):
        r = ((x - size / 2) ** 2 + (y - size / 2) ** 2) ** 0.5 / (size / 2)
        return (*rgb, int(max(0.0, 1 - r) ** 2.2 * 150))
    png(f"{d}/glow.png", size, size, glow)
    # the scene behind it: your accent's pixel world (any Auxo wallpaper if it's missing)
    walls = wallpapers or root + WALLPAPERS
    src = os.path.join(walls, scene_file(accent))
    if not os.path.exists(src):
        src = next((os.path.join(walls, f) for f in sorted(os.listdir(walls)) if f.endswith(".png")), None) \
            if os.path.isdir(walls) else None
    if src:
        shutil.copyfile(src, f"{d}/bg.png")
    else:
        png(f"{d}/bg.png", 4, 4, lambda x, y: (8, 6, 10, 255))
    return d


def write_conf(root=""):
    path = root + CONF
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("# written by auxo-tweak bootanim (the Auxo boot splash)\n"
                "[Daemon]\nTheme=auxo\nShowDelay=0\nDeviceTimeout=6\n")
    return path
