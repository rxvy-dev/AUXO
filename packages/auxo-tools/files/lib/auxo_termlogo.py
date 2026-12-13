"""The real Auxo logo in a terminal: auxo-fetch and auxo-motd paint auxo_fetch_art with this.

Each character is a quadrant block in up to two colours (the logo's, and the one behind it or the
terminal's own background); the colours come from your accent along the logo's gradient."""
import auxo_fetch_art as ART
from auxo_accents import hex_to_rgb

DARK = "#0d0d12"                 # a soft edge fades towards a dark terminal


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def lerp(a, b, t):
    ra, rb = hex_to_rgb(a), hex_to_rgb(b)
    t = clamp(t)
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ra, rb))


def logo_ends(c1, c2):
    """The logo's gradient in this accent. The trail stands out from the peak only by being further
    along the gradient, so when an accent's two colours are close, the gradient runs on past the
    second one, the way it was already going."""
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    dist = sum((x - y) ** 2 for x, y in zip(a, b)) ** .5
    if dist >= 110 or dist == 0:
        return c1, c2
    k = min(110 / dist - 1, 1.5)
    return c1, "#" + "".join(f"{round(clamp(y + (y - x) * k, 0, 255)):02x}" for x, y in zip(a, b))


def draw_art(p, glyphs, paint, colour, fx=None):
    """Generated art (auxo_fetch_art) as terminal lines; p.on says whether to colour it. colour(t, row, col) → hex for a gradient
    position; fx(row, col) → None (not drawn yet) or how white-hot the character is (0-1)."""
    rs = "\033[0m" if p.on else ""
    lines = []
    for r, (row, cells) in enumerate(zip(glyphs, paint)):
        out, last = [], None
        for c, (ch, (f, b, s)) in enumerate(zip(row, cells)):
            glow = fx(r, c) if fx else 0.0
            if glow is None:
                ch = " "
            if ch != " " and b >= 0 and not p.on:
                ch = "█"                             # no colour: a two-colour cell is just ink
            if ch == " " or not p.on:
                key = None
            else:
                fg = colour(f / 100, r, c)
                if s < 100:                          # a soft edge
                    fg = lerp(DARK, fg, .2 + .8 * s / 100)
                bg = colour(b / 100, r, c) if b >= 0 else None
                if glow:
                    fg = lerp(fg, "#ffffff", glow)
                    bg = bg and lerp(bg, "#ffffff", glow)
                key = (fg, bg)
            if key != last:
                if key is None or (last and last[1] and not key[1]):
                    out.append(rs)
                if key:
                    out.append(fg_code(key[0]) + (bg_code(key[1]) if key[1] else ""))
                last = key
            out.append(ch)
        if last:
            out.append(rs)
        lines.append("".join(out))
    return lines




def fg_code(h):
    r, g, b = hex_to_rgb(h)
    return f"\033[38;2;{r};{g};{b}m"


def bg_code(h):
    r, g, b = hex_to_rgb(h)
    return f"\033[48;2;{r};{g};{b}m"


def mark(rows, c1, c2, color=True):
    """A painted Auxo mark: rows is "XL", "L", "M" or "S" (auxo_fetch_art's sizes)."""
    g1, g2 = logo_ends(c1, c2)

    class P:
        on = color
    return draw_art(P, getattr(ART, f"MARK_{rows}"), getattr(ART, f"MARK_{rows}_PAINT"),
                    lambda g, _r, _c: lerp(g1, g2, g))
