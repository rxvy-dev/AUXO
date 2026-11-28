#!/usr/bin/env python3
"""The Plymouth boot splash's lettering: "AUXO" and each scene's name ("B L O O D M O O N") in the
Pixelify pixel font, saved as small alpha masks. auxo-tweak colours them in your accent on the
installed system (lib/auxo_plymouth.py), so no image library is needed there.

  python3 branding/gen-plymouth.py         → packages/auxo-tools/files/share/auxo/plymouth/*.mask

Mask format: b"AXMK", width and height (2 bytes each, big-endian), then zlib(alpha bytes).
"""
import os
import struct
import sys
import zlib

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "..", "packages", "auxo-tools", "files")
sys.path.insert(0, os.path.join(PKG, "lib"))
from auxo_accents import SCENES  # noqa: E402

OUT = os.path.join(PKG, "share", "auxo", "plymouth")
FONTS = os.path.join(PKG, "share", "fonts", "auxo")


def mask(text, font, size, spacing=0, pad=4):
    f = ImageFont.truetype(os.path.join(FONTS, font), size)
    widths = [f.getbbox(ch)[2] - f.getbbox(ch)[0] if ch != " " else size // 3 for ch in text]
    w = sum(widths) + spacing * (len(text) - 1) + pad * 2
    asc, desc = f.getmetrics()
    h = asc + desc + pad * 2
    im = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(im)
    x = pad
    for ch, cw in zip(text, widths):
        if ch != " ":
            d.text((x - f.getbbox(ch)[0], pad), ch, font=f, fill=255)
        x += cw + spacing
    # hard pixel edges, like the rest of Auxo
    im = im.point(lambda v: 255 if v >= 110 else 0)
    box = im.getbbox() or (0, 0, w, h)
    im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(w, box[2] + pad), min(h, box[3] + pad)))
    return im


def save(im, name):
    data = b"AXMK" + struct.pack(">HH", im.width, im.height) + zlib.compress(im.tobytes(), 9)
    with open(os.path.join(OUT, name), "wb") as fh:
        fh.write(data)


def main():
    os.makedirs(OUT, exist_ok=True)
    save(mask("AUXO", "PixelifySans-Bold.ttf", 72, spacing=10), "title.mask")
    save(mask("GNU/LINUX", "PixelifySans-Medium.ttf", 20, spacing=6), "gnu.mask")
    for _mood, title, _desc in SCENES.values():
        save(mask(" ".join(title.upper()), "PixelifySans-Medium.ttf", 26, spacing=2), f"scene-{title.lower()}.mask")
    print(f"{len(os.listdir(OUT))} masks in {OUT}")


if __name__ == "__main__":
    main()
