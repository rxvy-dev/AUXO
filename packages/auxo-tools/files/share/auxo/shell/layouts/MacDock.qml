import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The Mac layout's dock, like macOS's: a frosted-glass shelf floating above the bottom edge,
// big app icons with no tiles behind them, a dot under open apps, a name label over the one
// under the mouse, magnification, and Launchpad first and the Trash last, after a divider.
PanelWindow {
    id: dock
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
    implicitHeight: 128                       // room for magnified icons and their labels
    exclusiveZone: 76
    color: "transparent"
    WlrLayershell.namespace: "auxo-dock"
    mask: Region { item: shelf }

    readonly property int icon: 50

    Rectangle {
        id: shelf
        anchors { bottom: parent.bottom; bottomMargin: 6; horizontalCenter: parent.horizontalCenter }
        width: row.width + 16
        height: dock.icon + 18
        radius: 20
        color: Theme.alpha(Theme.bg, Theme.macGlass ? Theme.glassAlpha * 0.66 : 0.38)   // Hyprland blurs it: the wallpaper shows through
        border.width: 1
        border.color: Theme.alpha(Theme.fg, 0.08 + 0.2 * Theme.glassShine)   // the glass's edge catches the light
        // Liquid Glass: light along the top edge, stronger with more shine
        Rectangle {
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
            height: parent.height / 2; radius: parent.radius
            gradient: Gradient {
                GradientStop { position: 0; color: Theme.alpha("#ffffff", 0.18 * Theme.glassShine) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
        Behavior on width { NumberAnimation { duration: Theme.fast; easing.type: Theme.easing } }

        Row {
            id: row
            anchors { bottom: parent.bottom; bottomMargin: 9; horizontalCenter: parent.horizontalCenter }
            spacing: 6

            // Launchpad
            DockIcon { label: "Launchpad"; glyph: "grid-3x3"; tint: Theme.accent
                       onActivated: Shell.toggleLaunchpad() }
            AppStrip { id: strip; cell: dock.icon; iconSize: dock.icon; magnify: true; mac: true
                       barWindow: dock; anchors.bottom: parent.bottom }
            Rectangle { width: 1; height: dock.icon - 8; anchors.verticalCenter: parent.verticalCenter
                        anchors.verticalCenterOffset: 0; color: Theme.alpha(Theme.fg, 0.22) }
            DockIcon { label: "Trash"; glyph: "trash"; tint: Theme.muted
                       onActivated: Quickshell.execDetached(["auxo-files", "trash://"]) }
        }
        MouseArea {
            anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.NoButton
            onPositionChanged: e => strip.mouseX = mapToItem(strip, e.x, e.y).x
            onExited: strip.mouseX = -1000
        }
    }

    // Launchpad and Trash: drawn like app icons (a rounded glass square with a glyph)
    component DockIcon: Item {
        id: di
        property string label
        property string glyph
        property color tint
        signal activated()
        width: dock.icon; height: dock.icon
        anchors.bottom: parent ? parent.bottom : undefined
        Rectangle {
            anchors.fill: parent; anchors.margins: 3; radius: 12
            gradient: Gradient {
                GradientStop { position: 0; color: Theme.alpha(di.tint, 0.95) }
                GradientStop { position: 1; color: Qt.darker(di.tint, 1.8) }
            }
            border.width: 1; border.color: Theme.alpha("#ffffff", 0.18)
            scale: dm.pressed ? 0.9 : 1
            Behavior on scale { NumberAnimation { duration: Theme.fast } }
            Icon { anchors.centerIn: parent; name: di.glyph; size: 24; color: "#ffffff" }
        }
        Tip { visible: dm.containsMouse; text: di.label }
        MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true; onClicked: di.activated() }
    }
    component Tip: Rectangle {
        property alias text: tt.text
        anchors { bottom: parent.top; bottomMargin: 10; horizontalCenter: parent.horizontalCenter }
        width: tt.implicitWidth + 18; height: 24; radius: 7
        color: Theme.alpha(Theme.bg2, 0.92); border.width: 1; border.color: Theme.alpha(Theme.fg, 0.12)
        Text { id: tt; anchors.centerIn: parent; color: Theme.fg; font { family: "Inter"; pixelSize: 12; weight: Font.Medium } }
    }
}
