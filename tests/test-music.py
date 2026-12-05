#!/usr/bin/env python3
"""Auxo Music: the library (tags, albums, artists, playlists, liked songs), the visualizer maths,
the app offscreen, and its MPRIS interface (so the island, media keys and Axo see what's playing).

  python3 tests/test-music.py          (MPRIS checks run when dbus-run-session is there)
"""
import importlib.machinery
import importlib.util
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
home = tempfile.mkdtemp()
os.environ["HOME"] = home
os.environ["XDG_DATA_HOME"] = os.path.join(home, ".local/share")
import auxo_music as M  # noqa: E402

M.STATE = os.path.join(home, ".local/share/auxo/music.json")
passed = failed = 0


def check(name, ok):
    global passed, failed
    print(("  \033[32m✓\033[0m " if ok else "  \033[31m✗\033[0m ") + name)
    passed, failed = passed + bool(ok), failed + (not ok)


def tone(path, hz, secs=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"".join(struct.pack("<h", int(8000 * math.sin(2 * math.pi * hz * t / 8000)))
                               for t in range(8000 * secs)))


music = os.path.join(home, "Music")
tone(f"{music}/rxvy/Pixel Nights/02 Second.wav", 330)
tone(f"{music}/rxvy/Pixel Nights/01 First.wav", 220)
tone(f"{music}/Axo/Robot Songs/1 - Beep.wav", 440)
tone(f"{music}/.hidden/skip.wav", 100)
open(f"{music}/rxvy/Pixel Nights/notes.txt", "w").write("not music")

print("▲ the library")
lib = M.Library(music)
songs = lib.scan()
check("finds the songs (not hidden folders or other files)", len(songs) == 3)
first = [s for s in songs if s["album"] == "Pixel Nights"]
check("no tags: title, track, album and artist from the names", [s["title"] for s in first] == ["First", "Second"]
      and first[0]["track"] == 1 and first[0]["artist"] == "rxvy")
check("albums A to Z, tracks in order", [a for a, _ar, _s in lib.albums()] == ["Pixel Nights", "Robot Songs"]
      and [s["track"] for s in lib.albums()[0][2]] == [1, 2])
check("artists", [a for a, _s in lib.artists()] == ["Axo", "rxvy"])
lib.add_to_playlist("Night drive", first[1])
lib.add_to_playlist("Night drive", first[0])
check("playlists are .m3u files in Music/Playlists", lib.playlists() == ["Night drive"]
      and [s["title"] for s in lib.playlist("Night drive")] == ["Second", "First"])
check("liked songs remember", lib.like(first[0]) and [s["title"] for s in M.Library(music).scan() and
                                                      M.Library(music).playlist("Liked songs") or []] in ([], ["First"]))
lib2 = M.Library(music)
lib2.scan()
check("liked songs survive a restart", [s["title"] for s in lib2.playlist("Liked songs")] == ["First"])
check("no cover: none found (the app draws a pixel note)", not first[0]["cover"])

print("▲ the visualizer")
sig = [math.sin(2 * math.pi * 8 * i / 512) for i in range(512)]
b = M.bands(sig, 24)
check("24 bars between 0 and 1", len(b) == 24 and all(0 <= v <= 1 for v in b))
check("silence: flat", max(M.bands([0.0] * 512, 24)) == 0)
check("a low note lights the low bars more", sum(b[:6]) > sum(b[-6:]))
check("times", M.fmt_time(0) == "0:00" and M.fmt_time(125) == "2:05")

print("▲ the app (offscreen)")
loader = importlib.machinery.SourceFileLoader("auxo_music_app", f"{PKG}/bin/auxo-music")
spec = importlib.util.spec_from_loader(loader.name, loader)
A = importlib.util.module_from_spec(spec)
loader.exec_module(A)
A.M.STATE = M.STATE
from PyQt6.QtCore import QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication  # noqa: E402
app = QApplication([])
w = A.Music()
w.show()
for _ in range(10):
    app.processEvents()
check("opens on Albums with a cover for each", w.heading.text() == "Albums" and w.grid.count() == 2)
w.search.setText("beep")
check("search finds songs", w.list.count() == 1 and "Beep" in w.list.item(0).text())
w.search.clear()
w.play_list(lib2.songs, 0)
check("playing: the title, the bar, the queue", w.current is not None and w.t_title.text() == lib2.songs[0]["title"])
w.viz.feed([0.5] * 32)
check("the visualizer draws", not w.viz.grab().isNull())
desk = open(f"{PKG}/applications/auxo-music.desktop").read()
check("in the app menu (Audio), opens music files, has an icon", "Exec=auxo-music %F" in desk and "Audio;" in desk
      and "audio/flac" in desk and os.path.exists(f"{PKG}/share/icons/hicolor/scalable/apps/auxo-music.svg"))
import auxo_desktops  # noqa: E402
check("installed with what it needs (multimedia, D-Bus, mutagen)",
      all(p in auxo_desktops.GUI_BASE for p in ("python3-pyqt6-multimedia", "python3-pyqt6-dbus", "python3-mutagen")))

print("▲ MPRIS (the island, media keys, Axo)")
if "--mpris-child" in sys.argv or not shutil.which("dbus-run-session") or not shutil.which("gdbus"):
    pass
if os.environ.get("AUXO_MPRIS_CHILD") != "1" and shutil.which("dbus-run-session") and shutil.which("gdbus"):
    r = subprocess.run(["dbus-run-session", sys.executable, __file__], env=dict(os.environ, AUXO_MPRIS_CHILD="1",
                                                                     # HOME is a temporary one here: keep pip's
                                                                     # --user packages (PyQt6 in CI) findable
                                                                     PYTHONPATH=os.pathsep.join(p for p in sys.path if p)),
                       capture_output=True, text=True, timeout=120)
    out = r.stdout
    if "MPRIS-NO-BUS" in out and "MPRIS-FAILED" not in out:
        # this machine's Qt has no D-Bus support (or no session bus): nothing to test here
        print("  (skipped: " + out.split("MPRIS-NO-BUS", 1)[1].splitlines()[0].strip() + ")")
    else:
        check("registers as an MPRIS player", "MPRIS-OK registered" in out)
        check("says what's playing (title, artist as a list, length)", "MPRIS-OK metadata" in out)
        check("media keys work (Pause over D-Bus)", "MPRIS-OK pause" in out)
        if "MPRIS-OK pause" not in out:
            print("  child output:\n" + "\n".join("    " + x for x in (out + r.stderr).splitlines()[-25:]))
elif os.environ.get("AUXO_MPRIS_CHILD") == "1":
    res = {}
    if not w.mpris:
        try:
            from PyQt6.QtDBus import QDBusConnection
            why = "no session bus" if not QDBusConnection.sessionBus().isConnected() else "registration failed"
        except ImportError as e:
            why = f"no QtDBus: {e}"
        print(f"MPRIS-NO-BUS {why}", flush=True)
        if why == "registration failed":
            print("MPRIS-FAILED", flush=True)
        os._exit(0)

    def work():
        def call(*a):
            r = subprocess.run(["gdbus", "call", "--session", "-d", "org.mpris.MediaPlayer2.auxo-music", "-o",
                                "/org/mpris/MediaPlayer2", "-m", *a], capture_output=True, text=True, timeout=10)
            res.setdefault("errors", []).append(r.stderr.strip())
            return r
        try:
            res["status"] = call("org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player",
                                 "PlaybackStatus").stdout
            res["meta"] = call("org.freedesktop.DBus.Properties.Get", "org.mpris.MediaPlayer2.Player", "Metadata").stdout
            res["pause"] = call("org.mpris.MediaPlayer2.Player.Pause").returncode
            time.sleep(0.6)
        except Exception as e:  # noqa: BLE001 — reported below
            res["exception"] = repr(e)
        res["done"] = True
    t = threading.Thread(target=work, daemon=True)
    QTimer.singleShot(700, t.start)
    quitter = QTimer()                      # quit from the GUI thread once the calls are done
    quitter.timeout.connect(lambda: res.get("done") and app.quit())
    quitter.start(100)
    app.exec()
    print("MPRIS-DEBUG", {k: v for k, v in res.items() if k != "meta"}, "status:", w.status(), flush=True)
    # a machine without sound may never start playing: any status means it answered
    if w.mpris and any(x in res.get("status", "") for x in ("Playing", "Paused", "Stopped")):
        print("MPRIS-OK registered", flush=True)
    m = res.get("meta", "")
    if "xesam:title" in m and "xesam:artist': <['" in m:
        print("MPRIS-OK metadata", flush=True)
    if res.get("pause") == 0 and w.status() in ("Paused", "Stopped"):
        print("MPRIS-OK pause", flush=True)
    os._exit(0)
else:
    print("  (skipped: no dbus-run-session/gdbus)")

print(f"\n{passed} passed, {failed} failed", flush=True)
os._exit(1 if failed else 0)
