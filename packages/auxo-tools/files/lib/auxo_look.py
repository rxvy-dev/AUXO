"""Look settings: one per-user file that drives every desktop Auxo sets up.

~/.config/auxo/look.conf holds the choices (light or dark, wallpaper, fonts, gaps, corners,
borders, blur, transparency, animations, bar position). generate() turns them into small
include files in ~/.config/auxo/ that the Auxo rices load last, so a change here overrides
the rice defaults without editing the user's own config files:

  Hyprland   ~/.config/auxo/look-hyprland.conf   (source = … at the end of hyprland.conf)
  Sway / i3  ~/.config/auxo/look-sway, look-i3     (include … at the end of the config)
  kitty      look-kitty.conf, foot look-foot.ini, alacritty look-alacritty.toml
  Waybar     look.css (fonts, corners, opacity)   Polybar look-polybar.ini
  picom      ~/.config/picom/picom.conf (corners, blur, fading, opacity) — written whole
  GTK apps   ~/.config/gtk-3.0/settings.ini, gtk-4.0/settings.ini (tiling desktops only)
  Chrono     ~/.config/chrono/themes/auxo.theme + [general]/[panel]/[desktop] in chrono.conf

GNOME, Cinnamon, Xfce and KDE Plasma get the same settings through their own tools
(gsettings, xfconf-query, kdeglobals) from auxo_theme.session_apply().
"""
import os
import re

from auxo_accents import ACCENTS, DEFAULT, hex_to_rgb, scene_file
from auxo_core import R, write_file

WALLDIR = "/usr/share/wallpapers"

DEFAULTS = {
    "mode": "dark",              # dark | light
    "wallpaper": "accent",       # accent (your accent's pixel scene: Bloodmoon for blood, Frost for ice …) | /path
    "colors": "wallpaper",       # wallpaper (the colours follow the picture) | accent (your Auxo accent)
    "ui_font": "Inter",          # 5.8: clean and rounded (the pixel font is still there: shell=pixel)
    "mono_font": "Departure Mono",
    "font_size": "10",           # points
    "term_size": "0",            # the terminal's text size in points; 0: a bit bigger than font_size (5.10.2)
    "gaps": "8",                 # pixels between windows (tiling desktops); the screen edge gets more
    "rounding": "12",            # window / bar corner radius in pixels
    "border": "2",               # window border width in pixels
    "blur": "on",
    "transparency": "on",        # see-through bars and terminals, slightly faded unfocused windows
    "animations": "calm",        # calm (smooth glides, 5.9) | snappy (quick) | on (each style's own) | off
    "bar": "top",                # top | bottom
    "apps": "on",                # on: every GTK/Qt app, icon and terminal in the Auxo colours (AUXO 5)
    "icons": "papirus",          # papirus (Papirus, folders in your accent) | mono (Auxo Mono: line icons in your accent)
                                 # | glass (Liquid Glass for every app; the Mac style has it either way)
    "app_icons": "theme",        # theme (Auxo's own app icons in your accent and style, 5.10) | original
    "wall_theme": "on",          # on: an Auxo wallpaper changes with the theme (its variant in your accent, 5.10) | off
    "wall_accent": "",           # the accent you had when you picked the wallpaper (set by save(): not a choice)
    "shell": "rounded",          # rounded (soft corners, blur, soft shadows) | pixel (square, hard shadows, pixel font)
    # 5.10.2: the Mac style's Liquid Glass (its menu bar, dock, menus, Launchpad and Spotlight)
    "glass": "clear",            # clear (see-through glass) | tinted (cloudy, frosted: easier to read)
    "glass_see": "58",           # how see-through, 0–90 %
    "glass_blur": "9",           # how much it blurs what's behind (frost), 1–20
    "glass_shine": "42",         # how much the glass catches the light: brighter, more colourful edges, 0–100
}

# what each value may be: (kind, choices-or-range)
RULES = {
    "mode": ("choice", ("dark", "light")),
    "wallpaper": ("wallpaper", None),
    "colors": ("choice", ("wallpaper", "accent")),
    "ui_font": ("font", None),
    "mono_font": ("font", None),
    "font_size": ("int", (7, 24)),
    "term_size": ("int", (0, 40)),
    "gaps": ("int", (0, 40)),
    "rounding": ("int", (0, 30)),
    "border": ("int", (0, 8)),
    "blur": ("choice", ("on", "off")),
    "transparency": ("choice", ("on", "off")),
    "animations": ("choice", ("calm", "snappy", "on", "off")),
    "bar": ("choice", ("top", "bottom")),
    "apps": ("choice", ("on", "off")),
    "icons": ("choice", ("papirus", "mono", "glass")),
    "app_icons": ("choice", ("theme", "original")),
    "wall_theme": ("choice", ("on", "off")),
    "wall_accent": ("choice", ("",) + tuple(ACCENTS)),
    "shell": ("choice", ("rounded", "pixel")),
    "glass": ("choice", ("clear", "tinted")),
    "glass_see": ("int", (0, 90)),
    "glass_blur": ("int", (1, 20)),
    "glass_shine": ("int", (0, 100)),
}

# which desktops each setting reaches (shown by `auxo-tweak look` and the settings app)
REACH = {
    "mode": "every desktop",
    "wallpaper": "every desktop",
    "colors": "the Auxo Shell, every app, the lock screen",
    "ui_font": "every desktop",
    "mono_font": "every desktop",
    "font_size": "every desktop",
    "term_size": "the terminals (kitty, foot, Alacritty)",
    "gaps": "Hyprland, Sway, i3",
    "rounding": "Hyprland, i3, Chrono, the Hyprland/Sway/i3 bars",
    "border": "Hyprland, Sway, i3, Chrono",
    "blur": "Hyprland, i3",
    "transparency": "Hyprland, i3, terminals, bars",
    "animations": "every desktop",
    "bar": "Plasma, Xfce, Cinnamon, Chrono, Hyprland, Sway, i3",
    "apps": "GTK and Qt apps, icons, terminals (not Plasma)",
    "icons": "GTK and Qt apps, the file manager, every desktop but Plasma",
    "app_icons": "Auxo's apps in the launcher, the dock and every menu",
    "wall_theme": "the wallpaper on every desktop",
    "shell": "the Auxo Shell: bar, launcher, menus, quick settings",
    "glass": "the Mac style: menu bar, dock, menus, Launchpad, Spotlight",
    "glass_see": "the Mac style's glass",
    "glass_blur": "the Mac style's glass",
    "glass_shine": "the Mac style's glass",
}

LABELS = {
    "mode": "Light or dark", "wallpaper": "Wallpaper", "colors": "Colours from", "ui_font": "Interface font", "mono_font": "Terminal font",
    "font_size": "Font size", "term_size": "Terminal text size", "gaps": "Gaps", "rounding": "Rounded corners", "border": "Window borders",
    "blur": "Blur", "transparency": "Transparency", "animations": "Animations", "bar": "Bar position", "apps": "Theme every app",
    "icons": "Icons", "app_icons": "Auxo app icons", "wall_theme": "Wallpaper follows the theme", "shell": "Menus and bar",
    "glass": "Liquid Glass", "glass_see": "See-through", "glass_blur": "Frost", "glass_shine": "Shine",
}


class LookError(ValueError):
    pass


def path(home):
    return f"{home}/.config/auxo/look.conf"


def load(home):
    look = dict(DEFAULTS)
    try:
        for line in open(R(path(home))):
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            k, v = k.strip(), v.strip().strip('"')
            if k in DEFAULTS:
                try:
                    look[k] = validate(k, v)
                except LookError:
                    pass                  # a bad hand edit falls back to the default
        # from 5.7 and older (no "shell" line yet): the 5.6.1 pixel font was the default, not a choice,
        # so move to the new clean look; anyone can go back with shell=pixel
        text = open(R(path(home))).read()
        if not re.search(r"^shell=", text, re.M) and look["ui_font"] == "Pixelify Sans":
            look["ui_font"] = DEFAULTS["ui_font"]
        # from 5.8 and older: animations were just on or off; "on" becomes 5.9's smooth and calm motion
        if look["animations"] == "on" and MOTION_MARK not in text:
            look["animations"] = "calm"
    except OSError:
        pass
    look["_home"] = home                  # not saved: lets wallpaper() find your themed variants
    return look


def save(home, look):
    # a new wallpaper remembers the accent it was picked with: a scene made for another accent (Frost while
    # you're on blood) stays until you change the theme, then follows it
    if look.get("wallpaper") != load(home).get("wallpaper"):
        from auxo_core import read_conf
        look = dict(look, wall_accent=read_conf().get("ACCENT", DEFAULT))
    lines = ["# Auxo look settings — change them with Auxo Settings or `auxo-tweak look set KEY=VALUE`",
             f"# {MOTION_MARK}"]
    lines += [f'{k}="{look[k]}"' for k in DEFAULTS]
    write_file(path(home), "\n".join(lines) + "\n")


def validate(key, value):
    if key not in RULES:
        raise LookError(f"unknown setting '{key}'. settings: {', '.join(DEFAULTS)}")
    kind, arg = RULES[key]
    value = str(value).strip()
    if kind == "choice":
        v = value.lower()
        aliases = {"true": "on", "yes": "on", "1": "on", "false": "off", "no": "off", "0": "off"}
        v = aliases.get(v, v) if arg == ("on", "off") else v
        if v not in arg:
            raise LookError(f"{key} must be one of: {', '.join(arg)}")
        return v
    if kind == "int":
        try:
            n = int(float(value))
        except ValueError:
            raise LookError(f"{key} must be a number") from None
        lo, hi = arg
        if not lo <= n <= hi:
            raise LookError(f"{key} must be between {lo} and {hi}")
        return str(n)
    if kind == "font":
        if not value or not re.fullmatch(r"[\w .+\-&']{1,64}", value):
            raise LookError(f"{key}: not a font name")
        return value
    if kind == "wallpaper":
        if value.lower() in ("accent", "default", "auxo"):
            return "accent"
        p = os.path.expanduser(value)
        if not os.path.isabs(p):
            raise LookError("wallpaper: give the full path to an image, or 'accent'")
        if not re.search(r"\.(png|jpe?g|webp|bmp)$", p, re.I):
            raise LookError("wallpaper: use a PNG, JPEG, WebP or BMP image")
        return p
    return value


# ── palettes ──────────────────────────────────────────────────────────
DARK = {"bg": "#0b0b10", "bg2": "#15151e", "fg": "#e8e8f0", "muted": "#6b6b80", "urgent": "#fb7185",
        "inactive": "#2a2a38"}
LIGHT = {"bg": "#f5f5f8", "bg2": "#e8e8ef", "fg": "#1b1b26", "muted": "#6b6b80", "urgent": "#e11d48",
         "inactive": "#c9c9d6"}

# accents tuned to stay readable on a light background (same hue, darker)
LIGHT_ACCENT = {"violet": ("#7c3aed", "#0891b2"), "cyan": ("#0891b2", "#4f46e5"),
                "emerald": ("#059669", "#65a30d"), "amber": ("#d97706", "#e11d48"),
                "rose": ("#e11d48", "#9333ea"), "blue": ("#2563eb", "#059669"),
                "mono": ("#374151", "#6b7280"), "blood": ("#b91c1c", "#c2410c"),
                "toxic": ("#4d7c0f", "#15803d"), "ember": ("#c2410c", "#b91c1c"), "sakura": ("#be185d", "#7e22ce"),
                "gold": ("#a16207", "#c2410c"), "ice": ("#0369a1", "#1d4ed8")}


def palette(accent, mode="dark"):
    accent = accent if accent in ACCENTS else DEFAULT
    a, b = LIGHT_ACCENT[accent] if mode == "light" else ACCENTS[accent]
    base = LIGHT if mode == "light" else DARK
    return {"accent": a, "accent2": b, **base}


def wallpaper(look, accent):
    w = look.get("wallpaper", "accent")
    if w != "accent" and os.path.exists(R(w)):
        # 5.10: an Auxo wallpaper follows the theme: its variant in your accent, once it's been made
        if look.get("wall_theme", "on") == "on":
            import auxo_wallvariant
            v = auxo_wallvariant.variant(look.get("_home"), w, accent, look.get("wall_accent") or None)
            if v and os.path.exists(R(v)):
                return v
        return w
    # AUXO 5: every accent has its own pixel scene; the AUXO 4 gradient wallpaper if it's missing
    scene = f"{WALLDIR}/{scene_file(accent if accent in ACCENTS else DEFAULT)}"
    if os.path.exists(R(scene)):
        return scene
    return f"{WALLDIR}/auxo-{accent if accent in ACCENTS else DEFAULT}.png"


def on(look, key):
    if key == "animations":                       # calm, snappy and "the style's own" all move
        return look.get(key, "calm") != "off"
    return look.get(key) == "on"


MOTION_MARK = "animations: calm, snappy, on (each style's own) or off"
# Hyprland motion (speed is in 100 ms): calm glides and settles, snappy gets there fast
MOTION = {
    "calm": ("""    bezier = glide, 0.22, 1, 0.36, 1
    bezier = drift, 0.45, 0, 0.55, 1
    bezier = settle, 0.32, 0.72, 0, 1
    animation = windowsIn, 1, 4.5, glide, popin 92%
    animation = windowsOut, 1, 3.5, drift, popin 95%
    animation = windowsMove, 1, 5, settle, slide
    animation = fadeIn, 1, 4, drift
    animation = fadeOut, 1, 3.5, drift
    animation = fadeSwitch, 1, 6, drift
    animation = fadeDim, 1, 6, drift
    animation = layersIn, 1, 3.5, glide, fade
    animation = layersOut, 1, 3, drift, fade
    animation = border, 1, 6, drift
    animation = workspaces, 1, 5.5, settle, slide
    animation = specialWorkspace, 1, 5, glide, slidevert"""),
    "snappy": ("""    bezier = snap, 0.05, 0.9, 0.1, 1.05
    bezier = quick, 0.3, 0, 0.2, 1
    animation = windowsIn, 1, 3, snap, popin 85%
    animation = windowsOut, 1, 2, quick, popin 90%
    animation = windowsMove, 1, 3, snap, slide
    animation = fade, 1, 2.5, quick
    animation = layers, 1, 2.5, quick, fade
    animation = border, 1, 4, quick
    animation = workspaces, 1, 3, snap, slidefade 15%
    animation = specialWorkspace, 1, 3, snap, slidevert"""),
}


# ── the include files ─────────────────────────────────────────────────
def _hypr(look):
    g = int(look["gaps"])
    t = on(look, "transparency")
    return f"""# generated by auxo-tweak look — overrides the rice defaults; change with Auxo Settings
general {{
    gaps_in = {max(0, g // 2) if g else 0}
    gaps_out = {g * 2 if g else 0}
    border_size = {look['border']}
}}
decoration {{
    rounding = {look['rounding']}
    active_opacity = 1.0
    inactive_opacity = {'0.94' if t else '1.0'}
    blur {{
        enabled = {'true' if on(look, 'blur') else 'false'}
    }}
}}
animations {{
    enabled = {'true' if on(look, 'animations') else 'false'}
{MOTION.get(look.get('animations'), '    # each style keeps its own motion')}
}}
"""


def glass(look):
    """The Mac style's glass as numbers: {see 0–1, blur, shine 0–1, tinted}. Tinted (cloudy) glass is less
    see-through and blurs more, so text on it is easy to read whatever is behind."""
    def num(k, lo, hi):
        try:
            return max(lo, min(hi, int(look.get(k) or DEFAULTS[k])))
        except ValueError:
            return int(DEFAULTS[k])
    tinted = look.get("glass") == "tinted"
    see = num("glass_see", 0, 90) / 100
    blur = num("glass_blur", 1, 20)
    shine = num("glass_shine", 0, 100) / 100
    if tinted:
        see, blur = see * 0.55, min(24, blur + 6)
    return {"see": round(see, 3), "blur": blur, "shine": round(shine, 3), "tinted": tinted}


def _glass_hypr(look):
    g = glass(look)
    return (f"# generated by auxo-tweak look — the Mac style's Liquid Glass (Settings → Windows & bar)\n"
            f"decoration {{\n    blur {{\n"
            f"        size = {g['blur']}\n        passes = {4 if g['blur'] < 14 else 5}\n"
            f"        vibrancy = {round(0.1 + 0.6 * g['shine'], 3)}\n"
            f"        vibrancy_darkness = {round(0.4 * g['shine'], 3)}\n"
            f"        brightness = {round(1.0 + 0.14 * g['shine'] - (0.06 if g['tinted'] else 0), 3)}\n"
            f"        contrast = {round(1.0 + 0.06 * g['shine'], 3)}\n"
            f"        noise = {0.03 if g['tinted'] else 0.015}\n"
            f"        popups = true\n        popups_ignorealpha = 0.12\n    }}\n}}\n")


def _swayish(look, wm):
    g = int(look["gaps"])
    lines = [f"# generated by auxo-tweak look — overrides the rice defaults; change with Auxo Settings",
             f"font pango:{look['ui_font']} {look['font_size']}",
             f"default_border pixel {look['border']}",
             f"default_floating_border pixel {look['border']}",
             f"gaps inner {max(0, g // 2) if g else 0}",
             f"gaps outer {g if g else 0}"]
    return "\n".join(lines) + "\n"


def term_size(look, factor=1.15):
    """The terminal's text size: yours (term_size), or a bit bigger than the desktop's font size."""
    try:
        own = int(look.get("term_size") or 0)
    except ValueError:
        own = 0
    return own if own > 0 else round(int(look["font_size"]) * factor, 1)


def _kitty(look):
    size = term_size(look)
    return (f"# generated by auxo-tweak look\nfont_family {look['mono_font']}\nfont_size {size}\n"
            f"background_opacity {'0.92' if on(look, 'transparency') else '1.0'}\n"
            # bigger / smaller text like in a browser: Ctrl + / Ctrl − / Ctrl 0 (and Ctrl+Shift, kitty's own)
            "map ctrl+equal change_font_size all +1.0\nmap ctrl+plus change_font_size all +1.0\n"
            "map ctrl+kp_add change_font_size all +1.0\nmap ctrl+minus change_font_size all -1.0\n"
            "map ctrl+kp_subtract change_font_size all -1.0\nmap ctrl+0 change_font_size all 0\n"
            "map ctrl+kp_0 change_font_size all 0\n")


def _foot(look):
    size = round(term_size(look, 1.1))
    return (f"# generated by auxo-tweak look\n[main]\nfont={look['mono_font']}:size={size}\n\n"
            f"[colors-dark]\nalpha={'0.93' if on(look, 'transparency') else '1.0'}\n")


def _alacritty(look):
    size = round(term_size(look, 1.1))
    return (f"# generated by auxo-tweak look\n[window]\nopacity = {'0.93' if on(look, 'transparency') else '1.0'}\n\n"
            f"[font]\nnormal = {{ family = \"{look['mono_font']}\" }}\nsize = {size}\n")


def _waybar_css(look):
    px = round(int(look["font_size"]) * 1.3)
    alpha = "0.82" if on(look, "transparency") else "1"
    return (f"/* generated by auxo-tweak look */\n"
            f"* {{ font-family: \"{look['ui_font']}\", \"Font Awesome 6 Free\", \"Font Awesome 6 Brands\", "
            f"\"{look['mono_font']}\"; font-size: {px}px; }}\n"
            f"window#waybar {{ border-radius: {look['rounding']}px; background: alpha(@bg, {alpha}); }}\n")


def _polybar(look):
    size = look["font_size"]
    return (f"; generated by auxo-tweak look\n[look]\nbottom = {'true' if look['bar'] == 'bottom' else 'false'}\n"
            f"radius = {look['rounding']}\nfont = {look['ui_font']}:size={size};2\n"
            f"mono = {look['mono_font']}:size={size};2\n")


def picom_conf(look):
    t, b, a = on(look, "transparency"), on(look, "blur"), on(look, "animations")
    out = ["# generated by auxo-tweak look — change with Auxo Settings",
           'backend = "glx";', "vsync = true;",
           f"corner-radius = {look['rounding']};",
           "rounded-corners-exclude = [ \"class_g = 'Polybar'\" ];",
           "shadow = true;", "shadow-radius = 16;", "shadow-opacity = 0.45;",
           f"fading = {'true' if a else 'false'};", "fade-delta = 5;",
           f"inactive-opacity = {'0.95' if t else '1.0'};"]
    if b:
        out += ["blur-method = \"dual_kawase\";", "blur-strength = 5;",
                "blur-background-exclude = [ \"window_type = 'dock'\", \"window_type = 'desktop'\" ];"]
    return "\n".join(out) + "\n"


def _icon_theme(home, look):
    import auxo_apptheme
    if auxo_apptheme.retro_icons(home, R):      # the retro style has its own 16-colour icons
        return auxo_apptheme.RETRO_ICONS
    import auxo_glassicons                      # Liquid Glass: the Mac style, or picked in Look
    if auxo_glassicons.enabled(home, look, R) and os.path.exists(R(f"{auxo_glassicons.theme_dir(home)}/index.theme")):
        return auxo_glassicons.THEME
    if look.get("icons") == "mono" and os.path.exists(R(f"{home}/.local/share/icons/Auxo-Mono/index.theme")):
        return "Auxo-Mono"
    if look.get("apps", "on") == "on" and look["mode"] == "dark":
        return auxo_apptheme.icon_theme_name(home, R)
    return None


def gtk_settings(look, gtk4=False, icons=None):
    dark = look["mode"] == "dark"
    lines = ["[Settings]", f"gtk-font-name={look['ui_font']} {look['font_size']}",
             f"gtk-icon-theme-name={icons or ('Papirus-Dark' if dark else 'Papirus-Light')}",
             f"gtk-application-prefer-dark-theme={'1' if dark else '0'}",
             "gtk-cursor-theme-name=Adwaita", "gtk-cursor-theme-size=24",
             f"gtk-enable-animations={'1' if on(look, 'animations') else '0'}"]
    if not gtk4:
        lines.insert(1, f"gtk-theme-name={'Adwaita-dark' if dark else 'Adwaita'}")
    return "# generated by auxo-tweak look\n" + "\n".join(lines) + "\n"


def chrono_theme(look, accent):
    """An Auxo theme in Chrono's theme format, with this accent, mode and look baked in."""
    p = palette(accent, look["mode"])
    dark = look["mode"] == "dark"
    a, a2 = p["accent"], p["accent2"]
    win = "#111118" if dark else "#ffffff"
    title = "#15151e" if dark else "#ececf2"
    title_in = "#0f0f16" if dark else "#f3f3f7"
    panel = ("#0b0b10e0" if on(look, "transparency") else "#0b0b10ff") if dark else \
        ("#f5f5f8e6" if on(look, "transparency") else "#f5f5f8ff")
    accent_fg = "#0b0b10" if dark else "#ffffff"
    ui, mono, size = look["ui_font"], look["mono_font"], look["font_size"]
    return f"""# Chrono theme generated by Auxo (auxo-tweak look) — your accent, light/dark and look settings.
[theme]
name = Auxo
era = modern
variant = {'dark' if dark else 'light'}
description = Auxo's own look: near-black (or soft white), your accent colour, rounded windows.

[colors]
bg = {p['bg2']}
fg = {p['fg']}
accent = {a}
accent_fg = {accent_fg}
selection = {a}55
window_bg = {win}
window_fg = {p['fg']}
title_active = {title}
title_active2 = {title}
title_active_fg = {p['fg']}
title_inactive = {title_in}
title_inactive2 = {title_in}
title_inactive_fg = {p['muted']}
border_active = {a}
border_inactive = {p['inactive']}
button_bg = {p['inactive']}
button_fg = {p['fg']}
close_bg = {p['urgent']}
panel_bg = {panel}
panel_fg = {p['fg']}
panel_border = {a}44

[decor]
style = flat
title_height = 34
border_width = {max(1, int(look['border']))}
corner_radius = {look['rounding']}
title_center = true
buttons = :minimize,maximize,close
button_shape = circle
button_size = 14
shadow = true
shadow_size = 24
shadow_alpha = 0.5

[fonts]
ui = {ui}, Inter, Noto Sans, DejaVu Sans {size}
title = {ui}, Inter, Noto Sans, DejaVu Sans Bold {size}
mono = {mono}, Fira Code, DejaVu Sans Mono {size}

[panel]
position = {look['bar']}
height = 42
style = floating
dock = false

[desktop]
wallpaper = gradient
color1 = {p['bg']}
color2 = {a2}

[icons]
theme = {'Papirus-Dark' if dark else 'Papirus-Light'}
"""


def ini_set(text, section, key, value):
    """Set key = value in an INI text (Chrono style: spaces around '='), keeping everything else."""
    lines = text.splitlines()
    out, in_sec, done, found = [], False, False, False
    for line in lines:
        s = line.strip()
        if s.startswith("[") and "]" in s:
            if in_sec and not done:
                out.append(f"{key} = {value}")
                done = True
            in_sec = s[1:s.index("]")].strip() == section
            found = found or in_sec
        elif in_sec and not s.startswith((";", "#")) and s.split("=", 1)[0].strip() == key and "=" in s:
            if not done:
                out.append(f"{key} = {value}")
                done = True
            continue
        out.append(line)
    if not found:
        if out and out[-1].strip():
            out.append("")
        out.append(f"[{section}]")
    if not done:
        out.append(f"{key} = {value}")
    return "\n".join(out).strip("\n") + "\n"


def chrono_conf(existing, look, accent):
    t = existing or "# Chrono settings — Auxo sets the theme, panel position and wallpaper here\n"
    t = ini_set(t, "general", "theme", "auxo")
    if not re.search(r"(?m)^\s*terminal\s*=", t):
        t = ini_set(t, "general", "terminal", "foot")
    t = ini_set(t, "panel", "position", look["bar"])
    t = ini_set(t, "appearance", "accent", "theme")
    t = ini_set(t, "appearance", "mode", "theme")
    t = ini_set(t, "appearance", "reduce_motion", "false" if on(look, "animations") else "true")
    t = ini_set(t, "desktop", "wallpaper", wallpaper(look, accent))
    return t


def generate(look, accent):
    """name in ~/.config/auxo → content."""
    return {
        "look-hyprland.conf": _hypr(look),
        "look-glass-hyprland.conf": _glass_hypr(look),
        "look-sway": _swayish(look, "sway"),
        "look-i3": _swayish(look, "i3"),
        "look-kitty.conf": _kitty(look),
        "look-foot.ini": _foot(look),
        "look-alacritty.toml": _alacritty(look),
        "look.css": _waybar_css(look),
        "look-polybar.ini": _polybar(look),
    }


# lines the rices need so the look files take effect (added to older copies of the rices)
HOOKS = [
    (".config/hypr/hyprland.conf", "source = ~/.config/auxo/look-hyprland.conf"),
    (".config/sway/config", "include ~/.config/auxo/look-sway"),
    (".config/i3/config", "include ~/.config/auxo/look-i3"),
    (".config/kitty/kitty.conf", "include ~/.config/auxo/look-kitty.conf"),
]


def ensure_line(file, line):
    """Append line to file if the file exists and doesn't have it yet. True if changed."""
    p = R(file)
    if not os.path.exists(p):
        return False
    text = open(p).read()
    if line in text.splitlines():
        return False
    with open(p, "a") as f:
        f.write(("" if text.endswith("\n") or not text else "\n") + f"\n# Auxo look settings (Auxo Settings / auxo-tweak look)\n{line}\n")
    return True


def set_waybar_position(file, bar):
    """Move a Waybar bar to the top or bottom (and flip its margin so it keeps its gap)."""
    p = R(file)
    if not os.path.exists(p):
        return False
    text = open(p).read()
    if "auxo: bars stay where they are" in text:      # e.g. the Mac style's menu bar + dock
        return False
    new = re.sub(r'"position"\s*:\s*"(top|bottom)"', f'"position": "{bar}"', text, count=1)
    new = re.sub(r'"margin"\s*:\s*"8 14 0 14"|"margin"\s*:\s*"0 14 8 14"',
                 '"margin": "8 14 0 14"' if bar == "top" else '"margin": "0 14 8 14"', new, count=1)
    if new != text:
        with open(p, "w") as f:
            f.write(new)
        return True
    return False


def fix_wofi_imports(home):
    """wofi resolves a relative @import from the folder it was started in, not from the CSS file,
    so the rices' `@import url("../auxo/colors.css")` found nothing and the launcher had no colours.
    Point it at this user's colour file by its full path."""
    import glob
    out = []
    for p in glob.glob(R(f"{home}/.config/wofi/*.css")):
        text = open(p).read()
        new = text.replace('@import url("../auxo/colors.css");', f'@import url("{home}/.config/auxo/colors.css");')
        if new != text:
            with open(p, "w") as f:
                f.write(new)
            out.append(os.path.relpath(p, R(home)))
    return out


def glass_icons(home, look, write_file):
    """Liquid Glass icons: the theme is set up here (Auxo's own apps at once); every other app's icon is
    drawn by auxo-glassicons in the background, since that takes a few seconds. Off: the theme goes."""
    import auxo_glassicons as G
    import auxo_apptheme
    base = G.theme_dir(home)
    if not G.enabled(home, look, R):
        if os.path.isdir(R(base)):
            import shutil
            shutil.rmtree(R(base), ignore_errors=True)
        return []
    write_file(f"{base}/index.theme", G.index_theme(auxo_apptheme.icon_theme_name(home, R)))
    if not os.environ.get("AUXO_DRY_RUN") and not os.environ.get("AUXO_ROOT"):
        import subprocess
        try:
            subprocess.Popen(["auxo-glassicons"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError:
            pass
    return [f".local/share/icons/{G.THEME}/index.theme"]


def write_user(home, look, accent, desktop=None):
    """Write every look file for one user. Returns the list of files touched (relative to home)."""
    touched = []
    import auxo_palette                       # the Auxo Shell's colours (from the wallpaper or the accent)
    pal = auxo_palette.write(home, accent, look, R(wallpaper(look, accent)),
                             write_file=lambda path, text: write_file(path, text))
    touched.append(".config/auxo/palette.json")
    import auxo_apptheme                      # and every other app, icon and terminal in the same colours
    touched += auxo_apptheme.write(home, pal, look, write_file, R, desktop)
    import auxo_mono                          # Auxo Mono: Auxo's own line icons, in the accent
    if look.get("icons") == "mono":
        auxo_mono.write(home, pal["accent"], write_file, R)
        touched.append(f".local/share/icons/{auxo_mono.THEME}")
    elif os.path.isdir(R(f"{home}/.local/share/icons/{auxo_mono.THEME}")):
        import shutil
        shutil.rmtree(R(f"{home}/.local/share/icons/{auxo_mono.THEME}"))
    import auxo_appicons                      # Auxo's own app icons in the same colours and style
    touched += auxo_appicons.write(home, pal, look, write_file, R)
    touched += glass_icons(home, look, write_file)
    import auxo_lock                          # the lock screen (hyprlock) in the shell's style
    write_file(f"{home}/.config/auxo/lock-hyprland.conf", auxo_lock.config(look, pal, R(home)))
    touched.append(".config/auxo/lock-hyprland.conf")
    cfg = f"{home}/.config/auxo"
    for name, content in generate(look, accent).items():
        write_file(f"{cfg}/{name}", content)
        touched.append(f".config/auxo/{name}")
    import auxo_monitors
    touched += auxo_monitors.write(home)
    touched += fix_wofi_imports(home)
    for rel, line in HOOKS + auxo_monitors.HOOKS:
        if ensure_line(f"{home}/{rel}", line):
            touched.append(rel)
    for rel in (".config/waybar/config.jsonc", ".config/waybar/config"):
        if set_waybar_position(f"{home}/{rel}", look["bar"]):
            touched.append(rel)
    if os.path.isdir(R(f"{home}/.config/picom")) or desktop == "i3":
        write_file(f"{home}/.config/picom/picom.conf", picom_conf(look))
        touched.append(".config/picom/picom.conf")
    if desktop not in ("plasma", "gnome", "cinnamon", "xfce"):
        # tiling desktops and Chrono have no settings daemon: GTK apps read these files
        write_file(f"{home}/.config/gtk-3.0/settings.ini", gtk_settings(look, icons=_icon_theme(home, look)))
        write_file(f"{home}/.config/gtk-4.0/settings.ini", gtk_settings(look, gtk4=True, icons=_icon_theme(home, look)))
        touched += [".config/gtk-3.0/settings.ini", ".config/gtk-4.0/settings.ini"]
        # X11/XWayland apps and anything without its own setting use ~/.icons/default
        write_file(f"{home}/.icons/default/index.theme", "[Icon Theme]\nName=Default\nInherits=Adwaita\n")
        touched.append(".icons/default/index.theme")
    if desktop == "chrono" or os.path.isdir(R(f"{home}/.config/chrono")):
        write_file(f"{home}/.config/chrono/themes/auxo.theme", chrono_theme(look, accent))
        conf = R(f"{home}/.config/chrono/chrono.conf")
        old = open(conf).read() if os.path.exists(conf) else ""
        write_file(f"{home}/.config/chrono/chrono.conf", chrono_conf(old, look, accent))
        touched += [".config/chrono/themes/auxo.theme", ".config/chrono/chrono.conf"]
    return touched


def font_spec(family, size):
    """KDE/Qt font string."""
    return f"{family},{size},-1,5,400,0,0,0,0,0,0,0,0,0,0,1"


def rgb_csv(h):
    return ",".join(str(x) for x in hex_to_rgb(h))


# ── presets: one click, a whole look (fonts and wallpaper stay yours unless the preset needs them) ──
PRESETS = {
    "auxo": ("Auxo", "The default: floating windows, soft corners, blur", {
        "gaps": "8", "rounding": "12", "border": "2", "blur": "on", "transparency": "on", "animations": "calm"}),
    "glass": ("Glass", "Big corners, see-through everything, lots of blur", {
        "gaps": "12", "rounding": "18", "border": "1", "blur": "on", "transparency": "on", "animations": "calm"}),
    "minimal": ("Minimal", "Tight gaps, square corners, nothing see-through", {
        "gaps": "4", "rounding": "0", "border": "1", "blur": "off", "transparency": "off", "animations": "snappy"}),
    "cozy": ("Cozy", "Roomy gaps, round corners, bigger text", {
        "gaps": "16", "rounding": "22", "border": "3", "font_size": "11", "blur": "on", "transparency": "on",
        "animations": "calm"}),
    "retro": ("Retro", "Square, solid and monospaced, like a terminal from the 80s", {
        "gaps": "0", "rounding": "0", "border": "2", "blur": "off", "transparency": "off", "animations": "off",
        "ui_font": "Fira Code", "shell": "pixel"}),
    "pixel": ("Pixel", "Auxo 5.6's pixel look: square menus, hard shadows, the pixel font", {
        "gaps": "8", "rounding": "0", "border": "2", "blur": "off", "transparency": "on", "animations": "calm",
        "ui_font": "Pixelify Sans", "shell": "pixel"}),
    "mac": ("Mac-style", "Liquid Glass: generous gaps, round corners, thin borders, lots of blur", {
        "gaps": "10", "rounding": "16", "border": "1", "blur": "on", "transparency": "on", "animations": "on"}),
    "classic": ("Classic", "1998: square, solid, no blur or animations (the retro style)", {
        "gaps": "4", "rounding": "0", "border": "3", "blur": "off", "transparency": "off", "animations": "off"}),
    "win": ("Windows-style", "Small gaps, 8px corners, thin borders, a little blur", {
        "gaps": "6", "rounding": "8", "border": "1", "blur": "on", "transparency": "on", "animations": "on"}),
    "neon": ("Neon", "Cyberpunk: sharp corners, glowing borders, monospaced", {
        "gaps": "6", "rounding": "2", "border": "2", "blur": "on", "transparency": "on", "animations": "snappy",
        "ui_font": "Fira Code"}),
    "zen": ("Zen", "Calm: wide gaps, soft corners, no borders, no blur", {
        "gaps": "18", "rounding": "10", "border": "0", "blur": "off", "transparency": "off", "animations": "calm"}),
    "candy": ("Candy", "Pastel and round: big corners, soft blur", {
        "gaps": "12", "rounding": "20", "border": "2", "blur": "on", "transparency": "on", "animations": "calm"}),
    "lite": ("Lite", "No blur, transparency or animations: the fastest on older PCs", {
        "gaps": "6", "rounding": "8", "border": "2", "blur": "off", "transparency": "off", "animations": "off"}),
}


def preset(look, name):
    if name not in PRESETS:
        raise LookError(f"no preset named {name}. presets: {', '.join(PRESETS)}")
    out = dict(look)
    out.update(PRESETS[name][2])
    return out


# ── sharing a rice: a small text file anyone can import ──
RICE_EXT = ".auxorice"


def rice_export(look, accent, desktop, name="My Auxo rice"):
    lines = ["# Auxo rice — import it with Auxo Settings (Look → Import a rice) or:",
             "#   auxo-tweak look import THIS-FILE", "[auxo]", f"name = {name}", f"accent = {accent}",
             f"desktop = {desktop or ''}", "[look]"]
    for k in DEFAULTS:
        v = look[k]
        if k == "wallpaper" and v != "accent" and not v.startswith(WALLDIR + "/"):
            lines.append("# wallpaper: your own image isn't included, share it alongside this file")
            v = "accent"
        lines.append(f"{k} = {v}")
    return "\n".join(lines) + "\n"


def rice_import(text):
    """→ (look changes, accent or None, desktop or None, name). Unknown or invalid lines are skipped."""
    section, meta, changes = "", {}, {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if "=" not in line:
            continue
        k, v = (x.strip() for x in line.split("=", 1))
        if section == "auxo":
            meta[k] = v
        elif section == "look" and k in DEFAULTS:
            try:
                changes[k] = validate(k, v)
            except LookError:
                pass
    if not changes and not meta:
        raise LookError("that isn't an Auxo rice file")
    acc = meta.get("accent") if meta.get("accent") in ACCENTS else None
    return changes, acc, meta.get("desktop") or None, meta.get("name", "Auxo rice")
