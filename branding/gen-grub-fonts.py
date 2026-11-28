#!/usr/bin/env python3
"""AUXO 5: GRUB fonts in Auxo's pixel type. GRUB only reads its own PF2 bitmap format, and Void's
grub package has no grub-mkfont, so the fonts are made here (with Pillow) and shipped ready-made.

  python3 branding/gen-grub-fonts.py      → packages/auxo-tools/files/share/auxo/grub/auxo-*.pf2

PF2 is a list of sections (4-byte name, 4-byte big-endian length, data): FILE PFF2, NAME, FAMI,
WEIG, SLAN, PTSZ, MAXW, MAXH, ASCE, DESC, CHIX (one 9-byte entry per character, sorted by code
point), DATA (each glyph: width, height, x offset, y offset, advance, then its 1-bit rows packed
without padding).
"""
import os
import struct
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "../packages/auxo-tools/files/share/fonts/auxo")
OUT = os.path.join(HERE, "../packages/auxo-tools/files/share/auxo/grub")
# role → (file, pixel size, family name, weight)
MAKE = {"title": ("PixelifySans-Bold.ttf", 48, "Auxo Pixel", "bold"),
        "menu": ("PixelifySans-Regular.ttf", 24, "Auxo Pixel", "normal"),
        "small": ("DepartureMono-Regular.otf", 16, "Auxo Mono", "normal")}
CHARS = [c for c in range(0x20, 0x7f)] + [0xa0, 0xb7, 0xa9, 0x2014, 0x2190, 0x2191, 0x2192, 0x2193, 0x25b6, 0x2588]


def glyph(font, ch, ascent):
    """(width, height, xoff, yoff, advance, bits) for one character, cropped to its ink."""
    adv = round(font.getlength(ch))
    l, t, r, b = font.getbbox(ch)
    if r <= l or b <= t:                                   # a space: no bitmap, only an advance
        return 0, 0, 0, 0, adv, b""
    w, h = r - l, b - t
    im = Image.new("L", (w, h), 0)
    ImageDraw.Draw(im).text((-l, -t), ch, font=font, fill=255)
    px = im.load()
    bits, acc, n = bytearray(), 0, 0
    for y in range(h):
        for x in range(w):
            acc = (acc << 1) | (1 if px[x, y] >= 128 else 0)
            n += 1
            if n == 8:
                bits.append(acc)
                acc, n = 0, 0
    if n:
        bits.append(acc << (8 - n))
    # GRUB: y offset is from the baseline to the glyph's bottom edge, upwards positive
    return w, h, l, ascent - b, adv, bytes(bits)


def pf2(path, size, family, weight):
    font = ImageFont.truetype(path, size)
    ascent, descent = font.getmetrics()
    chars = [c for c in CHARS if font.getmask(chr(c)).getbbox() or chr(c) in "  "]
    glyphs = {c: glyph(font, chr(c), ascent) for c in chars}
    name = f"{family} {weight.title()} {size}"

    def sec(tag, data):
        return tag + struct.pack(">I", len(data)) + data

    def s(text):
        return text.encode() + b"\0"
    head = (sec(b"FILE", b"PFF2") + sec(b"NAME", s(name)) + sec(b"FAMI", s(family)) + sec(b"WEIG", s(weight))
            + sec(b"SLAN", s("normal")) + sec(b"PTSZ", struct.pack(">H", size))
            + sec(b"MAXW", struct.pack(">H", max(g[0] for g in glyphs.values())))
            + sec(b"MAXH", struct.pack(">H", max(g[1] for g in glyphs.values())))
            + sec(b"ASCE", struct.pack(">H", ascent)) + sec(b"DESC", struct.pack(">H", descent)))
    chix_len = 9 * len(chars)
    data_start = len(head) + 8 + chix_len + 8          # DATA's payload begins after its own 8-byte header
    chix, data = bytearray(), bytearray()
    for c in chars:
        w, h, xo, yo, adv, bits = glyphs[c]
        chix += struct.pack(">IBI", c, 0, data_start + len(data))
        data += struct.pack(">HHhhh", w, h, xo, yo, adv) + bits
    out = head + sec(b"CHIX", bytes(chix)) + b"DATA" + b"\xff\xff\xff\xff" + bytes(data)   # DATA runs to EOF
    with open(path_out(family, weight, size), "wb") as f:
        f.write(out)
    return name, len(chars)


def path_out(family, weight, size):
    return os.path.join(OUT, f"{family.lower().replace(' ', '-')}-{weight}-{size}.pf2")


def main():
    os.makedirs(OUT, exist_ok=True)
    for role, (file, size, family, weight) in MAKE.items():
        name, n = pf2(os.path.join(FONTS, file), size, family, weight)
        print(f"{role:<6} {name}  ({n} characters) → {os.path.relpath(path_out(family, weight, size), os.getcwd())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
