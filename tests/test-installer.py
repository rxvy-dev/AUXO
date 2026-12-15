#!/usr/bin/env python3
"""Tests for the Auxo installer.

  python3 tests/test-installer.py            logic tests + a full TUI walkthrough in a virtual terminal
  python3 tests/test-installer.py --shots D  also save PNG screenshots of each screen into D

The TUI test runs the real `auxo-installer --dry-run` in a pseudo-terminal, types
through every page like a user would, and checks what's on screen (via pyte).
"""
import json
import os
import pty
import select
import struct
import sys
import tempfile
import time
import fcntl
import termios

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "installer"))
os.environ.setdefault("AUXO_LIB", os.path.join(HERE, "packages/auxo-tools/files/lib"))

from auxo_install.config import InstallConfig, validate, validate_user  # noqa: E402
from auxo_install.disks import parse_lsblk, part_path, human  # noqa: E402
from auxo_install.plan import build_plan, describe, Env, Cmd, rsync_percent  # noqa: E402
from auxo_install.runner import Context, execute, InstallError  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    print(("  \033[32m✓\033[0m " if cond else "  \033[31m✗\033[0m ") + name)
    passed += bool(cond)
    failed += not cond


def dry_run(cfg, env, prepare=None):
    T = tempfile.mkdtemp(prefix="auxo-t-")
    env.target = T
    os.makedirs(f"{T}/etc/default", exist_ok=True)
    open(f"{T}/etc/default/libc-locales", "w").write("#en_US.UTF-8 UTF-8\n#de_DE.UTF-8 UTF-8\n")
    open(f"{T}/etc/rc.conf", "w").write('#KEYMAP="es"\n#HARDWARECLOCK="UTC"\nTIMEZONE="x"\n')
    open(f"{T}/etc/group", "w").write("root:x:0:\nwheel:x:4:\naudio:x:12:\nvideo:x:13:\ninput:x:24:\n")
    open(f"{T}/etc/hosts", "w").write("127.0.0.1 localhost\n")
    os.makedirs(f"{T}/etc/auxo", exist_ok=True)
    open(f"{T}/etc/auxo/live", "w").write('LIVE_USER="anon"\n')
    if prepare:
        prepare(T)
    steps, notes = build_plan(cfg, env)
    log = os.path.join(T, "install.log")
    ctx = Context(T, dry_run=True, log_path=log)
    notes += execute(steps, ctx)
    lines = [l[9:] for l in open(log).read().splitlines()]
    return T, steps, notes, lines


def has(lines, text):
    return any(text in l for l in lines)


# ── config + disks ────────────────────────────────────────────────────
print("▲ config validation")
ok = InstallConfig(disk="/dev/sda", username="alex", password="x", hostname="auxo")
check("valid config passes", validate(ok) == [])
check("bad username rejected", validate_user(InstallConfig(username="Alex!", password="x")) != [])
check("reserved username rejected", any("reserved" in e for e in validate_user(InstallConfig(username="root", password="x"))))
check("mismatched passwords", any("match" in e for e in validate_user(InstallConfig(username="a", password="x"), "y")))
check("bad hostname rejected", validate_user(InstallConfig(username="a", password="x", hostname="-bad-")) != [])
check("manual mode needs EFI on UEFI", any("EFI" in e for e in validate(InstallConfig(mode="manual", root_part="/dev/sda2", username="a", password="x"), efi=True)))
check("manual mode on BIOS doesn't", validate(InstallConfig(mode="manual", root_part="/dev/sda2", username="a", password="x"), efi=False) == [])
check("passwords redacted in to_dict", InstallConfig(password="secret").to_dict()["password"] != "secret")
check("console keymap for UK", InstallConfig(keyboard="gb").console_keymap == "uk")

print("▲ disks")
fixture = json.load(open(os.path.join(HERE, "tests/fixtures/lsblk.json")))
ds = parse_lsblk(fixture, live_device="/dev/sdb1")
paths = [d["path"] for d in ds]
check("zram skipped", "/dev/zram0" not in paths)
check("live USB listed but unusable", next(d for d in ds if d["path"] == "/dev/sdb")["reason"] == "this is the Auxo USB")
check("NVMe usable with 3 partitions", next(d for d in ds if d["path"] == "/dev/nvme0n1")["usable"]
      and len(next(d for d in ds if d["path"] == "/dev/nvme0n1")["parts"]) == 3)
check("partition names", part_path("/dev/sda", 2) == "/dev/sda2" and part_path("/dev/nvme0n1", 1) == "/dev/nvme0n1p1"
      and part_path("/dev/mmcblk0", 1) == "/dev/mmcblk0p1")
check("human sizes", human(1000204886016) == "1.0 TB")
check("rsync progress parse", rsync_percent("  1,234,567,890  45%   88.12MB/s    0:00:13 (xfr#12, to-chk=0/9)") == 45)

# ── plans ─────────────────────────────────────────────────────────────
print("▲ plan: UEFI, NVMe, btrfs, Hyprland Auxo style (offline, the default)")
cfg = InstallConfig(disk="/dev/nvme0n1", username="alex", password="pw", fullname="Alex", hostname="peak",
                    keyboard="de", locale="de_DE.UTF-8", timezone="Europe/Berlin", accent="rose")
T, steps, notes, L = dry_run(cfg, Env(efi=True, online=False))
check("GPT: 1 GiB EFI + root", has(L, "sgdisk -n1:0:+1G -t1:ef00 -c1:EFI -n2:0:0 -t2:8300 -c2:Auxo /dev/nvme0n1"))
check("btrfs on p2, FAT32 on p1", has(L, "mkfs.btrfs -f -L Auxo /dev/nvme0n1p2") and has(L, "mkfs.vfat -F32 -n EFI /dev/nvme0n1p1"))
check("five subvolumes", sum(1 for l in L if "btrfs subvolume create" in l) == 5)
check("/boot kept uncompressed", has(L, f"chattr +m {T}/boot"))
check("live system copied with rsync", has(L, "rsync -aAXH --info=progress2") and has(L, "--exclude=/proc/*"))
fstab = open(f"{T}/etc/fstab").read()
check("fstab by UUID, subvolumes + EFI", "UUID=UUID-OF-nvme0n1p2 /home btrfs noatime,compress=zstd:1,subvol=@home" in fstab
      and "UUID=UUID-OF-nvme0n1p1 /boot/efi vfat" in fstab)
check("chroot: /run not bound (live services stay out)", has(L, "mount --rbind /dev") and not has(L, "mount --rbind /run"))
check("live user removed", has(L, "userdel -r anon"))
check("fresh machine-id for every install", has(L, f"rm -f {T}/etc/machine-id {T}/var/lib/dbus/machine-id")
      and has(L, "dbus-uuidgen --ensure=/etc/machine-id"))
check("hostname", open(f"{T}/etc/hostname").read() == "peak\n")
check("hosts has the computer name", "peak.localdomain peak" in open(f"{T}/etc/hosts").read())
check("locale uncommented + locale.conf", "de_DE.UTF-8 UTF-8" in open(f"{T}/etc/default/libc-locales").read().replace("#de", "X")
      and "LANG=de_DE.UTF-8" in open(f"{T}/etc/locale.conf").read())
check("timezone link", has(L, f"ln -sf /usr/share/zoneinfo/Europe/Berlin {T}/etc/localtime"))
rc = open(f"{T}/etc/rc.conf").read()
check("rc.conf keymap set once", rc.count("KEYMAP=") == 1 and 'KEYMAP="de"' in rc and 'TIMEZONE="x"' in rc)
check("keyboard for X11 and Wayland", '"XkbLayout" "de"' in open(f"{T}/etc/X11/xorg.conf.d/00-keyboard.conf").read()
      and "XKB_DEFAULT_LAYOUT=de" in open(f"{T}/etc/environment").read()
      and "LayoutList=de" in open(f"{T}/etc/xdg/kxkbrc").read())
check("user gets only groups that exist", has(L, "useradd -m -G wheel,audio,video,input -s /bin/bash -c Alex alex"))
check("password set via stdin, never logged", has(L, "chpasswd -c SHA512 <<< [hidden]") and not has(L, "alex:pw"))
check("root locked by default (hard step)", has(L, "passwd -l root")
      and not next(a for st in steps for a in st.actions if getattr(a, "argv", [])[-3:] == ["passwd", "-l", "root"]).soft)
check("sudo for wheel", "%wheel ALL=(ALL:ALL) ALL" in open(f"{T}/etc/sudoers.d/10-auxo-wheel").read())
check("auxo-tweak sets accent/shell, no boot splash", has(L, "auxo-tweak accent rose --no-grub --no-initramfs --user alex")
      and not has(L, "auxo-tweak splash") and has(L, "auxo-tweak shell zsh --user alex"))
check("auxo-tweak runs in installer mode", has(L, "env AUXO_IN_INSTALLER=1 auxo-tweak"))
check("Hyprland from the live system, Auxo style (the island, no extra rice)",
      has(L, "auxo-tweak desktop hyprland --replace --user alex") and not has(L, "auxo-tweak rice"))
check("boot menu matches the style", has(L, "auxo-tweak grub-theme auxo"))
check("live desktop files cleared from /etc/skel", has(L, f"rm -rf {T}/etc/skel/.config"))
check("extras: drivers + zram", has(L, "auxo-tweak drivers --prune") and has(L, "auxo-tweak zram on"))
check("dracut, then GRUB for UEFI (+ fallback copy)", has(L, "dracut --regenerate-all --force")
      and has(L, "grub-install --target=x86_64-efi --efi-directory=/boot/efi --bootloader-id=Auxo --recheck")
      and has(L, "--removable"))
check("grub.cfg generated", has(L, "grub-mkconfig -o /boot/grub/grub.cfg"))
check("first snapshot after boot setup", L.index(next(l for l in L if "snapshots on" in l)) > L.index(next(l for l in L if "grub-install" in l)))
check("no welcome window at the first login", not os.path.exists(f"{T}/home/alex/.config/autostart/auxo-welcome.desktop"))
check("unmounted at the end", L[-1].endswith(f"umount -R {T}"))

T2, _, _, L2 = dry_run(InstallConfig(disk="/dev/sda", username="z", password="p", filesystem="xfs"), Env(efi=True),
                       prepare=lambda T: open(f"{T}/etc/default/live.conf", "w").write("USERNAME=liveguy\n"))
check("live user name read from live.conf", has(L2, "userdel -r liveguy"))
check("xfs root: no fsck pass", "/ xfs defaults,noatime 0 0" in open(f"{T2}/etc/fstab").read())

print("▲ plan: offline fallbacks")
cfg2 = InstallConfig(disk="/dev/sda", username="sam", password="pw", desktop="gnome", kernel="linux-lts",
                     filesystem="ext4", extras=["snapshots", "gaming", "zram"])
T, steps, notes, L = dry_run(cfg2, Env(efi=False, online=False))
check("gnome → Hyprland offline, with a note", has(L, "auxo-tweak desktop hyprland --replace")
      and any("gnome needs internet" in n for n in notes))
check("LTS → stable kernel offline", not has(L, "auxo-tweak kernel") and any("linux-lts needs internet" in n for n in notes))
check("snapshots skipped on ext4", not has(L, "snapshots on") and any("need btrfs" in n for n in notes))
check("gaming skipped offline", not has(L, "gaming on"))
cfg2b = InstallConfig(disk="/dev/sda", username="sam", password="pw")          # default extras, offline
_, _, notes_b, L_b = dry_run(cfg2b, Env(efi=True, online=False))
check("Steam + Discord skipped offline, with how to add them", not has(L_b, "gaming on") and not has(L_b, "apps discord")
      and any("sudo auxo-tweak apps discord" in n for n in notes_b))
check("Hyprland stands in with the default Auxo style", has(L, "auxo-tweak desktop hyprland --replace") and not has(L, "auxo-tweak rice"))
_, _, notes_s, L_s = dry_run(InstallConfig(disk="/dev/sda", username="sam", password="pw", desktop="sway"),
                             Env(efi=True, online=False))
check("Sway installs offline (it's on the ISO)", has(L_s, "auxo-tweak desktop sway --replace") and not notes_s[:1] == ["sway"])
for style, rice in (("mac", "hyprland-mac"), ("windows", "hyprland-win")):
    c = InstallConfig(disk="/dev/sda", username="sam", password="pw", desktop="hyprland", style=style)
    _, _, _, Ls = dry_run(c, Env(efi=True, online=True))
    check(f"Hyprland {style} style: auxo-tweak rice {rice} after the desktop", has(Ls, f"auxo-tweak rice {rice} --user sam")
          and [l for l in Ls if "auxo-tweak desktop hyprland" in l or "auxo-tweak rice" in l][-1].endswith(f"rice {rice} --user sam"))
c = InstallConfig(disk="/dev/sda", username="sam", password="pw", desktop="hyprland", style="auxo")
check("Auxo style: no extra rice", not has(dry_run(c, Env(efi=True, online=True))[3], "auxo-tweak rice"))
check("unknown style refused", any("style" in e for e in validate(InstallConfig(disk="/dev/sda", username="sam",
                                                                                password="pw", style="beos"))))
check("BIOS: 1 MiB bios_grub partition", has(L, "-n1:0:+1M -t1:ef02 -c1:BIOS"))
check("BIOS: no EFI formatting or mounting", not has(L, "mkfs.vfat") and not has(L, "/boot/efi"))
check("BIOS: GRUB into the disk", has(L, "grub-install --target=i386-pc --recheck /dev/sda"))
check("ext4 root in fstab", f"/ ext4 defaults,noatime 0 1" in open(f"{T}/etc/fstab").read())

print("▲ plan: online, other desktop, manual partitions (dual boot)")
cfg3 = InstallConfig(mode="manual", root_part="/dev/nvme0n1p3", efi_part="/dev/nvme0n1p1", username="kim", password="pw",
                     desktop="sway", kernel="linux-mainline", shell="fish", root_password="toor",
                     extras=["snapshots", "firewall", "flatpak", "gaming"])
T, steps, notes, L = dry_run(cfg3, Env(efi=True, online=True))
check("no repartitioning in manual mode", not has(L, "sgdisk") and not has(L, "wipefs -af /dev/nvme0n1\n"))
check("only the chosen root is formatted", has(L, "mkfs.btrfs -f -L Auxo /dev/nvme0n1p3") and not has(L, "mkfs.vfat"))
check("existing EFI partition mounted", has(L, f"mount /dev/nvme0n1p1 {T}/boot/efi"))
check("sway replaces the live desktop", has(L, "auxo-tweak desktop sway --replace --user kim"))
check("mainline kernel", has(L, "auxo-tweak kernel linux-mainline"))
check("fish shell", has(L, "auxo-tweak shell fish --user kim"))
check("root password set, not locked", not has(L, "passwd -l root") and sum(1 for l in L if "chpasswd" in l) == 2)
check("extras: firewall, flatpak, gaming", has(L, "auxo-tweak firewall on") and has(L, "auxo-tweak flatpak on")
      and has(L, "auxo-tweak gaming on --user kim"))
from auxo_install.config import DEFAULT_EXTRAS  # noqa: E402
check("Steam and Discord are on by default", "gaming" in DEFAULT_EXTRAS and "discord" in DEFAULT_EXTRAS)
T, steps, notes, L = dry_run(InstallConfig(disk="/dev/sda", username="kim", password="pw"), Env(efi=True, online=True))
check("default online install: Steam + Discord", has(L, "auxo-tweak gaming on --user kim") and has(L, "auxo-tweak apps discord"))

print("▲ plan: the minimal ISO (5.0), Blender, NVIDIA, apps, VPN")
MIN = ("none",)        # what the minimal live system carries: no desktop
_, _, n_min, L_min = dry_run(InstallConfig(disk="/dev/sda", username="sam", password="pw"),
                             Env(efi=True, online=False, local_desktops=MIN))
check("offline from the minimal ISO: a text console, with how to add the desktop",
      has(L_min, "auxo-tweak desktop none --replace") and any("sudo auxo-tweak desktop hyprland" in n for n in n_min))
_, _, n_on, L_on = dry_run(InstallConfig(disk="/dev/sda", username="sam", password="pw"),
                           Env(efi=True, online=True, local_desktops=MIN))
check("online from the minimal ISO: Hyprland downloads", has(L_on, "auxo-tweak desktop hyprland --replace") and not n_on)
c = InstallConfig(disk="/dev/sda", username="sam", password="pw", extras=["drivers", "blender", "nvidia"],
                  packages=["krita", "obs"])
_, _, _, L_b = dry_run(c, Env(efi=True, online=True, local_desktops=MIN))
check("Blender + picked apps install in one go", has(L_b, "xbps-install -Sy blender krita obs"))
check("NVIDIA forced on", has(L_b, "auxo-tweak nvidia on") and has(L_b, "auxo-tweak drivers --prune"))
_, _, n_b2, L_b2 = dry_run(c, Env(efi=True, online=False, local_desktops=MIN))
check("offline: no apps, no NVIDIA, notes say how", not has(L_b2, "xbps-install -Sy") and not has(L_b2, "nvidia on")
      and any("xbps-install krita obs" in n for n in n_b2))
check("bad package names refused", any("package" in e for e in validate(InstallConfig(disk="/dev/sda", username="sam",
      password="pw", packages=["ok", "rm -rf /"]))))
cv = InstallConfig(disk="/dev/sda", username="sam", password="pw", vpn="mullvad", vpn_account="1234 5678 9012 3456",
                   vpn_country="se", vpn_autoconnect=True)
check("Mullvad account checked (16 digits)", not validate(cv) and validate(InstallConfig(
    disk="/dev/sda", username="sam", password="pw", vpn="mullvad", vpn_account="123")))
_, steps_v, _, L_v = dry_run(cv, Env(efi=True, online=True))
check("VPN step: auxo-tweak vpn mullvad, after the desktop", [s.key for s in steps_v].index("vpn")
      > [s.key for s in steps_v].index("auxo") and has(L_v, "auxo-tweak vpn mullvad •••• --country se"))
check("the account number never reaches the log", not any("1234567890123456" in l for l in L_v))
check("account number redacted in the review", InstallConfig(vpn_account="1234").to_dict()["vpn_account"] != "1234")
_, _, n_v2, L_v2 = dry_run(cv, Env(efi=True, online=False))
check("Mullvad offline: skipped with a note", not has(L_v2, "vpn mullvad") and any("Mullvad needs internet" in n for n in n_v2))
cf = InstallConfig(disk="/dev/sda", username="sam", password="pw", vpn="file", vpn_file="/mnt/proton-ch.ovpn")
_, _, _, L_f = dry_run(cf, Env(efi=True, online=True))
check("VPN file import (OpenVPN gets NetworkManager's plugin)", has(L_f, "auxo-tweak vpn import /mnt/proton-ch.ovpn")
      and has(L_f, "NetworkManager-openvpn"))
from auxo_install.plan import autoconnect_keyfile  # noqa: E402
kf = "[connection]\nid=mullvad-se1\nautoconnect=false\ntype=wireguard\n"
check("keyfile: connect at startup on/off", "autoconnect=true" in autoconnect_keyfile(kf, True)
      and "autoconnect=true" in autoconnect_keyfile("[connection]\nid=x\n", True)
      and "autoconnect=false" in autoconnect_keyfile(kf, False))
from auxo_install import probe  # noqa: E402
import io  # noqa: E402
buf = io.StringIO()
fx = parse_lsblk(json.load(open(os.path.join(HERE, "tests/fixtures/lsblk.json"))))
probe.dump(Env(efi=True, online=True, local_desktops=MIN), fx, gpu_list=[("nvidia", "GeForce RTX 5080")],
           zones=["Europe/London"], out=buf)
recs = [l.split("\t") for l in buf.getvalue().splitlines()]
kinds = {r[0] for r in recs}
check("probe: every kind the C installer reads", {"sys", "gpu", "kbd", "loc", "tz", "disk", "part", "desk", "style",
                                                  "acc", "kern", "shell", "extra", "app"} <= kinds)
check("probe: UTC first, disks with sizes, Hyprland downloads", [r[1] for r in recs if r[0] == "tz"][0] == "UTC"
      and any(r[0] == "disk" and r[1] == "/dev/nvme0n1" and "TB" in r[2] for r in recs)
      and any(r[:2] == ["desk", "hyprland"] and r[4] == "1" for r in recs))
check("probe: Blender is an install option", any(r[:2] == ["extra", "blender"] for r in recs))
check("probe: no tabs or newlines leak into fields", all(len(r) >= 2 for r in recs))
check("lspci → GPU vendors", probe.gpus("01:00.0 VGA compatible controller [0300]: NVIDIA Corporation AD103 [GeForce RTX 5080] [10de:2c02] (rev a1)\n"
      "00:02.0 Display controller [0380]: Intel Corporation UHD [8086:a780]\n") == [("nvidia", "NVIDIA Corporation AD103 [GeForce RTX 5080]"), ("intel", "Intel Corporation UHD")])

print("▲ runner")
T = tempfile.mkdtemp()
ctx = Context(T, dry_run=False, log_path=os.path.join(T, "log"))
from auxo_install.plan import Step  # noqa: E402
try:
    execute([Step("x", "x", [Cmd(["false"], soft=True), Cmd(["sh", "-c", "echo hi"])])], ctx)
    check("soft failure becomes a note", len(ctx.notes) == 1 and "failed" in ctx.notes[0])
except InstallError:
    check("soft failure becomes a note", False)
try:
    execute([Step("x", "x", [Cmd(["false"])])], ctx)
    check("hard failure stops the install", False)
except InstallError:
    check("hard failure stops the install", True)
seen = []
execute([Step("x", "x", [Cmd(["sh", "-c", "printf '  10%% \\r  55%% \\r 100%% \\n'"], progress="rsync")])], ctx,
        on_progress=lambda p: seen.append(round(p, 2)))
check("rsync progress drives the bar", 0.55 in seen and seen[-1] == 1.0)
execute([Step("x", "x", [Cmd(["sh", "-c", "cat"], input="secret\n")])], ctx)
check("stdin input works and isn't logged as text", "<<< [hidden]" in open(os.path.join(T, "log")).read())


# ── the real TUI in a virtual terminal ───────────────────────────────
def tui_walkthrough(shots_dir=None):
    import pyte
    cols, rows = 100, 32
    screen = pyte.Screen(cols, rows)
    stream = pyte.ByteStream(screen)
    env = dict(os.environ, TERM=os.environ.get("AUXO_TEST_TERM", "screen-256color"), AUXO_TEST_DISKS=os.path.join(HERE, "tests/fixtures/lsblk.json"),
               ESCDELAY="25", LANG="C.UTF-8", LC_ALL="C.UTF-8")
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(sys.stdout.fileno(), termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        os.execvpe(sys.executable, [sys.executable, os.path.join(HERE, "installer/auxo-installer"),
                                    "--dry-run", "--offline", "--tui"], env)
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
    shots = []

    def pump(t=0.5):
        end = time.time() + t
        while time.time() < end:
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                try:
                    data = os.read(fd, 65536)
                except OSError:
                    return False
                if not data:
                    return False
                stream.feed(data)
        return True

    def text():
        return "\n".join(screen.display)

    def snap(name):
        shots.append((name, [list(screen.buffer[y][x] for x in range(cols)) for y in range(rows)]))

    def send(keys, t=0.35):
        os.write(fd, keys.encode() if isinstance(keys, str) else keys)
        pump(t)

    # send exactly what this terminal type sends for each key (from terminfo)
    import curses
    curses.setupterm(env["TERM"], sys.__stdout__.fileno() if sys.__stdout__.isatty() else os.open(os.devnull, os.O_WRONLY))
    k = lambda cap: curses.tigetstr(cap).decode()
    ENTER, TAB = "\r", "\t"
    DOWN, UP, END = k("kcud1"), k("kcuu1"), k("kend")
    pump(1.5)
    res = {}
    res["welcome"] = "Welcome to Auxo Linux" in text() and "DRY RUN" in text()
    res["give"] = "Auxo supports cancer research" in text() and "terryfox.org" in text()
    snap("01-welcome")
    send(ENTER)
    res["keyboard"] = "Keyboard layout" in text() and "English (US)" in text()
    send("germ", 0.4)
    res["search"] = "German" in text() and "French" not in text()
    snap("02-keyboard")
    send(ENTER)
    res["language"] = "Language" in text()
    send(ENTER)
    res["timezone"] = "Time zone" in text()
    send(END); send(ENTER)                     # UTC
    res["disk"] = "Where should Auxo go?" in text() and "too small (needs 20.0 GB)" in text()
    snap("03-disk")
    send(DOWN); send(ENTER)                    # /dev/sda (2 TB)
    res["filesystem"] = "Filesystem" in text() and "btrfs" in text()
    send(ENTER)
    res["encryption"] = "Encrypt the disk" in text()
    send(ENTER)                                # don't encrypt (the default)
    res["desktop"] = "Desktop" in text() and "Hyprland" in text() and "needs internet" in text() and "installs offline" in text()
    res["styles listed"] = "Hyprland — Mac style" in text() and "Hyprland — Windows style" in text()
    snap("04-desktop")
    send(ENTER)                                # Hyprland, Auxo style (the default)
    send(DOWN); send(ENTER)                    # accent: cyan
    res["accent"] = "Kernel" in text()
    snap("05-kernel")
    send(ENTER); send(ENTER)                   # kernel + shell
    res["account"] = "Your account" in text()
    send("Alex Doe" + TAB + "alex" + TAB + "pw" + TAB + "pX" + TAB + TAB, 0.3)   # → root password field
    send(ENTER)                                # submit from the last field
    res["mismatch"] = "don't match" in text()
    send(UP + UP, 0.3); send("\x7f" + "w", 0.3)   # "Password again": pX → pw
    send(TAB + TAB, 0.2)
    snap("06-account")
    send(ENTER)
    res["extras"] = "Extras" in text() and "[x]" in text()
    snap("07-extras")
    send(ENTER)
    res["review"] = "Ready to install" in text() and "ERASE /dev/sda" in text() and "Auxo style" in text() and "German" in text()
    snap("08-review")
    send(ENTER)
    res["confirm"] = "Install Auxo now?" in text() and "ALL DATA on /dev/sda" in text()
    snap("09-confirm")
    send("y", 3.0)
    res["installed"] = "Auxo is installed" in text()
    res["give_done"] = "Auxo supports cancer research" in text()
    snap("10-done")
    send(ENTER, 1.0)
    try:
        os.kill(pid, 9)
    except OSError:
        pass
    os.waitpid(pid, 0)
    if shots_dir:
        render(shots, shots_dir, cols, rows)
    return res


def render(shots, out, cols, rows):
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(out, exist_ok=True)
    font = None
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", "/usr/share/fonts/TTF/DejaVuSansMono.ttf"):
        if os.path.exists(f):
            font = ImageFont.truetype(f, 16)
    font = font or ImageFont.load_default()
    cw, ch = 10, 20
    named = {"black": (18, 18, 18), "red": (248, 113, 113), "green": (52, 211, 153), "brown": (251, 191, 36),
             "yellow": (251, 191, 36), "blue": (96, 165, 250), "magenta": (167, 139, 250), "cyan": (34, 211, 238),
             "white": (229, 229, 229), "default": (18, 18, 18)}

    def col(c, fg):
        if c == "default":
            return (232, 232, 240) if fg else (18, 18, 18)
        if c in named:
            return named[c]
        try:
            return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
        except (ValueError, TypeError):
            return (232, 232, 240) if fg else (18, 18, 18)
    for name, buf in shots:
        img = Image.new("RGB", (cols * cw, rows * ch), (18, 18, 18))
        d = ImageDraw.Draw(img)
        for y, line in enumerate(buf):
            for x, c in enumerate(line):
                fg, bg = col(c.fg, True), col(c.bg, False)
                if c.reverse:
                    fg, bg = bg, fg
                if bg != (18, 18, 18):
                    d.rectangle([x * cw, y * ch, (x + 1) * cw - 1, (y + 1) * ch - 1], fill=bg)
                if c.data.strip():
                    d.text((x * cw, y * ch + 1), c.data, font=font, fill=fg)
        img.save(os.path.join(out, name + ".png"))


print("▲ TUI walkthrough (real installer in a virtual terminal)")
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
try:
    import pyte  # noqa: F401
    r = tui_walkthrough(shots)
    labels = {"welcome": "welcome screen (dry-run badge)", "give": "welcome page: Auxo supports cancer research", "keyboard": "keyboard list", "search": "type-to-search filters",
              "language": "language page", "timezone": "time zone page", "disk": "disk list, small USB marked unusable",
              "filesystem": "filesystem choice", "encryption": "encryption choice (off by default)", "desktop": "desktops with 'needs internet' when offline",
              "styles listed": "Hyprland Mac + Windows styles in the desktop list",
              "accent": "accent → kernel", "account": "account form", "mismatch": "password mismatch caught",
              "extras": "extras checklist", "review": "review shows the disk to erase", "confirm": "red confirmation dialog",
              "installed": "dry-run install reaches the finish screen", "give_done": "finish page: cancer research note"}
    for k, label in labels.items():
        check(label, r.get(k, False))
except ImportError:
    print("  (pyte not installed — skipping: pip install pyte)")

_T, _s, _n, _fl = dry_run(InstallConfig(disk="/dev/sda", username="a", password="p", hostname="auxo"), Env(efi=True))
check("fast boot: a small initramfs for this PC and a 2 s menu", has(_fl, "auxo-tweak fastboot on"))

_T, _s, _n, _ol = dry_run(InstallConfig(disk="/dev/sda", username="a", password="p", hostname="auxo", vpn="file",
                                       vpn_file="/tmp/x.ovpn"), Env(efi=True, online=True))
check("OpenVPN: the plugin is fetched into the live system first (the ISO leaves it out)",
      has(_ol, "xbps-install -Sy NetworkManager-openvpn"))
_p, _notes = build_plan(InstallConfig(disk="/dev/sda", username="a", password="p", vpn="file", vpn_file="/tmp/x.ovpn"),
                        Env(efi=True, online=False))
check("…offline: skipped, with how to add it later", any("auxo-tweak vpn import" in n for n in _notes)
      and not any(s_.key == "vpn" for s_ in _p))

print("▲ encrypted install")
def _grub(T):
    open(f"{T}/etc/default/grub", "w").write('GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"\n')
cfg = InstallConfig(disk="/dev/nvme0n1", username="alex", password="pw", hostname="auxo", encrypt=True,
                    encrypt_password="disk secret")
T, steps, notes, lines = dry_run(cfg, Env(efi=True), prepare=_grub)
argv = [a for s_ in steps for a in s_.actions if isinstance(a, Cmd)]
check("encryption is off by default", InstallConfig().encrypt is False)
check("three partitions: EFI, a plain /boot, LUKS", has(lines, "-n2:0:+1G") and has(lines, "-t3:8309"))
lf = next((a for a in argv if "luksFormat" in a.argv), None)
check("LUKS2 with the disk password on stdin (never in the log)", lf and "luks2" in lf.argv and lf.input == "disk secret"
      and lf.argv[-1] == "/dev/nvme0n1p3" and not any("disk secret" in l for l in lines))
check("root goes on the unlocked disk", has(lines, "/dev/mapper/auxo_root"))
check("the separate /boot is mounted and in fstab", has(lines, "mount /dev/nvme0n1p2") and
      "/boot ext4" in open(f"{T}/etc/fstab").read())
check("crypttab + dracut crypt module", "auxo_root UUID=" in open(f"{T}/etc/crypttab").read()
      and "crypt" in open(f"{T}/etc/dracut.conf.d/20-auxo-crypt.conf").read())
check("GRUB unlocks it (rd.luks.uuid)", has(lines, "rd.luks.uuid=UUID-OF-nvme0n1p3"))
check("it's closed at the end", has(lines, "cryptsetup close auxo_root"))
plain_key = [a for s_ in build_plan(InstallConfig(disk="/dev/sda", username="a", password="pw", encrypt=True), Env())[0]
             for a in s_.actions if isinstance(a, Cmd) and "luksFormat" in a.argv]
check("empty disk password: the login password", plain_key and plain_key[0].input == "pw")
check("manual mode can't encrypt", any("Erase" in e for e in validate(InstallConfig(mode="manual", root_part="/dev/sda2",
      username="a", password="x", encrypt=True), efi=False)))
check("the review says so", any("encrypted" in v for _k, v in describe(cfg, Env())))
check("the disk password is redacted", cfg.to_dict()["encrypt_password"] != "disk secret")

# ── 5.10.5: Wi-Fi in the installer, and the NVIDIA driver with no internet ──
print("\n▲ Wi-Fi and offline drivers")
from auxo_install import wifi as W  # noqa: E402
_nets = W.parse_networks("*:Home\\:5G:78:WPA2\n:Home\\:5G:41:WPA2\n:Cafe:61:\n:Corp:55:WPA2 802.1X\n::20:WPA2\n")
check("Wi-Fi list: one entry per name, yours first, ':' in a name unescaped, hidden left out",
      [n["ssid"] for n in _nets] == ["Home:5G", "Cafe", "Corp"] and _nets[0]["active"] and _nets[0]["signal"] == 78)
check("Wi-Fi list: open, locked and work/school networks told apart",
      (_nets[1]["secure"], _nets[0]["secure"], _nets[2]["enterprise"]) == (False, True, True))
_dev = W.parse_devices("enp3s0:ethernet:unavailable:--\nwlp0s20u1:wifi:connected:Home\\:5G\n")
check("a USB Wi-Fi adapter is seen, and the network it's on", _dev == {"wifi": ["wlp0s20u1"], "wifi_on": "Home:5G", "wired": False})
check("no adapter: says so", W.parse_devices("enp3s0:ethernet:connected:Wired\n") == {"wifi": [], "wifi_on": None, "wired": True})
check("a wrong password is explained in plain words",
      "password didn't work" in W.explain("Error: Connection activation failed: Secrets were required, but not provided."))
check("connecting is nmcli, with the password and hidden flag",
      W.connect_cmd("Home", "pw123456", hidden=True)[-5:] == ["Home", "password", "pw123456", "hidden", "yes"])
_gui = open(os.path.join(HERE, "installer/auxo_install/gui.py")).read()
check("the installer shows networks itself (no nm-connection-editor)",
      "class WifiDialog(QDialog)" in _gui and '["nm-connection-editor"]' not in _gui)

_cfg = InstallConfig(disk="/dev/sda", username="alex", password="x", hostname="auxo", extras=["drivers", "nvidia"])
_T, _steps, _notes, _lines = dry_run(_cfg, Env(online=False, offline_drivers=True))
check("offline with the ISO's NVIDIA driver: NVIDIA isn't skipped", not any("nvidia needs internet" in n for n in _notes)
      and has(_lines, "auxo-tweak nvidia on"))
check("the ISO's driver repo is lent to the install, then given back",
      has(_lines, "mount --bind /var/lib/auxo/offline-repo") and has(_lines, f"umount {_T}/var/lib/auxo/offline-repo"))
_T, _steps, _notes, _lines = dry_run(_cfg, Env(online=False, offline_drivers=False))
check("offline without it: NVIDIA skipped with a note, as before", any("nvidia needs internet" in n for n in _notes)
      and not has(_lines, "mount --bind /var/lib/auxo/offline-repo"))
from auxo_install.plan import RSYNC_EXCLUDES  # noqa: E402
check("the driver repo isn't copied to the disk", "/var/lib/auxo/offline-repo/*" in RSYNC_EXCLUDES)
_ps = open(os.path.join(HERE, "mklive/postsetup.sh")).read()
check("the ISO build downloads NVIDIA + headers into the offline repo and indexes it",
      "-D -y -c \"$offline\"" in _ps and "void-repo-nonfree nvidia $headers" in _ps and "xbps-rindex -a" in _ps)
check("USB Wi-Fi adapters: usb-modeswitch on the ISO", "usb-modeswitch\nusb-modeswitch-data" in
      open(os.path.join(HERE, "mklive/packages.txt")).read())

print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
