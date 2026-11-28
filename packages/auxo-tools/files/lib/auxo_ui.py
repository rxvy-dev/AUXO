"""Bloodmoon: the AUXO 5 design language for Auxo's own apps (Settings, Welcome, App Store, Installer).

Dark and sharp. Near-black surfaces, 1px lines, small square corners, pixel type everywhere
(Pixelify Sans for the UI, Departure Mono for tags and code) and one loud accent. The accent
is the same one the Auxo Shell paints with: ~/.config/auxo/palette.json (from your wallpaper,
or your Auxo accent), so the apps and the desktop always match, and recolour live.

    import auxo_ui as U
    U.setup(app)                       # fonts + app font
    w.setStyleSheet(U.qss())           # the shared stylesheet (object names below)
    U.watch(w, lambda: w.setStyleSheet(U.qss()))

Object names: h1 h2 h3 sub muted tag | card box danger | primary dangerbtn link nav | search
"""
import glob
import json
import os

FONT = "Pixelify Sans"
MONO = "Departure Mono"
FONT_DIRS = ["/usr/share/fonts/auxo",
             os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "share/fonts/auxo")]
PALETTE = os.path.expanduser("~/.config/auxo/palette.json")
BASE = {"bg": "#08080a", "bg2": "#111114", "bg3": "#1a191d", "line": "#2a282e", "fg": "#ecebee",
        "muted": "#8a8590", "urgent": "#ff3b4a", "accent": "#e11d2e", "accent2": "#ff5a3c", "accentFg": "#ffffff"}
OK, WARN = "#3ddc84", "#ffb020"

# The Auxo mark as pixel art: exactly auxo-fetch's logo (quadrant blocks, 2×2 pixels per character),
# so the apps, the terminal and the boot screen all show the same mark. tests/test-features.py checks.
LOGO = [
    "       ▗▟▙▖       ",
    "        ▀▀        ",
    "        ▟▙        ",
    "      ▗▟▛▜▙▖      ",
    "     ▗█▛  ▜█▖     ",
    "    ▗█▛    ▜█▖    ",
    "   ▗█▛ ▄   ▟██▖   ",
    "  ▗█▀▄█▀▜▄▛▘ ▀█▄  ",
    " ▟█▘▟▀        ▝█▙ ",
    "▟█▘            ▝█▙",
    "▀▘              ▝▀",
]
# quadrant character → (top-left, top-right, bottom-left, bottom-right)
QUADS = {" ": "0000", "▘": "1000", "▝": "0100", "▖": "0010", "▗": "0001", "▀": "1100", "▄": "0011",
         "▌": "1010", "▐": "0101", "▚": "1001", "▞": "0110", "▙": "1011", "▟": "0111", "▛": "1110",
         "▜": "1101", "█": "1111"}


def logo_bits(art=None):
    """The logo as rows of 0/1 pixels (twice the characters' width and height)."""
    rows = []
    for line in art or LOGO:
        top, bottom = [], []
        for ch in line:
            q = QUADS.get(ch, "0000")
            top += [q[0] == "1", q[1] == "1"]
            bottom += [q[2] == "1", q[3] == "1"]
        rows += [top, bottom]
    return rows


def colors(accent=None):
    """The palette the shell uses; `accent` (hex) overrides it (the installer has no user palette yet)."""
    c = dict(BASE)
    try:
        with open(PALETTE) as f:
            c.update({k: v for k, v in json.load(f).items() if isinstance(v, str)})
    except (OSError, ValueError):
        pass
    if accent:
        c["accent"] = accent
        try:
            from auxo_accents import ACCENTS
            c["accent2"] = next((b for a, b in ACCENTS.values() if a.lower() == accent.lower()), accent)
        except ImportError:
            c["accent2"] = accent
    return c


def rgba(hex_color, a):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{a})"


_loaded = []


def load_fonts():
    """Register the pixel fonts with Qt (once; they ship with auxo-tools in /usr/share/fonts/auxo)."""
    if _loaded:
        return
    from PyQt6.QtGui import QFontDatabase
    from PyQt6.QtWidgets import QApplication
    if QApplication.instance() is None:
        return
    for d in FONT_DIRS:
        for f in sorted(glob.glob(os.path.join(d, "*.[ot]tf"))):
            QFontDatabase.addApplicationFont(f)
    _loaded.append(True)


def setup(app, size=10.5):
    """Load the pixel fonts and make Pixelify Sans the app font."""
    from PyQt6.QtGui import QFont
    load_fonts()
    f = QFont(FONT)
    f.setPointSizeF(size)
    f.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    app.setFont(f)
    return f


def qss(c=None, accent=None):
    """The shared Bloodmoon stylesheet."""
    load_fonts()
    c = c or colors(accent)
    a, a2, bg, bg2, bg3, line, fg, mut = (c["accent"], c["accent2"], c["bg"], c["bg2"], c["bg3"], c["line"],
                                          c["fg"], c["muted"])
    on = c.get("accentFg", "#ffffff")
    return f"""
    QWidget {{ background: {bg}; color: {fg}; font-family: "{FONT}"; font-size: 10.5pt;
               selection-background-color: {a}; selection-color: {on}; }}
    QLabel {{ background: transparent; }}
    QLabel#h1 {{ font-size: 22pt; font-weight: 700; letter-spacing: 1px; }}
    QLabel#h2 {{ font-size: 13pt; font-weight: 700; margin-top: 10px; }}
    QLabel#h3 {{ font-size: 11.5pt; font-weight: 600; }}
    QLabel#sub, QLabel#muted, QLabel#hint, QLabel#reach {{ color: {mut}; }}
    QLabel#hint, QLabel#reach {{ font-size: 9pt; }}
    QLabel#tag {{ color: {a}; font-family: "{MONO}"; font-size: 9pt; letter-spacing: 2px; }}
    QLabel#err, QLabel#bad {{ color: {c["urgent"]}; }}
    QLabel#ok {{ color: {OK}; }} QLabel#warn {{ color: {WARN}; }}
    QLabel#flash {{ color: {a}; }}
    QFrame#card, QFrame#box, QFrame#appcard {{ background: {bg2}; border: 1px solid {line}; border-radius: 4px; }}
    QFrame#card:hover, QFrame#appcard:hover {{ border-color: {rgba(a, 0.7)}; }}
    QFrame#card[current="true"], QFrame#card[checked="true"] {{ border: 1px solid {a}; border-left: 4px solid {a};
                                                               background: {rgba(a, 0.07)}; }}
    QFrame#card QLabel, QFrame#box QLabel, QFrame#appcard QLabel {{ background: transparent; border: none; }}
    QFrame#danger {{ background: {rgba(c["urgent"], 0.08)}; border: 1px solid {rgba(c["urgent"], 0.6)}; border-radius: 4px; }}
    QFrame#side, #side, #nav {{ background: {bg}; border: none; border-right: 1px solid {line}; }}
    QPushButton {{ background: {bg3}; border: 1px solid {line}; border-radius: 3px; padding: 7px 16px; }}
    QPushButton:hover {{ border-color: {a}; color: {fg}; }}
    QPushButton:pressed {{ background: {rgba(a, 0.25)}; }}
    QPushButton:disabled {{ color: {rgba(mut, 0.6)}; border-color: {rgba(line, 0.6)}; }}
    QPushButton:checked, QPushButton#primary, QPushButton#install {{ background: {a}; color: {on}; border: 1px solid {a};
                                                                    font-weight: 700; }}
    QPushButton#primary:hover, QPushButton#install:hover {{ background: {a2}; border-color: {a2}; }}
    QPushButton#primary:disabled {{ background: {rgba(a, 0.3)}; color: {rgba(on, 0.6)}; }}
    QPushButton#dangerbtn {{ background: {c["urgent"]}; color: #ffffff; border: none; font-weight: 700; }}
    QPushButton#mood {{ padding: 2px; background: {bg2}; }}
    QPushButton#mood:checked {{ background: {a}; border: 1px solid {a}; }}
    QPushButton#remove {{ color: {c["urgent"]}; }}
    QPushButton#link {{ background: transparent; border: none; color: {a}; padding: 2px; text-align: left; }}
    QPushButton#link:hover {{ text-decoration: underline; }}
    QPushButton#nav {{ background: transparent; border: none; border-left: 3px solid transparent; border-radius: 0;
                       padding: 9px 14px; text-align: left; }}
    QPushButton#nav:hover {{ background: {bg2}; }}
    QPushButton#nav:checked {{ background: {rgba(a, 0.12)}; color: {fg}; border-left: 3px solid {a}; }}
    QListWidget#nav::item {{ padding: 7px 12px; margin: 1px 0; border-left: 3px solid transparent; color: {mut}; }}
    QListWidget#nav::item:selected {{ background: {rgba(a, 0.12)}; color: {fg}; border-left: 3px solid {a}; }}
    QListWidget#nav::item:hover:!selected {{ background: {bg2}; color: {fg}; }}
    QListWidget#nav {{ outline: 0; }}
    QLineEdit, QComboBox, QSpinBox, QFontComboBox, QPlainTextEdit, QTextBrowser, QListWidget {{
        background: {bg2}; border: 1px solid {line}; border-radius: 3px; padding: 6px 10px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QListWidget:focus {{ border-color: {a}; }}
    QLineEdit[bad="true"] {{ border-color: {c["urgent"]}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{ background: {bg2}; border: 1px solid {a}; selection-background-color: {rgba(a, 0.3)};
                                  selection-color: {fg}; outline: none; }}
    QListWidget {{ outline: none; }}
    QListWidget::item {{ padding: 6px 10px; }}
    QListWidget::item:selected {{ background: {rgba(a, 0.2)}; color: {fg}; border-left: 3px solid {a}; }}
    QListWidget::item:hover {{ background: {bg3}; }}
    QPlainTextEdit, #log {{ font-family: "{MONO}"; font-size: 9.5pt; color: {mut}; }}
    QSlider::groove:horizontal {{ height: 4px; background: {line}; }}
    QSlider::sub-page:horizontal {{ background: {a}; }}
    QSlider::handle:horizontal {{ background: {fg}; width: 10px; height: 16px; margin: -6px 0; border-radius: 0; }}
    QCheckBox, QRadioButton {{ spacing: 10px; background: transparent; }}
    QCheckBox::indicator, QRadioButton::indicator {{ width: 14px; height: 14px; border: 2px solid {line}; background: {bg2};
                                                    border-radius: 0; }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {a}; border-color: {a}; }}
    QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {a}; }}
    QProgressBar {{ background: {bg3}; border: 1px solid {line}; border-radius: 0; height: 12px; text-align: center;
                    color: transparent; }}
    QProgressBar::chunk {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {a}, stop:1 {a2}); }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {line}; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: {a}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar:horizontal {{ height: 0; }}
    QToolTip {{ background: {bg}; color: {fg}; border: 1px solid {a}; padding: 5px; }}
    QToolButton {{ background: transparent; color: {mut}; border: none; }}
    QToolButton:hover {{ color: {fg}; }}
    QMenu {{ background: {bg}; border: 1px solid {a}; padding: 4px; }}
    QMenu::item {{ padding: 6px 18px; }}
    QMenu::item:selected {{ background: {rgba(a, 0.2)}; }}
    """


def tag(text):
    """A small mono label in the accent: // SETTINGS"""
    from PyQt6.QtWidgets import QLabel
    lab = QLabel("// " + text.upper())
    lab.setObjectName("tag")
    return lab


def watch(widget, fn):
    """Call fn() when the shell's palette changes (new wallpaper → new accent), so the app recolours."""
    from PyQt6.QtCore import QFileSystemWatcher, QTimer
    w = QFileSystemWatcher(widget)
    d = os.path.dirname(PALETTE)
    for p in (PALETTE, d):
        if os.path.exists(p):
            w.addPath(p)
    timer = QTimer(widget)
    timer.setSingleShot(True)
    timer.setInterval(250)

    def fire():
        if os.path.exists(PALETTE) and PALETTE not in w.files():
            w.addPath(PALETTE)
        fn()
    timer.timeout.connect(fire)
    w.fileChanged.connect(lambda _p: timer.start())
    w.directoryChanged.connect(lambda _p: timer.start())
    widget._auxo_palette_watch = w
    return w


def pixel_logo(size=48, accent=None):
    """auxo-fetch's logo as a crisp pixel-art QPixmap `size` px wide (accent2 at the top → accent)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPainter, QPixmap
    c = colors(accent)
    bits = logo_bits()
    cols, rows = len(bits[0]), len(bits)
    cell = max(1, size // cols)
    pm = QPixmap(cols * cell, rows * cell)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    top, bottom = QColor(c["accent2"]), QColor(c["accent"])
    for y, row in enumerate(bits):
        t = y / max(1, rows - 1)
        col = QColor(int(top.red() + (bottom.red() - top.red()) * t), int(top.green() + (bottom.green() - top.green()) * t),
                     int(top.blue() + (bottom.blue() - top.blue()) * t))
        for x, on in enumerate(row):
            if on:
                p.fillRect(x * cell, y * cell, cell, cell, col)
    p.end()
    return pm


# Pixelarticons (MIT), the same icon font the Auxo Shell uses
ICON_FONT = "pixelart-icons-font"
ICONS = {"wifi": "", "power": "", "lock": "", "reload": "", "image": "",
         "search": "", "settings": "", "home": "", "music": "", "close": "",
         "check": "", "plus": "", "chevron-right": "", "terminal": "", "folder": "",
         "user": "", "clock": "", "zap": "", "trash": "", "sliders": "",
         "monitor": "", "keyboard": "", "bell": "", "computer": "", "download": "",
         "cpu": "", "chart": "", "grid": "", "layout": "", "gamepad": "",
         "loader": "", "link": "", "info": "", "refresh": "", "shield": "",
         "fire": "", "skull": "", "heart": "", "eye": "", "message": "",
         "swatch": "", "brush": "", "earth": "", "database": "", "arrow-right": "",
         "app-windows": "", "app-mac": "", "alien": "", "list": "", "moon": ""}


def icon(name, size=18, color=None):
    """A QLabel showing one pixel icon."""
    from PyQt6.QtGui import QFont
    from PyQt6.QtWidgets import QLabel
    load_fonts()
    lab = QLabel(ICONS.get(name, ICONS["info"]))
    f = QFont(ICON_FONT)
    f.setPixelSize(size)
    lab.setFont(f)
    lab.setStyleSheet(f"font-family: '{ICON_FONT}'; font-size: {size}px; background: transparent;"
                      + (f" color: {color};" if color else ""))
    return lab


def qicon(name, size=18, color=None):
    """A QIcon drawn from one pixel icon (for list items, buttons and window icons)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
    load_fonts()
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    f = QFont(ICON_FONT)
    f.setPixelSize(size)
    p.setFont(f)
    p.setPen(QColor(color or colors()["fg"]))
    p.drawText(pm.rect(), Qt.AlignmentFlag.AlignCenter, ICONS.get(name, ICONS["info"]))
    p.end()
    return QIcon(pm)


# ── Axo, the Auxo helper bot (branding/axo) ────────────────────────────────────────────────
AXO_DIRS = ["/usr/share/auxo/axo",
            os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "share/auxo/axo")]
AXO_MOODS = ("wave", "happy", "sleepy", "think", "oops")


def axo_file(mood="wave"):
    mood = mood if mood in AXO_MOODS else "wave"
    for d in AXO_DIRS:
        p = os.path.join(d, f"axo-{mood}.png")
        if os.path.exists(p):
            return p
    return None


def axo(mood="wave", size=96):
    """Axo as a QPixmap (empty if the art isn't installed)."""
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QPixmap
    f = axo_file(mood)
    pm = QPixmap(f) if f else QPixmap()
    return pm.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation) \
        if not pm.isNull() else pm


def axo_says(text, mood="wave", size=84):
    """A row: Axo, and a speech bubble with text. Change it later with .say(text, mood)."""
    from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget
    w = QWidget()
    w.setObjectName("axo")
    h = QHBoxLayout(w)
    h.setContentsMargins(0, 0, 0, 0)
    h.setSpacing(10)
    pic = QLabel()
    pic.setFixedSize(size, size)
    h.addWidget(pic)
    bubble = QFrame()
    bubble.setObjectName("bubble")
    bl = QHBoxLayout(bubble)
    bl.setContentsMargins(14, 10, 14, 10)
    lab = QLabel()
    lab.setWordWrap(True)
    lab.setObjectName("bubbletext")
    bl.addWidget(lab)
    h.addWidget(bubble, 1)

    def say(t, m=None):
        lab.setText(t)
        if m:
            pic.setPixmap(axo(m, size))
    say(text, mood)
    w.say = say
    w.text = lab
    w.pic = pic
    return w


def axo_qss(c=None):
    c = c or colors()
    return f"""
    QFrame#bubble {{ background: {c['bg2']}; border: 1px solid {c['accent']}; border-radius: 10px;
                     border-top-left-radius: 2px; }}
    QLabel#bubbletext {{ color: {c['fg']}; font-size: 10.5pt; background: transparent; }}
    """


# tips Axo gives (Welcome, the installer's wait, auxo-fetch --tip)
AXO_TIPS = [
    "Press Super and just type: apps, files, settings, maths (= 2^10) or a command (> htop).",
    "Open a terminal and run auxo-fetch to see your system. Try auxo-fetch --small too.",
    "Super + / shows every keyboard shortcut in plain words.",
    "Type mood in the command center to turn the whole desktop a new colour.",
    "auxo-tweak can change almost anything: try auxo-tweak look, auxo-tweak style mac or auxo-tweak mood frost.",
    "Super + E opens Auxo Files. Ctrl + H shows hidden files.",
    "Print takes a screenshot of an area; Super + Print takes the whole screen.",
    "auxo-update updates everything at once: system, Flatpaks and firmware.",
    "Something broken? Auxo Settings → Health finds and fixes common problems.",
    "Super + C opens the control center: Wi-Fi, Bluetooth, volume, night light.",
]
