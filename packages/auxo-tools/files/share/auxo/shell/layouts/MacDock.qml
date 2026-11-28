import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The Mac layout's dock: pinned and open apps; icons grow under the mouse.
PanelWindow {
    id: dock
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
implicitHeight: 96
    exclusiveZone: 70
    color: "transparent"
    WlrLayershell.namespace: "auxo-dock"
    mask: Region { item: box }
    Rectangle {
        id: box
        anchors { bottom: parent.bottom; bottomMargin: 8; horizontalCenter: parent.horizontalCenter }
width: strip.width + 24; height: 64
        radius: Theme.radiusBig
        color: Theme.alpha(Theme.bg, 0.88)
        border.width: 1; border.color: Theme.line
        Behavior on width { NumberAnimation { duration: 90 } }
        Row {
            id: dockRow
            anchors { bottom: parent.bottom; bottomMargin: 6; horizontalCenter: parent.horizontalCenter }
spacing: 4
            IconButton { icon: "grid-3x3"; width: 52; height: 52; iconSize: 26; anchors.bottom: parent.bottom
                         onClicked: Shell.toggleLauncher() }
            AppStrip { id: strip; cell: 52; iconSize: 40; magnify: true; barWindow: dock; anchors.bottom: parent.bottom }
        }
        MouseArea {
            anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
            onPositionChanged: e => strip.mouseX = mapToItem(strip, e.x, e.y).x
            onExited: strip.mouseX = -1000
        }
    }
}
