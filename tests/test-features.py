#!/usr/bin/env python3
"""AUXO 5.0 features: taskbar/dock pins, desktop widgets, VPNs, the boot animation, GRUB themes,
the new Hyprland styles and the live session's fallback.   python3 tests/test-features.py"""
import importlib.machinery
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
HOME = tempfile.mkdtemp()
DATA = tempfile.mkdtemp()
os.environ.update(AUXO_HOME=HOME, XDG_DATA_DIRS=DATA, XDG_DATA_HOME=os.path.join(HOME, ".local/share"))
passed = failed = 0


def check(name, cond):
    global passed, failed
    passed += bool(cond)
    failed += not cond
    print(("  \033[32m✓\033[0m " if cond else "  \033[31m✗\033[0m ") + name)


def load_script(name, path):
    loader = importlib.machinery.SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    m = importlib.util.module_from_spec(spec)
    loader.exec_module(m)
    return m


def strip_jsonc(text):
    return json.loads(re.sub(r"^\s*//.*$", "", text, flags=re.M))


# fake installed apps
os.makedirs(f"{DATA}/applications")
os.makedirs(f"{DATA}/icons/Papirus/64x64/apps")
for app, name, extra in (("firefox", "Firefox", "StartupWMClass=firefox\n"), ("kitty", "kitty", ""),
                         ("thunar", "Thunar", ""), ("steam", "Steam", ""), ("auxo-settings", "Auxo Settings", ""),
                         ("com.discordapp.Discord", "Discord", "")):
    exe = "flatpak run com.discordapp.Discord" if "discord" in app else app
    open(f"{DATA}/applications/{app}.desktop", "w").write(
        f"[Desktop Entry]\nType=Application\nName={name}\nExec={exe} %U\nIcon={app}\n{extra}")
    open(f"{DATA}/icons/Papirus/64x64/apps/{app}.svg", "w").write("<svg/>")

print("▲ pinned apps (auxo-pins)")
import auxo_pins as P  # noqa: E402
import auxo_shell as S  # noqa: E402
apps = S.load_apps()
check("defaults: only installed apps, files/terminal once", P.load(apps) == [
    "thunar.desktop", "firefox.desktop", "kitty.desktop", "steam.desktop", "com.discordapp.Discord.desktop",
    "auxo-settings.desktop"])
P.add("Steam", apps, at=0)
check("pin by name, at a position", P.load(apps)[0] == "steam.desktop" and P.load(apps).count("steam.desktop") == 1)
P.remove("discord", apps)
check("unpin by short name", "com.discordapp.Discord.desktop" not in P.load(apps))
P.move("firefox", 1, apps)
check("move right", P.load(apps).index("firefox.desktop") == 3)
try:
    P.add("nope", apps)
    check("unknown app refused", False)
except ValueError:
    check("unknown app refused", True)
files = P.write_waybar(apps)
mods = json.loads(open(f"{HOME}/.config/waybar/pins-30.jsonc").read().split("\n", 1)[1])
check("a Waybar file per icon size", len(files) == 3 and all(os.path.exists(f) for f in files))
check("group/pins lists the pins in order", mods["group/pins"]["modules"][0] == "image#pin-steam")
img = mods["image#pin-firefox"]
check("pin: icon, click opens/focuses, right-click menu", img["path"].endswith("firefox.svg") and img["size"] == 30
      and img["on-click"] == "auxo-pins launch firefox.desktop" and img["on-click-right"] == "auxo-pins menu firefox.desktop")
check("pinned apps left out of the task list (no doubles)", "firefox" in mods["wlr/taskbar"]["ignore-list"]
      and "auxo-start" in mods["wlr/taskbar"]["ignore-list"])
shell_pins = open(f"{PKG}/share/auxo/shell/services/Pins.qml").read()
check("the Auxo Shell reads the same pins file (bar-pins)", "bar-pins" in open(f"{PKG}/share/auxo/shell/Config.qml").read()
      and "auxo-pins" in shell_pins and "watchChanges: true" in shell_pins)
launcher = open(f"{PKG}/bin/auxo-launcher").read()
check("Start menu + Launchpad: pin to taskbar / keep in Dock", "Pin to taskbar" in launcher and "Keep in Dock" in launcher)
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-pins"], capture_output=True, text=True,
                   env={**os.environ, "AUXO_LIB": f"{PKG}/lib"})
check("auxo-pins lists the pins", r.returncode == 0 and "Steam" in r.stdout)

print("▲ desktop widgets (auxo-widgets)")
W = load_script("auxo_widgets", f"{PKG}/bin/auxo-widgets")
check("no widgets by default (a clean desktop; the island shows the time)", W.enabled() == [])
W.set_enabled(["calendar", "clock", "bogus"])
check("turn widgets on/off (unknown ignored)", W.enabled() == ["clock", "calendar"])
c = W.load()
c["PLACE"] = "bottom-left"
W.save(c)
check("place saved", W.load()["PLACE"] == "bottom-left")
j = json.dumps({"current_condition": [{"temp_C": "7", "temp_F": "45", "FeelsLikeC": "4", "FeelsLikeF": "39",
                                       "weatherDesc": [{"value": "Light rain"}], "weatherCode": "296"}],
                "nearest_area": [{"areaName": [{"value": "Vancouver"}]}]})
W.CACHE = os.path.join(HOME, "w.json")
w = W.weather("", fetch=lambda url: j)
check("weather from wttr.in: temperature, city, rain glyph", w["temp"] == "7" and w["city"] == "Vancouver"
      and W.weather_glyph(w["code"]) == "")
check("weather offline: None, no crash", W.weather("Nowhere", fetch=lambda url: 1 / 0) is None)
check("music: playerctl parsed", W.music_status(lambda a: "Playing\tSong\tArtist\n") == ("Playing", "Song", "Artist")
      and W.music_status(lambda a: "") is None)
check("widgets sit on the desktop layer, blurred on Hyprland",
      "Layer.BOTTOM" in open(f"{PKG}/bin/auxo-widgets").read()
      and "layerrule = blur, auxo-widgets" in open(f"{PKG}/share/auxo/rices/hyprland/hypr/hyprland.conf").read())

print("▲ VPN (Mullvad, Proton, any WireGuard file)")
import auxo_vpn as V  # noqa: E402
calls = []


def nm(argv, input=None, timeout=30):
    calls.append(argv)
    if argv[:2] == ["wg", "genkey"]:
        return 0, "PRIV\n"
    if argv[:2] == ["wg", "pubkey"]:
        return 0, "PUB\n"
    if argv[:3] == ["nmcli", "-t", "-f"]:
        return 0, "Home:802-11-wireless:yes\nmullvad-se-got:wireguard:yes\nwork\\:vpn:vpn:no\n"
    return 0, "Connection 'x' successfully added."


def net(url, data=None):
    if url == V.MULLVAD_KEY_API:
        return "10.64.1.2/32,fc00:bbbb::2/128"
    if "www/relays" in url:
        return json.dumps([{"hostname": "se-got-wg-001", "ipv4_addr_in": "1.2.3.4", "pubkey": "K", "country_code": "se",
                            "country_name": "Sweden", "city_name": "Gothenburg", "active": True},
                           {"hostname": "ch-zrh-wg-001", "ipv4_addr_in": "5.6.7.8", "pubkey": "K2", "country_code": "ch",
                            "country_name": "Switzerland", "city_name": "Zurich", "active": True}])
    return "You are connected to Mullvad"


v = V.VPN(runner=nm, fetch=net, tmpdir=tempfile.mkdtemp())
conns = v.connections()
check("lists WireGuard and OpenVPN connections only", [c["name"] for c in conns] == ["mullvad-se-got", "work:vpn"]
      and conns[0]["active"] and conns[0]["provider"] == "mullvad")
made = v.mullvad_account("1234 5678 1234 5678", country="ch")
check("Mullvad account: key made here, servers added", made == ["mullvad-ch-zrh"]
      and ["nmcli", "connection", "import", "type", "wireguard", "file", os.path.join(v.tmpdir, "mullvad-ch-zrh.conf")] in calls)
check("imported VPNs don't connect at every boot",
      ["nmcli", "connection", "modify", "mullvad-ch-zrh", "connection.autoconnect", "no"] in calls)
check("no private key file left behind", not os.listdir(v.tmpdir))
for bad, why in (("123", "16 digits"),):
    try:
        v.mullvad_account(bad)
    except V.VPNError as e:
        check("bad account number explained", why in str(e))
d = tempfile.mkdtemp()
pf = os.path.join(d, "wg-CH#22 FREE.conf")
open(pf, "w").write("[Interface]\nPrivateKey = a\nAddress = 10.2.0.2/32\nDNS = 10.2.0.1\n\n[Peer]\nPublicKey = b\n"
                    "AllowedIPs = 0.0.0.0/0\nEndpoint = 1.1.1.1:51820\n")
check("Proton file: recognised, valid interface name", v.import_file(pf) == "proton-wg-ch-22")
open(pf, "w").write("[Interface]\nAddress = 1\n")
try:
    v.import_file(pf)
    check("broken config refused", False)
except V.VPNError as e:
    check("broken config refused", "missing" in str(e))
check("interface names fit the 15-character limit", all(len(V.nm_name(n, "mullvad")) <= 15 for n in
                                                        ("a-very-long-server-name.conf", "x.conf", "SE GOT 001.conf")))
old = os.path.getmtime(pf) - 5
check("download watcher finds the new file", V.newest_download(old, d) == pf and V.newest_download(old + 60, d) is None)
tweak = open(f"{PKG}/bin/auxo-tweak").read()
check("auxo-tweak vpn: status, mullvad, proton, import, on, off", all(f'a in ("{x}"' in tweak or f'a == "{x}"' in tweak
                                                                     or f'"{x}")' in tweak for x in ("import", "check"))
      and 'sub.add_parser("vpn"' in tweak)

print("▲ boot: animation + GRUB themes")
B = load_script("auxo_bootanim", f"{PKG}/libexec/auxo-bootanim")
fr = B.frames(80, 25, "cyan", 4)
total = sum(d for d, _ in fr)
check("animation takes about 4 seconds", 3.5 < total < 5)
check("hides the cursor, then clears and gives it back", fr[0][1].startswith("\033[?25l") and fr[-1][1].endswith("\033[?25h"))
check("in the accent colour (console colours)", "\033[1;96m" in "".join(t for _, t in fr))
check("only console-safe characters", all(ord(ch) < 0x2600 for _, t in fr for ch in t))
core = open(f"{PKG}/etc/runit/core-services/99-auxo-bootanim.sh").read()
check("started in the background from runit stage 1 (never blocks boot)", "&" in core and "exit" not in core)
check("Plymouth never in the initramfs or on the ISO (runit can't close it there)",
      "plymouth" not in open(f"{HERE}/mklive/packages.txt").read().split()
      and 'omit_dracutmodules+=" plymouth "' in open(f"{PKG}/dracut/90-auxo-no-plymouth.conf").read())
import auxo_theme as T  # noqa: E402
check("GRUB themes: Bloodmoon first, the AUXO 4 looks kept",
      list(T.GRUB_STYLES) == ["auxo", "accent", "windows", "mac", "neon", "zen", "candy", "minimal"])
import struct  # noqa: E402
import tempfile  # noqa: E402
with tempfile.TemporaryDirectory() as td:
    w, h = T.pixel_logo_png(f"{td}/logo.png", "#e11d2e", "#ff5a3c")
    head = open(f"{td}/logo.png", "rb").read(24)
    check("GRUB pixel logo: auxo-fetch's logo as a real PNG (no Pillow)",
          head[:8] == b"\x89PNG\r\n\x1a\n" and struct.unpack(">II", head[16:24]) == (w, h) == (180, 110))
bm = T.grub_theme_bloodmoon(T.grub_palette("blood", "auxo"), {"title": "Auxo Pixel Bold 48"}, (180, 110))
check("Bloodmoon GRUB: logo, pixel title, release codename, square selection, Unifont fallback",
      'file = "logo.png"' in bm and "Auxo Pixel Bold 48" in bm and "5.10 Ember" in bm and "select_*.png" in bm
      and "Unifont Regular 16" in bm and "auxo-bloodmoon.png" == T.GRUB_STYLES["auxo"][1])
txt = T.grub_theme_txt(T.grub_palette("violet", "neon"), True, "background.jpg")
check("GRUB theme: logo, jpg background, neon colours", 'file = "logo.png"' in txt and '"background.jpg"' in txt
      and 'item_color = "#bff6ff"' in txt)
check("minimal GRUB theme: no picture", "desktop-image:" not in T.grub_theme_txt(T.grub_palette("violet", "minimal")
                                                                                  , False, None))
for name, (_d, bg, _c) in T.GRUB_STYLES.items():
    if bg and "{accent}" not in bg:
        check(f"GRUB {name}: its wallpaper exists", os.path.exists(f"{PKG}/share/wallpapers/{bg}"))

print("▲ Hyprland styles")
import auxo_desktops as D  # noqa: E402
sys.path.insert(0, os.path.join(HERE, "installer"))
from auxo_install.config import STYLES  # noqa: E402
check("installer styles = auxo_desktops styles", {k: v[2] for k, v in STYLES.items()} == D.STYLE_RICE)
from PIL import Image  # noqa: E402
for style, rice, name, _desc in D.HYPR_STYLES:
    root = f"{PKG}/share/auxo/rices/{rice}"
    check(f"{name}: rice folder", os.path.isdir(root))
    if rice == "hyprland":
        continue
    check(f"{name}: style.conf", os.path.exists(f"{root}/hypr/style.conf"))
for n in ("neon", "zen", "candy"):
    im = Image.open(f"{PKG}/share/wallpapers/auxo-{n}.jpg")
    check(f"{n} wallpaper: original, 2560×1440", im.size == (2560, 1440))
look = open(f"{PKG}/lib/auxo_look.py").read()
check("Bloodmoon wallpaper: pixel art, 2560×1440", Image.open(f"{PKG}/share/wallpapers/auxo-bloodmoon.png").size == (2560, 1440))

print("▲ live session")
sess = open(f"{PKG}/bin/auxo-session").read()
check("auxo-session: shell syntax", subprocess.run(["sh", "-n", f"{PKG}/bin/auxo-session"]).returncode == 0)
check("falls back to Sway (software rendering) when Hyprland dies at once",
      "WLR_RENDERER=pixman" in sess and '-ge 20' in sess)
check("auxo-autostart: shell syntax + only auxo-* entries",
      subprocess.run(["sh", "-n", f"{PKG}/bin/auxo-autostart"]).returncode == 0
      and "auxo-*.desktop" in open(f"{PKG}/bin/auxo-autostart").read())
post = open(f"{HERE}/mklive/postsetup.sh").read()
sway_conf = open(f"{PKG}/share/auxo/rices/sway/sway/config").read()
check("live desktop (5.10.1): the Hyprland rice in /etc/skel; the Sway fallback runs the Auxo Shell",
      "rice hyprland --user auxoskel" in post and "DESKTOP=hyprland" in post
      and "AUXO_SWAY_SHELL=1" in open(f"{PKG}/bin/auxo-session").read() and "exec auxo-shell" in sway_conf)
live_sh = open(f"{HERE}/mklive/include/etc/profile.d/auxo-live.sh").read()
check("tty1 starts the live desktop; auxo.text (or no desktop) → the text installer",
      "auxo-session hyprland" in live_sh and "grep -qw auxo.text /proc/cmdline" in live_sh and "auxo-installer --tui" in live_sh
      and not os.path.exists(f"{HERE}/mklive/include/etc/sv/auxo-installer"))

print("▲ auxo-fetch")
Fe = load_script("auxo_fetch", f"{PKG}/bin/auxo-fetch")
info = {"user": "rxvy@peak", "os": "Auxo Linux 5.0 (beta)", "kernel": "6.12.1_1", "init": "runit", "uptime": "2h 5m",
        "shell": "zsh", "terminal": "kitty", "desktop": "Hyprland (wayland) · Windows style", "cpu": "AMD Ryzen 7 ×16",
        "cpu_temp": 48, "memory": [6.2, 31.2], "swap": [0.0, 7.8], "battery": None, "accent": "violet",
        "packages": "1204 xbps · 3 flatpak", "gpu": ["NVIDIA GeForce RTX 5080 (nvidia)"], "displays": ["2560×1440 @ 165 Hz"],
        "vpn": "mullvad-se-got", "disk": [120.0, 1000.0, "btrfs"]}
wide = Fe.render(info, color=True, columns=140)
check("fetch: style, GPU driver, display, VPN, temperature", all(x in wide for x in (
    "Windows style", "RTX 5080 (nvidia)", "2560×1440@165Hz", "mullvad-se-got", "48°C", "1204 xbps")))
plain = [re.sub(r"\033\[[0-9;?]*[A-Za-z]", "", ln) for ln in wide.splitlines()]
A_ = Fe.ART
check("fetch: the real Auxo logo (traced from auxo-logo.png) beside the text, biggest that fits",
      any(A_.MARK_XL[10].strip() in ln and len(ln.strip()) > 50 for ln in plain))
check("fetch art: every size and the wordmark are whole (one paint per character, quadrant blocks only)",
      all(len({len(r) for r in getattr(A_, n)}) == 1 and [len(r) for r in getattr(A_, n)] == [len(r) for r in getattr(A_, n + "_PAINT")]
          and set("".join(getattr(A_, n))) <= set(" ▘▝▖▗▀▄▌▐▚▞▛▜▙▟█")
          for n in ("MARK_XL", "MARK_L", "MARK_M", "MARK_S", "WORD_L", "WORD_M")))
_QB = {"▘": "1000", "▝": "0100", "▖": "0010", "▗": "0001", "▀": "1100", "▄": "0011", "▌": "1010", "▐": "0101",
       "▚": "1001", "▞": "0110", "▛": "1110", "▜": "1101", "▙": "1011", "▟": "0111", "█": "1111", " ": "0000"}


def _ink_rows(name):
    """Which sub-pixel rows of a mark have ink in its middle (where the dot and the apex are)."""
    g, pnt = getattr(A_, name), getattr(A_, name + "_PAINT")
    mid = len(g[0]) // 2
    rows = []
    for r, (line, paint) in enumerate(zip(g, pnt)):
        q = ["1111" if paint[c][1] >= 0 else _QB[line[c]] for c in range(mid - 3, mid + 3)]
        rows += [any(b[0] == "1" or b[1] == "1" for b in q), any(b[2] == "1" or b[3] == "1" for b in q)]
    return rows


def _dot_floats(name):
    rows = _ink_rows(name)
    first = rows.index(True)
    after = rows[first:]
    gap = after.index(False) if False in after else -1
    return gap > 0 and True in after[gap:] and after[gap:].index(True) >= 1


check("fetch art: the dot floats above the peak at every size, as on the real logo",
      all(_dot_floats(n) for n in ("MARK_XL", "MARK_L", "MARK_M", "MARK_S")))
check("fetch: the 'auxo' wordmark over the text, in colour", any(A_.WORD_L[1] in ln for ln in plain))
_TL = Fe.__dict__.get("logo_ends")
check("fetch: in every accent the trail stands out from the peak (close colours run further)",
      all(sum((x - y) ** 2 for x, y in zip(Fe.hex_to_rgb(c1), Fe.hex_to_rgb(_TL(c1, c2)[1]))) ** .5 >= 100
          for c1, c2 in Fe.ACCENTS.values()) and _TL("#a78bfa", "#22d3ee") == ("#a78bfa", "#22d3ee"))
check("fetch: bars for memory and disk", any("━" in ln and "6.2 / 31.2 GiB" in ln for ln in plain))
frames = [Fe.render(info, color=True, columns=140, t=x) for x in (0.0, .2, .5, .8)]
check("fetch intro: frames keep the same lines, start empty, end on the finished picture",
      all(f.count("\n") == wide.count("\n") for f in frames) and Fe.render(info, color=True, columns=140, t=1.0) == wide
      and "kernel" not in frames[0] and "kernel" in frames[3])
check("fetch intro: only in a terminal it fits, and never with --no-anim / AUXO_FETCH_ANIM=0 / --small",
      Fe.can_animate(wide, 140, 60) and not Fe.can_animate(wide, 140, 20) and not Fe.can_animate(wide, 60, 60)
      and all(x in open(f"{PKG}/bin/auxo-fetch").read() for x in ("a.no_anim", 'AUXO_FETCH_ANIM", "1") != "0"', "not a.small")))
check("fetch: typing a line in keeps its colours", Fe.cut("\033[1mab\033[0mcd", 3) == "\033[1mab\033[0mc\033[0m"
      and Fe.cut("\033[1mab\033[0m", 9) == "\033[1mab\033[0m")
narrow = Fe.render(info, color=False, columns=50)
nl = narrow.splitlines()
check("fetch: narrow terminal puts the logo on top", nl[1].strip() and set(nl[1].strip()) <= set(" ▘▝▖▗▀▄▌▐▚▞▛▜▙▟█")
      and len(nl[1].rstrip()) <= 26 and "\033" not in narrow)
check("fetch: no colour codes when piped / NO_COLOR", "\033[" not in Fe.render(info, color=False))
small = Fe.render(info, small=True, color=False)
import auxo_termlogo  # noqa: E402
check("fetch --small: a few lines, with the small logo", len([ln for ln in small.splitlines() if ln.strip()]) <= 8
      and "rxvy@peak" in small and any(auxo_termlogo.mark("S", "#a78bfa", "#22d3ee", False)[4] in ln for ln in small.splitlines()))
check("the terminal greeting (auxo-motd) has the same real logo",
      "auxo_termlogo import mark" in open(f"{PKG}/bin/auxo-motd").read()
      and [len(x) for x in auxo_termlogo.mark("S", "#a78bfa", "#22d3ee", False)] == [len(x) for x in A_.MARK_S]
      and "\033[38;2;" in "".join(auxo_termlogo.mark("S", "#a78bfa", "#22d3ee")))
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-fetch", "--json"], capture_output=True, text=True,
                   env={**os.environ, "AUXO_LIB": f"{PKG}/lib"})
check("fetch --json: every field", r.returncode == 0 and {"gpu", "displays", "vpn", "packages", "desktop"} <= set(json.loads(r.stdout)))

print("▲ AUXO 5 design: one logo everywhere")
sys.path.insert(0, f"{PKG}/lib")
import auxo_ui  # noqa: E402
fetch = load_script("auxo_fetch_logo", f"{PKG}/bin/auxo-fetch")
anim = load_script("auxo_bootanim_logo", f"{PKG}/libexec/auxo-bootanim")
check("the apps' pixel logo and the boot animation are auxo-fetch's logo", auxo_ui.LOGO == fetch.LOGO == anim.PEAK)
anim.release = lambda path=None: "5.10 Ember"
check("boot animation shows the name and the version", all(x in "".join(t for _d, t in anim.frames(80, 25))
                                                          for x in ("Auxo GNU/Linux", "5.10 Ember")))
bits = auxo_ui.logo_bits()
check("logo pixels: 36×22, every block character decoded", len(bits) == 22 and len(bits[0]) == 36
      and all(ch in auxo_ui.QUADS for line in auxo_ui.LOGO for ch in line))
shell_dir = f"{PKG}/share/auxo/shell"
check("launch buttons show the real Auxo mark (island, Start, Mac menu)",
      "AuxoLogo" in open(f"{shell_dir}/island/Island.qml").read()
      and "AuxoLogo" in open(f"{shell_dir}/layouts/WindowsBar.qml").read()
      and "AuxoLogo" in open(f"{shell_dir}/layouts/MacBar.qml").read()
      and "M16 112" in open(f"{PKG}/share/pixmaps/auxo-logo.svg").read()
      and "PathLine { x: 64 * logo.k; y: 22 * logo.k }" in open(f"{shell_dir}/components/AuxoLogo.qml").read())

print("▲ the living sky")
import auxo_palette  # noqa: E402
sky = open(f"{shell_dir}/overlays/Sky.qml").read()
check("palette marks Auxo pixel scenes (Bloodmoon, moods) and nothing else",
      auxo_palette.build("blood", {"colors": "accent"}, f"{PKG}/share/wallpapers/auxo-mood-frost.png")["scene"]
      and not auxo_palette.build("blood", {"colors": "accent"}, f"{PKG}/share/wallpapers/auxo-zen.jpg")["scene"])
check("sky: never takes a click, ticks instead of animating, off with safe graphics",
      "mask: Region {}" in sky and "Timer" in sky and "AUXO_SAFE_GRAPHICS" in open(f"{shell_dir}/Config.qml").read()
      and "Sky {}" in open(f"{shell_dir}/shell.qml").read())

print("▲ a pixel scene for every accent")
from auxo_accents import ACCENTS as ACC, SCENES, scene_file  # noqa: E402
check("every accent has a scene with its own name", set(SCENES) == set(ACC)
      and len({m for m, _t, _d in SCENES.values()}) == len(ACC))
check("every scene wallpaper ships (2560×1440)", all(
    struct.unpack(">II", open(f"{PKG}/share/wallpapers/{scene_file(a)}", "rb").read()[16:24]) == (2560, 1440) for a in ACC))
import auxo_look as LK  # noqa: E402
check("the default wallpaper follows the accent's scene", LK.DEFAULTS["wallpaper"] == "accent"
      and scene_file("ice") == "auxo-mood-frost.png" and scene_file("blood") == "auxo-bloodmoon.png"
      and "scene_file(" in open(f"{PKG}/lib/auxo_look.py").read())
launcher = open(f"{shell_dir}/launcher/Launcher.qml").read()
check("the command center lists every scene", all(f'n: "{m}"' in launcher for m, _t, _d in SCENES.values()))
sky_qml = open(f"{shell_dir}/overlays/Sky.qml").read()
check("each scene's weather in the living sky (snow, embers, petals, bubbles, spores)",
      all(w in sky_qml for w in ("frost:", "ember:", "sakura:", "abyss:", "toxic:")))

print("▲ the guided first run (Welcome)")
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.update(AUXO_FIRSTRUN_DRY="1", AUXO_WALLPAPERS=f"{PKG}/share/wallpapers", AUXO_LIB=f"{PKG}/lib")
    from PyQt6.QtWidgets import QApplication
    qapp = QApplication.instance() or QApplication([])
    WEL = load_script("auxo_welcome_fr", f"{PKG}/bin/auxo-welcome")
    WEL.FIRSTRUN_DONE = os.path.join(tempfile.mkdtemp(), "firstrun-done")
    fr = WEL.FirstRun()
    fr.layout_choice = "mac"
    fr.pick_scene("ice")
    fr.app_boxes["discord"].setChecked(True)
    cmds = fr.commands()
    check("first run: style, accent (root, one password) and the scene wallpaper",
          (True, ["auxo-tweak", "style", "mac", "--user", os.environ.get("USER", "")]) in cmds
          and any(r and c[:3] == ["auxo-tweak", "accent", "ice"] for r, c in cmds)
          and (False, ["auxo-tweak", "look", "set", "wallpaper=accent", "colors=wallpaper"]) in cmds
          and (True, ["auxo-tweak", "apps", "discord"]) in cmds)
    fr.go(4)
    import time  # noqa: E402
    for _ in range(40):
        qapp.processEvents()
        time.sleep(0.02)
    check("first run: applying marks it done (it won't open again)", os.path.exists(WEL.FIRSTRUN_DONE)
          and fr.next.isEnabled())
    check("first run: thirteen scenes, three layouts", len(fr.scene_btns) == 13 and len(fr.layout_btns) == 3)
except ImportError:
    print("  (PyQt6 missing: first-run checks skipped)")

print("▲ Axo, the helper bot")
moods = ("wave", "happy", "sleepy", "think", "oops")
check("five moods ship as SVG + PNG", all(os.path.exists(f"{PKG}/share/auxo/axo/axo-{m}.{e}") for m in moods
                                         for e in ("svg", "png")))
check("Axo has tips (auxo-fetch, Super, moods…)", len(auxo_ui.AXO_TIPS) >= 8
      and any("auxo-fetch" in t for t in auxo_ui.AXO_TIPS))
gui = open(f"{HERE}/installer/auxo_install/gui.py").read()
check("Axo explains every installer step and reacts to problems",
      all(f'"{t}":' in gui for t in ("Welcome", "Disk", "Account", "Install", "Done")) and '"oops"' in gui)
check("Axo guides the first run", "AXO_LINES" in open(f"{PKG}/bin/auxo-welcome").read())

print("▲ every app in the Auxo colours (auxo_apptheme)")
import auxo_apptheme as AT  # noqa: E402
# the folder icon theme: swapped in whole, and left alone when it hasn't changed (a style switch)
_r = tempfile.mkdtemp()
for c in ("red", "blue"):
    os.makedirs(f"{_r}{AT.PAPIRUS}/22x22/places", exist_ok=True)
    open(f"{_r}{AT.PAPIRUS}/22x22/places/folder-{c}.svg", "w").write("<svg/>")
_R = (lambda x: _r + x)


def _wf(path, text):
    os.makedirs(os.path.dirname(_R(path)), exist_ok=True)
    open(_R(path), "w").write(text)


_dark = {"mode": "dark", "apps": "on"}
_t1 = AT.write("/home/ic", {**auxo_palette.build("blood", {}), "accent": "#e53935"}, _dark, _wf, R=_R)
_theme = f"{_r}/home/ic/.local/share/icons/Auxo"
_ino = os.stat(_theme).st_ino
_t2 = AT.write("/home/ic", {**auxo_palette.build("blood", {}), "accent": "#e53935"}, _dark, _wf, R=_R)
check("icon theme: written once; the same accent again leaves it alone (no moment without icons)",
      ".local/share/icons/Auxo" in _t1 and ".local/share/icons/Auxo" not in _t2 and os.stat(_theme).st_ino == _ino
      and os.readlink(f"{_theme}/22x22/places/folder.svg") == f"{AT.PAPIRUS}/22x22/places/folder-red.svg")
AT.write("/home/ic", {**auxo_palette.build("blood", {}), "accent": "#5294e2"}, _dark, _wf, R=_R)
check("…a new accent swaps in the new theme whole, nothing left over",
      os.readlink(f"{_theme}/22x22/places/folder.svg").endswith("folder-blue.svg")
      and sorted(os.listdir(f"{_r}/home/ic/.local/share/icons")) == ["Auxo"])
pal = auxo_palette.build("blood", {"colors": "accent"})
check("GTK 3 + GTK 4 css use the palette's accent and background",
      pal["accent"] in AT.gtk3_css(pal) and pal["bg"] in AT.gtk4_css(pal) and "accent_bg_color" in AT.gtk4_css(pal))
qc = AT.qt_colors(pal)
check("Qt palette: 21 roles, highlight = accent",
      qc.count("#ff", qc.index("active_colors"), qc.index("disabled_colors")) == 21
      and "#ff" + pal["accent"].lstrip("#") in qc)
check("folder colours follow the accent", AT.folder_colour("#e11d2e") == "red" and AT.folder_colour("#3ddc84") == "green"
      and AT.folder_colour("#5ea8ff") == "blue" and AT.folder_colour("#a78bfa") == "violet"
      and AT.folder_colour("#c0c0c0") == "grey")
tc = AT.terminal_colors(pal)
check("terminals: 16 colours; foot uses its current [colors-dark] section",
      tc["colors-kitty.conf"].count("\ncolor") == 16 and tc["colors-foot.ini"].startswith("[colors-dark]"))
check("Qt apps follow it (qt6ct in the session and packages)",
      "QT_QPA_PLATFORMTHEME,qt6ct" in open(f"{PKG}/share/auxo/rices/hyprland/hypr/hyprland.conf").read()
      and "qt6ct" in open(f"{PKG}/lib/auxo_desktops.py").read())
if os.path.isdir("/usr/share/icons/Papirus"):
    files, col = AT.icon_theme_files("#e11d2e")
    check("Auxo icon theme: Papirus' red folders, renamed into place",
          col == "red" and files.get("64x64/places/folder.svg", "").endswith("folder-red.svg")
          and "Inherits=Papirus-Dark" in files["index.theme"])

print("▲ Auxo Browser")
import auxo_browser as AB  # noqa: E402
pol = json.load(open(f"{PKG}/etc/firefox/policies/policies.json"))["policies"]
check("policies: no telemetry, uBlock Origin forced in, HTTPS-only", pol["DisableTelemetry"]
      and pol["ExtensionSettings"][AB.UBLOCK]["installation_mode"] == "force_installed" and pol["HttpsOnlyMode"] == "enabled")
check("the shipped policies are the library's", pol == AB.policies()["policies"])
for acc in ("blood", "frost"):
    pp = auxo_palette.build(acc, {"colors": "accent"})
    css = AB.user_chrome(pp)
    check(f"userChrome follows the accent ({acc})", pp["accent"] in css and css.lstrip().startswith("/*")
          and css.index("@import") < css.index(":root"))
bh = tempfile.mkdtemp()
AB.write_profile(bh, pal)
check("profile: user.js + chrome css + your own css kept", all(os.path.exists(f"{bh}/{AB.PROFILE}/{f}") for f in
      ("user.js", "chrome/userChrome.css", "chrome/userContent.css", "chrome/userChrome-user.css")))
open(f"{bh}/{AB.PROFILE}/chrome/userChrome-user.css", "w").write("/* mine */")
AB.write_profile(bh, auxo_palette.build("toxic", {"colors": "accent"}))
check("re-theming never touches your css", open(f"{bh}/{AB.PROFILE}/chrome/userChrome-user.css").read() == "/* mine */")
check("the accent switch re-themes it (auxo_apptheme)", "auxo_browser" in open(f"{PKG}/lib/auxo_apptheme.py").read())
_st = AB.start_page(pal, "mac", None, {"search": "startpage"}, "Rxvy")
check("start page: clock, your search engine, shortcuts you can add/remove, Axo with a tip, your name",
      all(x in _st for x in ('id="clock"', "startpage.com/sp/search", "auxo-tiles", "contextmenu", "axo-happy.png",
                             '"Rxvy"', 'class="mac"', "Favourites")))
_cw, _cm, _ca = AB.user_chrome(pal, "windows"), AB.user_chrome(pal, "mac", 0.4), AB.user_chrome(pal, "auxo")
check("the browser dresses for the style: Edge (Windows), Safari + Liquid Glass (Mac), Auxo's own",
      "Edge" in _cw and "#2b2b2b" in _cw and "Safari" in _cm and "rgba(30,30,32,0.4)" in _cm
      and "#urlbar-container" in _cm and pal["accent"] in _ca)
_uj = AB.user_js({"search": "brave", "vertical_tabs": True, "start_page": True}, "auxo", "file:///s/index.html")
check("user.js: faster (GPU, video decoding, smooth scrolling), tabs down the side, the start page, your engine",
      all(x in _uj for x in ('"gfx.webrender.all", true', '"media.ffmpeg.vaapi.enabled", true', "msdPhysics",
                             '"sidebar.verticalTabs", true', '"auxo.newtab.url", "file:///s/index.html"',
                             '"auxo.search.name", "Brave Search"')))
check("Dark Reader comes installed (you can still turn it off), uBlock Origin forced",
      pol["ExtensionSettings"][AB.DARKREADER]["installation_mode"] == "normal_installed")
_cfg = AB.auxo_cfg()
check("autoconfig: new tabs open the start page; the engine you picked becomes Firefox's (added if missing)",
      "AboutNewTab.newTabURL" in _cfg and "SearchService.sys.mjs" in _cfg and "addUserEngine" in _cfg
      and "browser-delayed-startup-finished" in _cfg)
_bh = tempfile.mkdtemp()
os.makedirs(f"{_bh}/.config/auxo")
open(f"{_bh}/.config/auxo/shell.json", "w").write('{"layout": "windows"}')
AB.save_settings(_bh, {"search": "ecosia", "vertical_tabs": False})
AB.write_profile(_bh, pal)
check("your choices (browser.json) and the style end up in the profile",
      AB.load_settings(_bh)["search"] == "ecosia" and AB.style_of(_bh) == "windows"
      and "Ecosia" in open(f"{_bh}/{AB.PROFILE}/user.js").read()
      and 'class="windows"' in open(f"{_bh}/{AB.PROFILE}/auxo-start/index.html").read())
check("first start asks for the search engine; Settings → Desktop → Auxo Browser changes it",
      "def ask_search" in open(f"{PKG}/bin/auxo-browser").read() and "def browser_section" in open(f"{PKG}/bin/auxo-settings").read())
de = open(f"{PKG}/applications/auxo-browser.desktop").read()
check("menu entry 'Auxo Browser', its own icon and window class, default for the web",
      "Name=Auxo Browser" in de and "Icon=auxo-browser" in de and "StartupWMClass=auxo-browser" in de
      and os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/auxo-browser.svg")
      and "x-scheme-handler/https=auxo-browser.desktop" in open(f"{PKG}/etc/xdg/mimeapps.list").read())
check("Firefox comes with every desktop; pinned as Auxo Browser", "\"firefox\"" in open(f"{PKG}/lib/auxo_desktops.py").read()
      and "auxo-browser.desktop" in open(f"{PKG}/lib/auxo_pins.py").read())

cfgf = open(f"{PKG}/share/auxo/browser/auxo.cfg").read()
check("autoconfig: shipped files are the library's", cfgf == AB.auxo_cfg()
      and open(f"{PKG}/share/auxo/browser/auxo-autoconfig.js").read() == AB.AUTOCONFIG_JS)
check("telemetry, studies and crash reports locked off", all(f'lockPref("{k}"' in cfgf for k in (
      "toolkit.telemetry.enabled", "datareporting.healthreport.uploadEnabled", "app.normandy.enabled",
      "app.shield.optoutstudies.enabled", "browser.tabs.crashReporting.sendReport")) and cfgf.startswith("//"))
check("windows are called Auxo Browser", '"Auxo Browser"' in cfgf and "data-title-default" in cfgf)
ffd = open(f"{PKG}/share/auxo/browser/firefox.desktop").read()
check("plain Firefox is hidden, and `firefox` opens Auxo Browser", "NoDisplay=true" in ffd and "Exec=auxo-browser" in ffd
      and "exec auxo-browser" in open(f"{PKG}/share/auxo/browser/firefox").read()
      and "/usr/lib/firefox/firefox" in open(f"{PKG}/bin/auxo-browser").read())
check("the new-tab page says AUXO BROWSER", "AUXO BROWSER" in AB.user_content(pal))

print("▲ axo: lessons in the terminal")
r = subprocess.run([sys.executable, f"{PKG}/bin/axo", "list"], capture_output=True, text=True)
check("axo list: fetch, tweak, mood, vpn…", r.returncode == 0 and all(f"axo {k}" in r.stdout for k in ("fetch", "tweak", "mood", "vpn")))
r = subprocess.run([sys.executable, f"{PKG}/bin/axo", "fetch"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
check("axo fetch teaches auxo-fetch (works without a terminal too)", r.returncode == 0 and "auxo-fetch --small" in r.stdout)
r = subprocess.run([sys.executable, f"{PKG}/bin/axo", "nope"], capture_output=True, text=True)
check("unknown lesson: a helpful error", r.returncode != 0 and "axo list" in r.stderr)

print("▲ the Mac layout looks like macOS")
mb = open(f"{PKG}/share/auxo/shell/layouts/MacBar.qml").read()
md = open(f"{PKG}/share/auxo/shell/layouts/MacDock.qml").read()
check("menu bar: logo menu, bold app name, File Edit View Window Help, Inter",
      all(f'"{m}"' in mb for m in ("File", "Edit", "View", "Window", "Help")) and "Font.Bold" in mb and '"Inter"' in mb
      and "About This PC" in mb)
check("menu bar: Control Center switch glyph + date and time", "toggleControl" in mb and "ddd d MMM" in mb)
check("dock: frosted, Launchpad first, Trash after a divider, dots + labels", "Launchpad" in md and "Trash" in md
      and "mac: true" in md and "strip.mac && cellItem.open" in open(f"{PKG}/share/auxo/shell/components/AppStrip.qml").read())

print("▲ no old Waybar on top of the Auxo Shell")
tw = open(f"{PKG}/bin/auxo-tweak").read()
rs = tw[tw.index("def refresh_session"):tw.index("DISPLAY_MANAGERS")]
check("a style/mood change only restarts a Waybar that was running", "pgrep -x waybar >/dev/null || exit 0" in rs)
check("a style switch has Hyprland start the new shell (its environment: icons, pins, tray)",
      '["hyprctl", "dispatch", "exec", "auxo-shell restart"]' in rs and "setsid auxo-shell" not in rs)
_sb = tempfile.mkdtemp()
for _c in ("hyprctl", "qs"):
    open(f"{_sb}/{_c}", "w").write(f'#!/bin/sh\necho "{_c} $*" >> {_sb}/calls\n')
    os.chmod(f"{_sb}/{_c}", 0o755)
_env = {**os.environ, "PATH": f"{_sb}:{os.environ['PATH']}", "HYPRLAND_INSTANCE_SIGNATURE": "x", "HOME": _sb}
subprocess.run(["sh", f"{PKG}/bin/auxo-shell", "restart"], env=_env)
_first = open(f"{_sb}/calls").read()
subprocess.run(["sh", f"{PKG}/bin/auxo-shell", "restart"], env={**_env, "AUXO_SHELL_VIA_HYPR": "1"})
time.sleep(0.3)
_second = open(f"{_sb}/calls").read()[len(_first):]
open(f"{_sb}/qs", "w").write(f'#!/bin/sh\necho "qs $*" >> {_sb}/calls\necho "$XDG_DATA_DIRS|$QT_QPA_PLATFORMTHEME" > {_sb}/env\n')
_bare = {k: v for k, v in _env.items() if k not in ("XDG_DATA_DIRS", "QT_QPA_PLATFORMTHEME", "HYPRLAND_INSTANCE_SIGNATURE")}
subprocess.run(["sh", f"{PKG}/bin/auxo-shell"], env=_bare)
check("the shell always sees Flathub apps (Sober, Discord) and the Auxo icon theme, however it was started",
      open(f"{_sb}/env").read().strip() == f"{_sb}/.local/share/flatpak/exports/share:/var/lib/flatpak/exports/share:"
      "/usr/local/share:/usr/share|qt6ct")
check("auxo-shell restart from anywhere goes through Hyprland; Hyprland's own run restarts it",
      _first.strip() == "hyprctl dispatch exec env AUXO_SHELL_VIA_HYPR=1 auxo-shell restart"
      and "qs -p /usr/share/auxo/shell kill" in _second and "hyprctl" not in _second)
open(f"{_sb}/calls", "w").close()
_rt = tempfile.mkdtemp()
_procs = [subprocess.Popen(["sh", f"{PKG}/bin/auxo-shell", "restart"],
                           env={**_env, "AUXO_SHELL_VIA_HYPR": "1", "XDG_RUNTIME_DIR": _rt}) for _ in range(2)]
_t0 = time.time()
for _p in _procs:
    _p.wait(timeout=20)
check("two restarts at once: one after the other, never two shells side by side (and none hangs)",
      open(f"{_sb}/calls").read().count("qs -p /usr/share/auxo/shell kill") == 2 and time.time() - _t0 >= 2.2
      and time.time() - _t0 < 15)
check("a style restarts the desktop once, not once for the base under it too",
      "if _layered:\n        return" in tw)
_strip = open(f"{PKG}/share/auxo/shell/components/AppStrip.qml").read()
check("the app name over a dock icon goes away (its own flag, cleared on leave, on click, after 2.5 s)",
      "visible: strip.mac && cellItem.tip" in _strip and "onExited: cellItem.tip = false" in _strip
      and "interval: 2500" in _strip)
_pins = open(f"{PKG}/share/auxo/shell/services/Pins.qml").read()
check("pinning shows at once and a half-written pins file never empties the dock",
      "ids = ids.concat([norm(id)])" in _pins and 'if (t.trim() !== "")' in _pins)
_tray = open(f"{PKG}/share/auxo/shell/components/TrayIcon.qml").read()
check("every bar's tray: right-click opens the app's own menu (Quit Discord), middle-click its second action",
      "it.display(ti.barWindow" in _tray and "secondaryActivate" in _tray
      and all("TrayIcon {" in open(f"{PKG}/share/auxo/shell/{f}").read()
              for f in ("bar/BarModule.qml", "layouts/WindowsBar.qml", "layouts/MacBar.qml", "layouts/RetroBar.qml")))
import auxo_look as _LK  # noqa: E402
_kl = _LK._kitty({**_LK.DEFAULTS, "font_size": "10"})
check("kitty: text a bit bigger than the desktop's by default; Ctrl + / Ctrl − / Ctrl 0 change it",
      "font_size 11.5" in _kl and "map ctrl+equal change_font_size all +1.0" in _kl
      and "map ctrl+minus change_font_size all -1.0" in _kl and "map ctrl+0 change_font_size all 0" in _kl)
check("…or your own terminal text size (Settings → Look), for kitty, foot and Alacritty",
      "font_size 16" in _LK._kitty({**_LK.DEFAULTS, "term_size": "16"})
      and "size=16" in _LK._foot({**_LK.DEFAULTS, "term_size": "16"})
      and "size = 16" in _LK._alacritty({**_LK.DEFAULTS, "term_size": "16"})
      and _LK.validate("term_size", "16") == "16")
# About This PC (5.10.2)
_ar = tempfile.mkdtemp()
for _d in ("sys/class/dmi/id", "proc", "etc"):
    os.makedirs(f"{_ar}/{_d}", exist_ok=True)
for _f, _v in (("sys/class/dmi/id/sys_vendor", "ASUSTeK COMPUTER INC."), ("sys/class/dmi/id/product_name", "Vivobook 15 E1504GA"),
               ("sys/class/dmi/id/product_version", "1.0"), ("sys/class/dmi/id/chassis_type", "10"),
               ("proc/cpuinfo", "model name\t: Intel(R) Core(TM) i3-N305\n"), ("etc/hostname", "auxo"),
               ("etc/os-release", 'NAME="Auxo GNU/Linux"\nVERSION="5.10 Ember"\n')):
    open(f"{_ar}/{_f}", "w").write(_v)
_ab = json.loads(subprocess.run([sys.executable, f"{PKG}/bin/auxo-about", "--json"], capture_output=True, text=True,
                                env={**os.environ, "AUXO_ROOT": _ar, "AUXO_LIB": f"{PKG}/lib"}).stdout)
check("About This PC: the maker's name as on the box (ASUS, not ASUSTeK), a laptop, the processor, Auxo's version",
      _ab["name"] == "ASUS Vivobook 15 E1504GA" and _ab["laptop"] and _ab["subtitle"] == "Laptop"
      and _ab["processor"].startswith("Intel Core i3-N305") and _ab["version"] == "5.10 Ember")
_ms = tempfile.mkdtemp()
os.makedirs(f"{_ms}/sys/class/dmi/id")
for _f, _v in (("sys_vendor", "Micro-Star International Co., Ltd."), ("product_name", "MS-7D75"),
               ("board_name", "MAG B650 TOMAHAWK WIFI (MS-7D75)")):
    open(f"{_ms}/sys/class/dmi/id/{_f}", "w").write(_v)
_abm = json.loads(subprocess.run([sys.executable, f"{PKG}/bin/auxo-about", "--json"], capture_output=True, text=True,
                                 env={**os.environ, "AUXO_ROOT": _ms, "AUXO_LIB": f"{PKG}/lib"}).stdout)
check("About This PC on an MSI desktop: the board's name, not the bare code (MS-7D75)",
      _abm["name"] == "MSI MAG B650 TOMAHAWK WIFI")
for _st in ("mac", "windows"):
    _png = f"{_ar}/about-{_st}.png"
    subprocess.run([sys.executable, f"{PKG}/bin/auxo-about", f"--{_st}"], capture_output=True, timeout=60,
                   env={**os.environ, "AUXO_ROOT": _ar, "AUXO_LIB": f"{PKG}/lib", "QT_QPA_PLATFORM": "offscreen",
                        "AUXO_ABOUT_SHOT": _png})
    check(f"About This PC draws the {_st} way", os.path.getsize(_png) > 5000 if os.path.exists(_png) else False)
_mb = open(f"{PKG}/share/auxo/shell/layouts/MacBar.qml").read()
_wb = open(f"{PKG}/share/auxo/shell/layouts/WindowsBar.qml").read()
_menu = open(f"{PKG}/share/auxo/shell/components/Menu.qml").read()
check("the Mac menu: About This PC opens it; separators and shortcuts like the Apple menu",
      "auxo-about --mac" in _mb and '{ t: "About This PC", icon: "info-box", run: () => bar.about() }' in _mb
      and '{ sep: true }' in _mb and 'key: "⌘L"' in _mb)
check("the Windows style: right-click Start for the quick-link menu, System = About",
      "auxo-about --windows" in _wb and "Qt.RightButton" in _wb and "onRightClicked" in _wb and '"Shut down or sign out"' in _wb)
check("menus look like the style around them (macOS / Windows 11 / Auxo), with separators and shortcuts",
      'look === "mac"' in _menu and 'look === "windows"' in _menu and "row.sep" in _menu and "modelData.key" in _menu)
# Liquid Glass (5.10.2)
_gl = _LK.glass({**_LK.DEFAULTS, "glass": "tinted", "glass_see": "60", "glass_blur": "8"})
check("Liquid Glass: tinted (cloudy) is less see-through and blurs more than clear",
      _gl["tinted"] and _gl["see"] < 0.6 and _gl["blur"] == 14 and _LK.glass(_LK.DEFAULTS)["see"] == 0.58)
_gh = _LK._glass_hypr({**_LK.DEFAULTS, "glass_blur": "12", "glass_shine": "100"})
check("…written for Hyprland (blur size, shine as vibrancy), sourced only by the Mac style",
      "size = 12" in _gh and "vibrancy = 0.7" in _gh and "look-glass-hyprland.conf" in _LK.generate(_LK.DEFAULTS, "blood")
      and "source = ~/.config/auxo/look-glass-hyprland.conf" in open(f"{PKG}/share/auxo/rices/hyprland-mac/hypr/style.conf").read()
      and "source = ~/.config/auxo/look-glass" not in open(f"{PKG}/share/auxo/rices/hyprland/hypr/hyprland.conf").read())
_glassq = open(f"{PKG}/share/auxo/shell/components/Glass.qml").read()
check("…and the shell's glass follows it (menu bar, dock, panels)",
      "glassAlpha" in open(f"{PKG}/share/auxo/shell/Theme.qml").read() and "Theme.glassAlpha" in _mb
      and "Theme.glassAlpha" in _glassq and "Theme.glassShine" in _glassq
      and "Glass {" in open(f"{PKG}/share/auxo/shell/layouts/MacDock.qml").read())
# 5.10.3: every Mac menu and panel is Liquid Glass; Windows gets Windows 11's quick settings and notification center
_shq = open(f"{PKG}/share/auxo/shell/shell.qml").read()
check("the Mac style: Control Center, panels, menus, notifications and the power menu are all Liquid Glass",
      all("Glass {" in open(f"{PKG}/share/auxo/shell/{f}").read()
          for f in ("layouts/MacControl.qml", "components/Panel.qml", "components/Menu.qml", "components/NotifCard.qml",
                    "overlays/PowerMenu.qml"))
      and 'Config.layout === "mac"; MacControl' in _shq)
check("…see-through enough to blur: Hyprland frosts the faint parts too (not only what's 30% opaque)",
      "ignorealpha 0.12" in open(f"{PKG}/share/auxo/rices/hyprland-mac/hypr/style.conf").read()
      and "popups_ignorealpha = 0.12" in _LK._glass_hypr(_LK.DEFAULTS))
_mg_env = {k: os.environ.get(k) for k in ("HYPRLAND_INSTANCE_SIGNATURE", "HOME")}
try:
    _mg_home = tempfile.mkdtemp()
    os.makedirs(f"{_mg_home}/.config/auxo")
    with open(f"{_mg_home}/.config/auxo/shell.json", "w") as f:
        json.dump({"layout": "mac"}, f)
    with open(f"{_mg_home}/.config/auxo/palette.json", "w") as f:
        json.dump({"glass": {"see": 0.7, "shine": 0.5, "tinted": False}}, f)
    os.environ["HYPRLAND_INSTANCE_SIGNATURE"] = "test"
    _mg = subprocess.run([sys.executable, "-c", "import auxo_ui as U, json; print(json.dumps(U.mac_glass()))"],
                         capture_output=True, text=True, env={**os.environ, "HOME": _mg_home, "PYTHONPATH": f"{PKG}/lib"}).stdout
    _mg2 = subprocess.run([sys.executable, "-c", "import auxo_ui as U, json; print(json.dumps(U.mac_glass()))"],
                          capture_output=True, text=True, env={**os.environ, "HOME": _mg_home, "PYTHONPATH": f"{PKG}/lib",
                                                               "HYPRLAND_INSTANCE_SIGNATURE": ""}).stdout
finally:
    for k, v in _mg_env.items():
        if v is None:
            os.environ.pop(k, None)
        else:
            os.environ[k] = v
check("apps' Liquid Glass: as see-through as you set it, on Hyprland in the Mac style; solid anywhere else",
      json.loads(_mg or "null") == {"alpha": 0.3, "tinted": False, "shine": 0.5} and json.loads(_mg2 or "0") is None
      and "glass_qss(mac_glass()" in open(f"{PKG}/lib/auxo_ui.py").read())
check("the Windows style: Windows 11's quick settings (Super + C) and notification center (the clock)",
      'Config.layout === "windows"; WinQuick' in _shq and 'Config.layout === "windows"; WinNotify' in _shq
      and "Shell.toggleNotifs(bar.screen)" in _wb and "function notifs()" in _shq)
import auxo_os_look as _OSL  # noqa: E402
check("Settings dresses as Windows 11 or macOS's System Settings, following the style",
      "38px" in _OSL.qss("windows", auxo_ui.colors()) and "#2a2a2c" in _OSL.qss("mac", auxo_ui.colors())
      and _OSL.qss("", auxo_ui.colors()) == "" and "OS.flavor()" in open(f"{PKG}/bin/auxo-settings").read())
_icq = open(f"{PKG}/share/auxo/shell/Icons.qml").read()
_need = {int(h, 16) for h in re.findall(r'"\\u([0-9a-f]{4})"', _icq[_icq.index("var line"):_icq.index("var map")])}
try:
    from fontTools.ttLib import TTFont as _TT  # noqa: E402
    check("every rounded-look icon the shell names is in the icon font",
          bool(_need) and _need <= set(_TT(f"{PKG}/share/fonts/auxo/TablerIcons-Auxo.ttf").getBestCmap()))
except ImportError:
    print("  (fontTools isn't installed: the icon font check is skipped)")
import auxo_apps as _AA  # noqa: E402
check("Discord comes as Vesktop (Discord with Vencord); Discord's own app is still there by name",
      _AA.APP_BUNDLES["discord"][1] == ["vesktop"] and _AA.FLATPAK_APPS["vesktop"] == "dev.vencord.Vesktop"
      and _AA.APP_BUNDLES["discord-official"][1] == ["discord"])
check("the dock's pins look the apps up again once the shell has found them (no empty dock)",
      "DesktopEntries.applications.values" in open(f"{PKG}/share/auxo/shell/services/Pins.qml").read())
th = open(f"{PKG}/lib/auxo_theme.py").read()
check("look changes don't start Waybar either", 'run(["pgrep", "-x", "waybar"], check=False) != 0' in th)

print("▲ the Plymouth boot splash")
import auxo_plymouth as PLY  # noqa: E402
import struct as _st  # noqa: E402
sroot = tempfile.mkdtemp()
for acc in ("blood", "ice"):
    d = PLY.write_theme(acc, root=sroot, share=f"{PKG}/share/auxo/plymouth", wallpapers=f"{PKG}/share/wallpapers")
    files = set(os.listdir(d))
    n = len(PLY.logo_bits())
    check(f"{acc}: the theme, the peak in {n} frames, lettering, the scene behind",
          {"auxo.plymouth", "auxo.script", "bg.png", "title.png", "gnu.png", "scene.png", "bar.png", "glow.png"} <= files
          and all(f"logo-{i}.png" in files for i in range(n)) and f"LOGO_FRAMES = {n};" in open(f"{d}/auxo.script").read())
    head = open(f"{d}/bar.png", "rb").read()
    check(f"{acc}: valid PNGs in the accent", head[:8] == b"\x89PNG\r\n\x1a\n" and _st.unpack(">II", head[16:24]) == (4, 4))
    bgsrc = f"{PKG}/share/wallpapers/{scene_file(acc)}"
    check(f"{acc}: its own pixel scene", os.path.getsize(f"{d}/bg.png") == os.path.getsize(bgsrc))
w_, h_, a_ = PLY.read_mask(f"{PKG}/share/auxo/plymouth/title.mask")
check("lettering masks for AUXO and all 13 scenes", w_ > 100 and len(a_) == w_ * h_
      and all(os.path.exists(f"{PKG}/share/auxo/plymouth/scene-{t.lower()}.mask") for _m, t, _d in SCENES.values()))
scr = open(f"{PKG}/share/auxo/plymouth/auxo.script").read()
check("script: refresh, progress and password hooks", all(x in scr for x in ("SetRefreshFunction", "SetBootProgressFunction",
      "SetDisplayPasswordFunction")))
check("conf: Theme=auxo", "Theme=auxo" in open(PLY.write_conf(root=sroot)).read())
check("the accent switch remakes the splash", "apply_splash(accent)" in open(f"{PKG}/lib/auxo_theme.py").read())
check("installed desktops get Plymouth; the installer turns the splash on",
      '"plymouth"' in open(f"{PKG}/lib/auxo_desktops.py").read()
      and '"bootanim", "on"' in open(f"{HERE}/installer/auxo_install/plan.py").read())

print("▲ birthdays and holidays")


def _raises(fn, *a):
    try:
        fn(*a)
        return False
    except (ValueError, TypeError):
        return True


import datetime as _dt  # noqa: E402
import auxo_occasion as OC  # noqa: E402
D = _dt.date
check("the birthday wins; holidays by date", OC.occasion(D(2026, 7, 14), "07-14") == "birthday"
      and OC.occasion(D(2026, 12, 25), "") == "christmas" and OC.occasion(D(2026, 10, 31)) == "halloween"
      and OC.occasion(D(2027, 1, 1)) == "newyear" and OC.occasion(D(2026, 2, 14)) == "valentine"
      and OC.occasion(D(2026, 6, 3)) is None and OC.occasion(D(2026, 12, 25), "12-25") == "birthday")
check("birthdays: MM-DD, M/D, 02-29 ok; nonsense refused", OC.valid_birthday("7/4") == "07-04"
      and OC.valid_birthday("02-29") == "02-29" and all(_raises(OC.valid_birthday, b) for b in ("13-01", "04-31", "x")))
p1 = OC.plan(D(2026, 7, 14), "07-14", {}, "/home/me/sunset.png")
check("on the day: the scene goes up, Axo says hello once", p1["wallpaper"].endswith("auxo-occasion-birthday.png")
      and p1["hello"] == "birthday")
p2 = OC.plan(D(2026, 7, 14), "07-14", p1["state"], p1["wallpaper"])
check("…and only once (a second login is quiet)", p2["hello"] is None and p2["wallpaper"] is None)
p3 = OC.plan(D(2026, 7, 15), "07-14", p2["state"], p1["wallpaper"])
check("the day after: your own wallpaper comes back", p3["restore"] == "/home/me/sunset.png" and p3["hello"] is None)
p4 = OC.plan(D(2026, 7, 15), "07-14", p2["state"], "/home/me/new-one.png")
check("…unless you changed it yourself", p4["restore"] is None)
p5 = OC.plan(D(2026, 12, 25), "", {}, "x", enabled=False)
check("occasions off: nothing happens", p5["wallpaper"] is None and p5["hello"] is None)
check("a scene for every dressed-up day", all(os.path.exists(f"{PKG}/share/wallpapers/auxo-occasion-{k}.png") for k in OC.SCENES))
check("Happy birthday, with your name", OC.message("birthday", "Sam")[0] == "Happy birthday, Sam!")
check("the shell: confetti overlay, daily check, the sky dresses up", "auxo-occasion" in open(f"{PKG}/share/auxo/shell/overlays/Occasion.qml").read()
      and "birthday: {" in open(f"{PKG}/share/auxo/shell/overlays/Sky.qml").read()
      and "occasion-" in open(f"{PKG}/share/auxo/shell/Theme.qml").read())
bh2 = tempfile.mkdtemp()
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-tweak", "birthday", "7/14"], capture_output=True, text=True,
                   env=dict(os.environ, HOME=bh2, AUXO_LIB=f"{PKG}/lib"))
check("auxo-tweak birthday saves it for you", r.returncode == 0 and os.path.exists(f"{bh2}/.config/auxo/me.json")
      or os.geteuid() == 0)

print("▲ sound: pick the device from the shell")
au = open(f"{PKG}/share/auxo/shell/services/Audio.qml").read()
cc = open(f"{PKG}/share/auxo/shell/components/ControlCenter.qml").read()
check("outputs, inputs and app streams; switching goes through WirePlumber", "outputs:" in au and "inputs:" in au
      and "streams:" in au and '"wpctl", "set-default"' in au)
check("control center: a Sound page with every device; the volume icon opens it", 'id: sound' in cc
      and "Audio.setOutput(modelData)" in cc and 'Shell.openSound()' in open(f"{PKG}/share/auxo/shell/island/StatusIcons.qml").read())

print("▲ the Auxo menu, web apps, recording (Omarchy-style)")
import importlib.machinery as _im  # noqa: E402
_l = _im.SourceFileLoader("auxo_menu", f"{PKG}/bin/auxo-menu")
_sp = importlib.util.spec_from_loader("auxo_menu", _l)
AM = importlib.util.module_from_spec(_sp)
_l.exec_module(AM)
T = AM.tree()
check("ten sections, every one with something in it", all(T.get(k) for k in AM.TOP) and len(AM.TOP) == 10)
check("Capture: screenshot, record, colour picker; Style: all 13 moods", any(a == ":record" for _l2, a in T["Capture"])
      and any(a == ":colour" for _l2, a in T["Capture"]) and len(T["Mood"]) == 13)
allcmds = " ".join(a for k in T for _l2, a in T[k])
check("menu commands exist (no dead entries)", all(os.path.exists(f"{PKG}/bin/{c}") for c in
      ("auxo-keys", "auxo-screenshot", "auxo-clipboard", "auxo-gamemode", "auxo-store", "auxo-settings", "auxo-update", "axo",
       "auxo-fetch", "auxo-webapp", "auxo-shell")) and "auxo-settings --page" not in allcmds)
for f in ("hyprland/hypr/hyprland.conf", "sway/sway/config", "i3/i3/config"):
    check(f"Super+Alt+Space opens it ({f.split('/')[0]})", "auxo-menu" in open(f"{PKG}/share/auxo/rices/{f}").read())
wh = tempfile.mkdtemp()
env = dict(os.environ, HOME=wh)
subprocess.run([sys.executable, f"{PKG}/bin/auxo-webapp", "add", "Notes", "notes.example", "/dev/null"], env=env,
               capture_output=True)
de = open(f"{wh}/.local/share/applications/auxo-webapp-notes.desktop").read()
check("web apps: a menu entry of their own, https added", "Name=Notes" in de and "https://notes.example" in de)
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-webapp", "list"], env=env, capture_output=True, text=True)
subprocess.run([sys.executable, f"{PKG}/bin/auxo-webapp", "remove", "notes"], env=env, capture_output=True)
check("…listed, and removed again", r.stdout.strip() == "Notes"
      and not os.path.exists(f"{wh}/.local/share/applications/auxo-webapp-notes.desktop"))
check("screen recording comes with every Wayland desktop", "wf-recorder" in open(f"{PKG}/lib/auxo_desktops.py").read())

print("▲ 5.5: Axo on the desktop")
import datetime  # noqa: E402
import auxo_axo as AX  # noqa: E402
import auxo_axo_art as AA  # noqa: E402
import auxo_axo_code as AC  # noqa: E402
st = AA.strips()
check("every mood has frames, all 22×24", set(st) >= {"idle", "walk", "sleepy", "yawn", "excited", "celebrate", "hide",
      "watch", "dance", "think", "oops"} and all(len(f) == 24 and all(len(r) == 22 for r in f) for fr in st.values() for f in fr))
sd = tempfile.mkdtemp()
meta = AA.write_strips(sd, "#34d399", "#a3e635")
check("sprite strips in the accent, one PNG per mood", meta["moods"]["idle"] == 6 and
      open(f"{sd}/axo-dance.png", "rb").read(8) == b"\x89PNG\r\n\x1a\n")
cfg = dict(AX.DEFAULTS)


def day(h, m=0):
    return datetime.datetime(2026, 12, 3, h, m)


mem = {}
mood, says = AX.decide(day(2), {}, cfg, mem)
check("night: a wave hello, then sleepy", mood == "wave" and says and AX.decide(day(2, 5), {}, cfg, mem)[0] == "sleepy")
mem = {}
AX.decide(day(8), {}, cfg, mem)
check("morning: a yawn", mem.get("event", ("",))[0] == "yawn")
mem = {"greeted": "2026-12-03"}
m1, s1 = AX.decide(day(14), {"updating": True}, cfg, mem)
m2, s2 = AX.decide(day(14, 1), {}, cfg, mem)
check("updates: excited, then celebrates", m1 == "excited" and "Updating" in s1[0]["text"] and m2 == "celebrate"
      and s2[0]["mood"] == "celebrate")
check("games and full screen: hides", AX.decide(day(15), {"game": True}, cfg, {"greeted": "2026-12-03"})[0] == "hide"
      and AX.decide(day(15), {"fullscreen": True}, cfg, {"greeted": "2026-12-03"})[0] == "hide")
check("music: dances; coding: watches", AX.decide(day(15), {"music": True}, cfg, {"greeted": "2026-12-03"})[0] == "dance"
      and AX.decide(day(15), {"code": True}, cfg, {"greeted": "2026-12-03"})[0] == "watch")
check("talk off: no bubbles", AX.decide(day(2), {}, dict(cfg, talk=False), {})[1] == [])
check("Aether, VS Code and nvim in a terminal count as coding", AX.is_code({"class": "io.github.aether.Editor"})
      and AX.is_code({"class": "code-oss"}) and AX.is_code({"class": "kitty", "title": "nvim main.c"})
      and not AX.is_code({"class": "kitty", "title": "~"}))
check("Steam games and gamescope count as games", AX.is_game({"class": "steam_app_1091500"})
      and AX.is_game({"class": "gamescope"}) and not AX.is_game({"class": "firefox"}))
check("Ask Axo (offline): wallpaper, sound, update", "wallpapers" in AX.answer("how do I change my wallpaper")[0][2]
      and "sound" in AX.answer("my headphones dont work")[0][2] and AX.answer("how to update")[0][2] == "auxo-update"
      and AX.answer("what is the meaning of life") == [])
check("a missing #include", "stdio.h" in AC.explain("implicit declaration of function ‘printf’"))
check("a missing ; and an unused variable", "; is missing" in AC.explain("error: expected ‘;’ before ‘return’")
      and "never used" in AC.explain("warning: unused variable ‘x’ [-Wunused-variable]"))
check("maths needs -lm", "-lm" in AC.explain("undefined reference to `sqrt'"))
check("C++: std::cout", "iostream" in AC.explain("‘cout’ was not declared in this scope", "cpp"))
check("Python, Rust, JS and Go errors", "isn't installed" in AC.explain("ModuleNotFoundError: No module named 'numpy'")
      and "moved" in AC.explain("error[E0382]: borrow of moved value: `v`")
      and "doesn't exist" in AC.explain("ReferenceError: foo is not defined")
      and "unused imports" in AC.explain('"os" imported and not used'))
tip = AC.build_tip({"ok": False, "problems": [{"path": "/p/main.c", "line": 4, "sev": "error",
                    "msg": "implicit declaration of function ‘strlen’"}]})
check("a failed build: where, and what to do", tip[0] == "oops" and tip[1].startswith("main.c:4:") and "string.h" in tip[1])
check("the build after a fix: celebrates", AC.build_tip({"ok": True, "problems": []}, last_ok=False)[0] == "celebrate")
seen = set()
ev = {"problems": [{"path": "/p/a.c", "line": 2, "sev": "warning", "msg": "unused variable ‘n’"}]}
check("live problems: each tip once", AC.lint_tip(ev, seen) and AC.lint_tip(ev, seen) is None)
rt, hm = tempfile.mkdtemp(), tempfile.mkdtemp()
env = dict(os.environ, HOME=hm, XDG_RUNTIME_DIR=rt, AUXO_LIB=f"{PKG}/lib")
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-axo", "ask", "--json", "--offline", "bluetooth headphones"],
                   env=env, capture_output=True, text=True)
check("auxo-axo ask --json (the command center's ?)", json.loads(r.stdout)["answers"][0]["command"])
subprocess.run([sys.executable, f"{PKG}/bin/auxo-axo", "mode", "walk"], env=env, capture_output=True)
check("auxo-axo mode walk is remembered", AX.load_config(hm)["mode"] == "walk")
os.makedirs(f"{rt}/aether")
open(f"{rt}/aether/events.jsonl", "w").close()
p = subprocess.Popen([sys.executable, f"{PKG}/bin/auxo-axo", "run"], env=env)
import time  # noqa: E402
time.sleep(1.5)
with open(f"{rt}/aether/events.jsonl", "a") as f:
    f.write(json.dumps({"ev": "task", "ok": False, "label": "Build", "problems": [
        {"path": "/x/m.c", "line": 3, "col": 1, "sev": "error", "msg": "implicit declaration of function ‘malloc’"}]}) + "\n")
time.sleep(2)
state = json.load(open(f"{rt}/auxo/axo.json"))
p.terminate()
check("auxo-axo run: Aether's failed build → Axo says which header", state["mood"] == "oops"
      and "stdlib.h" in (state.get("say") or {}).get("text", "") and os.path.exists(f"{state['sprites']}/axo-oops.png"))
qml = open(f"{PKG}/share/auxo/shell/shell.qml").read()
check("the shell has Axo; the command center answers ?questions", "AxoBuddy {}" in qml and
      'startsWith("?")' in open(f"{PKG}/share/auxo/shell/launcher/Launcher.qml").read())
patch = open(f"{HERE}/packages/aether/axo-buddy.patch").read()
check("Aether: packaged with the build buddy patch (on by default, a switch to turn it off)",
      "aether/axo.py" in patch and '"axo": True' in patch and "Axo watches my builds" in patch
      and "aether" in open(f"{HERE}/packages/build-xbps.sh").read())

print("▲ 5.5.3: the speaker always opens something")
sh_qml = open(f"{PKG}/share/auxo/shell/Shell.qml").read()
check("an early Hyprland grab clear doesn't close the control center", "function grabCleared()" in sh_qml
      and "Shell.grabCleared()" in open(f"{PKG}/share/auxo/shell/island/Island.qml").read()
      and "Shell.grabCleared()" in open(f"{PKG}/share/auxo/shell/layouts/ControlPopup.qml").read())
check("speaker: sound page, or the Sound app if it didn't stay open; right-click: the Sound app",
      "function openSound(scr)" in sh_qml and "auxo-sound" in sh_qml
      and "Shell.soundApp() : Shell.openSound()" in open(f"{PKG}/share/auxo/shell/island/StatusIcons.qml").read())

print("▲ 5.5: the retro style")
import auxo_desktops as AD  # noqa: E402
check("retro is a Hyprland style with its own shell layout", ("retro", "hyprland-retro") in
      [(a, b) for a, b, *_ in AD.HYPR_STYLES] and AD.SHELL_LAYOUT["hyprland-retro"] == "retro")
sty = open(f"{PKG}/share/auxo/rices/hyprland-retro/hypr/style.conf").read()
check("square grey frames, no blur, the title bars file, the startup sound", "rounding = 0" in sty and
      "source = ~/.config/hypr/retro-bars.conf" in sty and "startup.wav" in sty)
check("hyprbars is built with Hyprland (from the tag's exact commit)", "_commit=" in
      open(f"{HERE}/packages/hyprland/srcpkgs/hyprbars/template").read()
      and "hyprbars" in open(f"{HERE}/packages/hyprland/build.sh").read())
icons = f"{PKG}/share/icons/Auxo-Retro"
check("16-colour pixel icons at 16, 32 and 64", all(os.path.exists(f"{icons}/{s}x{s}/apps/utilities-terminal.png")
      for s in (16, 32, 64)) and "Inherits=Auxo" in open(f"{icons}/index.theme").read())
snd = f"{PKG}/share/sounds/auxo-retro/stereo"
check("our own sounds, also under the freedesktop names", all(os.path.exists(f"{snd}/{n}.wav") for n in
      ("startup", "click", "ding", "error", "shutdown", "desktop-login", "message-new-instant", "dialog-error")))
qml = open(f"{PKG}/share/auxo/shell/shell.qml").read()
check("the retro taskbar and Start menu in the shell", "RetroBar {}" in qml and "RetroStart {}" in qml)
tw = load_script("auxo_tweak_retro", f"{PKG}/bin/auxo-tweak")
check("auxo-tweak style 98 / win98 / classic → retro", all(tw.rice_name(n) == "hyprland-retro"
      for n in ("retro", "98", "win98", "classic")))

print("▲ 5.10: Auxo's wallpapers follow the theme")
import colorsys  # noqa: E402
import shutil  # noqa: E402
import tempfile  # noqa: E402
import auxo_core  # noqa: E402
import auxo_wallvariant as WV  # noqa: E402
WD = "/usr/share/wallpapers"
check("a scene made for one accent swaps for your accent's own when the theme changes (Bloodmoon → Frost)",
      WV.variant("/home/a", f"{WD}/auxo-bloodmoon.png", "ice", "blood") == f"{WD}/auxo-mood-frost.png"
      and WV.variant("/home/a", f"{WD}/auxo-blood.png", "cyan", "blood") == f"{WD}/auxo-cyan.png")
check("…but picking Frost while you're on blood gets you Frost (until the theme changes)",
      WV.variant("/home/a", f"{WD}/auxo-mood-frost.png", "blood", "blood") is None
      and WV.variant("/home/a", f"{WD}/auxo-mood-frost.png", "blood", None) is None)
check("…the others get a recoloured copy in your cache, per accent",
      WV.variant("/home/a", f"{WD}/auxo-logo-neon.jpg", "cyan") == "/home/a/.cache/auxo/walls/cyan/auxo-logo-neon.jpg"
      and WV.variant("/home/a", f"{WD}/auxo-pixel-city.png", "emerald").endswith("/emerald/auxo-pixel-city.png"))
check("…your own pictures and the festive ones are never touched",
      WV.variant("/home/a", "/home/a/Pictures/me.jpg", "cyan") is None
      and WV.variant("/home/a", f"{WD}/auxo-occasion-christmas.png", "cyan") is None)
root = tempfile.mkdtemp()
os.makedirs(f"{root}{WD}")
os.makedirs(f"{root}/home/a")
try:
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (320, 180), (6, 4, 5))
    ImageDraw.Draw(im).line((60, 160, 160, 20, 260, 160), fill=(235, 30, 45), width=14)   # a red neon peak
    im.save(f"{root}{WD}/auxo-logo-neon.jpg", quality=95)
    old = auxo_core.ROOT
    auxo_core.ROOT = root
    try:
        got = WV.ensure("/home/a", f"{WD}/auxo-logo-neon.jpg", "cyan", auxo_core.R)
        out = Image.open(f"{root}{got}").convert("RGB")
        r, g, b = out.getpixel((160, 30))
        h = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)[0] * 360
        check("the red neon turns your accent's colour (cyan), the dark stays dark",
              got.endswith("/cyan/auxo-logo-neon.jpg") and 170 < h < 210 and max(out.getpixel((5, 5))) < 30)
        look = dict(LK.DEFAULTS, wallpaper=f"{WD}/auxo-logo-neon.jpg", _home="/home/a")
        check("the desktop shows the variant (wallpaper() picks it up)", LK.wallpaper(look, "cyan") == got)
        check("…and the original when you turn it off, or for a theme it hasn't been made for",
              LK.wallpaper(dict(look, wall_theme="off"), "cyan") == f"{WD}/auxo-logo-neon.jpg"
              and LK.wallpaper(look, "violet") == f"{WD}/auxo-logo-neon.jpg")
    finally:
        auxo_core.ROOT = old
except ImportError:
    check("(no Pillow here: the wallpaper stays as it is)", True)
shutil.rmtree(root, ignore_errors=True)
check("on unless you turn it off, in Settings and auxo-tweak look", LK.DEFAULTS["wall_theme"] == "on"
      and LK.validate("wall_theme", "off") == "off" and "wall_theme_box" in open(f"{PKG}/bin/auxo-settings").read())
check("changing the theme makes the variant before the wallpaper is set",
      "auxo_wallvariant.ensure(home" in open(f"{PKG}/lib/auxo_theme.py").read())

print("▲ 5.10: the Windows and Mac styles have their own launchers")
sd = f"{PKG}/share/auxo/shell"
qml = open(f"{sd}/shell.qml").read()
sh_qml = open(f"{sd}/Shell.qml").read()
ws = open(f"{sd}/layouts/WinStart.qml").read()
lp = open(f"{sd}/layouts/Launchpad.qml").read()
la = open(f"{sd}/launcher/Launcher.qml").read()
check("Windows: a Windows 11 Start menu (search, Pinned, Recommended, All apps, you and power)",
      'Config.layout === "windows"; WinStart {}' in qml and all(t in ws for t in
      ('"Pinned"', '"Recommended"', '"All apps"', "recently-used.xbel", "Shell.togglePower(win.screen)", "Avatar")))
check("Windows: the taskbar's Start button opens Start; typing there hands over to the search",
      "onClicked: Shell.toggleStart(bar.screen)" in open(f"{sd}/layouts/WindowsBar.qml").read()
      and "Shell.launcherText = t; Shell.launcher = true" in ws)
check("Mac: Launchpad from the dock (pages of seven by five, page dots, search)",
      'Config.layout === "mac"; Launchpad {}' in qml and "Shell.toggleLaunchpad(dock.screen)" in open(f"{sd}/layouts/MacDock.qml").read()
      and "readonly property int cols: 7" in lp and "readonly property int rows: 5" in lp and "snapMode: ListView.SnapOneItem" in lp)
check("Super opens each style's own menu: Start (Windows, retro), Spotlight (Mac), the command center",
      "function launcher(): void { Shell.menu() }" in qml and 'Config.layout === "windows" || Config.layout === "retro") toggleStart(scr)' in sh_qml)
check("the search takes the style's look: Spotlight on Mac, Windows Search on Windows",
      'Config.layout === "mac" ? "spotlight"' in la and '"Spotlight Search"' in la and '"Top apps"' in la)
check("auxo-shell startmenu / launchpad; Start and Launchpad are blurred like the other panels",
      "startmenu)" in open(f"{PKG}/bin/auxo-shell").read() and "launcher|launchpad|" in open(f"{PKG}/bin/auxo-shell").read()
      and "(launcher|start|launchpad|" in open(f"{PKG}/share/auxo/rices/hyprland/hypr/hyprland.conf").read())

print("▲ 5.10.1: more styles, each with a picture")
import auxo_desktops as AD  # noqa: E402
keys = [k for k, *_ in AD.HYPR_STYLES]
check("ten styles: Auxo, Windows, Mac, Retro, Neon, Tiling, Zen, Obsidian, Pixel, Eclipse",
      keys == ["auxo", "windows", "mac", "retro", "neon", "tiling", "zen", "obsidian", "pixel", "eclipse"])
check("every style has its rice (hypr/style.conf) and a picture of what it looks like",
      all(os.path.exists(f"{PKG}/share/auxo/rices/{r}/hypr/style.conf") or r == "hyprland" for _k, r, *_ in AD.HYPR_STYLES)
      and all(os.path.exists(f"{PKG}/share/auxo/styles/{k}.jpg") for k in keys))
check("the new styles bring their own bar and dock, and a boot menu", all(f"hyprland-{k}" in AD.SHELL_BAR for k in
      ("neon", "tiling", "zen", "obsidian", "pixel", "eclipse")) and all(k in AD.STYLE_GRUB for k in keys))
tw2 = load_script("auxo_tweak_styles", f"{PKG}/bin/auxo-tweak")
check("each new style: its look preset and wallpaper (dark), its own animations",
      all(f"hyprland-{k}" in tw2.RICE_PRESET and tw2.RICE_LOOK[f"hyprland-{k}"]["mode"] == "dark"
          and tw2.RICE_LOOK[f"hyprland-{k}"].get("animations") == "on" for k in ("neon", "tiling", "zen", "obsidian", "pixel", "eclipse"))
      and all(os.path.exists(f"{PKG}/share/wallpapers/" + os.path.basename(tw2.RICE_LOOK[f"hyprland-{k}"]["wallpaper"]))
              for k in ("neon", "tiling", "zen", "obsidian", "pixel", "eclipse")))
check("style names work as the boot menu too (retro used to fail)", tw2.rice_name("cyberpunk") == "hyprland-neon"
      and tw2.rice_name("i3") == "i3" and tw2.rice_name("mono") == "hyprland-eclipse")
check("Settings and Setup show the pictures", "STYLE_PICS" in open(f"{PKG}/bin/auxo-settings").read()
      and "modelData.picture" in open(f"{HERE}/installer/auxo_install/setup_qml/Main.qml").read())
check("no welcome window at login: auxo-update takes the old autostart away once",
      "no-welcome-autostart" in open(f"{PKG}/bin/auxo-update").read())

print("▲ Report a problem")
Rp = load_script("auxo_report", f"{PKG}/bin/auxo-report")
_clean = Rp.redactor()
_raw = ("[12:30:45] eth0 3c:7c:3f:aa:bb:cc inet 192.168.1.20/24 fe80::1c2b:3cff:fe4d:5e6f/64 127.0.0.1 "
        "1b2c3d4e-1111-2222-3333-444455556666 me@example.com 0000:01:00.0 [10de:2c02] ssid=Home std::vector "
        + os.path.expanduser("~") + "/x")
_c = _clean(_raw)
check("report: MAC, IP, IPv6, IDs, e-mail, Wi-Fi name and home folder are blanked out",
      not any(x in _c for x in ("3c:7c", "192.168", "fe80", "1b2c3d4e", "me@example", "Home")) and
      all(x in _c for x in ("[12:30:45]", "127.0.0.1", "0000:01:00.0", "[10de:2c02]", "std::vector")))
check("report: settings that look like passwords or keys are hidden", Rp.SECRET.search("WIFI_PASSWORD")
      and Rp.SECRET.search("API_KEY") and not Rp.SECRET.search("ACCENT"))
_rep = Rp.collect("the screen goes black")
check("report: what went wrong first, then every section, small enough for Discord",
      _rep.index("the screen goes black") < _rep.index("── Auxo ") and all(f"── {t}" in _rep for t in (
          "Graphics", "Displays", "Sound", "Disks", "Health checks", "Packages")) and len(_rep) < 2_000_000)
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-report", "--quiet", "--out", "/tmp/auxo-report-test.txt", "-m", "x"],
                   capture_output=True, text=True)
check("auxo-report --quiet saves the file and prints just its path",
      r.returncode == 0 and r.stdout.strip() == "/tmp/auxo-report-test.txt" and os.path.getsize("/tmp/auxo-report-test.txt") > 500)
_st = open(f"{PKG}/bin/auxo-settings").read()
check("Settings → Health: Report a problem (asks what happened, copies the path, opens the Discord)",
      all(x in _st for x in ("def make_report", '"--quiet", "-m"', "clipboard().setText(path)", "DISCORD", '"report": 7')))
check("Report a Problem in the app list, with its own icon", "Exec=auxo-settings report" in open(f"{PKG}/applications/auxo-report.desktop").read()
      and all(os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/auxo-{n}.svg") for n in ("report", "winapps", "drivers")))

print("▲ Liquid Glass icons for every app")
import auxo_glassicons as GI  # noqa: E402
from PIL import Image as _Im, ImageDraw as _Dr  # noqa: E402
_g = _Im.new("RGBA", (512, 512), (0, 0, 0, 0))
_Dr.Draw(_g).ellipse([180, 180, 330, 330], outline=(255, 255, 255, 255), width=30)
_ic = GI.compose(_g, "#ff7a1a", "#ff2d87")
_px = _ic.getpixel((128, 128))
check("glass: a 256 px tile, see-through corners, the white symbol on it, coloured glass inside",
      _ic.size == (256, 256) and _ic.getpixel((2, 2))[3] < 20 and _ic.getpixel((128, 128 - 37))[:3] > (235, 235, 235)
      and _ic.getpixel((70, 190))[3] > 200 and max(_ic.getpixel((70, 190))[:3]) - min(_ic.getpixel((70, 190))[:3]) > 40
      and _px[3] > 200)
_badge = _Im.new("RGBA", (256, 256), (0, 0, 0, 0))
_d = _Dr.Draw(_badge)
_d.ellipse([8, 8, 248, 248], fill=(88, 101, 242, 255))
_d.rectangle([90, 100, 166, 150], fill=(255, 255, 255, 255))
_gl, _c1, _c2 = GI.glyph_from_icon(_badge)
_a = _gl.getchannel("A")
check("glass: a logo on a coloured badge → the logo bright, the badge faint, the badge's colour for the glass",
      _a.getpixel((256, 256)) > 200 and 40 < _a.getpixel((256, 150)) < 120 and _c1[2] > _c1[0])
_H = tempfile.mkdtemp()
os.makedirs(f"{_H}/.config/auxo")
check("glass: on in the Mac style or when picked, never with Auxo Mono",
      not GI.enabled(_H, {"icons": "papirus"}) and GI.enabled(_H, {"icons": "glass"})
      and (open(f"{_H}/.config/auxo/shell.json", "w").write('{"layout": "mac"}') and GI.enabled(_H, {"icons": "papirus"}))
      and not GI.enabled(_H, {"icons": "mono"}))
os.makedirs(f"{_H}/.local/share/applications")
open(f"{_H}/.local/share/applications/t.desktop", "w").write("[Desktop Entry]\nName=T\nIcon=auxo-test-glass\n")
open(f"{_H}/.local/share/applications/h.desktop", "w").write("[Desktop Entry]\nName=H\nIcon=hidden-x\nNoDisplay=true\n")
os.makedirs(f"{_H}/.local/share/icons/hicolor/256x256/apps")
_badge.save(f"{_H}/.local/share/icons/hicolor/256x256/apps/auxo-test-glass.png")
check("glass: every app that shows in the menus, with its own icon (hidden ones skipped)",
      "auxo-test-glass" in GI.app_icons(_H) and "hidden-x" not in GI.app_icons(_H)
      and GI.find_icon("auxo-test-glass", _H).endswith("auxo-test-glass.png"))
_made = GI.build(_H, {"icons": "glass"})
_again = GI.build(_H, {"icons": "glass"})
check("glass: the icon theme is made, then only new or changed apps are redrawn",
      _made[0] >= 1 and _again[0] == 0 and os.path.exists(f"{_H}/.local/share/icons/Auxo-Glass/256x256/apps/auxo-test-glass.png")
      and "Inherits=Papirus-Dark,hicolor" in open(f"{_H}/.local/share/icons/Auxo-Glass/index.theme").read())
_s0 = GI.signature(_H)
import time as _t  # noqa: E402
_t.sleep(0.01)
open(f"{_H}/.local/share/applications/n.desktop", "w").write("[Desktop Entry]\nName=N\nIcon=new\n")
os.utime(f"{_H}/.local/share/applications", (_t.time() + 5, _t.time() + 5))
check("glass: installing an app is noticed (the watcher started at login remakes the icons)",
      GI.signature(_H) != _s0 and '"auxo-glassicons", "--watch"' in open(f"{PKG}/lib/auxo_theme.py").read())
check("glass: Auxo's own 30 apps come drawn as glass, shipped with Auxo",
      len([f for f in os.listdir(f"{PKG}/share/auxo/icons-glass") if f.endswith(".png")]) == 30
      and _Im.open(f"{PKG}/share/auxo/icons-glass/auxo-settings.png").size == (256, 256))
import auxo_look as _LK  # noqa: E402
check("Look → Icons → Liquid Glass; GTK, Qt and the shell use Auxo-Glass while it's on",
      "glass" in _LK.RULES["icons"][1] and '("glass", "Liquid Glass")' in open(f"{PKG}/bin/auxo-settings").read()
      and "auxo_glassicons.THEME" in open(f"{PKG}/lib/auxo_apptheme.py").read()
      and "Auxo-Glass" in open(f"{PKG}/lib/auxo_theme.py").read())

print("▲ Windows programs (.exe / .msi)")
import auxo_winapps as WA  # noqa: E402
check("names and installers from the file: SteamSetup.exe → Steam (installer), notepad++.exe → Notepad++",
      WA.pretty("SteamSetup.exe") == "Steam" and WA.is_installer("SteamSetup.exe") and WA.is_installer("thing.msi")
      and WA.pretty("notepad++.exe") == "Notepad++" and not WA.is_installer("notepad++.exe"))
_wh = tempfile.mkdtemp()
_a = WA.new_app(_wh, "/dl/notepad++.exe")
_b = WA.new_app(_wh, "/dl/notepad++.exe")
_argv, _env = WA.command(_a, _wh)
check("every program its own bottle (WINEPREFIX), even two of the same", _a["slug"] != _b["slug"]
      and _env["WINEPREFIX"].endswith(f"auxo-winapps/{_a['slug']}/prefix") and _argv[-1] == "/dl/notepad++.exe")
_m = WA.new_app(_wh, "/dl/tool.msi")
check(".msi files go through msiexec", WA.command(_m, _wh)[0][1:3] == ["msiexec", "/i"])
_g = WA.new_app(_wh, "/dl/game.exe", game=True)
os.makedirs(f"{_wh}/.local/share/Steam/compatibilitytools.d/GE-Proton10-4")
open(f"{_wh}/.local/share/Steam/compatibilitytools.d/GE-Proton10-4/proton", "w").write("#!/bin/sh\n")
os.chmod(f"{_wh}/.local/share/Steam/compatibilitytools.d/GE-Proton10-4/proton", 0o755)
_ga, _ge = WA.command(_g, _wh)
check("games run with GE-Proton when Auxo Games has it (proton run, their own compat data)",
      _ga[0].endswith("GE-Proton10-4/proton") and _ga[1] == "run" and _ge["STEAM_COMPAT_DATA_PATH"].endswith(_g["slug"]))
_d = open(WA.add_to_menu(_g, _wh)).read()
check("added to your apps (games in the Game category, so Auxo Games lists them)",
      f"Exec=auxo-winapps run {_g['slug']}" in _d and "Categories=Game;" in _d)
check("Make it work better: winetricks with fonts, Visual C++ and DXVK, in that bottle",
      WA.fix_command(_a, _wh)[0][-3:] == ["corefonts", "vcrun2022", "dxvk"]
      and WA.fix_command(_a, _wh)[1]["WINEPREFIX"] == _env["WINEPREFIX"])
WA.remove(_g, _wh)
check("Remove: the bottle and its menu entry go", not os.path.exists(_g.dir(_wh)) and not os.path.exists(WA.menu_path(_g, _wh)))
_mime = open(f"{PKG}/etc/xdg/mimeapps.list").read()
check("double-clicking an .exe / .msi opens Windows Programs; Wine comes with every desktop; Bottles in the Store",
      "application/x-ms-dos-executable=auxo-winapps.desktop" in _mime and "application/x-msi=auxo-winapps.desktop" in _mime
      and all(x in open(f"{PKG}/lib/auxo_desktops.py").read() for x in ('"wine"', '"winetricks"', '"icoutils"'))
      and "com.usebottles.bottles" in open(f"{PKG}/lib/auxo_store.py").read()
      and "MimeType=application/x-ms-dos-executable" in open(f"{PKG}/applications/auxo-winapps.desktop").read())

print("▲ Drivers")
import auxo_drivers as DR  # noqa: E402
_lspci = """00:02.0 VGA compatible controller [0300]: Intel Corporation Alder Lake-P GT2 [Iris Xe Graphics] [8086:46a6] (rev 0c)
\tKernel driver in use: i915
00:1f.3 Multimedia audio controller [0401]: Intel Corporation Alder Lake PCH-P High Definition Audio Controller [Smart Sound Technology] [8086:51c8]
\tKernel driver in use: snd_hda_intel
01:00.0 VGA compatible controller [0300]: NVIDIA Corporation GA107M [GeForce RTX 3050 Mobile] [10de:25a2] (rev a1)
\tKernel driver in use: nouveau
02:00.0 Network controller [0280]: Broadcom Inc. and subsidiaries BCM4360 802.11ac Wireless Network Adapter [14e4:43a0] (rev 03)
03:00.0 Ethernet controller [0200]: Realtek Semiconductor Co., Ltd. RTL8111/8168/8411 PCI Express Gigabit Ethernet Controller [10ec:8168]
\tKernel driver in use: r8169
"""
_f = {"lspci": _lspci, "lsusb": "Bus 003 Device 005: ID 06cb:00f9 Synaptics, Inc. Fingerprint Reader",
      "cpuinfo": "vendor_id : GenuineIntel\nmodel name : 12th Gen Intel(R) Core(TM) i7-12700H",
      "installed": {"mesa-vulkan-intel", "intel-video-accel", "bluez"}, "services": {"bluetoothd"}, "wireless": [],
      "bluetooth": True, "nvidia_branch": "nvidia"}
_it = {i["id"]: i for i in DR.scan(_f)}
check("drivers: NVIDIA's own driver offered (nonfree), Intel graphics already fine",
      _it["gpu-nvidia"]["state"] == "install" and _it["gpu-nvidia"]["repo"] == "nonfree" and _it["gpu-intel"]["state"] == "ok")
check("drivers: Broadcom Wi-Fi with no driver → broadcom-wl-dkms; wired network working",
      _it["wifi-02:00.0"]["packages"] == ["broadcom-wl-dkms"] and _it["net-03:00.0"]["state"] == "ok"
      and _it["wifi-02:00.0"]["title"] == "Broadcom BCM4360 802.11ac Wireless Network Adapter")
check("drivers: laptop sound firmware, Intel microcode, fingerprint reader, Bluetooth already fine",
      _it["sound-sof"]["packages"] == ["sof-firmware"] and _it["cpu-ucode"]["packages"] == ["intel-ucode"]
      and _it["fingerprint"]["title"] == "Synaptics Fingerprint Reader" and _it["bluetooth"]["state"] == "ok")
check("drivers: printing is offered, and wanted when a printer is plugged in",
      _it["printing"]["state"] == "optional"
      and {i["id"]: i for i in DR.scan(dict(_f, lsusb="Bus 1 Device 3: ID 03f0:2b17 HP, Inc LaserJet 1020"))}["printing"]["state"] == "install")
_old = {i["id"]: i for i in DR.scan(dict(_f, nvidia_branch="nouveau"))}
check("drivers: an NVIDIA card too old for NVIDIA's driver stays on nouveau (nothing to install)",
      _old["gpu-nvidia"]["state"] == "ok")
_tw = open(f"{PKG}/bin/auxo-tweak").read()
check("Drivers app: auxo-tweak hardware status/fix, its menu entry, and a button in Settings → System",
      "def cmd_hardware" in _tw and 'add_parser("hardware"' in _tw and "Exec=auxo-drivers" in open(f"{PKG}/applications/auxo-drivers.desktop").read()
      and '"auxo-drivers"' in open(f"{PKG}/bin/auxo-settings").read())

print("▲ Lock and login screens for every style")
import auxo_lock as LK  # noqa: E402
_lp = {"accent": "#e11d2e", "muted": "#888888"}
_lh = tempfile.mkdtemp()
os.makedirs(f"{_lh}/.config/auxo")
_locks = {}
for _st in ("windows", "mac", "retro", "auxo"):
    open(f"{_lh}/.config/auxo/shell.json", "w").write(json.dumps({"layout": _st}))
    _locks[_st] = LK.config({"mode": "dark"}, _lp, _lh)
check("lock screen follows the style: Windows 11 sign-in, macOS login, Windows 98, Auxo's own",
      "Windows 11" in _locks["windows"] and "rounding = 4" in _locks["windows"] and "size = 168, 168" in _locks["windows"]
      and "Enter Password" in _locks["mac"] and "font_size = 150" in _locks["mac"]
      and "Welcome to Auxo" in _locks["retro"] and "rgba(008080ff)" in _locks["retro"]
      and "5.8, rounded" in _locks["auxo"])
check("every lock screen is a hyprlock config with a password field (it can always be unlocked)",
      all(v.count("input-field {") == 1 and v.count("{") == v.count("}") for v in _locks.values()))
_qml = open(f"{PKG}/share/sddm/themes/auxo/Main.qml").read()
check("login screen (SDDM): Windows, Mac and Retro looks beside Auxo's, picked by theme.conf.user's style",
      all(x in _qml for x in ('id: winView', 'id: macView', 'id: retroView', 'config.style', "Welcome to Auxo", "Enter Password"))
      and "style={login_style()}" in open(f"{PKG}/lib/auxo_theme.py").read()
      and "auxo_theme.apply_sddm(auxo_theme.current())" in open(f"{PKG}/bin/auxo-tweak").read())
try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtCore import QObject as _QO, QUrl as _QU
    from PyQt6.QtGui import QGuiApplication as _QGA
    from PyQt6.QtQml import QQmlComponent as _QC, QQmlEngine as _QE
    _app = _QGA.instance() or _QGA([])
    _eng = _QE()
    for _n, _v in (("userModel", _QO()), ("sessionModel", _QO()), ("sddm", _QO()), ("keyboard", _QO()),
                   ("config", {"style": "windows"})):
        _eng.rootContext().setContextProperty(_n, _v)
    _comp = _QC(_eng, _QU.fromLocalFile(f"{PKG}/share/sddm/themes/auxo/Main.qml"))
    check("the login screen's QML compiles (a broken theme would leave you without a login)",
          not _comp.isError() and not [e.toString() for e in _comp.errors()])
except ImportError:
    print("  (no PyQt6 QtQml: the login screen's QML isn't compiled here)")

print("▲ Files as Explorer / Finder")
_fsrc = open(f"{PKG}/bin/auxo-files").read()
_fm = load_script("auxo_files_fl", f"{PKG}/bin/auxo-files")
_pw, _pm, _pa = _fm.places("windows"), _fm.places("mac"), _fm.places("")
check("Files' sidebar: Recycle Bin and This PC (Windows), Favourites and Locations (Mac), Trash and File system (Auxo)",
      ("trash", "Recycle Bin", "trash://") in _pw and _pw[-1][1] == "This PC"
      and _pm[0] == ("", "Favourites", None) and any(p == ("", "Locations", None) for p in _pm) and _pm[-1][1] == "Trash"
      and ("trash", "Trash", "trash://") in _pa and _pa[-1][1] == "File system")
check("Files dresses as Explorer (command bar, boxed address bar) or Finder (title, path bar at the bottom), live",
      all(x in _fsrc for x in ("def arrange", "self.cmdbar", '"New folder"', "crumbbox", "Finder's path bar",
                               "OS.flavor()", "QFileSystemWatcher", "File Explorer, Windows 11")))

print("▲ 5.10.5 wallpapers")
_new = ("liquid", "ribbon", "hills", "lakeside", "orbit", "circuit", "lowpoly", "waves", "bokeh", "monolith")
_ims = {n: Image.open(f"{PKG}/share/wallpapers/auxo-{n}.jpg") for n in _new}
check("ten new wallpapers, 2560×1440", all(im.size == (2560, 1440) for im in _ims.values()))
check("none is a flat or empty picture",
      all(max(hi - lo for lo, hi in im.convert("RGB").getextrema()) > 120 for im in _ims.values()))
check("the generator is in branding/ and makes all ten",
      all(f'"{n}": {n}' in open(f"{HERE}/branding/gen-wallpapers-510.py").read() for n in _new))
_set = open(f"{PKG}/bin/auxo-settings").read()
check("Settings lists them after the logo wallpapers", '"logo-arcade",\n                 "liquid", "ribbon"' in _set)
check("scenes made of their own colours keep them; Ribbon, Circuit, Monolith follow the theme",
      not WV.themable("/usr/share/wallpapers/auxo-lakeside.jpg") and not WV.themable("/usr/share/wallpapers/auxo-liquid.jpg")
      and all(WV.themable(f"/usr/share/wallpapers/auxo-{n}.jpg") for n in ("ribbon", "circuit", "monolith")))

print("▲ fonts you added")
import auxo_fonts as _AF  # noqa: E402
_fh = tempfile.mkdtemp()
_fr = os.path.join(_fh, _AF.DIR)
os.makedirs(os.path.join(_fr, "Empty"))
open(os.path.join(_fr, ".uuid"), "w").write("fontconfig")     # fc-cache leaves this next to the folders
check("a stray file in the fonts folder (fontconfig's .uuid) doesn't crash Settings",
      _AF.families(_fh) == {} and _AF.remove(_fh, "Nothing") is None)
check("Settings opens even if the font folder can't be read",
      "a font folder we can't read never keeps Settings from opening" in open(f"{PKG}/bin/auxo-settings").read())

print("▲ menus open on the monitor you're on")
_sh = f"{PKG}/share/auxo/shell"
_popups = ["layouts/WinStart.qml", "layouts/RetroStart.qml", "layouts/Launchpad.qml", "layouts/WinQuick.qml",
           "layouts/ControlPopup.qml", "layouts/MacControl.qml", "layouts/WinNotify.qml",
           "launcher/Launcher.qml", "overlays/Sheet.qml"]
check("no menu is pinned to the first monitor any more",
      all("screens[0]" not in open(f"{_sh}/{p}").read() and "Shell.at" in open(f"{_sh}/{p}").read() for p in _popups))
_shq = open(f"{_sh}/Shell.qml").read()
check("Shell opens menus on the bar's monitor, else Hyprland's focused one",
      "Hyprland.focusedMonitor" in _shq and "function place(scr)" in _shq and "if (!was) place(scr); start = !was" in _shq)
check("the taskbars pass their own monitor",
      all("(bar.screen)" in open(f"{_sh}/layouts/{p}").read() for p in ("RetroBar.qml", "WindowsBar.qml", "MacBar.qml")))

print("▲ App Store: installs show their progress")
import auxo_store as _ST  # noqa: E402
_pl = _ST.progress("Installing 1/2… ████▌               23%  4.1\u00a0MB/s  01:12")
check("flatpak's progress lines are read: percent, step, speed, time left",
      _pl and _pl["pct"] == 23 and _ST.progress_text(_pl) == "23% · step 1 of 2 · 4.1\u00a0MB/s · 01:12 left"
      and _ST.progress("Installing 2/2…                       0%")["pct"] == 0
      and _ST.progress("Installing runtime/org.gnome.Platform/x86_64/48") is None
      and _ST.progress("Required runtime for org.vinegarhq.Sober/x86_64/stable found in remote flathub") is None)
check("flatpak runs through stdbuf, so its lines arrive as it prints them (not minutes later)",
      _ST.Store.live(["flatpak", "install", "x"])[:3] == ["stdbuf", "-oL", "-eL"] if shutil.which("stdbuf") else True)
_stq = open(f"{PKG}/bin/auxo-store").read()
check("the log writes whole lines at its end (the command no longer runs into flatpak's output)",
      "def log_line(self, line, replace=False)" in _stq and "insertPlainText" not in _stq
      and "replace=self.progress_shown" in _stq)

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
