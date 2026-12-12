"""Electron apps (Discord, Slack, Signal, VS Code…) and the system keyring.

Electron picks where it keeps passwords from the desktop's name (XDG_CURRENT_DESKTOP). It knows GNOME,
KDE, Xfce and a few others; on Hyprland, Sway or i3 it finds "no working keyring", even with GNOME
Keyring running, and Discord says so. Telling these apps to use the keyring (--password-store=
gnome-libsecret) fixes it: Auxo writes a copy of each one's menu entry with the flag into
~/.local/share/applications, which comes before the system's.

  electron_fix(home)   → the entries written or removed (auxo-keyring runs it at every login)
"""
import os
import shlex

FLAG = "--password-store=gnome-libsecret"
MARK = "X-Auxo-Keyring=true"
# Flathub apps built on Electron that keep a login or keys in the keyring
ELECTRON_FLATPAKS = ["com.discordapp.Discord", "dev.vencord.Vesktop", "com.slack.Slack", "org.signal.Signal",
                     "md.obsidian.Obsidian", "com.visualstudio.code", "im.riot.Riot", "com.bitwarden.desktop",
                     "app.ytmdesktop.ytmdesktop", "io.github.shiftey.Desktop", "com.getpostman.Postman",
                     "rest.insomnia.Insomnia", "net.cozic.joplin_desktop", "com.logseq.Logseq",
                     "io.podman_desktop.PodmanDesktop", "io.freetubeapp.FreeTube"]
EXPORTS = [".local/share/flatpak/exports/share/applications",      # yours (relative to your home)
           "/var/lib/flatpak/exports/share/applications"]


def with_flag(desktop_text, app_id):
    """The menu entry with the flag after the app ID on every Exec= line (before %U and the like)."""
    out = []
    for line in desktop_text.splitlines():
        if line.startswith("Exec=") and FLAG not in line:
            try:
                args = shlex.split(line[5:])
            except ValueError:
                out.append(line)
                continue
            if app_id in args:
                i = args.index(app_id) + 1
                args = args[:i] + [FLAG] + args[i:]
                line = "Exec=" + " ".join(a if a.startswith(("%", "@@")) else shlex.quote(a) for a in args)
        out.append(line)
        if line.strip() == "[Desktop Entry]":
            out.append(MARK)
    return "\n".join(out) + "\n"


def electron_fix(home, exports=None):
    exports = [os.path.join(home, d) for d in (exports or EXPORTS)]
    dest = os.path.join(home, ".local/share/applications")
    done = []
    for app in ELECTRON_FLATPAKS:
        mine = os.path.join(dest, f"{app}.desktop")
        src = next((os.path.join(d, f"{app}.desktop") for d in exports
                    if os.path.exists(os.path.join(d, f"{app}.desktop"))), None)
        ours = os.path.exists(mine) and MARK in open(mine, errors="replace").read()
        if os.path.exists(mine) and not ours:
            continue                              # your own entry for it: left alone
        if not src:
            if ours:                              # the app was removed: so is our copy
                os.remove(mine)
                done.append(mine)
            continue
        text = with_flag(open(src, errors="replace").read(), app)
        if not ours or open(mine).read() != text:
            os.makedirs(dest, exist_ok=True)
            with open(mine, "w") as f:
                f.write(text)
            done.append(mine)
    return done
