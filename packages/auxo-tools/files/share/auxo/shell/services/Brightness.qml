pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Screen brightness (brightnessctl). `changed` fires for the OSD.
Singleton {
    id: root
    property real value: 1
    property bool available: false
    signal changed()
    Process {
        id: read
        command: ["brightnessctl", "-m", "-c", "backlight", "info"]
        stdout: StdioCollector {
            onStreamFinished: {
                const f = text.trim().split(",")
                if (f.length >= 4) { root.available = true; const v = parseInt(f[3]) / 100; if (Math.abs(v - root.value) > 0.004) { root.value = v } }
            }
        }
    }
    Timer { interval: 4000; running: true; repeat: true; triggeredOnStart: true; onTriggered: read.running = true }
    function set(v) {
        value = Math.max(0.01, Math.min(1, v))
        Quickshell.execDetached(["brightnessctl", "-q", "-c", "backlight", "set", Math.round(value * 100) + "%"])
        changed()
    }
    function step(d) { set(value + d) }
}
