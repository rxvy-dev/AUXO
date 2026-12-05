pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Axo's state, as auxo-axo writes it ($XDG_RUNTIME_DIR/auxo/axo.json): his mood, where he lives,
// what he's saying, his sprites in your accent and (walk mode) the windows he can stand on.
// The shell starts auxo-axo and keeps him running.
Singleton {
    id: root
    property var s: ({})
    readonly property string mode: s.mode || "corner"
    readonly property bool shown: !!s.sprites && mode !== "off"
    readonly property string corner: s.corner || "bottom-right"
    readonly property string mood: s.mood || "idle"
    readonly property var say: s.say || null
    readonly property string sprites: s.sprites ? "file://" + s.sprites : ""
    readonly property var frames: s.frames || ({})
    readonly property int w: s.w || 22
    readonly property int h: s.h || 24
    readonly property var windows: s.windows || []
    readonly property string pet: s.pet && s.pet !== "none" && s.petFrames ? s.pet : ""   // his friend, if he has one
    readonly property int petFrames: s.petFrames || 0
    readonly property int pw: s.pw || 12
    readonly property int ph: s.ph || 10
    readonly property string file: (Quickshell.env("XDG_RUNTIME_DIR") || "/tmp") + "/auxo/axo.json"

    function ask(q) { Quickshell.execDetached(["auxo-axo", "ask", q]) }
    function poke() {
        const lines = ["Hi! Super, then ? and a question, and I'll answer it.", "Need something? Ask me: Super, then ?",
                       "That tickles.", "I'm Axo. I live here now."]
        Quickshell.execDetached(["auxo-axo", "say", lines[Math.floor(Math.random() * lines.length)], "wave"])
    }

    // auxo-axo replaces the file each time (and may start after us), so look again every second too
    Timer { interval: 1000; running: true; repeat: true; onTriggered: state.reload() }
    FileView {
        id: state
        path: root.file
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.s = JSON.parse(text()) } catch (e) { } }
    }
    // auxo-axo itself (it quits right away if one is already running)
    Process {
        id: daemon
        command: ["auxo-axo", "run"]
        running: true
        onExited: restart.start()
    }
    Timer { id: restart; interval: 5000; onTriggered: daemon.running = true }
}
