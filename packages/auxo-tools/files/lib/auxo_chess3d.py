"""Auxo Chess's 3D view: the photoreal set on its board, live (Qt Quick 3D), next to the 2D board.

  available()        → '' when the 3D view can run, else what's missing (packages to install)
  View3D(board)      a widget showing the 2D board's game in 3D; clicks go through the same moves

It reads the game from the 2D board a few times a second (the position, the picked piece, the last move)
and keeps one slot per piece, so a moved piece slides instead of jumping.
"""
import os

import auxo_chess_art as ART

PACKAGES = ("qt6-quick3d", "python3-pyqt6-declarative")
QML = os.path.join(ART.ART_DIR, "board3d.qml")


def available():
    try:
        from PyQt6.QtQuickWidgets import QQuickWidget  # noqa: F401
    except ImportError:
        return " ".join(PACKAGES)
    from PyQt6.QtQml import QQmlEngine
    paths = QQmlEngine().importPathList()
    if not any(os.path.isdir(os.path.join(p, "QtQuick3D")) for p in paths):
        return "qt6-quick3d"
    if not os.path.exists(QML) or not ART.available("photo"):
        return "auxo-tools"
    return ""


def track(slots, board):
    """Each piece keeps its slot: pieces still on their square stay, the ones that moved take the nearest
    square that gained the same piece (a pawn may become a queen), the rest were taken. A position that
    doesn't follow from the last one (a new game, several undos) starts the slots again."""
    if slots is None:
        return [{"p": p, "sq": i} for i, p in enumerate(board) if p != "."]
    slots = [dict(x) for x in slots]
    kept = {x["sq"] for x in slots if x["sq"] >= 0 and board[x["sq"]] == x["p"]}
    movers = [x for x in slots if x["sq"] >= 0 and x["sq"] not in kept]
    gone = [x for x in slots if x["sq"] < 0]
    for d in [i for i, p in enumerate(board) if p != "." and i not in kept]:
        q = board[d]
        same_side = [x for x in movers if x["p"].isupper() == q.isupper()]
        pick = [x for x in same_side if x["p"] == q] or [x for x in same_side if x["p"].upper() == "P"]
        if not pick:
            pick = [x for x in gone if x["p"] == q]           # taken back (undo)
            if not pick:
                return track(None, board)
            gone.remove(pick[0])
            pick[0]["sq"], pick[0]["p"] = d, q
            continue
        f, r = d % 8, d // 8
        best = min(pick, key=lambda x: abs(x["sq"] % 8 - f) + abs(x["sq"] // 8 - r))
        movers.remove(best)
        best["sq"], best["p"] = d, q
    for x in movers:
        x["sq"] = -1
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
            lay = QVBoxLayout(self)
            lay.setContentsMargins(0, 0, 0, 0)
            self.q = QQuickWidget(self)
            self.q.setResizeMode(QQuickWidget.ResizeMode.SizeRootObjectToView)
            self.q.setSource(QUrl.fromLocalFile(QML))
            lay.addWidget(self.q)
            self.root = self.q.rootObject()
            if self.root is not None:
                self.root.setProperty("art", ART.ART_DIR)
                self.root.squareClicked.connect(self.clicked)
            self.timer = QTimer(self, interval=120)
            self.timer.timeout.connect(self.sync)

        def errors(self):
            return [e.toString() for e in self.q.errors()]

        def showEvent(self, e):
            self.sig = None
            self.sync()
            self.timer.start()
            super().showEvent(e)

        def hideEvent(self, e):
            self.timer.stop()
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
            sig = ("".join(pos.b), sel, tuple(targets), tuple(last), check, b.flipped(), theme, g.c["accent"])
            if sig == self.sig:
                return
            self.sig = sig
            self.slots = track(self.slots, pos.b)
            r = self.root
            r.setProperty("boardImage", QUrl.fromLocalFile(os.path.join(ART.ART_DIR, image["file"])).toString())
            r.setProperty("accent", g.c["accent"])
            r.setProperty("flipped", b.flipped())
            r.setProperty("selected", sel)
            r.setProperty("targets", targets)
            r.setProperty("last", last)
            r.setProperty("check", check)
            r.setProperty("slots", self.slots)

    return View3D(board_widget)
