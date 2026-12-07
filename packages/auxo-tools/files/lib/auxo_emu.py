"""Auxo Games: emulators. Put games in ~/Games/ROMs/<system>/ and they show up in the library, with box art.

  SYSTEMS        system → name, folder, file types, emulator (and RetroArch core), box-art name, what it needs
  EMULATORS      emulator → name, its Flathub app, how to start a game with it
  roms(home)     → [Game] for every game file found
  setup(ids)     install emulators from Flathub (for you only, no password), let them see ~/Games, fetch cores
  boxart(game)   the libretro-thumbnails cover for a game (downloaded once, kept in ~/.cache/auxo/boxart)

Emulators come from Flathub, so they're the same everywhere and update with the rest of your apps. Games,
BIOS files and keys are yours to bring: Auxo never downloads them.
"""
import io
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.parse
import urllib.request
import zipfile

ROMS = "Games/ROMs"
BIOS = "Games/ROMs/bios"
RA = "org.libretro.RetroArch"
CORES_URL = "https://buildbot.libretro.com/nightly/linux/x86_64/latest/{core}_libretro.so.zip"
THUMBS_URL = "https://thumbnails.libretro.com/{system}/Named_Boxarts/{name}.png"
# the same pictures on GitHub (libretro-thumbnails), for when thumbnails.libretro.com can't be reached
THUMBS_MIRROR = "https://raw.githubusercontent.com/libretro-thumbnails/{repo}/master/Named_Boxarts/{name}.png"

# key: (name, file types, emulator, RetroArch core, libretro-thumbnails system, other folder names, what it needs)
SYSTEMS = {
    "nes": ("NES", (".nes", ".fds", ".unf"), "retroarch", "mesen",
            "Nintendo - Nintendo Entertainment System", ("famicom",), ""),
    "snes": ("Super Nintendo", (".sfc", ".smc"), "retroarch", "snes9x",
             "Nintendo - Super Nintendo Entertainment System", ("sfc", "superfamicom"), ""),
    "n64": ("Nintendo 64", (".n64", ".z64", ".v64"), "retroarch", "mupen64plus_next", "Nintendo - Nintendo 64", (), ""),
    "gb": ("Game Boy", (".gb",), "retroarch", "gambatte", "Nintendo - Game Boy", ("gameboy",), ""),
    "gbc": ("Game Boy Color", (".gbc",), "retroarch", "gambatte", "Nintendo - Game Boy Color", (), ""),
    "gba": ("Game Boy Advance", (".gba",), "retroarch", "mgba", "Nintendo - Game Boy Advance", (), ""),
    "nds": ("Nintendo DS", (".nds",), "retroarch", "melonds", "Nintendo - Nintendo DS", ("ds",), ""),
    "genesis": ("Genesis / Mega Drive", (".md", ".gen", ".smd"), "retroarch", "genesis_plus_gx",
                "Sega - Mega Drive - Genesis", ("megadrive", "md"), ""),
    "sms": ("Master System", (".sms",), "retroarch", "genesis_plus_gx", "Sega - Master System - Mark III",
            ("mastersystem",), ""),
    "psx": ("PlayStation", (".m3u", ".cue", ".chd", ".pbp"), "retroarch", "pcsx_rearmed", "Sony - PlayStation",
            ("ps1", "psone", "playstation"), "Works without a BIOS; for the best results put scph5501.bin in "
                                             "~/Games/ROMs/bios."),
    "gc": ("GameCube", (".rvz", ".iso", ".gcm", ".gcz", ".ciso"), "dolphin", "", "Nintendo - GameCube",
           ("gamecube", "ngc"), ""),
    "wii": ("Wii", (".rvz", ".wbfs", ".iso", ".wad"), "dolphin", "", "Nintendo - Wii", (), ""),
    "ps2": ("PlayStation 2", (".iso", ".chd", ".cso", ".bin"), "pcsx2", "", "Sony - PlayStation 2", (),
            "Needs your console's BIOS: put it in ~/Games/ROMs/bios and pick that folder the first time PCSX2 "
            "opens."),
    "psp": ("PSP", (".iso", ".cso", ".pbp", ".chd"), "ppsspp", "", "Sony - PlayStation Portable", (), ""),
    "3ds": ("Nintendo 3DS", (".3ds", ".cci", ".cxi", ".3dsx", ".app"), "azahar", "", "Nintendo - Nintendo 3DS", (),
            "Games need to be decrypted dumps from your own console."),
    "switch": ("Nintendo Switch", (".nsp", ".xci"), "ryujinx", "", "Nintendo - Nintendo Switch", ("nx",),
               "Needs keys and firmware from your own Switch: Ryujinx asks for them the first time it opens "
               "(File → Open Ryujinx folder → system)."),
    "ps3": ("PlayStation 3", (), "rpcs3", "", "Sony - PlayStation 3", (),
            "Needs the PS3 system software (PS3UPDAT.PUP from Sony's site): RPCS3 installs it from File → "
            "Install Firmware. Each game is a folder (with PS3_GAME inside)."),
}

# key: (name, Flathub app, what it plays, how to start a game: argv after `flatpak run APP`)
EMULATORS = {
    "retroarch": ("RetroArch", RA, "NES, SNES, N64, Game Boy, GBA, DS, Genesis, Master System, PlayStation",
                  lambda rom, core: ["-f", "-L", core, rom]),
    "dolphin": ("Dolphin", "org.DolphinEmu.dolphin-emu", "GameCube and Wii", lambda rom, core: ["-b", "-e", rom]),
    "pcsx2": ("PCSX2", "net.pcsx2.PCSX2", "PlayStation 2", lambda rom, core: ["-batch", "-fullscreen", "--", rom]),
    "ppsspp": ("PPSSPP", "org.ppsspp.PPSSPP", "PSP", lambda rom, core: ["--fullscreen", rom]),
    "azahar": ("Azahar", "org.azahar_emu.Azahar", "Nintendo 3DS", lambda rom, core: [rom]),
    "ryujinx": ("Ryujinx", "io.github.ryubing.Ryujinx", "Nintendo Switch", lambda rom, core: ["--fullscreen", rom]),
    "rpcs3": ("RPCS3", "net.rpcs3.RPCS3", "PlayStation 3", lambda rom, core: ["--no-gui", rom]),
}

# tags in file names that aren't part of a game's name: (USA), [!], (Rev 1), (Disc 1)…
_TAGS = re.compile(r"\s*[\(\[][^\)\]]*[\)\]]")
_THUMB_BAD = re.compile(r"[&*/:`<>?\\|\"]")


def roms_dir(home):
    return os.path.join(home, ROMS)


def make_folders(home):
    """~/Games/ROMs/<system> for every system, plus bios/, and a note on what goes where."""
    base = roms_dir(home)
    for key in list(SYSTEMS) + ["bios"]:
        os.makedirs(os.path.join(base, key), exist_ok=True)
    lines = ["Put your games in the folder for their system; they show up in Auxo Games by themselves.", ""]
    for key, s in SYSTEMS.items():
        lines.append(f"  {key + '/':<10} {s[0]}  ({' '.join(s[1])})" + (f"\n             {s[6]}" if s[6] else ""))
    lines += ["  bios/      BIOS files, keys and firmware from your own consoles", "",
              "Auxo never downloads games, BIOS files or keys."]
    with open(os.path.join(base, "README.txt"), "w") as f:
        f.write("\n".join(lines) + "\n")
    return base


def _system_for_folder(name):
    n = name.lower().replace(" ", "").replace("-", "").replace("_", "")
    for key, s in SYSTEMS.items():
        if n == key or n in s[5]:
            return key
    return None


def _by_extension():
    """File types that only one system uses (for games dropped straight into ~/Games/ROMs)."""
    seen = {}
    for key, s in SYSTEMS.items():
        for ext in s[1]:
            seen.setdefault(ext, []).append(key)
    return {ext: keys[0] for ext, keys in seen.items() if len(keys) == 1}


def clean_name(stem):
    """'Super Mario World (USA) [!]' → 'Super Mario World';
    'Legend of Zelda, The - A Link to the Past (USA)' → 'The Legend of Zelda: A Link to the Past'."""
    name = _TAGS.sub("", stem).strip() or stem
    head, sep, rest = name.partition(" - ")
    m = re.match(r"^(.*), (The|A|An)$", head)
    if m:
        head = f"{m.group(2)} {m.group(1)}"
    return head + (": " + rest if sep else "")


def _ps3_game(path):
    """A PS3 game folder: the EBOOT.BIN RPCS3 starts."""
    for rel in ("PS3_GAME/USRDIR/EBOOT.BIN", "USRDIR/EBOOT.BIN"):
        p = os.path.join(path, rel)
        if os.path.isfile(p):
            return p
    return None


def _files(folder, exts):
    out = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        if root.count(os.sep) - folder.count(os.sep) > 2:          # games in sub-folders, not deeper
            dirs[:] = []
        out += [os.path.join(root, f) for f in files if os.path.splitext(f)[1].lower() in exts]
    return sorted(out)


def _skip_parts(paths):
    """Multi-disc and cue/bin sets: list the .m3u (or the .cue), not every piece of it."""
    hidden = set()
    for p in paths:
        ext = os.path.splitext(p)[1].lower()
        if ext in (".m3u", ".cue"):
            try:
                for line in open(p, errors="replace"):
                    line = line.strip()
                    m = re.match(r'FILE\s+"([^"]+)"', line, re.I) if ext == ".cue" else None
                    ref = m.group(1) if m else (line if ext == ".m3u" and line and not line.startswith("#") else "")
                    if ref:
                        hidden.add(os.path.normpath(os.path.join(os.path.dirname(p), ref)))
            except OSError:
                pass
    return [p for p in paths if os.path.normpath(p) not in hidden]


def flatpak_apps():
    """Flatpak apps installed (for you or for everyone)."""
    if not shutil.which("flatpak"):
        return set()
    r = subprocess.run(["flatpak", "list", "--app", "--columns=application"], capture_output=True, text=True)
    return set(r.stdout.split()) if r.returncode == 0 else set()


def core_path(home, core):
    return os.path.join(home, ".var/app", RA, "config/retroarch/cores", f"{core}_libretro.so")


def launch_argv(home, system, rom):
    s = SYSTEMS[system]
    _n, app, _plays, args = EMULATORS[s[2]]
    return ["flatpak", "run", app] + args(rom, core_path(home, s[3]) if s[3] else "")


def ready(home, system, apps=None):
    """'' if the system's games can start, else what's missing."""
    s = SYSTEMS[system]
    name, app = EMULATORS[s[2]][0], EMULATORS[s[2]][1]
    if app not in (flatpak_apps() if apps is None else apps):
        return f"{name} isn't set up yet (Emulators tab)"
    if s[3] and not os.path.exists(core_path(home, s[3])):
        return f"RetroArch's {s[3]} core is missing (Emulators tab → Set up RetroArch)"
    return ""


def roms(home, apps=None):
    """Every game in ~/Games/ROMs, as library entries (source 'retro')."""
    from auxo_gamehub import Game
    base = roms_dir(home)
    if not os.path.isdir(base):
        return []
    out = []
    found = {}                                                     # system → [path]
    by_ext = _by_extension()
    for entry in sorted(os.listdir(base)):
        full = os.path.join(base, entry)
        if os.path.isdir(full):
            key = _system_for_folder(entry)
            if not key:
                continue
            paths = _files(full, set(SYSTEMS[key][1]))
            if key == "ps2":                                       # .bin goes with a .cue only on PS1; on PS2
                paths = [p for p in paths if not p.lower().endswith(".bin")
                         or not os.path.exists(p[:-4] + ".cue")]   # a lone .bin is the disc
            if key == "ps3":
                for d in sorted(os.listdir(full)):
                    eboot = _ps3_game(os.path.join(full, d))
                    if eboot:
                        paths.append(eboot)
            found.setdefault(key, []).extend(_skip_parts(paths))
        elif os.path.splitext(entry)[1].lower() in by_ext:
            found.setdefault(by_ext[os.path.splitext(entry)[1].lower()], []).append(full)
    cache = os.path.join(home, ".cache/auxo/boxart")
    for key, paths in found.items():
        s = SYSTEMS[key]
        for p in paths:
            if p.endswith("EBOOT.BIN"):
                game_dir = p.split("/PS3_GAME/")[0] if "/PS3_GAME/" in p else os.path.dirname(os.path.dirname(p))
                stem = os.path.basename(game_dir)
            else:
                stem = os.path.splitext(os.path.basename(p))[0]
            try:
                size = os.path.getsize(p)
            except OSError:
                size = 0
            art = os.path.join(cache, key, stem + ".png")
            out.append(Game(id=f"{key}:{os.path.relpath(p, base)}", name=clean_name(stem), source="retro",
                            system=key, system_name=s[0], emulator=EMULATORS[s[2]][0], file=p, stem=stem,
                            launch=launch_argv(home, key, p), cover=art if os.path.exists(art) else "",
                            icon="", size=size))
    return out


# ── box art ────────────────────────────────────────────────────────────────────────────────────
def boxart_names(stem):
    """The names libretro-thumbnails might use for a game file: as it is, then with the usual regions."""
    plain = clean_name(stem)
    names = [stem, plain] + [f"{plain} ({r})" for r in ("USA", "World", "Europe", "Japan", "USA, Europe")]
    return list(dict.fromkeys(_THUMB_BAD.sub("_", n) for n in names))


def boxart_urls(system, stem):
    """For each name it might have: libretro's server first, then its GitHub copy."""
    sysname = urllib.parse.quote(SYSTEMS[system][4])
    repo = urllib.parse.quote(SYSTEMS[system][4].replace(" ", "_"))
    out = []
    for n in boxart_names(stem):
        q = urllib.parse.quote(n)
        out += [THUMBS_URL.format(system=sysname, name=q), THUMBS_MIRROR.format(repo=repo, name=q)]
    return out


def boxart(home, game, fetch=None, timeout=8):
    """Download a game's cover once (or remember there isn't one). → the image's path, or ''."""
    dest = os.path.join(home, ".cache/auxo/boxart", game["system"], game["stem"] + ".png")
    miss = dest[:-4] + ".none"
    if os.path.exists(dest):
        return dest
    if os.path.exists(miss):
        return ""
    fetch = fetch or (lambda url: urllib.request.urlopen(  # nosec B310: fixed https host
        urllib.request.Request(url, headers={"User-Agent": "auxo-games"}), timeout=timeout).read())
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    down = set()                                   # a server that can't be reached isn't asked again
    for url in boxart_urls(game["system"], game["stem"]):
        host = urllib.parse.urlsplit(url).netloc
        if host in down:
            continue
        try:
            data = fetch(url)
        except urllib.error.HTTPError:             # not under this name: try the next one
            continue
        except Exception:  # noqa: BLE001          (offline, blocked, too slow)
            down.add(host)
            continue
        if data[:8] == b"\x89PNG\r\n\x1a\n":
            with open(dest, "wb") as f:
                f.write(data)
            return dest
    open(miss, "w").close()
    return ""


# ── setting up ─────────────────────────────────────────────────────────────────────────────────
def setup_steps(home, ids, have=shutil.which):
    """The commands that install these emulators and let them see your games (for the log and for tests)."""
    apps = [EMULATORS[i][1] for i in ids]
    steps = [] if have("flatpak") else [["pkexec", "auxo-tweak", "flatpak", "on"]]   # Flatpak was optional
    steps += [["flatpak", "remote-add", "--user", "--if-not-exists", "flathub",
              "https://dl.flathub.org/repo/flathub.flatpakrepo"],
             ["flatpak", "install", "--user", "-y", "--noninteractive", "flathub"] + apps]
    for app in apps:
        steps.append(["flatpak", "override", "--user", f"--filesystem={os.path.join(home, 'Games')}", app])
    return steps


def retroarch_cores():
    return sorted({s[3] for s in SYSTEMS.values() if s[3]})


def retroarch_config(home):
    """RetroArch: BIOS from ~/Games/ROMs/bios, start full screen, find controllers by themselves."""
    path = os.path.join(home, ".var/app", RA, "config/retroarch/retroarch.cfg")
    want = {"system_directory": os.path.join(home, BIOS), "video_fullscreen": "true",
            "input_autodetect_enable": "true", "pause_nonactive": "false"}
    lines = []
    try:
        lines = open(path).read().splitlines()
    except OSError:
        pass
    keys = set()
    for i, ln in enumerate(lines):
        k = ln.split("=", 1)[0].strip()
        if k in want:
            lines[i] = f'{k} = "{want[k]}"'
            keys.add(k)
    lines += [f'{k} = "{v}"' for k, v in want.items() if k not in keys]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return path


def get_core(home, core, fetch=None):
    """One RetroArch core from the libretro buildbot (a zip with the .so in it)."""
    fetch = fetch or (lambda url: urllib.request.urlopen(  # nosec B310: fixed https host
        urllib.request.Request(url, headers={"User-Agent": "auxo-games"}), timeout=60).read())
    data = fetch(CORES_URL.format(core=core))
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        want = f"{core}_libretro.so"
        if want not in z.namelist():
            raise ValueError(f"{want} isn't in the download")
        dest = core_path(home, core)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with z.open(want) as src, open(dest + ".part", "wb") as out:
            shutil.copyfileobj(src, out)
        os.replace(dest + ".part", dest)
    return dest


def setup(home, ids, log=print, run=None, fetch=None):
    """Install these emulators (Flathub, for you only), let them see ~/Games, and give RetroArch its cores."""
    run = run or (lambda argv: subprocess.run(argv).returncode)
    make_folders(home)
    for argv in setup_steps(home, ids):
        log("$ " + " ".join(argv))
        if run(argv) != 0 and argv[1] in ("install", "remote-add", "auxo-tweak"):
            raise RuntimeError(f"'{' '.join(argv[:3])}' didn't work (are you online?)")
    if "retroarch" in ids:
        retroarch_config(home)
        for core in retroarch_cores():
            if os.path.exists(core_path(home, core)):
                continue
            log(f"RetroArch: getting the {core} core")
            try:
                get_core(home, core, fetch)
            except Exception as e:  # noqa: BLE001
                log(f"  couldn't get {core}: {e} (RetroArch → Online Updater → Core Downloader has it too)")
    return True


def remove_steps(ids):
    return [["flatpak", "uninstall", "--user", "-y", "--noninteractive"] + [EMULATORS[i][1] for i in ids]]
