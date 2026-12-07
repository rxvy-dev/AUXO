"""Auxo's lock screen for Hyprland (hyprlock), in the shell's style.

  rounded (5.8): your wallpaper softly blurred, a big thin clock, your picture and name, a pill for
                 the password, what's playing and the battery at the bottom.
  pixel:         5.6's look: pixel type, sharp edges, your accent.

~/.config/auxo/lock-hyprland.conf (Auxo's hyprlock.conf sources it), rewritten with every look change.
"""
import os


def _rgba(h, a=1.0):
    h = h.lstrip("#")
    return f"rgba({h[0:2]}{h[2:4]}{h[4:6]}{int(a * 255):02x})"


def rounded(pal, version="", face=True):
    acc, muted = pal["accent"], pal.get("muted", "#8a8590")
    light = pal.get("mode") == "light"
    ink = "#141418" if light else "#ffffff"
    return f"""# Auxo lock screen (5.8, rounded) — written by auxo-tweak from your look. Don't edit: it's rewritten.
general {{
    hide_cursor = true
    grace = 0
}}
background {{
    path = ~/.config/auxo/wallpaper.png
    blur_passes = 3
    blur_size = 8
    brightness = {0.85 if light else 0.62}
    vibrancy = 0.2
    contrast = 1.05
}}
# the date, then the time: big and light
label {{
    text = cmd[update:60000] date +"%A, %-d %B"
    font_size = 20
    font_family = Inter
    color = {_rgba(ink, 0.85)}
    position = 0, 290
    halign = center
    valign = center
}}
label {{
    text = cmd[update:1000] date +"%H:%M"
    font_size = 120
    font_family = Inter Light
    color = {_rgba(ink, 0.95)}
    position = 0, 190
    halign = center
    valign = center
}}
""" + (f"""# your picture (~/.face), round, ringed in your accent
image {{
    path = ~/.face
    size = 96
    rounding = -1
    border_size = 3
    border_color = {_rgba(acc)}
    position = 0, 20
    halign = center
    valign = center
}}
""" if face else "") + f"""label {{
    text = cmd[update:0] getent passwd "$USER" | cut -d: -f5 | cut -d, -f1 | grep . || echo "$USER"
    font_size = 17
    font_family = Inter SemiBold
    color = {_rgba(ink, 0.95)}
    position = 0, -52
    halign = center
    valign = center
}}
input-field {{
    size = 300, 50
    outline_thickness = 1
    outer_color = {_rgba(ink, 0.18)}
    inner_color = {_rgba("#000000" if not light else "#ffffff", 0.35)}
    font_color = {_rgba(ink)}
    font_family = Inter
    check_color = {_rgba(acc)}
    fail_color = rgba(ff5a5aff)
    fail_text = Wrong password, try again
    fail_transition = 200
    placeholder_text = <span foreground="##{(muted if not light else '#555560').lstrip('#')}">Password</span>
    dots_size = 0.25
    dots_spacing = 0.35
    dots_rounding = -1
    rounding = -1
    fade_on_empty = false
    position = 0, -120
    halign = center
    valign = center
}}
# what's playing
label {{
    text = cmd[update:2000] playerctl metadata --format '♪  {{{{title}}}}  ·  {{{{artist}}}}' 2>/dev/null | cut -c1-80
    font_size = 13
    font_family = Inter
    color = {_rgba(ink, 0.75)}
    position = 0, 60
    halign = center
    valign = bottom
}}
# the battery (laptops) and the version
label {{
    text = cmd[update:30000] for b in /sys/class/power_supply/BAT*; do [ -e "$b/capacity" ] && echo "$(cat $b/capacity)%"; break; done
    font_size = 13
    font_family = Inter
    color = {_rgba(ink, 0.7)}
    position = -36, 30
    halign = right
    valign = bottom
}}
label {{
    text = {version or "Auxo"}
    font_size = 12
    font_family = Inter
    color = {_rgba(ink, 0.5)}
    position = 36, 30
    halign = left
    valign = bottom
}}
"""


def pixel(pal, version=""):
    return f"""# Auxo lock screen (pixel) — written by auxo-tweak from your look. Don't edit: it's rewritten.
general {{
    hide_cursor = true
}}
background {{
    path = ~/.config/auxo/wallpaper.png
    blur_passes = 2
    blur_size = 6
    brightness = 0.45
    contrast = 1.1
}}
label {{
    text = cmd[update:1000] date +"%H:%M"
    font_size = 110
    font_family = Pixelify Sans Bold
    color = rgba(ecebeeff)
    shadow_passes = 2
    shadow_color = {_rgba(pal['accent'])}
    shadow_size = 6
    position = 0, 190
    halign = center
    valign = center
}}
label {{
    text = cmd[update:60000] date +"%A %d %B" | tr a-z A-Z
    font_size = 15
    font_family = Departure Mono
    color = {_rgba(pal['accent'])}
    position = 0, 95
    halign = center
    valign = center
}}
input-field {{
    size = 340, 52
    outline_thickness = 2
    outer_color = {_rgba(pal['accent'])}
    inner_color = rgba(08080aee)
    font_color = rgba(ecebeeff)
    font_family = Pixelify Sans
    check_color = {_rgba(pal.get('accent2', pal['accent']))}
    fail_color = rgba(ff3b4aff)
    fail_text = WRONG PASSWORD
    placeholder_text = <span foreground="##8a8590">// password</span>
    dots_spacing = 0.4
    dots_rounding = 0
    rounding = 0
    position = 0, -30
    halign = center
    valign = center
}}
label {{
    text = cmd[update:0] echo "$USER" | tr a-z A-Z
    font_size = 12
    font_family = Departure Mono
    color = rgba(8a8590ff)
    position = 0, -90
    halign = center
    valign = center
}}
label {{
    text = {version.upper() or "AUXO"}
    font_size = 11
    font_family = Departure Mono
    color = {_rgba(pal['accent'])}
    position = 0, 30
    halign = center
    valign = bottom
}}
"""


def version():
    try:
        d = dict(line.strip().split("=", 1) for line in open("/etc/os-release") if "=" in line)
        if d.get("ID") == "auxo":
            return "Auxo " + d.get("VERSION", "").strip('"')
    except OSError:
        pass
    return "Auxo"


def config(look, pal, home=None):
    pal = dict(pal, mode=look.get("mode", "dark"))
    if look.get("shell") == "pixel":
        return pixel(pal, version())
    return rounded(pal, version(), face=bool(home and os.path.exists(os.path.join(home, ".face"))))
