"""Accent colour engine: one colour, applied everywhere
(GRUB menu, login screen, MOTD, terminals, bars, notifications, KDE/GNOME accents)."""
import os
import re
import shutil

from auxo_accents import ACCENTS, DEFAULT, hex_to_rgb
from auxo_core import (R, ROOT, DRY, log, warn, run, have, read_conf, write_conf, write_file, set_kv,
                       home_of, chown)
from auxo_desktops import GNOME_ACCENT
import auxo_look

WALLDIR = "/usr/share/wallpapers"
GRUB_THEME = "/usr/share/grub/themes/auxo"


def current():
    a = read_conf().get("ACCENT", DEFAULT)
    return a if a in ACCENTS else DEFAULT


def colors(accent, mode="dark"):
    """The Auxo palette for an accent, dark (default) or light."""
    return auxo_look.palette(accent, mode)


# ── system level ──────────────────────────────────────────────────────
def _solid_png(path, rgb):
    """Write a tiny solid-colour PNG without Pillow (used for GRUB selection pixmaps)."""
    import struct
    import zlib
    w = h = 4
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
        chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(data)


# GRUB themes (auxo-tweak grub-theme NAME): name → (what it looks like, background, colours).
# Colours not given come from the accent. Backgrounds are Auxo's own wallpapers.
GRUB_STYLES = {
    "auxo": ("Pixel: your accent's pixel scene, pixel type", "auxo-bloodmoon.png",
             {"bg": "#08080a", "fg": "#ecebee", "muted": "#8a8590"}),
    "accent": ("Gradient: your accent colour on a plain gradient", "auxo-{accent}.png", {}),
    "windows": ("Light, on the Bloom wallpaper", "auxo-bloom.jpg",
                {"fg": "#1d1d24", "muted": "#3c4250", "bg": "#e4e9ef", "selfg": "#ffffff"}),
    "mac": ("Glassy blue, on the Lagoon wallpaper", "auxo-lagoon.jpg",
            {"fg": "#ffffff", "muted": "#e6eefc", "sel": "#2f6fe0", "selfg": "#ffffff"}),
    "neon": ("Synthwave: pink and cyan on a neon horizon", "auxo-neon.jpg",
             {"fg": "#bff6ff", "muted": "#22e6ff", "accent": "#ff2bd6", "sel": "#ff2bd6", "selfg": "#090914",
              "bg": "#090914"}),
    "zen": ("Calm: misty mountains, dark text", "auxo-zen.jpg",
            {"fg": "#2b2d27", "muted": "#5c6258", "accent": "#4c5d4f", "sel": "#4c5d4f", "selfg": "#f3eee4",
             "bg": "#e9e3d6"}),
    "candy": ("Pastel pink and lilac", "auxo-candy.jpg",
              {"fg": "#4a3a5c", "muted": "#6a4f8a", "accent": "#e86aa8", "sel": "#ff8fc6", "selfg": "#ffffff",
               "bg": "#efe3ff"}),
    "minimal": ("Black, white text, nothing else", None,
                {"fg": "#d0d0d0", "muted": "#707070", "accent": "#ffffff", "sel": "#ffffff", "selfg": "#000000",
                 "bg": "#000000"}),
}


def grub_palette(accent, style="auxo"):
    c = dict(colors(accent))
    c["sel"], c["selfg"] = c["accent"], c["bg"]
    for k, v in GRUB_STYLES.get(style, GRUB_STYLES["auxo"])[2].items():
        c[k] = v
    return c


GRUB_LOGO = """+ image {
    top = 9%
    left = 50%-48
    width = 96
    height = 96
    file = "logo.png"
}
"""


# AUXO 5: GRUB in the pixel fonts. GRUB only reads its own .pf2 bitmap fonts: grub-mkfont makes
# them from the TTFs Auxo ships (once per theme apply; Unifont when grub-mkfont isn't there).
GRUB_FONTS = {"title": ("/usr/share/fonts/auxo/PixelifySans-Bold.ttf", 48),
              "menu": ("/usr/share/fonts/auxo/PixelifySans-Regular.ttf", 24),
              "small": ("/usr/share/fonts/auxo/DepartureMono-Regular.otf", 16)}
GRUB_FONT_NAME = {"title": "Auxo Pixel Bold 48", "menu": "Auxo Pixel Normal 24", "small": "Auxo Mono Normal 16"}
# ready-made by branding/gen-grub-fonts.py (Void's grub has no grub-mkfont)
GRUB_FONT_FILES = {"title": "auxo-pixel-bold-48.pf2", "menu": "auxo-pixel-normal-24.pf2", "small": "auxo-mono-normal-16.pf2"}


def grub_fonts(d):
    """Put the .pf2 fonts in the theme folder; returns {role: font name} (empty: GRUB's Unifont)."""
    shipped = {r: R(f"/usr/share/auxo/grub/{f}") for r, f in GRUB_FONT_FILES.items()}
    if all(os.path.exists(p) for p in shipped.values()):
        for role, p in shipped.items():
            shutil.copyfile(p, os.path.join(d, os.path.basename(p)))
        return dict(GRUB_FONT_NAME)
    mk = "grub-mkfont" if have("grub-mkfont") else ("grub2-mkfont" if have("grub2-mkfont") else None)
    if not mk:
        return {}
    out = {}
    for role, (src, size) in GRUB_FONTS.items():
        if not os.path.exists(R(src)):
            return {}
        name = "Auxo Mono" if role == "small" else "Auxo Pixel"
        if run([mk, "-s", str(size), "-n", name, "-o", os.path.join(d, f"auxo-{role}.pf2"), R(src)], check=False) != 0:
            return {}
        out[role] = f"{name} {'Bold' if role == 'title' else 'Regular'} {size}"
    return out


def pixel_logo_png(path, accent, accent2, scale=5):
    """auxo-fetch's logo as a PNG (no Pillow needed): crisp pixels, accent2 at the top → accent."""
    import struct
    import zlib
    sys_path = os.path.dirname(os.path.abspath(__file__))
    import sys
    if sys_path not in sys.path:
        sys.path.insert(0, sys_path)
    from auxo_ui import logo_bits
    bits = logo_bits()
    rows, cols = len(bits), len(bits[0])
    top, bot = hex_to_rgb(accent2), hex_to_rgb(accent)
    raw = bytearray()
    for y in range(rows * scale):
        t = (y // scale) / max(1, rows - 1)
        col = bytes(int(a + (b - a) * t) for a, b in zip(top, bot))
        raw.append(0)
        for x in range(cols * scale):
            raw += col + b"\xff" if bits[y // scale][x // scale] else b"\x00\x00\x00\x00"

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", cols * scale, rows * scale, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(data)
    return cols * scale, rows * scale


def grub_theme_bloodmoon(c, fonts, logo_size, background="background.png"):
    """The pixel boot menu: the logo, Auxo in pixel type, the version, a square accent selection."""
    big = fonts.get("title", "Unifont Regular 16")
    menu = fonts.get("menu", "Unifont Regular 16")
    small = fonts.get("small", "Unifont Regular 16")
    lw, lh = logo_size
    img = f'desktop-image: "{background}"\ndesktop-image-scale-method: "crop"\n' if background else ""
    return f'''# Auxo pixel GRUB theme — generated by auxo-tweak (auxo-tweak grub-theme NAME)
title-text: ""
{img}desktop-color: "{c['bg']}"
terminal-font: "{small}"
terminal-box: "term_*.png"

+ image {{
    top = 10%
    left = 50%-{lw // 2}
    width = {lw}
    height = {lh}
    file = "logo.png"
}}
+ label {{
    top = 10%+{lh + 18}
    left = 0
    width = 100%
    align = "center"
    text = "Auxo"
    color = "{c['fg']}"
    font = "{big}"
}}
+ label {{
    top = 10%+{lh + 84}
    left = 0
    width = 100%
    align = "center"
    text = "5.10 Ember"
    color = "{c['accent']}"
    font = "{small}"
}}
+ boot_menu {{
    left = 33%
    top = 50%
    width = 34%
    height = 30%
    item_font = "{menu}"
    selected_item_font = "{menu}"
    item_color = "{c['fg']}"
    selected_item_color = "{c['selfg']}"
    item_height = 40
    item_padding = 14
    item_spacing = 4
    icon_width = 0
    icon_height = 0
    selected_item_pixmap_style = "select_*.png"
    menu_pixmap_style = "menu_*.png"
}}
+ label {{
    top = 88%
    left = 0
    width = 100%
    align = "center"
    id = "__timeout__"
    text = "Starting in %d s      ↑↓ choose   E edit   C console"
    color = "{c['muted']}"
    font = "{small}"
}}
'''


def grub_theme_txt(c, logo=False, background="background.png"):
    img = f'desktop-image: "{background}"\ndesktop-image-scale-method: "crop"\n' if background else ""
    head = GRUB_LOGO if logo else (
        '+ label {\n    top = 12%\n    left = 0\n    width = 100%\n    align = "center"\n    text = "auxo"\n'
        f'    color = "{c["accent"]}"\n    font = "Unifont Regular 16"\n}}\n')
    return f'''# Auxo GRUB theme — generated by auxo-tweak (auxo-tweak grub-theme NAME), edits will be overwritten
title-text: ""
{img}desktop-color: "{c['bg']}"
terminal-font: "Unifont Regular 16"
terminal-left: "0"
terminal-top: "0"
terminal-width: "100%"
terminal-height: "100%"
terminal-border: "0"

{head}
+ boot_menu {{
    left = 30%
    top = 34%
    width = 40%
    height = 40%
    item_color = "{c['fg']}"
    selected_item_color = "{c['selfg']}"
    item_height = 34
    item_padding = 10
    item_spacing = 6
    icon_width = 0
    icon_height = 0
    selected_item_pixmap_style = "select_*.png"
}}

+ label {{
    top = 82%
    left = 0
    width = 100%
    align = "center"
    id = "__timeout__"
    text = "Booting in %d s  —  ↑↓ choose · e edit · c console"
    color = "{c['muted']}"
    font = "Unifont Regular 16"
}}
'''


def apply_grub(accent, mkconfig=True, style=None):
    style = style or read_conf().get("GRUB_STYLE", "auxo")
    style = style if style in GRUB_STYLES else "auxo"
    c = grub_palette(accent, style)
    d = R(GRUB_THEME)
    os.makedirs(d, exist_ok=True)
    for old in ("background.png", "background.jpg"):
        if os.path.exists(os.path.join(d, old)):
            os.remove(os.path.join(d, old))
    background = None
    bg = GRUB_STYLES[style][1]
    if style == "auxo":                                 # your accent's pixel scene (Bloodmoon, Frost, …)
        from auxo_accents import scene_file
        bg = scene_file(accent)
    if bg:
        wall = R(f"{WALLDIR}/{bg.format(accent=accent)}")
        if os.path.exists(wall):
            # GRUB picks the image loader by the file's extension: keep it (png or jpg)
            background = "background" + os.path.splitext(wall)[1]
            shutil.copyfile(wall, os.path.join(d, background))
    for part in ("c", "n", "s", "e", "w", "ne", "nw", "se", "sw"):
        _solid_png(os.path.join(d, f"select_{part}.png"), hex_to_rgb(c["sel"]))
    if style == "auxo":                                 # AUXO 5 Bloodmoon: pixel logo and fonts
        size = pixel_logo_png(os.path.join(d, "logo.png"), c["accent"], c["accent2"])
        for part in ("c", "n", "s", "e", "w", "ne", "nw", "se", "sw"):
            _solid_png(os.path.join(d, f"menu_{part}.png"), (8, 8, 10))
            _solid_png(os.path.join(d, f"term_{part}.png"), (8, 8, 10))
        write_file(f"{GRUB_THEME}/theme.txt", grub_theme_bloodmoon(c, grub_fonts(d), size, background))
    else:
        logo = R("/usr/share/pixmaps/auxo-logo-96.png")   # GRUB draws images at their own size
        if os.path.exists(logo):
            shutil.copyfile(logo, os.path.join(d, "logo.png"))
        write_file(f"{GRUB_THEME}/theme.txt", grub_theme_txt(c, os.path.exists(logo), background))
    if os.path.exists(R("/etc/default/grub")):
        set_kv("/etc/default/grub", "GRUB_THEME", f"{GRUB_THEME}/theme.txt")
        set_kv("/etc/default/grub", "GRUB_GFXMODE", "auto")
        set_kv("/etc/default/grub", "GRUB_TERMINAL_OUTPUT", "gfxterm")
        set_kv("/etc/default/grub", "GRUB_DISTRIBUTOR", "Auxo")
        # GRUB reads theme.txt + the images at every boot, so a theme change only needs a grub.cfg
        # rebuild when the theme isn't wired in yet, or a jpg background needs the jpeg loader
        cfg = R("/boot/grub/grub.cfg")
        text_cfg = open(cfg, errors="ignore").read() if os.path.exists(cfg) else ""
        wired = f"{GRUB_THEME}/theme.txt" in text_cfg and (background != "background.jpg" or "jpeg" in text_cfg)
        if mkconfig and not wired and have("grub-mkconfig") and os.path.exists(R("/boot/grub")):
            grub_mkconfig()


def grub_mkconfig():
    """Rebuild grub.cfg safely: one run at a time (grub-btrfsd can start its own),
    with a single retry if another run removed grub.cfg.new underneath us."""
    cmd = ["flock", "-w", "120", "/run/lock/auxo-grub.lock", "grub-mkconfig", "-o", "/boot/grub/grub.cfg"]
    if run(cmd, check=False) != 0:
        import time
        time.sleep(3)
        if run(cmd, check=False) != 0:
            log("grub-mkconfig failed — your old boot menu is untouched; run 'sudo grub-mkconfig -o /boot/grub/grub.cfg' to see why")
            return False
    return True


# nearest terminal colour for each accent (tuigreet draws with the 16 ANSI colours)
TUI_COLOR = {"violet": "magenta", "cyan": "cyan", "emerald": "green", "amber": "yellow",
             "rose": "red", "blue": "blue", "mono": "white", "blood": "red", "toxic": "green",
             "ember": "yellow", "sakura": "magenta", "gold": "yellow", "ice": "cyan"}


def greetd_config(accent, cmd=None):
    c = TUI_COLOR.get(accent, "magenta")
    theme = f"border={c};title={c};greet=white;prompt={c};input=white;action={c};button={c};time=darkgray;text=gray"
    args = ["tuigreet", "--time", "--remember", "--remember-user-session",
            "--greeting 'Auxo GNU/Linux'", f"--theme '{theme}'",
            "--sessions /usr/share/wayland-sessions", "--xsessions /usr/share/xsessions",
            "--xsession-wrapper 'startx /usr/bin/env'"]
    if cmd:
        args.append(f"--cmd '{cmd}'")
    command = " ".join(args).replace('"', '\\"')
    return ("# written by auxo-tweak — text login (greetd + tuigreet)\n"
            # vt 7: Void runs agetty (text logins) on tty1-6. Sharing tty1 with it split every
            # keystroke between the two, so passwords typed at the login screen came out wrong.
            "[terminal]\nvt = 7\n\n"
            f'[default_session]\ncommand = "{command}"\nuser = "_greeter"\n')


def apply_login(accent):
    """The login screen in the accent colour: SDDM with Auxo's theme (5.6+), or the old text login
    (greetd + tuigreet) on systems that haven't moved to SDDM yet."""
    if os.path.exists(R("/usr/bin/sddm")):
        apply_sddm(accent)
    if os.path.isdir(R("/etc/greetd")) and os.path.exists(R("/usr/bin/tuigreet")):
        from auxo_desktops import DESKTOPS
        d = DESKTOPS.get(read_conf().get("DESKTOP", ""), {})
        write_file("/etc/greetd/config.toml", greetd_config(accent, d.get("cmd")))


SDDM_THEME = "/usr/share/sddm/themes/auxo"


def sddm_config():
    """SDDM itself: Auxo's theme, the greeter on X11 (works with every driver, NVIDIA too), remember
    who logged in and with which desktop, and Num Lock left as the firmware set it."""
    theme = "auxo" if os.path.exists(R(f"{SDDM_THEME}/Main.qml")) else ""
    return ("# written by auxo-tweak: the Auxo login screen\n"
            "[General]\nDisplayServer=x11\nInputMethod=\nNumlock=none\n\n"
            f"[Theme]\nCurrent={theme}\nCursorTheme=Adwaita\nCursorSize=24\n\n"
            "[Users]\nRememberLastUser=true\nRememberLastSession=true\nMinimumUid=1000\nMaximumUid=60000\n\n"
            "[X11]\nServerArguments=-nolisten tcp -background none\n")


def login_style():
    """The login screen's style: the style picked by whoever is changing it (or the first user)."""
    import auxo_core
    import auxo_lock
    users = [u for u in [auxo_core.invoking_user()] if u] + auxo_core.normal_users()
    for u in users:
        st = auxo_lock.layout_of(R(home_of(u)))
        if st:
            return st if st in ("windows", "mac", "retro") else "auxo"
    return "auxo"


def apply_sddm(accent):
    """SDDM's config and the Auxo theme's colours + wallpaper (theme.conf.user). Never point SDDM at a
    theme that isn't installed: SDDM would show an error screen instead of a login."""
    if not os.path.exists(R("/usr/bin/sddm")):
        return
    from auxo_accents import scene_file
    write_file("/etc/sddm.conf.d/10-auxo.conf", sddm_config())
    if os.path.exists(R(f"{SDDM_THEME}/Main.qml")):
        wall = f"{WALLDIR}/{scene_file(accent)}"
        if not os.path.exists(R(wall)):
            wall = f"{WALLDIR}/auxo-{accent}.png"
        clock = "12h" if read_conf().get("CLOCK", "") == "12h" else "24h"
        write_file(f"{SDDM_THEME}/theme.conf.user",
                   f"[General]\nbackground={wall}\naccent={ACCENTS[accent][0]}\nclock={clock}\nstyle={login_style()}\n")


def motd(accent):
    r, g, b = hex_to_rgb(ACCENTS[accent][0])
    r2, g2, b2 = hex_to_rgb(ACCENTS[accent][1])
    c1, c2, rs = f"\033[38;2;{r};{g};{b}m", f"\033[38;2;{r2};{g2};{b2}m", "\033[0m"
    ver = ""
    try:
        d = dict(l.rstrip().split("=", 1) for l in open(R("/etc/os-release")) if "=" in l)
        ver = d.get("VERSION", "").strip('"') if d.get("ID") == "auxo" else ""
    except OSError:
        pass
    return (f"\n{c1}      /\\       {rs}\033[1mAuxo GNU/Linux{rs} {ver}\n"
            f"{c1}     /  \\      {rs}  auxo-update  update everything (snapshot first)\n"
            f"{c2}    / /\\ \\     {rs}  auxo-tweak   change the desktop, colours, kernel …\n"
            f"{c2}   /_/  \\_\\    {rs}  auxo-fetch   system info\n\n")


def splash_installed():
    return any(os.path.exists(R(p)) for p in ("/usr/bin/plymouthd", "/usr/sbin/plymouthd"))


def apply_splash(accent, force=False):
    """The Plymouth boot splash in this accent (only when Plymouth is installed)."""
    if not (force or splash_installed()):
        return False
    import auxo_plymouth
    root = "" if ROOT == "/" else ROOT.rstrip("/")
    try:
        auxo_plymouth.write_theme(accent, root=root)
        auxo_plymouth.write_conf(root=root)
    except OSError as e:
        warn(f"boot splash not updated: {e}")
        return False
    return True


def apply_system(accent, mkconfig=True):
    if accent not in ACCENTS:
        raise ValueError(f"unknown accent '{accent}'. choose: {', '.join(ACCENTS)}")
    write_conf({"ACCENT": accent})
    apply_grub(accent, mkconfig)
    apply_sddm(accent)
    apply_login(accent)
    write_file("/etc/motd", motd(accent))
    apply_splash(accent)
    import auxo_kde
    auxo_kde.apply_system(accent)
    log(f"system accent → {accent} ({ACCENTS[accent][0]})")


# ── per-user ──────────────────────────────────────────────────────────
def user_color_files(accent, mode="dark"):
    c = colors(accent, mode)
    a, a2 = c["accent"].lstrip("#"), c["accent2"].lstrip("#")
    r, g, b = hex_to_rgb(c["accent"])
    return {
        "colors.css": "".join(f"@define-color {k} {v};\n" for k, v in c.items()),
        "colors-hyprland.conf": f"$accent = rgb({a})\n$accent2 = rgb({a2})\n$inactive = rgba({c['inactive'].lstrip('#')}aa)\n",  # hyprlock
        "hypr_colors.lua": f'-- generated by auxo-tweak\nreturn {{ accent = "rgb({a})", accent2 = "rgb({a2})", inactive = "rgba(2a2a38aa)" }}\n',  # hyprland.lua
        "colors-sway": f"set $accent {c['accent']}\nset $accent2 {c['accent2']}\nset $bg {c['bg']}\nset $fg {c['fg']}\nset $muted {c['muted']}\n",
        "colors-i3": f"set $accent {c['accent']}\nset $accent2 {c['accent2']}\nset $bg {c['bg']}\nset $fg {c['fg']}\nset $muted {c['muted']}\n",
        "colors-polybar.ini": "[auxo]\n" + "".join(f"{k} = {v}\n" for k, v in c.items()),
        "colors.rasi": "* {\n" + "".join(f"    {k}: {v};\n" for k, v in c.items()) + "}\n",
        "colors-kitty.conf": f"background {c['bg']}\nforeground {c['fg']}\ncursor {c['accent']}\nselection_background {c['accent']}\n"
                             f"selection_foreground {c['bg']}\nactive_border_color {c['accent']}\nactive_tab_background {c['accent']}\n"
                             f"active_tab_foreground {c['bg']}\ncolor5 {c['accent']}\ncolor13 {c['accent']}\ncolor6 {c['accent2']}\ncolor14 {c['accent2']}\n",
        "colors-foot.ini": f"[colors-dark]\nbackground={c['bg'].lstrip('#')}\nforeground={c['fg'].lstrip('#')}\n"
                           f"regular5={a}\nbright5={a}\nregular6={a2}\nbright6={a2}\nselection-background={a}\nselection-foreground={c['bg'].lstrip('#')}\n",
        "colors-alacritty.toml": f"[colors.primary]\nbackground = \"{c['bg']}\"\nforeground = \"{c['fg']}\"\n"
                                 f"[colors.cursor]\ncursor = \"{c['accent']}\"\n[colors.normal]\nmagenta = \"{c['accent']}\"\ncyan = \"{c['accent2']}\"\n"
                                 f"[colors.bright]\nmagenta = \"{c['accent']}\"\ncyan = \"{c['accent2']}\"\n",
        "dunst.conf": f"[global]\nframe_color = \"{c['accent']}\"\n[urgency_normal]\nbackground = \"{c['bg2']}\"\nforeground = \"{c['fg']}\"\n",
        "accent": f"{accent}\n{c['accent']}\n{r},{g},{b}\n",
    }


def mako_config(accent, look=None):
    look = look or auxo_look.DEFAULTS
    c = colors(accent, look["mode"])
    size = int(look["font_size"]) + 1
    return (f"# generated by auxo-tweak\nfont={look['ui_font']} {size}\nbackground-color={c['bg2']}ee\ntext-color={c['fg']}\n"
            f"border-color={c['accent']}\nborder-size=2\nborder-radius={min(int(look['rounding']), 16)}\npadding=12\nwidth=360\ndefault-timeout=6000\n"
            f"[urgency=high]\nborder-color={c['urgent']}\n")


def apply_user(user, accent, autostart=True, desktop=None):
    home = home_of(user)
    cfg = f"{home}/.config/auxo"
    look = auxo_look.load(home)
    for name, content in user_color_files(accent, look["mode"]).items():
        write_file(f"{cfg}/{name}", content)
    # the rices point at ~/.config/auxo/wallpaper.png: your own image, or the Auxo one in your accent
    link = R(f"{cfg}/wallpaper.png")
    if os.path.lexists(link):
        os.remove(link)
    if look.get("wall_theme", "on") == "on" and look["wallpaper"] != "accent":
        import auxo_wallvariant           # 5.10: an Auxo wallpaper in your accent (made once, then kept)
        auxo_wallvariant.ensure(home, look["wallpaper"], accent, R, look.get("wall_accent") or None)
    os.symlink(auxo_look.wallpaper(look, accent), link)
    # gaps, corners, fonts, transparency, bar position … for every desktop that reads files
    auxo_look.write_user(home, look, accent, desktop or read_conf().get("DESKTOP"))
    import auxo_overlay
    auxo_overlay.refresh(home, accent)     # the game overlay follows the accent too
    if os.path.isdir(R(f"{home}/.config/mako")):
        write_file(f"{home}/.config/mako/config", mako_config(accent, look))
    if os.path.isdir(R(f"{home}/.config/dunst")):
        os.makedirs(R(f"{home}/.config/dunst/dunstrc.d"), exist_ok=True)
        shutil.copyfile(R(f"{cfg}/dunst.conf"), R(f"{home}/.config/dunst/dunstrc.d/50-auxo.conf"))
    # KDE: Auxo global theme + colours with this accent (right from the first login)
    import auxo_kde
    auxo_kde.merge_kdeglobals(f"{home}/.config/kdeglobals", accent, look)
    # one-shot autostart that pushes wallpaper/accent (and the GNOME/Cinnamon/Xfce rice) into
    # whatever desktop starts next
    if autostart:
        write_file(f"{home}/.config/autostart/auxo-session-apply.desktop",
                   "[Desktop Entry]\nType=Application\nName=Auxo accent\nExec=auxo-tweak session-apply --once\n"
               "NoDisplay=true\nX-GNOME-Autostart-enabled=true\n")
    chown(f"{home}/.config", user, recursive=True)
    log(f"{user}: accent → {accent}")


def _ini_set(path, section, key, value):
    lines = open(path).read().splitlines() if os.path.exists(path) else []
    out, in_sec, done, found_sec = [], False, False, False
    for line in lines:
        s = line.strip()
        if s.startswith("[") and s.endswith("]"):
            if in_sec and not done:
                out.append(f"{key}={value}")
                done = True
            in_sec = s[1:-1] == section
            found_sec = found_sec or in_sec
        elif in_sec and s.split("=", 1)[0] == key:
            if not done:
                out.append(f"{key}={value}")
                done = True
            continue
        out.append(line)
    if not found_sec:
        out += ["", f"[{section}]"]
    if not done:
        out.append(f"{key}={value}")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(out).lstrip("\n") + "\n")


# process name → XDG_CURRENT_DESKTOP, in detection order
SESSION_PROCS = [("plasmashell", "KDE"), ("gnome-shell", "GNOME"), ("cinnamon", "X-Cinnamon"),
                 ("xfce4-session", "XFCE"), ("Hyprland", "Hyprland"), ("sway", "sway"), ("i3", "i3"),
                 ("chrono", "Chrono")]


def session_env(user):
    """Environment for talking to `user`'s running graphical session (or None).
    Built from /run/user/<uid> and the running processes, because sudo strips
    DISPLAY / WAYLAND_DISPLAY / DBUS_SESSION_BUS_ADDRESS."""
    import glob
    import pwd
    if DRY:
        return None
    try:
        pw = pwd.getpwnam(user)
    except KeyError:
        return None
    rt = f"/run/user/{pw.pw_uid}"
    if not os.path.isdir(rt):
        return None
    procs = set((run(["ps", "-u", str(pw.pw_uid), "-o", "comm="], capture=True, check=False) or "").split())
    desk = next((d for p, d in SESSION_PROCS if p in procs), None)
    if not desk:
        return None
    env = {"XDG_RUNTIME_DIR": rt, "HOME": pw.pw_dir, "USER": user, "LOGNAME": user,
           "XDG_CURRENT_DESKTOP": desk}
    if os.path.exists(f"{rt}/bus"):
        env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={rt}/bus"
    way = sorted(p for p in glob.glob(f"{rt}/wayland-*") if not p.endswith(".lock"))
    if way:
        env["WAYLAND_DISPLAY"] = os.path.basename(way[0])
    xs = sorted(glob.glob("/tmp/.X11-unix/X*"))
    if xs:
        env["DISPLAY"] = ":" + xs[0].rsplit("X", 1)[1]
        xa = os.path.join(pw.pw_dir, ".Xauthority")
        if os.path.exists(xa):
            env["XAUTHORITY"] = xa
    hy = sorted(glob.glob(f"{rt}/hypr/*/.socket.sock"), key=os.path.getmtime)
    if hy:
        env["HYPRLAND_INSTANCE_SIGNATURE"] = os.path.basename(os.path.dirname(hy[-1]))
    sw = sorted(glob.glob(f"{rt}/sway-ipc.*.sock"), key=os.path.getmtime)
    if sw:
        env["SWAYSOCK"] = sw[-1]
    # the session's own environment is the truth: on Void desktops start under dbus-run-session,
    # so the session bus has a random address that /run/user/<uid>/bus doesn't point to
    env.update(_session_proc_env(pw.pw_uid, {p for p, d in SESSION_PROCS if d == desk}))
    return env


SESSION_KEYS = ("DBUS_SESSION_BUS_ADDRESS", "WAYLAND_DISPLAY", "DISPLAY", "XAUTHORITY", "HYPRLAND_INSTANCE_SIGNATURE",
                "SWAYSOCK", "XDG_CURRENT_DESKTOP", "XDG_SESSION_TYPE")


def _session_proc_env(uid, names, proc="/proc"):
    """SESSION_KEYS from the environment of the user's running compositor/shell (readable by
    root and by the user themselves)."""
    for pid in sorted((d for d in os.listdir(proc) if d.isdigit()), key=int, reverse=True):
        try:
            if os.stat(f"{proc}/{pid}").st_uid != uid:
                continue
            with open(f"{proc}/{pid}/comm") as f:
                if f.read().strip() not in names:
                    continue
            with open(f"{proc}/{pid}/environ", "rb") as f:
                raw = f.read().split(b"\0")
        except OSError:
            continue
        found = {}
        for item in raw:
            k, _, v = item.decode(errors="replace").partition("=")
            if k in SESSION_KEYS and v:
                found[k] = v
        if found:
            return found
    return {}


def _spawn(cmd):
    """Start a long-running helper (wallpaper daemon) detached from us."""
    import subprocess
    if DRY:
        print("[dry-run] " + " ".join(cmd) + " &", flush=True)
        return
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
    except OSError:
        pass


def _gs(schema, key, value):
    """gsettings set, quietly (a key missing on this version must not stop the rest)."""
    run(["gsettings", "set", schema, key, value], check=False)


def _q(s):
    return "'" + s.replace("'", "\\'") + "'"


def _icons(dark):
    # 5.10: Liquid Glass (the Mac style, or picked in Look): its theme is only there while it's on
    if os.path.exists(os.path.expanduser("~/.local/share/icons/Auxo-Glass/index.theme")):
        return "Auxo-Glass"
    # AUXO 5.7: Auxo Mono when you picked it (auxo-tweak look icons mono)
    if os.path.exists(os.path.expanduser("~/.local/share/icons/Auxo-Mono/index.theme")):
        return "Auxo-Mono"
    # AUXO 5: Papirus with folders in your accent (written by auxo_apptheme), when there is one
    if dark and os.path.exists(os.path.expanduser("~/.local/share/icons/Auxo/index.theme")):
        return "Auxo"
    name = "Papirus-Dark" if dark else "Papirus-Light"
    return name if os.path.isdir(R(f"/usr/share/icons/{name}")) or DRY else None


def _gnome_terminal_key(cmd):
    """Super+Return opens a terminal: added to GNOME's custom shortcuts, keeping the user's own."""
    base = "org.gnome.settings-daemon.plugins.media-keys"
    path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/auxo-terminal/"
    cur = (run(["gsettings", "get", base, "custom-keybindings"], capture=True, check=False) or "").strip()
    paths = re.findall(r"'([^']+)'", cur)
    if path not in paths:
        paths.append(path)
        _gs(base, "custom-keybindings", "[" + ", ".join(_q(p) for p in paths) + "]")
    sch = f"{base}.custom-keybinding:{path}"
    _gs(sch, "name", "'Terminal'")
    _gs(sch, "command", _q(cmd))
    _gs(sch, "binding", "'<Super>Return'")


def _gnome(look, accent, wall, rice):
    dark = look["mode"] == "dark"
    ui, mono, size = look["ui_font"], look["mono_font"], look["font_size"]
    i = "org.gnome.desktop.interface"
    for key in ("picture-uri", "picture-uri-dark"):
        _gs("org.gnome.desktop.background", key, f"file://{wall}")
    _gs("org.gnome.desktop.background", "picture-options", "zoom")
    _gs("org.gnome.desktop.screensaver", "picture-uri", f"file://{wall}")
    _gs(i, "color-scheme", "prefer-dark" if dark else "default")
    _gs(i, "gtk-theme", "Adwaita-dark" if dark else "Adwaita")      # older GTK 3 apps follow too
    _gs(i, "accent-color", GNOME_ACCENT.get(accent, "blue"))
    _gs(i, "font-name", f"{ui} {size}")
    _gs(i, "document-font-name", f"{ui} {int(size) + 1}")
    _gs(i, "monospace-font-name", f"{mono} {size}")
    _gs("org.gnome.desktop.wm.preferences", "titlebar-font", f"{ui} Bold {size}")
    _gs(i, "enable-animations", "true" if auxo_look.on(look, "animations") else "false")
    icons = _icons(dark)
    if icons:
        _gs(i, "icon-theme", icons)
    if rice:
        # the Auxo GNOME rice: GNOME's own settings only — no extensions (an extension-based
        # rice in Auxo 3.0.4 stopped the GNOME session from starting)
        _gs("org.gnome.desktop.wm.preferences", "button-layout", "appmenu:minimize,maximize,close")
        _gs(i, "clock-show-weekday", "true")
        _gs(i, "show-battery-percentage", "true")
        _gs("org.gnome.desktop.peripherals.touchpad", "tap-to-click", "true")
        _gs("org.gnome.mutter", "center-new-windows", "true")
        _gnome_terminal_key("kgx")


def _tiling_gsettings(look):
    """GTK on Wayland reads fonts, icons and dark mode from GSettings, not settings.ini: push them."""
    i = "org.gnome.desktop.interface"
    dark = look["mode"] == "dark"
    _gs(i, "gtk-theme", "Adwaita-dark" if dark else "Adwaita")
    _gs(i, "color-scheme", "prefer-dark" if dark else "default")
    _gs(i, "font-name", f"{look['ui_font']} {look['font_size']}")
    _gs(i, "monospace-font-name", f"{look['mono_font']} {look['font_size']}")
    icons = _icons(dark)
    if icons:
        _gs(i, "icon-theme", icons)


def _cinnamon(look, wall, rice):
    dark = look["mode"] == "dark"
    ui, mono, size = look["ui_font"], look["mono_font"], look["font_size"]
    i = "org.cinnamon.desktop.interface"
    _gs("org.cinnamon.desktop.background", "picture-uri", f"file://{wall}")
    _gs("org.cinnamon.desktop.background", "picture-options", "zoom")
    _gs(i, "gtk-theme", "Adwaita-dark" if dark else "Adwaita")
    _gs(i, "font-name", f"{ui} {size}")
    _gs("org.gnome.desktop.interface", "monospace-font-name", f"{mono} {size}")
    _gs("org.cinnamon.desktop.wm.preferences", "titlebar-font", f"{ui} Bold {size}")
    _gs(i, "enable-animations", "true" if auxo_look.on(look, "animations") else "false")
    _gs("org.cinnamon", "desktop-effects", "true" if auxo_look.on(look, "animations") else "false")
    icons = _icons(dark)
    if icons:
        _gs(i, "icon-theme", icons)
    # move the main panel (a single "1:0:…" panel); someone's multi-panel layout is left alone
    cur = run(["gsettings", "get", "org.cinnamon", "panels-enabled"], capture=True, check=False) or ""
    if DRY or re.fullmatch(r"\s*\['1:0:(top|bottom)'\]\s*", cur):
        _gs("org.cinnamon", "panels-enabled", f"['1:0:{look['bar']}']")
    if rice:
        _gs("org.cinnamon.desktop.wm.preferences", "button-layout", ":minimize,maximize,close")
        _gs("org.cinnamon", "panels-height", "['1:40']")


def _xfconf(channel, prop, kind, value):
    run(["xfconf-query", "-c", channel, "-p", prop, "--create", "-t", kind, "-s", value], check=False)


def _xfce(look, wall, rice):
    dark = look["mode"] == "dark"
    ui, mono, size = look["ui_font"], look["mono_font"], look["font_size"]
    props = [p for p in (run(["xfconf-query", "-c", "xfce4-desktop", "-l"], capture=True, check=False) or "").split()
             if p.endswith("/last-image")]
    for p in props or ["/backdrop/screen0/monitor0/workspace0/last-image"]:
        _xfconf("xfce4-desktop", p, "string", wall)
    _xfconf("xsettings", "/Net/ThemeName", "string", "Adwaita-dark" if dark else "Adwaita")
    icons = _icons(dark)
    if icons:
        _xfconf("xsettings", "/Net/IconThemeName", "string", icons)
    _xfconf("xsettings", "/Gtk/FontName", "string", f"{ui} {size}")
    _xfconf("xsettings", "/Gtk/MonospaceFontName", "string", f"{mono} {size}")
    _xfconf("xfwm4", "/general/title_font", "string", f"{ui} Bold {size}")
    _xfconf("xfwm4", "/general/use_compositing", "bool", "true")
    _xfconf("xfwm4", "/general/inactive_opacity", "int", "92" if auxo_look.on(look, "transparency") else "100")
    _xfconf("xfce4-panel", "/panels/dark-mode", "bool", "true" if dark else "false")
    # panel-1 is the main panel: p=6 = top edge (Xfce's default), p=8 = bottom edge, full width
    _xfconf("xfce4-panel", "/panels/panel-1/position", "string", "p=6;x=0;y=0" if look["bar"] == "top" else "p=8;x=0;y=0")
    if rice:
        _xfconf("xfwm4", "/general/button_layout", "string", "O|HMC")
        _xfconf("xfwm4", "/general/show_frame_shadow", "bool", "true")
        _xfconf("xfce4-panel", "/panels/panel-1/size", "uint", "32")
        _xfconf("xfce4-panel", "/panels/panel-1/icon-size", "uint", "18")
    if have("xfce4-panel"):
        run(["xfce4-panel", "-r"], check=False)


def _kde(look, accent, wall):
    a = ACCENTS[accent][0] if look["mode"] == "dark" else auxo_look.LIGHT_ACCENT[accent][0]
    if have("plasma-apply-colorscheme"):
        light = look["mode"] == "light"
        name = "AuxoLight" if light else "AuxoDark"
        exists = os.path.exists(f"/usr/share/color-schemes/{name}.colors") or DRY
        run(["plasma-apply-colorscheme", "--accent-color", a, name if exists else ("BreezeLight" if light else "BreezeDark")],
            check=False)
    if have("plasma-apply-wallpaperimage"):
        run(["plasma-apply-wallpaperimage", wall], check=False)
    # panel position, live
    js = f"panels().forEach(function (p) {{ p.location = '{look['bar']}'; }})"
    run(["dbus-send", "--session", "--type=method_call", "--dest=org.kde.plasmashell", "/PlasmaShell",
         "org.kde.PlasmaShell.evaluateScript", f"string:{js}"], check=False)
    run(["dbus-send", "--session", "--type=method_call", "--dest=org.kde.KWin", "/KWin", "org.kde.KWin.reconfigure"],
        check=False)


def _restart_bar(launcher):
    """Waybar reads its position only at start: restart it inside the session."""
    # only a Waybar that was running (the Auxo Shell desktops have none: never start one there)
    if run(["pgrep", "-x", "waybar"], check=False) != 0:
        return
    run(["pkill", "-x", "waybar"], check=False)
    if have("waybar"):
        if run(launcher + ["waybar"], check=False) != 0:
            _spawn(["waybar"])


def session_apply(accent=None, once=False, rice=False):
    """Run inside a graphical session: push accent, wallpaper and look settings to the live desktop.
    rice=True also applies the Auxo rice for GNOME / Cinnamon / Xfce (first login, `auxo-tweak rice`)."""
    import pwd
    accent = accent or current()
    try:
        me = pwd.getpwuid(os.getuid()).pw_name
    except KeyError:
        me = os.environ.get("USER", "root")
    home = os.environ.get("AUXO_HOME") or home_of(me)
    look = auxo_look.load(home)
    wall = auxo_look.wallpaper(look, accent)
    rice = rice or once
    de = os.environ.get("XDG_CURRENT_DESKTOP", "").lower()
    if "kde" in de:
        _kde(look, accent, wall)
    elif "gnome" in de and have("gsettings"):
        _gnome(look, accent, wall, rice)
    elif "cinnamon" in de and have("gsettings"):
        _cinnamon(look, wall, rice)
    elif "xfce" in de and have("xfconf-query"):
        _xfce(look, wall, rice)
    if any(w in de for w in ("hyprland", "sway", "i3")) and have("gsettings"):
        _tiling_gsettings(look)
    if "hyprland" in de:
        # hyprpaper keeps the old image in memory: restart it on the new wallpaper
        run(["pkill", "-x", "hyprpaper"], check=False)
        # let Hyprland start it (so it lives in the session); detach it ourselves as a fallback
        if have("hyprpaper") and not (have("hyprctl") and run(["hyprctl", "dispatch", "exec", "hyprpaper"], check=False) == 0):
            _spawn(["hyprpaper"])
        if have("hyprctl"):
            run(["hyprctl", "reload"], check=False)
        _restart_bar(["hyprctl", "dispatch", "exec"])
        run(["makoctl", "reload"], check=False)
    elif "sway" in de and have("swaymsg"):
        run(["swaymsg", "reload"], check=False)
        run(["swaymsg", "output", "*", "bg", wall, "fill"], check=False)
        _restart_bar(["swaymsg", "exec"])
        run(["makoctl", "reload"], check=False)
    elif "i3" in de:
        if have("feh"):
            run(["feh", "--no-fehbg", "--bg-fill", wall], check=False)
        run(["pkill", "-x", "picom"], check=False)
        if have("i3-msg"):
            run(["i3-msg", "exec", "picom -b"], check=False)
            run(["i3-msg", "restart"], check=False)     # re-runs the polybar launcher too
    elif "chrono" in de:
        if have("chronoctl"):
            run(["chronoctl", "reload"], check=False)
    import auxo_glassicons                    # Liquid Glass icons: keep making them for new apps
    if auxo_glassicons.enabled(home, look) and have("auxo-glassicons"):
        _spawn(["auxo-glassicons", "--watch"])
    if once:
        p = os.path.expanduser("~/.config/autostart/auxo-session-apply.desktop")
        if os.path.exists(p) and not DRY:
            os.remove(p)
