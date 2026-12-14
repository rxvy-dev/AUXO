"""Auxo's lock screen for Hyprland (hyprlock), in the shell's style.

  rounded (5.8): your wallpaper softly blurred, a big thin clock, your picture and name, a pill for
                 the password, what's playing and the battery at the bottom.
  pixel:         5.6's look: pixel type, sharp edges, your accent.
  windows:       Windows 11's sign-in: frosted wallpaper, the time on top, a big round picture, your
                 name and a square-cornered password box.
  mac:           macOS's login: your wallpaper, a huge clock on top, a small picture, your name and a
                 glass "Enter Password" pill at the bottom.
  retro:         Windows 98: a grey "Welcome to Auxo" dialog on teal.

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


def _face(face, size, pos, ring=None):
    if not face:
        return ""
    border = f"border_size = 3\n    border_color = {ring}" if ring else "border_size = 0"
    return f"""image {{
    path = ~/.face
    size = {size}
    rounding = -1
    {border}
    position = {pos}
    halign = center
    valign = {"bottom" if pos.endswith("b") else "center"}
}}
""".replace(f"position = {pos}", f"position = {pos.rstrip('b')}")


NAME = 'getent passwd "$USER" | cut -d: -f5 | cut -d, -f1 | grep . || echo "$USER"'


def windows(pal, version="", face=True):
    acc = pal["accent"]
    return f"""# Auxo lock screen (Windows style: Windows 11's sign-in) — written by auxo-tweak. Don't edit: it's rewritten.
general {{
    hide_cursor = true
    grace = 0
}}
background {{
    path = ~/.config/auxo/wallpaper.png
    blur_passes = 4
    blur_size = 12
    brightness = 0.55
    vibrancy = 0.12
}}
label {{
    text = cmd[update:1000] date +"%-H:%M"
    font_size = 96
    font_family = Inter SemiBold
    color = rgba(ffffffee)
    position = 0, 330
    halign = center
    valign = center
}}
label {{
    text = cmd[update:60000] date +"%A, %B %-d"
    font_size = 22
    font_family = Inter
    color = rgba(ffffffdd)
    position = 0, 245
    halign = center
    valign = center
}}
""" + (_face(face, 168, "0, 40") if face else f"""shape {{
    size = 168, 168
    color = rgba(ffffff26)
    rounding = -1
    position = 0, 40
    halign = center
    valign = center
}}
label {{
    text = cmd[update:0] echo "$USER" | cut -c1 | tr a-z A-Z
    font_size = 64
    font_family = Inter SemiBold
    color = rgba(ffffffee)
    position = 0, 40
    halign = center
    valign = center
}}
""") + f"""label {{
    text = cmd[update:0] {NAME}
    font_size = 26
    font_family = Inter SemiBold
    color = rgba(ffffffff)
    position = 0, -78
    halign = center
    valign = center
}}
input-field {{
    size = 296, 40
    outline_thickness = 1
    rounding = 4
    outer_color = rgba(ffffff40)
    inner_color = rgba(1c1c1ccc)
    font_color = rgba(ffffffff)
    font_family = Inter
    check_color = {_rgba(acc)}
    fail_color = rgba(ff6b6bff)
    fail_text = The password is incorrect. Try again.
    placeholder_text = <span foreground="##ffffffaa">Password</span>
    dots_size = 0.22
    dots_spacing = 0.3
    dots_center = false
    fade_on_empty = false
    position = 0, -138
    halign = center
    valign = center
}}
label {{
    text = Sign-in options: password
    font_size = 12
    font_family = Inter
    color = rgba(ffffffaa)
    position = 0, -186
    halign = center
    valign = center
}}
label {{
    text = cmd[update:30000] for b in /sys/class/power_supply/BAT*; do [ -e "$b/capacity" ] && echo "$(cat $b/capacity)%"; break; done
    font_size = 13
    font_family = Inter
    color = rgba(ffffffcc)
    position = -36, 30
    halign = right
    valign = bottom
}}
"""


def mac(pal, version="", face=True):
    return f"""# Auxo lock screen (Mac style: macOS's login) — written by auxo-tweak. Don't edit: it's rewritten.
general {{
    hide_cursor = true
    grace = 0
}}
background {{
    path = ~/.config/auxo/wallpaper.png
    blur_passes = 0
    brightness = 0.9
}}
label {{
    text = cmd[update:60000] date +"%A %-d %B"
    font_size = 24
    font_family = Inter SemiBold
    color = rgba(ffffffd9)
    position = 0, 395
    halign = center
    valign = center
}}
label {{
    text = cmd[update:1000] date +"%-I:%M"
    font_size = 150
    font_family = Inter Bold
    color = rgba(ffffffd0)
    position = 0, 270
    halign = center
    valign = center
}}
""" + (_face(face, 64, "0, 178b") if face else f"""shape {{
    size = 64, 64
    color = rgba(ffffff40)
    rounding = -1
    position = 0, 178
    halign = center
    valign = bottom
}}
label {{
    text = cmd[update:0] echo "$USER" | cut -c1 | tr a-z A-Z
    font_size = 26
    font_family = Inter SemiBold
    color = rgba(ffffffff)
    position = 0, 192
    halign = center
    valign = bottom
}}
""") + f"""label {{
    text = cmd[update:0] {NAME}
    font_size = 15
    font_family = Inter SemiBold
    color = rgba(ffffffff)
    position = 0, 140
    halign = center
    valign = bottom
}}
input-field {{
    size = 200, 32
    outline_thickness = 0
    rounding = -1
    inner_color = rgba(ffffff38)
    font_color = rgba(ffffffff)
    font_family = Inter
    check_color = rgba(ffffff66)
    fail_color = rgba(ff6b6bff)
    fail_text = Wrong password
    placeholder_text = <span foreground="##ffffffb0">Enter Password</span>
    dots_size = 0.24
    dots_spacing = 0.35
    fade_on_empty = false
    position = 0, 86
    halign = center
    valign = bottom
}}
label {{
    text = Enter your password to unlock
    font_size = 11
    font_family = Inter
    color = rgba(ffffff99)
    position = 0, 56
    halign = center
    valign = bottom
}}
"""


def retro(pal, version=""):
    font = "Pixelify Sans"
    return f"""# Auxo lock screen (Retro style: Windows 98) — written by auxo-tweak. Don't edit: it's rewritten.
general {{
    hide_cursor = false
    grace = 0
}}
background {{
    color = rgba(008080ff)
}}
# the dialog: grey, raised (light top-left edge, dark bottom-right shadow), with a blue title bar
shape {{
    size = 444, 214
    color = rgba(404040ff)
    rounding = 0
    position = 2, -2
    halign = center
    valign = center
}}
shape {{
    size = 440, 210
    color = rgba(c0c0c0ff)
    rounding = 0
    border_size = 2
    border_color = rgba(ffffffff)
    position = 0, 0
    halign = center
    valign = center
}}
shape {{
    size = 432, 24
    color = rgba(000080ff)
    rounding = 0
    position = 0, 89
    halign = center
    valign = center
}}
label {{
    text = Welcome to Auxo
    font_size = 12
    font_family = {font} SemiBold
    color = rgba(ffffffff)
    position = 0, 89
    halign = center
    valign = center
}}
label {{
    text = cmd[update:0] echo "Type the password for $USER to unlock Auxo."
    font_size = 12
    font_family = {font}
    color = rgba(000000ff)
    position = 0, 46
    halign = center
    valign = center
}}
label {{
    text = Password:
    font_size = 12
    font_family = {font}
    color = rgba(000000ff)
    position = -150, 4
    halign = center
    valign = center
}}
input-field {{
    size = 240, 26
    outline_thickness = 2
    rounding = 0
    outer_color = rgba(808080ff)
    inner_color = rgba(ffffffff)
    font_color = rgba(000000ff)
    font_family = {font}
    check_color = rgba(000080ff)
    fail_color = rgba(800000ff)
    fail_text = Incorrect password
    placeholder_text = <span foreground="##808080">password</span>
    dots_size = 0.2
    dots_spacing = 0.3
    dots_rounding = 0
    dots_center = false
    fade_on_empty = false
    position = 40, 4
    halign = center
    valign = center
}}
shape {{
    size = 84, 26
    color = rgba(c0c0c0ff)
    rounding = 0
    border_size = 2
    border_color = rgba(000000ff)
    position = 0, -56
    halign = center
    valign = center
}}
label {{
    text = OK
    font_size = 12
    font_family = {font}
    color = rgba(000000ff)
    position = 0, -56
    halign = center
    valign = center
}}
label {{
    text = cmd[update:1000] date +"%-I:%M %p"
    font_size = 12
    font_family = {font}
    color = rgba(ffffffff)
    position = -20, 14
    halign = right
    valign = bottom
}}
"""


def layout_of(home):
    """The desktop style (the Auxo Shell's layout): windows, mac, retro, or anything else."""
    import json
    try:
        with open(os.path.join(home, ".config/auxo/shell.json")) as f:
            return json.load(f).get("layout", "auxo")
    except (OSError, ValueError, AttributeError, TypeError):
        return "auxo"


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
    face = bool(home and os.path.exists(os.path.join(home, ".face")))
    style = layout_of(home) if home else "auxo"
    if style == "windows":
        return windows(pal, version(), face)
    if style == "mac":
        return mac(pal, version(), face)
    if style == "retro":
        return retro(pal, version())
    if look.get("shell") == "pixel":
        return pixel(pal, version())
    return rounded(pal, version(), face=face)
