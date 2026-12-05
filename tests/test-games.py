#!/usr/bin/env python3
"""Axo's mini-games (Axo Jump, Minesweeper) and his outfits and pets: the rules, high scores, the
sprites, the apps offscreen, and auxo-axo outfit / pet.

  python3 tests/test-games.py
"""
import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
os.environ["HOME"] = tempfile.mkdtemp()
os.environ["XDG_DATA_HOME"] = os.path.join(os.environ["HOME"], ".local/share")
import auxo_games as G  # noqa: E402
import auxo_axo_art as A  # noqa: E402

G.SCORES = os.path.join(os.environ["XDG_DATA_HOME"], "auxo", "games.json")
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


print("▲ Axo Jump")
j = G.Jump(seed=1)
check("starts ready; the first jump starts the run", j.state == "ready" and j.jump() and j.state == "run")
j.reset(); j.state = "run"
top = j.y
j.jump()
peak = top
for _ in range(120):
    j.step(1 / 60)
    peak = min(peak, j.y)
check("a jump goes higher than a bug and lands again", top - peak > 20 and j.y == j.GROUND - j.AXO_H and j.jumps == 0)
j.reset(); j.state = "run"
check("a double jump, but not a triple", j.jump() and j.jump() and not j.jump())
j.reset(); j.state = "run"
j.obstacles = [[44, j.GROUND - 10, 12, 10, "bug"]]
j.next_at = 1e9
check("running into a bug ends the run", j.step(1 / 60) == "hit" and j.state == "over")
j.reset(); j.state = "run"; j.next_at = 1e9
for _ in range(600):
    j.step(1 / 60)
check("it speeds up and the score counts the distance", j.speed > 120 and j.score == int(j.dist / 10) > 0)
j = G.Jump(seed=4); j.jump(); j.jumps = 0
spawned = set()
for _ in range(60 * 60):
    j.step(1 / 60)
    for o in j.obstacles:
        if 50 < o[0] < 72 and j.jumps == 0 and o[4] == "bug":
            j.jump()
        spawned.add(o[4])
    if j.state != "run":
        break
check("bugs show up, then glitches once you're far enough", "bug" in spawned and ("glitch" in spawned or j.dist < 2500))

print("▲ Minesweeper")
m = G.Mines(9, 9, 10, seed=2)
opened = m.open(4, 4)
check("the first click is safe, and so are its neighbours", not m.mine[4][4]
      and not any(m.mine[b][a] for a, b in m.neighbours(4, 4)) and sum(map(sum, m.mine)) == 10)
check("an empty area opens by itself", len(opened) > 1)
mx, my = next((x, y) for y in range(9) for x in range(9) if m.mine[y][x])
m.flag(mx, my)
check("flags count down", m.flags_left() == 9 and m.flagged[my][mx])
m.flag(mx, my)
won = G.Mines(9, 9, 10, seed=3)
won.open(0, 0)
for y in range(9):
    for x in range(9):
        if not won.mine[y][x]:
            won.open(x, y)
check("open every safe square: you win", won.state == "won")
lost = G.Mines(9, 9, 10, seed=3)
lost.open(0, 0)
bx, by = next((x, y) for y in range(9) for x in range(9) if lost.mine[y][x])
lost.open(bx, by)
check("open a mine: you lose, and it's marked", lost.state == "lost" and lost.boom == (bx, by))
c = G.Mines(9, 9, 10, seed=7)
c.open(4, 4)
num = next(((x, y) for y in range(9) for x in range(9) if c.opened[y][x] and c.count(x, y) > 0), None)
if num:
    for a, b in c.neighbours(*num):
        if c.mine[b][a]:
            c.flag(a, b)
    before = sum(map(sum, c.opened))
    c.chord(*num)
    check("clicking a number with its flags placed opens the rest", sum(map(sum, c.opened)) >= before
          and c.state in ("play", "won"))
check("three sizes: Easy, Medium, Hard", list(G.LEVELS) == ["easy", "medium", "hard"] and G.LEVELS["hard"] == (30, 16, 99))

print("▲ high scores")
check("a first score is a record", G.record("jump", "best", 120) and G.best("jump") == 120)
check("a lower score isn't", not G.record("jump", "best", 80) and G.best("jump") == 120)
check("times: lower is better", G.record("mines", "easy", 90, lower=True) and G.record("mines", "easy", 60, lower=True)
      and not G.record("mines", "easy", 75, lower=True) and G.best("mines", "easy") == 60)

print("▲ outfits and pets")
check("nine outfits, four pets (and none)", len(A.OUTFITS) == 10 and set(A.PETS) == {"none", "cat", "drone", "slime", "baby"})
check("every pet frame is 12×10", all(len(f) == A.PH and all(len(r) == A.PW for r in f)
                                      for _n, fr in A.PETS.values() for f in fr))
d = tempfile.mkdtemp()
meta = A.write_strips(d, outfit="crown", pet="cat")
check("sprites with an outfit and a pet: axo-*.png, pet.png, axo.json", os.path.exists(f"{d}/pet.png")
      and meta["petFrames"] == 4 and meta["outfit"] == "crown" and os.path.exists(f"{d}/axo-idle.png"))
plain = tempfile.mkdtemp()
A.write_strips(plain)
check("the outfit changes the picture", open(f"{d}/axo-idle.png", "rb").read() != open(f"{plain}/axo-idle.png", "rb").read())
f1, f2 = A.strips()["idle"][0], A.strips()["idle"][1]
check("the outfit moves with him (frames know where he is)", f1.origin != f2.origin)
custom = A.outfit_pixels("custom", A.colours(), {"pixels": [[3, 1, "#00ff00"], [4, 1, "bad"]]})
check("a custom outfit from Auxo Paint", custom == [(3, 1, (0, 255, 0, 255))])
env = dict(os.environ, AUXO_LIB=os.path.join(PKG, "lib"))
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-axo", "outfit", "wizard"], env=env, capture_output=True, text=True)
r2 = subprocess.run([sys.executable, f"{PKG}/bin/auxo-axo", "pet", "slime"], env=env, capture_output=True, text=True)
cfg = json.load(open(os.path.join(os.environ["HOME"], ".config/auxo/axo.json")))
check("auxo-axo outfit wizard / pet slime", r.returncode == 0 and r2.returncode == 0 and cfg["outfit"] == "wizard"
      and cfg["pet"] == "slime")
r = subprocess.run([sys.executable, f"{PKG}/bin/auxo-axo", "outfit", "custom"], env=env, capture_output=True, text=True)
check("custom needs an outfit drawn first", r.returncode != 0 and "Auxo Paint" in r.stderr)

print("▲ the apps (offscreen)")


def load(name):
    loader = importlib.machinery.SourceFileLoader(name.replace("-", "_"), f"{PKG}/bin/{name}")
    spec = importlib.util.spec_from_loader(loader.name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


from PyQt6.QtWidgets import QApplication  # noqa: E402
app = QApplication([])
J = load("auxo-jump")
v = J.JumpView()
v.show()
v.press()
for _ in range(20):
    v.tick()
img = v.grab()
check("Axo Jump runs and draws", v.game.state == "run" and not img.isNull() and img.width() >= 640)
Mn = load("auxo-mines")
w = Mn.Mines("easy")
w.show()
w.game.open(4, 4)
w.refresh()
check("Minesweeper shows the board, the counter and Axo", not w.grab().isNull() and w.left.text() == "010"
      and not w.face.icon().isNull())
w.pick.setCurrentIndex(w.pick.findData("hard"))
check("Hard is 30×16", w.game.w == 30 and w.game.h == 16)
print("▲ Auxo Paint")
P = load("auxo-paint")
bindir = tempfile.mkdtemp()
calls = os.path.join(bindir, "calls")
for tool in ("auxo-axo", "auxo-tweak"):
    open(os.path.join(bindir, tool), "w").write(f'#!/bin/sh\necho "{tool} $*" >> {calls}\n')
    os.chmod(os.path.join(bindir, tool), 0o755)
os.environ["PATH"] = bindir + ":" + os.environ["PATH"]
from PyQt6.QtGui import QColor  # noqa: E402
po = P.Paint(outfit=True)
po.canvas.img.setPixelColor(A.OX + 4, A.OY - 1, QColor("#00ff00"))
saved = po.save()
data = json.load(open(saved))
check("an outfit saves where auxo-axo reads it, relative to Axo", data["pixels"] == [[4, -1, "#00ff00"]]
      and saved == os.path.expanduser("~/.config/auxo/axo-outfit.json"))
check("…and Axo puts it on", "auxo-axo outfit custom" in open(calls).read())
check("drawing it again: the outfit loads back", P.Paint(outfit=True).outfit_pixels() == [[4, -1, "#00ff00"]])
os.environ["AUXO_PAINT_NAME"] = "test-wall"
pw = P.Paint()
pw.canvas.img.setPixelColor(0, 0, QColor("#ff0000"))
path = pw.save(set_wallpaper=True)
from PyQt6.QtGui import QImage  # noqa: E402
big = QImage(path)
sw, sh = P.screen_size()
check("a wallpaper is scaled up with whole pixels to cover the screen", big.width() >= sw and big.height() >= sh
      and big.width() % 320 == 0 and big.pixelColor(1, 1).name() == "#ff0000")
check("…the small original is kept to edit again, and it's set as the wallpaper",
      os.path.exists(path.replace(".png", ".small.png")) and f"auxo-tweak wallpaper {path}" in open(calls).read())
pw.canvas.snapshot()
pw.canvas.img.setPixelColor(5, 5, QColor("#00ff00"))
pw.canvas.undo()
check("undo", pw.canvas.img.pixelColor(5, 5).name() != "#00ff00")
pw.canvas.color = QColor("#123456")
pw.canvas.fill(P.QPoint(100, 100) if hasattr(P, "QPoint") else __import__("PyQt6.QtCore").QtCore.QPoint(100, 100))
check("fill fills the area", pw.canvas.img.pixelColor(200, 150).name() == "#123456")
for name in ("auxo-jump", "auxo-mines", "auxo-paint"):
    desk = open(f"{PKG}/applications/{name}.desktop").read()
    check(f"{name}: in the menu, with its own icon", f"Exec={name}" in desk and ("Game;" in desk or "Graphics;" in desk)
          and os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/{name}.svg"))

print(f"\n{passed} passed, {failed} failed", flush=True)
os._exit(1 if failed else 0)
