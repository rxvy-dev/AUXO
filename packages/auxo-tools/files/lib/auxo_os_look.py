"""Auxo Settings dressed as the style you picked: Windows 11's Settings in the Windows style, macOS's
System Settings in the Mac style (the rest keep Auxo's own look). Colours, the sidebar and its icons;
the pages themselves are the same.

flavor()          "windows" | "mac" | ""   (from the shell's layout, ~/.config/auxo/shell.json)
qss(flavor, c, g) the stylesheet to put after auxo_ui.qss(c); g = auxo_ui.mac_glass() (see-through on Hyprland)
NavDelegate       paints the sidebar: Windows' accent pill, or macOS's coloured icon tiles
avatar(size)      your picture (~/.face) or your initial in a circle
"""
import json
import os

from auxo_ui import mix, rgba

SHELL_JSON = os.path.expanduser("~/.config/auxo/shell.json")

# Tabler Icons (in TablerIcons-Auxo.ttf, with the shell) for the sidebar, by the pixel icon's name
LINE = {"brush": "", "layout": "", "computer": "", "monitor": "", "grid": "",
        "shield": "", "cpu": "", "heart": "", "message": "", "alien": "",
        "search": "", "user": ""}
LINE_FONT = "tabler-icons"
# macOS gives every pane a coloured tile
TILE = {"brush": "#af52de", "layout": "#0a84ff", "computer": "#30b0c7", "monitor": "#0a84ff",
        "grid": "#5e5ce6", "shield": "#0a84ff", "cpu": "#8e8e93", "heart": "#ff375f",
        "message": "#ff9f0a", "alien": "#ff453a"}


def flavor():
    try:
        with open(SHELL_JSON, encoding="utf-8") as f:
            lay = json.load(f).get("layout", "")
    except (OSError, ValueError, AttributeError):
        lay = ""
    return lay if lay in ("windows", "mac") else ""


def qss(fl, c, g=None):
    if fl == "windows":
        return _windows(c)
    if fl == "mac":
        return _mac(c) + (_mac_glass(c, g) if g else "")
    return ""


def _windows(c):
    """Windows 11 Settings, dark: Mica grey, flat cards, 4px corners, the accent pill in the sidebar."""
    a, on = c["accent"], c.get("accentFg", "#ffffff")
    bg, card, card_h, stroke = "#202020", "#2b2b2b", "#323232", "#1d1d1d"
    ctl, ctl_h, ctl_line = "rgba(255,255,255,0.0605)", "rgba(255,255,255,0.0837)", "rgba(255,255,255,0.0698)"
    t2 = "rgba(255,255,255,0.786)"
    return f"""
    QWidget {{ background: {bg}; color: #ffffff; }}
    QLabel#h1 {{ font-size: 21pt; font-weight: 600; margin-bottom: 6px; }}
    QLabel#h2 {{ font-size: 10.5pt; font-weight: 600; margin-top: 18px; }}
    QLabel#sub, QLabel#muted, QLabel#hint, QLabel#reach, QLabel#tag {{ color: {t2}; }}
    #side, #nav, #brand, #give, #searchwrap, #oswho, #ostitle {{ background: {bg}; border: none; }}
    QListWidget#nav {{ border: none; }}
    QListWidget#nav::item {{ background: transparent; border: none; margin: 0; padding: 0; color: #ffffff; }}
    QLabel#oswhoname {{ font-size: 11pt; font-weight: 600; }}
    QLabel#ostitletext {{ font-size: 9pt; color: {t2}; }}
    QFrame#card, QFrame#box, QFrame#appcard {{ background: {card}; border: 1px solid {stroke}; border-radius: 6px; }}
    QFrame#card:hover, QFrame#appcard:hover {{ background: {card_h}; border-color: {stroke}; }}
    QFrame#card[current="true"], QFrame#card[checked="true"] {{ border: 1px solid {a}; background: {card_h}; }}
    QPushButton {{ background: {ctl}; border: 1px solid {ctl_line}; border-bottom-color: rgba(255,255,255,0.03);
                   border-radius: 4px; padding: 6px 14px; color: #ffffff; }}
    QPushButton:hover {{ background: {ctl_h}; }}
    QPushButton:pressed {{ background: rgba(255,255,255,0.0326); color: {t2}; }}
    QPushButton#primary, QPushButton[primary="true"] {{ background: {a}; color: {on}; border: 1px solid {a}; }}
    QLineEdit, QComboBox, QSpinBox, QFontComboBox, QPlainTextEdit {{ background: {ctl}; border: 1px solid {ctl_line};
                   border-bottom: 1px solid rgba(255,255,255,0.54); border-radius: 4px; padding: 6px 10px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ background: rgba(30,30,30,0.7); border-bottom: 2px solid {a}; }}
    QLineEdit#search {{ padding: 7px 12px; }}
    QCheckBox::indicator {{ width: 38px; height: 18px; border-radius: 10px; background: transparent;
                            border: 1px solid rgba(255,255,255,0.6); }}
    QCheckBox::indicator:checked {{ background: {a}; border: 1px solid {a}; }}
    #activity, #log {{ background: {bg}; border-top: 1px solid {stroke}; }}
    """


def _mac(c):
    """macOS System Settings, dark: a grey sidebar with coloured tiles, grouped rounded sections."""
    a = c["accent"]
    side, bg, group, line = "#2a2a2c", "#1e1e1e", "#2b2b2d", "rgba(255,255,255,0.08)"
    t2 = "rgba(255,255,255,0.55)"
    return f"""
    QWidget {{ background: {bg}; color: #ffffff; font-size: 10pt; }}
    QLabel#h1 {{ font-size: 14pt; font-weight: 700; margin-bottom: 4px; }}
    QLabel#h2 {{ font-size: 10pt; font-weight: 600; margin-top: 16px; color: rgba(255,255,255,0.85); }}
    QLabel#sub, QLabel#muted, QLabel#hint, QLabel#reach, QLabel#tag {{ color: {t2}; }}
    #side, #nav, #brand, #give, #searchwrap, #oswho, #ostitle {{ background: {side}; border: none; }}
    #side {{ border-right: 1px solid rgba(0,0,0,0.5); }}
    QListWidget#nav {{ border: none; }}
    QListWidget#nav::item {{ background: transparent; border: none; margin: 0; padding: 0; color: #ffffff; }}
    QLabel#oswhoname {{ font-size: 10.5pt; font-weight: 600; }}
    QFrame#card, QFrame#box, QFrame#appcard {{ background: {group}; border: 1px solid {line}; border-radius: 10px; }}
    QFrame#card:hover, QFrame#appcard:hover {{ border-color: rgba(255,255,255,0.14); }}
    QFrame#card[current="true"], QFrame#card[checked="true"] {{ border: 1px solid {a}; background: {rgba(a, 0.10)}; }}
    QPushButton {{ background: rgba(255,255,255,0.16); border: 1px solid rgba(255,255,255,0.06); border-radius: 6px;
                   padding: 4px 12px; color: #ffffff; }}
    QPushButton:hover {{ background: rgba(255,255,255,0.2); }}
    QPushButton:pressed {{ background: rgba(255,255,255,0.28); }}
    QPushButton#primary, QPushButton[primary="true"] {{ background: {a}; color: #ffffff; border: none; }}
    QLineEdit, QComboBox, QSpinBox, QFontComboBox, QPlainTextEdit {{ background: rgba(255,255,255,0.07);
                   border: 1px solid rgba(255,255,255,0.1); border-radius: 6px; padding: 4px 8px; }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border: 2px solid {rgba(a, 0.75)}; }}
    QLineEdit#search {{ background: rgba(255,255,255,0.08); border: none; border-radius: 7px; padding: 5px 10px; }}
    QCheckBox::indicator {{ width: 30px; height: 17px; border-radius: 9px; background: rgba(255,255,255,0.18); border: none; }}
    QCheckBox::indicator:checked {{ background: {a}; }}
    #activity, #log {{ background: {bg}; border-top: 1px solid rgba(0,0,0,0.5); }}
    """


def _mac_glass(c, g):
    """Liquid Glass: the whole window see-through (Hyprland frosts the desktop behind it), as you set it."""
    a = g["alpha"]
    rim = round(0.12 + 0.2 * g["shine"], 3)
    return f"""
    QWidget {{ background: transparent; }}
    QWidget#central {{ background: rgba(28,28,30,{a}); border: 1px solid rgba(255,255,255,{rim}); border-radius: 14px; }}
    #side {{ background: rgba(255,255,255,0.045); border: none; border-right: 1px solid rgba(255,255,255,0.08);
             border-top-left-radius: 14px; border-bottom-left-radius: 14px; }}
    #nav, #brand, #give, #searchwrap, #oswho, #ostitle {{ background: transparent; }}
    QFrame#card, QFrame#box, QFrame#appcard {{ background: rgba(255,255,255,0.07); border: 1px solid rgba(255,255,255,0.09); }}
    #activity, #log {{ background: transparent; border-top: 1px solid rgba(255,255,255,0.08); }}
    QDialog, QMessageBox, QInputDialog, QFileDialog {{ background: rgb(36,36,38); }}
    """


def avatar(size, accent="#e11d2e", name="?"):
    """Your face (~/.face) in a circle, or your initial on your accent."""
    from PyQt6.QtCore import QRectF, Qt
    from PyQt6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPixmap
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    path = QPainterPath()
    path.addEllipse(QRectF(0, 0, size, size))
    p.setClipPath(path)
    face = os.path.expanduser("~/.face")
    img = QPixmap(face) if os.path.exists(face) else QPixmap()
    if not img.isNull():
        p.drawPixmap(QRectF(0, 0, size, size).toRect(), img.scaled(size * 2, size * 2,
                     Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation))
    else:
        p.fillRect(QRectF(0, 0, size, size), QBrush(QColor(accent)))
        f = QFont()
        f.setPixelSize(int(size * 0.42))
        f.setWeight(QFont.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor("#ffffff"))
        p.drawText(QRectF(0, 0, size, size), Qt.AlignmentFlag.AlignCenter, (name or "?")[:1].upper())
    p.end()
    return pm


def _nav_delegate_class():
    from PyQt6.QtCore import QRectF, QSize, Qt
    from PyQt6.QtGui import QColor, QFont, QPainter
    from PyQt6.QtWidgets import QStyle, QStyledItemDelegate

    class NavDelegate(QStyledItemDelegate):
        """The sidebar, drawn as Windows 11 (hover fill, the accent pill) or macOS (tiles, accent fill)."""

        def __init__(self, fl, accent, parent=None):
            super().__init__(parent)
            self.fl, self.accent = fl, QColor(accent)

        def sizeHint(self, option, index):
            return QSize(200, 36 if self.fl == "windows" else 30)

        def paint(self, p, option, index):
            p.save()
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = QRectF(option.rect)
            sel = bool(option.state & QStyle.StateFlag.State_Selected)
            hov = bool(option.state & QStyle.StateFlag.State_MouseOver)
            name = index.data(Qt.ItemDataRole.DisplayRole).strip()
            icon = index.data(Qt.ItemDataRole.UserRole) or ""
            if self.fl == "windows":
                box = r.adjusted(4, 2, -4, -2)
                if sel or hov:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(QColor(255, 255, 255, 15 if sel else 10))
                    p.drawRoundedRect(box, 4, 4)
                if sel:     # the pill
                    p.setBrush(self.accent)
                    p.drawRoundedRect(QRectF(box.left(), box.center().y() - 8, 3, 16), 1.5, 1.5)
                f = QFont(LINE_FONT)
                f.setPixelSize(17)
                p.setFont(f)
                p.setPen(QColor("#ffffff"))
                p.drawText(QRectF(box.left() + 14, box.top(), 20, box.height()), Qt.AlignmentFlag.AlignCenter,
                           LINE.get(icon, ""))
                f = QFont(option.font)
                f.setPixelSize(14)
                p.setFont(f)
                p.drawText(QRectF(box.left() + 46, box.top(), box.width() - 50, box.height()),
                           Qt.AlignmentFlag.AlignVCenter, name)
            else:
                box = r.adjusted(10, 1, -10, -1)
                if sel:
                    p.setPen(Qt.PenStyle.NoPen)
                    p.setBrush(self.accent)
                    p.drawRoundedRect(box, 6, 6)
                tile = QRectF(box.left() + 6, box.center().y() - 10, 20, 20)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(TILE.get(icon, "#8e8e93")))
                p.drawRoundedRect(tile, 5, 5)
                f = QFont(LINE_FONT)
                f.setPixelSize(14)
                p.setFont(f)
                p.setPen(QColor("#ffffff"))
                p.drawText(tile, Qt.AlignmentFlag.AlignCenter, LINE.get(icon, ""))
                f = QFont(option.font)
                f.setPixelSize(13)
                p.setFont(f)
                p.drawText(QRectF(tile.right() + 8, box.top(), box.width() - 40, box.height()),
                           Qt.AlignmentFlag.AlignVCenter, name)
            p.restore()

    return NavDelegate


_NAV = []


def nav_delegate(fl, accent, parent=None):
    if not _NAV:
        _NAV.append(_nav_delegate_class())
    return _NAV[0](fl, accent, parent)


__all__ = ["avatar", "flavor", "mix", "nav_delegate", "qss"]
