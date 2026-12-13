#!/usr/bin/env python3
"""Opens Auxo Settings offscreen against a fake root and clicks through it (needs PyQt6).

  python3 tests/test-settings.py [--shots DIR]
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
passed = failed = 0


def check(label, ok):
    global passed, failed
    print(f"  {'\033[32m✓' if ok else '\033[31m✗'}\033[0m {label}")
    passed, failed = passed + bool(ok), failed + (not ok)


print("▲ Auxo Settings (offscreen)")
try:
    import PyQt6  # noqa: F401
except ImportError:
    print("  (PyQt6 not installed — skipping: pip install PyQt6)")
    sys.exit(0)

root = tempfile.mkdtemp()
home = tempfile.mkdtemp()
os.makedirs(f"{root}/etc/auxo")
open(f"{root}/etc/auxo/auxo.conf", "w").write('ACCENT="emerald"\nDESKTOP="hyprland"\nKERNEL="linux"\nFIREWALL="on"\nAI="on"\n')
shutil.copytree(f"{PKG}/share/wallpapers", f"{root}/usr/share/wallpapers")
# a stand-in for auxo-tweak and pkexec that records what the app asks for
calls = os.path.join(home, "calls")
bindir = tempfile.mkdtemp()
fake = os.path.join(bindir, "fake-tweak")
MONS = json.dumps({"source": "hyprland", "desktop": "hyprland", "saved": {}, "detected": [
    {"name": "DP-1", "desc": "LG 27GP850", "enabled": True, "width": 2560, "height": 1440, "refresh": 144, "x": 0, "y": 0,
     "scale": 1, "rotate": "0", "vrr": False, "modes": ["2560x1440@144", "2560x1440@60", "1920x1080@60"]},
    {"name": "HDMI-A-1", "desc": "Dell", "enabled": True, "width": 1920, "height": 1080, "refresh": 60, "x": 0, "y": 0,
     "scale": 1, "rotate": "0", "vrr": False, "modes": ["1920x1080@60"]}]})
GPU = ('{"gpus": ["NVIDIA GeForce RTX 5080 [10de:2c02]"], "nvidia": "NVIDIA GeForce RTX 5080", "fits": "nvidia", '
       '"installed": [], "modeset": false, "hybrid": false, "prime": false}')
DOCTOR = ('[{"id": "login-vt", "title": "Login screen has its own console", "problem": "shares tty1", '
          '"fixable": true, "hint": "moves it"}, {"id": "disk", "title": "Free space on /", "problem": null, '
          '"fixable": true, "hint": ""}]')
open(fake, "w").write("#!/bin/sh\n"
                      f'echo "$@" >> {calls}\n'
                      f"if [ \"$1 $2\" = \"doctor --json\" ]; then echo '{DOCTOR}'; exit 0; fi\n"
                      f"if [ \"$1 $2\" = \"monitors --json\" ]; then echo '{MONS}'; exit 0; fi\n"
                      f"if [ \"$1 $2 $3\" = \"nvidia status --json\" ]; then echo '{GPU}'; exit 0; fi\n"
                      'echo ":: working"\n')
os.chmod(fake, 0o755)
ai = os.path.join(bindir, "fake-ai")
open(ai, "w").write("#!/bin/sh\n"
                    f"cat > {home}/ai-in.json\n"
                    "printf 'Turn on Bluetooth with:\\n\\n```\\nsudo auxo-tweak service bluetooth on\\n```\\n'\n")
os.chmod(ai, 0o755)
pk = os.path.join(bindir, "fake-pkexec")
open(pk, "w").write(f'#!/bin/sh\nshift\necho "root $@" >> {calls}\n')
os.chmod(pk, 0o755)
os.environ.update(QT_QPA_PLATFORM="offscreen", AUXO_ROOT=root, AUXO_HOME=home, AUXO_LIB=f"{PKG}/lib", AUXO_WALLPAPERS=f"{PKG}/share/wallpapers", AUXO_STYLE_PICS=f"{PKG}/share/auxo/styles",
                  AUXO_TWEAK=fake, AUXO_PKEXEC=pk, AUXO_AI=ai, AUXO_WALLPAPER=fake)
sys.path.insert(0, f"{PKG}/lib")
import importlib.machinery  # noqa: E402
import importlib.util  # noqa: E402
loader = importlib.machinery.SourceFileLoader("auxo_settings", f"{PKG}/bin/auxo-settings")
spec = importlib.util.spec_from_loader("auxo_settings", loader)
S = importlib.util.module_from_spec(spec)
loader.exec_module(S)
from PyQt6.QtCore import QEventLoop, QTimer  # noqa: E402
from PyQt6.QtWidgets import QApplication, QCheckBox, QPushButton, QToolButton  # noqa: E402

app = QApplication(sys.argv)
win = S.Settings()
win.resize(1100, 800)
win.show()
shots = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None


def wait(ms=300):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


def wait_proc():
    for _ in range(50):
        if not win.proc or win.proc.state() == win.proc.ProcessState.NotRunning:
            return
        wait(100)


def shot(name):
    if shots:
        os.makedirs(shots, exist_ok=True)
        win.grab().save(os.path.join(shots, f"settings-{name}.png"))


def log():
    return open(calls).read() if os.path.exists(calls) else ""


check("opens with ten pages (Axo too)", win.nav.count() == 10 and win.pages.count() == 10)
check("reads the accent from auxo.conf", S.accent_hex() == S.ACCENTS["emerald"])
names = [b.toolTip() for b in win.swatches.buttons()]
check("one swatch per accent, current one ticked", names == list(S.ACCENTS) and
      [b for b in win.swatches.buttons() if b.isChecked()][0].toolTip() == "emerald")
check("wallpaper grid lists the Auxo wallpapers", len(win.wall_btns.buttons()) >= 8)
wait(); shot("look")

win.swatches.buttons()[0].click(); wait_proc()
check("accent swatch runs pkexec auxo-tweak accent", f"root accent {names[0]}" in log())

for i, name in ((1, "windows"), (2, "desktop"), (3, "displays"), (4, "taskbar"), (5, "vpn"), (6, "system")):
    win.nav.setCurrentRow(i); wait(); shot(name)

win.nav.setCurrentRow(1)
win.s_gaps.setValue(20); win.s_round.setValue(4)
check("preview follows the sliders at once", win.preview.look["gaps"] == "20" and win.preview.look["rounding"] == "4")
wait(700); wait_proc()
check("slider changes are batched into one look set", "look set gaps=20 rounding=4" in log())
win.glass_btns["tinted"].click(); wait_proc()
check("Liquid Glass: Clear or Tinted (cloudy)", "glass=tinted" in log())
win.glass_sliders["glass_shine"].setValue(80); wait(700); wait_proc()
check("…and how see-through, frosted and shiny", "glass_shine=80" in log()
      and set(win.glass_sliders) == {"glass_see", "glass_blur", "glass_shine"})
win.term_spin.setValue(15); wait(700); wait_proc()
check("terminal text size: its own setting", "term_size=15" in log() and win.term_spin.specialValueText() == "Automatic")
win.term_spin.setValue(5); wait(700); wait_proc()
check("…'Automatic' follows the font size again", "term_size=0" in log())
before = log().count("look set")
win.set_look("bar", "bottom", now=True); wait_proc()
check("bar position applies right away", "look set bar=bottom" in log() and log().count("look set") == before + 1)
win.set_look("mode", "light", now=True); wait_proc(); wait(); shot("windows-light")
moods = [b for b in win.findChildren(QPushButton) if b.objectName() == "mood"]
check("Look: a pixel scene for every accent", len(moods) == 13 and all(not b.icon().isNull() for b in moods))
check("Auxo apps stay dark in Inter (light mode is for the desktop)", "#08080a" in win.styleSheet() and "\"Inter\"" in win.styleSheet() and "Pixelify Sans" not in win.styleSheet())

win.nav.setCurrentRow(2); wait()
cards = [w for w in win.findChildren(QPushButton) if w.text().startswith(("Switch to", "Re-apply"))]
check("a card for every desktop, Chrono included", len(cards) == 7 and any("Chrono" in c.text() for c in cards))
check("the current desktop offers to re-apply its rice", any(c.text() == "Re-apply the Auxo rice" for c in cards))
next(c for c in cards if c.text() == "Re-apply the Auxo rice").click(); wait_proc()
check("re-apply runs pkexec auxo-tweak rice hyprland", "root rice hyprland" in log())
# 5.10.1: the styles are pictures (tool buttons, five across)
mac = next((b for b in win.findChildren(QToolButton) if b.text() == "Mac" and b.toolTip().startswith("A menu bar")), None)
winb = next((b for b in win.findChildren(QToolButton) if b.text() == "Windows" and b.toolTip().startswith("A taskbar")), None)
check("Hyprland card offers the Windows style", winb is not None)
check("Hyprland card offers the Mac style", mac is not None)
import auxo_desktops as _AD  # noqa: E402
_tips = {d for _s, _r, _n, d in _AD.HYPR_STYLES}
check("…and all ten styles, each with its picture",
      sum(1 for b in win.findChildren(QToolButton) if b.toolTip() in _tips and not b.icon().isNull()) == 10)
mac.click(); wait_proc()
check("Mac style runs pkexec auxo-tweak rice hyprland-mac", "root rice hyprland-mac" in log())

# Displays
win.nav.setCurrentRow(3); win.load_displays(); wait(800); shot("displays")
check("Displays finds both screens, side by side", set(win.disp) == {"DP-1", "HDMI-A-1"}
      and win.disp["HDMI-A-1"]["x"] == win.disp["DP-1"]["w"])
check("modes listed with refresh rates", any("144 Hz" in win.disp_mode.itemText(i) for i in range(win.disp_mode.count())))
win.canvas.on_select("HDMI-A-1"); win.canvas.sel = "HDMI-A-1"
win.disp_rot.setCurrentIndex(win.disp_rot.findData("90")); win.disp_ws.setText("6-9"); win.disp_ws.textEdited.emit("6-9")
check("rotating swaps width and height", win.disp["HDMI-A-1"]["w"] == 1080 and win.disp["HDMI-A-1"]["h"] == 1920)
check("Apply turns on after a change", win.disp_apply.isEnabled())
win.apply_displays()
for _ in range(30):
    wait_proc(); wait(100)
    if "monitors set HDMI-A-1" in log() and "monitors set DP-1" in log():
        break
wait_proc()
check("Apply saves every screen with auxo-tweak monitors set",
      "monitors set DP-1 mode=highrr scale=auto position=0x0" in log() and "rotate=90" in log()
      and "workspaces=6-9" in log())
check("only the last save reloads the desktop", log().count("--no-apply") == 1)
a = {"name": "A", "x": 0, "y": 0, "w": 100, "h": 50}
b = {"name": "B", "x": 130, "y": 400, "w": 80, "h": 50}
S.snap(b, [a])
check("dropped screens snap against their neighbour", (b["x"], b["y"]) in ((0, 50), (100, 0), (100, 49)))

win.nav.setCurrentRow(6); wait()
fw = next(b for b in win.findChildren(QCheckBox) if b.text() == "Firewall")
check("switches show the current state", fw.isChecked())
fw.setChecked(False); wait_proc()
check("a switch runs pkexec auxo-tweak firewall off", "root firewall off" in log())
check("app bundles are listed", len(win.app_boxes) >= 8)
win.app_boxes[0].setChecked(True); win.install_apps(); wait_proc()
check("installing apps runs pkexec auxo-tweak apps", f"root apps {win.app_boxes[0].property('bundle')}" in log())
check("status line reports success", win.status.text().startswith("✓"))

# search jumps to the right page
win.jump("bluetooth"); wait()
check("search: “bluetooth” opens System → Services", win.nav.currentRow() == 6)
win.jump("gaps"); wait()
check("search: “gaps” opens Windows & bar", win.nav.currentRow() == 1)
win.jump("password"); wait()
check("search: “password” opens Health", win.nav.currentRow() == 7)
win.jump("refresh rate"); wait()
check("search: “refresh rate” opens Displays", win.nav.currentRow() == 3)

# presets + importing a rice
win.nav.setCurrentRow(1); wait()
next(b for b in win.findChildren(QPushButton) if b.text() == "Minimal").click(); wait_proc()
check("a preset runs look preset", "look preset minimal" in log())
rice = os.path.join(home, "friend.auxorice")
open(rice, "w").write("[auxo]\nname = Friend's rice\naccent = rose\n[look]\ngaps = 3\n")
from PyQt6.QtWidgets import QFileDialog, QMessageBox  # noqa: E402
QFileDialog.getOpenFileName = staticmethod(lambda *a, **k: (rice, ""))
QMessageBox.question = staticmethod(lambda *a, **k: QMessageBox.StandardButton.Yes)
win.import_rice(); wait_proc(); wait(300); wait_proc()
check("importing a rice runs look import, then offers its accent", f"look import {rice}" in log() and "root accent rose" in log())

# health
win.nav.setCurrentRow(7); win.check_health(); wait(800); shot("health")
check("health lists problems and the fix", "shares tty1" in win.health_box.itemAt(0).widget().text() and win.fix_btn.isEnabled())
check("sidebar shows how many to fix", "1 to fix" in win.nav.item(7).text())
win.fix_btn.click(); wait_proc()
check("Fix everything runs pkexec auxo-tweak doctor --fix", "root doctor --fix" in log())

# Ask Auxo
win.nav.setCurrentRow(8); wait()
check("AI on: no setup card, chat ready", not win.ai_setup.isVisible() and win.ask.isEnabled())
win.ask.setText("how do I turn on bluetooth?"); win.send_question()
for _ in range(40):
    wait(100)
    if win.ai_proc.state() == win.ai_proc.ProcessState.NotRunning:
        break
wait(200); shot("ask-auxo")
win.nav.setCurrentRow(9); wait(500); shot("axo")
check("the question goes to auxo-ai", "bluetooth" in open(os.path.join(home, "ai-in.json")).read())
check("the answer is shown", "Turn on Bluetooth" in win.chat_view.toPlainText())
check("suggested commands become Run links", "Run: auxo-tweak service bluetooth on" in win.chat_view.toPlainText())
win.run_suggested("auxo-tweak service bluetooth on"); wait_proc()
check("running a suggestion uses pkexec", "root service bluetooth on" in log())
win.run_suggested("auxo-tweak look preset glass"); wait_proc()
check("look suggestions run without a password", "\nlook preset glass" in "\n" + log())

check("Graphics: names the card and its driver", "RTX 5080" in win.gpu_label.text() and "<b>nvidia</b>" in win.gpu_label.text()
      and "nouveau" in win.gpu_label.text())
setup = [b for b in win.gpu_buttons if b.text() == "Set up the NVIDIA driver"]
check("Graphics: one-click NVIDIA setup button", len(setup) == 1)
setup[0].click(); wait_proc()
check("…runs auxo-tweak nvidia on with your password", "root nvidia on" in log())
check("old 'Gaming mode' switch renamed (Super+G is Gaming mode)", any(b.text() == "Gaming setup"
                                                                      for b in win.findChildren(QCheckBox)))
# live wallpaper (auxo-wallpaper): the fake records the call like auxo-tweak's
win.live_mode.setCurrentIndex(win.live_mode.findData("daynight"))
check("Day & night shows its pictures and times", not win.live_dn_row.isHidden() and win.live_video_row.isHidden()
      and "auxo-lagoon-night.jpg" in win.live_night_btn.text())
win.live_apply.click(); wait_proc()
check("Day & night runs auxo-wallpaper (no password)", "daynight /usr/share/wallpapers/auxo-lagoon.jpg "
      "/usr/share/wallpapers/auxo-lagoon-night.jpg --day 07:00 --night 19:00" in log() and "root daynight" not in log())
win.live_mode.setCurrentIndex(win.live_mode.findData("video"))
win.live_apply.click()
check("Video asks for a file first", "Choose a video first" in win.status.text())
win.live_video_file = "/home/x/Videos/rain.mp4"
win.live_apply.click(); wait_proc()
check("Video runs auxo-wallpaper video FILE", "video /home/x/Videos/rain.mp4" in log())
win.live_mode.setCurrentIndex(win.live_mode.findData("scene:snow"))
check("Pixel scenes need no files", win.live_dn_row.isHidden() and win.live_video_row.isHidden())
win.live_apply.click(); wait_proc()
check("A pixel scene runs auxo-wallpaper scene NAME", "scene snow" in log())

# icons: Papirus or Auxo Mono
win.icon_btns["mono"].click(); wait_proc()
check("Icons: Auxo Mono is a choice (look set icons=mono)", "icons=mono" in log())

from PyQt6.QtWidgets import QToolButton  # noqa: E402
# 5.8: the theme gallery
win.nav.setCurrentRow(0); app.processEvents()
tb = [b for b in win.findChildren(QToolButton) if b.objectName() == "theme"]
check("Themes: twelve whole looks with pictures", len(tb) == 12 and not tb[0].icon().isNull())
tb[3].click(); wait_proc()
check("…one click applies one (accent needs your password)", "root theme campfire" in log())
if shots:
    os.makedirs(shots, exist_ok=True)
    win.resize(1180, 1000); app.processEvents()
    win.grab().save(os.path.join(shots, "settings-themes.png"))

# 5.8: the bar, the dock, the main monitor, idle
win.nav.setCurrentRow(4); app.processEvents()
win.bar_add.setCurrentIndex(win.bar_add.findData("sysinfo")); win.bar_add_zone.setCurrentIndex(2)
win.bar_add_piece(); wait_proc()
check("Bar: add a piece on the right (bar set right=…)", "bar set right=" in log() and "sysinfo" in log())
win.dock_hide.setChecked(True); wait_proc()
check("Dock: hide until needed", "dock autohide=on" in log())
win.idle_lock.setCurrentIndex(win.idle_lock.findData("15")); win.idle_lock.activated.emit(win.idle_lock.currentIndex()); wait_proc()
check("When you're away: lock after 15 minutes (as you, no password)", "idle --lock 15" in log() and "root idle" not in log())
if shots:
    os.makedirs(shots, exist_ok=True)
    win.resize(1180, 1400); app.processEvents()
    win.grab().save(os.path.join(shots, "settings-bar.png"))

# game overlay
win.overlay_pos.setCurrentIndex(win.overlay_pos.findData("bottom-right"))
win.overlay_box.setChecked(True); wait_proc()
check("Game overlay: on, in the corner you pick", "root overlay on --position bottom-right" in log())

# Axo (auxo-axo): where he lives and what he does
from PyQt6.QtWidgets import QComboBox  # noqa: E402
axo_page = win.pages.widget(9)
where = [c for c in axo_page.findChildren(QComboBox) if c.findData("walk") >= 0]
check("Axo page: corner / walk / bar / off", len(where) == 1 and where[0].count() == 4)
check("Axo page: talk, tips, Aether and AI switches", {"Talks", "Tips now and then", "Watches my builds in Aether",
      "Uses Auxo AI"} <= {b.text() for b in axo_page.findChildren(QCheckBox)})

# 5.10: your own fonts
win.nav.setCurrentRow(0)
wait_proc()
btns = {b.text(): b for b in win.findChildren(QPushButton)}
check("Look has add-a-font and Google Font buttons", "Add a font file…" in btns and "Get a Google Font…" in btns)
check("…and says how before you've added any", "Add any font" in win.fonts_mine.text() and not win.font_rm.isEnabled())
orig = S.QInputDialog.getText
S.QInputDialog.getText = staticmethod(lambda *a, **k: ("Space Grotesk", True))
btns["Get a Google Font…"].click()
wait_proc()
S.QInputDialog.getText = orig
check("Get a Google Font runs auxo-tweak font get NAME", "font get Space Grotesk" in log())
fdir = os.path.join(home, ".local/share/fonts/auxo/Test Font")
os.makedirs(fdir)
src = subprocess.run(["fc-list", "--format", "%{file}\\n"], capture_output=True, text=True).stdout.split() if shutil.which("fc-list") else []
src = [f for f in src if f.endswith(".ttf")]
if src:
    shutil.copy(src[0], fdir)
    check("lists the fonts you added", win.fonts_refresh() and "Fonts you added" in win.fonts_mine.text()
          and win.font_rm.isEnabled())
# dropping a .ttf on the window (or double-clicking one: auxo-settings --add-font FILE) adds it
from PyQt6.QtCore import QMimeData, QPointF, QUrl, Qt as _Qt  # noqa: E402
from PyQt6.QtGui import QDropEvent  # noqa: E402
dropped = os.path.join(home, "Cool Font-Bold.ttf")
open(dropped, "wb").write(b"\0")
md = QMimeData()
md.setUrls([QUrl.fromLocalFile(dropped), QUrl.fromLocalFile(os.path.join(home, "notes.txt"))])
wait_proc()
win.dropEvent(QDropEvent(QPointF(10, 10), _Qt.DropAction.CopyAction, md, _Qt.MouseButton.NoButton,
                         _Qt.KeyboardModifier.NoModifier))
wait_proc()
check("dropping a .ttf on Settings adds it (and only the fonts)", f"font add {dropped}" in log() and "notes.txt" not in log())
check("the window takes drops", win.acceptDrops())
if shots:
    sa = win.pages.widget(0)
    from PyQt6.QtWidgets import QScrollArea as _SA
    for a in win.findChildren(_SA):
        if a.isVisible():
            a.ensureWidgetVisible(win.fonts_mine, 0, 260)
    wait(200)
    shot("fonts")

desk = subprocess.run(["desktop-file-validate", f"{PKG}/applications/auxo-settings.desktop"], capture_output=True,
                      text=True) if shutil.which("desktop-file-validate") else None
check("has a menu entry", os.path.exists(f"{PKG}/applications/auxo-settings.desktop") and
      (desk is None or desk.returncode == 0))
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
