import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.island
import qs.services

// The Mac layout's menu bar: the Auxo menu and the focused app on the left; tray, status and
// the clock on the right (they open the control center).
PanelWindow {
    id: bar
    required property var modelData
    screen: modelData
    anchors { top: true; left: true; right: true }
implicitHeight: 32
    color: Theme.alpha(Theme.bg, 0.9)
    WlrLayershell.namespace: "auxo-menubar"
    Row {
        anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
spacing: 14
        AuxoLogo { width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter
               MouseArea { anchors.fill: parent; anchors.margins: -6; onClicked: Shell.toggleLauncher() } }
        PText { text: ToplevelManager.activeToplevel ? (Apps.byId(ToplevelManager.activeToplevel.appId) || { name: ToplevelManager.activeToplevel.appId }).name : "Auxo"
                font.bold: true; font.pixelSize: Theme.textS + 1 }
    }
    Row {
        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
spacing: 14
        Repeater {
            model: SystemTray.items
            Image { required property var modelData; width: 16; height: 16; source: modelData.icon
                    MouseArea { anchors.fill: parent; onClicked: modelData.activate() } }
        }
        Item {
            width: right.implicitWidth; height: 24
            Row { id: right; spacing: 14; anchors.verticalCenter: parent.verticalCenter
                  StatusIcons { size: 15 }
                  Clock { size: Theme.textS + 1 } }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleControl() }
        }
    }
}
