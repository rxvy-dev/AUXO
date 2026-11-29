pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// What the shell looks like: ~/.config/auxo/shell.json, written by `auxo-tweak style`.
//   layout: "auxo" (the island + command center) | "windows" (taskbar) | "mac" (menu bar + dock)
//           | "retro" (a grey 3D taskbar and a Start button, 1998)
//   sky: false turns the living sky off · clock: "12h" · seconds: true
Singleton {
    id: root
    property var c: ({})
    readonly property string layout: ["auxo", "windows", "mac", "retro"].indexOf(c.layout) >= 0 ? c.layout : "auxo"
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
