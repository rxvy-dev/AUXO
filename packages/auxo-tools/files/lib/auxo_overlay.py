"""Auxo's game overlay: MangoHud in Auxo's look, in your accent.

FPS and frame time, CPU and GPU temperature and load, RAM and VRAM, the clock and the battery.
It shows in games started from Steam, Lutris and Heroic (their menu entries get MANGOHUD=1, and
the games they start inherit it); any other game: `mangohud GAME`. Right Shift + F12 hides it.

  config(accent, position)         → MangoHud.conf text
  enable(home, accent, position)   → writes the config and the launcher entries (returns the files)
  disable(home)                    → removes what enable wrote
  refresh(home, accent)            → re-colours an Auxo config after an accent change
"""
import os
import re

from auxo_accents import ACCENTS, DEFAULT
from auxo_core import R, write_file

MARK = "# Auxo game overlay"
POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right")
FONT = "/usr/share/fonts/auxo/PixelifySans-Medium.ttf"
# the game launchers whose menu entries start their games with the overlay
LAUNCHERS = ("steam.desktop", "net.lutris.Lutris.desktop", "lutris.desktop", "com.heroicgameslauncher.hgl.desktop",
             "heroic.desktop", "com.valvesoftware.Steam.desktop")
APP_DIRS = ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications")


def conf_path(home):
    return f"{home}/.config/MangoHud/MangoHud.conf"


def _hex(accent):
    a = ACCENTS.get(accent, ACCENTS[DEFAULT])[0]
    return a.lstrip("#").upper()


def config(accent=DEFAULT, position="top-left"):
    a = _hex(accent)
    position = position if position in POSITIONS else "top-left"
    return f"""{MARK} — written by auxo-tweak overlay (Settings → System → Game overlay)
# accent={accent}
# Show or hide it in a game: Right Shift + F12
toggle_hud=Shift_R+F12
position={position}
font_file={FONT}
font_size=22
round_corners=0
background_alpha=0.85
background_color=0D0F12
text_color=E8E8E8
table_columns=3

# FPS and frame time
fps
frametime
frame_timing=1
frametime_color={a}
engine_color={a}

# CPU and GPU: temperature and load
cpu_stats
cpu_temp
cpu_text=CPU
cpu_color={a}
gpu_stats
gpu_temp
gpu_text=GPU
gpu_color={a}

# RAM and VRAM
ram
ram_color={a}
vram
vram_color={a}

# clock and battery (the battery only shows on laptops)
time
time_format=%H:%M
battery
battery_color={a}
"""


def _launcher_entry(text):
    """The same menu entry, starting the launcher with MANGOHUD=1."""
    def fix(m):
        cmd = m.group(1)
        if "MANGOHUD=1" in cmd:
            return m.group(0)
        if re.match(r"^(/usr/bin/)?flatpak run ", cmd):
            cmd = re.sub(r"^((?:/usr/bin/)?flatpak run )", r"\1--env=MANGOHUD=1 ", cmd)
        else:
            cmd = "env MANGOHUD=1 " + cmd
        return f"Exec={cmd}"
    return re.sub(r"^Exec=(.*)$", fix, text, flags=re.M) + f"X-Auxo-Overlay=true\n"


def enable(home, accent=DEFAULT, position="top-left"):
    written = [conf_path(home)]
    write_file(conf_path(home), config(accent, position))
    for name in LAUNCHERS:
        for d in APP_DIRS:
            src = R(f"{d}/{name}")
            if os.path.exists(src):
                text = open(src, encoding="utf-8", errors="replace").read()
                if not text.endswith("\n"):
                    text += "\n"
                dest = f"{home}/.local/share/applications/{name}"
                write_file(dest, _launcher_entry(text))
                written.append(dest)
                break
    return written


def disable(home):
    removed = []
    p = R(conf_path(home))
    if os.path.exists(p) and open(p).read().startswith(MARK):
        os.remove(p)
        removed.append(conf_path(home))
    for name in LAUNCHERS:
        dest = R(f"{home}/.local/share/applications/{name}")
        if os.path.exists(dest) and "X-Auxo-Overlay=true" in open(dest, errors="replace").read():
            os.remove(dest)
            removed.append(dest)
    return removed


def status(home):
    p = R(conf_path(home))
    if not os.path.exists(p):
        return None
    text = open(p).read()
    if not text.startswith(MARK):
        return "custom"
    m = re.search(r"^position=(\S+)", text, re.M)
    return m.group(1) if m else "top-left"


def refresh(home, accent):
    """After an accent change: re-colour the overlay (only Auxo's own config, never one you wrote)."""
    pos = status(home)
    if pos and pos != "custom":
        write_file(conf_path(home), config(accent, pos))
        return True
    return False
