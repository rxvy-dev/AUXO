#!/usr/bin/env python3
"""Auxo Setup (5.10): the full-screen installer. Its answers, its checks, chess with Axo while it installs,
the screens loading, and the live ISO starting it (and the text installer when it can't).
  python3 tests/test-setup.py"""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(HERE, "installer"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["HOME"] = tempfile.mkdtemp()
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


from PyQt6.QtCore import QCoreApplication, QEventLoop, QTimer, QUrl  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402

app = QGuiApplication(sys.argv[:1])
from auxo_install import setup_app as S  # noqa: E402


def wait(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


print("▲ Auxo Setup: the answers")
s = S.Setup(demo=True)
check("the demo drives: the Auxo USB can't be picked, the first good drive is", s.cfg.disk == "/dev/nvme0n1"
      and [d["usable"] for d in s.disks] == [True, True, False] and s.disks[2]["reason"] == "this is the Auxo USB")
check("each drive shows what's on it (Windows, its size)", any(p["name"] == "Windows" for p in s.disks[0]["parts"]))
check("the same choices as the other installers (styles, accents, keyboards, languages)",
      [x["key"] for x in s.styles] == list(S.CFG.STYLES) and len(s.accents) == 13 and len(s.keyboards) == len(S.CFG.KEYBOARDS))
s.set("accent", "cyan")
check("the colour changes everything: Axo's parts are recoloured", s.accentHex == "#22d3ee" and s.axoArt.endswith(
      "22d3ee818cf8") and os.path.exists(os.path.join(s.axoArt, "axo-head.glb")))
check("…and the icons and the mark are drawn in it", "#22d3ee" in open(QUrl(s.icon("games")).toLocalFile()).read()
      and "#22d3ee" in open(QUrl(s.mark).toLocalFile()).read())
s.set("extra", ["blender", True])
s.set("extra", ["discord", False])
s.set("app", ["obs", True])
check("extras and apps switch on and off", "blender" in s.cfg.extras and "discord" not in s.cfg.extras and s.cfg.packages == ["obs"])
check("your name suggests a username", s.suggestUser("Rxvy Dev") == "rxvy" and s.suggestUser("Root") == "root1")
check("password strength: weak to very strong", s.strength("abc") == 0 and s.strength("correct horse 42!") >= 3)
check("it won't go on without a username and password", s.check("you", "") != "")
s.set("fullname", "Rxvy")
s.set("username", "rxvy")
s.set("password", "correct horse 42!")
check("…or with passwords that don't match", "match" in s.check("you", "nope"))
check("…and is happy when they do", s.check("you", "correct horse 42!") == "")
check("the review checks the whole config before installing", s.check("review", "") == "")

print("▲ chess with Axo while it installs")
s.chessNew()
check("a new game: your move, Axo says hello", s.chessStatus == "Your move" and s.chessSays != "" and len(s.chessBoard) == 64)
s.chessPress(12)                                     # pick e2
check("pick a piece: where it can go shows", s.chessSel == 12 and sorted(s.chessTargets) == [20, 28])
s.chessPress(28)                                     # e4
check("…move it: Axo thinks", s.chessBoard[28] == "P" and s.chessStatus == "Axo is thinking…" and s.chessMood == "think")
for _ in range(60):
    wait(100)
    if not s.thinking:
        break
check("…and answers with a move of his own (black has moved)", not s.thinking and s.pos.turn == "w"
      and len(s.chessLast) == 2 and s.chessBoard[s.chessLast[1]].islower())
check("you can't move his pieces", (s.chessPress(52), s.chessSel)[1] == -1)
s.chessLevel("hard")
check("levels: a new game at that level", s.chessLevelName == "hard" and s.pos.key() == S.Setup(demo=True).pos.key())
mate = s._C().Position.from_fen("6k1/5ppp/8/8/8/8/5PPP/R5K1 w - - 0 1")
s.pos, s.history, s.result = mate, [mate.key()], ""
s.chessPress(0)
s.chessPress(56)                                     # Ra8#
check("checkmate him: you win (and he reacts)", s.chessStatus == "You win!" and s.chessMood == "oops")

print("▲ installing")
os.environ["AUXO_SETUP_FAKE"] = "1"
S.DEMO_STEPS[:] = ["One", "Two"]
s2 = S.Setup(demo=True)
done = []
s2.finished.connect(lambda ok, msg: done.append(ok))
orig = time.sleep
S.time.sleep = lambda x: orig(0.001)
s2.install()
for _ in range(100):
    wait(50)
    if done:
        break
S.time.sleep = orig
check("the install reports progress, then done", done == [True] and s2.installed and s2.progress == 1.0)
check("the real install uses the same engine as the other installers",
      "build_plan(self.cfg, env)" in open(S.__file__).read() and "execute(steps, ctx" in open(S.__file__).read())

print("▲ the screens")
from PyQt6.QtQml import QQmlComponent, QQmlEngine  # noqa: E402
eng = QQmlEngine()
eng.rootContext().setContextProperty("setup", S.Setup(demo=True))
eng.rootContext().setContextProperty("lite", True)
if any(os.path.isdir(os.path.join(x, "QtQuick3D")) for x in eng.importPathList()):
    comp = QQmlComponent(eng, QUrl.fromLocalFile(S.QML))
    ok = comp.status() == QQmlComponent.Status.Ready
    if not ok:
        print([e.toString() for e in comp.errors()])
    check("Auxo Setup's screens load (Axo in 3D, every step, the chess)", ok)
qml = open(S.QML).read()
check("every step is there", all(f"id: {p}Page" in qml for p in ("hello", "region", "disk", "look", "you", "extras",
                                                                 "review", "installing", "done")))
check("chess while you wait, and the install finishing mid-game doesn't end your game",
      "Play chess with Axo while you wait" in qml and "if (!app.chessMode) app.go(\"done\")" in qml
      and "Finish your game, then restart" in qml)
check("a way out to the text installer, and to shut down", "setup.textInstaller()" in qml and "setup.poweroff()" in qml)
check("no real GPU: the light version of the scene", "glowEnabled: !lite" in qml and "real_gpu()" in open(S.__file__).read())

print("▲ the live ISO")
live = open(os.path.join(HERE, "mklive/include/usr/local/bin/auxo-live-install")).read()
check("the live desktop opens Auxo Setup in a window (as root, through sudo)",
      "auxo-installer --setup --window" in live and "sudo -n" in live and "WAYLAND_DISPLAY" in live
      and "auxo-live-install" in open(os.path.join(HERE, "mklive/include/etc/xdg/autostart/auxo-live-install.desktop")).read())
check("…the other graphical installer, then the text one, when it can't (or when you pick it)",
      "auxo-installer --gui" in live and "auxo-installer --tui" in live and '[ "$rc" != 3 ]' in live)
check("Setup's window: its own class, floated and centred by Hyprland", 'setDesktopFileName("auxo-setup")' in open(S.__file__).read()
      and "class:^(auxo-setup)$" in open(os.path.join(HERE, "packages/auxo-tools/files/share/auxo/rices/hyprland/hypr/hyprland.conf")).read())
pk = open(os.path.join(HERE, "mklive/packages.txt")).read()
check("the ISO carries Qt Quick 3D, PyQt6 and Mesa for it", all(p in pk for p in ("python3-pyqt6-declarative", "qt6-quick3d",
                                                                                 "mesa-dri", "font-inter")))
check("…and every PyQt6 piece Qt Quick needs (Void's declarative package doesn't pull in network or gui)",
      all(f"python3-pyqt6-{m}" in pk for m in ("gui", "network", "declarative")))
check("the installer package ships the screens", "setup_qml/*.qml" in open(os.path.join(HERE, "packages/build-xbps.sh")).read())
check("auxo-installer --setup runs it", "--setup" in open(os.path.join(HERE, "installer/auxo-installer")).read())

QCoreApplication.processEvents()
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
