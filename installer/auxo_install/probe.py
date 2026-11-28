"""`auxo-installer --probe`: everything the C text installer (auxo-tui) shows, one record per line,
fields separated by tabs. Lines are `kind<TAB>field<TAB>field…`; no field contains a tab.

  sys    efi|online|bits|local_desktops  value
  gpu    vendor(nvidia|amd|intel|other)  description
  kbd    xkb  name  console-keymap
  loc    locale  name
  tz     zone
  disk   path  size  model  transport  usable(1|0)  reason
  part   disk  path  size  fstype  label
  desk   key  name  info  needs-internet(1|0)
  style  key  name  description
  acc    key  hex  scene  description
  kern   key  description
  shell  key  description
  extra  key  description  default(1|0)  needs-internet(1|0)
  app    package  description
"""
import os
import re
import subprocess
import sys

from .config import (KEYBOARDS, LOCALES, CONSOLE_KEYMAP, EXTRAS, DEFAULT_EXTRAS, ONLINE_EXTRAS, STYLES, APPS)
from . import disks as disklib

sys.path.insert(0, os.environ.get("AUXO_LIB", "/usr/lib/auxo"))
try:
    from auxo_desktops import DESKTOPS, KERNELS, SHELLS
    from auxo_accents import ACCENTS, SCENES
except ImportError:  # running from the source tree
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.join(here, "..", "..", "packages", "auxo-tools", "files", "lib"))
    from auxo_desktops import DESKTOPS, KERNELS, SHELLS
    from auxo_accents import ACCENTS, SCENES

DESKTOP_INFO = {
    "hyprland": "Animated tiling with the Auxo Shell: island, Windows or Mac layout",
    "sway": "Keyboard-driven tiling, riced by Auxo",
    "gnome": "Clean and simple, with its own login screen",
    "xfce": "Light and traditional, great on older PCs",
    "cinnamon": "A familiar Windows-like layout",
    "i3": "The classic tiling window manager (X11)",
    "chrono": "rxvy's own Wayland desktop, built from source",
    "none": "No desktop: a text console (add one later: auxo-tweak desktop)",
}
SHELL_INFO = {"zsh": "Auxo prompt, autosuggestions, syntax highlighting", "fish": "Friendly, with great defaults",
              "bash": "The classic"}
ORDER = ["hyprland", "sway", "gnome", "xfce", "cinnamon", "i3", "chrono", "none"]
VENDORS = {"10de": "nvidia", "1002": "amd", "8086": "intel"}


def clean(v):
    return str(v).replace("\t", " ").replace("\n", " ").strip()


def gpus(lspci_out=None):
    """[(vendor, description)] from `lspci -nn`: VGA / 3D / Display controllers."""
    if lspci_out is None:
        try:
            lspci_out = subprocess.run(["lspci", "-nn"], capture_output=True, text=True).stdout
        except OSError:
            lspci_out = ""
    out = []
    for line in lspci_out.splitlines():
        if not any(k in line for k in ("VGA compatible", "3D controller", "Display controller")):
            continue
        m = re.search(r"\[([0-9a-fA-F]{4}):[0-9a-fA-F]{4}\]", line)
        vid = m.group(1).lower() if m else ""
        desc = line.split(": ", 1)[-1]
        desc = re.sub(r"\s*\(rev [^)]*\)\s*$", "", desc)
        desc = re.sub(r"\s*\[[0-9a-fA-F]{4}:[0-9a-fA-F]{4}\]\s*$", "", desc)
        out.append((VENDORS.get(vid, "other"), desc))
    return out


def timezones(root="/usr/share/zoneinfo"):
    from .tui import list_timezones
    return list_timezones(root)


def records(env, disks, gpu_list, zones):
    yield "sys", "efi", int(env.efi)
    yield "sys", "bits", env.efi_bits
    yield "sys", "online", int(env.online)
    yield "sys", "local_desktops", ",".join(env.local_desktops)
    for v, d in gpu_list:
        yield "gpu", v, d
    for k, name in KEYBOARDS:
        yield "kbd", k, name, CONSOLE_KEYMAP.get(k, k)
    for k, name in LOCALES:
        yield "loc", k, name
    for z in ["UTC"] + [z for z in zones if z != "UTC"]:
        yield "tz", z
    for d in disks:
        yield ("disk", d["path"], disklib.human(d["size"]), d["model"], d["tran"] or ("usb" if d["removable"] else ""),
               int(d["usable"]), d["reason"])
        for p in d["parts"]:
            yield "part", d["path"], p["path"], disklib.human(p["size"]), p["fstype"] or "-", p["label"] or ""
    for k in ORDER:
        if k in DESKTOPS:
            yield "desk", k, DESKTOPS[k]["name"], DESKTOP_INFO.get(k, ""), int(k not in env.local_desktops)
    for k, (name, desc, _rice) in STYLES.items():
        yield "style", k, name, desc
    for k, (hex1, _hex2) in ACCENTS.items():
        _mood, title, desc = SCENES.get(k, ("", k.title(), ""))
        yield "acc", k, hex1, title, desc
    for k, desc in KERNELS.items():
        yield "kern", k, desc
    for k in SHELLS:
        yield "shell", k, SHELL_INFO.get(k, "")
    for k, desc in EXTRAS.items():
        yield "extra", k, desc, int(k in DEFAULT_EXTRAS), int(k in ONLINE_EXTRAS)
    for k, desc in APPS:
        yield "app", k, desc


def dump(env, disks, gpu_list=None, zones=None, out=sys.stdout):
    for r in records(env, disks, gpus() if gpu_list is None else gpu_list, timezones() if zones is None else zones):
        out.write("\t".join(clean(x) for x in r) + "\n")
