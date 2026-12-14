#!/usr/bin/env python3
"""The Auxo app icons: one family, an icon for every Auxo app.

Every icon is a soft-cornered tile in the app's two colours, lit like an object: light from the
top-left, a darker foot, a rim that catches the light. On it sits the app's symbol in two or three
tones (bright ink, a softer ink and the tile's own deep colour for cut-outs), with a small shadow
so it stands off the tile. Plain SVG, drawn here from code (no
outside artwork). Aether keeps its own icon.

  python3 branding/gen-app-icons.py [OUTDIR] [--preview FILE.png]
  default OUTDIR: packages/auxo-tools/files/share/icons/hicolor/scalable/apps
  (and the Liquid Glass versions: packages/auxo-tools/files/share/auxo/icons-glass/*.png)
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = next((a for a in sys.argv[1:] if not a.startswith("--") and not a.endswith(".png")),
           os.path.join(HERE, "../packages/auxo-tools/files/share/icons/hicolor/scalable/apps"))


# ── colour helpers ────────────────────────────────────────────────────
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(rgb(a), rgb(b)))


# ── the tile ──────────────────────────────────────────────────────────
def squircle(cx=64, cy=64, r=58, n=5.0, steps=160):
    """A superellipse: rounder, calmer corners than a rounded rectangle."""
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        c, s = math.cos(a), math.sin(a)
        x = cx + r * math.copysign(abs(c) ** (2 / n), c)
        y = cy + r * math.copysign(abs(s) ** (2 / n), s)
        pts.append(f"{x:.2f} {y:.2f}")
    return "M" + " L".join(pts) + " Z"


TILE = squircle()


# ── small drawing helpers (128×128, symbol inside ~16..112) ──────────
def ln(d, w=8, col="url(#ink)", op=None):
    o = f' stroke-opacity="{op}"' if op else ""
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"{o}/>'


def fill(d, col="url(#ink)", op=None):
    o = f' fill-opacity="{op}"' if op else ""
    return f'<path d="{d}" fill="{col}"{o}/>'


def rect(x, y, w, h, r, col="url(#ink)", op=None):
    o = f' fill-opacity="{op}"' if op else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{col}"{o}/>'


def circ(x, y, r, col="url(#ink)", op=None):
    o = f' fill-opacity="{op}"' if op else ""
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}"{o}/>'


def ring(x, y, r, w, col="url(#ink)", op=None):
    o = f' stroke-opacity="{op}"' if op else ""
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="none" stroke="{col}" stroke-width="{w}"{o}/>'


def gear(cx, cy, r_out, r_in, teeth):
    """A gear outline with trapezoid teeth."""
    pts = []
    step = 2 * math.pi / teeth
    for i in range(teeth):
        a0 = step * i
        for frac, rr in ((0.0, r_in), (0.1, r_in), (0.2, r_out), (0.42, r_out), (0.52, r_in)):
            a = a0 + frac * step
            pts.append(f"{cx + rr * math.cos(a):.2f} {cy + rr * math.sin(a):.2f}")
    return "M" + " L".join(pts) + " Z"


def pixels(rows, x0, y0, size, palette):
    """Pixel art (each character a square; '.' is clear) — for Axo's games."""
    out = []
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch in palette:
                out.append(f'<rect x="{x0 + c * size:.2f}" y="{y0 + r * size:.2f}" width="{size + .05:.2f}" '
                           f'height="{size + .05:.2f}" fill="{palette[ch]}"/>')
    return '<g shape-rendering="crispEdges">' + "".join(out) + "</g>"


AXO_HAPPY = ["........R.......", "........d.......", "...gdddddddddd..", "..gddddddddddddd", ".rdkkkkkkkkkkkdr",
             ".rdkkRkkkkRkkkdr", ".rdkRkRkkRkRkkdr", ".rdkkkRRRRkkkkdr", ".rdkkkkkkkkkkkdr", "..dddddddddddddd",
             "...dddddddddddd.", "......dddddd....", "..d..ddddRdd..d.", ".dd..dddRdRd..dd", "......dddddd....",
             ".......rRRr.....", "........RR......"]
AXO_COLS = {"k": "#0b0b0e", "d": "#2a2730", "g": "#5b5563", "r": "#b3122a", "R": "#ff3448"}


# ── the symbols. C: soft (softer ink), deep (the tile's dark), pop (a highlight); bright ink is url(#ink) ──
def g_settings(C):
    return (fill(gear(64, 64, 46, 36, 9)) + circ(64, 64, 23, C["deep"]) + ring(64, 64, 23, 2.5, C["soft"], .35)
            + circ(64, 64, 12) + circ(60, 60, 3.5, "#fff", .9))


def g_store(C):
    bag = "M30 46 Q30 40 36 40 H92 Q98 40 98 46 L95 100 Q94.5 108 86 108 H42 Q33.5 108 33 100 Z"
    return (ln("M48 48 V38 Q48 22 64 22 Q80 22 80 38 V48", 7, C["soft"])
            + fill(bag) + fill("M30 46 Q30 40 36 40 H92 Q98 40 98 46 L97.6 54 H30.4 Z", C["soft"], .55)
            + circ(48, 50, 4, C["deep"]) + circ(80, 50, 4, C["deep"])
            + ln("M50 94 L64 70 L78 94", 6, C["deep"]) + circ(64, 62, 3.2, C["deep"]))


def g_monitor(C):
    return (rect(18, 24, 92, 66, 12) + rect(25, 31, 78, 52, 6, C["deep"])
            + ln("M31 62 H45 L52 46 L61 74 L69 54 L74 62 H97", 5, C["pop"])
            + fill("M54 90 H74 L77 102 H51 Z", C["soft"]) + rect(42, 100, 44, 7, 3.5))


def g_tweak(C):
    return (rect(16, 24, 96, 80, 14) + rect(16, 24, 96, 18, 14, C["soft"]) + rect(16, 34, 96, 8, 0, C["soft"])
            + circ(28, 33, 3.2, "#ff5f57") + circ(38, 33, 3.2, "#febc2e") + circ(48, 33, 3.2, "#28c840")
            + rect(22, 44, 84, 54, 8, C["deep"])
            + ln("M34 60 L46 70 L34 80", 6, C["pop"]) + ln("M54 82 H76", 6, "#fff", .9))


def g_update(C):
    def arc(a0, a1, r=32, cx=64, cy=64):
        x0, y0 = cx + r * math.cos(math.radians(a0)), cy - r * math.sin(math.radians(a0))
        x1, y1 = cx + r * math.cos(math.radians(a1)), cy - r * math.sin(math.radians(a1))
        return f"M{x0:.1f} {y0:.1f} A{r} {r} 0 0 0 {x1:.1f} {y1:.1f}", (x1, y1)

    def head(x, y, ang, col):                       # a solid arrowhead at (x, y) pointing along ang (deg)
        a = math.radians(ang)
        tip = (x + 15 * math.cos(a), y - 15 * math.sin(a))
        l = (x + 11 * math.cos(a + 2.2), y - 11 * math.sin(a + 2.2))
        r = (x + 11 * math.cos(a - 2.2), y - 11 * math.sin(a - 2.2))
        return fill(f"M{tip[0]:.1f} {tip[1]:.1f} L{l[0]:.1f} {l[1]:.1f} L{r[0]:.1f} {r[1]:.1f} Z", col)
    d1, e1 = arc(20, 165)                           # over the top, right to left
    d2, e2 = arc(200, 345)                          # under the bottom, left to right
    return (ln(d1, 11) + head(*e1, 165 + 90, "url(#ink)") + ln(d2, 11, C["soft"]) + head(*e2, 345 + 90, C["soft"])
            + circ(64, 64, 8, C["pop"]))


def g_welcome(C):
    return (circ(64, 76, 34, C["pop"], .3) + ln("M22 106 L64 36 L106 106", 12)
            + ln("M43 90 L57 75 L68 86 L84 68", 7, C["soft"]) + circ(64, 21, 7))


def g_installer(C):
    return (rect(20, 70, 88, 36, 10) + rect(30, 85, 46, 6, 3, C["deep"], .55) + circ(92, 88, 5, C["pop"])
            + ln("M64 18 V56", 10, C["soft"]) + ln("M46 40 L64 58 L82 40", 10, C["soft"]))


def g_ai(C):
    return (fill("M56 16 Q60 52 96 58 Q60 64 56 102 Q52 64 16 58 Q52 52 56 16 Z")
            + fill("M56 32 Q58.5 54 80 58 Q58.5 62 56 86 Q53.5 62 32 58 Q53.5 54 56 32 Z", C["pop"], .55)
            + fill("M98 16 Q99.5 28 110 29.5 Q99.5 31 98 42 Q96.5 31 86 29.5 Q96.5 28 98 16 Z", C["soft"])
            + fill("M96 80 Q97 89 105 90 Q97 91 96 100 Q95 91 87 90 Q95 89 96 80 Z", C["soft"], .8))


def g_overview(C):
    return (rect(16, 24, 44, 36, 8) + rect(68, 24, 44, 36, 8, C["soft"])
            + rect(16, 68, 44, 38, 8, C["soft"]) + rect(68, 68, 44, 38, 8, C["soft"], .55)
            + rect(16, 24, 44, 10, 5, C["pop"]) + rect(16, 29, 44, 5, 0, C["pop"]))


def g_wallpaper(C):
    return (rect(16, 24, 96, 80, 14) + rect(23, 31, 82, 66, 8, C["deep"])
            + circ(86, 50, 8, C["pop"]) + fill("M23 97 L23 84 L50 56 L70 76 L80 66 L105 92 L105 97 Z", C["soft"])
            + fill("M23 97 L23 90 L50 64 L64 78 L44 97 Z", "#fff", .9))


def g_gamemode(C):
    # a speed dial with a bolt: performance mode
    ticks = "".join(ln(f"M{64 + 31 * math.cos(math.radians(a)):.1f} {82 - 31 * math.sin(math.radians(a)):.1f} "
                       f"L{64 + 25 * math.cos(math.radians(a)):.1f} {82 - 25 * math.sin(math.radians(a)):.1f}", 3.5, C["soft"])
                    for a in range(15, 180, 30))
    return (fill("M16 84 A48 48 0 1 1 112 84 Z") + fill("M26 84 A38 38 0 1 1 102 84 Z", C["deep"]) + ticks
            + fill("M70 36 L48 72 H62 L56 98 L80 60 H66 Z", C["pop"]) + rect(16, 88, 96, 12, 6, C["soft"]))


def g_clipboard(C):
    return (rect(28, 24, 72, 86, 12) + rect(46, 16, 36, 18, 7, C["soft"]) + rect(54, 20, 20, 6, 3, C["deep"])
            + ln("M42 52 H86", 5, C["deep"], .45) + ln("M42 68 H86", 5, C["deep"], .45) + ln("M42 84 H62", 5, C["deep"], .45)
            + ln("M68 88 L77 97 L94 78", 7, C["pop"]))


def g_sound(C):
    return (fill("M18 52 Q18 46 24 46 H38 L62 27 Q69 22 69 31 V97 Q69 106 62 101 L38 82 H24 Q18 82 18 76 Z")
            + fill("M18 52 Q18 46 24 46 H38 L62 27 Q69 22 69 31 V60 H18 Z", "#fff", .4)
            + ln("M82 49 Q90 64 82 79", 8, C["soft"]) + ln("M95 37 Q111 64 95 91", 8, C["soft"], .7))


def g_vpn(C):
    return (fill("M64 14 L104 29 V60 Q104 95 64 114 Q24 95 24 60 V29 Z")
            + fill("M64 14 L104 29 V60 Q104 95 64 114 Z", C["soft"], .55)
            + rect(47, 58, 34, 27, 6, C["deep"]) + ln("M54 58 V50 Q54 39 64 39 Q74 39 74 50 V58", 6, C["deep"])
            + circ(64, 69, 4.2, C["pop"]) + rect(62, 70, 4, 9, 2, C["pop"]))


def g_launcher(C):
    out = []
    for i, (x, y) in enumerate((x, y) for y in (20, 52, 84) for x in (20, 52, 84)):
        out.append(rect(x, y, 24, 24, 7, *(("url(#ink)",) if i % 2 == 0 else (C["soft"],))))
    out.append(rect(20, 20, 24, 24, 7, C["pop"]))
    return "".join(out)


def g_widgets(C):
    return (rect(16, 18, 56, 56, 14) + ring(44, 46, 18, 4, C["deep"], .45)
            + ln("M44 35 V46 L52 52", 5, C["deep"]) + rect(80, 18, 32, 56, 12, C["soft"])
            + circ(96, 36, 7.5, C["pop"]) + rect(87, 53, 18, 5, 2.5, C["deep"], .4) + rect(87, 62, 12, 5, 2.5, C["deep"], .4)
            + rect(16, 82, 96, 28, 12) + rect(26, 93, 52, 6, 3, C["deep"], .45) + circ(98, 96, 5.5, C["pop"]))


def g_pins(C):
    # a push pin, leaning in: round head, collar, needle
    pin = (ln("M64 70 L64 114", 5, C["soft"])
           + fill("M46 54 Q46 46 54 46 H74 Q82 46 82 54 L86 68 Q87 72 83 72 H45 Q41 72 42 68 Z")
           + fill("M46 54 Q46 46 54 46 H64 V72 H45 Q41 72 42 68 Z", "#fff", .45)
           + rect(52, 28, 24, 22, 8, C["soft"]) + circ(64, 24, 16) + circ(58, 18, 5, "#fff", .8))
    return f'<g transform="rotate(32 64 64)">{pin}</g>'


def g_files(C):
    return (fill("M14 38 Q14 28 24 28 H50 Q54 28 57 31 L63 37 H104 Q114 37 114 47 V96 Q114 106 104 106 H24 Q14 106 14 96 Z", C["soft"])
            + rect(14, 48, 100, 58, 10) + fill("M14 58 Q14 48 24 48 H104 Q114 48 114 58 V62 H14 Z", "#fff", .5)
            + ln("M46 94 L64 64 L82 94", 7, C["deep"]) + ln("M54 86 L60 80 L65 85 L72 78", 4, C["pop"]))


def g_browser(C):
    return (circ(64, 60, 44) + circ(64, 60, 44, C["pop"], .3)
            + ln("M22 46 Q64 58 106 46", 4, C["deep"], .35) + ln("M22 74 Q64 86 106 74", 4, C["deep"], .35)
            + '<ellipse cx="64" cy="60" rx="19" ry="44" fill="none" stroke="' + C["deep"] + '" stroke-opacity=".35" stroke-width="4"/>'
            + fill("M28 112 L64 50 L100 112 Z", C["deep"]) + ln("M28 112 L64 50 L100 112", 7)
            + ln("M48 100 L58 90 L66 98 L78 84", 4, C["pop"]))


def g_chess(C):
    knight = "M40 96 V86 Q40 76 50 72 L58 64 Q46 60 40 52 L36 42 Q42 26 60 22 L64 14 L71 24 Q92 34 90 66 L88 96 Z"
    return (fill(knight) + fill("M71 24 Q92 34 90 66 L88 96 H72 Q78 60 64 30 Z", C["soft"], .6)
            + circ(56, 38, 4, C["deep"]) + rect(28, 96, 72, 15, 5) + rect(28, 96, 72, 5, 2.5, C["soft"]))


def g_report(C):
    bubble = "M18 32 Q18 20 30 20 H98 Q110 20 110 32 V78 Q110 90 98 90 H60 L36 110 V90 H30 Q18 90 18 78 Z"
    return (fill(bubble) + fill("M18 32 Q18 20 30 20 H98 Q110 20 110 32 V42 H18 Z", "#fff", .5)
            + rect(58, 32, 12, 34, 6, C["deep"]) + circ(64, 77, 6.5, C["deep"]))


def g_winapps(C):
    return (rect(14, 22, 100, 86, 14) + rect(14, 22, 100, 20, 14, C["soft"]) + rect(14, 34, 100, 8, 0, C["soft"])
            + circ(27, 32, 3.5, C["deep"], .55) + circ(38, 32, 3.5, C["deep"], .55)
            + rect(21, 46, 86, 55, 8, C["deep"])
            + fill("M54 58 Q54 52 59.5 55 L84 70 Q88.5 73.5 84 77 L59.5 92 Q54 95 54 89 Z", C["pop"]))


def g_drivers(C):
    pins = " ".join(f"M{x} 16 V30 M{x} 98 V112 M16 {x} H30 M98 {x} H112" for x in (48, 64, 80))
    return (ln(pins, 6, C["soft"]) + rect(30, 30, 68, 68, 12) + rect(43, 43, 42, 42, 7, C["deep"])
            + ln("M53 73 L64 55 L75 73", 5, C["pop"]) + circ(40, 40, 3, C["deep"], .5))


def g_games(C):
    pad = ("M34 38 H94 Q110 38 113 56 L117 84 Q119 102 105 102 Q97 102 92 93 L87 84 H41 L36 93 Q31 102 23 102 "
           "Q9 102 11 84 L15 56 Q18 38 34 38 Z")
    return (fill(pad) + fill("M34 38 H94 Q110 38 113 56 L114 64 H14 L15 56 Q18 38 34 38 Z", "#fff", .5)
            + rect(30, 58, 9, 24, 3, C["deep"]) + rect(22.5, 65.5, 24, 9, 3, C["deep"])
            + circ(91, 57, 5.5, C["pop"]) + circ(102, 69, 5.5, C["deep"]) + circ(80, 69, 5.5, C["deep"])
            + circ(91, 81, 5.5, C["deep"]) + rect(56, 60, 16, 6, 3, C["soft"]))


def g_music(C):
    return (circ(64, 64, 47) + circ(64, 64, 45, "#17121a") + ring(64, 64, 38, 1.4, "#fff", .14)
            + ring(64, 64, 31, 1.4, "#fff", .14) + ring(64, 64, 24, 1.4, "#fff", .1)
            + circ(64, 64, 15, C["pop"]) + circ(64, 64, 3.5, "#17121a")
            + fill("M27 38 A45 45 0 0 1 64 19 V30 A34 34 0 0 0 37 44 Z", "#fff", .22)
            + ln("M94 20 V44", 5) + fill("M94 20 Q104 23 106 32 Q100 27 94 28 Z") + circ(88, 45, 7))


def g_paint(C):
    palette = "M64 14 Q110 14 114 56 Q116 80 94 80 H84 Q74 80 76 90 Q78 100 70 106 Q64 110 56 110 Q14 106 14 62 Q14 14 64 14 Z"
    return (fill(palette) + circ(40, 44, 8.5, "#ff4d5e") + circ(64, 32, 8.5, "#fbbf24") + circ(89, 45, 8.5, "#34d399")
            + circ(34, 70, 8.5, "#60a5fa") + circ(54, 90, 7.5, C["deep"], .3))


def g_notes(C):
    return (rect(22, 20, 74, 90, 10) + rect(22, 20, 74, 17, 8, C["pop"]) + rect(22, 29, 74, 8, 0, C["pop"])
            + "".join(ln(f"M34 {y} H{82 if y != 89 else 64}", 4.5, C["deep"], .32) for y in (55, 72, 89))
            + fill("M100 38 L111 49 L76 84 L62 89 L67 75 Z", C["soft"]) + fill("M100 38 L111 49 L106 54 L95 43 Z", C["deep"]))


def g_jump(C):
    ground = rect(10, 100, 108, 10, 5, C["soft"])
    bug = (circ(92, 92, 7, "#ff3448") + circ(89, 90, 2, "#fff") + circ(95, 90, 2, "#fff")
           + ln("M86 86 L82 81 M98 86 L102 81", 2.5, "#ff3448"))
    trail = ln("M20 88 Q30 70 42 66", 3.5, "#fff", .6) + ln("M24 96 Q36 80 46 77", 3, "#fff", .35)
    return ground + bug + trail + pixels(AXO_HAPPY, 38, 10, 3.4, AXO_COLS)


def g_mines(C):
    tiles = "".join(rect(16 + c * 33, 16 + r * 33, 29, 29, 6, "url(#ink)" if (r + c) % 2 else C["soft"])
                    for r in range(3) for c in range(3) if (r, c) != (1, 1))
    spikes = "".join(ln(f"M{64 + 11 * math.cos(math.radians(a)):.1f} {64 + 11 * math.sin(math.radians(a)):.1f} "
                        f"L{64 + 19 * math.cos(math.radians(a)):.1f} {64 + 19 * math.sin(math.radians(a)):.1f}", 4, C["deep"])
                     for a in range(0, 360, 45))
    nums = ('<text x="30.5" y="64" font-family="DejaVu Sans,sans-serif" font-weight="700" font-size="18" text-anchor="middle" '
            f'fill="{C["deep"]}">1</text>'
            '<text x="64" y="97" font-family="DejaVu Sans,sans-serif" font-weight="700" font-size="18" text-anchor="middle" '
            'fill="#ef4444">2</text>')
    flag = ln("M94 23 V41", 3.5, C["deep"]) + fill("M94 22 L106 27.5 L94 33 Z", "#ff3448")
    return tiles + circ(64, 64, 13, C["deep"]) + spikes + circ(59.5, 59.5, 3.5, "#fff", .75) + nums + flag


def g_playroom(C):
    # Axo's head, big: the shell, the visor, his happy eyes, the antenna and the ear lights
    return (ln("M64 30 V16", 5, "#4a4552") + circ(64, 14, 11, "#ff3448", .25) + circ(64, 14, 6, "#ff3448")
            + rect(12, 52, 14, 32, 6, "#c1182c") + rect(102, 52, 14, 32, 6, "#c1182c")
            + rect(20, 28, 88, 76, 28, "url(#shell)") + rect(30, 42, 68, 44, 16, "#0b0b0e")
            + ln("M42 67 Q48 58 54 67", 5, "#ff3448") + ln("M74 67 Q80 58 86 67", 5, "#ff3448")
            + ln("M56 75 Q64 81 72 75", 4, "#ff3448") + circ(39, 76, 4, "#ff3448", .35) + circ(89, 76, 4, "#ff3448", .35)
            + fill("M30 40 Q40 31 60 31 L56 37 Q40 37 34 45 Z", "#fff", .22)
            + fill("M50 104 H78 L73 114 H55 Z", "#2a2730") + ln("M59 111 L64 105 L69 111", 2.5, "#ff3448"))


# app → (symbol, top colour, bottom colour, pop colour)
APPS = {
    "auxo-settings": (g_settings, "#8b5cf6", "#4f46e5", "#c4b5fd"),
    "auxo-store": (g_store, "#38bdf8", "#2563eb", "#bae6fd"),
    "auxo-monitor": (g_monitor, "#34d399", "#0f766e", "#6ee7b7"),
    "auxo-tweak": (g_tweak, "#5b6b82", "#1e1b4b", "#4ade80"),
    "auxo-update": (g_update, "#fbbf24", "#ea580c", "#fff7d6"),
    "auxo-welcome": (g_welcome, "#c084fc", "#db2777", "#fde68a"),
    "auxo-installer": (g_installer, "#22d3ee", "#4f46e5", "#67e8f9"),
    "auxo-ai": (g_ai, "#f472b6", "#7c3aed", "#fbcfe8"),
    "auxo-overview": (g_overview, "#818cf8", "#3730a3", "#fde68a"),
    "auxo-wallpaper": (g_wallpaper, "#fb7185", "#f97316", "#fde68a"),
    "auxo-gamemode": (g_gamemode, "#f43f5e", "#9d174d", "#fde047"),
    "auxo-clipboard": (g_clipboard, "#2dd4bf", "#0e7490", "#0d9488"),
    "auxo-sound": (g_sound, "#60a5fa", "#1d4ed8", "#bfdbfe"),
    "auxo-vpn": (g_vpn, "#4ade80", "#15803d", "#bbf7d0"),
    "auxo-launcher": (g_launcher, "#a78bfa", "#0ea5e9", "#fde68a"),
    "auxo-widgets": (g_widgets, "#facc15", "#d97706", "#fb923c"),
    "auxo-pins": (g_pins, "#f87171", "#b91c1c", "#fecaca"),
    "auxo-files": (g_files, "#ff5a3c", "#9f1239", "#ffb4a2"),
    "auxo-browser": (g_browser, "#ff5a3c", "#7f1d1d", "#fca5a5"),
    "auxo-chess": (g_chess, "#a3a3a3", "#262626", "#e5e5e5"),
    "auxo-report": (g_report, "#fb923c", "#dc2626", "#fde047"),
    "auxo-winapps": (g_winapps, "#60a5fa", "#4338ca", "#93c5fd"),
    "auxo-drivers": (g_drivers, "#a3e635", "#15803d", "#d9f99d"),
    "auxo-games": (g_games, "#ff4d5e", "#a50f1f", "#fde047"),
    "auxo-music": (g_music, "#f472b6", "#9d174d", "#fb7185"),
    "auxo-paint": (g_paint, "#a78bfa", "#c026d3", "#fde68a"),
    "auxo-notes": (g_notes, "#fde047", "#d97706", "#f87171"),
    "auxo-jump": (g_jump, "#7dd3fc", "#1e40af", "#bae6fd"),
    "auxo-mines": (g_mines, "#94a3b8", "#334155", "#e2e8f0"),
    "auxo-playroom": (g_playroom, "#3b3442", "#0f0b12", "#ff3448"),
}


def svg(app):
    sym, top, bottom, pop = APPS[app]
    deep = mix(bottom, "#000000", .38)
    C = {"soft": mix("#ffffff", top, .32), "deep": deep, "pop": pop}
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="128" height="128" data-auxo-top="{top}" data-auxo-bottom="{bottom}">
  <!-- {app}: Auxo app icon (branding/gen-app-icons.py; auxo_appicons.py redraws it in your theme) -->
  <defs>
    <linearGradient id="bg" x1=".2" y1="0" x2=".6" y2="1">
      <stop offset="0" stop-color="{mix(top, '#ffffff', .08)}"/><stop offset=".55" stop-color="{mix(top, bottom, .55)}"/><stop offset="1" stop-color="{bottom}"/>
    </linearGradient>
    <radialGradient id="light" cx=".28" cy=".1" r=".85">
      <stop offset="0" stop-color="#fff" stop-opacity=".38"/><stop offset=".55" stop-color="#fff" stop-opacity=".06"/><stop offset="1" stop-color="#fff" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="foot" x1="0" y1="0" x2="0" y2="1">
      <stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".24"/>
    </linearGradient>
    <linearGradient id="rim" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset=".35" stop-color="#fff" stop-opacity=".1"/>
      <stop offset=".8" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#000" stop-opacity=".25"/>
    </linearGradient>
    <linearGradient id="ink" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="{mix('#ffffff', top, .16)}"/>
    </linearGradient>
    <linearGradient id="shell" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#3a3640"/><stop offset="1" stop-color="#16141a"/>
    </linearGradient>
    <clipPath id="tile"><path d="{TILE}"/></clipPath>
    <filter id="drop" x="-10%" y="-10%" width="120%" height="125%">
      <feDropShadow dx="0" dy="2" stdDeviation="2.2" flood-color="#000" flood-opacity=".35"/>
    </filter>
    <filter id="lift" x="-20%" y="-20%" width="140%" height="150%">
      <feDropShadow dx="0" dy="3.5" stdDeviation="3.5" flood-color="{deep}" flood-opacity=".55"/>
      <feDropShadow dx="0" dy="1" stdDeviation=".7" flood-color="#000" flood-opacity=".18"/>
    </filter>
  </defs>
  <g filter="url(#drop)"><path d="{TILE}" fill="url(#bg)"/></g>
  <path d="{TILE}" fill="url(#light)"/>
  <path d="{TILE}" fill="url(#foot)"/>
  <path d="{TILE}" fill="none" stroke="url(#rim)" stroke-width="3" clip-path="url(#tile)"/>
  <g clip-path="url(#tile)"><g filter="url(#lift)">{sym(C)}</g></g>
</svg>
'''


GLASS_OUT = os.path.join(HERE, "../packages/auxo-tools/files/share/auxo/icons-glass")


def glass_symbol_svg(app, size=512):
    """Just the symbol, for the Liquid Glass icons: white, with cut-outs in the glass's own colour."""
    sym, top, bottom, _pop = APPS[app]
    C = {"soft": mix("#ffffff", top, .14), "deep": mix(mix(top, bottom, .5), "#ffffff", .08), "pop": "#ffffff"}
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128" width="{size}" height="{size}">
  <defs>
    <linearGradient id="ink" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#f2f2f7"/></linearGradient>
    <linearGradient id="shell" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3a3640"/><stop offset="1" stop-color="#16141a"/></linearGradient>
  </defs>
  <g transform="translate(64 64) scale(.84) translate(-64 -64)">{sym(C)}</g>
</svg>
'''


def glass_icons(out_dir=GLASS_OUT):
    """Auxo's own apps as Liquid Glass (auxo_glassicons.compose), shipped as PNGs: the glass is soft light
    and blur that every icon renderer draws the same way only as a picture."""
    import tempfile
    sys.path.insert(0, os.path.join(HERE, "../packages/auxo-tools/files/lib"))
    import auxo_glassicons as G
    from PIL import Image
    os.makedirs(out_dir, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for app in APPS:
            _sym, top, bottom, _pop = APPS[app]
            src, png = os.path.join(tmp, f"{app}.svg"), os.path.join(tmp, f"{app}.png")
            with open(src, "w") as f:
                f.write(glass_symbol_svg(app))
            subprocess.run(["rsvg-convert", src, "-o", png], check=True)
            G.compose(Image.open(png).convert("RGBA"), top, bottom).save(os.path.join(out_dir, f"{app}.png"), optimize=True)
    print(f"{len(APPS)} Liquid Glass icons in {out_dir}")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for app in APPS:
        with open(os.path.join(OUT, f"{app}.svg"), "w") as f:
            f.write(svg(app))
    print(f"{len(APPS)} icons in {OUT}")
    glass_icons()
    if "--preview" in sys.argv:
        out = sys.argv[sys.argv.index("--preview") + 1]
        tmp = os.path.join(os.path.dirname(out) or ".", "_icons")
        os.makedirs(tmp, exist_ok=True)
        pngs = []
        for app in APPS:
            p = os.path.join(tmp, f"{app}.png")
            subprocess.run(["rsvg-convert", "-w", "128", "-h", "128", os.path.join(OUT, f"{app}.svg"), "-o", p], check=True)
            pngs.append(p)
        subprocess.run(["montage", *pngs, "-tile", "10x", "-geometry", "+14+14", "-background", "#1b1b24", out], check=True)
        print("preview:", out)
