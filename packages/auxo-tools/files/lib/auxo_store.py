"""Auxo App Store backend: Void packages (xbps) and Flathub apps (flatpak), behind one list.

Every app is a dict: {id, name, summary, source: "void"|"flathub"|"auxo", installed, icon}.
id is the package name (void), the Flathub app ID (flathub), or an auxo-tweak command (auxo).
Commands run through `runner` so tests can fake them."""
import os
import re
import shutil
import subprocess
import time

# Hand-picked apps for the Discover page. Void names checked against Void's package list;
# apps Void doesn't ship (or can't: Discord is restricted) come from Flathub (each ID checked against
# github.com/flathub/<id>). Search finds every other Flathub app too.
CATALOG = [
    ("Popular", [
        ("firefox", "void", "Firefox", "The web browser that puts privacy first", "firefox"),
        ("dev.vencord.Vesktop", "flathub", "Discord (Vencord)",
         "Discord with Vencord: themes, plugins, screen sharing that works", "dev.vencord.Vesktop"),
        ("gaming on", "auxo", "Steam", "Valve's game store, with Proton for Windows games (+ GameMode, MangoHud)",
         "steam"),
        ("com.spotify.Client", "flathub", "Spotify", "Music and podcasts", "spotify"),
        ("obs", "void", "OBS Studio", "Record and stream your screen", "com.obsproject.Studio"),
        ("aether on", "auxo", "Aether", "A fast IDE by Auxo's maker. Axo helps with your build errors", "auxo-aether"),
        ("vscode", "void", "Code - OSS", "VS Code, built from the open-source code", "code-oss"),
    ]),
    ("Games", [
        ("org.vinegarhq.Sober", "flathub", "Sober", "Roblox on Linux: play Roblox games (not made by Roblox)",
         "org.vinegarhq.Sober"),
        ("org.prismlauncher.PrismLauncher", "flathub", "Prism Launcher", "Minecraft: Java and modpacks, many instances",
         "org.prismlauncher.PrismLauncher"),
        ("lutris", "void", "Lutris", "One library for games from every store", "lutris"),
        ("com.heroicgameslauncher.hgl", "flathub", "Heroic", "Epic, GOG and Amazon games on Linux",
         "com.heroicgameslauncher.hgl"),
        ("com.usebottles.bottles", "flathub", "Bottles", "Run Windows apps and games with Wine",
         "com.usebottles.bottles"),
        ("net.davidotek.pupgui2", "flathub", "ProtonUp-Qt", "Install Proton-GE and other Proton builds",
         "net.davidotek.pupgui2"),
        ("gamescope", "void", "gamescope", "Valve's gaming compositor: scaling, FPS limits, HDR", "input-gaming"),
        ("org.vinegarhq.Vinegar", "flathub", "Vinegar", "Roblox Studio on Linux: make Roblox games",
         "org.vinegarhq.Vinegar"),
        ("io.mrarm.mcpelauncher", "flathub", "Minecraft Bedrock Launcher", "Minecraft Bedrock (you need to own it on Android)",
         "io.mrarm.mcpelauncher"),
        ("com.atlauncher.ATLauncher", "flathub", "ATLauncher", "Minecraft modpacks in one click",
         "com.atlauncher.ATLauncher"),
        ("org.luanti.luanti", "flathub", "Luanti", "A free voxel game and game engine (formerly Minetest)",
         "org.luanti.luanti"),
        ("io.itch.itch", "flathub", "itch", "Indie games from itch.io", "io.itch.itch"),
        ("com.github.Matoking.protontricks", "flathub", "Protontricks", "Winetricks for Steam's Proton games",
         "com.github.Matoking.protontricks"),
        ("com.moonlight_stream.Moonlight", "flathub", "Moonlight", "Stream games from your gaming PC",
         "com.moonlight_stream.Moonlight"),
        ("com.parsecgaming.parsec", "flathub", "Parsec", "Play on another PC remotely, or together",
         "com.parsecgaming.parsec"),
        ("org.libretro.RetroArch", "flathub", "RetroArch", "Classic consoles in one emulator",
         "org.libretro.RetroArch"),
        ("net.supertuxkart.SuperTuxKart", "flathub", "SuperTuxKart", "Free kart racing",
         "net.supertuxkart.SuperTuxKart"),
        ("net.veloren.airshipper", "flathub", "Veloren", "An open-world voxel RPG, online with friends",
         "net.veloren.airshipper"),
        ("org.openttd.OpenTTD", "flathub", "OpenTTD", "Build a transport empire", "org.openttd.OpenTTD"),
    ]),
    ("Browsers", [
        ("com.google.Chrome", "flathub", "Google Chrome", "Google's web browser", "com.google.Chrome"),
        ("com.brave.Browser", "flathub", "Brave", "A fast browser that blocks ads and trackers", "com.brave.Browser"),
        ("app.zen_browser.zen", "flathub", "Zen", "A calm, Firefox-based browser with vertical tabs",
         "app.zen_browser.zen"),
        ("io.gitlab.librewolf-community", "flathub", "LibreWolf", "Firefox, tuned for privacy",
         "io.gitlab.librewolf-community"),
        ("one.ablaze.floorp", "flathub", "Floorp", "A Firefox-based browser with lots of options", "one.ablaze.floorp"),
        ("org.chromium.Chromium", "flathub", "Chromium", "The open-source browser behind Chrome",
         "org.chromium.Chromium"),
        ("io.github.ungoogled_software.ungoogled_chromium", "flathub", "ungoogled-chromium", "Chromium without Google",
         "io.github.ungoogled_software.ungoogled_chromium"),
        ("com.microsoft.Edge", "flathub", "Microsoft Edge", "Microsoft's web browser", "com.microsoft.Edge"),
        ("com.vivaldi.Vivaldi", "flathub", "Vivaldi", "A browser you can change every part of", "com.vivaldi.Vivaldi"),
        ("com.opera.Opera", "flathub", "Opera", "A browser with a built-in VPN and sidebar apps", "com.opera.Opera"),
        ("org.torproject.torbrowser-launcher", "flathub", "Tor Browser", "Browse anonymously over Tor",
         "org.torproject.torbrowser-launcher"),
    ]),
    ("Create", [
        ("gimp", "void", "GIMP", "Edit photos and images", "gimp"),
        ("krita", "void", "Krita", "Digital painting and drawing", "krita"),
        ("inkscape", "void", "Inkscape", "Vector graphics: logos, icons, illustrations", "inkscape"),
        ("blender", "void", "Blender", "3D modelling, animation and rendering", "blender"),
        ("kdenlive", "void", "Kdenlive", "Video editing", "kdenlive"),
        ("audacity", "void", "Audacity", "Record and edit audio", "audacity"),
        ("godot", "void", "Godot", "Make 2D and 3D games", "godot"),
        ("darktable", "void", "darktable", "Photo workflow and RAW editing", "darktable"),
        ("com.github.PintaProject.Pinta", "flathub", "Pinta", "Simple image editing, like Paint.NET",
         "com.github.PintaProject.Pinta"),
        ("com.orama_interactive.Pixelorama", "flathub", "Pixelorama", "Pixel art and sprite animation",
         "com.orama_interactive.Pixelorama"),
        ("com.github.libresprite.LibreSprite", "flathub", "LibreSprite", "Animated sprites and pixel art",
         "com.github.libresprite.LibreSprite"),
        ("org.upscayl.Upscayl", "flathub", "Upscayl", "Make small images bigger and sharper with AI",
         "org.upscayl.Upscayl"),
        ("io.gitlab.theevilskeleton.Upscaler", "flathub", "Upscaler", "Upscale images, simply",
         "io.gitlab.theevilskeleton.Upscaler"),
        ("org.shotcut.Shotcut", "flathub", "Shotcut", "Video editing", "org.shotcut.Shotcut"),
        ("org.openshot.OpenShot", "flathub", "OpenShot", "Easy video editing", "org.openshot.OpenShot"),
        ("org.synfig.SynfigStudio", "flathub", "Synfig Studio", "2D animation", "org.synfig.SynfigStudio"),
        ("io.lmms.LMMS", "flathub", "LMMS", "Make music: beats, synths and samples", "io.lmms.LMMS"),
        ("org.ardour.Ardour", "flathub", "Ardour", "Record, mix and master audio", "org.ardour.Ardour"),
        ("org.freecad.FreeCAD", "flathub", "FreeCAD", "3D CAD for making real things", "org.freecad.FreeCAD"),
        ("com.ultimaker.cura", "flathub", "UltiMaker Cura", "Get 3D models ready for your 3D printer",
         "com.ultimaker.cura"),
    ]),
    ("Work", [
        ("libreoffice", "void", "LibreOffice", "Documents, spreadsheets and presentations", "libreoffice-startcenter"),
        ("thunderbird", "void", "Thunderbird", "Email and calendar", "thunderbird"),
        ("md.obsidian.Obsidian", "flathub", "Obsidian", "Notes that link together", "md.obsidian.Obsidian"),
        ("dev.zed.Zed", "flathub", "Zed", "A fast code editor", "dev.zed.Zed"),
        ("keepassxc", "void", "KeePassXC", "A password manager that stays on your PC", "keepassxc"),
        ("okular", "void", "Okular", "PDFs and documents", "okular"),
        ("xournalpp", "void", "Xournal++", "Handwritten notes and PDF annotation", "xournalpp"),
        ("org.onlyoffice.desktopeditors", "flathub", "ONLYOFFICE", "Office documents that look like Microsoft Office",
         "org.onlyoffice.desktopeditors"),
        ("com.visualstudio.code", "flathub", "Visual Studio Code", "Microsoft's code editor, with its extension store",
         "com.visualstudio.code"),
        ("com.jetbrains.IntelliJ-IDEA-Community", "flathub", "IntelliJ IDEA Community", "Java and Kotlin IDE",
         "com.jetbrains.IntelliJ-IDEA-Community"),
        ("com.jetbrains.PyCharm-Community", "flathub", "PyCharm Community", "Python IDE",
         "com.jetbrains.PyCharm-Community"),
        ("io.github.shiftey.Desktop", "flathub", "GitHub Desktop", "GitHub in a window: commit, push, pull requests",
         "io.github.shiftey.Desktop"),
        ("com.getpostman.Postman", "flathub", "Postman", "Build and test APIs", "com.getpostman.Postman"),
        ("rest.insomnia.Insomnia", "flathub", "Insomnia", "Test REST and GraphQL APIs", "rest.insomnia.Insomnia"),
        ("io.podman_desktop.PodmanDesktop", "flathub", "Podman Desktop", "Containers and Kubernetes in a window",
         "io.podman_desktop.PodmanDesktop"),
        ("net.cozic.joplin_desktop", "flathub", "Joplin", "Notes and to-dos that sync", "net.cozic.joplin_desktop"),
        ("com.logseq.Logseq", "flathub", "Logseq", "Outliner notes and a knowledge graph", "com.logseq.Logseq"),
        ("com.bitwarden.desktop", "flathub", "Bitwarden", "Passwords on all your devices", "com.bitwarden.desktop"),
        ("com.github.johnfactotum.Foliate", "flathub", "Foliate", "Read e-books", "com.github.johnfactotum.Foliate"),
        ("com.slack.Slack", "flathub", "Slack", "Team chat", "com.slack.Slack"),
        ("us.zoom.Zoom", "flathub", "Zoom", "Video meetings", "us.zoom.Zoom"),
        ("com.jeffser.Alpaca", "flathub", "Alpaca", "Chat with AI models that run on your PC", "com.jeffser.Alpaca"),
    ]),
    ("Chat & media", [
        ("telegram-desktop", "void", "Telegram", "Messages and channels", "telegram"),
        ("org.signal.Signal", "flathub", "Signal", "Private messages and calls", "org.signal.Signal"),
        ("element-desktop", "void", "Element", "Matrix chat", "element"),
        ("vlc", "void", "VLC", "Plays almost any video or music file", "vlc"),
        ("mpv", "void", "mpv", "A minimal, fast video player", "mpv"),
        ("strawberry", "void", "Strawberry", "Music player for your collection", "strawberry"),
        ("com.discordapp.Discord", "flathub", "Discord", "Discord's own app (Auxo installs Discord with Vencord)",
         "discord"),
        ("app.ytmdesktop.ytmdesktop", "flathub", "YouTube Music Desktop", "YouTube Music in its own window",
         "app.ytmdesktop.ytmdesktop"),
        ("io.freetubeapp.FreeTube", "flathub", "FreeTube", "YouTube without ads or tracking",
         "io.freetubeapp.FreeTube"),
        ("org.nickvision.tubeconverter", "flathub", "Parabolic", "Download videos and music",
         "org.nickvision.tubeconverter"),
        ("com.stremio.Stremio", "flathub", "Stremio", "Movies and shows from your add-ons", "com.stremio.Stremio"),
        ("tv.kodi.Kodi", "flathub", "Kodi", "A media center for your TV", "tv.kodi.Kodi"),
        ("com.github.iwalton3.jellyfin-media-player", "flathub", "Jellyfin Media Player", "Watch your Jellyfin server",
         "com.github.iwalton3.jellyfin-media-player"),
        ("io.github.celluloid_player.Celluloid", "flathub", "Celluloid", "A simple video player",
         "io.github.celluloid_player.Celluloid"),
    ]),
    ("Tools", [
        ("qbittorrent", "void", "qBittorrent", "Torrent downloads", "qbittorrent"),
        ("syncthing", "void", "Syncthing", "Sync folders between your devices", "syncthing"),
        ("gparted", "void", "GParted", "Partition disks", "gparted"),
        ("virt-manager", "void", "Virtual Machines", "Run other operating systems (QEMU/KVM)", "virt-manager"),
        ("handbrake", "void", "HandBrake", "Convert videos", "fr.handbrake.ghb"),
        ("easyeffects", "void", "EasyEffects", "Equalizer and audio effects", "com.github.wwmm.easyeffects"),
        ("flameshot", "void", "Flameshot", "Screenshots with arrows and text", "flameshot"),
        ("com.github.tchx84.Flatseal", "flathub", "Flatseal", "Change what Flathub apps are allowed to do",
         "com.github.tchx84.Flatseal"),
        ("io.github.flattool.Warehouse", "flathub", "Warehouse", "Manage your Flathub apps and their data",
         "io.github.flattool.Warehouse"),
        ("it.mijorus.gearlever", "flathub", "Gear Lever", "Install and update AppImages", "it.mijorus.gearlever"),
        ("io.missioncenter.MissionCenter", "flathub", "Mission Center", "What uses your CPU, RAM, disk and GPU",
         "io.missioncenter.MissionCenter"),
        ("net.nokyan.Resources", "flathub", "Resources", "See what's using your PC", "net.nokyan.Resources"),
        ("org.localsend.localsend_app", "flathub", "LocalSend", "Send files to nearby phones and PCs, no internet",
         "org.localsend.localsend_app"),
        ("com.rustdesk.RustDesk", "flathub", "RustDesk", "Remote desktop, open source", "com.rustdesk.RustDesk"),
        ("com.anydesk.Anydesk", "flathub", "AnyDesk", "Remote desktop", "com.anydesk.Anydesk"),
        ("com.protonvpn.www", "flathub", "Proton VPN", "A free, private VPN", "com.protonvpn.www"),
        ("io.gitlab.adhami3310.Impression", "flathub", "Impression", "Write an ISO to a USB stick",
         "io.gitlab.adhami3310.Impression"),
        ("org.raspberrypi.rpi-imager", "flathub", "Raspberry Pi Imager", "Put an OS on a Raspberry Pi's SD card",
         "org.raspberrypi.rpi-imager"),
        ("com.github.qarmin.czkawka", "flathub", "Czkawka", "Find duplicate and junk files",
         "com.github.qarmin.czkawka"),
        ("org.bleachbit.BleachBit", "flathub", "BleachBit", "Free up disk space", "org.bleachbit.BleachBit"),
        ("org.wireshark.Wireshark", "flathub", "Wireshark", "Look at network traffic", "org.wireshark.Wireshark"),
    ]),
]


def _run(argv, timeout=60):
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""



# flatpak, when it isn't in a terminal, prints a line per progress update:
#   "Installing 2/3… ████▌               23%  4.1 MB/s  01:12"
_PROGRESS = re.compile(r"^(?P<what>\S.*?(?:…|\.\.\.))\s+[█▏▎▍▌▋▊▉ ]*?(?P<pct>\d{1,3})%"
                       r"(?:\s+(?P<speed>[\d.,]+\s*\S*B/s))?(?:\s+(?P<left>\d[\d:]*))?\s*$")


def progress(line):
    """{"what", "pct", "speed", "left"} from one of flatpak's progress lines, None for any other line."""
    m = _PROGRESS.match(line.strip())
    if not m:
        return None
    d = m.groupdict()
    d["pct"] = min(100, int(d["pct"]))
    return d


def progress_text(p):
    """For the status bar, after "Installing Sober…": '23% · step 1 of 2 · 4.1 MB/s · 01:12 left'."""
    parts = [f"{p['pct']}%"]
    step = re.search(r"(\d+)/(\d+)", p["what"])
    if step and step.group(2) != "1":
        parts.append(f"step {step.group(1)} of {step.group(2)}")
    if p.get("speed"):
        parts.append(p["speed"])
    if p.get("left"):
        parts.append(f"{p['left']} left")
    return " · ".join(parts)


class Store:
    def __init__(self, runner=None, have=None):
        self.run = runner or _run
        self.have = have or (lambda prog: shutil.which(prog) is not None)
        self._void_installed = None
        self._flat_installed = None

    # ── what's installed ──
    def void_installed(self, refresh=False):
        if self._void_installed is None or refresh:
            rc, out = self.run(["xbps-query", "-l"])
            names = set()
            for line in out.splitlines():
                m = re.match(r"^\S+\s+(\S+?)-[^-\s]+_\d+\s", line)
                if m:
                    names.add(m.group(1))
            self._void_installed = names
        return self._void_installed

    def flathub_ready(self):
        if not self.have("flatpak"):
            return False
        rc, out = self.run(["flatpak", "remotes", "--columns=name"])
        return rc == 0 and "flathub" in out.split()

    def refresh_appstream(self, stamp=None, max_age=86400):
        """Flathub's app list. `flatpak search` only reads a local copy, which flatpak doesn't fetch when
        Flathub is added: without this, searching Flathub finds nothing. Fetched once a day at most."""
        stamp = stamp or os.path.join(os.path.expanduser("~"), ".cache/auxo/flathub-appstream")
        try:
            if time.time() - os.path.getmtime(stamp) < max_age:
                return False
        except OSError:
            pass
        rc, _out = self.run(["flatpak", "update", "--appstream", "--noninteractive"], timeout=120)
        if rc == 0:
            os.makedirs(os.path.dirname(stamp), exist_ok=True)
            open(stamp, "w").close()
        return rc == 0

    def flat_installed(self, refresh=False):
        if self._flat_installed is None or refresh:
            ids = {}
            if self.have("flatpak"):
                rc, out = self.run(["flatpak", "list", "--app", "--columns=application,name,version"])
                for line in out.splitlines():
                    parts = line.split("\t")
                    if parts and parts[0]:
                        ids[parts[0]] = parts[1] if len(parts) > 1 else parts[0]
            self._flat_installed = ids
        return self._flat_installed

    def is_installed(self, app):
        if app["source"] == "void":
            return app["id"] in self.void_installed()
        if app["source"] == "flathub":
            return app["id"] in self.flat_installed()
        if app["source"] == "auxo" and app["id"].startswith("aether"):
            return "aether" in self.void_installed()
        if app["source"] == "auxo" and app["id"].startswith("gaming"):
            return "steam" in self.void_installed() or "com.valvesoftware.Steam" in self.flat_installed()
        return False

    def refresh(self):
        self.void_installed(refresh=True)
        self.flat_installed(refresh=True)

    # ── lists ──
    def catalog(self):
        out = []
        for cat, apps in CATALOG:
            items = []
            for pid, source, name, summary, icon in apps:
                a = {"id": pid, "source": source, "name": name, "summary": summary, "icon": icon}
                a["installed"] = self.is_installed(a)
                items.append(a)
            out.append((cat, items))
        return out

    def installed(self):
        """Your apps: Flathub apps, and Void packages that have a menu entry (not libraries)."""
        apps = [{"id": i, "source": "flathub", "name": n, "summary": i, "icon": i, "installed": True}
                for i, n in sorted(self.flat_installed().items(), key=lambda kv: kv[1].lower())]
        names = self.void_installed()
        known = {pid: (name, summary, icon) for _c, items in CATALOG for pid, src, name, summary, icon in items
                 if src == "void"}
        for pid in sorted(names & set(known)):
            n, s, i = known[pid]
            apps.append({"id": pid, "source": "void", "name": n, "summary": s, "icon": i, "installed": True})
        return apps

    def search(self, text):
        text = text.strip()
        if not text:
            return []
        results, seen = [], set()
        t = text.lower()
        # the hand-picked apps first: they're found even when Void's index or Flathub's can't be read
        for _cat, apps in self.catalog():
            for a in apps:
                if a["id"] not in seen and any(t in a[k].lower() for k in ("name", "summary", "id")):
                    seen.add(a["id"])
                    results.append(a)
        rc, out = self.run(["xbps-query", "-Rs", text])
        for line in out.splitlines():
            m = re.match(r"^\[(.)\]\s+(\S+?)-[^-\s]+_\d+\s+(.*)$", line)
            if not m:
                continue
            name = m.group(2)
            if name.endswith(("-devel", "-dbg", "-32bit", "-doc")) or name in seen:
                continue
            seen.add(name)
            results.append({"id": name, "source": "void", "name": name, "summary": m.group(3).strip(), "icon": name,
                            "installed": m.group(1) == "*"})
        if self.flathub_ready():
            self.refresh_appstream()
            rc, out = self.run(["flatpak", "search", "--columns=application,name,description", text])
            for line in out.splitlines():
                parts = line.split("\t")
                if len(parts) < 2 or "." not in parts[0] or parts[0] in seen:
                    continue
                seen.add(parts[0])
                results.append({"id": parts[0], "source": "flathub", "name": parts[1],
                                "summary": parts[2] if len(parts) > 2 else "", "icon": parts[0],
                                "installed": parts[0] in self.flat_installed()})
        picked = {pid for _c, apps in CATALOG for pid, *_ in apps}
        results.sort(key=lambda a: (a["name"].lower() != t, not a["name"].lower().startswith(t), a["id"] not in picked,
                                    a["source"] != "flathub"
                                    if " " in a["name"] else a["source"] == "flathub", a["name"].lower()))
        return results[:80]

    # ── changes: the command to run (the window runs it and shows progress) ──
    def command(self, app, action, pkexec="pkexec", tweak="auxo-tweak"):
        if app["source"] == "void":
            return ([pkexec, "xbps-install", "-Sy", app["id"]] if action == "install"
                    else [pkexec, "xbps-remove", "-Ry", app["id"]])
        if app["source"] == "flathub":
            # flatpak asks for permission itself (polkit) when it needs to
            return (["flatpak", "install", "-y", "--noninteractive", "flathub", app["id"]] if action == "install"
                    else ["flatpak", "uninstall", "-y", "--noninteractive", app["id"]])
        if app["source"] == "auxo":
            state = "on" if action == "install" else "off"
            return [pkexec, tweak, *app["id"].split()[:-1], state]
        raise ValueError(app["source"])

    @staticmethod
    def live(argv):
        """flatpak holds its output back when it isn't writing to a terminal (a 4 KB buffer, minutes on a big
        download), so the window looked stuck. stdbuf makes it hand over every line as it prints it."""
        if argv and os.path.basename(argv[0]) == "flatpak" and shutil.which("stdbuf"):
            return ["stdbuf", "-oL", "-eL", *argv]
        return argv

    def update_command(self, pkexec="pkexec"):
        return [pkexec, "auxo-update", "--yes"] if self.have("auxo-update") else [pkexec, "xbps-install", "-Suy"]

    @staticmethod
    def launch_command(app):
        if app["source"] == "flathub":
            return ["flatpak", "run", app["id"]]
        for d in (os.path.expanduser("~/.local/share/applications"), "/usr/share/applications"):
            for name in (f"{app['icon']}.desktop", f"{app['id']}.desktop"):
                if os.path.exists(os.path.join(d, name)):
                    return ["gtk-launch", name[:-8]] if shutil.which("gtk-launch") else None
        return [app["id"]] if shutil.which(app["id"]) else None
