"""What the user picked, plus validation. Pure Python, no system access."""
import re
from dataclasses import dataclass, field, asdict

USERNAME_RE = re.compile(r"^[a-z_][a-z0-9_-]{0,31}$")
HOSTNAME_RE = re.compile(r"^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?$")
RESERVED_USERS = {"root", "bin", "daemon", "nobody", "anon", "_greeter", "sys", "adm"}

FILESYSTEMS = {
    "btrfs": "btrfs — compressed, with bootable snapshots (recommended)",
    "ext4": "ext4 — simple and proven",
    "xfs": "xfs — fast with big files",
}

# keyboard layout (XKB name) → console keymap name where it differs
CONSOLE_KEYMAP = {"gb": "uk", "latam": "la-latin1", "br": "br-abnt2", "ch": "de_CH-latin1",
                  "pt": "pt-latin1", "cz": "cz-qwertz"}
KEYBOARDS = [
    ("us", "English (US)"), ("gb", "English (UK)"), ("ca", "Canadian (French)"), ("de", "German"),
    ("fr", "French"), ("es", "Spanish"), ("latam", "Spanish (Latin American)"), ("it", "Italian"),
    ("pt", "Portuguese"), ("br", "Portuguese (Brazil)"), ("nl", "Dutch"), ("be", "Belgian"),
    ("ch", "Swiss German"), ("se", "Swedish"), ("no", "Norwegian"), ("dk", "Danish"),
    ("fi", "Finnish"), ("pl", "Polish"), ("cz", "Czech"), ("hu", "Hungarian"), ("ro", "Romanian"),
    ("tr", "Turkish"), ("gr", "Greek"), ("ru", "Russian"), ("ua", "Ukrainian"), ("jp", "Japanese"),
    ("kr", "Korean"), ("il", "Hebrew"), ("ara", "Arabic"), ("in", "Indian"),
]
# English names only: the Linux console can't draw CJK, Cyrillic etc. in its default font
LOCALES = [
    ("en_US.UTF-8", "English (United States)"), ("en_GB.UTF-8", "English (United Kingdom)"),
    ("en_CA.UTF-8", "English (Canada)"), ("en_AU.UTF-8", "English (Australia)"),
    ("de_DE.UTF-8", "German"), ("fr_FR.UTF-8", "French"), ("fr_CA.UTF-8", "French (Canada)"),
    ("es_ES.UTF-8", "Spanish (Spain)"), ("es_MX.UTF-8", "Spanish (Mexico)"), ("it_IT.UTF-8", "Italian"),
    ("pt_PT.UTF-8", "Portuguese"), ("pt_BR.UTF-8", "Portuguese (Brazil)"), ("nl_NL.UTF-8", "Dutch"),
    ("sv_SE.UTF-8", "Swedish"), ("nb_NO.UTF-8", "Norwegian"), ("da_DK.UTF-8", "Danish"),
    ("fi_FI.UTF-8", "Finnish"), ("pl_PL.UTF-8", "Polish"), ("cs_CZ.UTF-8", "Czech"),
    ("hu_HU.UTF-8", "Hungarian"), ("ro_RO.UTF-8", "Romanian"), ("tr_TR.UTF-8", "Turkish"),
    ("el_GR.UTF-8", "Greek"), ("ru_RU.UTF-8", "Russian"), ("uk_UA.UTF-8", "Ukrainian"),
    ("ja_JP.UTF-8", "Japanese"), ("ko_KR.UTF-8", "Korean"), ("zh_CN.UTF-8", "Chinese (Simplified)"),
    ("zh_TW.UTF-8", "Chinese (Traditional)"), ("he_IL.UTF-8", "Hebrew"), ("ar_EG.UTF-8", "Arabic"),
    ("hi_IN.UTF-8", "Hindi"),
]
EXTRAS = {
    "snapshots": "Bootable btrfs snapshots before every update",
    "zram": "Compressed RAM swap (zram)",
    "drivers": "Install the right GPU driver (NVIDIA, AMD, Intel)",
    "firewall": "Firewall: block incoming connections",
    "flatpak": "Flatpak + Flathub app store",
    "gaming": "Steam + gaming tools (GameMode, MangoHud, gamescope)",
    "discord": "Discord with Vencord (Vesktop, from Flathub)",
    "blender": "Blender: 3D modelling, animation and rendering",
    "nvidia": "NVIDIA's own driver even if the GPU isn't detected (otherwise: automatic)",
}
# extras that download (skipped when the install is offline)
ONLINE_EXTRAS = {"flatpak", "gaming", "discord", "blender", "nvidia"}
VPNS = {"": "No VPN", "mullvad": "Mullvad (account number)",
        "file": "Proton VPN or any WireGuard / OpenVPN file"}
MULLVAD_RE = re.compile(r"^\d{16}$")
PACKAGE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9+._-]{0,63}$")
# the apps the text installer offers (any other package is a search away)
APPS = [
    ("gimp", "GIMP: photo editing"),
    ("krita", "Krita: digital painting"), ("inkscape", "Inkscape: vector drawing"),
    ("kdenlive", "Kdenlive: video editing"), ("obs", "OBS Studio: recording and streaming"),
    ("audacity", "Audacity: audio editing"), ("darktable", "darktable: RAW photos"),
    ("godot", "Godot: game engine"), ("libreoffice", "LibreOffice: documents, sheets, slides"),
    ("thunderbird", "Thunderbird: email"), ("keepassxc", "KeePassXC: passwords"),
    ("vlc", "VLC: plays everything"), ("mpv", "mpv: minimal video player"),
    ("chromium", "Chromium: a second browser"), ("telegram-desktop", "Telegram"),
    ("vscode", "Code - OSS: code editor"), ("neovim", "Neovim: terminal editor"),
    ("base-devel", "Compilers and build tools"), ("podman", "Podman: containers"),
    ("qbittorrent", "qBittorrent: torrents"), ("btop", "btop: system monitor in the terminal"),
    ("cava", "cava: audio visualizer in the terminal"), ("gparted", "GParted: partition editor"),
]
DEFAULT_EXTRAS = ["snapshots", "zram", "drivers", "gaming", "discord"]
# Hyprland styles: the rices `auxo-tweak rice` applies on top of the Auxo Hyprland rice
# (kept in step with auxo_desktops.HYPR_STYLES; tests/test-installer.py checks)
STYLES = {"auxo": ("Auxo", "A floating bar you build yourself and a dock: AUXO's own look", "hyprland"),
          "windows": ("Windows", "A taskbar with Start in the middle, quick settings bottom right", "hyprland-win"),
          "mac": ("Mac", "A menu bar at the top and a dock that grows under the mouse", "hyprland-mac"),
          "retro": ("Retro", "A grey taskbar, a Start button and blue title bars, like 1998", "hyprland-retro"),
          "neon": ("Neon", "Cyberpunk: a flat top bar, glowing pink and cyan borders, monospaced type", "hyprland-neon"),
          "tiling": ("Tiling", "For the keyboard: a thin bar with system stats, no dock, tight square windows", "hyprland-tiling"),
          "zen": ("Zen", "Calm and dark: one small pill at the bottom, wide gaps, nothing that glows", "hyprland-zen"),
          "obsidian": ("Obsidian", "Black glass and red light: a flat panel at the bottom, square, hard red edges", "hyprland-obsidian"),
          "pixel": ("Pixel", "The pixel look over a pixel city at night: square menus, hard shadows, pixel font", "hyprland-pixel"),
          "eclipse": ("Eclipse", "Black and white only: a thin bar, a dock that hides, silver edges", "hyprland-eclipse")}


@dataclass
class InstallConfig:
    keyboard: str = "us"
    locale: str = "en_US.UTF-8"
    timezone: str = "UTC"
    disk: str = ""                 # e.g. /dev/nvme0n1 (erase mode)
    mode: str = "erase"            # erase | manual
    root_part: str = ""            # manual mode
    efi_part: str = ""             # manual mode, UEFI only
    format_efi: bool = False       # manual mode: format the EFI partition (only if it's new)
    filesystem: str = "btrfs"
    encrypt: bool = False          # erase mode: LUKS2 for everything but /boot; a password at every start
    encrypt_password: str = ""     # empty = the login password
    desktop: str = "hyprland"      # what the live session runs, so it installs offline
    style: str = "auxo"            # Hyprland only: a key of STYLES (the Auxo Shell layout)
    accent: str = "blood"
    kernel: str = "linux"
    shell: str = "zsh"
    fullname: str = ""
    username: str = ""
    password: str = ""
    root_password: str = ""        # empty = root locked, use sudo
    hostname: str = "auxo"
    extras: list = field(default_factory=lambda: list(DEFAULT_EXTRAS))
    packages: list = field(default_factory=list)   # any other packages (the text installer's app picker)
    birthday: str = ""             # MM-DD, optional: Axo celebrates it
    vpn: str = ""                  # "" | mullvad (account number) | file (a WireGuard .conf / OpenVPN .ovpn)
    vpn_account: str = ""          # Mullvad account number
    vpn_country: str = ""          # Mullvad: servers in this country (code or name; empty = a few good ones)
    vpn_file: str = ""             # file: path on the live system (a USB stick, say)
    vpn_autoconnect: bool = False  # connect at every startup

    def to_dict(self, redact=True):
        d = asdict(self)
        if redact:
            for k in ("password", "root_password", "vpn_account", "encrypt_password"):
                d[k] = "•" * 8 if d[k] else ""
        return d

    @property
    def console_keymap(self):
        return CONSOLE_KEYMAP.get(self.keyboard, self.keyboard)


def validate_user(cfg, password2=None):
    """Return a list of problems with the user page (empty list = fine)."""
    errs = []
    if not USERNAME_RE.match(cfg.username or ""):
        errs.append("Username: lowercase letters, digits, - and _, starting with a letter.")
    elif cfg.username in RESERVED_USERS:
        errs.append(f"Username '{cfg.username}' is reserved; pick another.")
    if not cfg.password:
        errs.append("Password can't be empty.")
    elif password2 is not None and cfg.password != password2:
        errs.append("The passwords don't match.")
    if not HOSTNAME_RE.match(cfg.hostname or ""):
        errs.append("Computer name: letters, digits and -, up to 63 characters.")
    if ":" in (cfg.fullname or "") or "\n" in (cfg.fullname or ""):
        errs.append("Full name can't contain ':'.")
    return errs


def validate(cfg, efi=True):
    """Everything needed before installing; returns a list of problems."""
    errs = validate_user(cfg)
    if cfg.mode == "erase" and not cfg.disk:
        errs.append("Pick a disk to install to.")
    if cfg.mode == "manual":
        if not cfg.root_part:
            errs.append("Pick the partition for Auxo (/).")
        if efi and not cfg.efi_part:
            errs.append("Pick the EFI system partition.")
        if cfg.root_part and cfg.root_part == cfg.efi_part:
            errs.append("The root and EFI partitions must be different.")
    if cfg.style not in STYLES:
        errs.append(f"Unknown style {cfg.style}.")
    if cfg.birthday and not re.match(r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$", cfg.birthday):
        errs.append("Birthday: MM-DD, like 07-14 (or leave it empty).")
    if cfg.vpn not in VPNS:
        errs.append(f"Unknown VPN {cfg.vpn}.")
    elif cfg.vpn == "mullvad" and not MULLVAD_RE.match(cfg.vpn_account.replace(" ", "")):
        errs.append("Mullvad account number: the 16 digits from mullvad.net.")
    elif cfg.vpn == "file" and not cfg.vpn_file:
        errs.append("VPN: which WireGuard or OpenVPN file?")
    bad = [p for p in cfg.packages if not PACKAGE_RE.match(str(p))]
    if bad:
        errs.append(f"Not a package name: {', '.join(map(str, bad))}.")
    if cfg.encrypt and cfg.mode != "erase":
        errs.append("Encryption needs 'Erase the whole disk' (it makes its own partitions).")
    if cfg.filesystem not in FILESYSTEMS:
        errs.append(f"Unknown filesystem {cfg.filesystem}.")
    return errs
