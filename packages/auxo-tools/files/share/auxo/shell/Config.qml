pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// What the shell looks like: ~/.config/auxo/shell.json, written by `auxo-tweak style`.
//   layout: "bar" (a floating bar you build yourself + a dock; the default) | "auxo" (the island) | "windows" (taskbar) | "mac" (menu bar + dock)
//           | "retro" (a grey 3D taskbar and a Start button, 1998)
//   sky: false turns the living sky off · clock: "12h" · seconds: true
Singleton {
    id: root
    property var c: ({})
    readonly property string layout: ["bar", "auxo", "windows", "mac", "retro"].indexOf(c.layout) >= 0 ? c.layout : "bar"

    // 5.8 — the bar layout: a floating bar you build yourself, and a dock
    readonly property var bar: c.bar || ({})
    readonly property string barPosition: bar.position === "bottom" ? "bottom" : "top"
    readonly property bool barFloating: bar.floating !== false
    readonly property int barHeight: Math.max(30, Math.min(56, bar.height || 40))
    readonly property var barLeft: bar.left || ["launcher", "workspaces", "window"]
    readonly property var barCenter: bar.center || ["clock"]
    readonly property var barRight: bar.right || ["media", "tray", "status", "notifications", "power"]
    readonly property var dock: c.dock || ({})
    readonly property bool dockOn: dock.enabled !== false && barPosition === "top"
    readonly property int dockSize: Math.max(32, Math.min(72, dock.size || 48))
    readonly property bool dockAutohide: dock.autohide === true
    readonly property bool dockMagnify: dock.magnify !== false
    // your main monitor: the bar, the dock and pop-ups go there ("barOn": "all" puts a bar on every one)
    readonly property string primary: c.primary || ""
    readonly property bool barEverywhere: c.barOn !== "primary"
    function isPrimary(screen) {
        if (!screen) return false
        if (primary !== "") return screen.name === primary
        return Quickshell.screens.length > 0 && Quickshell.screens[0] === screen
    }
    function barScreens() { return barEverywhere ? Quickshell.screens : Quickshell.screens.filter(s => isPrimary(s)) }
    function mainScreens() { return Quickshell.screens.filter(s => isPrimary(s)) }
    readonly property bool twelveHour: c.clock === "12h"
    readonly property bool showSeconds: c.seconds === true
    // the living sky: stars twinkle and the odd shooting star crosses Auxo's pixel wallpapers
    readonly property bool sky: c.sky !== false && !Quickshell.env("AUXO_SAFE_GRAPHICS")
    readonly property string pinsFile: Quickshell.env("HOME") + "/.config/auxo/bar-pins"

    FileView {
        path: Quickshell.env("HOME") + "/.config/auxo/shell.json"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: { try { root.c = JSON.parse(text()) } catch (e) { root.c = {} } }
        onLoadFailed: root.c = {}
    }
}
