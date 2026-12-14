import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The bar layout's dock (5.8): a floating rounded shelf at the bottom of your main monitor with your
// pinned apps and the open ones. Settings → Bar & dock: size, magnify, hide until you need it.
PanelWindow {
    id: dock
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
    readonly property int icon: Config.dockSize
    // hidden: a thin strip at the bottom edge brings it up
    property bool shown: !Config.dockAutohide || hot.hovered || strip.mouseX > -1000
    implicitHeight: icon * (Config.dockMagnify ? 1.6 : 1) + 40
    exclusiveZone: Config.dockAutohide ? 0 : icon + 22
    color: "transparent"
    WlrLayershell.namespace: "auxo-dock"
    mask: Region { item: dock.shown ? shelf : edge }

    Item { id: edge; anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: 4
           HoverHandler { id: hot } }

    SoftShadow { x: shelf.x; y: shelf.y; width: shelf.width; height: shelf.height; radius: shelf.radius
                 opacity: shelf.opacity; strength: 0.9; spread: 12; drop: 5 }
    Rectangle {
        id: shelf
        anchors { horizontalCenter: parent.horizontalCenter }
        y: dock.shown ? parent.height - height - 8 : parent.height + 4
        Behavior on y { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        opacity: dock.shown ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        width: row.width + 18
        height: dock.icon + 16
        radius: Theme.pixel ? 0 : 22
        color: Theme.alpha(Theme.bg, Theme.pixel ? 0.96 : 0.62)
        border.width: Theme.stroke
        border.color: Theme.panelLine
        Behavior on width { NumberAnimation { duration: Theme.fast; easing.type: Theme.easing } }
        HoverHandler { id: shelfHover }

        Row {
            id: row
            anchors { bottom: parent.bottom; bottomMargin: 8; horizontalCenter: parent.horizontalCenter }
            spacing: 6
            Item {
                width: dock.icon; height: dock.icon; anchors.bottom: parent.bottom
                Rectangle {
                    anchors.fill: parent; anchors.margins: 3; radius: Theme.pixel ? 0 : width * 0.26
                    gradient: Gradient {
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Qt.darker(Theme.accent, 1.7) }
                    }
                    scale: lm.pressed ? 0.9 : lm.containsMouse ? 1.06 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
                    AuxoLogo { anchors.centerIn: parent; width: parent.width * 0.5; height: width; color: "#ffffff"; color2: "#ffffff" }
                }
                MouseArea { id: lm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: Shell.toggleLauncher("", dock.screen) }
            }
            Rectangle { width: 1; height: dock.icon - 14; anchors.verticalCenter: parent.verticalCenter
                        color: Theme.alpha(Theme.fg, 0.18) }
            AppStrip { id: strip; cell: dock.icon; iconSize: dock.icon - 6; magnify: Config.dockMagnify; mac: true
                       barWindow: dock; anchors.bottom: parent.bottom }
        }
        MouseArea {
            anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
            onPositionChanged: e => strip.mouseX = mapToItem(strip, e.x, e.y).x
            onExited: strip.mouseX = -1000
        }
    }
}
