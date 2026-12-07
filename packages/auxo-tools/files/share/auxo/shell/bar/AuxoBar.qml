import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components

// The Auxo bar (5.8): floating and rounded, at the top (or bottom) of the screen, built from the
// pieces you pick in Settings → Bar & dock (left · centre · right). ~/.config/auxo/shell.json "bar".
PanelWindow {
    id: win
    required property var modelData
    screen: modelData
    readonly property bool atTop: Config.barPosition === "top"
    readonly property int gap: Config.barFloating ? 8 : 0
    anchors { top: win.atTop; bottom: !win.atTop; left: true; right: true }
    implicitHeight: Config.barHeight + gap + (Config.barFloating ? 6 : 0)
    exclusiveZone: Config.barHeight + gap
    color: "transparent"
    WlrLayershell.namespace: "auxo-bar"
    WlrLayershell.layer: WlrLayer.Top

    Item {
        id: frame
        anchors { left: parent.left; right: parent.right; leftMargin: win.gap * 1.5; rightMargin: win.gap * 1.5 }
        y: win.atTop ? win.gap : parent.height - height - win.gap
        height: Config.barHeight

        SoftShadow { anchors.fill: parent; visible: Config.barFloating; radius: face.radius; strength: 0.8; spread: 10; drop: 4 }
        Rectangle {
            id: face
            anchors.fill: parent
            radius: Theme.pixel || !Config.barFloating ? 0 : height / 2
            color: Theme.alpha(Theme.bg, Theme.panelAlpha)
            border.width: Config.barFloating ? Theme.stroke : 0
            border.color: Theme.panelLine
            Rectangle {   // the line under an attached bar
                visible: !Config.barFloating
                anchors { left: parent.left; right: parent.right; bottom: win.atTop ? parent.bottom : undefined; top: win.atTop ? undefined : parent.top }
                height: 1; color: Theme.panelLine
            }
        }

        Row {
            id: left
            anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
            spacing: 4
            Repeater { model: Config.barLeft; BarModule { required property var modelData; kind: modelData; barWindow: win } }
        }
        Row {
            anchors.centerIn: parent
            spacing: 4
            Repeater { model: Config.barCenter; BarModule { required property var modelData; kind: modelData; barWindow: win } }
        }
        Row {
            anchors { right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter }
            spacing: 4
            Repeater { model: Config.barRight; BarModule { required property var modelData; kind: modelData; barWindow: win } }
        }
    }
}
