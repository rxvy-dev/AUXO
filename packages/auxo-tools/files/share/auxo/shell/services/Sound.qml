pragma Singleton
import QtQuick
import Quickshell
import qs

// Little sounds for the retro layout (made for Auxo by branding/gen-retro-sounds.py, not anyone
// else's): startup, click, ding, error, shutdown. Off when `"sounds": false` is in shell.json.
Singleton {
    readonly property string dir: "/usr/share/sounds/auxo-retro/stereo"
    readonly property bool on: Config.layout === "retro" && Config.c.sounds !== false
    function play(name) {
        if (!on) return
        const f = dir + "/" + name + ".wav"
        Quickshell.execDetached(["sh", "-c", "pw-play \"$1\" 2>/dev/null || paplay \"$1\" 2>/dev/null || aplay -q \"$1\"", "sh", f])
    }
}
