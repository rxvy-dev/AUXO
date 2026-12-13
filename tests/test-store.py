#!/usr/bin/env python3
"""auxo-store: xbps/flatpak output parsing, the commands it runs, and the window offscreen
(search, install through a fake pkexec, button states, the Flathub prompt)."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
os.environ["AUXO_HOME"] = tempfile.mkdtemp()
os.environ["HOME"] = os.environ["AUXO_HOME"]
import auxo_store  # noqa: E402
from auxo_store import Store  # noqa: E402

passed = failed = 0


def check(name, cond):
    global passed, failed
    passed += bool(cond)
    failed += not cond
    if not cond:
        print("  ✗", name)


appstream = []
state = {"void": {"firefox"}, "flat": {"com.discordapp.Discord": "Discord"}, "flathub": True}


def run(argv, timeout=60):
    if argv == ["xbps-query", "-l"]:
        return 0, "".join(f"ii {n}-1.0_1  something\n" for n in sorted(state["void"]))
    if argv[:2] == ["xbps-query", "-Rs"]:
        return 0, ("[-] minetest-5.10.0_1    Infinite-world block sandbox game\n"
                   "[-] minetest-devel-5.10.0_1  headers\n"
                   "[*] firefox-145.0_1  Mozilla Firefox web browser\n")
    if argv[:2] == ["flatpak", "remotes"]:
        return 0, "flathub\n" if state["flathub"] else ""
    if argv[:3] == ["flatpak", "list", "--app"]:
        return 0, "".join(f"{i}\t{n}\t1.0\n" for i, n in state["flat"].items())
    if argv[:3] == ["flatpak", "update", "--appstream"]:
        appstream.append(argv)
        return 0, ""
    if argv[:2] == ["flatpak", "search"]:
        if argv[-1].lower() not in "a launcher for minecraft prism":
            return 0, "com.example.Other\tOther\tSomething about roblox\n"
        return 0, "org.prismlauncher.PrismLauncher\tPrism Launcher\tA launcher for Minecraft\n"
    return 1, ""


s = Store(runner=run, have=lambda p: True)
check("installed Void packages parsed (name, not version)", s.void_installed() == {"firefox"})
check("installed Flathub apps", s.flat_installed() == {"com.discordapp.Discord": "Discord"})
cat = dict(s.catalog())
ff = [a for a in cat["Popular"] if a["name"] == "Firefox"][0]
dc = [a for a in cat["Chat & media"] if a["name"] == "Discord"][0]
check("catalog marks what's installed", ff["installed"] and dc["installed"])
check("Popular has Discord with Vencord (Vesktop); Discord's own app is under Chat & media",
      [a["id"] for a in cat["Popular"] if "Discord" in a["name"]] == ["dev.vencord.Vesktop"])
res = s.search("mine")
names = [a["name"] for a in res]
check("search: Void + Flathub, no -devel", "minetest" in names and "Prism Launcher" in names
      and "minetest-devel" not in names)
check("search: Flathub's app list fetched first (flatpak search reads only a local copy), once a day",
      len(appstream) == 1 and (s.search("mine") or True) and len(appstream) == 1)
sob = s.search("roblox")
check("search: the hand-picked apps match by name and description, first (Sober for 'roblox')",
      [a["id"] for a in sob if a["source"] == "flathub"][:2] == ["org.vinegarhq.Sober", "org.vinegarhq.Vinegar"]
      and s.search("SOBER")[0]["name"] == "Sober")
check("search: installed flag from xbps [*]", [a for a in res if a["name"] == "firefox"][0]["installed"])
check("Void install = pkexec xbps-install -Sy", s.command({"id": "gimp", "source": "void"}, "install", pkexec="pk")
      == ["pk", "xbps-install", "-Sy", "gimp"])
check("Void remove = pkexec xbps-remove -Ry", s.command({"id": "gimp", "source": "void"}, "remove", pkexec="pk")
      == ["pk", "xbps-remove", "-Ry", "gimp"])
check("Flathub install = flatpak install flathub ID", s.command({"id": "a.b.C", "source": "flathub"}, "install")
      == ["flatpak", "install", "-y", "--noninteractive", "flathub", "a.b.C"])
check("Steam = auxo-tweak gaming on", s.command({"id": "gaming on", "source": "auxo"}, "install", pkexec="pk",
                                                tweak="tw") == ["pk", "tw", "gaming", "on"])
voidnames = [pid for _c, apps in auxo_store.CATALOG for pid, src, *_ in apps if src == "void"]
known = "/tmp/void-pkgs.txt"
if os.path.exists(known):
    allp = set(open(known).read().split())
    check("every catalog Void package exists in Void", all(p in allp for p in voidnames))

# ── the window ──
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

bindir = tempfile.mkdtemp()
pk = os.path.join(bindir, "fake-pkexec")
calls = os.path.join(bindir, "calls")
open(pk, "w").write(f'#!/bin/sh\necho "$@" >> {calls}\necho "installing $3"\n')
os.chmod(pk, 0o755)
os.environ["AUXO_PKEXEC"] = pk
loader = importlib.machinery.SourceFileLoader("auxo_store_app", os.path.join(PKG, "bin/auxo-store"))
spec = importlib.util.spec_from_loader(loader.name, loader)
A = importlib.util.module_from_spec(spec)
loader.exec_module(A)
app = QApplication(sys.argv[:1])
if os.environ.get("AUXO_ICON_DIRS"):   # screenshots: a real icon theme (Papirus) instead of letter tiles
    from PyQt6.QtGui import QIcon
    QIcon.setThemeSearchPaths(os.environ["AUXO_ICON_DIRS"].split(":") + QIcon.themeSearchPaths())
    QIcon.setThemeName("Papirus-Dark")
w = A.StoreWindow(store=s)
w.resize(1080, 720)
if os.environ.get("AUXO_SHOT"):
    w.show()
    for _ in range(30):
        app.processEvents()
        time.sleep(0.02)
    w.grab().save(os.environ["AUXO_SHOT"])
check("Eclipse look (Inter, near-black)", "\"Inter\"" in w.styleSheet() and "#08080a" in w.styleSheet())
check("Sober (Roblox) is in Games, from Flathub", ("org.vinegarhq.Sober", "flathub") in
      [(pid, src) for c, apps in auxo_store.CATALOG if c == "Games" for pid, src, *_ in apps])
ids = [pid for _c, apps in auxo_store.CATALOG for pid, *_ in apps]
check("over 100 apps, none listed twice, a Browsers row", len(ids) > 100 and len(ids) == len(set(ids))
      and "Browsers" in [c for c, _a in auxo_store.CATALOG])
check("no card is wider than the window (long names are cut, not stretched)",
      max(c.minimumSizeHint().width() for c in w.cards) < 420)
check("Discover lists the catalog", len(w.cards) == sum(len(a) for _c, a in auxo_store.CATALOG))
gimp = [c for c in w.cards if c.app["id"] == "gimp"][0]
check("not installed → Install button", gimp.btn.text() == "Install")


def wait(cond, secs=8):
    end = time.time() + secs
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(0.02)
    return cond()


real_cmd = s.command


def install_and_mark(a, action, **kw):
    state["void"].add(a["id"]) if action == "install" else state["void"].discard(a["id"])
    return real_cmd(a, action, **kw)


s.command = install_and_mark
gimp.btn.click()
check("installing shows Working…", gimp.btn.text() == "Working…" and not gimp.btn.isEnabled())
check("…then Remove when done", wait(lambda: gimp.btn.text() == "Remove"))
check("ran pkexec xbps-install -Sy gimp", "xbps-install -Sy gimp" in open(calls).read())
check("status says where to find it", "find it in your app menu" in w.status.text())
A.QMessageBox.question = lambda *a, **k: QMessageBox.StandardButton.Yes
gimp.btn.click()
check("remove asks, runs xbps-remove, flips back to Install",
      wait(lambda: gimp.btn.text() == "Install") and "xbps-remove -Ry gimp" in open(calls).read())

w.search.setText("mine")
w.do_search()
check("search page fills in the background", wait(lambda: any(c.app["name"] == "Prism Launcher" for c in w.cards
                                                                if not c.isHidden())))
# typing, then Enter: two searches in a row, the first one's cards already deleted by Qt (this crashed,
# and no search ever showed results)
from PyQt6.QtCore import QCoreApplication, QEvent  # noqa: E402
for word in ("mine", "minet", "mine"):
    w.search.setText(word)
    w.do_search()
    wait(lambda: not w.workers)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    app.processEvents()
check("search again and again: the results show every time",
      wait(lambda: any(c.app["name"] == "Prism Launcher" for c in w.cards if not c.isHidden()))
      and w.pages[1][1].itemAt(0).widget().text().endswith("“mine”"))
state["flathub"] = False
w.check_flathub()
check("no Flathub: offers to add it", not w.flathub_btn.isHidden())
shown = []
A.QMessageBox.information = lambda *a, **k: shown.append(a[2])
spot = [c for c in w.cards if c.app["name"] == "Prism Launcher"][0]
spot.btn.click()
check("Flathub app without Flathub: says to add it first", shown and "Add Flathub first" in shown[0])
w.proc = None
w.close()
# Discord says "no working keyring" on Hyprland: Electron only looks for one on desktops it knows
import auxo_keyring as K  # noqa: E402
kh = tempfile.mkdtemp()
ex = f"{kh}/exports"
os.makedirs(ex)
open(f"{ex}/com.discordapp.Discord.desktop", "w").write(
    "[Desktop Entry]\nName=Discord\nExec=/usr/bin/flatpak run --branch=stable --arch=x86_64 "
    "--command=com.discordapp.Discord --file-forwarding com.discordapp.Discord @@u %U @@\nIcon=com.discordapp.Discord\n")
done = K.electron_fix(kh, exports=[ex])
mine = f"{kh}/.local/share/applications/com.discordapp.Discord.desktop"
txt = open(mine).read() if os.path.exists(mine) else ""
check("Discord gets --password-store=gnome-libsecret in your menu entry, before %U",
      done == [mine] and "com.discordapp.Discord --password-store=gnome-libsecret @@u %U @@" in txt and K.MARK in txt)
check("…written once, not again and again", K.electron_fix(kh, exports=[ex]) == [])
os.remove(f"{ex}/com.discordapp.Discord.desktop")
check("…and taken away with the app", K.electron_fix(kh, exports=[ex]) == [mine] and not os.path.exists(mine))
open(mine, "w").write("[Desktop Entry]\nName=My Discord\nExec=discord\n")
open(f"{ex}/com.discordapp.Discord.desktop", "w").write("[Desktop Entry]\nExec=flatpak run com.discordapp.Discord\n")
check("a menu entry you wrote yourself is left alone", K.electron_fix(kh, exports=[ex]) == []
      and "My Discord" in open(mine).read())
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
