"""Auxo's game overlay: MangoHud in Auxo's look, in your accent.

FPS and frame time, CPU and GPU temperature and load, RAM and VRAM, the clock and the battery.
It shows in games started from Steam, Lutris and Heroic: their menu entries and Steam's own
"start with the computer" entry get MANGOHUD=1, and the games they start inherit it (a Steam that was
already running needs a restart: steam_state() tells). Auxo Games starts its games with `mangohud`,
which also covers OpenGL games; any other game: `mangohud GAME`. Right Shift + F12 hides it.

  config(accent, position, font)   → MangoHud.conf text
  enable(home, accent, position)   → writes the config and the launcher entries (returns the files)
  disable(home)                    → removes what enable wrote
  refresh(home, accent)            → re-colours an Auxo config after an accent change
  steam_state(uid)                 → "off" (not running) | "on" (has the overlay) | "restart" (started without it)
  check(home, uid)                 → [(ok, what)]: everything the overlay needs, for Settings and `overlay check`
"""
import glob
import os
import re
import shutil

from auxo_accents import ACCENTS, DEFAULT
from auxo_core import R, write_file

MARK = "# Auxo game overlay"
POSITIONS = ("top-left", "top-right", "bottom-left", "bottom-right")
# the font, copied next to the config: Steam's games run in a container that can't see /usr/share/fonts
FONTS = {"rounded": "/usr/share/fonts/inter/InterVariable.ttf", "pixel": "/usr/share/fonts/auxo/PixelifySans-Medium.ttf"}
PACKAGES = ("MangoHud", "Vulkan-Tools")          # Vulkan-Tools: vkcube, for "Test it"
PACKAGES_32 = ("MangoHud-32bit",)                # 32-bit games (with Void's multilib repository)
# the game launchers whose menu entries start their games with the overlay
LAUNCHERS = ("steam.desktop", "net.lutris.Lutris.desktop", "lutris.desktop", "com.heroicgameslauncher.hgl.desktop",
             "heroic.desktop", "com.valvesoftware.Steam.desktop")
APP_DIRS = ("/usr/share/applications", "/var/lib/flatpak/exports/share/applications")


def conf_path(home):
    return f"{home}/.config/MangoHud/MangoHud.conf"


def _hex(accent):
    a = ACCENTS.get(accent, ACCENTS[DEFAULT])[0]
    return a.lstrip("#").upper()


def font_path(home, style="rounded"):
    return f"{home}/.config/MangoHud/auxo-{style}.ttf"


def config(accent=DEFAULT, position="top-left", font=""):
    a = _hex(accent)
    position = position if position in POSITIONS else "top-left"
    return f"""{MARK} — written by auxo-tweak overlay (Settings → System → Game overlay)
# accent={accent}
# Show or hide it in a game: Right Shift + F12
toggle_hud=Shift_R+F12
position={position}
{("font_file=" + font) if font else "# font: MangoHud's own"}
font_size=22
round_corners={0 if font.endswith("-pixel.ttf") else 8}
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


def _style(home):
    try:
        import auxo_look
        return "pixel" if auxo_look.load(home).get("shell") == "pixel" else "rounded"
    except Exception:  # noqa: BLE001
        return "rounded"


def _copy_font(home, style=None):
    src = R(FONTS.get(style or _style(home), FONTS["rounded"]))
    if not os.path.exists(src):
        return ""
    for old in glob.glob(R(f"{home}/.config/MangoHud/auxo-*.ttf")):
        os.remove(old)
    dest = font_path(home, style or _style(home))
    os.makedirs(os.path.dirname(R(dest)), exist_ok=True)
    shutil.copyfile(src, R(dest))
    return dest


def enable(home, accent=DEFAULT, position="top-left", style=None):
    font = _copy_font(home, style)
    written = [conf_path(home)] + ([font] if font else [])
    write_file(conf_path(home), config(accent, position, font))
    auto = R(f"{home}/.config/autostart/steam.desktop")         # Steam's "start with the computer"
    if os.path.exists(auto):
        text = open(auto, encoding="utf-8", errors="replace").read()
        if "X-Auxo-Overlay=true" not in text:
            write_file(f"{home}/.config/autostart/steam.desktop", _launcher_entry(text if text.endswith("\n")
                                                                                 else text + "\n"))
            written.append(f"{home}/.config/autostart/steam.desktop")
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


def _unpatch(text):
    text = re.sub(r"^Exec=env MANGOHUD=1 ", "Exec=", text, flags=re.M)
    text = re.sub(r"(flatpak run )--env=MANGOHUD=1 ", r"\1", text)
    return text.replace("X-Auxo-Overlay=true\n", "")


def disable(home):
    removed = []
    p = R(conf_path(home))
    if os.path.exists(p) and open(p).read().startswith(MARK):
        os.remove(p)
        removed.append(conf_path(home))
        for f in glob.glob(R(f"{home}/.config/MangoHud/auxo-*.ttf")):
            os.remove(f)
    auto = R(f"{home}/.config/autostart/steam.desktop")
    if os.path.exists(auto) and "X-Auxo-Overlay=true" in open(auto, errors="replace").read():
        write_file(f"{home}/.config/autostart/steam.desktop", _unpatch(open(auto, errors="replace").read()))
        removed.append(f"{home}/.config/autostart/steam.desktop")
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
        font = next((font_path(home, st) for st in FONTS if os.path.exists(R(font_path(home, st)))), "")
        write_file(conf_path(home), config(accent, pos, font))
        return True
    return False


# ── is it going to show? ───────────────────────────────────────────────────────────────────────
def _procs(uid, names):
    for d in glob.glob(R("/proc/[0-9]*")):
        try:
            if os.stat(d).st_uid != uid:
                continue
            if open(f"{d}/comm").read().strip() in names:
                yield d
        except OSError:
            continue


def steam_state(uid):
    """Steam passes its environment to its games: started without MANGOHUD=1, no game of it shows the
    overlay until Steam restarts."""
    found = False
    for d in _procs(uid, ("steam", "steamwebhelper")):
        try:
            env = open(f"{d}/environ", "rb").read().split(b"\0")
        except OSError:
            continue
        if open(f"{d}/comm").read().strip() != "steam":
            continue
        found = True
        if b"MANGOHUD=1" in env:
            return "on"
    return "restart" if found else "off"


def _vulkan_layer():
    for d in ("/usr/share/vulkan/implicit_layer.d", "/etc/vulkan/implicit_layer.d"):
        for f in glob.glob(R(f"{d}/*[Mm]ango[Hh]ud*.json")):
            if "x86_64" in f or "64" not in f:
                return f
    return ""


def _hwmon(names):
    for d in glob.glob(R("/sys/class/hwmon/hwmon*")):
        try:
            if open(f"{d}/name").read().strip() in names:
                return True
        except OSError:
            pass
    return False


def check(home, uid, installed=None):
    """What the overlay needs, and whether it's there: [(ok, text)]."""
    if installed is None:
        def installed(p):
            import subprocess
            return subprocess.run(["xbps-query", p], stdout=subprocess.DEVNULL,
                                  stderr=subprocess.DEVNULL).returncode == 0
    out = []
    st = status(home)
    out.append((st is not None, "Turned on" + ("" if st != "custom" else " (with your own MangoHud.conf)")
                if st else "Turned off"))
    out.append((installed("MangoHud") and bool(_vulkan_layer()), "MangoHud and its Vulkan layer"))
    if os.path.isdir(R("/usr/lib32")):
        out.append((installed("MangoHud-32bit"), "MangoHud for 32-bit games"))
    out.append((_hwmon(("k10temp", "coretemp", "zenpower", "cpu_thermal", "acpitz")), "CPU temperature sensor"))
    nv = os.path.exists(R("/proc/driver/nvidia/version"))
    if nv:
        nvml = any(os.path.exists(R(p)) for p in ("/usr/lib/libnvidia-ml.so.1", "/usr/lib64/libnvidia-ml.so.1"))
        out.append((nvml, "NVIDIA temperature and load (NVML)"))
    else:
        out.append((_hwmon(("amdgpu", "i915", "xe", "nouveau")), "GPU temperature sensor"))
    s = steam_state(uid)
    if s == "restart":
        out.append((False, "Steam was started before the overlay: restart Steam"))
    elif s == "on":
        out.append((True, "Steam has the overlay"))
    return out


def restart_steam_argv():
    """Quit Steam and start it again with the overlay (run as you, not root)."""
    return ["sh", "-c", "steam -shutdown >/dev/null 2>&1; for i in $(seq 40); do pgrep -u \"$(id -u)\" -x steam "
                        ">/dev/null || break; sleep 0.5; done; MANGOHUD=1 setsid steam >/dev/null 2>&1 &"]


def test_argv():
    """A spinning cube with the overlay on it, to see it without starting a game."""
    if shutil.which("vkcube"):
        return ["mangohud", "vkcube"]
    if shutil.which("glxgears"):
        return ["mangohud", "glxgears"]
    return []
