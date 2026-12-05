pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// The live wallpaper scene you picked (auxo-wallpaper scene NAME, or Settings → Look):
// aurora, rain, snow or daynight; "" when your wallpaper is a normal picture.
Singleton {
    id: root
    property string scene: ""
    readonly property var scenes: ["aurora", "rain", "snow", "daynight"]
    FileView {
        path: Quickshell.env("HOME") + "/.config/auxo/wallpaper-live.conf"
        watchChanges: true
        printErrors: false
        onFileChanged: reload()
        onLoaded: {
            const t = text()
            const mode = (t.match(/^MODE=(\w+)/m) || [])[1] || "still"
            const sc = (t.match(/^SCENE=(\w+)/m) || [])[1] || ""
            root.scene = mode === "scene" && root.scenes.indexOf(sc) >= 0 ? sc : ""
        }
        onLoadFailed: root.scene = ""
    }
}
