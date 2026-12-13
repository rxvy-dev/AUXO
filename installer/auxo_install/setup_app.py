"""Auxo Setup (5.10): the installer that runs on its own, full screen, with no desktop, no window manager
and no terminal. The live ISO starts it on the first console, drawing straight to the display (Qt's
KMS/EGL platform); if the graphics can't start, the text installer runs instead.

Axo is there in 3D as your guide, and while it installs you can play chess with him.

It's a new face on the same engine as the other installers (config, disks, plan, runner): what it
installs is exactly what they install.

  auxo-installer --setup            the real thing (root, on the live ISO)
  auxo-installer --setup --dry-run  pretend disks and a pretend install (to look at it)
"""
import os
import random
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(os.path.dirname(HERE))                         # the source tree, when run from it
for p in (os.environ.get("AUXO_LIB", ""), "/usr/lib/auxo", os.path.join(SRC, "packages", "auxo-tools", "files", "lib")):
    if p and os.path.isdir(p) and p not in sys.path:
        sys.path.append(p)
if not os.path.isdir("/usr/share/auxo/chess") and "AUXO_CHESS_ART" not in os.environ:
    os.environ["AUXO_CHESS_ART"] = os.path.join(SRC, "packages", "auxo-tools", "files", "share", "auxo", "chess")

from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtProperty, pyqtSignal, pyqtSlot  # noqa: E402

from . import config as CFG  # noqa: E402
from . import disks as DISKS  # noqa: E402

QML = os.path.join(HERE, "setup_qml", "Main.qml")
MARK = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><defs><linearGradient id="g" x1="0" y1="1" '
        'x2="1" y2="0"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient></defs>'
        '<g fill="none" stroke="url(#g)" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M16 112 L64 22 L112 112" stroke-width="13"/><path d="M40 96 L56 78 L68 90 L86 68" stroke-width="8"/>'
        '<circle cx="64" cy="9" r="6.5" fill="url(#g)" stroke="none"/></g></svg>')

DEMO_DISKS = [
    {"path": "/dev/nvme0n1", "size": 1_000_204_886_016, "model": "Samsung 990 PRO", "tran": "nvme", "removable": False,
     "pttype": "gpt", "usable": True, "reason": "",
     "parts": [{"path": "/dev/nvme0n1p1", "size": 104_857_600, "fstype": "vfat", "label": "EFI", "mountpoint": ""},
               {"path": "/dev/nvme0n1p2", "size": 742_000_000_000, "fstype": "ntfs", "label": "Windows", "mountpoint": ""},
               {"path": "/dev/nvme0n1p3", "size": 180_000_000_000, "fstype": "ext4", "label": "Games", "mountpoint": ""}]},
    {"path": "/dev/sda", "size": 2_000_398_934_016, "model": "WD Blue", "tran": "sata", "removable": False,
     "pttype": "gpt", "usable": True, "reason": "",
     "parts": [{"path": "/dev/sda1", "size": 1_800_000_000_000, "fstype": "ntfs", "label": "Storage", "mountpoint": ""}]},
    {"path": "/dev/sdb", "size": 32_015_679_488, "model": "SanDisk Ultra", "tran": "usb", "removable": True,
     "pttype": "dos", "usable": False, "reason": "this is the Auxo USB", "parts": []},
]
EXTRA_ICONS = {"gaming": "games", "drivers": "monitor", "snapshots": "update", "zram": "archive",
               "firewall": "lock", "flatpak": "store", "discord": "chat", "blender": "paint"}
EXTRA_TITLES = {"gaming": "Gaming", "drivers": "Graphics drivers", "snapshots": "Snapshots", "zram": "Faster memory",
                "firewall": "Firewall", "flatpak": "Flathub apps", "discord": "Discord", "blender": "Blender"}
EXTRA_LINES = {"gaming": "Steam, GameMode, MangoHud, gamescope", "drivers": "NVIDIA, AMD or Intel, found for you",
               "snapshots": "Roll back any update from the boot menu", "zram": "Compressed swap in RAM",
               "firewall": "Blocks incoming connections", "flatpak": "Thousands more apps",
               "discord": "Chat with your friends, with Vencord", "blender": "3D modelling and animation"}
POPULAR_APPS = ["obs", "gimp", "krita", "kdenlive", "libreoffice", "vlc", "audacity", "godot", "vscode", "thunderbird",
                "keepassxc", "qbittorrent"]
ACCENT_ORDER = ["blood", "ember", "amber", "gold", "toxic", "emerald", "cyan", "ice", "blue", "violet", "rose", "sakura", "mono"]
LEVELS = {"easy": "beginner", "normal": "medium", "hard": "hard"}
DEMO_STEPS = ["Getting the drive ready", "Copying Auxo", "Setting up your account", "Installing graphics drivers",
              "Adding Steam and gaming tools", "Making it yours: colours, style, wallpaper", "Installing the boot menu",
              "Finishing up"]


def make_env(dry_run=False):
    """The same Env the text installer builds (auxo-installer's make_env)."""
    from .plan import Env, TARGET
    local = ("hyprland", "sway", "none") if os.path.exists("/usr/bin/Hyprland") else ("none",)
    target = tempfile.mkdtemp(prefix="auxo-dryrun-") if dry_run else TARGET
    return Env(efi=DISKS.is_efi(), efi_bits=DISKS.efi_bits(), online=True if dry_run else DISKS.online(),
               target=target, local_desktops=local)


class Setup(QObject):
    changed = pyqtSignal()
    progressChanged = pyqtSignal()
    chessChanged = pyqtSignal()
    finished = pyqtSignal(bool, str)
    _axoMoved = pyqtSignal(object)          # from Axo's thinking thread to the screen's

    def __init__(self, demo=False):
        super().__init__()
        self._demo = demo
        self.cfg = CFG.InstallConfig()
        self._progress, self._step, self._installed, self._error = 0.0, "", False, ""
        self._disks = DEMO_DISKS if demo else self._probe()
        usable = [d for d in self._disks if d["usable"]]
        self.cfg.disk = usable[0]["path"] if usable else ""
        self._efi = True if demo else DISKS.is_efi()
        self._online = True if demo else DISKS.online()
        self._tz = (["America/Vancouver", "America/Edmonton", "America/Toronto", "America/New_York", "America/Los_Angeles",
                     "Europe/London", "Europe/Berlin", "Europe/Paris", "Asia/Tokyo", "Australia/Sydney", "UTC"]
                    if demo else (DISKS.list_timezones() or ["UTC"]))
        if demo:
            self.cfg.timezone = "America/Edmonton"
        self._tmp = tempfile.mkdtemp(prefix="auxo-setup-")
        self._axoMoved.connect(self._axo_apply)
        self._chess_level = "easy"
        self.chessNew()

    def _probe(self):
        try:
            return DISKS.probe()
        except OSError:
            return []

    # ── what the screens show ─────────────────────────────────────────────────────────────────────
    @pyqtProperty(bool, constant=True)
    def demo(self):
        return self._demo

    @pyqtProperty("QVariantList", constant=True)
    def locales(self):
        return [{"key": k, "name": n} for k, n in CFG.LOCALES]

    @pyqtProperty("QVariantList", constant=True)
    def keyboards(self):
        return [{"key": k, "name": n} for k, n in CFG.KEYBOARDS]

    @pyqtProperty("QVariantList", constant=True)
    def timezones(self):
        return self._tz

    @pyqtProperty("QVariantList", constant=True)
    def disks(self):
        out = []
        for d in self._disks:
            used, parts = 0.0, []
            for p in d["parts"]:
                frac = p["size"] / max(1, d["size"])
                used += frac
                parts.append({"name": p["label"] or p["fstype"] or os.path.basename(p["path"]),
                              "size": DISKS.human(p["size"]), "frac": frac})
            out.append({"path": d["path"], "model": d["model"], "size": DISKS.human(d["size"]),
                        "kind": "USB" if d["tran"] == "usb" or d["removable"] else (d["tran"] or "disk").upper(),
                        "usable": d["usable"], "reason": d["reason"], "parts": parts, "free": max(0.0, 1 - used)})
        return out

    @pyqtProperty("QVariantList", constant=True)
    def styles(self):
        return [{"key": k, "name": v[0], "line": v[1], "picture": style_picture(k)} for k, v in CFG.STYLES.items()]

    @pyqtProperty("QVariantList", constant=True)
    def accents(self):
        import auxo_accents as A
        return [{"key": k, "name": k.title(), "hex": A.ACCENTS[k][0], "hex2": A.ACCENTS[k][1]}
                for k in ACCENT_ORDER if k in A.ACCENTS]

    @pyqtProperty("QVariantList", notify=changed)
    def extras(self):
        return [{"key": k, "title": EXTRA_TITLES[k], "line": EXTRA_LINES[k], "on": k in self.cfg.extras,
                 "icon": self.icon(EXTRA_ICONS[k]), "online": k in CFG.ONLINE_EXTRAS} for k in EXTRA_TITLES]

    @pyqtProperty("QVariantList", notify=changed)
    def apps(self):
        names = dict(CFG.APPS)
        return [{"key": k, "name": names[k].split(":")[0], "on": k in self.cfg.packages} for k in POPULAR_APPS if k in names]

    @pyqtProperty(bool, constant=True)
    def online(self):
        return self._online

    @pyqtProperty("QVariantMap", notify=changed)
    def config(self):
        return self.cfg.to_dict(redact=True)

    def _hex(self, i):
        import auxo_accents as A
        return A.ACCENTS.get(self.cfg.accent, A.ACCENTS[A.DEFAULT])[i]

    @pyqtProperty(str, notify=changed)
    def accentHex(self):
        return self._hex(0)

    @pyqtProperty(str, notify=changed)
    def accentHex2(self):
        return self._hex(1)

    @pyqtProperty(str, notify=changed)
    def axoArt(self):
        """Axo's 3D parts in the accent ('' if they're missing: then he isn't drawn)."""
        try:
            import auxo_chess3d
            return auxo_chess3d.axo_parts(self._hex(0), self._hex(1), cache=os.path.join(self._tmp, "axo"))
        except (ImportError, OSError, ValueError):
            return ""

    def _file(self, name, text):
        path = os.path.join(self._tmp, name)
        if not os.path.exists(path):
            with open(path, "w") as f:
                f.write(text)
        return QUrl.fromLocalFile(path).toString()

    @pyqtProperty(str, notify=changed)
    def mark(self):
        return self._file(f"mark-{self.cfg.accent}.svg", MARK.format(a=self._hex(0), b=self._hex(1)))

    @pyqtSlot(str, result=str)
    def icon(self, glyph):
        try:
            import auxo_mono
            return self._file(f"{glyph}-{self.cfg.accent}.svg", auxo_mono.svg(glyph, self._hex(0)))
        except (ImportError, KeyError):
            return ""

    # ── the answers ───────────────────────────────────────────────────────────────────────────────
    @pyqtSlot(str, "QVariant")
    def set(self, key, value):
        if key in ("extra", "app"):
            k, on = value
            have = set(self.cfg.extras if key == "extra" else self.cfg.packages)
            have.add(k) if on else have.discard(k)
            setattr(self.cfg, "extras" if key == "extra" else "packages", sorted(have))
        elif hasattr(self.cfg, key):
            setattr(self.cfg, key, value)
        self.changed.emit()

    @pyqtSlot(str, result=str)
    def suggestUser(self, fullname):
        first = (fullname or "").strip().split(" ")[0].lower()
        user = "".join(c for c in first if c.isalnum() or c in "_-")
        if user and user[0].isdigit():
            user = "u" + user
        return user + "1" if user in CFG.RESERVED_USERS else user

    @pyqtSlot(str, result=int)
    def strength(self, pw):
        score = (len(pw) >= 8) + (len(pw) >= 12)
        score += any(c.isdigit() for c in pw) and any(c.isalpha() for c in pw)
        score += any(not c.isalnum() for c in pw) or (any(c.isupper() for c in pw) and any(c.islower() for c in pw))
        return int(score)

    @pyqtSlot(str, str, result=str)
    def check(self, step, password2=""):
        """'' when the step is fine, else what to fix, in plain words."""
        if step == "disk" and not self.cfg.disk:
            return "Pick a drive to install on."
        if step == "you":
            errs = CFG.validate_user(self.cfg, password2 if password2 or self.cfg.password else None)
            return errs[0] if errs else ""
        if step == "review":
            errs = CFG.validate(self.cfg, self._efi)
            return errs[0] if errs else ""
        return ""

    # ── installing ────────────────────────────────────────────────────────────────────────────────
    @pyqtProperty(float, notify=progressChanged)
    def progress(self):
        return self._progress

    @pyqtProperty(str, notify=progressChanged)
    def stepText(self):
        return self._step

    @pyqtProperty(bool, notify=progressChanged)
    def installed(self):
        return self._installed

    @pyqtProperty(str, notify=progressChanged)
    def installError(self):
        return self._error

    @pyqtSlot()
    def install(self):
        threading.Thread(target=self._run_install, daemon=True).start()

    def _set(self, frac, text):
        self._progress, self._step = frac, text
        self.progressChanged.emit()

    def _run_install(self):
        if self._demo and os.environ.get("AUXO_SETUP_FAKE", "1") == "1":
            for i, s in enumerate(DEMO_STEPS):              # a pretend install, about two minutes long
                for k in range(60):
                    self._set((i + k / 60) / len(DEMO_STEPS), s)
                    time.sleep(0.25)
            self._finish(True, "")
            return
        from .plan import build_plan
        from .runner import Context, InstallError, execute
        try:
            env = make_env(self._demo)
            steps, _notes = build_plan(self.cfg, env)
            titles = [s.title for s in steps]
            ctx = Context(env.target, dry_run=self._demo)
            execute(steps, ctx, on_step=lambda i, s: self._set(self._progress, titles[i]),
                    on_progress=lambda f: self._set(f, self._step))
            self._finish(True, "")
        except (InstallError, OSError) as e:                # the log (/tmp/auxo-install.log) has the rest
            self._finish(False, str(e))

    def _finish(self, ok, msg):
        self._installed, self._error = ok, msg
        self._set(1.0 if ok else self._progress, "Done" if ok else "Something went wrong")
        self.finished.emit(ok, msg)

    @pyqtSlot()
    def reboot(self):
        if not self._demo:
            os.system("sync; reboot")  # nosec B605 B607: the installer's last button

    @pyqtSlot()
    def poweroff(self):
        if not self._demo:
            os.system("poweroff")  # nosec B605 B607

    @pyqtSlot()
    def textInstaller(self):
        """Leave for the text installer (the service starts it when this one exits with 3)."""
        os._exit(3)

    # ── chess with Axo while you wait ─────────────────────────────────────────────────────────────
    def _C(self):
        import auxo_chess
        return auxo_chess

    @pyqtProperty(str, constant=True)
    def chessArt(self):
        import auxo_chess_art as ART
        return QUrl.fromLocalFile(ART.ART_DIR).toString()

    @pyqtSlot()
    def chessNew(self):
        C = self._C()
        self.pos = C.Position.start()
        self.history = [self.pos.key()]
        self.sel, self.last, self.result, self.thinking = None, None, "", False
        self.rng = random.Random()
        self.says = C.hello(LEVELS[self._chess_level], True, self.rng)
        self.mood = "wave"
        self.taken_by_you, self.taken_by_axo = [], []
        self.chessChanged.emit()

    @pyqtSlot(str)
    def chessLevel(self, level):
        if level in LEVELS:
            self._chess_level = level
            self.chessNew()

    @pyqtProperty(str, notify=chessChanged)
    def chessLevelName(self):
        return self._chess_level

    @pyqtProperty("QVariantList", notify=chessChanged)
    def chessBoard(self):
        return ["" if p == "." else p for p in self.pos.b]

    @pyqtProperty(int, notify=chessChanged)
    def chessSel(self):
        return -1 if self.sel is None else self.sel

    @pyqtProperty("QVariantList", notify=chessChanged)
    def chessTargets(self):
        return [m[1] for m in self.pos.legal() if m[0] == self.sel] if self.sel is not None else []

    @pyqtProperty("QVariantList", notify=chessChanged)
    def chessLast(self):
        return list(self.last[:2]) if self.last else []

    @pyqtProperty(int, notify=chessChanged)
    def chessCheck(self):
        return self.pos.king(self.pos.turn == "w") if self.pos.in_check() else -1

    @pyqtProperty(str, notify=chessChanged)
    def chessSays(self):
        return self.says

    @pyqtProperty(str, notify=chessChanged)
    def chessMood(self):
        return self.mood

    @pyqtProperty(str, notify=chessChanged)
    def chessStatus(self):
        if self.result:
            return self.result
        return "Axo is thinking…" if self.thinking else "Your move"

    @pyqtProperty("QVariantList", notify=chessChanged)
    def chessTaken(self):
        """[pieces you took, pieces Axo took]."""
        return [self.taken_by_you, self.taken_by_axo]

    def _after(self, before, m, by_axo):
        C = self._C()
        taken = before.captured(m)
        if taken:
            (self.taken_by_axo if by_axo else self.taken_by_you).append(taken)
        text, mood = C.react(before, m, by_axo, self.history[:-1], self.rng, LEVELS[self._chess_level])
        if text:
            self.says = text
        self.mood = {"watch": "idle", "sad": "oops"}.get(mood, mood)
        st = self.pos.status(self.history)
        if st == "checkmate":
            self.result = "Axo wins" if by_axo else "You win!"
        elif st in ("stalemate", "fifty", "repetition", "material"):
            self.result = "A draw"

    @pyqtSlot(int)
    def chessPress(self, sq):
        if self.result or self.thinking or self.pos.turn != "w":
            return
        p = self.pos.b[sq]
        if self.sel is not None:
            moves = [m for m in self.pos.legal() if m[0] == self.sel and m[1] == sq]
            if moves:
                m = next((x for x in moves if not x[2] or x[2] in "qQ"), moves[0])     # promote to a queen
                before = self.pos
                self.pos = self.pos.play(m)
                self.history.append(self.pos.key())
                self.last, self.sel = m, None
                self._after(before, m, False)
                if not self.result:
                    self.thinking, self.mood = True, "think"
                    threading.Thread(target=self._axo_think, args=(self.pos, list(self.history)), daemon=True).start()
                self.chessChanged.emit()
                return
        self.sel = sq if p != "." and p.isupper() else None
        self.chessChanged.emit()

    def _axo_think(self, pos, history):
        t0 = time.time()
        m = self._C().best_move(pos, LEVELS[self._chess_level], history, self.rng)
        time.sleep(max(0.0, 0.9 - (time.time() - t0)))       # a beat, so it feels like he's thinking
        self._axoMoved.emit((pos, m))

    def _axo_apply(self, args):
        pos, m = args
        if pos is not self.pos or m is None:                   # a new game started meanwhile
            self.thinking = False
            self.chessChanged.emit()
            return
        before = self.pos
        self.pos = self.pos.play(m)
        self.history.append(self.pos.key())
        self.last, self.thinking = m, False
        self._after(before, m, True)
        self.chessChanged.emit()


def style_picture(key):
    """What a style looks like (auxo-tools ships /usr/share/auxo/styles/KEY.jpg); "" when it isn't there."""
    here = os.path.dirname(os.path.abspath(__file__))
    for d in (os.environ.get("AUXO_STYLE_PICS", ""), "/usr/share/auxo/styles",
              os.path.join(here, "..", "..", "packages", "auxo-tools", "files", "share", "auxo", "styles")):
        p = os.path.join(d, f"{key}.jpg") if d else ""
        if p and os.path.exists(p):
            return QUrl.fromLocalFile(os.path.realpath(p)).toString()
    return ""


GPU_DRIVERS = {"i915", "xe", "amdgpu", "radeon", "nouveau", "nvidia", "nvidia-drm"}


def real_gpu():
    """A real graphics driver (not a VM's or the firmware framebuffer): the full effects. Otherwise the
    scene is drawn in software, so Setup leaves out the glow, the depth of field and the antialiasing."""
    import glob
    if os.environ.get("LIBGL_ALWAYS_SOFTWARE") or os.environ.get("AUXO_SETUP_LITE") == "1":
        return False
    for card in glob.glob("/sys/class/drm/card[0-9]"):
        try:
            if os.path.basename(os.path.realpath(os.path.join(card, "device", "driver"))) in GPU_DRIVERS:
                return True
        except OSError:
            pass
    return False


def main(demo=False, shots=None, window=False):
    """window: a window in a desktop session (the live ISO's Hyprland) instead of the whole screen."""
    from PyQt6.QtGui import QGuiApplication
    from PyQt6.QtQuick import QQuickView
    app = QGuiApplication(sys.argv[:1])
    app.setApplicationName("Auxo Setup")
    app.setDesktopFileName("auxo-setup")          # the window's class: Hyprland floats and centres it
    setup = Setup(demo)
    view = QQuickView()
    view.rootContext().setContextProperty("setup", setup)
    view.rootContext().setContextProperty("lite", not real_gpu() and not shots)
    view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    view.setSource(QUrl.fromLocalFile(QML))
    if view.errors():
        for e in view.errors():
            print(e.toString(), file=sys.stderr)
        return 2                                              # the service falls back to the text installer
    if shots:
        view.resize(1920, 1080)
        view.show()
        QTimer.singleShot(200, lambda: _shoot(app, view, setup, shots))
    elif window:
        view.setTitle("Install Auxo")
        g = app.primaryScreen().availableGeometry() if app.primaryScreen() else None
        w, h = (min(1600, int(g.width() * 0.88)), min(1000, int(g.height() * 0.88))) if g else (1440, 900)
        view.resize(max(1024, w), max(700, h))
        view.show()
        if not demo:                                          # the boot test reads the serial console
            try:
                with open("/dev/ttyS0", "w") as f:
                    f.write("auxo: Auxo Setup is on the screen (a window on the live desktop)\n")
            except OSError:
                pass
    else:
        view.showFullScreen()
        if not demo:                                          # the boot test reads the serial console
            try:
                with open("/dev/ttyS0", "w") as f:
                    f.write("auxo: Auxo Setup is on the screen\n")
            except OSError:
                pass
    return app.exec()


def _shoot(app, view, setup, out):
    """Walk through every step with demo answers and save a screenshot of each."""
    from PyQt6.QtCore import QEventLoop
    os.makedirs(out, exist_ok=True)
    r = view.rootObject()

    def settle(ms):
        loop = QEventLoop()
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    def press(*sqs):
        for sq in sqs:
            setup.chessPress(sq)
        settle(1600)

    settle(2500)
    script = [("hello", {}, None), ("region", {}, None), ("disk", {}, None), ("look", {}, None),
              ("look-cyan", {"accent": "cyan"}, None),
              ("you", {"accent": "blood", "fullname": "Rxvy", "username": "rxvy", "password": "correct horse 42!"}, None),
              ("extras", {}, None), ("review", {}, None), ("installing", {}, "install"),
              ("chess", {}, "chess"), ("chess-done", {}, "done-while-chess"), ("done", {}, "done")]
    for name, answers, action in script:
        for k, v in answers.items():
            setup.set(k, v)
        page = name.split("-")[0] if name.split("-")[0] in ("hello", "region", "disk", "look", "you", "extras", "review") else "installing"
        r.setProperty("page", page)
        if action == "install":
            setup._set(0.46, "Copying Auxo")
        elif action == "chess":
            r.setProperty("chessMode", True)
            press(12, 28)                      # e2-e4, then Axo answers
            settle(1500)
            press(6, 21)                       # Ng1-f3
            settle(1500)
            sel = next((i for i, p in enumerate(setup.pos.b) if p == "B"), 5)
            setup.chessPress(sel)              # pick a bishop: its moves show
        elif action == "done-while-chess":
            setup._finish(True, "")
        elif action == "done":
            r.setProperty("chessMode", False)
            r.setProperty("page", "done")
        settle(2600)
        view.grabWindow().save(os.path.join(out, f"{name}.png"))
        print("shot", name, flush=True)
    app.quit()
