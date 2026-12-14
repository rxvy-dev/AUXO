"""Auxo Glass: a Liquid Glass icon for every app.

Each icon becomes a tile of frosted, coloured glass: the app's own colours swirl inside it, a frost
sits on top, the light catches the rim (top-left bright, bottom-right glowing), and the app's
symbol floats on it in white with a soft glow. Auxo's own apps have theirs drawn ahead of time
(branding/gen-app-icons.py → /usr/share/auxo/icons-glass); every other app's is made on your PC
from its own icon by auxo-glassicons, into ~/.local/share/icons/Auxo-Glass, and again whenever
you install something (it watches for new apps while you're logged in).

It's on in the Mac style, and anywhere with Look → Icons → Liquid Glass.

  compose(glyph, c1, c2)          → the finished icon (PIL RGBA, 256×256)
  glyph_from_icon(img, accent)    → (white glyph, c1, c2) from any app icon (PIL RGBA)
  enabled(home, look, R)          → whether this user has glass icons
  build(home, look, R, force)     → make the icons for every installed app
Only Pillow is needed (and Qt's SVG plugin, through PyQt6, to read SVG icons).
"""
import colorsys
import glob
import json
import math
import os
import re

THEME = "Auxo-Glass"
GLASS_SRC = "/usr/share/auxo/icons-glass"      # Auxo's own apps, drawn ahead of time
SIZE = 256
WORK = 512                                     # drawn at twice the size, then scaled down (smooth edges)
VERSION = 1                                    # bump to remake everyone's icons
APP_DIRS = ("/usr/share/applications", "/usr/local/share/applications",
            "/var/lib/flatpak/exports/share/applications", "~/.local/share/flatpak/exports/share/applications",
            "~/.local/share/applications")
ICON_ROOTS = ("~/.local/share/icons", "~/.icons", "/usr/local/share/icons", "/usr/share/icons",
              "/var/lib/flatpak/exports/share/icons", "~/.local/share/flatpak/exports/share/icons")
PIXMAPS = "/usr/share/pixmaps"


# ── colour ────────────────────────────────────────────────────────────
def rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexc(c):
    return "#" + "".join(f"{max(0, min(255, round(v))):02x}" for v in c[:3])


def mix(a, b, t):
    a, b = (rgb(a) if isinstance(a, str) else a), (rgb(b) if isinstance(b, str) else b)
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def _hls(c):
    return colorsys.rgb_to_hls(*(v / 255 for v in c[:3]))


def _from_hls(h, l, s):
    return tuple(v * 255 for v in colorsys.hls_to_rgb(h % 1.0, max(0, min(1, l)), max(0, min(1, s))))


def vivid(c, light=0.58, sat_min=0.62):
    """The same hue, bright and saturated enough to read as coloured glass."""
    h, l, s = _hls(c)
    return _from_hls(h, (l + light) / 2, max(s, sat_min))


# ── the tile ──────────────────────────────────────────────────────────
def squircle(cx, cy, r, n=5.0, steps=220):
    pts = []
    for i in range(steps):
        a = 2 * math.pi * i / steps
        c, s = math.cos(a), math.sin(a)
        pts.append((cx + r * math.copysign(abs(c) ** (2 / n), c), cy + r * math.copysign(abs(s) ** (2 / n), s)))
    return pts


def _gradient(size, c_tl, c_br, c_mid=None):
    """A diagonal gradient, top-left → bottom-right."""
    from PIL import Image
    mid = c_mid or mix(c_tl, c_br, .5)
    g = Image.new("RGB", (2, 2))
    g.putdata([tuple(map(round, c_tl)), tuple(map(round, mid)), tuple(map(round, mid)), tuple(map(round, c_br))])
    return g.resize((size, size), Image.BILINEAR)


def compose(glyph, c1, c2, size=SIZE):
    """The glass tile in c1 → c2 with the glyph (RGBA, any size, square) floating on it."""
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
    W = WORK
    k = W / 128                                    # the tile is laid out on a 128 grid, like the SVG icons
    c1, c2 = (rgb(c1) if isinstance(c1, str) else c1), (rgb(c2) if isinstance(c2, str) else c2)
    v1, v2 = vivid(c1), vivid(c2)
    deep = mix(v2, (0, 0, 0), .45)

    mask = Image.new("L", (W, W), 0)
    ImageDraw.Draw(mask).polygon(squircle(64 * k, 64 * k, 57 * k), fill=255)

    # the glass: a pale gradient, then the app's colours swirling inside it
    body = _gradient(W, mix(v1, (255, 255, 255), .32), mix(v2, (255, 255, 255), .12), mix(v1, v2, .5)).convert("RGBA")
    blobs = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(blobs)
    for (cx, cy, rx, ry), col, a in (((24, 106, 50, 46), v2, 235), ((106, 20, 44, 40), mix(v1, (255, 255, 255), .25), 220),
                                     ((98, 100, 36, 28), mix(v2, (255, 255, 255), .3), 200), ((36, 34, 30, 26), v1, 190),
                                     ((70, 70, 22, 22), mix(v1, v2, .5), 120)):
        d.ellipse([(cx - rx) * k, (cy - ry) * k, (cx + rx) * k, (cy + ry) * k], fill=tuple(map(round, col)) + (a,))
    body.alpha_composite(blobs.filter(ImageFilter.GaussianBlur(15 * k)))

    # frost, and the light from the top-left
    frost = Image.linear_gradient("L").resize((W, W)).point(lambda v: round(70 - v * 52 / 255))   # paler at the top
    body.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), 255)] * 3, frost)))
    light = Image.radial_gradient("L").resize((round(150 * k), round(150 * k)))
    light = light.point(lambda v: max(0, round(255 - v * 1.6)))
    sheen = Image.new("L", (W, W), 0)
    sheen.paste(light, (round(-30 * k), round(-48 * k)))
    body.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), 255)] * 3, sheen.point(lambda v: round(v * .5)))))

    # an inner glow along the edge, and the rim catching the light
    edge = Image.new("L", (W, W), 0)
    ImageDraw.Draw(edge).line(squircle(64 * k, 64 * k, 57 * k) + [squircle(64 * k, 64 * k, 57 * k)[0]], fill=255,
                              width=round(9 * k))
    glow = ImageChops.multiply(edge.filter(ImageFilter.GaussianBlur(5 * k)), mask).point(lambda v: round(v * .5))
    body.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), 255)] * 3, glow)))
    rim = Image.new("L", (W, W), 0)
    ImageDraw.Draw(rim).line(squircle(64 * k, 64 * k, 56.2 * k) + [squircle(64 * k, 64 * k, 56.2 * k)[0]], fill=255,
                             width=round(1.6 * k))
    shine = _gradient(W, (255, 255, 255), (200, 200, 200), (40, 40, 40)).convert("L")   # bright corners, soft middle
    body.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), 255)] * 3, ImageChops.multiply(rim, shine))))

    # cut to the tile, with a soft shadow under it
    body.putalpha(ImageChops.multiply(mask, Image.new("L", (W, W), 246)))
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shadow = mask.filter(ImageFilter.GaussianBlur(4 * k)).point(lambda v: round(v * .3))
    out.paste((0, 0, 0, 255), (0, round(2.5 * k)), shadow)
    out.alpha_composite(body)

    # the symbol: a soft glow, a faint shadow, then the symbol itself
    g = glyph.convert("RGBA").resize((W, W), Image.LANCZOS)
    ga = g.getchannel("A")
    sh = Image.new("L", (W, W), 0)
    sh.paste(ga.filter(ImageFilter.GaussianBlur(3 * k)), (0, round(2.5 * k)))
    out.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), v) for v in map(round, deep)],
                                             ImageChops.multiply(sh.point(lambda v: round(v * .45)), mask))))
    halo = ga.filter(ImageFilter.GaussianBlur(4.5 * k)).point(lambda v: round(v * .6))
    out.alpha_composite(Image.merge("RGBA", (*[Image.new("L", (W, W), 255)] * 3, ImageChops.multiply(halo, mask))))
    g.putalpha(ImageChops.multiply(ga, mask))
    out.alpha_composite(g)
    return out.resize((size, size), Image.LANCZOS)


# ── a glyph from any app's icon ──────────────────────────────────────
def _fit(img, box):
    from PIL import Image
    bb = img.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if bb:
        img = img.crop(bb)
    w, h = img.size
    s = box / max(w, h)
    img = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
    canvas = Image.new("RGBA", (WORK, WORK), (0, 0, 0, 0))
    canvas.paste(img, ((WORK - img.width) // 2, (WORK - img.height) // 2), img)
    return canvas


def colours(img, accent=("#a78bfa", "#22d3ee")):
    """The icon's two main colours (its most coloured, then the most different hue); grey icons take the accent."""
    from PIL import Image
    small = img.convert("RGBA").resize((48, 48), Image.BILINEAR)
    px = [p[:3] for p in small.getdata() if p[3] > 140]
    if not px:
        return rgb(accent[0]), rgb(accent[1])
    q = Image.new("RGB", (len(px), 1))
    q.putdata(px)
    pal = q.quantize(8)
    pcols = pal.getpalette()[:24]
    found = []
    for count, idx in sorted(pal.getcolors() or [], reverse=True):
        c = tuple(pcols[idx * 3:idx * 3 + 3])
        h, l, s = _hls(c)
        if s > 0.25 and 0.12 < l < 0.92:
            found.append((s * math.sqrt(count), h, c))
    if not found:
        return rgb(accent[0]), rgb(accent[1])
    found.sort(reverse=True)
    _score, h1, c1 = found[0]
    for _s, h, c in found[1:]:
        if min(abs(h - h1), 1 - abs(h - h1)) > 0.08:
            return c1, c
    h, l, s = _hls(c1)
    return c1, _from_hls(h + 0.09, l * 0.85, s)       # one colour: its neighbour on the wheel


def _dominant(img):
    """The colour most of the icon is painted in, and how much of it (0-1)."""
    from PIL import Image
    small = img.resize((64, 64), Image.BILINEAR)
    px = [p[:3] for p in small.getdata() if p[3] > 200]
    if len(px) < 40:
        return None, 0.0
    q = Image.new("RGB", (len(px), 1))
    q.putdata(px)
    pal = q.quantize(6)
    count, idx = max(pal.getcolors())
    return tuple(pal.getpalette()[idx * 3:idx * 3 + 3]), count / len(px)


def glyph_from_icon(img, accent=("#a78bfa", "#22d3ee")):
    """A white glyph that keeps the icon's shapes and detail, plus its two colours."""
    from PIL import Image, ImageChops, ImageOps, ImageStat
    img = img.convert("RGBA")
    c1, c2 = colours(img, accent)
    img = _fit(img, 0.56 * WORK)
    a = img.getchannel("A")
    dom, share = _dominant(img)
    alpha, badge = None, False
    if dom and share > 0.42:
        # a badge or tile (a logo on a circle or square of one colour): the logo is what differs from it
        flat = Image.new("RGB", (WORK, WORK), dom)
        flat.paste(img.convert("RGB"), mask=a)
        diff = ImageChops.difference(flat, Image.new("RGB", (WORK, WORK), dom)).convert("L")
        alpha = diff.point(lambda v: min(255, round(max(0, v - 14) * 3.4)))
        bb = a.getbbox() or (0, 0, WORK, WORK)
        cover = ImageStat.Stat(alpha.crop(bb)).mean[0] / 255
        badge = cover >= 0.04
        if badge:                                  # the badge itself stays, faintly, under its logo
            alpha = ImageChops.lighter(alpha, a.point(lambda v: round(v * .3)))
        else:                                      # the colour IS the logo (nothing on it): use the shape
            alpha = None
    if alpha is None:
        # a shaped icon: its outline, with the light parts strong and the dark parts faint (keeps its detail)
        norm = ImageOps.autocontrast(img.convert("RGB").convert("L"), cutoff=2)
        alpha = ImageChops.multiply(a, norm.point(lambda v: round(95 + v * 160 / 255)))
    glyph = Image.merge("RGBA", (*[Image.new("L", (WORK, WORK), 255)] * 3, alpha))
    return glyph, c1, c2


# ── which icons, from where ──────────────────────────────────────────
def enabled(home, look, R=lambda x: x):
    """Liquid Glass icons: picked in Look, or the Mac style (unless Auxo Mono is picked)."""
    if look.get("icons") == "glass":
        return True
    if look.get("icons") == "mono":
        return False
    try:
        with open(R(f"{home}/.config/auxo/shell.json")) as f:
            return json.load(f).get("layout") == "mac"
    except (OSError, ValueError, AttributeError):
        return False


def theme_dir(home):
    return f"{home}/.local/share/icons/{THEME}"


def index_theme(inherits):
    return ("[Icon Theme]\nName=Auxo Glass\nComment=Liquid Glass icons for every app (made by auxo-glassicons)\n"
            f"Inherits={inherits},hicolor\nDirectories=256x256/apps\n\n"
            "[256x256/apps]\nSize=256\nType=Scalable\nMinSize=16\nMaxSize=512\nContext=Applications\n")


def _expand(p, home):
    return p.replace("~", home, 1) if p.startswith("~") else p


def app_icons(home, R=lambda x: x):
    """{icon name: .desktop file} for every app that shows up in the menus."""
    out = {}
    for d in APP_DIRS:
        for f in sorted(glob.glob(R(_expand(d, home)) + "/*.desktop")):
            try:
                text = open(f, errors="replace").read()
            except OSError:
                continue
            entry = text.split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
            if re.search(r"^(NoDisplay|Hidden)\s*=\s*true", entry, re.M | re.I):
                continue
            m = re.search(r"^Icon\s*=\s*(.+)$", entry, re.M)
            if m:
                name = m.group(1).strip()
                if name and "/" not in name:             # absolute paths can't be themed
                    out.setdefault(name, f)
    return out


def find_icon(name, home, R=lambda x: x, prefer=("hicolor",)):
    """The best-looking file for an icon name: the app's own (hicolor) first, then any theme, then pixmaps."""
    roots = [R(_expand(r, home)) for r in ICON_ROOTS]
    for theme in list(prefer) + ["Papirus", "Papirus-Dark", "Adwaita"]:
        for root in roots:
            base = f"{root}/{theme}"
            if not os.path.isdir(base):
                continue
            for sub in ("scalable/apps", "512x512/apps", "256x256/apps", "192x192/apps", "128x128/apps",
                        "96x96/apps", "64x64/apps", "48x48/apps", "32x32/apps", "64x64", "48x48"):
                for ext in (".svg", ".png"):
                    p = f"{base}/{sub}/{name}{ext}"
                    if os.path.exists(p):
                        return p
    for ext in (".svg", ".png", ".xpm"):
        p = R(f"{PIXMAPS}/{name}{ext}")
        if os.path.exists(p):
            return p
    return None


def load_icon(path):
    """An icon file as PIL RGBA (SVGs through Qt's SVG support, or rsvg-convert)."""
    from PIL import Image
    if path.endswith(".svg"):
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PyQt6.QtCore import QSize
            from PyQt6.QtGui import QGuiApplication, QImage, QImageReader
            if QGuiApplication.instance() is None:
                load_icon.app = QGuiApplication([])    # keep it alive
            r = QImageReader(path)
            r.setScaledSize(QSize(WORK, WORK))
            q = r.read()
            if not q.isNull():
                q = q.convertToFormat(QImage.Format.Format_RGBA8888)
                return Image.frombuffer("RGBA", (q.width(), q.height()), bytes(q.constBits().asstring(q.sizeInBytes())),
                                        "raw", "RGBA", q.bytesPerLine(), 1).copy()
        except Exception:                              # no PyQt6 / no SVG plugin: try rsvg-convert
            pass
        import subprocess
        import tempfile
        with tempfile.NamedTemporaryFile(suffix=".png") as t:
            if subprocess.run(["rsvg-convert", "-w", str(WORK), "-h", str(WORK), "-a", path, "-o", t.name],
                              capture_output=True).returncode == 0:
                return Image.open(t.name).convert("RGBA")
        return None
    try:
        return Image.open(path).convert("RGBA")
    except (OSError, ValueError):
        return None


def build(home, look, R=lambda x: x, force=False, accent=("#a78bfa", "#22d3ee"), inherits="Papirus-Dark", log=None):
    """Make (or refresh) ~/.local/share/icons/Auxo-Glass. Only new or changed icons are redrawn."""
    base = R(theme_dir(home))
    apps_dir = f"{base}/256x256/apps"
    os.makedirs(apps_dir, exist_ok=True)
    with open(f"{base}/index.theme", "w") as f:
        f.write(index_theme(inherits))
    manifest_path = f"{base}/.made.json"
    try:
        with open(manifest_path) as f:
            made = json.load(f)
    except (OSError, ValueError):
        made = {}
    if made.get("version") != VERSION or force:
        made = {"version": VERSION}
    done = skipped = 0
    for name in sorted(app_icons(home, R)):
        own = R(f"{GLASS_SRC}/{name}.png")
        src = own if os.path.exists(own) else find_icon(name, home, R)
        if not src:
            continue
        try:
            stamp = f"{src}:{os.path.getmtime(src)}"
        except OSError:
            continue
        out = f"{apps_dir}/{name}.png"
        if made.get(name) == stamp and os.path.exists(out):
            skipped += 1
            continue
        try:
            if src == own:
                import shutil
                shutil.copyfile(own, out)
            else:
                img = load_icon(src)
                if img is None:
                    continue
                glyph, c1, c2 = glyph_from_icon(img, accent)
                compose(glyph, c1, c2).save(out)
        except Exception as e:                         # one broken icon never stops the rest
            if log:
                log(f"{name}: {e}")
            continue
        made[name] = stamp
        done += 1
    with open(manifest_path, "w") as f:
        json.dump(made, f)
    try:
        os.utime(base)                                 # apps notice the theme changed
    except OSError:
        pass
    return done, skipped


def signature(home, R=lambda x: x):
    """Changes whenever an app is installed or removed (the app folders' times)."""
    sig = []
    for d in APP_DIRS:
        p = R(_expand(d, home))
        try:
            sig.append(f"{p}:{os.stat(p).st_mtime}")
        except OSError:
            pass
    return "|".join(sig)
