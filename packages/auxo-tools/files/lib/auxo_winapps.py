"""Windows programs on Auxo: double-click an .exe or .msi and it runs.

Each program gets a Wine "bottle" of its own (~/.local/share/auxo-winapps/<name>), so one program's
fixes or mess never touch another's. Installers run in a new bottle and what they install shows up in
your apps (Wine makes the menu entries); a program that doesn't install itself can be added to your
apps by Auxo, with its own icon. Games can run with GE-Proton (from Auxo Games) instead of plain Wine,
and they show up in Auxo Games' library. "Make it work better" puts in what most programs need: core
fonts, the Visual C++ runtimes and DXVK (DirectX on Vulkan), with winetricks.

  App(slug)                 one program: its bottle, its settings (app.json)
  apps(home)                every program you've added
  command(app, home)        (argv, env) that runs it
  new_app(home, exe, game)  a bottle for this .exe/.msi
  add_to_menu(app, home)    a menu entry (+ its icon from the .exe), in Auxo Games too if it's a game
  remove(app, home)
"""
import json
import os
import re
import shutil
import subprocess

ROOT = ".local/share/auxo-winapps"
FIXES = ["corefonts", "vcrun2022", "dxvk"]          # what "Make it work better" installs (winetricks)
INSTALLER = re.compile(r"(setup|install|installer|_inst|-inst)\b|\.msi$", re.I)
MENU_PREFIX = "auxo-winapp-"


def slug(name):
    s = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return s[:40] or "program"


def pretty(exe):
    """A program's name from its file: 'SteamSetup.exe' → 'Steam', 'notepad++.exe' → 'Notepad++'."""
    base = os.path.splitext(os.path.basename(exe))[0]
    base = re.sub(r"[_\-. ]*(setup|installer|install|x64|x86|win64|win32|amd64)\b.*$", "", base, flags=re.I) or base
    base = re.sub(r"[_\-.]+", " ", base).strip()
    base = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", base)   # CamelCase → words
    return base[:1].upper() + base[1:] if base else "Program"


def is_installer(exe):
    return bool(INSTALLER.search(os.path.basename(exe)))


def root(home):
    return os.path.join(home, ROOT)


class App(dict):
    """A program: {slug, name, exe (path, Windows path inside the bottle or a file on your PC), game, installer}."""

    def dir(self, home):
        return os.path.join(root(home), self["slug"])

    def prefix(self, home):
        return os.path.join(self.dir(home), "prefix")

    def save(self, home):
        os.makedirs(self.dir(home), exist_ok=True)
        with open(os.path.join(self.dir(home), "app.json"), "w") as f:
            json.dump(dict(self), f, indent=2)


def apps(home):
    out = []
    base = root(home)
    for d in sorted(os.listdir(base)) if os.path.isdir(base) else []:
        try:
            with open(os.path.join(base, d, "app.json")) as f:
                out.append(App(json.load(f)))
        except (OSError, ValueError):
            pass
    return out


def find(home, key):
    return next((a for a in apps(home) if a["slug"] == key), None)


def new_app(home, exe, game=False, name=None):
    name = name or pretty(exe)
    s, n = slug(name), 2
    while os.path.exists(os.path.join(root(home), s)):
        s, n = f"{slug(name)}-{n}", n + 1
    app = App(slug=s, name=name, exe=os.path.abspath(exe), game=bool(game), installer=is_installer(exe))
    app.save(home)
    return app


def wine():
    return shutil.which("wine") or shutil.which("wine64")


def proton(home):
    """The newest GE-Proton from Auxo Games (Steam's compatibilitytools.d), or None."""
    try:
        import auxo_gamehub as H
        for name in H.proton_installed(home):
            p = os.path.join(H.compat_dir(home), name, "proton")
            if os.access(p, os.X_OK):
                return p
    except Exception:
        pass
    return None


def env_for(app, home, base=None):
    env = dict(base if base is not None else os.environ)
    env.update(WINEPREFIX=app.prefix(home), WINEDEBUG="-all")
    return env


def command(app, home, args=(), base_env=None):
    """(argv, env) that runs the program (or its installer)."""
    exe = app["exe"]
    env = env_for(app, home, base_env)
    p = proton(home) if app.get("game") else None
    if p:                                               # games: GE-Proton, like Steam runs them
        try:
            import auxo_gamehub as H
            steam = H.steam_root(home) or os.path.join(home, ".local/share/Steam")
        except Exception:
            steam = os.path.join(home, ".local/share/Steam")
        env.update(STEAM_COMPAT_DATA_PATH=app.dir(home), STEAM_COMPAT_CLIENT_INSTALL_PATH=steam, PROTON_LOG="0")
        return [p, "run", exe, *args], env
    w = wine() or "wine"
    if exe.lower().endswith(".msi"):
        return [w, "msiexec", "/i", exe, *args], env
    return [w, exe, *args], env


def fix_command(app, home, base_env=None):
    """winetricks with the usual fixes, quietly, in this program's bottle."""
    return [shutil.which("winetricks") or "winetricks", "-q", *FIXES], env_for(app, home, base_env)


def wine_menu_entries(app, home):
    """The menu entries Wine made for this bottle while installing (they open the installed program)."""
    found = []
    for d, _subs, files in os.walk(os.path.join(home, ".local/share/applications/wine")):
        for f in files:
            if not f.endswith(".desktop"):
                continue
            p = os.path.join(d, f)
            try:
                if app.prefix(home) in open(p, errors="replace").read():
                    found.append(p)
            except OSError:
                pass
    return found


def extract_icon(exe, out_png):
    """The .exe's own icon, biggest size (icoutils: wrestool + icotool). False if it has none."""
    if not (shutil.which("wrestool") and shutil.which("icotool")) or not os.path.exists(exe):
        return False
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        ico = os.path.join(tmp, "icon.ico")
        r = subprocess.run(["wrestool", "-x", "-t", "14", exe], capture_output=True)
        if r.returncode or not r.stdout:
            return False
        with open(ico, "wb") as f:
            f.write(r.stdout)
        subprocess.run(["icotool", "-x", "-o", tmp, ico], capture_output=True)
        pngs = [os.path.join(tmp, p) for p in os.listdir(tmp) if p.endswith(".png")]
        if not pngs:
            return False
        best = max(pngs, key=lambda p: (int((re.search(r"_(\d+)x\d+x(\d+)", p) or [0, 0, 0])[1] or 0),
                                         int((re.search(r"_\d+x\d+x(\d+)", p) or [0, 0])[1] or 0)))
        os.makedirs(os.path.dirname(out_png), exist_ok=True)
        shutil.copyfile(best, out_png)
    return True


def menu_path(app, home):
    return os.path.join(home, ".local/share/applications", f"{MENU_PREFIX}{app['slug']}.desktop")


def add_to_menu(app, home):
    """A menu entry that opens it (games go in Auxo Games' library too, by their Game category)."""
    icon = f"{MENU_PREFIX}{app['slug']}"
    png = os.path.join(home, ".local/share/icons/hicolor/256x256/apps", f"{icon}.png")
    if not extract_icon(app["exe"], png):
        icon = "auxo-winapps"
    cats = "Game;" if app.get("game") else "Utility;"
    text = (f"[Desktop Entry]\nType=Application\nName={app['name']}\nComment=A Windows program (Wine, in its own bottle)\n"
            f"Exec=auxo-winapps run {app['slug']}\nIcon={icon}\nTerminal=false\nCategories={cats}\n"
            f"Keywords=windows;wine;exe;\nX-Auxo-WinApp={app['slug']}\n")
    p = menu_path(app, home)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    app["menu"] = True
    app.save(home)
    return p


def remove(app, home):
    """The program's bottle, its menu entries and its icon: gone."""
    for p in [menu_path(app, home), *wine_menu_entries(app, home),
              os.path.join(home, ".local/share/icons/hicolor/256x256/apps", f"{MENU_PREFIX}{app['slug']}.png")]:
        try:
            os.remove(p)
        except OSError:
            pass
    shutil.rmtree(app.dir(home), ignore_errors=True)
