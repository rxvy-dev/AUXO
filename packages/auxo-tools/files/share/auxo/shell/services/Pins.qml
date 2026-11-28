pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs

// Pinned apps (~/.config/auxo/bar-pins, the same list auxo-pins and Settings change).
Singleton {
    id: root
    property var ids: []
    readonly property var apps: ids.map(i => DesktopEntries.byId(i)).filter(a => !!a)
    function norm(id) { return (id || "").replace(/\.desktop$/, "") }
    FileView {
        path: Config.pinsFile
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: root.ids = text().split("\n").map(l => root.norm(l.trim())).filter(l => l && !l.startsWith("#"))
        onLoadFailed: root.ids = ["auxo-files", "auxo-browser", "kitty", "auxo-store", "auxo-settings"]
    }
    function has(id) { return ids.indexOf(norm(id)) >= 0 }
    function pin(id) { Quickshell.execDetached(["auxo-pins", "add", norm(id) + ".desktop"]) }
    function unpin(id) { Quickshell.execDetached(["auxo-pins", "remove", norm(id) + ".desktop"]) }
}
