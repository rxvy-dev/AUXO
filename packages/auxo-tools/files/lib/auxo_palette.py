"""AUXO 5.0 colours: the palette the Auxo Shell (and the apps) paint with.

By default the colours come from your wallpaper (look setting `colors = wallpaper`): the most
vivid colour that covers a real part of the picture becomes the accent, tuned so it stays
readable on Auxo's near-black. With `colors = accent`, your Auxo accent is used instead.

The result is written to ~/.config/auxo/palette.json, which the shell watches: change the
wallpaper and the whole desktop recolours within a second.
"""
import colorsys
import json
import os

from auxo_accents import ACCENTS, DEFAULT, hex_to_rgb

# Auxo 5 is dark and sharp: near-black surfaces with a hint of the accent
SURFACES = {"bg": "#08080a", "bg2": "#111114", "bg3": "#1a191d", "line": "#2a282e",
            "fg": "#ecebee", "muted": "#8a8590", "urgent": "#ff3b4a"}


def _hex(rgb):
    return "#" + "".join(f"{max(0, min(255, int(round(c)))):02x}" for c in rgb)


def _tint(base_hex, accent_hex, amount):
    b, a = hex_to_rgb(base_hex), hex_to_rgb(accent_hex)
    return _hex(tuple(x + (y - x) * amount for x, y in zip(b, a)))


def readable(rgb):
    """The same hue, bright and saturated enough to read on near-black."""
    h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    if s < 0.12:                         # a grey picture: a clean silver accent
        return _hex((214, 214, 222))
    l = min(max(l, 0.52), 0.66)
    s = min(max(s, 0.62), 0.95)
    return _hex(tuple(c * 255 for c in colorsys.hls_to_rgb(h, l, s)))


def from_image(path, size=96):
    """(accent, accent2) picked from an image, or None (no Pillow, unreadable file)."""
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        im = Image.open(path).convert("RGB")
        im.thumbnail((size, size))
        q = im.quantize(colors=12, method=Image.Quantize.MEDIANCUT)
        pal = q.getpalette()
        counts = sorted(q.getcolors(), reverse=True)
    except Exception:
        return None
    total = sum(c for c, _ in counts) or 1
    scored = []
    for count, idx in counts:
        rgb = tuple(pal[idx * 3: idx * 3 + 3])
        h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
        share = count / total
        if share < 0.01:
            continue
        # vivid and not too dark or washed out, and covering a real part of the picture
        score = (s ** 1.2) * (1 - abs(l - 0.5) * 1.4) * (share ** 0.35)
        scored.append((score, rgb, h))
    if not scored:
        return None
    scored.sort(reverse=True)
    first = scored[0]
    # the second colour: the best one with a clearly different hue, else a shifted first hue
    second = next((s for s in scored[1:] if min(abs(s[2] - first[2]), 1 - abs(s[2] - first[2])) > 0.08), None)
    a = readable(first[1])
    if second:
        b = readable(second[1])
    else:
        h, l, s = colorsys.rgb_to_hls(*(c / 255 for c in hex_to_rgb(a)))
        b = _hex(tuple(c * 255 for c in colorsys.hls_to_rgb((h + 0.08) % 1, l * 0.8, s)))
    return a, b


def nearest_accent(hex_color):
    """The predefined Auxo accent closest in hue (for things that only know accent names)."""
    h0, _l0, s0 = colorsys.rgb_to_hls(*(c / 255 for c in hex_to_rgb(hex_color)))
    if s0 < 0.12:
        return "mono"
    best, dist = DEFAULT, 9.0
    for name, (a, _b) in ACCENTS.items():
        if name == "mono":
            continue
        h, _l, _s = colorsys.rgb_to_hls(*(c / 255 for c in hex_to_rgb(a)))
        d = min(abs(h - h0), 1 - abs(h - h0))
        if d < dist:
            best, dist = name, d
    return best


def build(accent, look=None, wallpaper=None):
    """The full shell palette (dict)."""
    look = look or {}
    a, b = ACCENTS.get(accent, ACCENTS[DEFAULT])
    source = "accent"
    if look.get("colors", "wallpaper") == "wallpaper" and wallpaper and os.path.exists(wallpaper):
        picked = from_image(wallpaper)
        if picked:
            a, b = picked
            source = "wallpaper"
    p = dict(SURFACES)
    p["bg2"] = _tint(p["bg2"], a, 0.04)
    p["bg3"] = _tint(p["bg3"], a, 0.06)
    p["line"] = _tint(p["line"], a, 0.18)
    r, g, bl = hex_to_rgb(a)
    p.update({"accent": a, "accent2": b, "accentFg": "#08080a" if (0.299 * r + 0.587 * g + 0.114 * bl) > 110 else "#ffffff",
              "source": source, "accentName": accent, "wallpaper": wallpaper or "",
              # an Auxo pixel scene (Bloodmoon, the moods): the shell can bring its sky to life
              "scene": bool(wallpaper) and os.path.basename(os.path.realpath(wallpaper)).startswith(("auxo-bloodmoon", "auxo-mood-", "auxo-occasion-")),
              "font": look.get("ui_font", "Inter"), "mono": look.get("mono_font", "Departure Mono"),
              "shellStyle": look.get("shell", "rounded"),
              "animations": look.get("animations", "calm") != "off",
              "motion": look.get("animations") if look.get("animations") in ("calm", "snappy") else "calm",
              "blur": look.get("blur", "on") == "on",
              "glass": _glass(look)})
    return p


def _glass(look):
    import auxo_look
    return auxo_look.glass(look or {})


def write(home, accent, look=None, wallpaper=None, write_file=None):
    p = build(accent, look, wallpaper)
    text = json.dumps(p, indent=2) + "\n"
    path = f"{home}/.config/auxo/palette.json"
    if write_file:
        write_file(path, text)
    else:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
    return p
