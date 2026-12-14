"""Auxo's wallpapers follow your theme (5.10).

Pick any Auxo wallpaper, then change the theme: the wallpaper changes with it.

  · The scenes made for one accent (Bloodmoon, the moods, the old gradients) swap for your accent's own when
    the theme changes (picking Frost while you're on blood gets you Frost, until you change the theme).
  · Every other Auxo wallpaper is recoloured: its main colour (the red neon, the glow, the lights) turns to
    your accent's, keeping the light, shadows and reflections. If the picture is all one colour family (most
    of the 3D logo renders) everything shifts together; if it has other colours too (the arcade's screens,
    the bar's bottles, Axo's sky) only the main colour moves.
  · Scenes that are about their own colours (a sunset, pastel hills, a planet: KEEP) stay as they are.
  · Your own pictures are never touched, and the original stays in /usr/share/wallpapers.

The variants are made once per wallpaper and accent, in ~/.cache/auxo/walls/ACCENT/, by apply_user when the
theme changes (it needs Pillow, which comes with the Auxo shell; without it the wallpaper stays as it is).

  variant(home, wall, accent, picked)    → the path the desktop should show (may not exist yet)
  ensure(home, wall, accent, R, picked)  → makes it if needed; the path to show
  recolour(src, dst, accent)             → True when written
"""
import colorsys
import os

from auxo_accents import ACCENTS, DEFAULT, SCENES, scene_file

WALLDIR = "/usr/share/wallpapers"
CACHE = ".cache/auxo/walls"
LEAVE = ("auxo-occasion-",)                          # festive ones keep their own colours
# 5.10.5: scenes made of several colours on purpose; turning them to one accent spoils them
KEEP = {f"auxo-{n}.jpg" for n in ("liquid", "hills", "lakeside", "orbit", "lowpoly", "waves", "bokeh")}
MOODS = {scene_file(a) for a in SCENES}              # one per accent: swap, don't recolour
GRADIENTS = {f"auxo-{a}.png" for a in ACCENTS}        # AUXO 4's gradient per accent: the same


def themable(wall):
    name = os.path.basename(wall or "")
    return (bool(wall) and os.path.dirname(wall) == WALLDIR and name.startswith("auxo-")
            and not name.startswith(LEAVE) and name not in KEEP)


def variant(home, wall, accent, picked=None):
    """Where the desktop's wallpaper should come from for this accent (None: show `wall` itself).
    picked: the accent you had when you chose it. A scene made for one accent (Frost, Bloodmoon…) is what
    you chose until the theme changes from that; then it follows the theme."""
    accent = accent if accent in ACCENTS else DEFAULT
    if not themable(wall):
        return None
    name = os.path.basename(wall)
    if name in MOODS or name in GRADIENTS:
        if not picked or picked == accent:
            return None
        return f"{WALLDIR}/{scene_file(accent)}" if name in MOODS else f"{WALLDIR}/auxo-{accent}.png"
    if not home:
        return None
    stem, ext = os.path.splitext(name)
    return f"{home}/{CACHE}/{accent}/{stem}{'.png' if ext.lower() == '.png' else '.jpg'}"


def _hsv(hexc):
    h = hexc.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hsv(r, g, b)


def analyse(im):
    """(main hue 0–1, its typical saturation, share of the colourful pixels near it) or None (no colour)."""
    small = im.convert("RGB")
    small.thumbnail((160, 160))
    hsv = small.convert("HSV")
    bins = [0.0] * 72
    sat = [0.0] * 72
    total = 0.0
    for h, s, v in hsv.getdata():
        if s < 70 or v < 50:
            continue
        w = (s / 255) * (v / 255)
        b = h * 72 // 256
        bins[b] += w
        sat[b] += w * s / 255
        total += w
    if total < 1e-6:
        return None
    smooth = [sum(bins[(i + k) % 72] for k in (-2, -1, 0, 1, 2)) for i in range(72)]
    top = max(range(72), key=lambda i: smooth[i])
    # Auxo's wallpapers are red by design: when red is a real part of the picture (Axo, a fire, the neon)
    # that's the colour that follows the theme, even if the sky is bigger
    reds = [i for i in list(range(64, 72)) + list(range(0, 6))]       # about 320°–30°
    red_top = max(reds, key=lambda i: smooth[i])
    if sum(bins[i] for i in reds) / total >= 0.12:
        top = red_top
    near = sum(bins[(top + k) % 72] for k in range(-7, 8))   # ±35°
    s_top = sum(sat[(top + k) % 72] for k in range(-3, 4)) / max(1e-6, sum(bins[(top + k) % 72] for k in range(-3, 4)))
    return (top + 0.5) / 72, s_top, near / total


def recolour(src, dst, accent):
    try:
        from PIL import Image
    except ImportError:
        return False
    a_hex = ACCENTS.get(accent, ACCENTS[DEFAULT])[0]
    ah, as_, _av = _hsv(a_hex)
    im = Image.open(src).convert("RGB")
    found = analyse(im)
    if found is None:
        return False
    hue, s_main, share = found
    d = ((ah - hue + 0.5) % 1.0) - 0.5                        # the turn, -0.5…0.5 of the colour wheel
    sat_k = min(1.0, as_ / max(0.05, s_main))                 # pale accents (ice, sakura, mono): softer colour
    if abs(d) < 12 / 360 and sat_k > 0.8:
        im.save(dst, quality=92) if dst.endswith(".jpg") else im.save(dst)
        return True
    every = share > 0.95                                      # one colour family: turn the whole wheel

    def weight(h):                                            # how much of the turn a hue gets (0–1)
        if every:
            return 1.0
        dist = abs(((h / 256 - hue + 0.5) % 1.0) - 0.5) * 360
        return 1.0 if dist < 28 else max(0.0, 1 - (dist - 28) / 22)

    wl = [weight(h) for h in range(256)]
    hue_lut = [int(round((h + d * 256 * wl[h]) % 256)) for h in range(256)]
    H, S, V = im.convert("HSV").split()
    H2 = H.point(hue_lut)
    if sat_k < 0.98:
        S_soft = S.point([int(s * sat_k) for s in range(256)])
        mask = H.point([int(255 * w) for w in wl])
        S = Image.composite(S_soft, S, mask)
    out = Image.merge("HSV", (H2, S, V)).convert("RGB")
    tmp = dst + ".part"
    out.save(tmp, "JPEG" if dst.endswith(".jpg") else "PNG", quality=92, optimize=True)
    os.replace(tmp, dst)
    return True


def ensure(home, wall, accent, R=lambda p: p, picked=None):
    """The wallpaper to show for this accent, made now if it's a recoloured one that isn't there yet."""
    v = variant(home, wall, accent, picked)
    if v is None:
        return wall
    if v.startswith(WALLDIR):
        return v if os.path.exists(R(v)) else wall
    dst = R(v)
    src = R(wall)
    if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
        return v
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        ok = recolour(src, dst, accent)
    except (OSError, ValueError):
        ok = False
    if not ok:
        return wall
    try:                                                      # made by root for you: make it yours
        st = os.stat(R(home))
        for p in (dst, os.path.dirname(dst), os.path.dirname(os.path.dirname(dst))):
            os.chown(p, st.st_uid, st.st_gid)
    except OSError:
        pass
    return v
