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

    // 5.8: two looks for the whole shell. "rounded" (the default): soft corners, frosted panels, soft
    // shadows, Inter. "pixel": 5.6's square panels, solid outlines, hard drop shadows, the pixel font.
    readonly property bool pixel: p.shellStyle === "pixel"
    readonly property string font: p.font || (pixel ? "Pixelify Sans" : "Inter")
    readonly property string mono: p.mono || "Departure Mono"
    readonly property bool animations: p.animations === undefined ? true : p.animations
    readonly property bool blur: p.blur === undefined ? true : p.blur
    readonly property bool scene: p.scene === true          // the wallpaper is an Auxo pixel scene
    // which one: "bloodmoon", "frost", "ember" … (the living sky moves differently in each)
    readonly property string sceneName: {
        const m = (p.wallpaper || "").match(/auxo-(?:mood-|occasion-)?([a-z]+)\.png$/)
        return scene && m ? m[1] : ""
    }

    readonly property int radius: pixel ? 0 : 12           // buttons, rows, fields
    readonly property int radiusBig: pixel ? 0 : 20        // panels and popups
    readonly property int radiusSmall: pixel ? 0 : 8       // chips, small keys
    readonly property int stroke: pixel ? 2 : 1
    readonly property int shadow: pixel ? 6 : 0            // the pixel look's hard shadow offset
    readonly property color shadowColor: Qt.darker(accent, 1.7)
    // frosted panels: see-through when the compositor blurs behind them
    // (only Hyprland blurs behind the shell; elsewhere the panels stay nearly solid so text reads well)
    readonly property bool compositorBlurs: !!Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE")
    // the Mac style's Liquid Glass (Settings → Windows & bar → Liquid Glass): how see-through, how much it shines
    readonly property var glass: p.glass || ({ see: 0.58, blur: 9, shine: 0.42, tinted: false })
    readonly property bool macGlass: Config.layout === "mac" && !pixel && blur && compositorBlurs
    readonly property real glassAlpha: Math.max(0.08, Math.min(0.96, 1 - glass.see))
    readonly property real glassShine: glass.shine
    readonly property real panelAlpha: pixel ? 0.97 : macGlass ? glassAlpha : (blur && compositorBlurs ? 0.8 : 0.95)
    readonly property color panelLine: pixel ? line : alpha(fg, 0.09)
    readonly property color hover: pixel ? bg3 : alpha(fg, 0.07)
    readonly property color selected: pixel ? fg : alpha(accent, 0.22)
    readonly property color selectedText: pixel ? bg : fg
    readonly property int pad: 12
    readonly property int textS: 13
    readonly property int text: 15
    readonly property int textL: 19
    readonly property int textXL: 28
    readonly property int textHuge: 56

    // motion (5.9): "calm" glides in and settles softly; "snappy" gets there fast
    readonly property bool calm: p.motion !== "snappy"
    readonly property int fast: animations ? (calm ? 180 : 120) : 0
    readonly property int normal: animations ? (calm ? 320 : 220) : 0
    readonly property int slow: animations ? (calm ? 480 : 340) : 0
    // moving and growing: decelerate into place (calm: a long, soft settle)
    readonly property int easing: pixel ? Easing.OutCubic : (calm ? Easing.OutQuart : Easing.OutQuint)
    // fading: ease in and out, so nothing pops
    readonly property int fade: Easing.InOutQuad
    // how far a popup grows from as it opens (1 = not at all)
    readonly property real popFrom: pixel ? 0.98 : (calm ? 0.96 : 0.93)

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
