pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// The Auxo 5 look. Colours come from ~/.config/auxo/palette.json (written by auxo-tweak from your
// wallpaper or accent) and change with a short fade whenever that file changes.
Singleton {
    id: root
    property var p: ({})

    readonly property color bg: p.bg || "#08080a"
    readonly property color bg2: p.bg2 || "#111114"
    readonly property color bg3: p.bg3 || "#1a191d"
    readonly property color line: p.line || "#2a282e"
    readonly property color fg: p.fg || "#ecebee"
    readonly property color muted: p.muted || "#8a8590"
    readonly property color urgent: p.urgent || "#ff3b4a"
    readonly property color accentFg: p.accentFg || "#ffffff"
    property color accent: p.accent || "#e11d2e"
    property color accent2: p.accent2 || "#ff5a3c"
    Behavior on accent { ColorAnimation { duration: 600; easing.type: Easing.OutCubic } }
    Behavior on accent2 { ColorAnimation { duration: 600; easing.type: Easing.OutCubic } }

    readonly property string font: p.font || "Pixelify Sans"
    readonly property string mono: p.mono || "Departure Mono"
    readonly property bool animations: p.animations === undefined ? true : p.animations
    readonly property bool scene: p.scene === true          // the wallpaper is an Auxo pixel scene
    // which one: "bloodmoon", "frost", "ember" … (the living sky moves differently in each)
    readonly property string sceneName: {
        const m = (p.wallpaper || "").match(/auxo-(?:mood-|occasion-)?([a-z]+)\.png$/)
        return scene && m ? m[1] : ""
    }

    // sizes: square pixel corners, solid 2px outlines, hard drop shadows (no blur, no glow);
    // type sizes that land on the pixel font's grid
    readonly property int radius: 0
    readonly property int radiusBig: 0
    readonly property int stroke: 2
    readonly property int shadow: 6                 // how far the hard shadow sits down and right
    readonly property color shadowColor: Qt.darker(accent, 1.7)   // a dark shade of the accent, solid
    readonly property int pad: 12
    readonly property int textS: 13
    readonly property int text: 15
    readonly property int textL: 19
    readonly property int textXL: 28
    readonly property int textHuge: 56

    // motion
    readonly property int fast: animations ? 140 : 0
    readonly property int normal: animations ? 260 : 0
    readonly property int slow: animations ? 420 : 0

    function alpha(c, a) { return Qt.rgba(c.r, c.g, c.b, a) }
    function mix(a, b, t) { return Qt.rgba(a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t, 1) }

    FileView {
        id: file
        path: Quickshell.env("HOME") + "/.config/auxo/palette.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try { root.p = JSON.parse(text()) } catch (e) { console.warn("auxo: bad palette.json", e) }
        }
    }
}
