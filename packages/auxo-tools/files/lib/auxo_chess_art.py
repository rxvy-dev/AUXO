"""The look of Auxo Chess: real-looking boards (walnut and maple, ebony, marble, tournament vinyl)
and lit Staunton pieces, all drawn here with QPainter (no image files), plus the sounds.

  board_image(theme, size, coords, flipped)  → QImage of the whole board with its frame
  board_geometry(theme, size, coords)        → (x0, y0, cell) of the squares inside that image
  piece_pixmap(p, set_name, cell)            → QPixmap, cached ("staunton" or "pixel")
  sounds(dir)                                → {"move", "capture", "check", "end", "smash"}: WAV files (made once)

Textures are drawn from strokes and noise (seeded, so the board looks the same every time) and cached.
"""
import math
import os
import random
import struct
import wave

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import (QBrush, QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap,
                         QRadialGradient, QTransform)

# ── boards ──────────────────────────────────────────────────────────────────────────────────────
# light wood, dark wood, frame wood, inlay, label colour. "kind" picks how the squares are drawn.
BOARDS = {
    "walnut": {"name": "Walnut & maple (real wood)", "kind": "wood", "light": ("#e6cfa2", "#c9a873"),
               "dark": ("#7a4f2c", "#4f2f17"), "frame": ("#4a2c17", "#2a170b"), "inlay": "#d8b77c", "label": "#e9d3a6"},
    "ebony": {"name": "Ebony & boxwood", "kind": "wood", "light": ("#eedbb2", "#d6bb86"),
              "dark": ("#3a2a22", "#1c130f"), "frame": ("#2b1d17", "#120b08"), "inlay": "#c9a465", "label": "#e2c992"},
    "rosewood": {"name": "Rosewood & maple", "kind": "wood", "light": ("#ecd6ad", "#d4b47e"),
                 "dark": ("#6b2a1f", "#3f130d"), "frame": ("#3d1610", "#1f0906"), "inlay": "#e0bc80", "label": "#f0d6a8"},
    "marble": {"name": "Marble", "kind": "marble", "light": ("#eceae6", "#cfcac2"),
               "dark": ("#3b4a52", "#1d272d"), "frame": ("#2d2a28", "#151312"), "inlay": "#b89b5e", "label": "#d9cfbd"},
    # rendered in Blender (branding/chess3d): a real board photographed from straight above
    "walnut-photo": {"name": "Walnut & maple (photoreal)", "kind": "photo", "file": "board-walnut.jpg",
                     "light": ("#e6cfa2", "#c9a873"), "dark": ("#7a4f2c", "#4f2f17"), "frame": ("#4a2c17", "#2a170b"),
                     "inlay": "#d8b77c", "label": "#e9d3a6"},
    "marble-photo": {"name": "Marble (photoreal)", "kind": "photo", "file": "board-marble.jpg",
                     "light": ("#eceae6", "#cfcac2"), "dark": ("#3b4a52", "#1d272d"), "frame": ("#2d2a28", "#151312"),
                     "inlay": "#b89b5e", "label": "#e6dccb"},
    "tournament": {"name": "Tournament (green & cream)", "kind": "vinyl", "light": ("#eeeed2", "#e4e4c4"),
                   "dark": ("#769656", "#678a49"), "frame": ("#2f3a25", "#1d2516"), "inlay": "#c8c8a0", "label": "#dfe3c8"},
}
FLAT = {"auxo": "Auxo (your accent)", "classic": "Classic flat", "retro": "Retro 98", "mono": "Eclipse (black & white)"}
PIECE_SETS = {"photo": "Boxwood & ebony (photoreal)", "staunton": "Staunton (drawn)", "pixel": "Pixel (Auxo)"}
# the rendered boards and pieces (branding/chess3d/chessset.py)
ART_DIR = os.environ.get("AUXO_CHESS_ART", "/usr/share/auxo/chess")
# the rendered board's frame, as a share of its side (chessset.py makes it the same as board_geometry's)
PHOTO_FRAME = 0.065
# photoreal pieces stand taller than their square: where their foot is (share of the picture's height)
# and where it goes in the square (share of the square's height)
PHOTO_FOOT = (0.75, 0.62)


def available(set_or_theme):
    """Are a rendered set's / board's files there? (Otherwise the app falls back to the drawn ones.)"""
    if set_or_theme == "photo":
        return all(os.path.exists(os.path.join(ART_DIR, f"{c}{k}.png")) for c in "wb" for k in "KQRBNP")
    b = BOARDS.get(set_or_theme)
    if b and b["kind"] == "photo":
        return os.path.exists(os.path.join(ART_DIR, b["file"]))
    return True


def foot(set_name):
    """(where the foot is in the picture, where it goes in the square), as shares of the heights."""
    return PHOTO_FOOT if set_name == "photo" and available("photo") else (0.5, 0.5)


def _c(h, a=255):
    q = QColor(h)
    q.setAlpha(a)
    return q


def _mix(a, b, t):
    a, b = QColor(a), QColor(b)
    return QColor(int(a.red() + (b.red() - a.red()) * t), int(a.green() + (b.green() - a.green()) * t),
                  int(a.blue() + (b.blue() - a.blue()) * t))


def _noise(w, h, cells_x, cells_y, rng, lo=0, hi=255):
    """Smooth value noise: a small random image scaled up smoothly (fast: Qt does the work)."""
    small = QImage(cells_x, cells_y, QImage.Format.Format_Grayscale8)
    for y in range(cells_y):
        for x in range(cells_x):
            small.setPixel(x, y, 0)
            v = rng.randint(lo, hi)
            small.setPixelColor(x, y, QColor(v, v, v))
    return small.scaled(w, h, Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation)


def wood(w, h, light, dark, seed=1, rings=True, strength=1.0):
    """A plank of wood, grain running left to right: colour drift, growth rings, pores and fibres."""
    rng = random.Random(seed)
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(light))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    # broad colour drift along the grain
    drift = _noise(w, h, 5, 9, rng)
    p.setOpacity(0.35)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
    tint = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    tint.fill(QColor(dark))
    tp = QPainter(tint)
    tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
    tp.drawImage(0, 0, drift)
    tp.end()
    p.drawImage(0, 0, tint)
    p.setOpacity(1)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    # figure: broad soft bands of darker and lighter wood
    for i in range(int(h / 14)):
        y = rng.uniform(-h * 0.1, h * 1.1)
        amp = rng.uniform(2, 10) * (h / 300)
        phase = rng.uniform(0, 6.3)
        path = QPainterPath(QPointF(-5, y))
        for x in range(0, w + 16, 16):
            path.lineTo(x, y + amp * math.sin(x / w * 6.283 * rng.uniform(0.9, 1.1) + phase))
        dark_band = rng.random() < 0.6
        p.setPen(QPen(_c(dark if dark_band else "#ffffff", int(rng.uniform(10, 30) * strength)),
                      rng.uniform(4, 16) * (h / 300)))
        p.drawPath(path)
    # growth rings: long wavy bands, some bunched into a flat-sawn "cathedral" arch
    lines = int(h / 2.6)
    for i in range(lines):
        y = rng.uniform(-h * 0.1, h * 1.1)
        amp = rng.uniform(1.5, 7) * (h / 300)
        freq = rng.uniform(0.6, 2.2)
        phase = rng.uniform(0, 6.3)
        width = rng.uniform(0.5, 2.6) * (h / 300)
        a = min(255, int(rng.uniform(20, 75) * strength))
        path = QPainterPath(QPointF(-5, y))
        for x in range(0, w + 12, 12):
            yy = y + amp * math.sin(x / w * freq * 6.283 + phase) + amp * 0.4 * math.sin(x / w * 13 + phase * 2)
            path.lineTo(x, yy)
        p.setPen(QPen(_c(dark, a), width))
        p.drawPath(path)
    if rings:
        for _ in range(2):
            cx, cy = rng.uniform(0.2, 0.8) * w, rng.uniform(0.25, 0.75) * h
            for k in range(14):
                rx, ry = w * (0.18 + k * 0.07), h * (0.03 + k * 0.022)
                path = QPainterPath()
                path.moveTo(cx - rx * 1.6, cy + ry * 2.2)
                path.cubicTo(cx - rx, cy - ry * 1.8, cx + rx, cy - ry * 1.8, cx + rx * 1.6, cy + ry * 2.2)
                p.setPen(QPen(_c(dark, min(255, int(rng.uniform(25, 60) * strength))), rng.uniform(0.8, 2.0) * (h / 300)))
                p.drawPath(path)
    # pores and fibres: short dark dashes along the grain
    for _ in range(int(w * h / 90)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        ln = rng.uniform(3, 18) * (w / 300)
        p.setPen(QPen(_c(dark, int(rng.uniform(15, 55))), rng.uniform(0.4, 1.1)))
        p.drawLine(QPointF(x, y), QPointF(x + ln, y + rng.uniform(-0.6, 0.6)))
    # a few light flecks (medullary rays) for depth
    for _ in range(int(w * h / 1400)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        p.setPen(QPen(_c("#ffffff", int(rng.uniform(10, 30))), rng.uniform(0.6, 1.6)))
        p.drawLine(QPointF(x, y), QPointF(x + rng.uniform(4, 14), y))
    p.end()
    return img


def marble(w, h, light, dark, seed=1, vein="#ffffff"):
    """Polished stone: clouds of colour and thin branching veins."""
    rng = random.Random(seed)
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(light))
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    for scale, op in ((4, 0.45), (11, 0.25)):
        n = _noise(w, h, scale, scale, rng)
        tint = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
        tint.fill(QColor(dark))
        tp = QPainter(tint)
        tp.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        tp.drawImage(0, 0, n)
        tp.end()
        p.setOpacity(op)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Multiply)
        p.drawImage(0, 0, tint)
    p.setOpacity(1)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
    for _ in range(7):
        x, y = rng.uniform(-0.2, 0.4) * w, rng.uniform(0, h)
        ang = rng.uniform(-0.7, 0.7)
        for layer, (wd, a) in enumerate(((6, 14), (2.4, 40), (0.9, 110))):
            r2 = random.Random(seed * 100 + _ + 7)
            path = QPainterPath(QPointF(x, y))
            xx, yy, aa = x, y, ang
            for _s in range(60):
                aa += r2.uniform(-0.45, 0.45)
                xx += math.cos(aa) * w / 40
                yy += math.sin(aa) * w / 40
                path.lineTo(xx, yy)
            p.setPen(QPen(_c(vein, a), wd * w / 400))
            p.drawPath(path)
    p.end()
    return img


def vinyl(w, h, light, dark, seed=1):
    """A roll-up tournament board: flat colour with a faint matte texture."""
    rng = random.Random(seed)
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(QColor(light))
    p = QPainter(img)
    for _ in range(int(w * h / 30)):
        x, y = rng.randrange(w), rng.randrange(h)
        p.fillRect(x, y, 1, 1, _c(dark, rng.randint(6, 22)))
    p.end()
    return img


def _material(theme, which, w, h, seed):
    b = BOARDS[theme]
    a, z = b[which]
    if b["kind"] == "marble":
        return marble(w, h, a, z, seed, vein="#ffffff" if which != "light" else "#9aa0a6")
    if b["kind"] == "vinyl":
        return vinyl(w, h, a, z, seed) if which != "frame" else wood(w, h, a, z, seed)
    return wood(w, h, a, z, seed, rings=which != "frame", strength={"light": 1.1, "dark": 1.7, "frame": 1.8}[which])


def board_geometry(size, coords=True):
    frame = int(size * (0.065 if coords else 0.035))
    cell = (size - 2 * frame) // 8
    off = (size - cell * 8) // 2
    return off, off, cell


_BOARD_CACHE = {}


def board_image(theme, size, coords=True, flipped=False):
    """The whole board, lit: frame with a bevel and an inlay, 64 squares cut from real-looking stock,
    the a–h / 1–8 engraved in the frame, and a soft light from the top left with a varnish sheen."""
    key = (theme, size, coords, flipped)
    if key in _BOARD_CACHE:
        return _BOARD_CACHE[key]
    b = BOARDS[theme]
    x0, y0, cell = board_geometry(size, coords)
    img = QImage(size, size, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    if b["kind"] == "photo" and available(theme):
        # the render, scaled so its 64 squares land exactly on ours (the frame takes what's left)
        src = QImage(os.path.join(ART_DIR, b["file"]))
        inner = src.width() * (1 - 2 * PHOTO_FRAME)
        k = cell * 8 / inner
        w = src.width() * k
        p.save()
        if flipped:
            p.translate(size, size)
            p.rotate(180)
        p.drawImage(QRectF(x0 - src.width() * PHOTO_FRAME * k, y0 - src.width() * PHOTO_FRAME * k, w, w), src)
        p.restore()
        if coords:
            _engrave(p, b, x0, y0, cell, flipped)
        p.end()
        _BOARD_CACHE[key] = img
        return img
    # the frame: mitred planks, grain running round the board
    fr = _material(theme, "frame", size, 260, 11).scaled(size, max(8, x0 + 2), Qt.AspectRatioMode.IgnoreAspectRatio,
                                                        Qt.TransformationMode.SmoothTransformation)
    edge = x0
    for side in range(4):
        p.save()
        p.translate(size / 2, size / 2)
        p.rotate(90 * side)
        p.translate(-size / 2, -size / 2)
        trap = QPainterPath()
        trap.moveTo(0, 0)
        trap.lineTo(size, 0)
        trap.lineTo(size - edge, edge)
        trap.lineTo(edge, edge)
        trap.closeSubpath()
        p.setClipPath(trap)
        p.drawImage(0, 0, fr)
        p.restore()
    # the bevel: light top/left, shadow bottom/right
    g = QLinearGradient(0, 0, size, size)
    g.setColorAt(0, _c("#ffffff", 60))
    g.setColorAt(0.5, _c("#ffffff", 0))
    g.setColorAt(1, _c("#000000", 90))
    outer = QPainterPath()
    outer.addRect(QRectF(0, 0, size, size))
    inner = QPainterPath()
    inner.addRect(QRectF(x0, y0, cell * 8, cell * 8))
    p.fillPath(outer.subtracted(inner), QBrush(g))
    # rounded-over edges catch the light
    lw = max(1.0, size / 420)
    for inset, col in ((lw * 1.5, _c("#ffffff", 70)), (lw * 3.5, _c("#ffffff", 28))):
        p.setPen(QPen(col, lw))
        p.drawLine(QPointF(inset, inset), QPointF(size - inset, inset))
        p.drawLine(QPointF(inset, inset), QPointF(inset, size - inset))
    for inset, col in ((lw * 1.5, _c("#000000", 110)), (lw * 3.5, _c("#000000", 45))):
        p.setPen(QPen(col, lw))
        p.drawLine(QPointF(inset, size - inset), QPointF(size - inset, size - inset))
        p.drawLine(QPointF(size - inset, inset), QPointF(size - inset, size - inset))
    # the mitre joints at the corners
    p.setPen(QPen(_c("#000000", 70), max(0.8, size / 900)))
    for ax, ay, bx, by in ((0, 0, x0, y0), (size, 0, size - x0, y0), (0, size, x0, size - y0), (size, size, size - x0, size - y0)):
        p.drawLine(QPointF(ax, ay), QPointF(bx, by))
    p.setPen(QPen(_c("#000000", 120), max(1, size / 500)))
    p.drawRect(QRectF(0.5, 0.5, size - 1, size - 1))
    # the inlay round the squares
    p.setPen(QPen(QColor(b["inlay"]), max(1.5, size / 260)))
    p.drawRect(QRectF(x0 - size / 160, y0 - size / 160, cell * 8 + size / 80, cell * 8 + size / 80))
    p.setPen(QPen(_c("#000000", 110), max(1, size / 600)))
    p.drawRect(QRectF(x0 - size / 110, y0 - size / 110, cell * 8 + size / 55, cell * 8 + size / 55))
    # the squares: each cut from a different part of the stock, grain along the files on alternate squares
    stock = {w: _material(theme, w, cell * 4, cell * 4, 3 if w == "light" else 7) for w in ("light", "dark")}
    rng = random.Random(42)
    for r in range(8):
        for f in range(8):
            which = "light" if (r + f) % 2 else "dark"
            sx, sy = rng.randrange(0, cell * 3), rng.randrange(0, cell * 3)
            piece = stock[which].copy(sx, sy, cell, cell)
            if (r * 8 + f) % 3 == 0:
                piece = piece.transformed(QTransform().rotate(180))
            p.drawImage(x0 + f * cell, y0 + (7 - r) * cell, piece)
    # hairline joints between the squares
    p.setPen(QPen(_c("#000000", 45), max(0.6, size / 1400)))
    for i in range(1, 8):
        p.drawLine(QPointF(x0 + i * cell, y0), QPointF(x0 + i * cell, y0 + 8 * cell))
        p.drawLine(QPointF(x0, y0 + i * cell), QPointF(x0 + 8 * cell, y0 + i * cell))
    # inner shadow: the squares sit a little below the frame
    for k in range(6):
        p.setPen(QPen(_c("#000000", 46 - k * 7), 1))
        p.drawLine(QPointF(x0, y0 + k), QPointF(x0 + 8 * cell, y0 + k))
        p.drawLine(QPointF(x0 + k, y0), QPointF(x0 + k, y0 + 8 * cell))
    # light: a soft lamp from the top left, darker far corner, and a varnish sheen
    lamp = QRadialGradient(QPointF(size * 0.28, size * 0.22), size * 0.95)
    lamp.setColorAt(0, _c("#fff4dc", 46))
    lamp.setColorAt(0.45, _c("#fff4dc", 0))
    lamp.setColorAt(1, _c("#000000", 70))
    p.fillRect(QRectF(0, 0, size, size), QBrush(lamp))
    sheen = QLinearGradient(QPointF(size * 0.1, 0), QPointF(size * 0.55, size * 0.6))
    sheen.setColorAt(0, _c("#ffffff", 0))
    sheen.setColorAt(0.48, _c("#ffffff", 0))
    sheen.setColorAt(0.5, _c("#ffffff", 22))
    sheen.setColorAt(0.56, _c("#ffffff", 0))
    p.fillRect(QRectF(x0, y0, cell * 8, cell * 8), QBrush(sheen))
    # coordinates engraved in the frame
    if coords:
        _engrave(p, b, x0, y0, cell, flipped)
    p.end()
    if len(_BOARD_CACHE) > 8:
        _BOARD_CACHE.clear()
    _BOARD_CACHE[key] = img
    return img


def _engrave(p, b, x0, y0, cell, flipped):
    """a–h and 1–8, cut into the frame."""
    f = QFont("DejaVu Serif")
    f.setPixelSize(max(9, int(x0 * 0.46)))
    f.setBold(True)
    p.setFont(f)
    for i in range(8):
        fl = "abcdefgh"[7 - i if flipped else i]
        rk = str(8 - i if not flipped else i + 1)
        for dx, dy, col in ((1, 1, _c("#ffffff", 55)), (0, 0, _c("#000000", 150))):
            p.setPen(col)
            for rect, t in ((QRectF(x0 + i * cell + dx, y0 + 8 * cell + dy, cell, x0), fl),
                            (QRectF(dx, y0 + i * cell + dy, x0, cell), rk)):
                p.drawText(rect, Qt.AlignmentFlag.AlignCenter, t)
        p.setPen(_c(b["label"], 210))
        p.drawText(QRectF(x0 + i * cell, y0 + 8 * cell + 0.5, cell, x0), Qt.AlignmentFlag.AlignCenter, fl)
        p.drawText(QRectF(0, y0 + i * cell + 0.5, x0, cell), Qt.AlignmentFlag.AlignCenter, rk)


# ── Staunton pieces ─────────────────────────────────────────────────────────────────────────────
# Each turned piece is a lathe profile: (half width, y) from top to bottom, in a 1×1 square.
_BASE = [(0.155, 0.70), (0.205, 0.735), (0.215, 0.765), (0.195, 0.785), (0.225, 0.81), (0.235, 0.85),
         (0.235, 0.875), (0.225, 0.89)]
PROFILES = {
    "P": [(0.0, 0.335), (0.06, 0.40), (0.125, 0.42), (0.13, 0.445), (0.07, 0.465), (0.07, 0.52),
          (0.095, 0.61), (0.13, 0.67)] + _BASE,
    "R": [(0.175, 0.17), (0.175, 0.27), (0.155, 0.29), (0.125, 0.315), (0.115, 0.36), (0.115, 0.58),
          (0.13, 0.64), (0.155, 0.68)] + _BASE,
    "B": [(0.0, 0.145), (0.05, 0.165), (0.095, 0.215), (0.115, 0.275), (0.105, 0.33), (0.075, 0.37),
          (0.125, 0.395), (0.125, 0.42), (0.065, 0.44), (0.065, 0.52), (0.09, 0.61), (0.13, 0.67)] + _BASE,
    "Q": [(0.0, 0.13), (0.05, 0.145), (0.14, 0.135), (0.155, 0.16), (0.11, 0.225), (0.08, 0.29), (0.12, 0.315),
          (0.125, 0.34), (0.07, 0.36), (0.075, 0.47), (0.10, 0.58), (0.14, 0.655)] + _BASE,
    "K": [(0.035, 0.165), (0.11, 0.185), (0.155, 0.22), (0.14, 0.255), (0.085, 0.275), (0.12, 0.30),
          (0.125, 0.325), (0.07, 0.345), (0.075, 0.47), (0.10, 0.58), (0.14, 0.655)] + _BASE,
}
# the rings turned into the wood (y of each collar): drawn as fine grooves
COLLARS = {"P": [0.42, 0.445, 0.785], "R": [0.29, 0.785], "B": [0.395, 0.42, 0.785], "Q": [0.315, 0.34, 0.785],
           "K": [0.30, 0.325, 0.785], "N": [0.785]}


def _lathe(profile):
    """Mirror a half profile into a closed outline, with smooth curves between the points."""
    right = [QPointF(0.5 + x, y) for x, y in profile]
    left = [QPointF(0.5 - x, y) for x, y in reversed(profile)]
    pts = right + left
    path = QPainterPath(QPointF(0.5, profile[0][1]))
    path.lineTo(pts[0])
    for i in range(1, len(pts)):
        a, b = pts[i - 1], pts[i]
        if i < len(right) and i % 1 == 0 and 0 < i < len(right) - 1:
            mid = QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)
            path.quadTo(a, mid)
        else:
            path.lineTo(b)
    path.lineTo(QPointF(0.5, profile[0][1]))
    path.closeSubpath()
    return path


def _smooth_closed(points):
    """A closed outline through the points, smoothed with quadratic curves through the midpoints."""
    pts = [QPointF(x, y) for x, y in points]
    n = len(pts)
    mid = lambda a, b: QPointF((a.x() + b.x()) / 2, (a.y() + b.y()) / 2)  # noqa: E731
    path = QPainterPath(mid(pts[-1], pts[0]))
    for i in range(n):
        path.quadTo(pts[i], mid(pts[i], pts[(i + 1) % n]))
    path.closeSubpath()
    return path


def _circle(cx, cy, r):
    p = QPainterPath()
    p.addEllipse(QPointF(cx, cy), r, r)
    return p


def _rect(x, y, w, h):
    p = QPainterPath()
    p.addRect(QRectF(x, y, w, h))
    return p


KNIGHT_HEAD = [(0.30, 0.70), (0.285, 0.60), (0.285, 0.50), (0.30, 0.41), (0.335, 0.33), (0.375, 0.26),
               (0.40, 0.17), (0.43, 0.13), (0.455, 0.185), (0.49, 0.135), (0.52, 0.19), (0.575, 0.215),
               (0.64, 0.265), (0.70, 0.335), (0.755, 0.405), (0.775, 0.455), (0.755, 0.50), (0.70, 0.515),
               (0.635, 0.49), (0.575, 0.47), (0.525, 0.49), (0.53, 0.55), (0.585, 0.605), (0.655, 0.665),
               (0.685, 0.70)]


def piece_path(kind):
    kind = kind.upper()
    if kind == "N":
        path = _smooth_closed(KNIGHT_HEAD).united(_lathe([(0.17, 0.68), (0.19, 0.70)] + _BASE))
        return path
    path = _lathe(PROFILES[kind])
    if kind == "P":
        path = path.united(_circle(0.5, 0.285, 0.088))
    elif kind == "B":
        path = path.united(_circle(0.5, 0.125, 0.032))
    elif kind == "Q":
        path = path.united(_circle(0.5, 0.098, 0.036))
        for i in range(7):
            x = 0.5 + (i - 3) * 0.048
            y = 0.142 - 0.012 * math.cos((i - 3) / 3 * 1.4)
            path = path.united(_circle(x, y, 0.021))
    elif kind == "K":
        path = path.united(_rect(0.476, 0.045, 0.048, 0.13)).united(_rect(0.44, 0.08, 0.12, 0.042))
    elif kind == "R":
        for x in (0.395, 0.475, 0.555):           # the battlements
            path = path.subtracted(_rect(x, 0.16, 0.05, 0.045))
    return path


WOODS = {"w": ("#fff6e4", "#f3e3c3", "#cdb48c", "#8a7253", "#5a4630"),   # boxwood: highlight → shadow, line
         "b": ("#6e625a", "#3a302b", "#1f1916", "#0b0807", "#000000")}    # ebony


def _paint_piece(p, kind, white, s):
    """One Staunton piece in a square of side s: shadow, turned wood lit from the top left, grooves."""
    hi, light, mid, dark, line = WOODS["w" if white else "b"]
    path = QTransform().scale(s, s).map(piece_path(kind))
    box = path.boundingRect()
    # contact shadow on the board (soft, down and to the right)
    for k in range(7):
        a = 20 - k * 2.5
        r = QRectF(s * (0.27 - k * 0.012) + s * 0.03, s * (0.855 - k * 0.006), s * (0.5 + k * 0.024), s * (0.085 + k * 0.012))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_c("#000000", int(a)))
        p.drawEllipse(r)
    # body: round, so light falls across it left to right
    g = QLinearGradient(box.left(), 0, box.right(), 0)
    g.setColorAt(0.0, QColor(mid))
    g.setColorAt(0.22, QColor(light))
    g.setColorAt(0.34, QColor(hi))
    g.setColorAt(0.52, QColor(light))
    g.setColorAt(0.8, QColor(mid))
    g.setColorAt(1.0, QColor(dark))
    if kind.upper() == "N":
        g = QRadialGradient(QPointF(box.left() + box.width() * 0.38, box.top() + box.height() * 0.3), box.width() * 0.75)
        g.setColorAt(0, QColor(hi))
        g.setColorAt(0.35, QColor(light))
        g.setColorAt(0.75, QColor(mid))
        g.setColorAt(1, QColor(dark))
    p.setBrush(QBrush(g))
    p.setPen(Qt.PenStyle.NoPen)
    p.drawPath(path)
    if kind.upper() == "N":                        # the turned base takes the light like the others
        base = QTransform().scale(s, s).map(_lathe([(0.17, 0.68), (0.19, 0.70)] + _BASE))
        bb = base.boundingRect()
        gb = QLinearGradient(bb.left(), 0, bb.right(), 0)
        for t, col in ((0, mid), (0.22, light), (0.34, hi), (0.52, light), (0.8, mid), (1, dark)):
            gb.setColorAt(t, QColor(col))
        p.setBrush(QBrush(gb))
        p.drawPath(base)
    p.save()
    p.setClipPath(path)
    # top lit, bottom in its own shade
    v = QLinearGradient(0, box.top(), 0, box.bottom())
    v.setColorAt(0, _c("#ffffff", 40 if white else 26))
    v.setColorAt(0.45, _c("#ffffff", 0))
    v.setColorAt(0.85, _c("#000000", 40))
    v.setColorAt(1, _c("#000000", 90))
    p.fillRect(box, QBrush(v))
    # the polish: a narrow bright streak
    sx = box.left() + box.width() * 0.3
    spec = QLinearGradient(sx - s * 0.03, 0, sx + s * 0.03, 0)
    spec.setColorAt(0, _c("#ffffff", 0))
    spec.setColorAt(0.5, _c("#ffffff", 95 if white else 70))
    spec.setColorAt(1, _c("#ffffff", 0))
    if kind.upper() != "N":
        p.fillRect(QRectF(sx - s * 0.03, box.top(), s * 0.06, box.height() * 0.8), QBrush(spec))
    # grooves turned into the collars
    for y in COLLARS.get(kind.upper(), []):
        p.setPen(QPen(_c(line, 130), max(0.8, s * 0.006)))
        p.drawLine(QPointF(s * 0.2, s * y), QPointF(s * 0.8, s * y))
        p.setPen(QPen(_c("#ffffff", 55 if white else 30), max(0.6, s * 0.004)))
        p.drawLine(QPointF(s * 0.2, s * y + max(1, s * 0.007)), QPointF(s * 0.8, s * y + max(1, s * 0.007)))
    k = kind.upper()
    if k == "B":                                   # the mitre's cut
        p.setPen(QPen(_c(line, 200), max(1.2, s * 0.014)))
        p.drawLine(QPointF(s * 0.44, s * 0.29), QPointF(s * 0.555, s * 0.205))
    if k == "N":                                   # eye, nostril, mane
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(_c(line, 220))
        p.drawEllipse(QPointF(s * 0.53, s * 0.30), s * 0.022, s * 0.016)
        p.drawEllipse(QPointF(s * 0.725, s * 0.45), s * 0.012, s * 0.009)
        p.setPen(QPen(_c(line, 150), max(1, s * 0.01)))
        p.drawLine(QPointF(s * 0.70, s * 0.505), QPointF(s * 0.63, s * 0.475))      # mouth
        p.setPen(QPen(_c(line, 120), max(0.8, s * 0.007)))
        for i in range(6):                         # the mane
            t = i / 5
            x, y = s * (0.31 + 0.065 * t), s * (0.58 - 0.33 * t)
            p.drawLine(QPointF(x, y), QPointF(x + s * 0.045, y - s * 0.01))
        p.setPen(QPen(_c(line, 140), max(0.8, s * 0.008)))
        p.drawLine(QPointF(s * 0.46, s * 0.19), QPointF(s * 0.47, s * 0.235))      # ear
    if k == "R":
        p.setPen(QPen(_c(line, 110), max(0.8, s * 0.006)))
        p.drawLine(QPointF(s * 0.33, s * 0.205), QPointF(s * 0.67, s * 0.205))
    p.restore()
    # a fine edge so it stands off the board
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(QPen(_c(line, 170 if white else 255), max(0.8, s * 0.0085)))
    p.drawPath(path)
    if not white:                                  # ebony catches a rim of light
        p.setPen(QPen(_c("#ffffff", 34), max(0.6, s * 0.005)))
        p.drawPath(QTransform().translate(-s * 0.004, -s * 0.004).map(path))


# the old pixel pieces (12×12, '#' body; the outline is added)
PIXEL = {
    "P": ["............", "............", ".....##.....", "....####....", "....####....", ".....##.....",
          "....####....", "...######...", "....####....", "...######...", "..########..", "..########.."],
    "R": ["............", "..##.##.##..", "..########..", "...######...", "...######...", "...######...",
          "...######...", "...######...", "..########..", "..########..", ".##########.", ".##########."],
    "N": ["............", "....##......", "...#####....", "..#######...", "..##.#####..", ".#########..",
          ".####.####..", "......####..", ".....#####..", "....######..", "..########..", ".##########."],
    "B": [".....##.....", "....####....", "...##.###...", "...#.####...", "...######...", "....####....",
          ".....##.....", "....####....", "...######...", "..########..", ".##########.", ".##########."],
    "Q": ["#...#..#...#", "##.##..##.##", "############", ".##########.", "..########..", "...######...",
          "....####....", "...######...", "..########..", "..########..", ".##########.", ".##########."],
    "K": [".....##.....", "....####....", ".....##.....", "..##.##.##..", ".##########.", ".##########.",
          "..########..", "...######...", "....####....", "...######...", "..########..", ".##########."],
}


def pixel_image(p, px):
    art = PIXEL[p.upper()]
    w_side = p.isupper()
    body = QColor("#f4efe6") if w_side else QColor("#1c1a20")
    edge = QColor("#1c1a20") if w_side else QColor("#e9e4ee")
    shine = QColor("#ffffff") if w_side else QColor("#4a4652")
    n = 14
    img = QImage(n * px, n * px, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.transparent)
    g = [["."] * n for _ in range(n)]
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            g[y + 1][x + 1] = ch
    qp = QPainter(img)
    for y in range(n):
        for x in range(n):
            if g[y][x] == "#":
                top_left = (y > 0 and g[y - 1][x] != "#") or (x > 0 and g[y][x - 1] != "#")
                qp.fillRect(x * px, y * px, px, px, shine if top_left and (x + y) % 3 == 0 else body)
            elif any(0 <= y + dy < n and 0 <= x + dx < n and g[y + dy][x + dx] == "#"
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                qp.fillRect(x * px, y * px, px, px, edge)
    qp.end()
    return img


_PIECE_CACHE = {}


def piece_pixmap(p, set_name, cell):
    """A piece for a square of `cell` pixels (drawn at twice the size, then scaled down: smooth edges)."""
    key = (p, set_name, cell)
    if key in _PIECE_CACHE:
        return _PIECE_CACHE[key]
    if set_name == "photo" and not available("photo"):
        set_name = "staunton"
    if set_name == "photo":
        # the rendered piece: 1¼ squares wide and 2½ tall (it stands taller than its square)
        src = QImage(os.path.join(ART_DIR, ("w" if p.isupper() else "b") + p.upper() + ".png"))
        pm = QPixmap.fromImage(src.scaled(int(cell * 1.25), int(cell * 2.5), Qt.AspectRatioMode.IgnoreAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
    elif set_name == "pixel":
        px = max(2, cell // 14)
        pm = QPixmap.fromImage(pixel_image(p, px))
    else:
        s = cell * 2
        img = QImage(s, s, QImage.Format.Format_ARGB32_Premultiplied)
        img.fill(Qt.GlobalColor.transparent)
        qp = QPainter(img)
        qp.setRenderHint(QPainter.RenderHint.Antialiasing)
        qp.translate(s * 0.5, s * 0.9)              # a little bigger than the profiles, standing on the same spot
        qp.scale(1.08, 1.08)
        qp.translate(-s * 0.5, -s * 0.9)
        _paint_piece(qp, p, p.isupper(), s)
        qp.end()
        pm = QPixmap.fromImage(img.scaled(cell, cell, Qt.AspectRatioMode.KeepAspectRatio,
                                          Qt.TransformationMode.SmoothTransformation))
    if len(_PIECE_CACHE) > 80:
        _PIECE_CACHE.clear()
    _PIECE_CACHE[key] = pm
    return pm


# ── sounds: a wooden piece set down, a capture, check, the end ───────────────────────────────────
def _wav(path, samples, rate=44100):
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(v * 32767)))) for v in samples))


def _knock(rng, dur, f1, f2, decay, noise, gain, rate=44100):
    out = []
    lp = 0.0
    for i in range(int(dur * rate)):
        t = i / rate
        env = math.exp(-t * decay)
        lp += (rng.uniform(-1, 1) - lp) * 0.25                     # filtered noise: the click of wood
        v = (math.sin(6.283 * f1 * t) * 0.6 + math.sin(6.283 * f2 * t) * 0.3) * env
        v += lp * noise * math.exp(-t * decay * 3)
        out.append(v * gain)
    return out


def _smash(rng, rate=44100):
    """Axo's fists on the board, then the pieces raining down on the table and rolling."""
    out = [0.0] * int(2.4 * rate)

    def mix(at, samples):
        i0 = int(at * rate)
        for i, v in enumerate(samples[:len(out) - i0]):
            out[i0 + i] += v
    mix(0.0, _knock(rng, 0.7, 58, 131, 7, 1.8, 1.0))            # the slam: a deep thud
    mix(0.01, _knock(rng, 0.3, 240, 520, 16, 1.4, 0.5))          # the board jumping
    for _ in range(46):                                           # pieces landing, fewer and softer as they settle
        at = 0.32 + rng.expovariate(1.9)
        if at < 2.25:
            mix(at, _knock(rng, 0.14, rng.uniform(360, 640), rng.uniform(780, 1250), rng.uniform(34, 48), 1.0,
                           rng.uniform(0.18, 0.5) * math.exp(-(at - 0.3) * 0.9)))
    peak = max(abs(v) for v in out) or 1.0
    return [v * 0.9 / peak for v in out]


def sounds(d):
    """Make the sound files once (so no audio files ship); returns their paths."""
    os.makedirs(d, exist_ok=True)
    rng = random.Random(5)
    spec = {
        "move": lambda: _knock(rng, 0.16, 410, 905, 38, 0.9, 0.55),
        "capture": lambda: [a + b for a, b in zip(_knock(rng, 0.2, 330, 760, 30, 1.1, 0.5),
                                                  [0] * 1900 + _knock(rng, 0.2, 430, 980, 34, 0.9, 0.35))],
        "check": lambda: [v * 0.5 for v in _knock(rng, 0.4, 880, 1320, 9, 0.1, 0.6)],
        "smash": lambda: _smash(rng),
        "end": lambda: [math.sin(6.283 * f * (i / 44100)) * math.exp(-(i / 44100 - k * 0.14) * 5) * 0.25
                        * (i / 44100 >= k * 0.14)
                        for i in range(int(44100 * 0.9))
                        for k, f in [(min(2, int((i / 44100) / 0.14)), (523, 659, 784)[min(2, int((i / 44100) / 0.14))])]],
    }
    out = {}
    for name, make in spec.items():
        path = os.path.join(d, f"{name}.wav")
        if not os.path.exists(path):
            _wav(path, make())
        out[name] = path
    return out
