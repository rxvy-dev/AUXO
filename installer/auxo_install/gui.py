"""The graphical Auxo installer (PyQt6).

It asks the same questions as the text installer and fills in the same InstallConfig, then runs
the install with the same engine: `auxo-installer --config FILE --no-tui --progress` as root,
reading its progress events (@@steps, @@step, @@pct, @@done, @@error) and log lines. The window
itself runs as you, never as root.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading

from PyQt6.QtCore import QObject, QPointF, QProcess, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient
from PyQt6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QCompleter, QDialog, QFrame, QGridLayout,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMessageBox,
                             QPlainTextEdit, QProgressBar, QPushButton, QRadioButton, QScrollArea, QStackedWidget, QVBoxLayout, QWidget)

from . import disks as disklib
from . import wifi as W
from .config import EXTRAS, FILESYSTEMS, KEYBOARDS, LOCALES, STYLES, InstallConfig, validate, validate_user
from .plan import ONLINE_DESKTOPS, Env, build_plan, describe, has_offline_drivers
from .runner import LOG
from .tui import ACCENTS, DESKTOP_INFO, DESKTOPS, KERNELS, SHELL_INFO, VERSION, list_timezones, online

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Bloodmoon, the AUXO 5 look (auxo-tools: /usr/lib/auxo/auxo_ui.py; the repo's copy when run from git)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "packages/auxo-tools/files/lib"))
import auxo_ui as U  # noqa: E402
BG, PANEL, CARD, LINE = U.BASE["bg"], U.BASE["bg2"], U.BASE["bg3"], U.BASE["line"]
FG, MUTED, DANGER, WARN, OK = U.BASE["fg"], U.BASE["muted"], U.BASE["urgent"], U.WARN, U.OK
FS_COLORS = {"ntfs": "#60a5fa", "vfat": "#fbbf24", "ext4": "#34d399", "btrfs": "#a78bfa", "xfs": "#22d3ee",
             "swap": "#6b7280", "crypto_LUKS": "#fb7185"}
TIPS = [
    "Auxo Settings changes almost everything (look, displays, apps, drivers) with no terminal needed.",
    "Press Super+/ on Hyprland, Sway or i3 to see every keyboard shortcut in plain words.",
    "auxo-tweak doctor --fix checks the login screen, sound, network and services, and repairs them.",
    "With btrfs, every update takes a snapshot first. Pick one from the boot menu to go back in time.",
    "Hyprland comes in three styles: Auxo, Mac (Liquid Glass) and Windows. Switch any time.",
    "auxo-tweak apps installs popular apps in bundles: browsers, media, creative, dev, chat and more.",
    "Auxo AI is a free assistant that runs on your PC: sudo auxo-tweak ai on.",
    "auxo-update updates everything: system packages, Flatpaks and firmware.",
]


def rgba(hex_color, a):
    c = QColor(hex_color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{a})"


def stylesheet(accent):
    """Bloodmoon (auxo_ui) in the accent picked here, plus the installer's own pieces."""
    a = accent
    return U.qss(accent=a) + f"""
    QWidget {{ background: transparent; }}
    QLabel#h1 {{ font-size: 24pt; }}
    QLabel#h2 {{ font-size: 16pt; margin-top: 0; }}
    QLabel#chip {{ color: {MUTED}; border: 1px solid {LINE}; padding: 1px 7px; font-family: "{U.MONO}"; font-size: 8.5pt; }}
    QLabel#chipon {{ color: {a}; border: 1px solid {a}; padding: 1px 7px; font-family: "{U.MONO}"; font-size: 8.5pt; }}
    QFrame#side {{ background: {rgba(BG, 0.92)}; border-right: 1px solid {LINE}; }}
    QLabel#stepnow {{ color: {FG}; font-weight: 700; border-left: 3px solid {a}; padding-left: 8px; }}
    QLabel#stepdone {{ color: {MUTED}; padding-left: 11px; }}
    QLabel#steplater {{ color: {rgba(MUTED, 0.55)}; padding-left: 11px; }}
    QFrame#bubble {{ background: {PANEL}; border: 1px solid {a}; border-radius: 10px; border-bottom-left-radius: 2px; }}
    QLabel#bubbletext {{ color: {FG}; font-size: 9.5pt; background: transparent; }}
    QFrame#card:disabled {{ background: {rgba(PANEL, 0.4)}; border-color: {rgba(LINE, 0.5)}; }}
    QPushButton#primary, QPushButton#dangerbtn {{ padding: 10px 26px; letter-spacing: 1px; }}
    QListWidget, QLineEdit, QComboBox, QPlainTextEdit {{ background: {PANEL}; }}
    """


def accent_name(hex_color):
    return next((k for k, v in ACCENTS.items() if v[0].lower() == hex_color.lower()), "violet")


def label(text, name=None, wrap=False):
    lab = QLabel(text)
    if name:
        lab.setObjectName(name)
    if wrap:
        lab.setWordWrap(True)
    return lab


def repolish(w):
    w.style().unpolish(w)
    w.style().polish(w)


class Card(QFrame):
    """A clickable, selectable card."""

    def __init__(self, on_click=None):
        super().__init__()
        self.setObjectName("card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.on_click = on_click
        self.setProperty("checked", False)

    def set_checked(self, on):
        self.setProperty("checked", bool(on))
        repolish(self)

    def mousePressEvent(self, e):
        if self.isEnabled() and self.on_click and e.button() == Qt.MouseButton.LeftButton:
            self.on_click()


class Logo(QWidget):
    """The Auxo mark in pixel art: the same logo as auxo-fetch (auxo_ui.LOGO), in the accent colours."""

    def __init__(self, size=56):
        super().__init__()
        self.bits = U.logo_bits()
        self.cell = max(1, size // len(self.bits[0]))
        self.setFixedSize(self.cell * len(self.bits[0]), self.cell * len(self.bits))
        self.accent = ACCENTS["blood"]

    def paintEvent(self, _e):
        p = QPainter(self)
        top, bottom = QColor(self.accent[1]), QColor(self.accent[0])
        n = len(self.bits)
        for y, row in enumerate(self.bits):
            t = y / max(1, n - 1)
            col = QColor(int(top.red() + (bottom.red() - top.red()) * t), int(top.green() + (bottom.green() - top.green()) * t),
                         int(top.blue() + (bottom.blue() - top.blue()) * t))
            for x, on in enumerate(row):
                if on:
                    p.fillRect(x * self.cell, y * self.cell, self.cell, self.cell, col)
        p.end()


class DiskBar(QWidget):
    """A disk drawn as a bar of its partitions (or of what Auxo will make of it)."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(30)
        self.segments = []      # (size, colour, text)
        self.total = 1

    def set_disk(self, disk, after=None, efi=True, accent="#a78bfa"):
        self.total = max(1, disk["size"])
        if after:
            boot = 1000 ** 3 if efi else 1000 ** 2
            self.segments = [(boot, "#fbbf24", "EFI" if efi else ""), (self.total - boot, accent, "Auxo")]
        else:
            used = 0
            self.segments = []
            for p in disk["parts"]:
                self.segments.append((p["size"], FS_COLORS.get(p["fstype"], "#475569"),
                                      (p["label"] or p["fstype"] or "").strip()))
                used += p["size"]
            if self.total - used > self.total * 0.01:
                self.segments.append((self.total - used, None, "free" if disk["parts"] else "empty"))
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(0.5, 0.5, self.width() - 1, self.height() - 1)
        clip = QPainterPath()
        clip.addRoundedRect(r, 8, 8)
        p.setClipPath(clip)
        p.fillRect(r, QColor(FG).darker(700))
        x = r.left()
        for i, (size, colour, text) in enumerate(self.segments):
            w = max(4.0, r.width() * size / self.total)
            if i == len(self.segments) - 1:
                w = r.right() - x
            seg = QRectF(x, r.top(), w, r.height())
            if colour:
                p.fillRect(seg, QColor(colour))
            else:
                p.fillRect(seg, QColor(FG).darker(500))
            p.setPen(QColor(BG if colour else MUTED))
            f = p.font()
            f.setPointSizeF(8.5)
            f.setBold(True)
            p.setFont(f)
            if w > 54 and text:
                label_text = f"{text}  {disklib.human(size)}"
                if p.fontMetrics().horizontalAdvance(label_text) > w - 10:
                    label_text = text
                if p.fontMetrics().horizontalAdvance(label_text) <= w - 10:
                    p.drawText(seg.adjusted(8, 0, -4, 0), Qt.AlignmentFlag.AlignVCenter, label_text)
            if i:
                p.setPen(QPen(QColor(BG), 2))
                p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
            x += w
        p.end()


class StylePreview(QWidget):
    """A small drawing of a Hyprland style: auxo, mac or windows."""

    def __init__(self, style):
        super().__init__()
        self.style_key = style
        self.accent = ACCENTS["blood"]
        self.setFixedSize(176, 104)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, w, h), 10, 10)
        p.setClipPath(clip)
        g = QLinearGradient(0, 0, w, h)
        if self.style_key == "mac":
            g.setColorAt(0, QColor("#3d7be0"))
            g.setColorAt(1, QColor("#cfe8ff"))
        elif self.style_key == "windows":
            g.setColorAt(0, QColor("#e4e9ef"))
            g.setColorAt(1, QColor("#8fa6bf"))
        else:                                   # Auxo: Bloodmoon black with a red glow
            g.setColorAt(0, QColor("#08080a"))
            g.setColorAt(0.7, QColor("#1a0508"))
            g.setColorAt(1, QColor(self.accent[0]).darker(260))
        p.fillRect(0, 0, w, h, g)
        p.setPen(Qt.PenStyle.NoPen)

        def win(x, y, ww, hh, light, radius=5):
            p.setBrush(QColor(255, 255, 255, 235) if light else QColor(20, 20, 30, 230))
            p.drawRoundedRect(QRectF(x, y, ww, hh), radius, radius)
            p.setBrush(QColor(0, 0, 0, 30) if light else QColor(255, 255, 255, 25))
            p.drawRoundedRect(QRectF(x, y, ww, 9), radius, radius)

        if self.style_key == "mac":
            p.setBrush(QColor(255, 255, 255, 150))
            p.drawRect(QRectF(0, 0, w, 9))
            win(26, 18, 110, 58, True, 7)
            for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
                p.setBrush(QColor(c))
                p.drawEllipse(QPointF(33 + i * 6, 22.5), 2, 2)
            p.setBrush(QColor(255, 255, 255, 140))
            p.drawRoundedRect(QRectF(44, 84, 88, 15), 6, 6)
            for i, c in enumerate(("#60a5fa", "#f97316", "#22c55e", "#a855f7", "#ef4444", "#14b8a6")):
                p.setBrush(QColor(c))
                p.drawRoundedRect(QRectF(49 + i * 13.5, 87, 9.5, 9.5), 3, 3)
        elif self.style_key == "windows":
            win(30, 14, 116, 62, True, 4)
            p.setBrush(QColor(243, 243, 243, 240))
            p.drawRect(QRectF(0, h - 13, w, 13))
            for i, c in enumerate(("#2563eb", "#9ca3af", "#f97316", "#374151", "#1e3a8a", "#5865f2")):
                p.setBrush(QColor(c))
                p.drawRoundedRect(QRectF(w / 2 - 40 + i * 14, h - 10, 8, 8), 2, 2)
        else:
            p.setBrush(QColor(4, 4, 6, 245))           # the island
            p.drawRoundedRect(QRectF(w / 2 - 30, 4, 60, 12), 6, 6)
            p.setBrush(QColor(self.accent[0]))
            p.drawEllipse(QPointF(w / 2 - 22, 10), 2.2, 2.2)
            p.drawRect(QRectF(w / 2 + 12, 8, 2, 4))
            p.drawRect(QRectF(w / 2 + 16, 6, 2, 6))
            p.drawRect(QRectF(w / 2 + 20, 9, 2, 3))
            win(6, 21, 80, h - 27, False)
            win(91, 21, w - 97, (h - 31) / 2, False)
            win(91, 21 + (h - 31) / 2 + 4, w - 97, (h - 31) / 2, False)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(self.accent[0]), 1.4))
            p.drawRoundedRect(QRectF(6, 21, 80, h - 27), 5, 5)
        p.end()


def signal_icon(signal, accent):
    """Four bars, the strength filled in with the accent (text bars didn't line the names up)."""
    pm = QPixmap(44, 32)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    n = 1 + (signal >= 30) + (signal >= 55) + (signal >= 75)
    for i in range(4):
        h = 8 + i * 6
        p.setBrush(QColor(accent) if i < n else QColor(LINE))
        p.drawRoundedRect(QRectF(4 + i * 9, 28 - h, 6, h), 1.5, 1.5)
    p.end()
    return QIcon(pm)


class WifiDialog(QDialog):
    """5.10.5: the networks in range, right here (the old button opened nm-connection-editor, a settings
    editor, which made no sense to a beginner). A USB Wi-Fi adapter plugged in while this is open shows up
    by itself. What you connect to here is copied to the installed system, so it's online at first boot."""

    def __init__(self, parent, on_connected):
        super().__init__(parent)
        self.on_connected = on_connected
        self.setWindowTitle("Connect to Wi-Fi")
        self.setMinimumSize(480, 520)
        self.accent = getattr(parent.window(), "accent", ["#e11d48"])[0] if parent else "#e11d48"
        self.setStyleSheet(stylesheet(self.accent) + f"QDialog {{ background: {BG}; color: {FG}; }}")
        self.nets, self.devs, self.busy, self.new_profile = [], {"wifi": [], "wifi_on": None, "wired": False}, None, False
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label("Wi-Fi", "h2"))
        self.state = label("Looking for Wi-Fi…", "muted", wrap=True)
        v.addWidget(self.state)
        self.list = QListWidget()
        self.list.setIconSize(QPixmap(22, 16).size())
        self.list.setStyleSheet("QListWidget::item { padding: 7px 4px; }")
        self.list.itemSelectionChanged.connect(self.picked)
        self.list.itemDoubleClicked.connect(lambda _i: self.connect_picked())
        v.addWidget(self.list, 1)
        self.pw_row = QWidget()
        pr = QVBoxLayout(self.pw_row)
        pr.setContentsMargins(0, 0, 0, 0)
        self.pw_label = label("", "muted")
        pr.addWidget(self.pw_label)
        row = QHBoxLayout()
        self.pw = QLineEdit()
        self.pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.pw.setPlaceholderText("Wi-Fi password")
        self.pw.returnPressed.connect(self.connect_picked)
        show = QCheckBox("Show")
        show.toggled.connect(lambda on: self.pw.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password))
        row.addWidget(self.pw, 1)
        row.addWidget(show)
        pr.addLayout(row)
        v.addWidget(self.pw_row)
        self.pw_row.hide()
        self.msg = label("", "warn", wrap=True)
        v.addWidget(self.msg)
        self.msg.hide()
        btns = QHBoxLayout()
        self.scan_btn = QPushButton("Scan again")
        self.scan_btn.clicked.connect(lambda: self.scan(True))
        other = QPushButton("Hidden network…")
        other.clicked.connect(self.hidden)
        self.go = QPushButton("Connect")
        self.go.setObjectName("primary")
        self.go.setEnabled(False)
        self.go.clicked.connect(self.connect_picked)
        close = QPushButton("Done")
        close.clicked.connect(self.accept)
        btns.addWidget(self.scan_btn)
        btns.addWidget(other)
        btns.addStretch(1)
        btns.addWidget(self.go)
        btns.addWidget(close)
        v.addLayout(btns)
        # a USB adapter plugged in (or a cable): noticed within a few seconds
        self.poll = QTimer(self)
        self.poll.timeout.connect(self.devices)
        self.poll.start(3000)
        self.run(W.RADIO_ON, lambda _c, _o: self.devices(scan=True))

    # ── running nmcli without freezing the window ──
    def run(self, argv, done):
        if not shutil.which(argv[0]):
            done(127, "nmcli isn't installed")
            return
        p = QProcess(self)
        p.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        p.finished.connect(lambda code, _s: done(code, bytes(p.readAll()).decode(errors="replace")))
        p.start(argv[0], argv[1:])

    def devices(self, scan=False):
        def got(code, out):
            had = bool(self.devs["wifi"])
            self.devs = W.parse_devices(out) if code == 0 else self.devs
            if self.devs["wifi"] and (scan or not had):
                self.scan(True)                  # an adapter just appeared: show its networks
            self.show_state()
        self.run(W.DEVICES, got)

    def scan(self, rescan):
        if not self.devs["wifi"] or self.busy:
            return
        self.scan_btn.setEnabled(False)
        if not self.nets:
            self.state.setText("Looking for networks…")

        def got(code, out):
            self.scan_btn.setEnabled(True)
            if code == 0:
                self.nets = W.parse_networks(out)
                self.fill()
            self.show_state()
        self.run(W.scan_cmd(rescan), got)

    # ── what you see ──
    def show_state(self):
        if self.busy:
            return
        d = self.devs
        if not d["wifi"]:
            text = ("No Wi-Fi adapter found. Plug in a USB Wi-Fi adapter (it shows up here by itself in a few "
                    "seconds), or plug in a network cable.")
            if d["wired"]:
                text = "You're connected with a cable, so you're online. (No Wi-Fi adapter was found.)"
            self.state.setText(text)
            self.list.clear()
            return
        if d["wifi_on"]:
            self.state.setText(f"Connected to {d['wifi_on']}. You're online.")
            self.state.setObjectName("ok")
        else:
            self.state.setText("Pick your network." if self.nets else "No networks found yet. Press Scan again.")
            self.state.setObjectName("muted")
        repolish(self.state)

    def fill(self):
        keep = self.current()
        self.list.clear()
        for n in self.nets:
            extra = " · connected" if n["active"] else (" · work/school login" if n["enterprise"] else "")
            it = QListWidgetItem(signal_icon(n["signal"], self.accent),
                                 f"  {n['ssid']}{'   🔒' if n['secure'] else ''}{extra}")
            it.setData(Qt.ItemDataRole.UserRole, n["ssid"])
            self.list.addItem(it)
            if keep and n["ssid"] == keep["ssid"]:
                it.setSelected(True)

    def current(self):
        items = self.list.selectedItems()
        if not items:
            return None
        ssid = items[0].data(Qt.ItemDataRole.UserRole)
        return next((n for n in self.nets if n["ssid"] == ssid), None)

    def picked(self):
        n = self.current()
        self.msg.hide()
        self.go.setEnabled(bool(n) and not n["active"] and not n["enterprise"] and not self.busy)
        if n and n["enterprise"]:
            self.say("This network needs a username as well as a password (work or school Wi-Fi). Install "
                     "first, then connect from the network icon in the top bar.")
        need_pw = bool(n) and n["secure"] and not n["active"] and not n["enterprise"]
        self.pw_row.setVisible(need_pw)
        if need_pw:
            self.pw_label.setText(f"Password for {n['ssid']}")
            self.pw.clear()
            self.pw.setFocus()

    def say(self, text, ok=False):
        self.msg.setText(text)
        self.msg.setObjectName("ok" if ok else "warn")
        repolish(self.msg)
        self.msg.show()

    # ── connecting ──
    def connect_picked(self):
        n = self.current()
        if not n or n["active"] or n["enterprise"] or self.busy:
            return
        if n["secure"] and len(self.pw.text()) < 8:
            self.say("Wi-Fi passwords are at least 8 characters.")
            return
        self.join(n["ssid"], self.pw.text() if n["secure"] else None, secure=n["secure"])

    def hidden(self):
        from PyQt6.QtWidgets import QInputDialog
        ssid, ok = QInputDialog.getText(self, "Hidden network", "The network's name:")
        if not ok or not ssid.strip():
            return
        pw, ok = QInputDialog.getText(self, "Hidden network", f"Password for {ssid} (leave empty if it has none):",
                                      QLineEdit.EchoMode.Password)
        if ok:
            self.join(ssid.strip(), pw or None, secure=bool(pw), hidden=True)

    def join(self, ssid, password, secure, hidden=False):
        self.busy = ssid
        self.go.setEnabled(False)
        self.scan_btn.setEnabled(False)
        self.msg.hide()
        self.state.setText(f"Connecting to {ssid}…")
        self.state.setObjectName("muted")
        repolish(self.state)

        def listed(_c, out):
            # a profile nmcli makes for a wrong password would stay behind: remove it if it's new
            self.new_profile = ssid not in [W.split_terse(ln)[0] for ln in out.splitlines()]
            self.run(W.connect_cmd(ssid, password, hidden), done)

        def done(code, out):
            self.busy = None
            self.scan_btn.setEnabled(True)
            if code == 0:
                self.say(f"Connected to {ssid}. It stays connected on the installed system too.", ok=True)
                self.on_connected()
            else:
                self.say(W.explain(out, secure))
                if self.new_profile:
                    self.run(W.forget_cmd(ssid), lambda _c, _o: None)
            self.devices(scan=True)
        self.run([W.NMCLI, "-t", "-f", "NAME", "connection", "show"], listed)

    def done(self, r):
        self.poll.stop()
        super().done(r)


class Signals(QObject):
    online = pyqtSignal(bool)
    timezone = pyqtSignal(str)


# ── pages ─────────────────────────────────────────────────────────────
class Page(QWidget):
    title = ""
    heading = ""
    intro = ""

    def __init__(self, win):
        super().__init__()
        self.win, self.cfg, self.env = win, win.cfg, win.env
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body = QWidget()
        scroll.setWidget(body)
        outer.addWidget(scroll)
        self.lay = QVBoxLayout(body)
        self.lay.setContentsMargins(48, 40, 48, 24)
        self.lay.setSpacing(14)
        if self.heading:
            self.lay.addWidget(label(self.heading, "h2"))
        if self.intro:
            self.lay.addWidget(label(self.intro, "muted", wrap=True))
            self.lay.addSpacing(6)
        self.build()
        self.lay.addStretch(1)

    def build(self):
        pass

    def enter(self):
        pass

    def problems(self):
        return []


class WelcomePage(Page):
    title = "Welcome"

    def build(self):
        top = QHBoxLayout()
        self.logo = Logo(108)
        top.addWidget(self.logo)
        top.addSpacing(18)
        col = QVBoxLayout()
        col.addWidget(label("Welcome to Auxo Linux", "h1"))
        col.addWidget(label(f"Version {VERSION} · Void base · runit · rolling", "muted"))
        top.addLayout(col, 1)
        self.lay.addLayout(top)
        self.lay.addSpacing(10)
        self.lay.addWidget(label("This puts Auxo on your computer. It asks a few questions, shows you a summary, and "
                                 "changes nothing until you press Install. Everything you pick can be changed later "
                                 "in Auxo Settings.", wrap=True))
        box = QFrame()
        box.setObjectName("box")
        g = QGridLayout(box)
        g.setContentsMargins(20, 16, 20, 16)
        g.setHorizontalSpacing(18)
        g.setVerticalSpacing(10)
        g.addWidget(label("Internet", "muted"), 0, 0)
        self.net = label("")
        g.addWidget(self.net, 0, 1)
        btns = QHBoxLayout()
        self.wifi = QPushButton("Connect to Wi-Fi…")
        self.wifi.clicked.connect(self.connect_wifi)
        again = QPushButton("Check again")
        again.clicked.connect(self.win.check_online)
        btns.addWidget(self.wifi)
        btns.addWidget(again)
        btns.addStretch(1)
        g.addLayout(btns, 1, 1)
        g.addWidget(label("Boot mode", "muted"), 2, 0)
        g.addWidget(label("UEFI" if self.env.efi else "BIOS (legacy)"), 2, 1)
        g.setColumnStretch(1, 1)
        self.lay.addWidget(box)
        feats = QHBoxLayout()
        feats.setSpacing(12)
        for head, text in (("Riced, every desktop", "The new Auxo Shell (island, Windows or Mac layout), Sway, GNOME, "
                                                     "i3 and more, all themed in your colour."),
                           ("Undo button", "btrfs snapshots before every update. Boot into one if an update "
                                           "goes wrong."),
                           ("Ready to play", "Steam, Discord, GameMode and the right GPU driver, set up for you."),
                           ("No terminal needed", "Auxo Settings changes the look, displays, apps and drivers. "
                                                  "auxo-tweak does it all from a terminal too.")):
            f = QFrame()
            f.setObjectName("box")
            v = QVBoxLayout(f)
            v.setContentsMargins(16, 14, 16, 14)
            v.addWidget(label(head, "h3"))
            v.addWidget(label(text, "muted", wrap=True))
            v.addStretch(1)
            feats.addWidget(f, 1)
        self.lay.addLayout(feats)
        self.lay.addSpacing(8)
        heart = QHBoxLayout()
        heart.addWidget(label("♥", "err"))
        heart.addWidget(label("<b>Auxo supports cancer research.</b> Auxo is free. If it's useful to you, give to the "
                              "Terry Fox Foundation instead: terryfox.org", "muted", wrap=True), 1)
        self.lay.addLayout(heart)
        self.show_online()

    def show_online(self):
        if self.env.online:
            self.net.setText("Connected")
            self.net.setObjectName("ok")
        else:
            nv = " and the NVIDIA driver (RTX and GTX 16)" if self.env.offline_drivers else ""
            self.net.setText(f"Offline — Hyprland (every style), Sway, the stable kernel{nv} still install. Connect to Wi-Fi "
                             "for every desktop, Steam and Discord.")
            self.net.setObjectName("warn")
        self.net.setWordWrap(True)
        repolish(self.net)

    def connect_wifi(self):
        WifiDialog(self, self.win.check_online).exec()
        self.win.check_online()


class RegionPage(Page):
    title = "Region"
    heading = "Language, keyboard and time"
    intro = "Pick your language, the layout printed on your keyboard, and where you are."

    def build(self):
        cols = QHBoxLayout()
        cols.setSpacing(28)
        left = QVBoxLayout()
        left.setSpacing(8)
        left.addWidget(label("Language", "h3"))
        self.lang = QComboBox()
        for code, name in LOCALES:
            self.lang.addItem(name, code)
        self.lang.setCurrentIndex(max(0, self.lang.findData(self.cfg.locale)))
        self.lang.currentIndexChanged.connect(lambda _i: setattr(self.cfg, "locale", self.lang.currentData()))
        left.addWidget(self.lang)
        left.addSpacing(12)
        left.addWidget(label("Time zone", "h3"))
        self.zones = self.win.timezones
        self.regions = sorted({z.split("/", 1)[0] for z in self.zones if "/" in z}) + ["UTC"]
        self.region = QComboBox()
        self.region.addItems(self.regions)
        self.city = QComboBox()
        self.city.setEditable(True)
        self.city.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.city.completer().setFilterMode(Qt.MatchFlag.MatchContains)
        self.city.completer().setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.region.currentTextChanged.connect(self.fill_cities)
        self.city.currentIndexChanged.connect(self.pick_city)
        left.addWidget(self.region)
        left.addWidget(self.city)
        self.tz_hint = label("", "hint")
        left.addWidget(self.tz_hint)
        left.addStretch(1)
        cols.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(8)
        right.addWidget(label("Keyboard", "h3"))
        self.kb_filter = QLineEdit()
        self.kb_filter.setPlaceholderText("Search layouts")
        self.kb_filter.textChanged.connect(self.filter_keyboards)
        right.addWidget(self.kb_filter)
        self.kb = QListWidget()
        self.kb.setMinimumHeight(260)
        for code, name in KEYBOARDS:
            it = QListWidgetItem(f"{name}   ·  {code}")
            it.setData(Qt.ItemDataRole.UserRole, code)
            self.kb.addItem(it)
            if code == self.cfg.keyboard:
                self.kb.setCurrentItem(it)
        self.kb.currentItemChanged.connect(self.pick_keyboard)
        right.addWidget(self.kb, 1)
        self.kb_test = QLineEdit()
        self.kb_test.setPlaceholderText("Type here to test your keyboard")
        right.addWidget(self.kb_test)
        cols.addLayout(right, 1)
        self.lay.addLayout(cols)
        self.set_timezone(self.cfg.timezone)
        self.win.signals.timezone.connect(self.guessed_timezone)
        self.region.activated.connect(lambda *_: setattr(self.win, "touched_timezone", True))
        self.city.activated.connect(lambda *_: setattr(self.win, "touched_timezone", True))

    def set_timezone(self, tz):
        region = tz.split("/", 1)[0] if "/" in tz else "UTC"
        self.region.setCurrentText(region)
        self.fill_cities(region)
        if "/" in tz:
            self.city.setCurrentIndex(max(0, self.city.findData(tz)))
        self.pick_city()

    def fill_cities(self, region):
        self.city.blockSignals(True)
        self.city.clear()
        if region == "UTC":
            self.city.addItem("Coordinated Universal Time", "UTC")
            self.city.setEnabled(False)
        else:
            self.city.setEnabled(True)
            for z in self.zones:
                if z.startswith(region + "/"):
                    self.city.addItem(z.split("/", 1)[1].replace("_", " ").replace("/", " / "), z)
        self.city.blockSignals(False)
        self.pick_city()

    def pick_city(self, *_a):
        tz = self.city.currentData()
        if tz:
            self.cfg.timezone = tz
            self.tz_hint.setText(f"Time zone: {tz}")

    def guessed_timezone(self, tz):
        if tz in self.zones and not self.win.touched_timezone:
            self.set_timezone(tz)
            self.tz_hint.setText(f"Time zone: {tz} (found from your connection)")

    def filter_keyboards(self, text):
        t = text.lower()
        for i in range(self.kb.count()):
            it = self.kb.item(i)
            it.setHidden(bool(t) and t not in it.text().lower())

    def pick_keyboard(self, it, _prev=None):
        if not it:
            return
        self.cfg.keyboard = it.data(Qt.ItemDataRole.UserRole)
        # let you test (and type your password with) the layout you picked
        if not self.win.dry_run and os.environ.get("DISPLAY") and shutil.which("setxkbmap"):
            subprocess.Popen(["setxkbmap", "-layout", self.cfg.keyboard], stderr=subprocess.DEVNULL)



class DiskPage(Page):
    title = "Disk"
    heading = "Where should Auxo go?"
    intro = "Pick a disk to erase and install Auxo on, or use partitions you made yourself (to keep Windows or your data)."

    def build(self):
        self.cards = {}
        self.disks = self.win.disks
        for d in self.disks:
            card = Card(lambda path=d["path"]: self.choose(path))
            v = QVBoxLayout(card)
            v.setContentsMargins(18, 14, 18, 14)
            v.setSpacing(8)
            row = QHBoxLayout()
            row.addWidget(label(f"<b>{d['model']}</b>"))
            row.addWidget(label(f"{d['path']} · {disklib.human(d['size'])}" + (f" · {d['tran'].upper()}" if d["tran"]
                                                                               else ""), "muted"))
            row.addStretch(1)
            if not d["usable"]:
                row.addWidget(label(d["reason"], "chip"))
                card.setEnabled(False)
            elif d["removable"]:
                row.addWidget(label("removable", "chip"))
            v.addLayout(row)
            bar = DiskBar()
            bar.set_disk(d)
            v.addWidget(bar)
            card.bar = bar
            self.cards[d["path"]] = card
            self.lay.addWidget(card)
        if not any(d["usable"] for d in self.disks):
            self.lay.addWidget(label("No disk can be erased for Auxo (see the reasons). You can still use existing "
                                     "partitions.", "warn", wrap=True))
        manual = Card(lambda: self.choose("manual"))
        mv = QVBoxLayout(manual)
        mv.setContentsMargins(18, 14, 18, 14)
        mv.addWidget(label("<b>Use existing partitions…</b>"))
        mv.addWidget(label("Dual boot, or keep a separate data partition. Make the partitions first (with KDE "
                           "Partition Manager or cfdisk).", "muted", wrap=True))
        self.cards["manual"] = manual
        self.lay.addWidget(manual)

        self.parts_box = QFrame()
        self.parts_box.setObjectName("box")
        g = QGridLayout(self.parts_box)
        g.setContentsMargins(18, 14, 18, 14)
        g.addWidget(label("Auxo ( / )", "muted"), 0, 0)
        self.root_part = QComboBox()
        g.addWidget(self.root_part, 0, 1)
        g.addWidget(label("Formatted: everything on it is deleted.", "hint"), 1, 1)
        self.efi_label = label("EFI system partition", "muted")
        g.addWidget(self.efi_label, 2, 0)
        self.efi_part = QComboBox()
        g.addWidget(self.efi_part, 2, 1)
        self.format_efi = QCheckBox("Format the EFI partition (only if it's new)")
        g.addWidget(self.format_efi, 3, 1)
        g.setColumnStretch(1, 1)
        parts = [p for d in self.disks for p in d["parts"]]
        for combo in (self.root_part, self.efi_part):
            combo.addItem("Pick a partition", "")
            for p in parts:
                text = f"{p['path']}  {disklib.human(p['size'])}  {p['fstype'] or 'empty'} {p['label']}".strip()
                combo.addItem(text + ("  (mounted)" if p["mountpoint"] else ""), p["path"])
                if p["mountpoint"]:
                    combo.model().item(combo.count() - 1).setEnabled(False)
        vfat = next((p["path"] for p in parts if p["fstype"] == "vfat"), "")
        if vfat:
            self.efi_part.setCurrentIndex(self.efi_part.findData(vfat))
        self.root_part.currentIndexChanged.connect(self.manual_changed)
        self.efi_part.currentIndexChanged.connect(self.manual_changed)
        self.format_efi.toggled.connect(lambda on: setattr(self.cfg, "format_efi", on))
        for w in (self.efi_label, self.efi_part, self.format_efi):
            w.setVisible(self.env.efi)
        self.lay.addWidget(self.parts_box)

        self.lay.addSpacing(6)
        self.lay.addWidget(label("Filesystem", "h3"))
        self.fs = QButtonGroup(self)
        for k, text in FILESYSTEMS.items():
            name, desc = text.split("—", 1)
            rb = QRadioButton(f"{name.strip()}  —  {desc.strip()}")
            rb.setProperty("key", k)
            rb.setChecked(k == self.cfg.filesystem)
            self.fs.addButton(rb)
            self.lay.addWidget(rb)
        self.fs.buttonToggled.connect(lambda b, on: on and setattr(self.cfg, "filesystem", b.property("key")))
        self.after = label("", "hint", wrap=True)
        self.lay.addWidget(self.after)
        # encryption (erase mode): off by default
        self.crypt_box = QFrame()
        cv = QVBoxLayout(self.crypt_box)
        cv.setContentsMargins(0, 6, 0, 0)
        self.encrypt = QCheckBox("Encrypt the disk  —  asks for a password every time the PC starts")
        self.encrypt.setChecked(self.cfg.encrypt)
        cv.addWidget(self.encrypt)
        row = QHBoxLayout()
        self.crypt_pw = QLineEdit(self.cfg.encrypt_password)
        self.crypt_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.crypt_pw.setPlaceholderText("Disk password (empty: the same as your login password)")
        self.crypt_pw2 = QLineEdit(self.cfg.encrypt_password)
        self.crypt_pw2.setEchoMode(QLineEdit.EchoMode.Password)
        self.crypt_pw2.setPlaceholderText("Again")
        row.addWidget(self.crypt_pw, 2)
        row.addWidget(self.crypt_pw2, 1)
        cv.addLayout(row)
        cv.addWidget(label("If you lose this password, nobody can get your files back. Not even Auxo.", "hint", wrap=True))
        self.encrypt.toggled.connect(self.crypt_changed)
        self.crypt_pw.textChanged.connect(self.crypt_changed)
        self.lay.addWidget(self.crypt_box)
        self.crypt_changed()
        first = next((d["path"] for d in self.disks if d["usable"]), None)
        self.choose(self.cfg.disk if self.cfg.mode == "erase" and self.cfg.disk else first or "manual")

    def choose(self, key):
        self.win.problem.setText("") if hasattr(self.win, "problem") else None
        for k, c in self.cards.items():
            c.set_checked(k == key)
        if key == "manual":
            self.cfg.mode = "manual"
            self.cfg.disk = ""
        else:
            self.cfg.mode, self.cfg.disk = "erase", key
        self.parts_box.setVisible(key == "manual")
        if hasattr(self, "crypt_box"):
            self.crypt_box.setVisible(key != "manual")
            self.crypt_changed()
        accent = ACCENTS.get(self.cfg.accent, ACCENTS["violet"])[0]
        for d in self.disks:
            self.cards[d["path"]].bar.set_disk(d, after=d["path"] == key, efi=self.env.efi, accent=accent)
        if key != "manual":
            d = next(d for d in self.disks if d["path"] == key)
            self.after.setText(f"After the install: {'a 1 GB EFI partition and ' if self.env.efi else ''}"
                               f"Auxo on the rest of {d['path']} ({disklib.human(d['size'])}). "
                               "Everything on this disk now is deleted.")
        else:
            self.after.setText("")
            self.manual_changed()

    def crypt_changed(self, *_a):
        on = self.encrypt.isChecked() and self.cfg.mode == "erase"
        self.cfg.encrypt = on
        self.cfg.encrypt_password = self.crypt_pw.text() if on else ""
        for w in (self.crypt_pw, self.crypt_pw2):
            w.setVisible(self.encrypt.isChecked())

    def manual_changed(self, *_a):
        self.win.problem.setText("") if hasattr(self.win, "problem") else None
        self.cfg.root_part = self.root_part.currentData() or ""
        self.cfg.efi_part = (self.efi_part.currentData() or "") if self.env.efi else ""
        fstype = next((p["fstype"] for d in self.disks for p in d["parts"] if p["path"] == self.cfg.efi_part), "")
        self.format_efi.setChecked(bool(self.cfg.efi_part) and fstype != "vfat")

    def problems(self):
        errs = [e for e in validate(InstallConfig(**{**self.cfg.__dict__, "username": "x", "password": "x"}),
                                    self.env.efi)]
        if self.cfg.encrypt and self.crypt_pw.text() != self.crypt_pw2.text():
            errs.append("The disk passwords don't match.")
        return errs


class DesktopPage(Page):
    title = "Desktop"
    heading = "Pick your desktop"
    intro = "All of them come riced by Auxo. You can install another one later in Auxo Settings."

    def build(self):
        # the Hyprland styles are desktops of their own here: easy to find, one click
        entries = []
        for k, d in DESKTOPS.items():
            if k == "hyprland":
                for style, (sname, sdesc, _rice) in STYLES.items():
                    name = f"Hyprland — {sname} style" + (" (the live session)" if style == "auxo" else "")
                    info = sdesc + "."
                    entries.append((f"hyprland:{style}", name, info, k, style))
            else:
                entries.append((k, d["name"], DESKTOP_INFO.get(k, ""), k, None))
        grid = QGridLayout()
        grid.setSpacing(12)
        self.cards, self.previews = {}, []
        for i, (key, name, info, desk, style) in enumerate(entries):
            card = Card(lambda key=key: self.choose_key(key))
            v = QVBoxLayout(card)
            v.setContentsMargins(16, 14, 16, 14)
            v.setSpacing(6)
            row = QHBoxLayout()
            row.addWidget(label(f"<b>{name}</b>"))
            row.addStretch(1)
            if desk in ONLINE_DESKTOPS:
                row.addWidget(label("needs internet" if self.env.online else "offline: Hyprland instead", "chip"))
            else:
                row.addWidget(label("installs offline", "chipon"))
            v.addLayout(row)
            if style:
                prev = StylePreview(style)
                self.previews.append(prev)
                v.addWidget(prev)
            v.addWidget(label(info, "muted", wrap=True))
            v.addStretch(1)
            self.cards[key] = card
            grid.addWidget(card, i // 2, i % 2)
        self.lay.addLayout(grid)
        self.choose(self.cfg.desktop, self.cfg.style)

    def choose_key(self, key):
        desk, _, style = key.partition(":")
        self.choose(desk, style or None)

    def choose(self, desk, style=None):
        self.cfg.desktop = desk
        if desk == "hyprland":
            self.cfg.style = style or self.cfg.style or "auxo"
        key = f"hyprland:{self.cfg.style}" if desk == "hyprland" else desk
        for k, c in self.cards.items():
            c.set_checked(k == key)

    def choose_style(self, style):
        self.choose("hyprland", style)

    def set_accent(self, accent):
        for p in self.previews:
            p.accent = accent
            p.update()


class LookPage(Page):
    title = "Look"
    heading = "Your colour"
    intro = ("One accent colour for the boot menu, login screen, terminal, bars and panels. The installer shows it "
             "as you pick.")

    def build(self):
        row = QHBoxLayout()
        row.setSpacing(14)
        self.swatches = {}
        for k, (c1, c2) in ACCENTS.items():
            card = Card(lambda k=k: self.choose(k))
            card.setFixedSize(112, 122)
            v = QVBoxLayout(card)
            v.setContentsMargins(10, 14, 10, 10)
            dot = QLabel()
            dot.setFixedSize(56, 56)
            dot.setStyleSheet(f"border-radius: 28px; background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
                              f"stop:0 {c1}, stop:1 {c2});")
            v.addWidget(dot, 0, Qt.AlignmentFlag.AlignHCenter)
            v.addWidget(label(k.capitalize()), 0, Qt.AlignmentFlag.AlignHCenter)
            self.swatches[k] = card
            row.addWidget(card)
        row.addStretch(1)
        self.lay.addLayout(row)
        self.lay.addSpacing(10)
        self.lay.addWidget(label("Light or dark mode, wallpaper, fonts, gaps and more are in Auxo Settings → Look "
                                 "after the install.", "muted", wrap=True))
        self.choose(self.cfg.accent)

    def choose(self, k):
        self.cfg.accent = k
        for key, c in self.swatches.items():
            c.set_checked(key == k)
        self.win.set_accent(k)


class SystemPage(Page):
    title = "System"
    heading = "Kernel and shell"
    intro = "The defaults are right for most people. Both can be switched any time."

    def build(self):
        self.lay.addWidget(label("Kernel", "h3"))
        self.kernel = QButtonGroup(self)
        for k, desc in KERNELS.items():
            rb = QRadioButton(f"{k}  —  {desc}" + ("" if k == "linux" or self.env.online else "  (needs internet)"))
            rb.setProperty("key", k)
            rb.setChecked(k == self.cfg.kernel)
            self.kernel.addButton(rb)
            self.lay.addWidget(rb)
        self.kernel.buttonToggled.connect(lambda b, on: on and setattr(self.cfg, "kernel", b.property("key")))
        self.lay.addSpacing(12)
        self.lay.addWidget(label("Shell", "h3"))
        self.shell = QButtonGroup(self)
        for k, desc in SHELL_INFO.items():
            rb = QRadioButton(f"{k}  —  {desc}")
            rb.setProperty("key", k)
            rb.setChecked(k == self.cfg.shell)
            self.shell.addButton(rb)
            self.lay.addWidget(rb)
        self.shell.buttonToggled.connect(lambda b, on: on and setattr(self.cfg, "shell", b.property("key")))


class AccountPage(Page):
    title = "Account"
    heading = "Who's using this computer?"
    intro = "You'll use your password to log in and for admin tasks (sudo)."

    def build(self):
        g = QGridLayout()
        g.setHorizontalSpacing(16)
        g.setVerticalSpacing(10)
        self.auto_user = self.auto_host = True
        self.fullname = QLineEdit(self.cfg.fullname)
        self.username = QLineEdit(self.cfg.username)
        self.hostname = QLineEdit(self.cfg.hostname)
        self.password = QLineEdit()
        self.password2 = QLineEdit()
        for w in (self.password, self.password2):
            w.setEchoMode(QLineEdit.EchoMode.Password)
        self.fullname.setPlaceholderText("Alex Smith")
        self.username.setPlaceholderText("alex")
        self.fullname.textEdited.connect(self.name_typed)
        self.username.textEdited.connect(lambda _t: (setattr(self, "auto_user", False), self.update_fields()))
        self.username.textChanged.connect(self.user_changed)
        self.hostname.textEdited.connect(lambda _t: (setattr(self, "auto_host", False), self.update_fields()))
        for w in (self.password, self.password2):
            w.textChanged.connect(self.update_fields)
        rows = [("Your name", self.fullname), ("Username", self.username), ("Password", self.password),
                ("Password again", self.password2), ("Computer name", self.hostname)]
        for i, (t, w) in enumerate(rows):
            g.addWidget(label(t, "muted"), i, 0)
            g.addWidget(w, i, 1)
        self.strength = QProgressBar()
        self.strength.setRange(0, 4)
        self.strength.setTextVisible(False)
        self.strength.setFixedHeight(6)
        g.addWidget(self.strength, 2, 2)
        self.strength_label = label("", "hint")
        g.addWidget(self.strength_label, 3, 2)
        g.setColumnStretch(1, 1)
        g.setColumnMinimumWidth(2, 150)
        self.lay.addLayout(g)
        self.root_check = QCheckBox("Set a separate root password (most people don't need one: root stays locked)")
        self.root_pw = QLineEdit()
        self.root_pw.setEchoMode(QLineEdit.EchoMode.Password)
        self.root_pw.setPlaceholderText("Root password")
        self.root_pw.setVisible(False)
        self.root_check.toggled.connect(self.root_pw.setVisible)
        self.root_pw.textChanged.connect(self.update_fields)
        self.root_check.toggled.connect(self.update_fields)
        self.lay.addSpacing(6)
        self.lay.addWidget(self.root_check)
        self.lay.addWidget(self.root_pw)
        self.errors = label("", "err", wrap=True)
        self.lay.addWidget(self.errors)
        self.shown_errors = False

    def name_typed(self, text):
        if self.auto_user:
            first = (text.strip().split() or [""])[0].lower()
            self.username.setText("".join(c for c in first if c.isalnum() or c in "-_")[:32])
        self.update_fields()

    def user_changed(self, text):
        if self.auto_host and text:
            self.hostname.setText(f"{text}-pc"[:63])
        self.update_fields()

    def update_fields(self, *_a):
        c = self.cfg
        c.fullname, c.username, c.hostname = self.fullname.text().strip(), self.username.text().strip(), \
            self.hostname.text().strip()
        c.password = self.password.text()
        c.root_password = self.root_pw.text() if self.root_check.isChecked() else ""
        pw = c.password
        score = sum((len(pw) >= 8, len(pw) >= 12, any(ch.isdigit() for ch in pw) and any(ch.isalpha() for ch in pw),
                     any(not ch.isalnum() for ch in pw))) if pw else 0
        self.strength.setValue(score)
        self.strength_label.setText(["", "Weak", "Okay", "Good", "Strong"][score])
        if self.shown_errors:
            self.problems()

    def problems(self):
        errs = validate_user(self.cfg, self.password2.text())
        if self.root_check.isChecked() and not self.root_pw.text():
            errs.append("Root password is empty: untick the box to keep root locked.")
        self.shown_errors = True
        self.errors.setText("\n".join(errs))
        for w, bad in ((self.username, any(e.startswith("Username") for e in errs)),
                       (self.password, any(e.startswith("Password") for e in errs)),
                       (self.password2, any("match" in e for e in errs)),
                       (self.hostname, any(e.startswith("Computer") for e in errs))):
            w.setProperty("bad", bad)
            repolish(w)
        return errs


class ExtrasPage(Page):
    title = "Extras"
    heading = "Extras"
    intro = "All optional. Each one can be switched on or off later in Auxo Settings."

    def build(self):
        self.boxes = {}
        for k, text in EXTRAS.items():
            cb = QCheckBox(text)
            cb.toggled.connect(self.sync)
            self.boxes[k] = cb
            self.lay.addWidget(cb)
        self.hint = label("", "hint", wrap=True)
        self.lay.addWidget(self.hint)

    def enter(self):
        btrfs = self.cfg.filesystem == "btrfs"
        for k, cb in self.boxes.items():
            text = EXTRAS[k]
            if k == "snapshots" and not btrfs:
                text += "  (needs btrfs)"
            if k in ("gaming", "flatpak", "discord") and not self.env.online:
                text += "  (needs internet)"
            cb.blockSignals(True)
            cb.setText(text)
            cb.setEnabled(not (k == "snapshots" and not btrfs))
            cb.setChecked(k in self.cfg.extras and cb.isEnabled())
            cb.blockSignals(False)
        self.sync()

    def sync(self, *_a):
        self.cfg.extras = [k for k, cb in self.boxes.items() if cb.isChecked() and cb.isEnabled()]
        self.hint.setText("" if self.env.online else "You're offline: the extras that need internet are skipped. "
                          "Add them later in Auxo Settings.")


class ReviewPage(Page):
    title = "Summary"
    heading = "Ready to install"
    intro = "Check everything. Nothing has been changed yet."

    def build(self):
        self.box = QFrame()
        self.box.setObjectName("box")
        self.grid = QGridLayout(self.box)
        self.grid.setContentsMargins(20, 16, 20, 16)
        self.grid.setHorizontalSpacing(24)
        self.grid.setVerticalSpacing(8)
        self.lay.addWidget(self.box)
        self.danger = QFrame()
        self.danger.setObjectName("danger")
        dl = QHBoxLayout(self.danger)
        dl.setContentsMargins(16, 12, 16, 12)
        self.danger_text = label("", wrap=True)
        dl.addWidget(self.danger_text)
        self.lay.addWidget(self.danger)
        self.notes = label("", "warn", wrap=True)
        self.errors = label("", "err", wrap=True)
        self.lay.addWidget(self.notes)
        self.lay.addWidget(self.errors)

    def enter(self):
        while self.grid.count():
            self.grid.takeAt(0).widget().deleteLater()
        friendly = {"Desktop": DESKTOPS.get(self.cfg.desktop, {}).get("name", self.cfg.desktop) +
                    (f" — {STYLES[self.cfg.style][0]} style" if self.cfg.desktop == "hyprland" else ""),
                    "Language": dict(LOCALES).get(self.cfg.locale, self.cfg.locale),
                    "Keyboard": dict(KEYBOARDS).get(self.cfg.keyboard, self.cfg.keyboard),
                    "Accent": self.cfg.accent.capitalize(),
                    "Extras": ", ".join(EXTRAS[x].split(" (")[0] for x in self.cfg.extras) or "none"}
        for i, (k, v) in enumerate(describe(self.cfg, self.env)):
            self.grid.addWidget(label(k, "muted"), i, 0, Qt.AlignmentFlag.AlignTop)
            self.grid.addWidget(label(friendly.get(k, v), wrap=True), i, 1)
        self.grid.setColumnStretch(1, 1)
        if self.cfg.mode == "erase":
            self.danger_text.setText(f"<b>Everything on {self.cfg.disk} will be deleted.</b> This can't be undone.")
        else:
            self.danger_text.setText(f"<b>{self.cfg.root_part} will be formatted.</b> Everything on it is deleted. "
                                     "Your other partitions are kept.")
        _steps, notes = build_plan(self.cfg, self.env)
        self.notes.setText("\n".join("• " + n for n in notes))
        errs = validate(self.cfg, self.env.efi)
        self.errors.setText("\n".join("✗ " + e for e in errs))

    def problems(self):
        return validate(self.cfg, self.env.efi)


class InstallPage(Page):
    title = "Install"

    def build(self):
        self.heading_label = label("Installing Auxo", "h2")
        self.lay.addWidget(self.heading_label)
        self.now = label("Starting…", "muted")
        self.lay.addWidget(self.now)
        row = QHBoxLayout()
        self.bar = QProgressBar()
        self.bar.setRange(0, 1000)
        self.bar.setTextVisible(False)
        self.bar.setFixedHeight(12)
        row.addWidget(self.bar, 1)
        self.pct = label("0%", "h3")
        self.pct.setMinimumWidth(48)
        self.pct.setAlignment(Qt.AlignmentFlag.AlignRight)
        row.addWidget(self.pct)
        self.lay.addLayout(row)
        self.steps_box = QVBoxLayout()
        self.steps_box.setSpacing(4)
        self.lay.addLayout(self.steps_box)
        self.tip_box = QFrame()
        self.tip_box.setObjectName("box")
        tl = QVBoxLayout(self.tip_box)
        tl.setContentsMargins(18, 14, 18, 14)
        tl.addWidget(label("Did you know?", "h3"))
        self.tip = label(TIPS[0], "muted", wrap=True)
        tl.addWidget(self.tip)
        self.lay.addWidget(self.tip_box)
        self.details = QPushButton("Show details")
        self.details.setObjectName("link")
        self.details.clicked.connect(self.toggle_log)
        self.lay.addWidget(self.details)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(180)
        self.log.setMaximumBlockCount(3000)
        self.log.setVisible(False)
        self.lay.addWidget(self.log)
        self.step_labels = []
        self.tip_i = 0
        self.tips = QTimer(self)
        self.tips.timeout.connect(self.next_tip)

    def toggle_log(self):
        self.log.setVisible(not self.log.isVisible())
        self.details.setText("Hide details" if self.log.isVisible() else "Show details")

    def next_tip(self):
        self.tip_i = (self.tip_i + 1) % len(TIPS)
        self.tip.setText(TIPS[self.tip_i])

    def set_steps(self, titles):
        for lab in self.step_labels:
            lab.deleteLater()
        self.step_labels = []
        for t in titles:
            lab = label("○  " + t, "steplater")
            self.steps_box.addWidget(lab)
            self.step_labels.append(lab)

    def set_step(self, i):
        for j, lab in enumerate(self.step_labels):
            title = lab.text()[3:]
            mark, name = ("✓", "stepdone") if j < i else (("●", "stepnow") if j == i else ("○", "steplater"))
            lab.setText(f"{mark}  {title}")
            lab.setObjectName(name)
            repolish(lab)
        if 0 <= i < len(self.step_labels):
            self.now.setText(self.step_labels[i].text()[3:] + "…")

    def set_pct(self, p):
        self.bar.setValue(int(p * 1000))
        self.pct.setText(f"{int(p * 100)}%")

    def add_line(self, line):
        self.log.appendPlainText(line)


class DonePage(Page):
    title = "Done"

    def build(self):
        self.big = label("", "h1")
        self.lay.addWidget(self.big)
        self.text = label("", wrap=True)
        self.lay.addWidget(self.text)
        self.notes = label("", "warn", wrap=True)
        self.lay.addWidget(self.notes)
        row = QHBoxLayout()
        self.reboot = QPushButton("Restart now")
        self.reboot.setObjectName("primary")
        self.reboot.clicked.connect(self.win.restart)
        self.close_btn = QPushButton("Keep exploring")
        self.close_btn.clicked.connect(self.win.close)
        self.log_btn = QPushButton("Show the log")
        self.log_btn.clicked.connect(lambda: self.win.show_log())
        row.addWidget(self.reboot)
        row.addWidget(self.close_btn)
        row.addWidget(self.log_btn)
        row.addStretch(1)
        self.lay.addSpacing(8)
        self.lay.addLayout(row)
        self.heart = label("♥  <b>Auxo supports cancer research.</b> If Auxo is useful to you, give to the Terry Fox "
                           "Foundation: terryfox.org", "muted", wrap=True)
        self.lay.addSpacing(16)
        self.lay.addWidget(self.heart)

    def show_result(self, ok, notes, error):
        if ok:
            self.big.setText("Auxo is installed")
            self.text.setText("Remove the USB stick and restart to start Auxo. Change anything later in Auxo "
                              "Settings, and update with auxo-update.")
        else:
            self.big.setText("The install stopped")
            self.text.setText(f"Something went wrong:\n\n{error}\n\nThe full log is in {LOG}. Your disk may be partly "
                              "written: fix the problem and run the installer again.")
        self.reboot.setVisible(ok)
        self.close_btn.setText("Keep exploring" if ok else "Close")
        self.heart.setVisible(ok)
        self.notes.setText("\n".join("• " + n for n in notes))


# ── the window ────────────────────────────────────────────────────────
class Installer(QWidget):
    PAGES = [WelcomePage, RegionPage, DiskPage, DesktopPage, LookPage, SystemPage, AccountPage, ExtrasPage,
             ReviewPage, InstallPage, DonePage]

    def __init__(self, cfg, env, dry_run=False, disks=None, timezones=None, installer=None, extra_args=()):
        super().__init__()
        self.cfg, self.env, self.dry_run = cfg, env, dry_run
        self.disks = disks if disks is not None else disklib.probe()
        self.timezones = timezones or list_timezones()
        self.installer = installer or os.path.join(HERE, "auxo-installer")
        self.extra_args = list(extra_args)
        self.touched_timezone = False
        self.signals = Signals()
        self.signals.online.connect(self.online_changed)
        self.proc = None
        self.result = None
        self.cfg_file = None
        self.buf = ""
        self.setWindowTitle("Install Auxo Linux" + (" (dry run)" if dry_run else ""))
        self.setWindowIcon(QIcon.fromTheme("auxo-logo"))
        self.setMinimumSize(1040, 700)
        self.accent = ACCENTS["blood"]

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        side = QFrame()
        side.setObjectName("side")
        side.setFixedWidth(240)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(26, 30, 20, 24)
        sl.setSpacing(12)
        top = QHBoxLayout()
        self.logo = Logo(36)
        top.addWidget(self.logo)
        top.addWidget(label("<b>AUXO</b> INSTALL", "h3"))
        top.addStretch(1)
        sl.addLayout(top)
        sl.addSpacing(22)
        self.step_labels = []
        for cls in self.PAGES[:-1]:
            lab = label(cls.title, "steplater")
            sl.addWidget(lab)
            self.step_labels.append(lab)
        sl.addStretch(1)
        # Axo, the Auxo helper, explains each step
        self.axo_pic = QLabel()
        self.axo_pic.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        sl.addWidget(self.axo_pic)
        self.axo_text = label("", "bubbletext", wrap=True)
        self.axo_bubble = QFrame()
        self.axo_bubble.setObjectName("bubble")
        bl = QVBoxLayout(self.axo_bubble)
        bl.setContentsMargins(12, 10, 12, 10)
        bl.addWidget(self.axo_text)
        sl.addWidget(self.axo_bubble)
        self.axo_tip = 0
        self.axo_timer = QTimer(self)
        self.axo_timer.timeout.connect(self.axo_next_tip)
        if dry_run:
            sl.addWidget(label("Dry run: no disk is touched", "warn", wrap=True))
        root.addWidget(side)

        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(0)
        self.stack = QStackedWidget()
        self.pages = [cls(self) for cls in self.PAGES]
        for p in self.pages:
            self.stack.addWidget(p)
        main.addWidget(self.stack, 1)
        foot = QHBoxLayout()
        foot.setContentsMargins(48, 12, 48, 24)
        self.problem = label("", "err", wrap=True)
        foot.addWidget(self.problem, 1)
        self.back = QPushButton("Back")
        self.back.clicked.connect(self.go_back)
        self.next = QPushButton("Next")
        self.next.setObjectName("primary")
        self.next.clicked.connect(self.go_next)
        self.next.setDefault(True)
        foot.addWidget(self.back)
        foot.addWidget(self.next)
        self.footer = QWidget()
        self.footer.setLayout(foot)
        main.addWidget(self.footer)
        root.addLayout(main, 1)
        self.set_accent(cfg.accent)
        self.show_page(0)
        if self.env.online and not os.environ.get("AUXO_TEST_DISKS"):
            threading.Thread(target=self._guess_timezone, daemon=True).start()

    # theme
    def set_accent(self, name):
        self.accent = ACCENTS.get(name, ACCENTS["violet"])
        self.setStyleSheet(stylesheet(self.accent[0]))
        for logo in self.findChildren(Logo):
            logo.accent = self.accent
            logo.update()
        if hasattr(self, "pages"):
            self.pages[3].set_accent(self.accent)
            disk = self.pages[2]
            disk.choose(self.cfg.disk if self.cfg.mode == "erase" and self.cfg.disk else "manual")
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(BG))
        g = QRadialGradient(QPointF(self.width() * 0.85, -40), self.width() * 0.6)
        c = QColor(self.accent[0])
        c.setAlpha(46)
        g.setColorAt(0, c)
        g.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), g)
        g2 = QRadialGradient(QPointF(self.width() * 0.3, self.height() + 60), self.width() * 0.5)
        c2 = QColor(self.accent[1])
        c2.setAlpha(26)
        g2.setColorAt(0, c2)
        g2.setColorAt(1, QColor(0, 0, 0, 0))
        p.fillRect(self.rect(), g2)
        p.end()

    # navigation
    AXO = {
        "Welcome": ("Hi, I'm Axo! I'll walk you through installing Auxo. Nothing changes until the very last step.", "wave"),
        "Region": ("Pick your language, keyboard and time zone. Try typing in the keyboard box to test it.", "happy"),
        "Disk": ("This is the big one: where Auxo goes. 'Erase disk' wipes it; 'Alongside' keeps your other system.",
                 "think"),
        "Desktop": ("Hyprland with the Auxo Shell is my home. GNOME, Sway and friends are here too.", "happy"),
        "Look": ("Every accent has its own world. You can change it any time later.", "happy"),
        "System": ("Not sure? The defaults are good. LTS kernels are the calm, steady choice.", "think"),
        "Account": ("Your name and password. Remember the password: you'll need it to change system settings.", "think"),
        "Extras": ("Drivers, Steam, Flatpak, snapshots… snapshots are an undo button for updates. I like those.", "happy"),
        "Summary": ("Last look! When you press Install, I get to work on your disk.", "think"),
        "Install": ("Installing… Here are some tips while you wait.", "happy"),
        "Done": ("All done! Restart, take out the USB, and I'll see you on your new desktop.", "happy"),
    }

    def axo_say(self, text, mood):
        self.axo_text.setText(text)
        self.axo_pic.setPixmap(U.axo(mood, 112))

    def axo_next_tip(self):
        self.axo_tip = (self.axo_tip + 1) % len(U.AXO_TIPS)
        self.axo_say("While you wait: " + U.AXO_TIPS[self.axo_tip], ("happy", "think", "wave")[self.axo_tip % 3])

    def show_page(self, i):
        self.index = i
        page = self.pages[i]
        page.enter()
        text, mood = self.AXO.get(page.title, ("", "wave"))
        self.axo_say(text, mood)
        if page.title == "Install":
            self.axo_timer.start(9000)
        else:
            self.axo_timer.stop()
        self.stack.setCurrentIndex(i)
        for j, lab in enumerate(self.step_labels):
            name = "stepdone" if j < i else ("stepnow" if j == i else "steplater")
            lab.setText(("✓  " if j < i else ("●  " if j == i else "    ")) + self.PAGES[j].title)
            lab.setObjectName(name)
            repolish(lab)
        installing = isinstance(page, (InstallPage, DonePage))
        self.footer.setVisible(not installing)
        self.back.setEnabled(i > 0)
        review = isinstance(page, ReviewPage)
        self.next.setText("Install" if review else "Next")
        self.next.setObjectName("dangerbtn" if review else "primary")
        repolish(self.next)
        self.problem.setText("")

    def go_back(self):
        if self.index > 0:
            self.show_page(self.index - 1)

    def go_next(self):
        page = self.pages[self.index]
        errs = page.problems()
        if errs:
            self.problem.setText(errs[0])
            self.axo_say("Oops, one thing first: " + errs[0][0].lower() + errs[0][1:], "oops")
            return
        if isinstance(page, ReviewPage):
            if self.confirm():
                self.start_install()
            return
        self.show_page(self.index + 1)

    def confirm(self):
        what = (f"Everything on {self.cfg.disk} will be deleted." if self.cfg.mode == "erase"
                else f"{self.cfg.root_part} will be formatted.")
        box = QMessageBox(QMessageBox.Icon.Warning, "Install Auxo now?", f"{what}\n\nThis can't be undone.",
                          parent=self)
        install = box.addButton("Install", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Go back", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is install

    # network
    def check_online(self):
        threading.Thread(target=lambda: self.signals.online.emit(online()), daemon=True).start()

    def online_changed(self, on):
        self.env.online = on
        self.pages[0].show_online()

    def _guess_timezone(self):
        try:
            import urllib.request
            tz = urllib.request.urlopen("http://ip-api.com/line/?fields=timezone", timeout=4).read().decode().strip()
            if tz:
                self.signals.timezone.emit(tz)
        except Exception:  # noqa: BLE001 — a guess; the list is right there anyway
            pass

    # the install
    def command(self):
        args = [self.installer, "--config", self.cfg_file, "--no-tui", "--progress"] + self.extra_args
        if self.dry_run:
            args.append("--dry-run")
        if not self.env.online:
            args.append("--offline")
        if not self.env.efi:
            args.append("--bios")
        argv = [sys.executable, *args]
        if not self.dry_run and os.geteuid() != 0:
            if shutil.which("sudo") and subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode == 0:
                argv = ["sudo", "-n", *argv]
            elif shutil.which("pkexec"):
                argv = ["pkexec", *argv]
            else:
                argv = ["sudo", "-n", *argv]
        return argv

    def start_install(self):
        fd, self.cfg_file = tempfile.mkstemp(prefix="auxo-install-", suffix=".json")
        with os.fdopen(fd, "w") as f:                      # mkstemp: only you (and root) can read it
            json.dump(self.cfg.to_dict(redact=False), f)
        page = self.pages[9]
        steps, _notes = build_plan(self.cfg, self.env)
        page.set_steps([s.title for s in steps])
        page.set_step(0)
        page.tips.start(9000)
        self.show_page(9)
        argv = self.command()
        page.add_line("$ " + " ".join(a if a != self.cfg_file else "<your answers>" for a in argv))
        self.proc = QProcess(self)
        self.proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.proc.readyReadStandardOutput.connect(self.read_output)
        self.proc.finished.connect(self.finished)
        self.proc.errorOccurred.connect(lambda _e: self.proc.state() == QProcess.ProcessState.NotRunning and
                                        self.finished(127, None))
        self.result = {"notes": [], "error": None, "done": False}
        self.proc.start(argv[0], argv[1:])

    def read_output(self):
        self.buf += bytes(self.proc.readAllStandardOutput()).decode(errors="replace")
        *lines, self.buf = self.buf.split("\n")
        page = self.pages[9]
        for line in lines:
            line = line.rstrip("\r")
            if line.startswith("@@"):
                tag, _, value = line[2:].partition(" ")
                try:
                    value = json.loads(value)
                except ValueError:
                    continue
                if tag == "steps":
                    page.set_steps(value)
                elif tag == "step":
                    page.set_step(value)
                elif tag == "pct":
                    page.set_pct(value)
                elif tag == "notes":
                    self.result["notes"] += value
                elif tag == "error":
                    self.result["error"] = value
                elif tag == "done":
                    self.result["done"] = True
                    self.result["notes"] = list(dict.fromkeys(self.result["notes"] + value))
            elif line.strip():
                page.add_line(line)

    def finished(self, code, _status):
        if self.result is None or self.result.get("finished"):
            return
        self.result["finished"] = True
        self.read_output()
        page = self.pages[9]
        page.tips.stop()
        if self.cfg_file:
            try:
                os.unlink(self.cfg_file)
            except OSError:
                pass
        ok = code == 0 and self.result["done"]
        if ok:
            page.set_step(len(page.step_labels))
            page.set_pct(1.0)
        error = self.result["error"] or (None if ok else
                                         ("couldn't get admin rights to install (sudo/pkexec)" if code in (126, 127)
                                          else f"the installer stopped (exit {code})"))
        self.pages[10].show_result(ok, self.result["notes"], error)
        self.show_page(10)
        if not ok:
            self.axo_say("Oh no, something went wrong. The message above says what; nothing is lost from the USB, "
                         "so you can try again.", "oops")

    def restart(self):
        if self.dry_run:
            self.close()
            return
        for argv in (["loginctl", "reboot"], ["sudo", "-n", "reboot"]):
            if shutil.which(argv[0]) and subprocess.run(argv).returncode == 0:
                return

    def show_log(self):
        page = self.pages[9]
        self.show_page(9)
        if not page.log.isVisible():
            page.toggle_log()
        page.heading_label.setText("Install log")
        self.footer.setVisible(True)
        self.next.setVisible(False)
        self.back.setEnabled(True)
        self.back.clicked.disconnect()
        self.back.clicked.connect(lambda: (self.next.setVisible(True), self.back.clicked.disconnect(),
                                           self.back.clicked.connect(self.go_back), self.show_page(10)))

    def closeEvent(self, e):
        if self.proc and self.proc.state() != QProcess.ProcessState.NotRunning:
            QMessageBox.warning(self, "Installing", "Auxo is being installed. Please wait until it's done.")
            e.ignore()
            return
        super().closeEvent(e)


def main(dry_run=False, config=None, bios=False, offline=False, disks=None, timezones=None):
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("Install Auxo Linux")
    app.setDesktopFileName("auxo-install")
    U.setup(app)
    cfg = InstallConfig(**json.load(open(config))) if config else InstallConfig()
    env = Env(efi=disklib.is_efi() and not bios, efi_bits=disklib.efi_bits(), online=False if offline else online(),
              offline_drivers=has_offline_drivers())
    if disks is None and os.environ.get("AUXO_TEST_DISKS"):      # the test-suite's fake disks
        disks = disklib.parse_lsblk(json.load(open(os.environ["AUXO_TEST_DISKS"])))
    w = Installer(cfg, env, dry_run=dry_run, disks=disks, timezones=timezones)
    if os.environ.get("AUXO_LIVE") or os.path.exists("/etc/auxo/live"):
        w.showMaximized()
    else:
        w.resize(1120, 760)
        w.show()
    return app.exec()
