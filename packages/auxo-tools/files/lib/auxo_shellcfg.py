"""The Auxo Shell's own settings: ~/.config/auxo/shell.json (the shell reloads it by itself).

  layout   "bar" (5.8 default: a floating bar + a dock) | "auxo" (the island) | "windows" | "mac" | "retro"
  bar      {"position": "top"|"bottom", "floating": bool, "height": 30..56,
            "left": [module…], "center": [module…], "right": [module…]}
  dock     {"enabled": bool, "size": 32..72, "autohide": bool, "magnify": bool}
  primary  the main monitor's name ("" = the first one); "barOn": "all" | "primary"
  clock    "24h" | "12h"; "seconds": bool; "sky": bool
"""
import json
import os

from auxo_core import R, write_file

LAYOUTS = ("bar", "auxo", "windows", "mac", "retro")
MODULES = {
    "launcher": "Auxo button",
    "search": "Search box",
    "workspaces": "Workspaces",
    "window": "Window title",
    "clock": "Clock and date",
    "date": "Long date",
    "media": "Now playing",
    "tray": "Tray icons",
    "status": "Wi-Fi, sound, battery",
    "notifications": "Notifications",
    "sysinfo": "CPU and memory",
    "battery": "Battery",
    "axo": "Ask Axo",
    "power": "Power menu",
    "spacer": "Space",
}
DEFAULT_BAR = {"position": "top", "floating": True, "height": 40,
               "left": ["launcher", "workspaces", "window"], "center": ["clock"],
               "right": ["media", "tray", "status", "notifications", "power"]}
DEFAULT_DOCK = {"enabled": True, "size": 48, "autohide": False, "magnify": True}


def path(home):
    return f"{home}/.config/auxo/shell.json"


def load(home):
    try:
        data = json.load(open(R(path(home))))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(home, cfg, owner=None):
    write_file(path(home), json.dumps(cfg, indent=2) + "\n", owner=owner)


def merged(home, **changes):
    """The config with `changes` laid over it (nested dicts merge one level deep)."""
    cfg = load(home)
    for k, v in changes.items():
        if isinstance(v, dict) and isinstance(cfg.get(k), dict):
            cfg[k] = {**cfg[k], **v}
        else:
            cfg[k] = v
    return cfg


def bar(cfg):
    return {**DEFAULT_BAR, **(cfg.get("bar") or {})}


def dock(cfg):
    return {**DEFAULT_DOCK, **(cfg.get("dock") or {})}


class ShellConfigError(ValueError):
    pass


def parse_bar(items):
    """['position=bottom', 'right=clock,power', 'floating=off'] → a dict for 'bar'."""
    out = {}
    for it in items:
        if "=" not in it:
            raise ShellConfigError(f"expected KEY=VALUE, got '{it}'")
        k, v = (x.strip() for x in it.split("=", 1))
        if k == "position":
            if v not in ("top", "bottom"):
                raise ShellConfigError("position is top or bottom")
            out[k] = v
        elif k == "floating":
            out[k] = v.lower() in ("on", "yes", "true", "1")
        elif k == "height":
            if not v.isdigit() or not 30 <= int(v) <= 56:
                raise ShellConfigError("height is 30 to 56")
            out[k] = int(v)
        elif k in ("left", "center", "centre", "right"):
            mods = [m.strip() for m in v.split(",") if m.strip()] if v not in ("", "none") else []
            bad = [m for m in mods if m not in MODULES]
            if bad:
                raise ShellConfigError(f"unknown bar piece {', '.join(bad)}. pieces: {', '.join(MODULES)}")
            out["center" if k == "centre" else k] = mods
        else:
            raise ShellConfigError(f"unknown bar setting '{k}' (position, floating, height, left, center, right)")
    return out


def parse_dock(items):
    out = {}
    for it in items:
        if it in ("on", "off"):
            out["enabled"] = it == "on"
            continue
        if "=" not in it:
            raise ShellConfigError(f"expected on, off or KEY=VALUE, got '{it}'")
        k, v = (x.strip() for x in it.split("=", 1))
        if k == "size":
            if not v.isdigit() or not 32 <= int(v) <= 72:
                raise ShellConfigError("size is 32 to 72")
            out[k] = int(v)
        elif k in ("autohide", "magnify", "enabled"):
            out[k] = v.lower() in ("on", "yes", "true", "1")
        else:
            raise ShellConfigError(f"unknown dock setting '{k}' (size, autohide, magnify)")
    return out


# ── idle: lock and screen-off (5.8: never, unless you choose) ─────────────────────────────────
IDLE = ".config/auxo/idle.conf"
IDLE_DEFAULTS = {"LOCK": 0, "SCREEN": 0, "SLEEP_LOCK": "off"}       # minutes; 0 = never


def idle_load(home):
    cfg = dict(IDLE_DEFAULTS)
    try:
        for line in open(R(f"{home}/{IDLE}")):
            if "=" in line and not line.startswith("#"):
                k, v = (x.strip().strip('"') for x in line.split("=", 1))
                if k in ("LOCK", "SCREEN"):
                    cfg[k] = int(v) if v.isdigit() else 0
                elif k == "SLEEP_LOCK":
                    cfg[k] = "on" if v == "on" else "off"
    except OSError:
        pass
    return cfg


def hypridle_conf(cfg):
    lines = ["# written by auxo-tweak idle (Settings → Bar & dock → When you're away). Don't edit:",
             "# change it there, or: auxo-tweak idle --lock MIN|never --screen MIN|never", "general {",
             "    lock_cmd = pidof hyprlock || hyprlock"]
    if cfg["SLEEP_LOCK"] == "on":
        lines.append("    before_sleep_cmd = loginctl lock-session")
    lines += ["    after_sleep_cmd = hyprctl dispatch dpms on", "}"]
    if cfg["LOCK"]:
        lines += ["", "listener {", f"    timeout = {cfg['LOCK'] * 60}", "    on-timeout = loginctl lock-session", "}"]
    if cfg["SCREEN"]:
        lines += ["", "listener {", f"    timeout = {cfg['SCREEN'] * 60}", "    on-timeout = hyprctl dispatch dpms off",
                  "    on-resume = hyprctl dispatch dpms on", "}"]
    return "\n".join(lines) + "\n"


def swayidle_args(cfg):
    a = ["swayidle", "-w"]
    if cfg["LOCK"]:
        a += ["timeout", str(cfg["LOCK"] * 60), "swaylock -f -c 0b0b10"]
    if cfg["SCREEN"]:
        a += ["timeout", str(cfg["SCREEN"] * 60), 'swaymsg "output * power off"', "resume", 'swaymsg "output * power on"']
    if cfg["SLEEP_LOCK"] == "on":
        a += ["before-sleep", "swaylock -f -c 0b0b10"]
    return a


def idle_write(home, cfg, owner=None):
    """Save the choice and write what each desktop reads (Hyprland: hypridle.conf; Sway and i3 ask auxo-idle)."""
    write_file(f"{home}/{IDLE}", "# Auxo: lock and turn the screen off when you're away (minutes, 0 = never)\n"
               + "".join(f'{k}="{cfg[k]}"\n' for k in IDLE_DEFAULTS), owner=owner)
    if os.path.isdir(R(f"{home}/.config/hypr")):
        write_file(f"{home}/.config/hypr/hypridle.conf", hypridle_conf(cfg), owner=owner)
    sway = R(f"{home}/.config/sway/config")
    if os.path.exists(sway):                       # older sway configs started swayidle themselves
        text = open(sway).read()
        new = "\n".join("exec auxo-idle" if ln.startswith("exec swayidle") else ln for ln in text.split("\n"))
        if new != text:
            write_file(f"{home}/.config/sway/config", new, owner=owner)
