pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// What the shell looks like: ~/.config/auxo/shell.json, written by `auxo-tweak style`.
//   layout: "auxo" (the island + command center) | "windows" (taskbar) | "mac" (menu bar + dock)
Singleton {
    id: root
    property var c: ({})
    readonly property string layout: ["auxo", "windows", "mac"].indexOf(c.layout) >= 0 ? c.layout : "auxo"
    readonly property bool twelveHour: c.clock === "12h"
    readonly property bool showSeconds: c.seconds === true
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
