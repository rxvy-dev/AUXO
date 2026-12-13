import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.island
import qs.services

// The Windows layout: a taskbar along the bottom with Start (WinStart), search and the apps in the middle;
// status and the clock on the right open quick settings.
PanelWindow {
    id: bar
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
implicitHeight: 50
    color: "transparent"
    WlrLayershell.namespace: "auxo-taskbar"
    function sh(cmd) { Quickshell.execDetached(["sh", "-c", cmd]) }
    // Windows 11's right-click Start menu, with what Auxo has for each
    readonly property var winxItems: [
        { t: "Installed apps", icon: "grid-3x3", run: () => bar.sh("auxo-store") },
        { t: "System", icon: "info-box", run: () => bar.sh("hyprctl dispatch exec '[float; center; size 760 680] auxo-about --windows' >/dev/null 2>&1 || auxo-about --windows") },
        { t: "Network Connections", icon: "wifi", run: () => Shell.toggleControl("wifi") },
        { t: "Sound", icon: "volume", run: () => Shell.soundApp() },
        { sep: true },
        { t: "Terminal", icon: "terminal", run: () => bar.sh("kitty || foot") },
        { t: "Task Manager", icon: "chart", run: () => bar.sh("auxo-monitor") },
        { t: "Settings", icon: "settings-cog", run: () => bar.sh("auxo-settings") },
        { t: "File Explorer", icon: "folder", run: () => bar.sh("auxo-files") },
        { t: "Search", icon: "search", run: () => Shell.toggleLauncher() },
        { sep: true },
        { t: "Shut down or sign out", icon: "power", run: () => Shell.togglePower() } ]
    Menu { id: winx; above: true }
    Rectangle {
        anchors.fill: parent
        color: Theme.alpha(Theme.bg, 0.95)
        Rectangle { anchors { top: parent.top; left: parent.left; right: parent.right }
height: 1; color: Theme.line }
    }
    Row {
        anchors.centerIn: parent
        spacing: 6
        IconButton { id: startBtn; logo: true; iconSize: 24; width: 44; height: 44; active: Shell.start
                     anchors.verticalCenter: parent.verticalCenter; onClicked: Shell.toggleStart()
                     // right-click Start: the quick-link menu (Windows + X), with System = About this PC
                     MouseArea { anchors.fill: parent; acceptedButtons: Qt.RightButton
                                 onClicked: { Shell.closeAll(); winx.items = bar.winxItems; winx.openAt(startBtn) } } }
        Rectangle {
            width: 220; height: 36; radius: Theme.radius; anchors.verticalCenter: parent.verticalCenter
            color: sm.containsMouse ? Theme.bg3 : Theme.bg2; border.width: 1; border.color: Theme.line
            Row { anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
spacing: 10
                  Icon { name: "search"; size: 16; color: Theme.muted }
                  PText { text: "Search"; color: Theme.muted } }
            MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; onClicked: Shell.toggleLauncher() }
        }
        AppStrip { anchors.verticalCenter: parent.verticalCenter; barWindow: bar }
    }
    Row {
        anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
spacing: 8
        Repeater {
            model: SystemTray.items
            TrayIcon { required property var modelData; item: modelData; barWindow: bar; below: false
                       width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter }
        }
        Rectangle {
            width: status.implicitWidth + 20; height: 38; radius: Theme.radius; anchors.verticalCenter: parent.verticalCenter
            color: Shell.control ? Theme.alpha(Theme.accent, 0.2) : qm.containsMouse ? Theme.bg3 : "transparent"
            StatusIcons { id: status; anchors.centerIn: parent }
            MouseArea { id: qm; anchors.fill: parent; hoverEnabled: true; onClicked: Shell.toggleControl() }
        }
        Rectangle {
            width: clockCol.implicitWidth + 20; height: 42; radius: Theme.radius; anchors.verticalCenter: parent.verticalCenter
            color: cm.containsMouse ? Theme.bg3 : "transparent"
            SystemClock { id: clk; precision: SystemClock.Minutes }
            Column {
                id: clockCol; anchors.centerIn: parent
                PText { anchors.right: parent.right; text: Qt.formatDateTime(clk.date, Config.twelveHour ? "h:mm ap" : "HH:mm"); font.pixelSize: Theme.textS + 1 }
                PText { anchors.right: parent.right; text: Qt.formatDateTime(clk.date, "dd/MM/yyyy"); font.pixelSize: Theme.textS - 1; color: Theme.muted }
            }
            MouseArea { id: cm; anchors.fill: parent; hoverEnabled: true; onClicked: Shell.toggleControl() }
        }
    }
}
