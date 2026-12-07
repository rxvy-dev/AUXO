"""Axo the assistant, offline (no AI model, no internet, nothing running in the background): turn what
you type into something the PC does. "dark mode", "volume 40", "open steam", "wifi off",
"timer 10 minutes", "note buy milk", "how much space is left", "next song"…

  understand(text, apps=None) → [Action], best first
  Action: {"title", "sub", "argv" (or None), "answer" (text, or None), "safe": bool}

The launcher shows these when you type "?" (or just a command it recognises); Enter runs the first.
"""
import os
import re
import shutil
import socket

SHELL_IPC = ["qs", "-p", "/usr/share/auxo/shell", "ipc", "call", "shell"]
NUM = r"(\d{1,3})"
WORDS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
         "ten": 10, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "half": 50,
         "an": 1, "a": 1}
MOODS = ("bloodmoon", "void", "abyss", "verdant", "dusk", "rosefall", "tide", "eclipse", "toxic", "ember", "sakura",
         "harvest", "frost")
SETTINGS_PAGES = {"look": "look", "theme": "look", "wallpaper": "look", "colours": "look", "colors": "look",
                  "windows": "windows", "gaps": "windows", "desktop": "desktop", "display": "displays",
                  "displays": "displays", "monitor": "displays", "monitors": "displays", "bar": "bar", "dock": "bar",
                  "taskbar": "bar", "widgets": "widgets", "vpn": "vpn", "system": "system", "updates": "system",
                  "health": "health", "axo": "axo"}


def A(title, argv=None, sub="", answer=None, safe=True, score=1.0):
    return {"title": title, "sub": sub, "argv": argv, "answer": answer, "safe": safe, "score": score}


def _words_to_numbers(t):
    return re.sub(r"\b(" + "|".join(WORDS) + r")\b", lambda m: str(WORDS[m.group(1)]), t)


def _pct(t):
    m = re.search(NUM + r"\s*(%|percent)?", t)
    return max(0, min(100, int(m.group(1)))) if m else None


def _disk():
    try:
        u = shutil.disk_usage(os.path.expanduser("~"))
    except OSError:
        return None
    gb = lambda n: f"{n / 1024 ** 3:.0f} GB"  # noqa: E731
    return f"{gb(u.free)} free of {gb(u.total)} ({u.used * 100 // max(1, u.total)}% used)"


def _battery():
    for d in sorted(os.listdir("/sys/class/power_supply")) if os.path.isdir("/sys/class/power_supply") else []:
        base = f"/sys/class/power_supply/{d}"
        try:
            if open(f"{base}/type").read().strip() == "Battery":
                pct = open(f"{base}/capacity").read().strip()
                st = open(f"{base}/status").read().strip().lower()
                return f"{pct}% ({st})"
        except OSError:
            continue
    return None


def _ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return None


def _match_apps(name, apps):
    name = name.strip().lower()
    if not name or not apps:
        return []
    exact = [a for a in apps if a["name"].lower() == name]
    starts = [a for a in apps if a["name"].lower().startswith(name) and a not in exact]
    within = [a for a in apps if name in a["name"].lower() and a not in exact + starts]
    words = [a for a in apps if name in (a.get("keywords", "") + " " + a.get("id", "")).lower()
             and a not in exact + starts + within]
    return (exact + starts + within + words)[:3]


def understand(text, apps=None):
    t = " " + _words_to_numbers(text.strip().lower().rstrip("?!. ")) + " "
    t = re.sub(r"^\s*(hey |ok |okay )?axo[, ]+", " ", t)
    t = re.sub(r"\b(please|can you|could you|would you|i want to|i want|i'd like to|let's)\b", " ", t)
    t = re.sub(r"\s+", " ", t)
    out = []

    def has(*ws):
        return any(re.search(rf"\b{re.escape(w)}\b", t) for w in ws)

    # dark / light
    if has("dark mode", "dark theme", "go dark", "night mode"):
        out.append(A("Dark mode", ["auxo-tweak", "mode", "dark"], "Everything dark"))
    if has("light mode", "light theme", "go light", "day mode"):
        out.append(A("Light mode", ["auxo-tweak", "mode", "light"], "Everything light"))
    # moods
    for mood in MOODS:
        if has(mood) and has("mood", "theme", "colour", "color", "switch", "change", "set", mood):
            out.append(A(f"Theme: {mood.title()}", ["auxo-tweak", "mood", mood], "Accent colour and wallpaper"))
    # sound
    if has("mute", "silence", "be quiet", "shut up") and not has("unmute"):
        out.append(A("Mute", ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "1"], "Sound off"))
    if has("unmute", "sound on"):
        out.append(A("Unmute", ["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "0"], "Sound back on"))
    if has("volume", "sound", "louder", "quieter", "turn it up", "turn it down"):
        p = _pct(t)
        if p is not None and has("volume", "sound"):
            out.append(A(f"Volume {p}%", ["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"{p}%"]))
        elif has("louder", "up", "turn it up", "raise"):
            out.append(A("Louder", ["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", "10%+"]))
        elif has("quieter", "down", "turn it down", "lower"):
            out.append(A("Quieter", ["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", "10%-"]))
    # brightness
    if has("brightness", "brighter", "dimmer", "screen dim", "darker screen"):
        p = _pct(t)
        if p is not None:
            out.append(A(f"Brightness {p}%", ["brightnessctl", "set", f"{max(1, p)}%"]))
        elif has("brighter", "up", "raise"):
            out.append(A("Brighter", ["brightnessctl", "set", "10%+"]))
        else:
            out.append(A("Dimmer", ["brightnessctl", "set", "10%-"]))
    # radios
    for word, argv_on, argv_off, label in (
            ("wifi", ["nmcli", "radio", "wifi", "on"], ["nmcli", "radio", "wifi", "off"], "Wi-Fi"),
            ("wi-fi", ["nmcli", "radio", "wifi", "on"], ["nmcli", "radio", "wifi", "off"], "Wi-Fi"),
            ("bluetooth", ["bluetoothctl", "power", "on"], ["bluetoothctl", "power", "off"], "Bluetooth")):
        if has(word):
            if has("off", "disable", "stop"):
                out.append(A(f"{label} off", argv_off))
            elif has("on", "enable", "start", "connect"):
                out.append(A(f"{label} on", argv_on))
    if has("airplane mode", "flight mode"):
        off = has("off", "disable")
        out.append(A(f"Airplane mode {'off' if off else 'on'}", ["nmcli", "radio", "all", "on" if off else "off"]))
    # night light, do not disturb
    if has("night light", "blue light", "warm screen"):
        off = has("off", "disable", "stop")
        out.append(A(f"Night light {'off' if off else 'on'}",
                     ["sh", "-c", "pkill -x gammastep" if off else "pkill -x gammastep; setsid gammastep -O 3800 >/dev/null 2>&1 &"]))
    if has("do not disturb", "dnd", "focus mode", "no notifications"):
        out.append(A("Do not disturb (on/off)", SHELL_IPC + ["dnd"], "Notifications stay quiet"))
    # media
    if has("pause", "stop the music", "stop music"):
        out.append(A("Pause", ["playerctl", "pause"]))
    if has("play music", "resume", "play"):
        out.append(A("Play", ["playerctl", "play"]))
    if has("next song", "next track", "skip"):
        out.append(A("Next song", ["playerctl", "next"]))
    if has("previous song", "previous track", "go back a song", "last song"):
        out.append(A("Previous song", ["playerctl", "previous"]))
    if has("what's playing", "what is playing", "what song"):
        out.append(A("What's playing", ["sh", "-c", 'notify-send -a Axo "Now playing" "$(playerctl metadata --format \'{{title}} · {{artist}}\')"']))
    # screen and power
    if has("screenshot", "screen shot", "capture the screen", "print screen"):
        out.append(A("Take a screenshot", SHELL_IPC + ["screenshot"]))
    if has("wallpaper", "background") and has("change", "new", "next", "different", "pick", "switch"):
        out.append(A("Change the wallpaper", SHELL_IPC + ["wallpapers"]))
    if has("lock", "lock screen", "lock the screen") and not has("unlock", "auto lock", "autolock"):
        out.append(A("Lock the screen", ["loginctl", "lock-session"]))
    if has("auto lock", "autolock", "screen off", "turn off the screen", "screen turns off"):
        off = has("off", "disable", "stop", "never", "don't", "no")
        out.append(A("Never lock or turn the screen off" if off else "When you're away… (Settings)",
                     ["auxo-tweak", "idle", "--lock", "never", "--screen", "never"] if off
                     else ["auxo-settings", "bar"]))
    if has("sleep", "suspend"):
        out.append(A("Sleep", ["loginctl", "suspend"], safe=False))
    if has("restart", "reboot") and not has("restart the shell", "restart steam"):
        out.append(A("Restart the PC", ["loginctl", "reboot"], safe=False))
    if has("shut down", "shutdown", "power off", "turn off the pc", "turn off the computer"):
        out.append(A("Shut down", ["loginctl", "poweroff"], safe=False))
    if has("log out", "logout", "sign out"):
        out.append(A("Log out", ["sh", "-c", "hyprctl dispatch exit || swaymsg exit"], safe=False))
    # system
    if has("update", "upgrade") and not has("updated"):
        out.append(A("Update Auxo", ["kitty", "-e", "auxo-update"], "Opens a terminal"))
    if has("space", "storage", "disk", "how much room"):
        d = _disk()
        if d:
            out.append(A(f"Disk: {d}", None, "Your home folder's drive", answer=d))
    if has("battery", "charge"):
        b = _battery()
        out.append(A(f"Battery: {b}" if b else "No battery (a desktop PC)", None, answer=b or "No battery here"))
    if has("ip address", "my ip", "what's my ip"):
        ip = _ip()
        out.append(A(f"Your IP address: {ip}" if ip else "Not connected", None, answer=ip or "Not connected"))
    if has("fix", "broken", "problem", "doctor", "something's wrong", "not working"):
        out.append(A("Check for problems", ["kitty", "--hold", "auxo-tweak", "doctor"], "Auxo's health check"))
    if has("permission denied", "fix permissions"):
        out.append(A("Fix 'permission denied'", ["pkexec", "auxo-tweak", "fix-permissions"]))
    # timers and notes
    m = re.search(r"\b(timer|remind me in|alarm in|in)\s+(\d{1,3})\s*(seconds?|secs?|minutes?|mins?|hours?|hrs?)\b", t)
    if m and has("timer", "remind", "alarm"):
        n, unit = int(m.group(2)), m.group(3)
        secs = n * (3600 if unit.startswith("h") else 60 if unit.startswith("m") else 1)
        what = re.sub(r".*\b(to|about)\b\s*", "", t).strip() if has("to", "about") else "Time's up!"
        out.append(A(f"Timer: {n} {unit}", ["sh", "-c", f"sleep {secs}; notify-send -a Axo -u critical 'Timer' "
                                                         f"{_q(what or 'Time is up!')}; command -v auxo-sound >/dev/null && auxo-sound ding"],
                     "Axo tells you when it's done"))
    m = re.search(r"\b(note|remember|write down|todo|to-do|to do)\b[:\s]+(.+)$", text.strip(), re.I)
    if m:
        body = m.group(2).strip()
        kind = "todo" if m.group(1).lower() in ("todo", "to-do", "to do") else "add"
        out.append(A(("To-do: " if kind == "todo" else "Note: ") + body, ["auxo-notes", kind, body], "Saved in Auxo Notes"))
    # settings pages
    for word, page in SETTINGS_PAGES.items():
        if has(word) and has("settings", "setting", "change", "open"):
            out.append(A(f"Settings → {word.title()}", ["auxo-settings", page], score=0.6))
            break
    # opening apps: "open X", "launch X", "start X", "play X"
    m = re.search(r"\b(open|launch|start|run|play)\s+(.+)$", t.strip())
    if m and not out:
        for a in _match_apps(m.group(2), apps):
            out.append(A(f"Open {a['name']}", ["gtk-launch", a["id"]], a.get("comment", "") or "App", score=0.9))
    # games and fun
    if has("play with axo", "pet axo", "axo's room", "feed axo"):
        out.append(A("Axo's room", ["auxo-playroom", "--pet"], "Pet him, feed him, dress him up"))
    if has("games", "my games", "game library"):
        out.append(A("Auxo Games", ["auxo-games"], "Your Steam, Lutris, Heroic and emulated games"))
    if has("emulator", "emulators", "retroarch", "roms", "retro games"):
        out.append(A("Emulators", ["auxo-games", "emulators"], "Set up RetroArch, Dolphin, PCSX2… for ~/Games/ROMs"))
    return out


def _q(s):
    return "'" + s.replace("'", "'\\''") + "'"


def load_apps():
    try:
        import auxo_shell
        return [{"id": a["id"], "name": a["name"], "comment": a.get("comment", ""), "keywords": a.get("keywords", "")}
                for a in auxo_shell.load_apps()]
    except Exception:  # noqa: BLE001
        return []
