"""Eclipse: the design language for Auxo's own apps (Settings, Welcome, App Store, Installer).

Calm and readable. Dark surfaces, soft corners, Inter for every word (the pixel fonts are kept
for the logo and the Shell), muted secondary text, and the accent only where it means something:
the main button, what's selected, what's on. The accent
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

FONT = "Inter"
PIXEL = "Pixelify Sans"   # the Shell's pixel type (logo, Axo); the apps use Inter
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


def mix(a, b, t):
    """a → b by t (0..1), hex colours."""
    ha, hb = a.lstrip("#"), b.lstrip("#")
    ca = [int(ha[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(hb[i:i + 2], 16) for i in (0, 2, 4)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(ca, cb))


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
    """Load Auxo's fonts and make Inter the app font."""
    from PyQt6.QtGui import QFont
    load_fonts()
    f = QFont(FONT)
    f.setPointSizeF(size)
    f.setHintingPreference(QFont.HintingPreference.PreferFullHinting)
    app.setFont(f)
    return f


def qss(c=None, accent=None):
    """The shared Eclipse stylesheet."""
    load_fonts()
    c = c or colors(accent)
    a, bg, bg2, bg3, line, fg = (c["accent"], c["bg"], c["bg2"], c["bg3"], c["line"], c["fg"])
    mut = mix(c["muted"], fg, 0.22)          # secondary text, a little brighter than the Shell's
    hov = mix(bg3, fg, 0.06)                 # hover on buttons and rows
    line2 = mix(line, fg, 0.12)              # a line you can just see on hover
    on = c.get("accentFg", "#ffffff")
    return f"""
    QWidget {{ background: {bg}; color: {fg}; font-family: "{FONT}"; font-size: 10.5pt;
               selection-background-color: {a}; selection-color: {on}; }}
    QLabel {{ background: transparent; }}
    QLabel#h1 {{ font-size: 19pt; font-weight: 600; margin-bottom: 2px; }}
    QLabel#h2 {{ font-size: 12pt; font-weight: 600; margin-top: 14px; }}
    QLabel#h3 {{ font-size: 11pt; font-weight: 600; }}
    QLabel#sub {{ color: {mut}; font-size: 10.5pt; }}
    QLabel#muted, QLabel#hint, QLabel#reach {{ color: {mut}; }}
    QLabel#hint, QLabel#reach {{ font-size: 9.5pt; }}
    QLabel#tag {{ color: {mut}; font-size: 9.5pt; }}
    QLabel#err, QLabel#bad {{ color: {c["urgent"]}; }}
    QLabel#ok {{ color: {OK}; }} QLabel#warn {{ color: {WARN}; }}
    QLabel#flash {{ color: {a}; }}
    QFrame#card, QFrame#box, QFrame#appcard {{ background: {bg2}; border: 1px solid {line}; border-radius: 10px; }}
    QFrame#card:hover, QFrame#appcard:hover {{ border-color: {line2}; }}
    QFrame#card[current="true"], QFrame#card[checked="true"] {{ border: 1px solid {a}; background: {rgba(a, 0.06)}; }}
    QFrame#card QLabel, QFrame#box QLabel, QFrame#appcard QLabel {{ background: transparent; border: none; }}
    QFrame#danger {{ background: {rgba(c["urgent"], 0.07)}; border: 1px solid {rgba(c["urgent"], 0.5)}; border-radius: 10px; }}
    QFrame#side, #side, #nav {{ background: {bg}; border: none; border-right: 1px solid {line}; }}
    QPushButton {{ background: {bg3}; border: 1px solid {line}; border-radius: 6px; padding: 7px 15px; }}
    QPushButton:hover {{ background: {hov}; border-color: {line2}; }}
    QPushButton:pressed {{ background: {bg2}; }}
    QPushButton:disabled {{ color: {rgba(mut, 0.55)}; border-color: {rgba(line, 0.6)}; background: {bg2}; }}
    QPushButton:checked, QPushButton#primary, QPushButton#install {{ background: {a}; color: {on}; border: 1px solid {a};
                                                                    font-weight: 600; }}
    QPushButton#primary:hover, QPushButton#install:hover {{ background: {mix(a, "#ffffff", 0.12)}; border-color: {mix(a, "#ffffff", 0.12)}; }}
    QPushButton#primary:disabled {{ background: {rgba(a, 0.3)}; color: {rgba(on, 0.6)}; }}
    QPushButton#dangerbtn {{ background: {c["urgent"]}; color: #ffffff; border: none; font-weight: 600; }}
    QPushButton#mood {{ padding: 2px; background: {bg2}; border-radius: 8px; }}
    QToolButton#theme {{ padding: 6px 6px 8px 6px; background: transparent; border: 1px solid transparent;
                        border-radius: 14px; font-weight: 600; }}
    QToolButton#theme:hover {{ background: {bg2}; border-color: {line}; }}
    QPushButton#mood:checked {{ background: {bg2}; border: 2px solid {a}; }}
    QPushButton#remove {{ color: {c["urgent"]}; }}
    QPushButton#link {{ background: transparent; border: none; color: {a}; padding: 2px; text-align: left; }}
    QPushButton#link:hover {{ text-decoration: underline; }}
    QPushButton#nav {{ background: transparent; border: none; border-radius: 6px; padding: 8px 12px; text-align: left; color: {mut}; }}
    QPushButton#nav:hover {{ background: {bg2}; color: {fg}; }}
    QPushButton#nav:checked {{ background: {bg3}; color: {fg}; font-weight: 600; }}
    QListWidget#nav::item {{ padding: 8px 10px; margin: 1px 8px; border-radius: 6px; color: {mut}; }}
    QListWidget#nav::item:selected {{ background: {bg3}; color: {fg}; }}
    QListWidget#nav::item:hover:!selected {{ background: {bg2}; color: {fg}; }}
    QListWidget#nav {{ outline: 0; }}
    QLineEdit, QComboBox, QSpinBox, QFontComboBox, QPlainTextEdit, QTextBrowser, QListWidget {{
        background: {bg2}; border: 1px solid {line}; border-radius: 6px; padding: 6px 10px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QListWidget:focus {{ border-color: {a}; }}
    QLineEdit[bad="true"] {{ border-color: {c["urgent"]}; }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{ background: {bg2}; border: 1px solid {line2}; selection-background-color: {bg3};
                                  selection-color: {fg}; outline: none; padding: 4px; }}
    QListWidget {{ outline: none; }}
    QListWidget::item {{ padding: 6px 10px; border-radius: 4px; }}
    QListWidget::item:selected {{ background: {bg3}; color: {fg}; }}
    QListWidget::item:hover {{ background: {bg3}; }}
    QPlainTextEdit, #log {{ font-family: "{MONO}"; font-size: 9.5pt; color: {mut}; }}
    QSlider::groove:horizontal {{ height: 4px; background: {line}; border-radius: 2px; }}
    QSlider::sub-page:horizontal {{ background: {a}; border-radius: 2px; }}
    QSlider::handle:horizontal {{ background: {fg}; width: 14px; height: 14px; margin: -5px 0; border-radius: 7px; }}
    QCheckBox, QRadioButton {{ spacing: 10px; background: transparent; }}
    QCheckBox::indicator, QRadioButton::indicator {{ width: 16px; height: 16px; border: 1px solid {line2}; background: {bg2};
                                                    border-radius: 4px; }}
    QRadioButton::indicator {{ border-radius: 8px; }}
    QCheckBox::indicator:checked, QRadioButton::indicator:checked {{ background: {a}; border-color: {a}; }}
    QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {mut}; }}
    QProgressBar {{ background: {bg3}; border: none; border-radius: 4px; height: 8px; text-align: center;
                    color: transparent; }}
    QProgressBar::chunk {{ background: {a}; border-radius: 4px; }}
    QScrollArea {{ border: none; background: transparent; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: {line}; min-height: 30px; border-radius: 3px; }}
    QScrollBar::handle:vertical:hover {{ background: {line2}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar:horizontal {{ height: 0; }}
    QToolTip {{ background: {bg2}; color: {fg}; border: 1px solid {line2}; padding: 6px 8px; border-radius: 6px; }}
    QToolButton {{ background: transparent; color: {mut}; border: none; }}
    QToolButton:hover {{ color: {fg}; }}
    QMenu {{ background: {bg2}; border: 1px solid {line2}; padding: 4px; border-radius: 8px; }}
    QMenu::item {{ padding: 6px 18px; border-radius: 4px; }}
    QMenu::item:selected {{ background: {bg3}; }}
    """


def tag(text):
    """A small, quiet label (once a "// SETTINGS" mono eyebrow; now plain muted text)."""
    from PyQt6.QtWidgets import QLabel
    lab = QLabel(text[:1].upper() + text[1:])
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
    QFrame#bubble {{ background: {c['bg2']}; border: 1px solid {c['line']}; border-radius: 12px;
                     border-top-left-radius: 4px; }}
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
