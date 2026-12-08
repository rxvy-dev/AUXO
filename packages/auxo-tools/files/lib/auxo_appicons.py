"""Auxo's own app icons in your theme (5.10).

Every Auxo app icon is the same tile (branding/gen-app-icons.py): a two-colour gradient, a soft shine, a
white symbol. Here each one is redrawn in the look you picked and saved in your own icon folder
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


def themed(svg, pal, kind="accent", pixel=False):
    """One icon, redrawn: the tile's gradient, and the symbol's colour when the tile isn't coloured."""
    a, b = pal["accent"], pal.get("accent2", pal["accent"])
    top, bottom, glyph = {
        "accent": (_mix(a, "#ffffff", 0.08), _mix(b, "#000000", 0.28), None),
        "light": ("#ffffff", "#e9e9ee", a),
        "mono": ("#26262c", "#141417", a),
    }[kind]
    m = re.search(r'<linearGradient id="bg"[^>]*>\s*<stop offset="0" stop-color="(#[0-9a-fA-F]{3,6})"/>\s*'
                  r'<stop offset="1" stop-color="(#[0-9a-fA-F]{3,6})"', svg)
    out = svg
    if m:
        o_top, o_bottom = m.group(1), m.group(2)
        head, rest = svg[:m.end()], svg[m.end():]
        head = head[:m.start(1)] + top + head[m.end(1):m.start(2)] + bottom + head[m.end(2):]
        # the newer, hand-drawn icons cut details out of the symbol in the tile's own colours: follow them
        rest = re.sub(re.escape(o_bottom), bottom, rest, flags=re.I)
        rest = re.sub(re.escape(o_top), top, rest, flags=re.I)
        out = head + rest
    if glyph and 'filter="url(#sh)"' not in out:
        out = re.sub(r'fill="#fff(?:fff)?"', f'fill="{glyph}"', out, flags=re.I)
        out = re.sub(r'stroke="#fff(?:fff)?"(?! stroke-opacity)', f'stroke="{glyph}"', out, flags=re.I)
    elif glyph:
        # the symbol: the group with the drop shadow, and the little Auxo peak in the corner
        def recolour(m):
            return m.group(0).replace('"#fff"', f'"{glyph}"').replace('"#ffffff"', f'"{glyph}"')
        out = re.sub(r'<g filter="url\(#sh\)">.*?</g>\s*(?=<path|</svg>)', recolour, out, count=1, flags=re.S)
        out = re.sub(r'(<path d="M100 118[^>]*?)stroke="#fff"', rf'\1stroke="{glyph}"', out, count=1, flags=re.S)
        if kind == "light":                     # a hairline so a white tile stands out on a white panel
            out = out.replace('stroke="#fff" stroke-opacity=".22"', 'stroke="#000" stroke-opacity=".10"')
    if pixel:
        out = out.replace('rx="28"', 'rx="10"').replace('rx="27.3"', 'rx="9.3"').replace('rx="14"', 'rx="5"')
        out = re.sub(r'<rect x="4" y="4" width="120" height="120" rx="10" fill="url\(#shine\)"/>', "", out)
    return out.replace("<defs>", MARK + "\n  <defs>", 1)


def colourful(svg):
    """A coloured gradient tile (themed), not one of the dark pixel-art tiles (kept as drawn)."""
    m = re.search(r'<linearGradient id="bg"[^>]*>\s*<stop offset="0" stop-color="#([0-9a-fA-F]{6})"', svg)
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
