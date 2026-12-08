"""Auxo Chess's 3D view: you and Axo at his table, live (Qt Quick 3D), next to the 2D board.

  available()          → '' when the 3D view can run, else what's missing (packages to install)
  axo_parts(a, a2)     → a folder of Axo's 3D parts in your accent (made once per accent, in ~/.cache)
  track(slots, board)  → one slot per piece, so a moved piece slides instead of jumping
  make(board)          a widget showing the 2D board's game in 3D; clicks go through the same moves

It reads the game from the 2D board a few times a second (the position, the picked piece, the last move,
Axo's mood and what he says, how the game ended). Axo himself, his moods, his hands and the board smash
(with real physics) live in board3d.qml.
"""
import json
import os
import struct

import auxo_chess_art as ART

PACKAGES = ("qt6-quick3d", "qt6-quick3dphysics", "python3-pyqt6-declarative", "python3-pyqt6-network")
QML = os.path.join(ART.ART_DIR, "board3d.qml")
AXO = os.path.join(ART.ART_DIR, "axo")
AXO_PARTS = ("axo-head", "axo-body", "axo-hand", "axo-eye", "axo-eye-happy", "axo-mouth", "axo-mouth-o", "axo-sign")


def available():
    try:
        from PyQt6.QtQuickWidgets import QQuickWidget  # noqa: F401
    except ImportError:
        return " ".join(PACKAGES)
    from PyQt6.QtCore import QCoreApplication
    from PyQt6.QtQml import QQmlEngine
    if QCoreApplication.instance() is None:
        return ""                                   # can't ask Qt here; the app asks again when it runs
    paths = QQmlEngine().importPathList()
    missing = [p for p, d in (("qt6-quick3d", "QtQuick3D"), ("qt6-quick3dphysics", "QtQuick3D/Physics"))
               if not any(os.path.isdir(os.path.join(x, d)) for x in paths)]
    if missing:
        return " ".join(missing)
    if not os.path.exists(QML) or not ART.available("photo") or not all(
            os.path.exists(os.path.join(AXO, n + ".glb")) for n in AXO_PARTS):
        return "auxo-tools"
    return ""


# ── Axo in your accent ───────────────────────────────────────────────────────────────────────────────
def _linear(hexc):
    """#rrggbb → glTF's linear RGB."""
    h = hexc.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


def recolour(glb, accent, glow):
    """A .glb with its "accent" material's colour and its "glow" material's light changed."""
    magic, version, _length = struct.unpack_from("<III", glb, 0)
    n, kind = struct.unpack_from("<II", glb, 12)
    if magic != 0x46546C67 or kind != 0x4E4F534A:
        raise ValueError("not a glTF binary")
    doc = json.loads(glb[20:20 + n])
    rest = glb[20 + n:]
    for m in doc.get("materials", []):
        if m.get("name") == "accent":
            m.setdefault("pbrMetallicRoughness", {})["baseColorFactor"] = _linear(accent) + [1]
        elif m.get("name") == "glow":                # bright enough to bloom
            m["emissiveFactor"] = _linear(glow)
            m.setdefault("extensions", {})["KHR_materials_emissive_strength"] = {"emissiveStrength": 3.0}
            used = doc.setdefault("extensionsUsed", [])
            if "KHR_materials_emissive_strength" not in used:
                used.append("KHR_materials_emissive_strength")
    text = json.dumps(doc, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    out = struct.pack("<II", len(text), 0x4E4F534A) + text + rest
    return struct.pack("<III", magic, version, 12 + len(out)) + out


def axo_parts(accent, accent2, cache=None):
    cache = cache or os.path.join(os.path.expanduser("~"), ".cache/auxo/axo3d")
    d = os.path.join(cache, (accent + accent2).replace("#", "").lower())
    for name in AXO_PARTS:
        src, dst = os.path.join(AXO, name + ".glb"), os.path.join(d, name + ".glb")
        if os.path.exists(dst) and os.path.getmtime(dst) >= os.path.getmtime(src):
            continue
        os.makedirs(d, exist_ok=True)
        with open(src, "rb") as f:
            data = recolour(f.read(), accent, accent2)
        with open(dst + ".tmp", "wb") as f:
            f.write(data)
        os.replace(dst + ".tmp", dst)
    return d


# ── the pieces ───────────────────────────────────────────────────────────────────────────────────────
def track(slots, board):
    """Each piece keeps its slot: pieces still on their square stay, the ones that moved take the nearest
    square that gained the same piece (a pawn may become a queen), the rest were taken. A position that
    doesn't follow from the last one (a new game, several undos) starts the slots again.
    A taken piece gets `out` (the order it was taken in) and `tk` (its place in its row beside the board)."""
    if slots is None:
        return [{"p": p, "sq": i, "tk": 0} for i, p in enumerate(board) if p != "."]
    slots = [dict(x) for x in slots]
    kept = {x["sq"] for x in slots if x["sq"] >= 0 and board[x["sq"]] == x["p"]}
    movers = [x for x in slots if x["sq"] >= 0 and x["sq"] not in kept]
    gone = [x for x in slots if x["sq"] < 0]
    for d in [i for i, p in enumerate(board) if p != "." and i not in kept]:
        q = board[d]
        same_side = [x for x in movers if x["p"].isupper() == q.isupper()]
        pick = [x for x in same_side if x["p"] == q] or [x for x in same_side if x["p"].upper() == "P"]
        if not pick:
            pick = sorted([x for x in gone if x["p"] == q], key=lambda x: -x.get("out", 0))   # taken back (undo)
            if not pick:
                return track(None, board)
            gone.remove(pick[0])
            pick[0]["sq"], pick[0]["p"] = d, q
            pick[0].pop("out", None)
            continue
        f, r = d % 8, d // 8
        best = min(pick, key=lambda x: abs(x["sq"] % 8 - f) + abs(x["sq"] // 8 - r))
        movers.remove(best)
        best["sq"], best["p"] = d, q
    n = max([x.get("out", 0) for x in slots] + [0])
    for x in movers:
        n += 1
        x["sq"], x["out"] = -1, n
    for white in (True, False):
        out = sorted((x for x in slots if x["sq"] < 0 and x["p"].isupper() == white), key=lambda x: x["out"])
        for i, x in enumerate(out):
            x["tk"] = i
    for x in slots:
        if x["sq"] >= 0:
            x["tk"] = 0
    return slots


def make(board_widget):
    from PyQt6.QtCore import QTimer, QUrl
    from PyQt6.QtWidgets import QVBoxLayout, QWidget
    from PyQt6.QtQuickWidgets import QQuickWidget

    class View3D(QWidget):
        def __init__(self, board):
            super().__init__()
            self.board = board
            self.slots = None
            self.sig = None
            self.said = ""
            lay = QVBoxLayout(self)
            lay.setContentsMargins(0, 0, 0, 0)
            self.q = QQuickWidget(self)
            self.q.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.q.setSource(QUrl.fromLocalFile(QML))
            lay.addWidget(self.q)
            self.root = self.q.rootObject()
            if self.root is not None:
                c = board.game.c
                self.root.setProperty("art", ART.ART_DIR)
                try:
                    self.root.setProperty("axoArt", axo_parts(c["accent"], c.get("accent2", c["accent"])))
                except (OSError, ValueError):
                    pass                                     # no Axo: the board still plays
                self.root.squareClicked.connect(self.clicked)
                self.root.smashed.connect(lambda: board.game.play("smash"))
            self.timer = QTimer(self, interval=120)
            self.timer.timeout.connect(self.sync)

        def errors(self):
            return [e.toString() for e in self.q.errors()]

        def showEvent(self, e):
            self.sig = None
            self.sync()
            if self.root is not None:
                self.root.setProperty("armed", True)
            self.timer.start()
            super().showEvent(e)

        def hideEvent(self, e):
            self.timer.stop()
            if self.root is not None:
                self.root.setProperty("armed", False)
            super().hideEvent(e)

        def clicked(self, sq):
            self.board.press_square(sq)
            self.sync()

        def sync(self):
            if self.root is None:
                return
            b, g = self.board, self.board.game
            pos = g.shown()
            theme = g.conf["theme"]
            image = ART.BOARDS.get(theme if theme in ART.BOARDS and ART.BOARDS[theme]["kind"] == "photo" else "walnut-photo")
            sel = b.sel if b.sel is not None else -1
            targets = [m[1] for m in g.legal if m[0] == sel] if g.conf["legal"] and sel >= 0 and g.live() else []
            last = list(g.shown_last() or [])[:2] if g.conf["last"] else []
            check = pos.king(pos.turn == "w") if g.conf["check"] and pos.in_check() else -1
            face = getattr(g, "face", None)
            mood = getattr(face, "wanted", None) or getattr(face, "mood", "idle") or "idle"
            over = (g.over or "") if g.live() else ""
            said = g.bubble.text() if g.conf["talk"] and g.bubble.isVisible() else ""
            sig = ("".join(pos.b), sel, tuple(targets), tuple(last), check, b.flipped(), theme, g.c["accent"],
                   mood, over, said, g.you, g.conf.get("swear"))
            if sig == self.sig:
                return
            self.sig = sig
            self.slots = track(self.slots, pos.b)
            r = self.root
            r.setProperty("boardImage", QUrl.fromLocalFile(os.path.join(ART.ART_DIR, image["file"])).toString())
            r.setProperty("accent", g.c["accent"])
            r.setProperty("accent2", g.c.get("accent2", g.c["accent"]))
            r.setProperty("flipped", b.flipped())
            r.setProperty("axoWhite", g.you == "b")
            r.setProperty("selected", sel)
            r.setProperty("targets", targets)
            r.setProperty("last", last)
            r.setProperty("check", check)
            r.setProperty("slots", self.slots)
            r.setProperty("mood", mood)
            r.setProperty("salty", bool(g.conf.get("swear")))
            r.setProperty("over", over)
            if said != self.said:
                self.said = said
                r.setProperty("speech", said)

    return View3D(board_widget)
