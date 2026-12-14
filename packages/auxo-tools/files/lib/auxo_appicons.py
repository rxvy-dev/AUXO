"""Auxo's own app icons in your theme (5.10).

Every Auxo app icon is the same lit tile (branding/gen-app-icons.py) in two colours, which the SVG
names (data-auxo-top / data-auxo-bottom); every other shade it uses comes from those two. Here each one is redrawn in the look you picked and saved in your own icon folder
(~/.local/share/icons/hicolor), which apps look in before the system's:

  accent  your accent's gradient, the symbol white               (the default)
  light   a white tile, the symbol in your accent                (light mode)
  mono    a dark tile, the symbol in your accent                 (with the Auxo Mono icons)
  pixel   any of those with squarer corners and no shine         (the pixel shell)

  write(home, pal, look, write_file, R)   → files written
  clear(home, R)                          → back to the original icons
"""
import glob
import os
import re

SRC = "/usr/share/icons/hicolor/scalable/apps"
DEST = ".local/share/icons/hicolor/scalable/apps"
MARK = "<!-- auxo-appicons: themed copy -->"


def _mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


def variant(look):
    if look.get("icons") == "mono":
        return "mono"
    if look.get("mode") == "light":
        return "light"
    return "accent"


def shades(top, bottom):
    """Every colour an icon's tile and symbol are drawn with, from its two colours
    (the same sums as branding/gen-app-icons.py)."""
    return {"bg0": _mix(top, "#ffffff", .08), "bg1": _mix(top, bottom, .55), "bg2": bottom,
            "ink1": _mix("#ffffff", top, .16), "soft": _mix("#ffffff", top, .32), "deep": _mix(bottom, "#000000", .38)}


PIXEL_TILE = "M6 16 Q6 6 16 6 H112 Q122 6 122 16 V112 Q122 122 112 122 H16 Q6 122 6 112 Z"


def themed(svg, pal, kind="accent", pixel=False):
    """One icon, redrawn: the tile in your accent (or white / dark with the symbol in your accent)."""
    m = re.search(r'data-auxo-top="(#[0-9a-fA-F]{6})" data-auxo-bottom="(#[0-9a-fA-F]{6})"', svg)
    if not m:
        return svg.replace("<defs>", MARK + "\n  <defs>", 1)
    a, b = pal["accent"], pal.get("accent2", pal["accent"])
    old = shades(m.group(1), m.group(2))
    if kind == "accent":
        new = shades(_mix(a, "#ffffff", 0.04), _mix(b, "#000000", 0.28))
        tile = None
    else:
        new = dict(old, soft=_mix(a, "#ffffff", .45), deep=_mix(b, "#000000", .35), ink1=b)
        tile = ("#ffffff", "#f3f3f6", "#e4e4ea") if kind == "light" else ("#2e2e35", "#222228", "#141417")
    out = svg.replace(m.group(0), 'data-auxo-themed="1"', 1)       # (its own colours are going)
    head, sep, body = out.partition("</defs>")
    for key in ("bg0", "bg1", "bg2", "ink1", "soft", "deep"):        # every place a shade is used
        head = re.sub(re.escape(old[key]), new[key], head, flags=re.I)
        body = re.sub(re.escape(old[key]), new[key], body, flags=re.I)
    if tile:
        head = re.sub(r'(<linearGradient id="bg".*?</linearGradient>)',
                      lambda g: re.sub(r'stop-color="#[0-9a-fA-F]{6}"', lambda _s, it=iter(tile): f'stop-color="{next(it)}"', g.group(1)),
                      head, count=1, flags=re.S)
        head = re.sub(r'(<linearGradient id="ink"[^>]*>\s*<stop offset="0" stop-color=")#ffffff', rf"\g<1>{a}", head, count=1)
        if kind == "light":                     # a hairline so a white tile stands out on a white panel
            body = body.replace('stroke="url(#rim)"', 'stroke="#000" stroke-opacity=".10"', 1)
    out = head + sep + body
    if pixel:                                   # the pixel shell: squarer corners, no shine
        out = re.sub(r'd="M122\.00 64\.00[^"]*"', f'd="{PIXEL_TILE}"', out)
        out = re.sub(r'\s*<path d="[^"]*" fill="url\(#light\)"/>', "", out)
    return out.replace("<defs>", MARK + "\n  <defs>", 1)


def colourful(svg):
    """A coloured tile (themed), not one of the dark or grey ones (Axo's, Chess, Minesweeper: kept as drawn)."""
    m = re.search(r'data-auxo-top="#([0-9a-fA-F]{6})"', svg)
    if not m:
        return False
    import colorsys
    r, g, b = (int(m.group(1)[i:i + 2], 16) / 255 for i in (0, 2, 4))
    _h, light, sat = colorsys.rgb_to_hls(r, g, b)
    return light > 0.25 and sat > 0.3


def sources(R):
    return sorted(glob.glob(R(f"{SRC}/auxo-*.svg")))


def write(home, pal, look, write_file, R):
    if look.get("app_icons", "theme") != "theme":
        clear(home, R)
        return []
    kind, pixel = variant(look), look.get("shell") == "pixel"
    done = []
    for src in sources(R):
        name = os.path.basename(src)
        try:
            text = open(src, encoding="utf-8").read()
        except OSError:
            continue
        if not colourful(text):                  # not one of the coloured gradient tiles
            continue
        write_file(f"{home}/{DEST}/{name}", themed(text, pal, kind, pixel))
        done.append(f"{DEST}/{name}")
    if done:
        try:                                    # apps that cache icons notice the folder changed
            os.utime(R(f"{home}/.local/share/icons/hicolor"))
        except OSError:
            pass
    return done


def clear(home, R):
    gone = []
    for f in glob.glob(R(f"{home}/{DEST}/auxo-*.svg")):
        try:
            if MARK in open(f, encoding="utf-8").read():
                os.remove(f)
                gone.append(f)
        except OSError:
            pass
    return gone
