"""Auxo Games: one library for Steam, Lutris, Heroic and the games installed as apps; GE-Proton;
per-game performance settings; controllers.

  library(home)                 → [Game] from every launcher found, and the emulated games (auxo_emu)
  vdf_load(text) / vdf_dump(d)  Valve's KeyValues text format (Steam's .acf / .vdf files)
  proton_installed(home), proton_releases(), proton_install(release, home, progress)
  profile_get(home, key) / profile_set(home, key, prof)  per-game: gamemode, overlay, fps cap, gamescope
  run_argv(prof, argv)          the command line a profile turns `argv` into (auxo-game-run uses it)
  steam_launch_option(home, appid, on)  put "auxo-game-run %command%" in Steam's launch options
  hardware() / tier(hw) / suggest(hw, key)  what this PC has, and settings that make games run on it
  GAME_FIXES, tune(home, game)  known fixes (RDR2, CS2…) and the one-click "make it run on this PC"
  joysticks() / js_event(bytes)  game controllers and the Linux joystick API's events
"""
import glob
import json
import os
import re
import shutil
import sqlite3
import struct
import tarfile
import urllib.request

CONFIG = ".config/auxo/games.json"
STEAM_ROOTS = (".local/share/Steam", ".steam/steam", ".steam/root",
               ".var/app/com.valvesoftware.Steam/.local/share/Steam")
# Steam installs these like games, but they're tools
STEAM_TOOLS = re.compile(r"^(Proton|Steam Linux Runtime|Steamworks Common|SteamVR|Steam Runtime|"
                         r"Proton EasyAntiCheat|Proton BattlEye)", re.I)
GE_API = "https://api.github.com/repos/GloriousEggroll/proton-ge-custom/releases?per_page=12"


class Game(dict):
    """id, name, source (steam|lutris|heroic|app|retro), launch (argv), cover (path or ""), size (bytes), key."""

    @property
    def key(self):
        return f"{self['source']}:{self['id']}"


# ── Valve KeyValues ────────────────────────────────────────────────────────────────────────────
_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])|(//[^\n]*)')


def vdf_load(text):
    """Text KeyValues → nested dicts (keys keep their case; later duplicates win)."""
    stack, cur, key = [], {}, None
    root = cur
    for m in _TOKEN.finditer(text):
        s, brace, comment = m.groups()
        if comment:
            continue
        if brace == "{":
            new = {}
            cur[key] = new
            stack.append(cur)
            cur, key = new, None
        elif brace == "}":
            cur = stack.pop() if stack else root
            key = None
        else:
            s = s.replace('\\"', '"').replace("\\\\", "\\")
            if key is None:
                key = s
            else:
                cur[key] = s
                key = None
    return root


def vdf_dump(d, indent=0):
    out = []
    tab = "\t" * indent
    for k, v in d.items():
        ek = str(k).replace("\\", "\\\\").replace('"', '\\"')
        if isinstance(v, dict):
            out.append(f'{tab}"{ek}"\n{tab}{{\n{vdf_dump(v, indent + 1)}{tab}}}\n')
        else:
            ev = str(v).replace("\\", "\\\\").replace('"', '\\"')
            out.append(f'{tab}"{ek}"\t\t"{ev}"\n')
    return "".join(out)


def _get(d, *path):
    """Case-insensitive walk down nested KeyValues."""
    for p in path:
        if not isinstance(d, dict):
            return None
        d = next((v for k, v in d.items() if k.lower() == p.lower()), None)
    return d


# ── Steam ──────────────────────────────────────────────────────────────────────────────────────
def steam_root(home):
    for r in STEAM_ROOTS:
        p = os.path.join(home, r)
        if os.path.isdir(os.path.join(p, "steamapps")):
            return os.path.realpath(p)
    return None


def steam_libraries(root):
    libs = [root]
    try:
        data = vdf_load(open(os.path.join(root, "steamapps", "libraryfolders.vdf"), errors="replace").read())
        for v in (_get(data, "libraryfolders") or {}).values():
            path = v.get("path") if isinstance(v, dict) else v
            if path and os.path.isdir(os.path.join(path, "steamapps")) and os.path.realpath(path) not in libs:
                libs.append(os.path.realpath(path))
    except OSError:
        pass
    return libs


def steam_cover(root, appid):
    cache = os.path.join(root, "appcache", "librarycache")
    for pat in (f"{appid}_library_600x900.jpg", f"{appid}/library_600x900.jpg", f"{appid}/*/library_600x900.jpg",
                f"{appid}_header.jpg", f"{appid}/header.jpg", f"{appid}/*/header.jpg"):
        hits = glob.glob(os.path.join(cache, pat))
        if hits:
            return hits[0]
    return ""


def steam_games(home):
    root = steam_root(home)
    if not root:
        return []
    out, seen = [], set()
    for lib in steam_libraries(root):
        for acf in glob.glob(os.path.join(lib, "steamapps", "appmanifest_*.acf")):
            try:
                st = _get(vdf_load(open(acf, errors="replace").read()), "AppState") or {}
            except OSError:
                continue
            appid, name = st.get("appid"), st.get("name", "")
            if not appid or appid in seen or STEAM_TOOLS.match(name):
                continue
            seen.add(appid)
            out.append(Game(id=appid, name=name, source="steam", launch=["steam", f"steam://rungameid/{appid}"],
                            cover=steam_cover(root, appid), size=int(st.get("SizeOnDisk", 0) or 0),
                            art=steam_art_urls(appid),
                            icon=f"steam_icon_{appid}"))   # no cover yet: the icon theme's (Papirus has hundreds)
    return out


def steam_userconfigs(home):
    root = steam_root(home)
    return glob.glob(os.path.join(root, "userdata", "*", "config", "localconfig.vdf")) if root else []


def steam_launch_option(home, appid, on=True, wrapper="auxo-game-run %command%"):
    """Add (or take out) Auxo's wrapper in a Steam game's launch options, for every Steam user here.
    Steam must be closed: it rewrites this file when it quits. Returns the files changed."""
    changed = []
    for path in steam_userconfigs(home):
        text = open(path, errors="replace").read()
        data = vdf_load(text)
        store = _get(data, "UserLocalConfigStore") or data
        apps = _get(store, "Software", "Valve", "Steam")
        if apps is None:
            continue
        apps = apps.setdefault("apps", apps.get("Apps", {}))
        app = apps.setdefault(str(appid), {})
        cur = app.get("LaunchOptions", "")
        if on and "auxo-game-run" not in cur:
            app["LaunchOptions"] = (cur.replace("%command%", "").strip() + " " + wrapper).strip() if cur else wrapper
        elif not on and "auxo-game-run" in cur:
            app["LaunchOptions"] = cur.replace(wrapper, "%command%" if cur.strip() != wrapper else "").strip()
        else:
            continue
        shutil.copy2(path, path + ".auxo-bak")
        with open(path, "w") as f:
            f.write(vdf_dump(data))
        changed.append(path)
    return changed


# ── Lutris and Heroic ──────────────────────────────────────────────────────────────────────────
def lutris_games(home):
    db = os.path.join(home, ".local/share/lutris/pga.db")
    if not os.path.exists(db):
        return []
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        rows = con.execute("select id, name, slug, coalesce(installed, 0) from games").fetchall()
        con.close()
    except sqlite3.Error:
        return []
    out = []
    for gid, name, slug, installed in rows:
        if not installed:
            continue
        cover = next((p for p in (os.path.join(home, f".local/share/lutris/coverart/{slug}.jpg"),
                                  os.path.join(home, f".cache/lutris/coverart/{slug}.jpg"),
                                  os.path.join(home, f".local/share/lutris/banners/{slug}.jpg")) if os.path.exists(p)), "")
        out.append(Game(id=str(gid), name=name, source="lutris", launch=["lutris", f"lutris:rungameid/{gid}"],
                        cover=cover, size=0))
    return out


def heroic_art(base):
    """Heroic's own store lists: app name → its cover picture's address."""
    art = {}
    for f in ("legendary_library.json", "gog_library.json", "nile_library.json"):
        try:
            data = json.load(open(os.path.join(base, "store_cache", f)))
        except (OSError, ValueError):
            continue
        items = data.get("library", data.get("games", [])) if isinstance(data, dict) else data
        for g in items if isinstance(items, list) else []:
            if isinstance(g, dict):
                app = g.get("app_name") or g.get("appName")
                url = g.get("art_square") or g.get("art_cover") or g.get("art_background")
                if app and isinstance(url, str) and url.startswith("https://"):
                    art[str(app)] = url
    return art


def heroic_games(home):
    out = []
    base = os.path.join(home, ".config/heroic")
    art = heroic_art(base)
    for runner, path in (("legendary", "legendaryConfig/legendary/installed.json"), ("gog", "gog_store/installed.json"),
                         ("nile", "nile_config/nile/installed.json")):
        try:
            data = json.load(open(os.path.join(base, path)))
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and "installed" in data:
            items = data["installed"]
        elif isinstance(data, dict):
            items = list(data.values())
        else:
            items = data
        for g in items:
            if not isinstance(g, dict):
                continue
            app = g.get("app_name") or g.get("appName") or g.get("id")
            name = g.get("title") or g.get("app_title") or app
            if app:
                out.append(Game(id=str(app), name=name, source="heroic",
                                launch=["xdg-open", f"heroic://launch/{runner}/{app}"], cover="",
                                size=int(g.get("install_size", 0) or 0),
                                art=[art[str(app)]] if str(app) in art else []))
    return out


# ── games installed as apps (their menu entries say Game) ──────────────────────────────────────
LAUNCHERS = re.compile(r"^(steam|lutris|heroic|com\.heroicgameslauncher\.hgl|net\.lutris\.Lutris|"
                       r"com\.valvesoftware\.Steam|auxo-games|auxo-playroom|auxo-jump|auxo-mines|auxo-chess|"
                       r"org\.prismlauncher|bottles|com\.usebottles\.bottles|"
                       # the emulators (their games are in the library themselves)
                       r"org\.libretro\.RetroArch|retroarch|org\.DolphinEmu|dolphin-emu|net\.pcsx2|pcsx2|org\.ppsspp|"
                       r"ppsspp|org\.azahar_emu|azahar|io\.github\.ryubing|ryujinx|net\.rpcs3|rpcs3)", re.I)


def app_games(home, dirs=None):
    dirs = dirs or [os.path.join(home, ".local/share/applications"), "/usr/share/applications",
                    "/var/lib/flatpak/exports/share/applications",
                    os.path.join(home, ".local/share/flatpak/exports/share/applications")]
    out, seen = [], set()
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.desktop"))):
            ident = os.path.basename(f)[:-8]
            if ident in seen:
                continue
            try:
                text = open(f, errors="replace").read()
            except OSError:
                continue
            entry = text.split("\n[", 1)[0]
            get = lambda k: (re.search(rf"^{k}=(.*)$", entry, re.M) or [None, ""])[1].strip()  # noqa: E731
            if "Game" not in get("Categories").split(";") or get("NoDisplay") == "true" or get("Hidden") == "true":
                continue
            if LAUNCHERS.match(ident) or "steam://rungameid" in get("Exec"):
                continue
            seen.add(ident)
            exe = re.sub(r"\s%[fFuUdDnNickvm]", "", get("Exec"))
            out.append(Game(id=ident, name=get("Name") or ident, source="app", launch=["sh", "-c", exe],
                            cover="", icon=get("Icon"), size=0))
    return out


def library(home):
    import auxo_emu
    games = steam_games(home) + lutris_games(home) + heroic_games(home) + app_games(home) + auxo_emu.roms(home)
    for g in games:
        if not g.get("cover") and g["source"] != "retro":
            g["cover"] = cover_cached(home, g)
    return sorted(games, key=lambda g: g["name"].lower())


# ── real covers for every game ─────────────────────────────────────────────────────────────────
# Steam keeps its own; Lutris and Heroic too (when they've fetched them). For the rest, the game's
# cover from Steam's store (found by its name), downloaded once into ~/.cache/auxo/covers.
STEAM_ART = ("https://shared.steamstatic.com/store_item_assets/steam/apps/{id}/library_600x900.jpg",
             "https://cdn.cloudflare.steamstatic.com/steam/apps/{id}/library_600x900.jpg")
STEAM_SEARCH = "https://store.steampowered.com/api/storesearch/?term={q}&cc=us&l=en"


def steam_art_urls(appid):
    return [u.format(id=appid) for u in STEAM_ART]


def _cover_base(home, g):
    safe = re.sub(r"[^A-Za-z0-9._-]", "_", str(g["id"]))[:120]
    return os.path.join(home, ".cache/auxo/covers", g["source"], safe)


def cover_cached(home, g):
    base = _cover_base(home, g)
    return next((base + e for e in (".jpg", ".png") if os.path.exists(base + e)), "")


def _same_name(a, b):
    n = lambda x: re.sub(r"[^a-z0-9]", "", x.lower().replace("&", "and"))  # noqa: E731
    return n(a) == n(b)


def _get_url(url, timeout=10):
    import urllib.request
    req = urllib.request.Request(url, headers={"User-Agent": "auxo-games"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # nosec B310: fixed https hosts
        return r.read()


def steam_store_match(name, fetch=_get_url):
    """A game's Steam app id from the store's search, if the store has a game by exactly that name."""
    import urllib.parse
    try:
        items = json.loads(fetch(STEAM_SEARCH.format(q=urllib.parse.quote(name)))).get("items", [])
    except Exception:  # noqa: BLE001
        return None
    return next((str(i["id"]) for i in items if isinstance(i, dict) and _same_name(i.get("name", ""), name)), None)


def fetch_cover(home, g, fetch=_get_url):
    """Download a game's real cover once (or remember there isn't one). → the image's path, or ''."""
    if g.get("cover") and os.path.exists(g["cover"]):
        return g["cover"]
    base = _cover_base(home, g)
    have = cover_cached(home, g)
    if have:
        return have
    if os.path.exists(base + ".none"):
        return ""
    os.makedirs(os.path.dirname(base), exist_ok=True)
    urls = list(g.get("art") or [])
    if not urls:
        appid = steam_store_match(g["name"], fetch)
        urls = steam_art_urls(appid) if appid else []
    for url in urls:
        try:
            data = fetch(url)
        except Exception:  # noqa: BLE001   (not there, offline: try the next one)
            continue
        ext = ".png" if data[:8] == b"\x89PNG\r\n\x1a\n" else ".jpg" if data[:3] == b"\xff\xd8\xff" else ""
        if ext:
            with open(base + ext, "wb") as f:
                f.write(data)
            return base + ext
    open(base + ".none", "w").close()
    return ""


# ── per-game settings ──────────────────────────────────────────────────────────────────────────
DEFAULT_PROFILE = {"gamemode": True, "overlay": False, "fps": 0, "gamescope": False, "width": 0, "height": 0,
                   "fsr": False, "proton": "", "calm": False, "dgpu": False, "fixes": True}


def _load_cfg(home):
    try:
        data = json.load(open(os.path.join(home, CONFIG)))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def profile_get(home, key):
    cfg = _load_cfg(home)
    # the PC-wide defaults are for PC games: emulators want their full 60 FPS, not a low-end 720p/30
    defaults = {} if key.startswith("retro:") else cfg.get("defaults", {})
    return {**DEFAULT_PROFILE, **defaults, **cfg.get("games", {}).get(key, {})}


def profile_set(home, key, prof):
    """Save a game's settings; key "defaults": every game without its own."""
    cfg = _load_cfg(home)
    clean = {k: prof[k] for k in DEFAULT_PROFILE if k in prof}
    if key == "defaults":
        cfg["defaults"] = clean
    else:
        cfg.setdefault("games", {})[key] = clean
    path = os.path.join(home, CONFIG)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
    return path


def run_argv(prof, argv, have=shutil.which, key="", hw=None):
    """The command line and extra environment for a game with this profile. With `key` (steam:APPID):
    its known fixes too; with `hw` (hardware()): the fast graphics card on a laptop that has two."""
    env = {}
    cmd = list(argv)
    fix = GAME_FIXES.get(key) if prof.get("fixes", True) else None
    if fix:
        for k, v in fix_env(fix, hw).items():
            cur = os.environ.get(k, "")
            if k == "WINEDLLOVERRIDES" and cur and v not in cur:
                v = f"{cur};{v}"                   # keep yours (mods: dinput8=n,b…) and add Auxo's
            env[k] = v
        cmd += [a for a in fix.get("args", ()) if a not in cmd]
        if hw and weak_graphics(hw) and "-w" not in cmd:
            cmd += fix.get("weak_args", [])          # built-in graphics: the game's own resolution down
    if prof.get("dgpu") and hw:
        env.update(dgpu_env(hw))
    overlay = bool(prof.get("overlay") and have("mangohud"))
    if overlay:
        env["MANGOHUD"] = "1"                      # Vulkan games (and anything Steam starts from them)
    if prof.get("fps"):
        env["DXVK_FRAME_RATE"] = str(int(prof["fps"]))                     # DXVK (Proton/Wine games)
        env["MANGOHUD_CONFIG"] = f"read_cfg,fps_limit={int(prof['fps'])}"   # everything else, via MangoHud
        if not prof.get("overlay") and have("mangohud"):
            env["MANGOHUD"] = "1"
            env["MANGOHUD_CONFIG"] += ",no_display"
    if prof.get("gamescope") and have("gamescope"):
        gs = ["gamescope", "-f"] + (["--mangoapp"] if overlay else [])   # inside gamescope: its own overlay
        if overlay:
            env.pop("MANGOHUD", None)
        if prof.get("width") and prof.get("height"):
            gs += ["-w", str(prof["width"]), "-h", str(prof["height"])]
        if prof.get("fsr"):
            gs += ["-F", "fsr"]
        if prof.get("fps"):
            gs += ["-r", str(int(prof["fps"]))]
        cmd = gs + ["--"] + cmd
    elif overlay:
        cmd = ["mangohud"] + cmd                   # OpenGL games too, not just Vulkan
    if prof.get("gamemode") and have("gamemoderun"):
        cmd = ["gamemoderun"] + cmd
    if prof.get("proton"):
        env["AUXO_PROTON"] = prof["proton"]
    return cmd, env


# ── this PC ────────────────────────────────────────────────────────────────────────────────────
GPU_VENDORS = {"0x10de": "nvidia", "0x1002": "amd", "0x8086": "intel"}
GB = 1024 ** 3


def _read(*path):
    try:
        return open(os.path.join(*path)).read().strip()
    except (OSError, UnicodeDecodeError):
        return ""


def hardware(root="/"):
    """{ram, cpus, gpus: [{vendor, driver, vram, integrated}], laptop, on_battery, hybrid} from /proc and /sys."""
    ram = 0
    for line in _read(root, "proc/meminfo").splitlines():
        if line.startswith("MemTotal:"):
            ram = int(line.split()[1]) * 1024
    gpus = []
    for card in sorted(glob.glob(os.path.join(root, "sys/class/drm/card[0-9]*"))):
        if "-" in os.path.basename(card):                  # card0-HDMI-A-1: a connector, not a GPU
            continue
        dev = os.path.join(card, "device")
        vendor = GPU_VENDORS.get(_read(dev, "vendor"))
        if not vendor:
            continue
        driver = next((ln[7:] for ln in _read(dev, "uevent").splitlines() if ln.startswith("DRIVER=")), "")
        vram = int(_read(dev, "mem_info_vram_total") or 0)
        # Intel graphics share your RAM; so do AMD's APUs (a small slice set aside, 2 GB at most)
        integrated = vendor == "intel" and driver != "xe" or vendor == "amd" and 0 < vram <= 2 * GB
        gpus.append({"vendor": vendor, "driver": driver, "vram": vram, "integrated": integrated})
    supplies = glob.glob(os.path.join(root, "sys/class/power_supply/*"))
    laptop = any(_read(p, "type") == "Battery" and _read(p, "scope") != "Device" for p in supplies)
    mains = [p for p in supplies if _read(p, "type") == "Mains"]
    on_battery = laptop and bool(mains) and not any(_read(p, "online") == "1" for p in mains)
    return {"ram": ram, "cpus": os.cpu_count() or 1, "gpus": gpus, "laptop": laptop, "on_battery": on_battery,
            "hybrid": any(g["integrated"] for g in gpus) and any(not g["integrated"] for g in gpus)}


def best_gpu(hw):
    gpus = hw.get("gpus") or [{"vendor": "", "driver": "", "vram": 0, "integrated": True}]
    return next((g for g in gpus if not g["integrated"]), gpus[0])


def weak_graphics(hw):
    """Only built-in graphics (Intel UHD/Iris, AMD APUs): the game has to run smaller to be playable."""
    return best_gpu(hw)["integrated"]


def tier(hw):
    """low (integrated graphics, under 12 GB of RAM, or an old card), mid, or high."""
    g = best_gpu(hw)
    weak = g["integrated"] or g["driver"] == "nouveau" or 0 < g["vram"] < 4 * GB
    if weak or hw["ram"] < 12 * GB:
        return "low"
    if hw["ram"] < 16 * GB or 0 < g["vram"] < 8 * GB:
        return "mid"
    return "high"


def describe(hw):
    """'Laptop · Intel graphics + NVIDIA · 8 GB RAM · low-end'"""
    names = {"nvidia": "NVIDIA", "amd": "AMD", "intel": "Intel"}
    gpus = " + ".join(names[g["vendor"]] + (" graphics" if g["integrated"] else "") for g in hw["gpus"]) or "unknown graphics"
    t = {"low": "low-end", "mid": "mid-range", "high": "fast"}[tier(hw)]
    return f"{'Laptop' if hw['laptop'] else 'Desktop'} · {gpus} · {round(hw['ram'] / GB)} GB RAM · {t}"


def dgpu_env(hw):
    """On a laptop with two graphics chips, run the game on the fast one (it's the slow one by default)."""
    if not hw.get("hybrid"):
        return {}
    g = best_gpu(hw)
    if g["vendor"] == "nvidia" and g["driver"] == "nvidia":
        return {"__NV_PRIME_RENDER_OFFLOAD": "1", "__GLX_VENDOR_LIBRARY_NAME": "nvidia",
                "__VK_LAYER_NV_optimus": "NVIDIA_only"}
    return {"DRI_PRIME": "1"}                              # Mesa (AMD, nouveau): OpenGL and Vulkan


# ── games that need help ───────────────────────────────────────────────────────────────────────
def _rdr2_settings(home, hw):
    """RDR2's own settings file: DirectX 12 on AMD (its Vulkan crashes between scenes there), Vulkan elsewhere.
    The file only exists once the game has started once."""
    api = "kSettingAPI_DX12" if best_gpu(hw)["vendor"] == "amd" else "kSettingAPI_Vulkan"
    done = []
    root = steam_root(home)
    for lib in steam_libraries(root) if root else []:
        path = os.path.join(lib, "steamapps/compatdata/1174180/pfx/drive_c/users/steamuser/Documents",
                            "Rockstar Games/Red Dead Redemption 2/Settings/system.xml")
        try:
            text = open(path, errors="replace").read()
        except OSError:
            continue
        new = re.sub(r"<API>\w+</API>", f"<API>{api}</API>", text)
        if new != text:
            shutil.copy2(path, path + ".auxo-bak")
            open(path, "w").write(new)
        done.append(path)
    return [("DirectX 12" if "DX12" in api else "Vulkan") + " picked in its settings"] if done else []


GAME_FIXES = {
    "steam:1174180": {
        "name": "Red Dead Redemption 2",
        "aliases": ["rdr2", "rdr", "red dead"],
        "proton": True,                                    # needs Proton: Auxo picks one in Steam for it
        "env": {"WINEDLLOVERRIDES": "version=n,b"},        # the Rockstar launcher stuck signing in
        "nvidia_env": {"VKD3D_DISABLE_EXTENSIONS": "VK_NV_raw_access_chains"},   # crash at start, newer drivers
        "args": ["-ignorepipelinecache"],                  # a stale shader cache: crashes and black screens
        "settings": _rdr2_settings,
        "fixes": ["the Rockstar launcher signs in", "no crash from an old shader cache",
                  "the NVIDIA start-up crash", "Proton picked for it"],
        "first": "The first start is slow: the Rockstar launcher installs itself (a few minutes, a black or "
                 "white window is normal) and asks you to sign in once. Then the game builds its shaders "
                 "for a while. Start it once, quit, and set it up here again: Auxo then picks the right graphics API in its settings.",
    },
    "steam:730": {
        "name": "Counter-Strike 2",
        "aliases": ["cs2", "cs", "counter strike", "csgo"],
        "native": True,                                    # a Linux game: no Proton
        "competitive": True,                               # wants frames over looks: no FPS cap, no gamescope
        "args": ["-nojoy"],
        "weak_args": ["-w", "1280", "-h", "720"],          # built-in graphics can't push 1080p in CS2
        # Intel's Xe graphics (Tiger Lake to Raptor Lake, Alder Lake-N): CS2 hangs the GPU mid-match
        # (VK_ERROR_DEVICE_LOST, sometimes freezing the screen); the driver waiting after each batch avoids it
        "intel_env": {"INTEL_DEBUG": "stall"},
        "fixes": ["starts without scanning for gamepads", "720p on built-in graphics",
                  "the Intel graphics crash mid-match"],
        "first": "In CS2's Video settings: every setting on its lowest, Boost Player Contrast off, Multisampling "
                 "None, and FidelityFX Super Resolution on Quality. The first few matches stutter while it builds "
                 "its shaders (Steam → Settings → Downloads: keep Shader Pre-Caching on); it smooths out after. "
                 "Play plugged in: on battery a laptop slows its graphics down. Auxo leaves the FPS uncapped.",
    },
}


def fix_env(fix, hw=None):
    env = dict(fix.get("env", {}))
    vendor = best_gpu(hw)["vendor"] if hw else ""
    if vendor == "nvidia":
        env.update(fix.get("nvidia_env", {}))
    if vendor == "intel":
        env.update({k: v for k, v in fix.get("intel_env", {}).items() if not os.environ.get(k)})
    return env


def suggest(hw, key=""):
    """Settings that make games playable on this PC. Low-end: gamescope renders at 720p and FSR sharpens it
    up to your screen, 30 FPS on built-in graphics (steady beats jumpy), the desktop calms down while you play."""
    t = tier(hw)
    fix = GAME_FIXES.get(key, {})
    prof = {**DEFAULT_PROFILE, "gamemode": True, "dgpu": bool(hw.get("hybrid")), "calm": t != "high"}
    if t == "low":
        slow = best_gpu(hw)["integrated"] or hw.get("on_battery")
        prof.update(gamescope=True, fsr=True, width=1280, height=720, fps=30 if slow else 60)
    elif t == "mid":
        prof.update(gamescope=True, fsr=True, width=1600, height=900, fps=60)
    if fix.get("competitive"):
        prof.update(gamescope=False, fsr=False, width=0, height=0, fps=0)
    return prof


def steam_set_proton(home, appid, tool):
    """Pick the Proton Steam uses for a game (Steam closed). Returns the file changed, or ""."""
    root = steam_root(home)
    path = os.path.join(root or "", "config/config.vdf")
    if not root or not os.path.exists(path):
        return ""
    data = vdf_load(open(path, errors="replace").read())
    store = _get(data, "InstallConfigStore") or data
    steam = _get(store, "Software", "Valve", "Steam")
    if steam is None:
        return ""
    steam.setdefault("CompatToolMapping", {})[str(appid)] = {"name": tool, "config": "", "priority": "250"}
    shutil.copy2(path, path + ".auxo-bak")
    with open(path, "w") as f:
        f.write(vdf_dump(data))
    return path


def tune(home, g, hw=None, steam_closed=True):
    """The one-click fix: settings for this PC, the game's known fixes, and Steam set up to use them.
    Returns (things done, a note for the first start)."""
    hw = hw or hardware()
    key = g.key if isinstance(g, Game) else g["key"]
    fix = GAME_FIXES.get(key, {})
    profile_set(home, key, suggest(hw, key))
    done = ["settings for this PC (" + {"low": "low-end", "mid": "mid-range", "high": "fast"}[tier(hw)] + ")"]
    if g.get("source") == "steam" and steam_closed:
        if steam_launch_option(home, g["id"], on=True):
            done.append("Steam starts it through Auxo")
        if fix.get("proton"):
            tools = [t for t in proton_installed(home) if t.startswith("GE-Proton")]
            tool = tools[0] if tools else "proton_experimental"
            if steam_set_proton(home, g["id"], tool):
                done.append(f"Proton: {tool.replace('proton_experimental', 'Proton Experimental')}")
    if fix.get("settings"):
        done += fix["settings"](home, hw)
    if fix:
        nvidia = best_gpu(hw)["vendor"] == "nvidia"
        weak = weak_graphics(hw)
        intel = best_gpu(hw)["vendor"] == "intel"
        done += [f for f in fix.get("fixes", []) if not f.startswith("Proton") and (nvidia or "NVIDIA" not in f)
                 and (weak or "built-in graphics" not in f) and (intel or "Intel" not in f)]
    return done, fix.get("first", "")


# ── GE-Proton ──────────────────────────────────────────────────────────────────────────────────
def compat_dir(home):
    root = steam_root(home) or os.path.join(home, ".local/share/Steam")
    return os.path.join(root, "compatibilitytools.d")


def proton_installed(home):
    d = compat_dir(home)
    if not os.path.isdir(d):
        return []
    def version(n):                                # GE-Proton10-4 after GE-Proton9-20: numbers, not letters
        return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", n)]
    return sorted((n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n))), key=version, reverse=True)


def proton_releases(timeout=10):
    """[{name, url, size, sha512_url}] newest first (GitHub)."""
    req = urllib.request.Request(GE_API, headers={"Accept": "application/vnd.github+json", "User-Agent": "auxo-games"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = json.load(r)
    out = []
    for rel in data:
        tar = next((a for a in rel.get("assets", []) if a["name"].endswith(".tar.gz")), None)
        sha = next((a for a in rel.get("assets", []) if a["name"].endswith(".sha512sum")), None)
        if tar:
            out.append({"name": rel["tag_name"], "url": tar["browser_download_url"], "size": tar.get("size", 0),
                        "sha512_url": sha["browser_download_url"] if sha else "", "date": rel.get("published_at", "")[:10]})
    return out


def proton_install(rel, home, progress=lambda done, total: None):
    """Download a GE-Proton release into Steam's compatibilitytools.d, check its SHA-512 and unpack it."""
    import hashlib
    import tempfile
    d = compat_dir(home)
    os.makedirs(d, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".tar.gz", dir=d)
    h = hashlib.sha512()
    try:
        req = urllib.request.Request(rel["url"], headers={"User-Agent": "auxo-games"})
        with urllib.request.urlopen(req, timeout=30) as r:
            total = int(r.headers.get("Content-Length", rel.get("size", 0)) or 0)
            done = 0
            while True:
                chunk = r.read(1 << 20)
                if not chunk:
                    break
                tmp.write(chunk)
                h.update(chunk)
                done += len(chunk)
                progress(done, total)
        tmp.close()
        if rel.get("sha512_url"):
            req = urllib.request.Request(rel["sha512_url"], headers={"User-Agent": "auxo-games"})
            with urllib.request.urlopen(req, timeout=15) as r:
                want = r.read().decode().split()[0].lower()
            if want != h.hexdigest():
                raise ValueError("the download doesn't match its checksum")
        with tarfile.open(tmp.name) as tf:
            for m in tf.getmembers():                                  # stay inside compatibilitytools.d
                target = os.path.realpath(os.path.join(d, m.name))
                if not target.startswith(os.path.realpath(d) + os.sep):
                    raise ValueError(f"unsafe path in the archive: {m.name}")
            tf.extractall(d, filter="tar") if hasattr(tarfile, "data_filter") else tf.extractall(d)  # nosec B202: every member checked above
        return os.path.join(d, rel["name"])
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def proton_remove(home, name):
    """Remove one version, and only ever a folder directly inside compatibilitytools.d."""
    base = os.path.realpath(compat_dir(home))
    name = os.path.basename(name.rstrip("/"))
    path = os.path.realpath(os.path.join(base, name))
    if name in ("", ".", "..") or os.path.dirname(path) != base or not os.path.isdir(path) or os.path.islink(
            os.path.join(base, name)):
        return False
    shutil.rmtree(path)
    return True


# ── controllers ────────────────────────────────────────────────────────────────────────────────
JS_FMT = "IhBB"                           # struct js_event: time (ms), value, type, number
JS_SIZE = struct.calcsize(JS_FMT)
JS_BUTTON, JS_AXIS, JS_INIT = 0x01, 0x02, 0x80


def js_event(data):
    """(type, number, value, init) from one 8-byte joystick event."""
    _t, value, typ, number = struct.unpack(JS_FMT, data[:JS_SIZE])
    return ("button" if typ & JS_BUTTON else "axis" if typ & JS_AXIS else "?"), number, value, bool(typ & JS_INIT)


def joysticks(devices="/proc/bus/input/devices"):
    """[{name, js: /dev/input/jsN}] from the kernel's input device list."""
    out = []
    try:
        blocks = open(devices).read().split("\n\n")
    except OSError:
        return out
    for b in blocks:
        name = re.search(r'^N: Name="(.*)"', b, re.M)
        js = re.search(r"\b(js\d+)\b", b)
        if name and js:
            out.append({"name": name.group(1), "js": f"/dev/input/{js.group(1)}"})
    return out


def human_size(n):
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024
    return ""
