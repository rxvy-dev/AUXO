"""Axo on the desktop: what mood he's in, what he says, and what he knows.

Everything here is pure (no screens, no processes), so it's testable; bin/auxo-axo does the looking
around and writes Axo's state for the Auxo Shell to draw.

  load_config(home) / save_config(home, cfg)     ~/.config/auxo/axo.json
  decide(now, seen, cfg, mem)                    → (mood, [things to say]); mem carries what he remembers
  answer(question)                               Ask Axo, offline: [(score, answer, command)], best first
"""
import json
import os
import re

CONFIG = ".config/auxo/axo.json"
MODES = ("corner", "walk", "bar", "off")          # where he lives (Settings → Axo)
DEFAULTS = {"mode": "off", "talk": True, "ai": False, "aether": True, "tips": True, "corner": "bottom-right", "v58": True,
            "outfit": "none", "pet": "none"}
CORNERS = ("bottom-right", "bottom-left", "top-right", "top-left")

UPDATERS = {"xbps-install", "xbps-remove", "auxo-update", "flatpak", "xbps-src"}
GAME_CLASS = re.compile(r"^(steam_app_\d+|gamescope|minecraft.*|.*\.exe|retroarch|steam_proton|"
                        r"org\.prismlauncher.*|osu!?|.*-game|heliofuge|ridgeline|wingmere|wicklight)$", re.I)
CODE_CLASS = re.compile(r"^(aether|io\.github\.aether\..*|code|code-oss|codium|vscodium|zed|dev\.zed\..*|"
                        r"jetbrains-.*|neovide|emacs|org\.kde\.kate|geany|gnome-builder|lapce)$", re.I)
CODE_TITLE = re.compile(r"(^|[\s:])(n?vim?|hx|helix|nano|micro|emacs)(\s|$)|\.(c|h|cpp|py|rs|go|js|ts|sh)\b", re.I)
TERMINALS = re.compile(r"^(kitty|foot|alacritty|wezterm|xterm|org\.wezfurlong\.wezterm|interstellar|istl)$", re.I)


def load_config(home):
    cfg = dict(DEFAULTS)
    saved = {}
    try:
        saved = json.load(open(os.path.join(home, CONFIG)))
        cfg.update(saved)
    except (OSError, ValueError):
        pass
    # 5.8: Axo isn't on the desktop by default any more (play with him in the Axo app). Configs from
    # before 5.8 that still had the old default ("corner") move off once; pick a place in Settings → Axo.
    if saved and "v58" not in saved:
        if saved.get("mode") == "corner":
            cfg["mode"] = "off"
        cfg["v58"] = True
        try:
            save_config(home, cfg)
        except OSError:
            pass
    if cfg.get("mode") not in MODES:
        cfg["mode"] = DEFAULTS["mode"]
    return cfg


def save_config(home, cfg):
    path = os.path.join(home, CONFIG)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump({k: cfg[k] for k in DEFAULTS if k in cfg}, f, indent=2)


def is_game(win):
    return bool(win) and bool(GAME_CLASS.match(win.get("class", "") or ""))


def is_code(win):
    if not win:
        return False
    cls, title = win.get("class", "") or "", win.get("title", "") or ""
    return bool(CODE_CLASS.match(cls)) or (bool(TERMINALS.match(cls)) and bool(CODE_TITLE.search(title)))


def part_of_day(hour):
    if hour >= 23 or hour < 5:
        return "night"
    if hour < 10:
        return "morning"
    if hour < 18:
        return "day"
    return "evening"


GREETINGS = {"night": "Up late? I'll keep you company.", "morning": "Good morning!",
             "day": "Hi! I'm here if you need me. Ask me things with Super and a ?",
             "evening": "Good evening!"}

TIPS = [
    "Super and type ? then a question, and I'll answer it. Like: ?how do I change my wallpaper",
    "auxo-tweak mood frost turns the whole desktop icy blue. Try toxic, sakura or ember too.",
    "Super + / shows every keyboard shortcut.",
    "auxo-update updates everything after taking a snapshot, so you can always go back.",
    "Super + Alt + Space opens the Auxo menu: capture, toggles, styles, installs.",
    "auxo-tweak style retro: grey taskbar, Start button, blue title bars. Very 1998.",
    "Drag me somewhere else, or put me in the bar: Settings → Axo.",
    "auxo-tweak doctor --fix finds and fixes common problems.",
    "Type = 2^10 in the launcher for quick maths.",
    "Your birthday goes in Settings → System. I'll remember.",
    "auxo-menu record records a part of your screen into Videos.",
    "Aether is a code editor made by the same person as Auxo. I watch your builds there.",
    "Bored? Play chess against me: auxo-chess. I talk a lot when I'm losing.",
]


def decide(now, seen, cfg, mem):
    """What Axo does right now.

    now   a datetime; seen  {"updating", "game", "fullscreen", "code", "music", "track", "gamemode"} from
    the system; cfg  his config; mem  a dict he keeps between calls (changed in place).
    Returns (mood, says) where says is a list of {"text", "mood", "secs"}.
    """
    t = now.timestamp()
    says = []
    talk = cfg.get("talk", True)

    def say(text, mood="happy", secs=7):
        if talk:
            says.append({"text": text, "mood": mood, "secs": secs})

    day = now.strftime("%Y-%m-%d")
    pod = part_of_day(now.hour)
    if mem.get("greeted") != day:
        mem["greeted"] = day
        say(GREETINGS[pod], "wave", 6)
        mem["event"] = ("wave", t + 4)
        if pod == "morning":
            mem["yawned"] = day
            mem["event"] = ("yawn", t + 5)

    # things that just started or stopped
    was = mem.get("seen", {})
    if seen.get("updating") and not was.get("updating"):
        say("Updating! I love updates. I'll tell you when it's done.", "excited")
    if was.get("updating") and not seen.get("updating"):
        say("All done!", "celebrate", 5)
        mem["event"] = ("celebrate", t + 5)
    gaming = seen.get("game") or seen.get("gamemode")
    if gaming and not (was.get("game") or was.get("gamemode")):
        say("Have fun! I'll hide.", "hide", 3)
    if seen.get("music") and seen.get("track") and seen.get("track") != was.get("track") \
            and t - mem.get("sang", 0) > 600:
        mem["sang"] = t
        say("♪ " + seen["track"], "dance", 5)
    if pod == "night" and now.hour == 0 and mem.get("late") != day and not gaming:
        mem["late"] = day
        say("It's midnight. Don't forget to sleep!", "sleepy", 8)
    mem["seen"] = {k: seen.get(k) for k in ("updating", "game", "gamemode", "music", "track")}

    # an occasional tip, when nothing else is going on
    if cfg.get("tips", True) and not gaming and not seen.get("code"):
        last = mem.setdefault("tipped", t)
        if t - last > 45 * 60:
            mem["tipped"] = t
            i = mem.get("tip", 0) % len(TIPS)
            mem["tip"] = i + 1
            say(TIPS[i], "think", 10)

    # the mood: the most important thing wins
    ev = mem.get("event")
    if seen.get("updating"):
        mood = "excited"
    elif gaming or seen.get("fullscreen"):
        mood = "hide"
    elif ev and t < ev[1]:
        mood = ev[0]
    elif seen.get("music"):
        mood = "dance"
    elif seen.get("code"):
        mood = "watch"
    elif pod == "night":
        mood = "sleepy"
    else:
        mood = "idle"
    if ev and t >= ev[1]:
        mem.pop("event", None)
    return mood, says


# ── Ask Axo (offline) ─────────────────────────────────────────────────────────────────────────
# (words, the answer, a command to do it — "" if none). The words are what people type.
KNOWS = [
    ("wallpaper background picture desktop image", "Right-click the desktop, or Super + W, and pick one. "
     "Your own pictures go in ~/Pictures/Wallpapers.", "auxo-shell wallpapers"),
    ("mood theme world scene look whole desktop", "A mood changes the whole desktop at once: wallpaper, "
     "colours, boot splash. There are 13.", "auxo-menu mood"),
    ("accent colour color red blue green purple", "Pick an accent colour in Settings → Look, or in one line:",
     "auxo-tweak accent violet"),
    ("dark light mode bright white", "Settings → Look → Mode, or:", "auxo-tweak look set mode=light"),
    ("wifi wi-fi wireless internet network connect", "Click the Wi-Fi icon in the bar, or in a terminal:",
     "nmtui"),
    ("sound audio speaker speakers headphones output device volume mic microphone input",
     "Click the speaker icon in the bar, then the arrow next to the slider, and pick a device.",
     "auxo-shell sound"),
    ("bluetooth headphones earbuds pair", "Open Bluetooth, turn it on and pick your device.", "blueman-manager"),
    ("update upgrade updates new version", "auxo-update updates Auxo, your apps and Flatpaks, after a "
     "snapshot so you can go back.", "auxo-update"),
    ("install app apps program software get download", "The App Store has most things. In a terminal, "
     "xbps-install works too.", "auxo-store"),
    ("remove uninstall delete app program", "Remove it in the App Store, or in a terminal:",
     "sudo xbps-remove -R NAME"),
    ("screenshot screen shot capture print", "Print Screen takes a screenshot. Super + Shift + S grabs a part.",
     "auxo-screenshot"),
    ("record recording video screen capture", "The Auxo menu records a part of your screen into Videos.",
     "auxo-menu record"),
    ("keyboard shortcut shortcuts keys keybinds hotkeys", "Super + / shows them all.", "auxo-keys"),
    ("layout mac macos dock windows taskbar start retro 98 classic island style",
     "Four layouts: auxo (the island), windows, mac and retro.", "auxo-tweak style retro"),
    ("vpn mullvad proton private", "Mullvad or Proton in one line, or Settings → Network → VPN.",
     "auxo-tweak vpn mullvad ACCOUNT"),
    ("snapshot rollback undo restore back broken went wrong", "auxo-rollback takes the system back to a "
     "snapshot from before an update.", "auxo-rollback"),
    ("nvidia driver drivers gpu graphics card", "Settings → System → Graphics has a one-click NVIDIA install.",
     "sudo auxo-tweak nvidia on"),
    ("game games gaming steam fps performance", "Gaming mode turns off the effects and notifications. "
     "Super + G.", "auxo-gamemode toggle"),
    ("night light blue light eyes warm", "Night light makes the screen warmer.", "setsid gammastep -O 3800"),
    ("birthday", "Tell me your birthday and I'll celebrate with you.", "auxo-tweak birthday MM-DD"),
    ("browser firefox web internet", "Auxo Browser is Firefox without the telemetry, in your accent colour.",
     "auxo-browser"),
    ("files file manager folder folders documents", "Auxo Files is the file manager. Super + E.", "auxo-files"),
    ("terminal console command line shell", "Super + Enter opens a terminal.", "kitty"),
    ("fetch neofetch system info specs about", "auxo-fetch shows your system next to the Auxo logo.",
     "auxo-fetch"),
    ("boot splash plymouth animation startup", "The boot splash follows your mood. Turn it on or off:",
     "sudo auxo-tweak bootanim on"),
    ("axo you robot helper hide move corner bar walk off away", "You can move me: corner, walk, bar or off. "
     "Settings → Axo, or:", "auxo-axo mode walk"),
    ("password change account user", "Change your password in a terminal:", "passwd"),
    ("flatpak flathub", "Flathub is on already. Search it in the App Store, or:", "flatpak search NAME"),
    ("web app webapp website youtube", "Turn any site into an app in the Auxo menu → Install → A web app.",
     "auxo-webapp add YouTube https://youtube.com"),
    ("monitor monitors display displays screen resolution scale refresh", "Settings → Displays sets "
     "resolution, scale and refresh rate.", "auxo-settings displays"),
    ("keyboard layout language typing", "Switch the keyboard layout for this session (us, de, fr, gb…):",
     "hyprctl keyword input:kb_layout us"),
    ("time zone timezone clock date", "Void keeps the time zone in /etc/localtime. Point it at yours:",
     "sudo ln -sf /usr/share/zoneinfo/Europe/London /etc/localtime"),
    ("lock screen", "Super + L locks the screen.", "loginctl lock-session"),
    ("shut down shutdown power off turn off restart reboot sleep", "The power menu has all of them. "
     "Super + Escape.", "auxo-shell power"),
    ("problem fix broken help slow doctor", "auxo-tweak doctor finds common problems and --fix fixes them.",
     "auxo-tweak doctor --fix"),
    ("ai assistant chat ollama llm", "Auxo AI runs on your own PC, no account. Turn it on once:",
     "sudo auxo-tweak ai on"),
    ("aether code editor ide program programming coding", "Aether is a code editor by the person who made "
     "Auxo. I watch your builds there and help with errors.", "sudo auxo-tweak aether on"),
    ("clipboard copy paste history", "Super + V shows the clipboard history.", "auxo-clipboard"),
    ("emoji", "Super + . opens the emoji picker.", ""),
    ("chess game games play board bored", "Play chess against me! Seven levels, from Noob to Grandmaster.",
     "auxo-chess"),
    ("menu everything", "Super + Alt + Space opens the Auxo menu.", "auxo-menu"),
]
STOP = {"how", "do", "i", "to", "the", "a", "an", "my", "can", "what", "is", "in", "on", "of", "it", "change",
        "set", "make", "turn", "get", "use", "where", "why", "does", "with", "and", "or", "me", "you", "please", "dont", "doesnt", "work", "working", "want", "need"}


def _words(text):
    out = set()
    for w in re.findall(r"[a-z0-9\-]+", text.lower()):
        if w in STOP:
            continue
        out.add(w)
        if w.endswith("s") and len(w) > 3:
            out.add(w[:-1])
    return out


def answer(question, n=3):
    """Ask Axo, offline: the best matches as [(score, answer, command)]. Empty if he doesn't know."""
    q = _words(question)
    if not q:
        return []
    scored = []
    for words, ans, cmd in KNOWS:
        k = set(words.split())
        hit = len(q & k)
        if hit:
            scored.append((hit / (len(q) ** 0.5), ans, cmd))
    scored.sort(key=lambda s: -s[0])
    return scored[:n]
