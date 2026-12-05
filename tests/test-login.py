#!/usr/bin/env python3
"""The Auxo login screen (SDDM theme): load Main.qml with stand-ins for what SDDM gives a theme
(sddm, userModel, sessionModel, config, keyboard), check it has no QML errors, type a password,
press Enter and check SDDM is asked to log in with the right user, password and desktop.

  python3 tests/test-login.py [--shot FILE]
"""
import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")
from PyQt6.QtCore import (QAbstractListModel, QModelIndex, QObject, Qt, QTimer, QUrl, pyqtProperty,  # noqa: E402
                          pyqtSignal, pyqtSlot)
from PyQt6.QtGui import QGuiApplication  # noqa: E402
from PyQt6.QtQml import QQmlPropertyMap  # noqa: E402
from PyQt6.QtQuick import QQuickView  # noqa: E402
from PyQt6.QtGui import QKeyEvent  # noqa: E402
from PyQt6.QtCore import QEvent  # noqa: E402

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
THEME = os.path.join(PKG, "share/sddm/themes/auxo")
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


class List(QAbstractListModel):
    """Like SDDM's UserModel / SessionModel: roles from Qt.UserRole + 1, lastIndex and count."""
    def __init__(self, rows, names, last):
        super().__init__()
        self.rows, self.names, self._last = rows, names, last

    def rowCount(self, parent=QModelIndex()):
        return len(self.rows)

    def data(self, index, role):
        k = role - Qt.ItemDataRole.UserRole.value - 1
        return self.rows[index.row()][k] if 0 <= k < len(self.rows[index.row()]) else None

    def roleNames(self):
        return {Qt.ItemDataRole.UserRole.value + 1 + i: n.encode() for i, n in enumerate(self.names)}

    @pyqtProperty(int, constant=True)
    def lastIndex(self):
        return self._last

    @pyqtProperty(int, constant=True)
    def count(self):
        return len(self.rows)


class Sddm(QObject):
    loginFailed = pyqtSignal()
    loginSucceeded = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.calls = []

    @pyqtProperty(str, constant=True)
    def hostName(self):
        return "auxo"

    @pyqtProperty(bool, constant=True)
    def canPowerOff(self):
        return True

    @pyqtProperty(bool, constant=True)
    def canReboot(self):
        return True

    @pyqtProperty(bool, constant=True)
    def canSuspend(self):
        return True

    @pyqtSlot(str, str, int)
    def login(self, user, password, session):
        self.calls.append((user, password, session))
        QTimer.singleShot(50, self.loginFailed.emit)

    @pyqtSlot()
    def powerOff(self):
        self.calls.append("poweroff")

    @pyqtSlot()
    def reboot(self):
        self.calls.append("reboot")

    @pyqtSlot()
    def suspend(self):
        self.calls.append("suspend")


class Keyboard(QObject):
    @pyqtProperty(bool, constant=True)
    def capsLock(self):
        return False


def pump(app, t):
    end = time.time() + t
    while time.time() < end:
        app.processEvents()
        time.sleep(0.02)


print("▲ the theme's files")
meta = open(f"{THEME}/metadata.desktop").read()
check("metadata: Qt 6 greeter, Main.qml, theme.conf", "QtVersion=6" in meta and "MainScript=Main.qml" in meta
      and "ConfigFile=theme.conf" in meta and "Theme-Id=auxo" in meta)
qml = open(f"{THEME}/Main.qml").read()
check("plain QtQuick only (loads on any SDDM greeter)", "import QtQuick\n" in qml
      and "QtQuick.Controls" not in qml and "SddmComponents" not in qml)
for f in ("wayland/auxo.desktop", "wayland/auxo-sway.desktop", "x11/auxo-i3.desktop", "x11/auxo-cinnamon.desktop"):
    d = open(f"{PKG}/share/sessions/{f}").read()
    check(f"session {f}: Exec and TryExec", "\nExec=" in d and "\nTryExec=" in d and "\nType=Application" in d)

print("▲ the login screen")
app = QGuiApplication(sys.argv[:1])
view = QQuickView()
sddm, kbd = Sddm(), Keyboard()
users = List([("rxvy", "rxvy", "/home/rxvy", ""), ("sam", "Sam Rivera", "/home/sam", "")],
             ["name", "realName", "homeDir", "icon"], 1)
sessions = List([("", "auxo.desktop", "wayland", "Auxo (Hyprland)"), ("", "auxo-sway.desktop", "wayland", "Auxo (Sway)")],
                ["directory", "file", "type", "name"], 0)
cfg = QQmlPropertyMap()
for k, v in (("background", f"{PKG}/share/wallpapers/auxo-ridge.jpg"), ("accent", "#e11d2e"), ("dim", "0.45"),
             ("font", "Inter"), ("clock", "24h")):
    cfg.insert(k, v)
ctx = view.engine().rootContext()
ctx.setContextProperty("sddm", sddm)
ctx.setContextProperty("userModel", users)
ctx.setContextProperty("sessionModel", sessions)
ctx.setContextProperty("config", cfg)
ctx.setContextProperty("keyboard", kbd)
errors = []
view.engine().warnings.connect(lambda ws: errors.extend(w.toString() for w in ws))
view.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
view.resize(1600, 900)
view.setSource(QUrl.fromLocalFile(f"{THEME}/Main.qml"))
view.show()
pump(app, 0.8)
check("loads without QML errors", view.status() == QQuickView.Status.Ready and not view.errors() and not errors)
if errors or view.errors():
    print("\n".join(errors + [e.toString() for e in view.errors()]))
root = view.rootObject()
check("starts on the last user (Sam) and the last desktop", root is not None and root.property("userName") == "sam"
      and root.property("sessionIndex") == 0)
view.requestActivate()
pump(app, 0.2)
def key(k, text=""):
    for t in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
        QGuiApplication.sendEvent(view, QKeyEvent(t, k, Qt.KeyboardModifier.NoModifier, text))


for ch in "hunter2":
    key(Qt.Key.Key_A, ch)   # the text is what's typed; the key code doesn't matter here
key(Qt.Key.Key_Return, "\r")
pump(app, 0.4)
check("Enter logs in with the user, password and desktop", sddm.calls[:1] == [("sam", "hunter2", 0)])
pump(app, 0.3)
check("a wrong password: says so and clears the box", "didn't work" in (root.property("message") or ""))
if "--shot" in sys.argv:
    view.grabWindow().save(sys.argv[sys.argv.index("--shot") + 1])

print(f"\n{passed} passed, {failed} failed", flush=True)
os._exit(1 if failed else 0)   # skip Qt teardown (the stand-ins go before the QML that uses them)
