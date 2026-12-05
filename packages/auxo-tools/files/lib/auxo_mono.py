"""Auxo Mono: Auxo's own line icons, in one colour, your accent.

Square line ends, sharp corners, a 24-pixel grid and a faint fill, to match the pixel shell. They're
drawn here (no other icon set is copied) and written into ~/.local/share/icons/Auxo-Mono in your
accent; anything they don't cover comes from Papirus underneath.

  theme_files(accent)   → {relative path: SVG or index.theme text, or ("link", target)}
  write(home, accent, write_file, R)
"""
import os

THEME = "Auxo-Mono"
DIRS = ("scalable/apps", "scalable/places", "scalable/mimetypes", "scalable/devices", "scalable/categories")

# each glyph: SVG elements; "B" = the body (faintly filled), "L" = lines only
G = {
    "folder": [("B", "M3 6h7l2 2h9v11H3z"), ("L", "M3 10h18")],
    "folder-open": [("B", "M3 6h7l2 2h7v3"), ("B", "M3 19l3-8h16l-3 8z")],
    "home": [("B", "M4 11l8-7 8 7v9H4z"), ("L", "M10 20v-6h4v6")],
    "desktop": [("B", "M3 5h18v11H3z"), ("L", "M9 20h6M12 16v4")],
    "documents": [("B", "M3 6h7l2 2h9v11H3z"), ("L", "M8 12h8M8 15h5")],
    "download": [("B", "M3 6h7l2 2h9v11H3z"), ("L", "M12 10v6M9 13l3 3 3-3")],
    "pictures": [("B", "M3 6h7l2 2h9v11H3z"), ("L", "M7 17l3-4 2 2 2-3 3 5z")],
    "music-folder": [("B", "M3 6h7l2 2h9v11H3z"), ("L", "M11 16v-5l5-1v5"), ("B", "M9 15h2v2H9zM14 14h2v2h-2z")],
    "videos": [("B", "M3 6h7l2 2h9v11H3z"), ("B", "M10 11v6l5-3z")],
    "trash": [("B", "M6 7h12l-1 13H7z"), ("L", "M4 7h16M10 4h4M10 11v5M14 11v5")],
    "trash-full": [("B", "M6 7h12l-1 13H7z"), ("L", "M4 7h16M10 4h4"), ("B", "M9 10h6v3H9z")],
    "terminal": [("B", "M3 4h18v16H3z"), ("L", "M7 9l3 3-3 3M12 15h5")],
    "files": [("B", "M4 5h6l2 2h8v12H4z"), ("L", "M8 12h8M8 15h8")],
    "browser": [("B", "M12 3a9 9 0 1 0 0.01 0z"), ("L", "M3 12h18M12 3c-3 3-3 15 0 18M12 3c3 3 3 15 0 18")],
    "settings": [("B", "M10 3h4l1 3 3-1 2 3-2 2 0 4 2 2-2 3-3-1-1 3h-4l-1-3-3 1-2-3 2-2v-4L4 8l2-3 3 1z"),
                 ("L", "M12 10a2 2 0 1 0 .01 0z")],
    "store": [("B", "M4 8h16l-1 12H5z"), ("L", "M9 8V6a3 3 0 0 1 6 0v2")],
    "text-editor": [("B", "M5 3h10l4 4v14H5z"), ("L", "M15 3v4h4M8 11h8M8 14h8M8 17h5")],
    "text": [("B", "M5 3h10l4 4v14H5z"), ("L", "M15 3v4h4M8 12h8M8 16h6")],
    "code": [("B", "M3 4h18v16H3z"), ("L", "M9 9l-3 3 3 3M15 9l3 3-3 3M13 8l-2 8")],
    "script": [("B", "M5 3h10l4 4v14H5z"), ("L", "M15 3v4h4M9 12l-2 2 2 2M15 12l2 2-2 2")],
    "image": [("B", "M3 5h18v14H3z"), ("L", "M3 16l5-5 4 4 3-3 6 6"), ("B", "M15 8h2v2h-2z")],
    "audio": [("L", "M9 18V6l10-2v12"), ("B", "M5 16h4v4H5zM15 14h4v4h-4z")],
    "video": [("B", "M3 6h13v12H3z"), ("B", "M16 10l5-3v10l-5-3")],
    "music": [("B", "M12 3a9 9 0 1 0 .01 0z"), ("L", "M12 9a3 3 0 1 0 .01 0z"), ("L", "M12 3v3")],
    "network": [("B", "M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6z"), ("L", "M12 8v4M6 16v-4h12v4")],
    "wifi": [("L", "M3 9a13 13 0 0 1 18 0M6 12a9 9 0 0 1 12 0M9 15a4 4 0 0 1 6 0"), ("B", "M11 18h2v2h-2z")],
    "calculator": [("B", "M5 3h14v18H5z"), ("L", "M8 6h8v3H8z"), ("B", "M8 12h2v2H8zM14 12h2v2h-2zM8 16h2v2H8zM14 16h2v2h-2z")],
    "help": [("B", "M12 3a9 9 0 1 0 .01 0z"), ("L", "M9 9a3 3 0 1 1 3 3v2"), ("B", "M11 16h2v2h-2z")],
    "app": [("B", "M4 4h16v16H4z"), ("L", "M4 8h16"), ("B", "M6 5h1v1H6zM8 5h1v1H8z")],
    "disk": [("B", "M3 7h18v10H3z"), ("L", "M6 14h6"), ("B", "M16 13h2v2h-2z")],
    "usb": [("B", "M8 8h8v13H8z"), ("L", "M9 3h6v5H9z")],
    "computer": [("B", "M3 4h18v12H3z"), ("L", "M8 20h8M12 16v4")],
    "laptop": [("B", "M5 5h14v10H5z"), ("L", "M2 19h20l-2-4H4z")],
    "phone": [("B", "M7 2h10v20H7z"), ("L", "M11 18h2")],
    "printer": [("B", "M3 9h18v8H3z"), ("L", "M7 9V3h10v6M7 14h10v7H7z")],
    "camera": [("B", "M3 7h4l2-3h6l2 3h4v13H3z"), ("L", "M12 10a3 3 0 1 0 .01 0z")],
    "keyboard": [("B", "M2 6h20v12H2z"), ("L", "M7 14h10"), ("B", "M5 9h2v1H5zM9 9h2v1H9zM13 9h2v1h-2zM17 9h2v1h-2z")],
    "mouse": [("B", "M7 3h10v18H7z"), ("L", "M12 3v6M7 9h10")],
    "headphones": [("L", "M4 15v-3a8 8 0 0 1 16 0v3"), ("B", "M3 14h4v7H3zM17 14h4v7h-4z")],
    "battery": [("B", "M2 7h17v10H2z"), ("L", "M21 10v4"), ("B", "M5 10h6v4H5z")],
    "bluetooth": [("L", "M7 7l10 10-5 4V3l5 4L7 17")],
    "shutdown": [("L", "M12 3v8M7 6a8 8 0 1 0 10 0")],
    "search": [("B", "M10 3a7 7 0 1 0 .01 0z"), ("L", "M15 15l6 6")],
    "games": [("B", "M3 8h18v10H3z"), ("L", "M7 13h4M9 11v4"), ("B", "M15 11h2v2h-2zM17 13h2v2h-2z")],
    "mail": [("B", "M3 5h18v14H3z"), ("L", "M3 6l9 7 9-7")],
    "chat": [("B", "M3 4h18v12H9l-5 4v-4H3z"), ("L", "M7 9h10M7 12h6")],
    "calendar": [("B", "M3 5h18v16H3z"), ("L", "M3 9h18M8 3v4M16 3v4"), ("B", "M7 12h3v3H7z")],
    "clock": [("B", "M12 3a9 9 0 1 0 .01 0z"), ("L", "M12 7v5l3 3")],
    "package": [("B", "M3 7l9-4 9 4v10l-9 4-9-4z"), ("L", "M3 7l9 4 9-4M12 11v10")],
    "archive": [("B", "M3 4h18v5H3z"), ("B", "M4 9h16v11H4z"), ("L", "M10 13h4")],
    "pdf": [("B", "M5 3h10l4 4v14H5z"), ("L", "M15 3v4h4M8 13h2a1.5 1.5 0 0 1 0 3H8v-3zM8 16v2M13 13v5M13 13h3M13 15h2")],
    "spreadsheet": [("B", "M3 4h18v16H3z"), ("L", "M3 9h18M3 14h18M9 4v16")],
    "presentation": [("B", "M3 4h18v12H3z"), ("L", "M12 16v4M8 21l4-1 4 1"), ("B", "M7 9h4v4H7z")],
    "document": [("B", "M5 3h10l4 4v14H5z"), ("L", "M15 3v4h4M8 10h8M8 13h8M8 16h8")],
    "paint": [("L", "M14 4l6 6-9 9H5v-6z"), ("B", "M5 13l6 6H5z")],
    "monitor": [("B", "M3 4h18v14H3z"), ("L", "M6 14l3-4 3 2 3-5 3 4")],
    "lock": [("B", "M5 11h14v10H5z"), ("L", "M8 11V7a4 4 0 0 1 8 0v4M12 15v2")],
    "vpn": [("B", "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6z"), ("L", "M9 12l2 2 4-4")],
    "update": [("L", "M20 12a8 8 0 1 1-3-6.3M20 4v5h-5")],
    "chess": [("L", "M8 21h8M9 21l1-7M15 21l-1-7M8 14h8"), ("B", "M10 14l-1-4h6l-1 4zM10 7h4v3h-4zM11 4h2v3h-2z")],
    "mines": [("B", "M12 6a6 6 0 1 0 .01 0z"), ("L", "M12 2v4M12 18v4M2 12h4M18 12h4M5 5l3 3M16 16l3 3M5 19l3-3M16 8l3-3")],
    "jump": [("L", "M2 21h20M8 9c3-5 7-5 9 3"), ("B", "M3 9h5v5H3zM15 15h5v6h-5z")],
    "auxo": [("B", "M12 3l9 17H3z"), ("L", "M8 16l3-3 2 2 3-3")],
    "widgets": [("B", "M3 3h8v8H3zM13 3h8v5h-8zM13 10h8v11h-8zM3 13h8v8H3z")],
}

# freedesktop and app names → glyph
NAMES = {
    "places": {
        "folder": "folder", "inode-directory": "folder", "folder-open": "folder-open", "user-home": "home",
        "folder-home": "home", "user-desktop": "desktop", "folder-desktop": "desktop",
        "folder-documents": "documents", "folder-download": "download", "folder-downloads": "download",
        "folder-pictures": "pictures", "folder-images": "pictures", "folder-music": "music-folder",
        "folder-videos": "videos", "folder-video": "videos", "user-trash": "trash", "user-trash-full": "trash-full",
        "trash-empty": "trash", "trash-full": "trash-full", "network-workgroup": "network", "folder-remote": "network",
        "start-here": "auxo", "distributor-logo": "auxo",
    },
    "mimetypes": {
        "text-x-generic": "text", "text-plain": "text", "text-x-script": "script", "application-x-shellscript": "script",
        "text-x-python": "script", "text-x-csrc": "code", "text-html": "code", "application-json": "code",
        "image-x-generic": "image", "image-png": "image", "image-jpeg": "image", "image-svg+xml": "image",
        "audio-x-generic": "audio", "audio-mpeg": "audio", "audio-flac": "audio", "video-x-generic": "video",
        "video-mp4": "video", "package-x-generic": "package", "application-x-xbps": "package",
        "application-x-archive": "archive", "application-zip": "archive", "application-x-compressed-tar": "archive",
        "application-pdf": "pdf", "x-office-document": "document", "x-office-spreadsheet": "spreadsheet",
        "x-office-presentation": "presentation", "application-x-executable": "app", "unknown": "text",
    },
    "devices": {
        "drive-harddisk": "disk", "drive-removable-media": "usb", "media-removable": "usb", "drive-removable-media-usb": "usb",
        "computer": "computer", "computer-laptop": "laptop", "phone": "phone", "printer": "printer", "camera-photo": "camera",
        "camera-web": "camera", "input-keyboard": "keyboard", "input-mouse": "mouse", "input-gaming": "games",
        "audio-headphones": "headphones", "battery": "battery", "network-wired": "network", "network-wireless": "wifi",
        "bluetooth": "bluetooth", "video-display": "computer",
    },
    "categories": {
        "applications-games": "games", "applications-development": "code", "applications-graphics": "paint",
        "applications-internet": "browser", "applications-multimedia": "music", "applications-office": "document",
        "applications-system": "settings", "applications-utilities": "app", "applications-other": "app",
        "preferences-desktop": "settings", "preferences-system": "settings", "applications-accessories": "app",
    },
    "apps": {
        "auxo-files": "files", "system-file-manager": "files", "org.gnome.Nautilus": "files", "thunar": "files",
        "org.kde.dolphin": "files", "pcmanfm": "files", "nemo": "files",
        "utilities-terminal": "terminal", "kitty": "terminal", "foot": "terminal", "Alacritty": "terminal",
        "org.wezfurlong.wezterm": "terminal", "interstellar": "terminal", "org.gnome.Console": "terminal",
        "org.kde.konsole": "terminal", "xterm": "terminal", "auxo-tweak": "terminal",
        "web-browser": "browser", "internet-web-browser": "browser", "firefox": "browser", "org.mozilla.firefox": "browser",
        "auxo-browser": "browser", "chromium": "browser", "librewolf": "browser", "brave-browser": "browser",
        "preferences-system": "settings", "auxo-settings": "settings", "org.gnome.Settings": "settings",
        "systemsettings": "settings", "preferences-desktop": "settings",
        "auxo-store": "store", "system-software-install": "store", "org.gnome.Software": "store",
        "org.kde.discover": "store",
        "accessories-text-editor": "text-editor", "text-editor": "text-editor", "org.gnome.TextEditor": "text-editor",
        "mousepad": "text-editor", "org.kde.kate": "text-editor", "gedit": "text-editor",
        "aether": "code", "auxo-aether": "code", "code": "code", "code-oss": "code", "com.visualstudio.code": "code",
        "codium": "code", "accessories-development": "code", "nvim": "code",
        "image-viewer": "image", "org.gnome.Loupe": "image", "eog": "image", "imv": "image", "org.kde.gwenview": "image",
        "multimedia-audio-player": "music", "auxo-music": "music", "rhythmbox": "music", "spotify": "music",
        "org.gnome.Music": "music", "elisa": "music",
        "multimedia-video-player": "video", "mpv": "video", "vlc": "video", "org.gnome.Totem": "video", "celluloid": "video",
        "io.github.celluloid_player.Celluloid": "video",
        "accessories-calculator": "calculator", "org.gnome.Calculator": "calculator", "galculator": "calculator",
        "help-browser": "help", "help-contents": "help",
        "steam": "games", "applications-games": "games", "net.lutris.Lutris": "games", "lutris": "games",
        "com.heroicgameslauncher.hgl": "games", "heroic": "games",
        "auxo-jump": "jump", "auxo-mines": "mines", "auxo-chess": "chess", "gnome-chess": "chess",
        "mail-client": "mail", "internet-mail": "mail", "thunderbird": "mail", "org.mozilla.Thunderbird": "mail",
        "discord": "chat", "com.discordapp.Discord": "chat", "vesktop": "chat", "telegram": "chat",
        "org.telegram.desktop": "chat", "signal-desktop": "chat", "internet-chat": "chat",
        "org.gnome.Calendar": "calendar", "office-calendar": "calendar", "org.gnome.clocks": "clock",
        "libreoffice-writer": "document", "libreoffice-calc": "spreadsheet", "libreoffice-impress": "presentation",
        "libreoffice-startcenter": "document", "org.gnome.Evince": "pdf", "org.pwmt.zathura": "pdf", "okular": "pdf",
        "gimp": "paint", "org.gimp.GIMP": "paint", "krita": "paint", "org.kde.krita": "paint", "auxo-paint": "paint",
        "inkscape": "paint", "org.inkscape.Inkscape": "paint",
        "utilities-system-monitor": "monitor", "auxo-monitor": "monitor", "org.gnome.SystemMonitor": "monitor",
        "htop": "monitor", "btop": "monitor",
        "auxo-vpn": "vpn", "auxo-update": "update", "system-software-update": "update",
        "file-roller": "archive", "org.gnome.FileRoller": "archive", "xarchiver": "archive",
        "auxo-welcome": "auxo", "auxo-fetch": "auxo", "auxo": "auxo", "auxo-widgets": "widgets",
        "system-shutdown": "shutdown", "system-search": "search", "system-lock-screen": "lock",
        "application-x-executable": "app", "applications-other": "app", "blueman": "bluetooth",
        "org.gnome.Screenshot": "camera", "obs": "camera", "com.obsproject.Studio": "camera",
        "pavucontrol": "headphones", "org.pulseaudio.pavucontrol": "headphones",
    },
}
CONTEXT = {"apps": "Applications", "places": "Places", "mimetypes": "MimeTypes", "devices": "Devices",
           "categories": "Categories"}


def svg(glyph, accent):
    parts = []
    for kind, d in G[glyph]:
        fill = f'fill="{accent}" fill-opacity="0.16"' if kind == "B" else 'fill="none"'
        parts.append(f'<path d="{d}" {fill}/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
            f'<g stroke="{accent}" stroke-width="2" stroke-linecap="square" stroke-linejoin="miter">'
            + "".join(parts) + "</g></svg>\n")


def index_theme():
    dirs = ",".join(f"scalable/{c}" for c in CONTEXT)
    out = ("[Icon Theme]\nName=Auxo-Mono\nComment=Auxo's own one-colour line icons, in your accent (generated)\n"
           f"Inherits=Papirus-Dark,Papirus,breeze-dark,hicolor\nDirectories={dirs}\n")
    for c, ctx in CONTEXT.items():
        out += f"\n[scalable/{c}]\nSize=24\nMinSize=8\nMaxSize=512\nContext={ctx}\nType=Scalable\n"
    return out


def theme_files(accent):
    files = {"index.theme": index_theme()}
    for ctx, names in NAMES.items():
        drawn = {}
        for name, glyph in names.items():
            path = f"scalable/{ctx}/{name}.svg"
            if glyph in drawn:              # the same picture under another name: a link
                files[path] = ("link", drawn[glyph])
            else:
                files[path] = svg(glyph, accent)
                drawn[glyph] = f"{name}.svg"
    return files


def write(home, accent, write_file, R=lambda x: x):
    import shutil
    base = f"{home}/.local/share/icons/{THEME}"
    if os.path.isdir(R(base)):
        shutil.rmtree(R(base))
    for rel, val in theme_files(accent).items():
        if isinstance(val, tuple):
            dst = R(f"{base}/{rel}")
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            os.symlink(val[1], dst)
        else:
            write_file(f"{base}/{rel}", val)
    return base
