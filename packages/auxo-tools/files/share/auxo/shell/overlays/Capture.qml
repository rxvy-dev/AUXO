import QtQuick
import Quickshell
import qs
import qs.components

// Screenshots: an area, a window or the whole screen; saved to ~/Pictures/Screenshots and copied.
Sheet {
    id: o
    ns: "auxo-capture"
    open: Shell.screenshot
    onClose: Shell.screenshot = false
    property int delay: 0
    function shoot(mode) {
        Shell.screenshot = false
        Quickshell.execDetached(["auxo-screenshot", mode, "--delay", String(o.delay + 0.35)])
    }
    Panel {
        anchors.centerIn: parent
        title: "Screenshot"
        width: 560; height: 290
        MouseArea { anchors.fill: parent }
        Column {
            anchors.centerIn: parent
            spacing: 18
            PText { anchors.horizontalCenter: parent.horizontalCenter; text: "Take a screenshot"; font.pixelSize: Theme.textXL; font.bold: true }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 12
                IconButton { icon: "crop"; label: "Area"; width: 110; height: 90; onClicked: o.shoot("area") }
                IconButton { icon: "window-frame"; label: "Window"; width: 110; height: 90; onClicked: o.shoot("window") }
                IconButton { icon: "monitor"; label: "Screen"; width: 110; height: 90; onClicked: o.shoot("screen") }
            }
            Row {
                anchors.horizontalCenter: parent.horizontalCenter
                spacing: 8
                PText { text: "Delay"; color: Theme.muted; height: 30 }
                Repeater {
                    model: [0, 3, 5, 10]
                    Rectangle {
                        required property int modelData
                        width: 46; height: 30; radius: Theme.radius
                        color: o.delay === modelData ? Theme.accent : Theme.bg2
                        PText { anchors.centerIn: parent; text: modelData ? modelData + "s" : "Now"; font.pixelSize: Theme.textS
                                color: o.delay === modelData ? Theme.accentFg : Theme.fg }
                        MouseArea { anchors.fill: parent; onClicked: o.delay = modelData }
                    }
                }
            }
        }
    }
}
