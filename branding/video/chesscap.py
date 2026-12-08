"""Film Auxo Chess's 3D table (board3d.qml) for a video, frame by frame, perfectly smooth however slow it renders.

  QSG_FIXED_ANIMATION_STEP=1 QSG_RENDER_LOOP=basic xvfb-run python3 chesscap.py OUTDIR [--size 720x1280]
      [--seconds 30] [--from 0] [--every 1]

Every animation in the scene runs on Qt's animation clock; with QSG_FIXED_ANIMATION_STEP each drawn frame moves
it on exactly one step (1/60 s), so two drawn frames make one frame of 30 fps video. The physics steps the same
way (its timestep pinned to one frame). The game is scripted below (Legal's trap: Axo takes your queen and gets
mated, then smashes the board), with salty Axo on. Frames are written as JPEGs: OUTDIR/f00000.jpg…
"""
import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PKG = os.path.join(HERE, "..", "..", "packages", "auxo-tools", "files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("AUXO_CHESS_ART", os.path.join(PKG, "share", "auxo", "chess"))

from PyQt6.QtCore import QEventLoop, QObject, QTimer, QUrl  # noqa: E402
from PyQt6.QtGui import QGuiApplication  # noqa: E402
from PyQt6.QtQuick import QQuickView  # noqa: E402

import auxo_chess as C  # noqa: E402
import auxo_chess3d as C3  # noqa: E402
import auxo_chess_art as ART  # noqa: E402

FPS = 30
ACCENT, ACCENT2 = "#e11d2e", "#ff5a3c"


def say(event, **kw):
    import random
    return C.axo_line(event, random.Random(hash(event) % 1000), True, **kw)


class Film:
    def __init__(self, view):
        self.v = view
        self.r = view.rootObject()
        self.pos = C.Position.start()
        self.slots = None

    def set(self, **props):
        for k, val in props.items():
            self.r.setProperty(k, val)

    def board(self, pos, last=None):
        self.pos = pos
        self.slots = C3.track(self.slots, pos.b)
        self.set(slots=self.slots, last=list(last or []))

    def play(self, uci, mood=None, line=None):
        m = self.pos.parse(uci)
        self.board(self.pos.play(m), (m[0], m[1]))
        self.set(selected=-1, targets=[])
        if mood:
            self.set(mood=mood)
        if line is not None:
            self.set(speech=line)

    def select(self, name):
        sq = C.sq(name)
        self.set(selected=sq, targets=[m[1] for m in self.pos.legal() if m[0] == sq])


def opening():
    p = C.Position.start()
    for u in ("e2e4", "e7e5", "g1f3", "d7d6", "f1c4", "c8g4", "b1c3", "g7g6"):
        p = p.play(p.parse(u))
    return p


def script(f):
    """(seconds, action): the scene, cut to the music (128 bpm: a bar is 1.875 s, the drop at 3.75 s)."""
    return [
        (0.0, lambda: (f.set(axoWhite=False, flipped=False, mood="wave", salty=True, over=""),
                       f.board(opening(), (C.sq("g7"), C.sq("g6"))))),
        (0.6, lambda: f.set(speech=say("level_medium"))),
        (3.75, lambda: f.play("f3e5", "oops", say("lost_piece", taken="pawn"))),          # 5. Nxe5!
        (5.9, lambda: f.set(mood="think", speech=say("think"))),
        (7.5, lambda: f.play("g4d1", "celebrate", say("took_queen"))),                      # 5... Bxd1?? takes your queen
        (11.25, lambda: f.play("c4f7", "oops", "Oh shit. Check.")),                          # 6. Bxf7+
        (13.1, lambda: f.play("e8e7", "sad", "Fuck. Fine. My king's fine. It's FINE.")),     # 6... Ke7
        (15.2, lambda: f.select("c3")),
        (16.9, lambda: f.play("c3d5", "oops", "Checkmate?! Fuck this board! FUCK IT!")),     # 7. Nd5#
        (19.37, lambda: f.set(over="you")),                                                  # the fists land at 20.63
        (23.5, lambda: f.set(speech="I wasn't even trying. Rematch. NOW.")),
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--size", default="720x1280")
    ap.add_argument("--seconds", type=float, default=30)
    ap.add_argument("--start", type=float, default=0.0, help="only write frames from here (the rest still play)")
    ap.add_argument("--only", default="", help="write only these seconds (comma list), for test frames")
    ap.add_argument("--cam", default="", help="orbit pitch,yaw,y,distance")
    a = ap.parse_args()
    w, h = (int(x) for x in a.size.split("x"))
    os.makedirs(a.out, exist_ok=True)
    app = QGuiApplication(sys.argv)
    v = QQuickView()
    v.setResizeMode(QQuickView.ResizeMode.SizeRootObjectToView)
    v.resize(w, h)
    v.setSource(QUrl.fromLocalFile(C3.QML))
    if v.errors():
        print([e.toString() for e in v.errors()])
        return 1
    v.show()
    r = v.rootObject()
    r.setProperty("art", ART.ART_DIR)
    r.setProperty("axoArt", C3.axo_parts(ACCENT, ACCENT2))
    r.setProperty("boardImage", QUrl.fromLocalFile(os.path.join(ART.ART_DIR, ART.BOARDS["walnut-photo"]["file"])).toString())
    r.setProperty("accent", ACCENT)
    r.setProperty("accent2", ACCENT2)
    r.setProperty("textScale", w / 340)
    world = r.findChild(QObject, "world")
    world.setProperty("minimumTimestep", 1000 / 60)
    world.setProperty("maximumTimestep", 1000 / 60)
    orbit, cam = r.findChild(QObject, "orbit"), r.findChild(QObject, "cam")
    pitch, yaw, oy, dist = (float(x) for x in (a.cam or "-24,0,250,3350").split(","))
    from PyQt6.QtGui import QVector3D
    orbit.setProperty("position", QVector3D(0, oy, -170))
    cam.setProperty("z", dist)
    f = Film(v)
    cues = sorted(script(f), key=lambda c: c[0])
    only = [float(x) for x in a.only.split(",") if x]
    frames = int(a.seconds * FPS)

    def step():
        loop = QEventLoop()
        v.frameSwapped.connect(loop.quit)
        v.update()
        QTimer.singleShot(20000, loop.quit)
        loop.exec()
        v.frameSwapped.disconnect(loop.quit)

    def run():
        r.setProperty("armed", True)
        ci = 0
        for i in range(frames):
            t = i / FPS
            while ci < len(cues) and cues[ci][0] <= t + 1e-6:
                cues[ci][1]()
                ci += 1
            # a slow orbit round the table over the whole film
            orbit.setProperty("eulerRotation", QVector3D(pitch, yaw + 16 * (0.5 - t / a.seconds), 0))
            step()
            step()
            want = (t >= a.start) if not only else any(abs(t - s) < 0.5 / FPS for s in only)
            if want:
                v.grabWindow().save(os.path.join(a.out, f"f{i:05d}.jpg"), "JPG", 92)
            if i % 30 == 0:
                print(f"{t:5.1f}s", flush=True)
            if only and t > max(only):
                break
        app.quit()

    QTimer.singleShot(500, run)
    app.exec()
    return 0


if __name__ == "__main__":
    sys.exit(main())
