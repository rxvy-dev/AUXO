"""Drivers: what's in this PC, and which of it still needs a driver or firmware (Auxo's Drivers app).

Like Windows Update's drivers page: Auxo looks at the graphics card(s), Wi-Fi, network, Bluetooth, sound,
the CPU, fingerprint readers and printers, and lists each with its state:

  ok        working (nothing to do)
  install   it needs something: one click installs it
  optional  it'd work better with it, or you might want it (printing)

Everything comes from Void's repositories (some from "nonfree": NVIDIA, Broadcom Wi-Fi, Intel microcode).

  scan(facts)     → [item]  (facts: what gather() reads; tests pass their own)
  gather()        → facts from this PC (lspci, lsusb, /proc/cpuinfo, xbps, runit, /sys)
  item: {id, kind, title, device, state, why, packages, services, repo}
"""
import glob
import os
import re
import subprocess

NVIDIA_PKGS = ("nvidia", "nvidia580", "nvidia470")
PRINTING = ["cups", "cups-filters", "gutenprint", "hplip", "system-config-printer", "avahi", "nss-mdns"]
SOF_HINT = re.compile(r"smart sound|audio dsp|cavs|\bsst\b|tiger lake.*audio|alder lake.*audio|raptor lake.*audio|"
                      r"meteor lake.*audio|lunar lake.*audio|arrow lake.*audio|jasper lake.*audio|"
                      r"cannon ?lake.*audio|comet lake.*audio|ice lake.*audio", re.I)
USB_WIFI = re.compile(r"802\.11|wireless|wlan|wi-?fi|\bwifi\b", re.I)
USB_BT = re.compile(r"bluetooth", re.I)
USB_FP = re.compile(r"fingerprint|goodix|elan.*fp|synaptics.*(fp|finger)|validity sensors", re.I)
USB_PRINTER = re.compile(r"printer|laserjet|deskjet|officejet|envy|pixma|epson.*(et|xp|wf)-|brother.*(hl|dcp|mfc)", re.I)


def parse_lspci(text):
    """`lspci -nnk` → [{slot, cls, name, vendor, device, driver}]."""
    devs, cur = [], None
    for line in (text or "").splitlines():
        if line and not line[0].isspace():
            m = re.match(r"(\S+)\s+(.+?)\s+\[([0-9a-f]{4})\]:\s+(.+?)\s+\[([0-9a-f]{4}):([0-9a-f]{4})\]", line)
            if m:
                cur = {"slot": m.group(1), "kind": m.group(2), "cls": m.group(3), "name": m.group(4),
                       "vendor": m.group(5), "device": m.group(6), "driver": None}
                devs.append(cur)
            else:
                cur = None
        elif cur is not None:
            m = re.match(r"\s+Kernel driver in use:\s*(\S+)", line)
            if m:
                cur["driver"] = m.group(1)
    return devs


BOILER = re.compile(r",?\s*\b(Inc\.( and subsidiaries)?|Corporation|Corp\.|Co\., Ltd\.|Ltd\.|Semiconductor|"
                    r"Technology|Technologies|Electronics|International|Limited)(?=[\s,]|$)", re.I)


def tidy(name):
    """A device name without the company boilerplate: 'Synaptics, Inc. Fingerprint Reader' → 'Synaptics Fingerprint Reader'."""
    name = re.sub(r"^Bus \d+ Device \d+: ID [0-9a-f:]+\s*", "", name or "")
    return re.sub(r"\s{2,}", " ", BOILER.sub("", name)).strip(" ,")


def short(name):
    """'Intel Corporation Alder Lake-P GT2 [Iris Xe Graphics]' → 'Intel Iris Xe Graphics'."""
    br = re.findall(r"\[([^\]]+)\]", name)
    vendor = name.split()[0] if name else ""
    vendor = {"Advanced": "AMD", "NVIDIA": "NVIDIA", "Intel": "Intel", "Realtek": "Realtek", "Broadcom": "Broadcom",
              "Qualcomm": "Qualcomm", "MEDIATEK": "MediaTek", "MediaTek": "MediaTek"}.get(vendor, vendor)
    tail = br[-1] if br else tidy(name)[len(name.split()[0]):].strip() if name else ""
    tail = tail.replace("/", " / ")
    return f"{vendor} {tail}".strip() if vendor and not tail.startswith(vendor) else tail


def item(id_, kind, title, device, state, why, packages=(), services=(), repo=None):
    return {"id": id_, "kind": kind, "title": title, "device": device, "state": state, "why": why,
            "packages": list(packages), "services": list(services), "repo": repo}


def scan(f):
    """f: {lspci, lsusb, cpuinfo, installed: set, services: set (enabled), wireless: [ifaces],
           bluetooth: bool, nvidia_branch: str|None}"""
    have, svs = f.get("installed", set()), f.get("services", set())
    pci = parse_lspci(f.get("lspci", ""))
    usb = f.get("lsusb", "") or ""
    out = []

    # graphics
    for d in [d for d in pci if d["cls"] in ("0300", "0302", "0380")]:
        name = short(d["name"])
        if d["vendor"] == "10de":
            branch = f.get("nvidia_branch")
            on = [p for p in NVIDIA_PKGS if p in have]
            if branch == "nouveau":
                out.append(item("gpu-nvidia", "Graphics", name, d["name"], "ok",
                                "Too old for NVIDIA's driver: the open-source nouveau driver runs it."))
            elif on:
                out.append(item("gpu-nvidia", "Graphics", name, d["name"], "ok", f"NVIDIA's driver ({on[0]}), with Wayland."))
            else:
                out.append(item("gpu-nvidia", "Graphics", name, d["name"], "install",
                                "NVIDIA's own driver: much faster, and games need it (with Wayland, and for every "
                                "kernel). Restart afterwards.", [branch or "nvidia"], repo="nonfree"))
        elif d["vendor"] == "1002":
            need = [p for p in ("mesa-vulkan-radeon", "mesa-vaapi") if p not in have]
            out.append(item("gpu-amd", "Graphics", name, d["name"], "install" if need else "ok",
                            "Vulkan (games) and the graphics card decoding video." if need else "Mesa's driver, with Vulkan.",
                            need))
        elif d["vendor"] == "8086":
            need = [p for p in ("mesa-vulkan-intel", "intel-video-accel") if p not in have]
            out.append(item("gpu-intel", "Graphics", name, d["name"], "install" if need else "ok",
                            "Vulkan (games) and the graphics chip decoding video." if need else "Mesa's driver, with Vulkan.",
                            need))

    # Wi-Fi and wired network (PCI)
    for d in [d for d in pci if d["cls"] in ("0280", "0200")]:
        wifi = d["cls"] == "0280"
        kind, name = ("Wi-Fi" if wifi else "Network"), short(d["name"])
        iid = f"{'wifi' if wifi else 'net'}-{d['slot']}"
        if d["driver"]:
            out.append(item(iid, kind, name, d["name"], "ok", f"Working ({d['driver']})."))
        elif d["vendor"] == "14e4" and wifi:
            out.append(item(iid, kind, name, d["name"], "install", "Broadcom Wi-Fi needs Broadcom's own driver.",
                            ["broadcom-wl-dkms"], repo="nonfree"))
        else:
            out.append(item(iid, kind, name, d["name"], "install", "No driver loaded: it needs its firmware.",
                            ["linux-firmware-network"]))
    # Wi-Fi on USB
    for line in usb.splitlines():
        if USB_WIFI.search(line) and not USB_BT.search(line):
            name = tidy(line)
            ok = bool(f.get("wireless"))
            out.append(item("wifi-usb", "Wi-Fi", name, line, "ok" if ok else "install",
                            "Working." if ok else "No Wi-Fi showing up from it: it needs its firmware.",
                            [] if ok else ["linux-firmware-network"]))
            break

    # Bluetooth
    if f.get("bluetooth") or USB_BT.search(usb):
        need = [p for p in ("bluez",) if p not in have]
        off = "bluetoothd" not in svs
        out.append(item("bluetooth", "Bluetooth", "Bluetooth", "", "install" if need or off else "ok",
                        "Bluetooth needs BlueZ and its service." if need or off else "Working (BlueZ).",
                        need, ["bluetoothd"] if off else []))

    # sound: newer laptops' Intel audio needs Sound Open Firmware
    sof = next((d for d in pci if d["cls"] in ("0401", "0403", "0380") and d["vendor"] == "8086"
                and SOF_HINT.search(d["name"])), None)
    if sof:
        ok = "sof-firmware" in have
        out.append(item("sound-sof", "Sound", short(sof["name"]), sof["name"], "ok" if ok else "install",
                        "Working." if ok else "This laptop's speakers and microphone need Sound Open Firmware.",
                        [] if ok else ["sof-firmware"]))

    # the CPU's microcode (fixes and security updates for the processor itself)
    cpu = f.get("cpuinfo", "") or ""
    model = (re.search(r"model name\s*:\s*(.+)", cpu) or [None, ""])[1].strip()
    if "GenuineIntel" in cpu:
        ok = "intel-ucode" in have
        out.append(item("cpu-ucode", "Processor", model or "Intel processor", "", "ok" if ok else "install",
                        "Intel's microcode: fixes and security updates for the processor." if not ok else "Up to date microcode.",
                        [] if ok else ["intel-ucode"], repo=None if ok else "nonfree"))
    elif "AuthenticAMD" in cpu:
        ok = "linux-firmware-amd" in have
        out.append(item("cpu-ucode", "Processor", model or "AMD processor", "", "ok" if ok else "install",
                        "AMD's microcode: fixes and security updates for the processor." if not ok else "Up to date microcode.",
                        [] if ok else ["linux-firmware-amd"]))

    # fingerprint reader
    fp = next((ln for ln in usb.splitlines() if USB_FP.search(ln)), None)
    if fp:
        need = [p for p in ("fprintd", "libfprint") if p not in have]
        out.append(item("fingerprint", "Fingerprint", tidy(fp), fp,
                        "install" if need else "ok", "Log in and unlock with your finger." if need else "Working (fprintd).",
                        need))

    # printing: wanted when a printer is plugged in, offered otherwise
    printer = next((ln for ln in usb.splitlines() if USB_PRINTER.search(ln)), None)
    need = [p for p in PRINTING if p not in have]
    off = [s for s in ("cupsd", "avahi-daemon") if s not in svs]
    out.append(item("printing", "Printers", "Printing" if not printer else tidy(printer),
                    printer or "", "ok" if not need and not off else ("install" if printer else "optional"),
                    "Printing is set up (and printers on your network show up)." if not need and not off else
                    "Print to USB and network printers (CUPS, with HP's and Gutenprint's drivers).", need, off))
    return out


def gather():
    """The facts scan() needs, from this PC."""
    def run(cmd):
        try:
            return subprocess.run(cmd, capture_output=True, text=True, timeout=15).stdout
        except (OSError, subprocess.TimeoutExpired):
            return ""
    installed = set()
    for line in run(["xbps-query", "-l"]).splitlines():
        parts = line.split()
        if len(parts) > 1:
            installed.add(parts[1].rsplit("-", 1)[0])
    services = {os.path.basename(p) for p in glob.glob("/var/service/*")}
    wireless = [os.path.basename(os.path.dirname(p)) for p in glob.glob("/sys/class/net/*/wireless")]
    try:
        cpuinfo = open("/proc/cpuinfo").read()
    except OSError:
        cpuinfo = ""
    return {"lspci": run(["lspci", "-nnk"]), "lsusb": run(["lsusb"]), "cpuinfo": cpuinfo, "installed": installed,
            "services": services, "wireless": wireless, "bluetooth": bool(glob.glob("/sys/class/bluetooth/*"))}
