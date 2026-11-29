import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs

// Birthdays and holidays (auxo-occasion): checks at login and when the date changes, and when
// auxo-occasion says hello on a confetti day (a birthday, New Year, Christmas), confetti rains
// over every screen for a few seconds. It never takes a click.
Scope {
    id: occ
    property string day: ""
    property bool burst: false

    function check() { Quickshell.execDetached(["auxo-occasion", "check"]) }
    Component.onCompleted: { day = Qt.formatDate(new Date(), "yyyy-MM-dd"); check() }
    Timer {                                     // midnight: a new day may be a new occasion
        interval: 60000; running: true; repeat: true
        onTriggered: { const d = Qt.formatDate(new Date(), "yyyy-MM-dd"); if (d !== occ.day) { occ.day = d; occ.check() } }
    }

    FileView {
        path: Quickshell.env("HOME") + "/.cache/auxo/occasion.json"
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: {
            try {
                const o = JSON.parse(text())
                // only a fresh hello (not one from earlier today, read again at login)
                if (o.confetti && Date.now() - Date.parse(o.stamp) < 120000) { occ.burst = true; stop.restart() }
            } catch (e) { }
        }
    }
    Timer { id: stop; interval: 9000; onTriggered: occ.burst = false }

    Variants {
        model: occ.burst ? Quickshell.screens : []
        PanelWindow {
            id: win
            required property var modelData
            screen: modelData
            anchors { top: true; bottom: true; left: true; right: true }
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "auxo-confetti"
            WlrLayershell.layer: WlrLayer.Overlay
            mask: Region {}
            readonly property real cell: Math.max(6, Math.round(Math.max(width / 320, height / 180)))
            Repeater {
                model: 140
                Rectangle {
                    readonly property real startX: Math.random() * win.width
                    readonly property real drift: (Math.random() - 0.5) * 240
                    readonly property int dur: 2600 + Math.random() * 3600
                    width: win.cell * (Math.random() < 0.5 ? 1 : 2); height: win.cell
                    color: ["#ffd148", "#4ade80", "#38bdf8", "#f472b6", "#a78bfa", "#ffffff", Theme.accent][index % 7]
                    x: startX; y: -40
                    NumberAnimation on y { from: -40 - Math.random() * win.height * 0.6; to: win.height + 40; duration: dur
                                           easing.type: Easing.InQuad; running: true }
                    NumberAnimation on x { from: startX; to: startX + drift; duration: dur; running: true }
                    RotationAnimation on rotation { from: 0; to: (Math.random() < 0.5 ? -1 : 1) * 720; duration: dur; running: true }
                }
            }
        }
    }
}
