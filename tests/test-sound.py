#!/usr/bin/env python3
"""auxo-sound: pactl JSON parsing, the commands it runs, and the panel offscreen.
  python3 tests/test-sound.py [--shots DIR]"""
import importlib.machinery
import importlib.util
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PKG = os.path.join(HERE, "packages/auxo-tools/files")
sys.path.insert(0, os.path.join(PKG, "lib"))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["AUXO_LIB"] = os.path.join(PKG, "lib")
os.environ["AUXO_HOME"] = tempfile.mkdtemp()
os.environ["AUXO_LAUNCHER_STAY"] = "1"
from auxo_audio import Audio  # noqa: E402

SHOTS = sys.argv[sys.argv.index("--shots") + 1] if "--shots" in sys.argv else None
passed = failed = 0


def check(name, cond):
    global passed, failed
    passed += bool(cond)
    failed += not cond
    if not cond:
        print("  ✗", name)


def vol(p):
    return {"front-left": {"value_percent": f"{p}%"}, "front-right": {"value_percent": f"{p}%"}}


SINKS = [{"name": "alsa_output.pci.analog-stereo", "description": "Family 17h HD Audio Controller Analog Stereo",
          "volume": vol(64), "mute": False, "ports": [{"name": "analog-output-headphones"}],
          "active_port": "analog-output-headphones"},
         {"name": "alsa_output.hdmi", "description": "RTX 5080 HDMI / DisplayPort 1", "volume": vol(100), "mute": False,
          "ports": [], "active_port": None}]
SOURCES = [{"name": "alsa_output.pci.analog-stereo.monitor", "description": "Monitor of Analog", "volume": vol(100),
            "mute": False},
           {"name": "alsa_input.usb-blue-yeti", "description": "Yeti Stereo Microphone", "volume": vol(80), "mute": True}]
APPS = [{"index": 42, "volume": vol(90), "mute": False,
         "properties": {"application.name": "Firefox", "media.name": "YouTube", "application.icon_name": "firefox"}},
        {"index": 43, "volume": vol(50), "mute": False,
         "properties": {"application.name": "Spotify", "media.name": "Spotify"}}]
calls = []
defaults = {"sink": "alsa_output.pci.analog-stereo", "source": "alsa_input.usb-blue-yeti"}


def run(argv, timeout=4):
    if argv[:3] == ["pactl", "--format=json", "list"]:
        return 0, json.dumps({"sinks": SINKS, "sources": SOURCES, "sink-inputs": APPS, "cards": [],
                              "source-outputs": []}[argv[3]])
    if argv[1].startswith("get-default-"):
        return 0, defaults[argv[1].split("-")[-1]] + "\n"
    calls.append(argv[1:])
    if argv[1].startswith("set-default-"):
        defaults[argv[1].split("-")[-1]] = argv[2]
    return 0, ""


a = Audio(runner=run)
outs = a.outputs()
check("outputs parsed, default marked", [o["default"] for o in outs] == [True, False] and outs[0]["volume"] == 64)
check("friendly device names", outs[0]["label"] == "Built-in Analog Stereo")
check("headphones detected", outs[0]["headphones"] and not outs[1]["headphones"])
ins = a.inputs()
check("microphones without monitor sources", [i["label"] for i in ins] == ["Yeti Stereo Microphone"] and ins[0]["muted"])
apps = a.apps()
check("apps playing", [x["label"] for x in apps] == ["Firefox", "Spotify"] and apps[0]["volume"] == 90)
a.set_volume("sink", "alsa_output.hdmi", 140)
a.set_volume("sink", "alsa_output.hdmi", 999)
check("volume set (capped at 150%)", calls[-2] == ["set-sink-volume", "alsa_output.hdmi", "140%"]
      and calls[-1] == ["set-sink-volume", "alsa_output.hdmi", "150%"])
a.set_mute("app", 43, True)
check("app mute", calls[-1] == ["set-sink-input-mute", "43", "1"])
calls.clear()
a.set_default("sink", "alsa_output.hdmi")
check("switching output moves what's playing", calls[0] == ["set-default-sink", "alsa_output.hdmi"]
      and ["move-sink-input", "42", "alsa_output.hdmi"] in calls and ["move-sink-input", "43", "alsa_output.hdmi"] in calls)
defaults["sink"] = "alsa_output.pci.analog-stereo"

# ── the panel ──
from PyQt6.QtWidgets import QApplication, QPushButton, QSlider  # noqa: E402

loader = importlib.machinery.SourceFileLoader("auxo_sound", os.path.join(PKG, "bin/auxo-sound"))
spec = importlib.util.spec_from_loader(loader.name, loader)
M = importlib.util.module_from_spec(spec)
loader.exec_module(M)
app = QApplication(sys.argv[:1])
for style in ("mac", "windows"):
    calls.clear()
    w = M.Sound(style, audio=Audio(runner=run))
    w.timer.stop()
    w.show()
    app.processEvents()
    sliders = w.findChildren(QSlider)
    check(f"{style}: output, mic and 2 app sliders", len(sliders) == 4)
    devices = [b for b in w.findChildren(QPushButton) if b.objectName() == "device"]
    check(f"{style}: both outputs listed, current ticked", any(b.isChecked() and "Built-in" in b.text() for b in devices)
          and any("HDMI" in b.text() for b in devices))
    w.out_slider.setValue(30)
    check(f"{style}: output slider sets the volume", ["set-sink-volume", "alsa_output.pci.analog-stereo", "30%"] in calls)
    w.mic_mute.setChecked(False)
    check(f"{style}: mic unmute", ["set-source-mute", "alsa_input.usb-blue-yeti", "0"] in calls)
    if SHOTS:
        os.makedirs(SHOTS, exist_ok=True)
        w.grab().save(os.path.join(SHOTS, f"sound-{style}.png"))
    before = len(w.findChildren(QSlider))
    w.refresh()
    check(f"{style}: no rebuild when nothing changed", len(w.findChildren(QSlider)) == before)
    w.close()

# ── every port on every card: a desktop with onboard sound (speakers + a headphone jack on one
#    sink) and an NVIDIA card whose HDMI is switched off (so it has no sink at all)
CARDS = [
    {"name": "alsa_card.pci-0000_0c_00.4", "properties": {"device.description": "Starship/Matisse HD Audio Controller",
                                                         "object.id": "50", "api.alsa.card": "2"},
     "active_profile": "output:analog-stereo+input:analog-stereo",
     "profiles": {"output:analog-stereo+input:analog-stereo": {"sinks": 1, "sources": 1, "priority": 6565, "available": True},
                  "output:analog-stereo": {"sinks": 1, "sources": 0, "priority": 6500, "available": True},
                  "off": {"sinks": 0, "sources": 0, "priority": 0, "available": True}},
     "ports": {"analog-output-lineout": {"description": "Line Out", "type": "Line", "availability": "available",
                                         "profiles": ["output:analog-stereo+input:analog-stereo", "output:analog-stereo"]},
               "analog-output-headphones": {"description": "Headphones", "type": "Headphones", "availability": "available",
                                            "profiles": ["output:analog-stereo+input:analog-stereo", "output:analog-stereo"]},
               "analog-input-mic": {"description": "Microphone", "type": "Mic", "availability": "not available",
                                    "profiles": ["output:analog-stereo+input:analog-stereo"]}}},
    {"name": "alsa_card.pci-0000_01_00.1", "properties": {"device.description": "AD102 High Definition Audio Controller",
                                                         "object.id": "51", "api.alsa.card": "1"},
     "active_profile": "off",
     "profiles": {"output:hdmi-stereo": {"sinks": 1, "sources": 0, "priority": 5900, "available": True},
                  "output:hdmi-stereo-extra1": {"sinks": 1, "sources": 0, "priority": 5700, "available": True},
                  "off": {"sinks": 0, "sources": 0, "priority": 0, "available": True}},
     "ports": {"hdmi-output-0": {"description": "HDMI / DisplayPort", "type": "HDMI", "availability": "available",
                                 "profiles": ["output:hdmi-stereo"]},
               "hdmi-output-1": {"description": "HDMI / DisplayPort 2", "type": "HDMI", "availability": "not available",
                                 "profiles": ["output:hdmi-stereo-extra1"]}}}]
SINKS2 = [{"name": "alsa_output.pci-0000_0c_00.4.analog-stereo", "description": "Starship/Matisse HD Audio Controller Analog Stereo",
           "volume": vol(60), "mute": False, "properties": {"device.id": "50"},
           "ports": [{"name": "analog-output-lineout"}, {"name": "analog-output-headphones"}],
           "active_port": "analog-output-lineout"},
          {"name": "bluez_output.AA_BB.1", "description": "WH-1000XM4", "volume": vol(40), "mute": False,
           "properties": {}, "ports": [], "active_port": None}]
state = {"default": "alsa_output.pci-0000_0c_00.4.analog-stereo", "calls": []}


def run2(argv, timeout=4):
    if argv[:3] == ["pactl", "--format=json", "list"]:
        return 0, json.dumps({"cards": CARDS, "sinks": SINKS2, "sources": [], "sink-inputs": APPS,
                              "source-outputs": []}[argv[3]])
    if argv[1] == "get-default-sink":
        return 0, state["default"] + "\n"
    state["calls"].append(argv[1:])
    if argv[1] == "set-card-profile":              # the HDMI card comes on: its sink appears
        CARDS[1]["active_profile"] = argv[3]
        SINKS2.append({"name": "alsa_output.pci-0000_01_00.1.hdmi-stereo", "description": "AD102 HDMI",
                       "volume": vol(100), "mute": False, "properties": {"device.id": "51"},
                       "ports": [{"name": "hdmi-output-0"}], "active_port": "hdmi-output-0"})
    if argv[1] == "set-sink-port":
        next(x for x in SINKS2 if x["name"] == argv[2])["active_port"] = argv[3]
    if argv[1] == "set-default-sink":
        state["default"] = argv[2]
    return 0, ""


a2 = Audio(runner=run2)
ch = a2.choices("sink")
labels = [c["label"] for c in ch]
check("choices: line out, headphones, HDMI (switched off) and Bluetooth", labels == [
    "Line Out · Built-in audio", "Headphones · Built-in audio", "HDMI / DisplayPort · Graphics card", "WH-1000XM4"])
check("choices: unplugged HDMI 2 and the mic jack are left out", not any("DisplayPort 2" in x for x in labels))
check("choices: only the port in use is current", [c["current"] for c in ch] == [True, False, False, False])
hp = next(c for c in ch if c["label"].startswith("Headphones"))
a2.use(hp["id"], wait=lambda s: None)
check("headphones on the same card: the port switches, no profile change",
      ["set-sink-port", "alsa_output.pci-0000_0c_00.4.analog-stereo", "analog-output-headphones"] in state["calls"]
      and not any(c[0] == "set-card-profile" for c in state["calls"]))
check("…and now headphones are current", [c["current"] for c in a2.choices("sink")][:2] == [False, True])
hd = next(c for c in a2.choices("sink") if c["label"].startswith("HDMI"))
dev = a2.use(hd["id"], wait=lambda s: None)
check("HDMI on the graphics card: profile on, default set, what's playing moves over",
      ["set-card-profile", "alsa_card.pci-0000_01_00.1", "output:hdmi-stereo"] in state["calls"]
      and dev == "alsa_output.pci-0000_01_00.1.hdmi-stereo" and state["default"] == dev
      and ["move-sink-input", "42", dev] in state["calls"])
bt = next(c for c in a2.choices("sink") if c["label"] == "WH-1000XM4")
a2.use(bt["id"], wait=lambda s: None)
check("Bluetooth (no card ports): straight to the default", state["default"] == "bluez_output.AA_BB.1")
print(f"{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
