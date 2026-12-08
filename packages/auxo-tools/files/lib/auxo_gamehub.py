"""Auxo Games: one library for Steam, Lutris, Heroic and the games installed as apps; GE-Proton;
per-game performance settings; controllers.

  library(home)                 → [Game] from every launcher found, and the emulated games (auxo_emu)
  vdf_load(text) / vdf_dump(d)  Valve's KeyValues text format (Steam's .acf / .vdf files)
  proton_installed(home), proton_releases(), proton_install(release, home, progress)
  profile_get(home, key) / profile_set(home, key, prof)  per-game: gamemode, overlay, fps cap, gamescope
  run_argv(prof, argv)          the command line a profile turns `argv` into (auxo-game-run uses it)
  steam_launch_option(home, appid, on)  put "auxo-game-run %command%" in Steam's launch options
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
                            art=steam_art_urls(appid)))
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
                   "fsr": False, "proton": ""}


def _load_cfg(home):
    try:
        data = json.load(open(os.path.join(home, CONFIG)))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def profile_get(home, key):
    cfg = _load_cfg(home)
    return {**DEFAULT_PROFILE, **cfg.get("defaults", {}), **cfg.get("games", {}).get(key, {})}


def profile_set(home, key, prof):
    cfg = _load_cfg(home)
    cfg.setdefault("games", {})[key] = {k: prof[k] for k in DEFAULT_PROFILE if k in prof}
    path = os.path.join(home, CONFIG)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(cfg, f, indent=2)
    return path


def run_argv(prof, argv, have=shutil.which):
    """The command line and extra environment for a game with this profile."""
    env = {}
    cmd = list(argv)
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


# ── GE-Proton ──────────────────────────────────────────────────────────────────────────────────
def compat_dir(home):
    root = steam_root(home) or os.path.join(home, ".local/share/Steam")
    return os.path.join(root, "compatibilitytools.d")


def proton_installed(home):
    d = compat_dir(home)
    if not os.path.isdir(d):
        return []
    return sorted((n for n in os.listdir(d) if os.path.isdir(os.path.join(d, n))), reverse=True)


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
