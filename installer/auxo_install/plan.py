"""Turn an InstallConfig into an ordered list of steps.

Nothing here touches the system: a step is just data (commands to run, files to
write, small Python actions that need runtime values such as UUIDs). The runner
executes them; the tests inspect them.

The install follows the same sequence as Void's own installer (copy the live
system, then configure it), with Auxo's choices applied through auxo-tweak so the
installer and the post-install tool share one code path.
"""
import os
import re
from dataclasses import dataclass, field

from .config import STYLES, ONLINE_EXTRAS
from .disks import part_path

TARGET = "/mnt/target"
CRYPT_NAME = "auxo_root"                 # /dev/mapper/auxo_root: the unlocked disk
CRYPT_DEV = f"/dev/mapper/{CRYPT_NAME}"
BTRFS_OPTS = "noatime,compress=zstd:1"
SUBVOLS = [("@", ""), ("@home", "home"), ("@log", "var/log"), ("@cache", "var/cache"), ("@snapshots", ".snapshots")]
USER_GROUPS = ["wheel", "audio", "video", "input", "storage", "network", "lp", "scanner", "plugdev",
               "kvm", "bluetooth", "_seatd"]
# desktops that always download (Env.local_desktops says what the live system carries)
ONLINE_DESKTOPS = {"gnome", "xfce", "cinnamon", "i3", "chrono"}
RSYNC_EXCLUDES = ["/dev/*", "/proc/*", "/sys/*", "/run/*", "/tmp/*", "/mnt/*", "/media/*", "/lost+found",
                  "/var/cache/xbps/*", "/swapfile",
                  # 5.10.5: the ISO's offline NVIDIA packages are lent to the install, not copied to the disk
                  "/var/lib/auxo/offline-repo/*"]
# live-session files: from the Auxo ISO overlay, plus what void-mklive's boot hooks create
LIVE_FILES = ["/etc/auxo/live", "/etc/xdg/autostart/auxo-live-welcome.desktop",
              "/etc/xdg/autostart/auxo-live-install.desktop", "/usr/local/bin/auxo-live-install",
              "/usr/share/applications/auxo-install.desktop", "/etc/profile.d/auxo-live.sh",
              "/etc/sudoers.d/99-void-live", "/etc/polkit-1/rules.d/void-live.rules",
              "/etc/sddm.conf", "/etc/default/live.conf", "/etc/greetd/auxo-live.toml", "/etc/dracut.conf.d/90-auxo-live.conf"]


LIVE_SKEL = [".config", ".icons", ".local", ".cache"]


@dataclass
class Env:
    efi: bool = True
    efi_bits: int = 64
    online: bool = True
    target: str = TARGET
    # desktops the live system carries, so they install offline. The full ISO has Hyprland and
    # Sway; the minimal one (AUXO 5.0) has none: every desktop downloads, offline gives a console.
    local_desktops: tuple = ("hyprland", "sway", "none")
    # 5.10.5: the ISO carries NVIDIA's current driver as a package repo, so it installs offline too
    offline_drivers: bool = False


OFFLINE_REPO = "/var/lib/auxo/offline-repo"


def has_offline_drivers(root="/"):
    return os.path.isfile(os.path.join(root, OFFLINE_REPO.lstrip("/"), "x86_64-repodata"))


@dataclass
class Cmd:
    argv: list
    input: str = None       # sent to stdin (passwords for chpasswd); never logged
    soft: bool = False      # failure is reported as a note, not fatal
    progress: str = None    # "rsync": parse rsync --info=progress2 percentages
    desc: str = ""
    redact: str = ""        # a secret in argv (a VPN account number): never logged

    def show(self):
        a = " ".join(self.argv)
        if self.redact:
            a = a.replace(self.redact, "••••")
        return a + (" <<< [hidden]" if self.input else "")


@dataclass
class Write:
    path: str
    content: str
    mode: int = 0o644
    append: bool = False

    def show(self):
        return f"{'append' if self.append else 'write'} {self.path}"


@dataclass
class Py:
    fn: object              # fn(ctx) -> list of Cmd/Write (expanded at run time) or None
    desc: str = ""

    def show(self):
        return self.desc


@dataclass
class Step:
    key: str
    title: str
    actions: list = field(default_factory=list)
    weight: int = 1         # share of the progress bar


def chroot(T, *argv):
    return ["chroot", T, *argv]


def tweak(T, *args):
    # AUXO_IN_INSTALLER keeps auxo-tweak from talking to the live system's services
    return Cmd(chroot(T, "env", "AUXO_IN_INSTALLER=1", "auxo-tweak", *args), soft=True,
               desc="auxo-tweak " + " ".join(args))


# ── runtime helpers (need the real system) ────────────────────────────
def _fstab(cfg, layout):
    def fn(ctx):
        root_uuid = ctx.uuid(layout["root"])
        lines = ["# /etc/fstab — written by the Auxo installer", "# <device> <mountpoint> <type> <options> <dump> <pass>"]
        if cfg.filesystem == "btrfs":
            for sv, mp in SUBVOLS:
                lines.append(f"UUID={root_uuid} /{mp} btrfs {BTRFS_OPTS},subvol={sv} 0 0")
        else:
            opts = "defaults,noatime"
            passno = 0 if cfg.filesystem == "xfs" else 1   # like Void's installer: no fsck pass for xfs
            lines.append(f"UUID={root_uuid} / {cfg.filesystem} {opts} 0 {passno}")
        if layout.get("boot"):
            lines.append(f"UUID={ctx.uuid(layout['boot'])} /boot ext4 defaults,noatime 0 2")
        if layout.get("efi"):
            lines.append(f"UUID={ctx.uuid(layout['efi'])} /boot/efi vfat defaults,umask=0077 0 2")
        lines.append("tmpfs /tmp tmpfs defaults,nosuid,nodev 0 0")
        return [Write(f"{ctx.target}/etc/fstab", "\n".join(lines) + "\n")]
    return Py(fn, "write /etc/fstab (by UUID)")


def _crypt(layout):
    """Encrypted install: crypttab, dracut's crypt module and the kernel line that unlocks the disk."""
    def fn(ctx):
        luks = ctx.uuid(layout["luks"])
        T = ctx.target
        acts = [Write(f"{T}/etc/crypttab", "# written by the Auxo installer\n"
                      f"{CRYPT_NAME} UUID={luks} none luks,discard\n", mode=0o600),
                Write(f"{T}/etc/dracut.conf.d/20-auxo-crypt.conf",
                      "# written by the Auxo installer: unlock the encrypted disk at boot\n"
                      'add_dracutmodules+=" crypt "\ninstall_items+=" /etc/crypttab "\n'),
                Cmd(["sed", "-i", "-E", f's/^(GRUB_CMDLINE_LINUX_DEFAULT="[^"]*)"/\\1 rd.luks.uuid={luks} rd.luks.allow-discards"/',
                     f"{T}/etc/default/grub"])]
        return acts
    return Py(fn, "unlock the encrypted disk at boot (crypttab, dracut, GRUB)")


def _locale(cfg):
    def fn(ctx):
        path = f"{ctx.target}/etc/default/libc-locales"
        txt = ctx.read(path)
        out, found = [], False
        for line in txt.splitlines():
            if line.lstrip("#").startswith(cfg.locale + " "):
                line = line.lstrip("#")
                found = True
            out.append(line)
        if not found:
            out.append(f"{cfg.locale} UTF-8")
        acts = [Write(path, "\n".join(out) + "\n"),
                Write(f"{ctx.target}/etc/locale.conf", f"LANG={cfg.locale}\nLC_COLLATE=C\n"),
                Cmd(chroot(ctx.target, "xbps-reconfigure", "-f", "glibc-locales"), soft=True)]
        if cfg.locale[:2] in ("ja", "zh", "ko"):
            # the CJK font (88 MB) isn't on the ISO any more: fetch it for these languages (needs internet;
            # soft, so an offline install still finishes and the font can be added later)
            acts.append(Cmd(chroot(ctx.target, "xbps-install", "-Sy", "noto-fonts-cjk-sans"), soft=True,
                            desc="Japanese/Chinese/Korean font"))
        return acts
    return Py(fn, f"locale {cfg.locale}")


def _rc_conf(cfg):
    def fn(ctx):
        path = f"{ctx.target}/etc/rc.conf"
        lines = ctx.read(path).splitlines()
        want = {"KEYMAP": cfg.console_keymap, "HARDWARECLOCK": "UTC"}
        out = []
        for line in lines:
            key = line.lstrip("#").split("=", 1)[0].strip()
            if key in want:
                continue
            out.append(line)
        out += [f'{k}="{v}"' for k, v in want.items()]
        return [Write(path, "\n".join(out) + "\n")]
    return Py(fn, f"console keymap {cfg.console_keymap}")


def _environment(cfg):
    def fn(ctx):
        path = f"{ctx.target}/etc/environment"
        lines = [l for l in ctx.read(path).splitlines() if not l.startswith("XKB_DEFAULT_LAYOUT=")]
        lines.append(f"XKB_DEFAULT_LAYOUT={cfg.keyboard}")
        return [Write(path, "\n".join(lines) + "\n")]
    return Py(fn, f"keyboard {cfg.keyboard} for Wayland compositors")


def _hosts(cfg):
    def fn(ctx):
        path = f"{ctx.target}/etc/hosts"
        lines = [l for l in ctx.read(path).splitlines() if not l.startswith("127.0.1.1")]
        lines.append(f"127.0.1.1\t{cfg.hostname}.localdomain {cfg.hostname}")
        return [Write(path, "\n".join(lines) + "\n")]
    return Py(fn, "hosts")


def _useradd(cfg):
    def fn(ctx):
        groups = ctx.read(f"{ctx.target}/etc/group")
        have = {l.split(":", 1)[0] for l in groups.splitlines() if l}
        g = [x for x in USER_GROUPS if x in have] or ["wheel"]
        argv = chroot(ctx.target, "useradd", "-m", "-G", ",".join(g), "-s", "/bin/bash")
        if cfg.fullname:
            argv += ["-c", cfg.fullname]
        return [Cmd(argv + [cfg.username])]
    return Py(fn, f"create user {cfg.username}")


def _live_user(ctx):
    """Remove the live session's user. void-mklive records it in /etc/default/live.conf
    (USERNAME=, changeable with the live.user= boot option); /etc/auxo/live is the fallback."""
    user = "anon"
    for path, key in ((f"{ctx.target}/etc/auxo/live", "LIVE_USER="), (f"{ctx.target}/etc/default/live.conf", "USERNAME=")):
        for line in ctx.read(path).splitlines():
            if line.startswith(key):
                user = line.split("=", 1)[1].strip().strip('"') or user
    return [Cmd(chroot(ctx.target, "userdel", "-r", user), soft=True)]


def _bios_disk(cfg):
    def fn(ctx):
        disk = cfg.disk or ctx.parent_disk(cfg.root_part)
        return [Cmd(chroot(ctx.target, "grub-install", "--target=i386-pc", "--recheck", disk))]
    return Py(fn, "install GRUB to the disk's boot sector")


NM_CONNECTIONS = "/etc/NetworkManager/system-connections"


def autoconnect_keyfile(text, on):
    """Set connection.autoconnect in a NetworkManager keyfile."""
    val = "true" if on else "false"
    if re.search(r"(?m)^autoconnect=", text):
        return re.sub(r"(?m)^autoconnect=.*$", f"autoconnect={val}", text)
    return re.sub(r"(?m)^\[connection\]\n", f"[connection]\nautoconnect={val}\n", text, count=1)


def _vpn(cfg, T):
    """The VPN is set up with the live system's NetworkManager (the new one isn't running yet) by the
    same auxo-tweak vpn command you'd use later; its new connection files move to the new system."""
    if cfg.vpn == "mullvad":
        argv = ["auxo-tweak", "vpn", "mullvad", cfg.vpn_account.replace(" ", "")]
        argv += ["--country", cfg.vpn_country] if cfg.vpn_country else []
    else:
        argv = ["auxo-tweak", "vpn", "import", cfg.vpn_file]

    def fn(ctx):
        d = NM_CONNECTIONS
        before = set(os.listdir(d)) if os.path.isdir(d) else set()

        def move(ctx):
            acts = []
            for f in sorted(set(os.listdir(d)) - before) if os.path.isdir(d) else []:
                text = open(os.path.join(d, f)).read()
                acts += [Write(f"{T}{d}/{f}", autoconnect_keyfile(text, cfg.vpn_autoconnect), mode=0o600),
                         Cmd(["rm", "-f", os.path.join(d, f)], soft=True)]
            if not acts and not ctx.dry_run:
                ctx.notes.append("VPN: no connection was made (set it up later: auxo-tweak vpn)")
            return acts
        pre = []
        if cfg.vpn == "file" and cfg.vpn_file.endswith(".ovpn"):
            # the live USB leaves out NetworkManager's OpenVPN plugin (it brings ~350 MB of GTK and media
            # libraries): fetch it into the live system first (the new system gets it with its packages)
            pre.append(Cmd(["xbps-install", "-Sy", "NetworkManager-openvpn"], soft=True,
                           desc="NetworkManager's OpenVPN plugin, for the import"))
        return pre + [Cmd(argv, soft=True, desc="auxo-tweak vpn", redact=cfg.vpn_account.replace(" ", "")),
                      Py(move, "move the VPN to the new system")]
    return Py(fn, "set up the VPN")


# ── the plan ──────────────────────────────────────────────────────────
def build_plan(cfg, env):
    """Returns (steps, notes). notes explain choices the installer had to change."""
    T = env.target
    steps, notes = [], []
    desktop, kernel = cfg.desktop, cfg.kernel
    if desktop not in env.local_desktops and not env.online:
        fallback = "hyprland" if "hyprland" in env.local_desktops else "none"
        what = "Hyprland installed instead" if fallback == "hyprland" else "you get a text console for now"
        notes.append(f"{desktop} needs internet — {what} (install it later: sudo auxo-tweak desktop {desktop})")
        desktop = fallback
    if kernel != "linux" and not env.online:
        notes.append(f"{kernel} needs internet — the stable kernel is installed (switch later: auxo-tweak kernel {kernel})")
        kernel = "linux"
    extras = list(cfg.extras)
    if "snapshots" in extras and cfg.filesystem != "btrfs":
        notes.append("snapshots need btrfs — skipped")
        extras.remove("snapshots")
    later_cmd = {"flatpak": "auxo-tweak flatpak on", "gaming": "auxo-tweak gaming on",
                 "discord": "auxo-tweak apps discord", "blender": "xbps-install blender", "nvidia": "auxo-tweak nvidia on"}
    for x in [x for x in extras if x in ONLINE_EXTRAS]:
        if x == "nvidia" and env.offline_drivers:
            continue                            # the ISO carries it
        if not env.online:
            notes.append(f"{x} needs internet — skipped (add it later: sudo {later_cmd[x]})")
            extras.remove(x)
    packages = list(cfg.packages)
    vpn = cfg.vpn
    if vpn == "mullvad" and not env.online:
        notes.append("Mullvad needs internet — skipped (add it later: auxo-tweak vpn mullvad ACCOUNT)")
        vpn = ""
    if vpn == "file" and cfg.vpn_file.endswith(".ovpn"):
        if not env.online:
            notes.append("OpenVPN needs internet for NetworkManager's plugin — skipped "
                         "(add it later: auxo-tweak vpn import FILE.ovpn)")
            vpn = ""
        else:
            packages.append("NetworkManager-openvpn")  # OpenVPN needs NetworkManager's plugin
    if packages and not env.online:
        notes.append(f"apps need internet — skipped (add them later: sudo xbps-install {' '.join(packages)})")
        packages = []

    # 1 ── partitions
    encrypt = cfg.encrypt and cfg.mode == "erase"
    if cfg.mode == "erase":
        d = cfg.disk
        first = (["-n1:0:+1G", "-t1:ef00", "-c1:EFI"] if env.efi else ["-n1:0:+1M", "-t1:ef02", "-c1:BIOS"])
        if encrypt:
            # EFI (or BIOS boot), a plain /boot (so GRUB needn't unlock anything: one password, fast boot), LUKS2
            layout = {"luks": part_path(d, 3), "root": CRYPT_DEV, "boot": part_path(d, 2),
                      "efi": part_path(d, 1) if env.efi else None}
            parts = [*first, "-n2:0:+1G", "-t2:8300", "-c2:Boot", "-n3:0:0", "-t3:8309", "-c3:Auxo"]
        else:
            layout = {"root": part_path(d, 2), "efi": part_path(d, 1) if env.efi else None}
            parts = [*first, "-n2:0:0", "-t2:8300", "-c2:Auxo"]
        steps.append(Step("partition", f"Partitioning {d}", [
            Cmd(["wipefs", "-af", d]),
            Cmd(["sgdisk", "--zap-all", d]),
            Cmd(["sgdisk", *parts, d]),
            Cmd(["partprobe", d], soft=True),
            Cmd(["udevadm", "settle"], soft=True),
        ]))
        format_efi = env.efi
    else:
        layout = {"root": cfg.root_part, "efi": cfg.efi_part if env.efi else None}
        format_efi = env.efi and cfg.format_efi

    # 2 ── filesystems
    root = layout["root"]
    mk = {"btrfs": ["mkfs.btrfs", "-f", "-L", "Auxo", root],
          "ext4": ["mkfs.ext4", "-F", "-L", "Auxo", root],
          "xfs": ["mkfs.xfs", "-f", "-L", "Auxo", root]}[cfg.filesystem]
    acts = []
    if encrypt:
        # LUKS2 with PBKDF2 (any GRUB can read it if /boot ever moves inside); the password goes in on stdin
        key = (cfg.encrypt_password or cfg.password)
        acts += [Cmd(["wipefs", "-af", layout["luks"]]),
                 Cmd(["cryptsetup", "luksFormat", "--type", "luks2", "--pbkdf", "pbkdf2", "--batch-mode",
                      "--label", "Auxo", "--key-file", "-", layout["luks"]], input=key, desc="encrypt the disk (LUKS2)"),
                 Cmd(["cryptsetup", "open", "--allow-discards", "--key-file", "-", layout["luks"], CRYPT_NAME],
                     input=key, desc="unlock it"),
                 Cmd(["mkfs.ext4", "-F", "-L", "Boot", layout["boot"]])]
    else:
        acts.append(Cmd(["wipefs", "-af", root]))
    acts.append(Cmd(mk))
    if format_efi:
        acts.append(Cmd(["mkfs.vfat", "-F32", "-n", "EFI", layout["efi"]]))
    steps.append(Step("format", "Creating filesystems", acts))

    # 3 ── mount
    acts = [Cmd(["mkdir", "-p", T])]
    if cfg.filesystem == "btrfs":
        acts += [Cmd(["mount", "-o", BTRFS_OPTS, root, T])]
        acts += [Cmd(["btrfs", "subvolume", "create", f"{T}/{sv}"]) for sv, _ in SUBVOLS]
        acts += [Cmd(["umount", T]),
                 Cmd(["mount", "-o", f"{BTRFS_OPTS},subvol=@", root, T])]
        for sv, mp in SUBVOLS[1:]:
            acts += [Cmd(["mkdir", "-p", f"{T}/{mp}"]),
                     Cmd(["mount", "-o", f"{BTRFS_OPTS},subvol={sv}", root, f"{T}/{mp}"])]
        # GRUB can't always read zstd-compressed kernels: keep /boot uncompressed
        acts += [Cmd(["mkdir", "-p", f"{T}/boot"]),
                 Cmd(["chattr", "+m", f"{T}/boot"], soft=True),
                 Cmd(["btrfs", "property", "set", f"{T}/boot", "compression", "none"], soft=True)]
    else:
        acts += [Cmd(["mount", root, T])]
    if layout.get("boot"):
        acts += [Cmd(["mkdir", "-p", f"{T}/boot"]), Cmd(["mount", layout["boot"], f"{T}/boot"])]
    if layout.get("efi"):
        acts += [Cmd(["mkdir", "-p", f"{T}/boot/efi"]), Cmd(["mount", layout["efi"], f"{T}/boot/efi"])]
    steps.append(Step("mount", "Mounting", acts))

    # 4 ── copy the live system
    rsync = ["rsync", "-aAXH", "--info=progress2", "--no-inc-recursive", "--one-file-system"]
    rsync += [f"--exclude={e}" for e in RSYNC_EXCLUDES] + ["/", f"{T}/"]
    steps.append(Step("copy", "Copying Auxo to your disk", [Cmd(rsync, progress="rsync")], weight=12))

    # 5 ── chroot setup + live leftovers
    acts = [_fstab(cfg, layout)]
    for fs in ("dev", "proc", "sys"):  # not /run: the live system's services must stay out of reach
        acts += [Cmd(["mkdir", "-p", f"{T}/{fs}"]), Cmd(["mount", "--rbind", f"/{fs}", f"{T}/{fs}"]),
                 Cmd(["mount", "--make-rslave", f"{T}/{fs}"], soft=True)]
    acts += [Cmd(["cp", "-L", "/etc/resolv.conf", f"{T}/etc/resolv.conf"], soft=True),
             Py(_live_user, "remove the live user"),
             # every install needs its own machine id (the ISO's is baked in by dbus at build time)
             Cmd(["rm", "-f", f"{T}/etc/machine-id", f"{T}/var/lib/dbus/machine-id"]),
             Cmd(chroot(T, "dbus-uuidgen", "--ensure=/etc/machine-id")),
             Cmd(["ln", "-sf", "/etc/machine-id", f"{T}/var/lib/dbus/machine-id"], soft=True),
             Cmd(["rm", "-f", *[f"{T}{p}" for p in LIVE_FILES]]),
             # the live ISO's installer on tty1 → the normal login prompt again
             Cmd(["rm", "-rf", f"{T}/etc/sv/auxo-installer", f"{T}/etc/runit/runsvdir/default/auxo-installer"]),
             Cmd(["ln", "-sfn", "/etc/sv/agetty-tty1", f"{T}/etc/runit/runsvdir/default/agetty-tty1"], soft=True),
             # the live session's desktop files in /etc/skel (Void's own skel has only shell dotfiles):
             # your account gets the desktop you pick, set up by auxo-tweak below
             Cmd(["rm", "-rf", *[f"{T}/etc/skel/{d}" for d in LIVE_SKEL]]),
             Cmd(["sed", "-i", 's/GETTY_ARGS="--noclear -a [^"]*"/GETTY_ARGS="--noclear"/',
                  f"{T}/etc/sv/agetty-tty1/conf"], soft=True),
             Cmd(["xbps-remove", "-r", T, "-Ry", "auxo-installer"], soft=True)]
    if env.offline_drivers:
        # auxo-tweak drivers/nvidia install from it when there's no internet (auxo_core.use_offline_repo)
        acts += [Cmd(["mkdir", "-p", f"{T}{OFFLINE_REPO}"]),
                 Cmd(["mount", "--bind", OFFLINE_REPO, f"{T}{OFFLINE_REPO}"], soft=True,
                     desc="lend the ISO's NVIDIA driver to the install")]
    steps.append(Step("prepare", "Preparing the new system", acts))

    # 6 ── basic settings
    steps.append(Step("settings", "Language, keyboard and time", [
        Write(f"{T}/etc/hostname", cfg.hostname + "\n"),
        _hosts(cfg),
        _locale(cfg),
        Cmd(["ln", "-sf", f"/usr/share/zoneinfo/{cfg.timezone}", f"{T}/etc/localtime"]),
        _rc_conf(cfg),
        _environment(cfg),
        Write(f"{T}/etc/X11/xorg.conf.d/00-keyboard.conf",
              'Section "InputClass"\n    Identifier "system-keyboard"\n    MatchIsKeyboard "on"\n'
              f'    Option "XkbLayout" "{cfg.keyboard}"\nEndSection\n'),
        Write(f"{T}/etc/xdg/kxkbrc", f"[Layout]\nLayoutList={cfg.keyboard}\nUse=true\n"),
    ]))

    # 7 ── users
    acts = [_useradd(cfg),
            Cmd(chroot(T, "chpasswd", "-c", "SHA512"), input=f"{cfg.username}:{cfg.password}\n"),
            Write(f"{T}/etc/sudoers.d/10-auxo-wheel", "# written by the Auxo installer\n%wheel ALL=(ALL:ALL) ALL\n", mode=0o440)]
    if cfg.root_password:
        acts.append(Cmd(chroot(T, "chpasswd", "-c", "SHA512"), input=f"root:{cfg.root_password}\n"))
    else:
        # the live system's root password ("voidlinux") was copied over: locking root is required
        acts.append(Cmd(chroot(T, "passwd", "-l", "root")))
    steps.append(Step("users", f"Creating {cfg.username}", acts))

    # 8 ── Auxo: the same commands the user can run later
    u = ["--user", cfg.username]
    acts = [tweak(T, "accent", cfg.accent, "--no-grub", "--no-initramfs", *u),
            tweak(T, "shell", cfg.shell, *u)]
    if cfg.birthday:
        acts.append(tweak(T, "birthday", cfg.birthday, *u))   # Axo celebrates it (auxo-occasion)
    if kernel != "linux":
        acts.append(tweak(T, "kernel", kernel, "--no-grub", "--no-initramfs"))
    acts.append(tweak(T, "desktop", desktop, "--replace", *u))
    if desktop == "hyprland" and cfg.style != "auxo":
        acts.append(tweak(T, "rice", STYLES[cfg.style][2], *u))
    if desktop == "hyprland":
        acts.append(tweak(T, "grub-theme", cfg.style))       # the boot menu matches the style (auxo-tweak maps it)
    if desktop != "none":
        acts.append(tweak(T, "bootanim", "on"))             # the Plymouth splash in your accent
    # a faster start: an initramfs made for this PC (built in step 9) and a 2 s boot menu
    acts.append(tweak(T, "fastboot", "on", "--no-initramfs", "--no-grub"))
    if "drivers" in extras:
        acts.append(tweak(T, "drivers", "--prune", "--no-initramfs"))
    if "nvidia" in extras:
        acts.append(tweak(T, "nvidia", "on"))
    for x in ("zram",):
        if x in extras:
            acts.append(tweak(T, x, "on"))
    if "firewall" in extras:
        acts.append(tweak(T, "firewall", "on"))
    if "flatpak" in extras:
        acts.append(tweak(T, "flatpak", "on"))
    if "gaming" in extras:
        acts.append(tweak(T, "gaming", "on", *u))
    if "discord" in extras:
        acts.append(tweak(T, "apps", "discord"))
    apps = (["blender"] if "blender" in extras else []) + packages
    if apps:
        # soft: one package missing from the mirror shouldn't stop the install
        acts.append(Cmd(chroot(T, "xbps-install", "-Sy", *dict.fromkeys(apps)), soft=True, desc="apps"))
    # (5.10.1: no welcome window at the first login: it's in the app menu as Welcome to Auxo)
    acts.append(Cmd(chroot(T, "chown", "-R", f"{cfg.username}:{cfg.username}", f"/home/{cfg.username}"), soft=True))
    if env.offline_drivers:
        acts.append(Cmd(["umount", f"{T}{OFFLINE_REPO}"], soft=True))
    steps.append(Step("auxo", "Setting up your desktop", acts, weight=8))
    if vpn:
        steps.append(Step("vpn", "Setting up the VPN", [_vpn(cfg, T)]))

    # 9 ── boot
    acts = [_crypt(layout)] if encrypt else []
    acts += [Cmd(chroot(T, "dracut", "--regenerate-all", "--force"))]
    if env.efi:
        tgt = "i386-efi" if env.efi_bits == 32 else "x86_64-efi"
        acts += [Cmd(chroot(T, "grub-install", f"--target={tgt}", "--efi-directory=/boot/efi",
                            "--bootloader-id=Auxo", "--recheck")),
                 # a fallback copy for firmware that forgets boot entries
                 Cmd(chroot(T, "grub-install", f"--target={tgt}", "--efi-directory=/boot/efi",
                            "--removable", "--recheck"), soft=True)]
    else:
        acts.append(_bios_disk(cfg))
    acts.append(Cmd(chroot(T, "grub-mkconfig", "-o", "/boot/grub/grub.cfg")))
    steps.append(Step("boot", "Installing the boot loader", acts, weight=3))

    # 10 ── snapshots last, so the first one is the finished system
    if "snapshots" in extras:
        steps.append(Step("snapshots", "Taking the first snapshot", [
            tweak(T, "snapshots", "on", "--no-now", "--no-grub", "--description", "Fresh Auxo install"),
            Cmd(chroot(T, "grub-mkconfig", "-o", "/boot/grub/grub.cfg"), soft=True),
        ]))

    # 11 ── finish
    steps.append(Step("finish", "Finishing up", [
        Cmd(["cp", "/tmp/auxo-install.log", f"{T}/var/log/auxo-install.log"], soft=True),
        Cmd(["sync"]),
        Cmd(["umount", "-R", T], soft=True),
        *([Cmd(["cryptsetup", "close", CRYPT_NAME], soft=True)] if encrypt else []),
    ]))
    return steps, notes


def describe(cfg, env):
    """Human summary lines for the review screen."""
    if cfg.mode == "erase":
        disk = f"ERASE {cfg.disk} — everything on it is deleted"
    else:
        disk = f"{cfg.root_part} as /" + (f", {cfg.efi_part} as EFI" if env.efi else "")
    if cfg.encrypt and cfg.mode == "erase":
        disk += " · encrypted (a password at every start)"
    return [("Disk", disk), ("Filesystem", cfg.filesystem), ("Desktop", cfg.desktop + (f" ({STYLES[cfg.style][0]} style)"
                                                                  if cfg.desktop == "hyprland" else "")), ("Accent", cfg.accent),
            ("Kernel", cfg.kernel), ("Shell", cfg.shell), ("User", f"{cfg.username} ({cfg.fullname or '-'})"),
            ("Computer", cfg.hostname), ("Keyboard", cfg.keyboard), ("Language", cfg.locale),
            ("Time zone", cfg.timezone), ("Extras", ", ".join(cfg.extras) or "none"),
            ("Boot", "UEFI" if env.efi else "BIOS (legacy)")]


def rsync_percent(line):
    """'  1,234,567  45%   12.3MB/s ...' → 45 (rsync --info=progress2)."""
    m = re.search(r"\s(\d{1,3})%\s", " " + line + " ")
    return int(m.group(1)) if m else None
