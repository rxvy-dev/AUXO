pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import qs

// Pinned apps (~/.config/auxo/bar-pins, the same list auxo-pins and Settings change).
Singleton {
    id: root
    property var ids: []
    // looked up again whenever the app list changes: the shell can read the pins before it has finished
    // finding the apps, and then every pin came up empty (an empty dock or taskbar) until a restart
    readonly property var apps: {
        const _all = DesktopEntries.applications.values
        return ids.map(i => DesktopEntries.byId(i)).filter(a => !!a)
    }
    function norm(id) { return (id || "").replace(/\.desktop$/, "") }
    FileView {
        path: Config.pinsFile
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        // an empty read is the file caught half-written (auxo-pins always writes a header): keep the list
        onLoaded: { const t = text(); if (t.trim() !== "") root.ids = t.split("\n").map(l => root.norm(l.trim())).filter(l => l && !l.startsWith("#")) }
        onLoadFailed: root.ids = ["auxo-files", "auxo-browser", "kitty", "auxo-store", "auxo-settings"]
    }
    function has(id) { return ids.indexOf(norm(id)) >= 0 }
    // shown at once; auxo-pins saves it (and the file, once written, is read back)
    function pin(id) { if (!has(id)) ids = ids.concat([norm(id)]); Quickshell.execDetached(["auxo-pins", "add", norm(id) + ".desktop"]) }
    function unpin(id) { ids = ids.filter(i => i !== norm(id)); Quickshell.execDetached(["auxo-pins", "remove", norm(id) + ".desktop"]) }
}
