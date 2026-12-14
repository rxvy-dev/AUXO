import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.island
import qs.services

// The Windows layout: Windows 11's taskbar. In the middle: Start (WinStart), Search, Task View and your apps,
// with a pill under the open ones. On the right: hidden icons, quick settings (network, sound, battery:
// WinQuick), the clock and the bell (the notification center and calendar: WinNotify).
PanelWindow {
    id: bar
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
    implicitHeight: 48
    color: "transparent"
    WlrLayershell.namespace: "auxo-taskbar"
    function sh(cmd) { Quickshell.execDetached(["sh", "-c", cmd]) }
    // Windows 11's right-click Start menu, with what Auxo has for each
    readonly property var winxItems: [
        { t: "Installed apps", icon: "grid-3x3", run: () => bar.sh("auxo-store") },
        { t: "System", icon: "info-box", run: () => bar.sh("hyprctl dispatch exec '[float; center; size 760 680] auxo-about --windows' >/dev/null 2>&1 || auxo-about --windows") },
        { t: "Network Connections", icon: "wifi", run: () => Shell.toggleControl("wifi", bar.screen) },
        { t: "Sound", icon: "volume", run: () => Shell.soundApp() },
        { sep: true },
        { t: "Terminal", icon: "terminal", run: () => bar.sh("kitty || foot") },
        { t: "Task Manager", icon: "chart", run: () => bar.sh("auxo-monitor") },
        { t: "Settings", icon: "settings-cog", run: () => bar.sh("auxo-settings") },
        { t: "File Explorer", icon: "folder", run: () => bar.sh("auxo-files") },
        { t: "Search", icon: "search", run: () => Shell.toggleLauncher("", bar.screen) },
        { sep: true },
        { t: "Shut down or sign out", icon: "power", run: () => Shell.togglePower(bar.screen) } ]
    Menu { id: winx; above: true }

    // the taskbar itself: Mica, a hairline along the top
    Rectangle {
        anchors.fill: parent
        color: WinUI.taskbar
        Rectangle { anchors { top: parent.top; left: parent.left; right: parent.right }
                    height: 1; color: WinUI.stroke }
    }

    // a square taskbar button: the subtle fill on hover, a little darker while pressed
    component TaskButton: Rectangle {
        id: tb
        property bool lit: false
        property alias hovered: tbm.containsMouse
        signal clicked()
        signal rightClicked()
        width: 40; height: 40; radius: WinUI.radius
        anchors.verticalCenter: parent ? parent.verticalCenter : undefined
        color: tbm.pressed ? WinUI.subtleDown : (tbm.containsMouse || lit) ? WinUI.subtleHover : "transparent"
        border.width: lit ? 1 : 0; border.color: WinUI.stroke
        MouseArea { id: tbm; anchors.fill: parent; hoverEnabled: true; acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: e => e.button === Qt.RightButton ? tb.rightClicked() : tb.clicked() }
    }

    Row {
        anchors.centerIn: parent
        spacing: 2
        // Start: the Auxo logo where Windows has its own (right-click: the quick-link menu, Windows + X)
        TaskButton {
            id: startBtn; lit: Shell.start
            onClicked: Shell.toggleStart(bar.screen)
            onRightClicked: { Shell.closeAll(); winx.items = bar.winxItems; winx.openAt(startBtn) }
            AuxoLogo { anchors.centerIn: parent; width: 24; height: 24; scale: startBtn.hovered ? 1.06 : 1
                       Behavior on scale { NumberAnimation { duration: 120 } } }
        }
        // Search: Windows 11's pill
        Item { width: 4; height: 1 }
        Rectangle {
            width: 228; height: 36; radius: 18; anchors.verticalCenter: parent.verticalCenter
            color: sm.pressed ? WinUI.controlDown : sm.containsMouse ? WinUI.controlHover : WinUI.control
            border.width: 1; border.color: WinUI.stroke
            Row { anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
                  spacing: 10
                  Icon { name: "search"; size: 16; color: WinUI.text; anchors.verticalCenter: parent.verticalCenter }
                  Text { text: "Search"; color: WinUI.text2; font { family: WinUI.font; pixelSize: WinUI.body }
                         anchors.verticalCenter: parent.verticalCenter } }
            MouseArea { id: sm; anchors.fill: parent; hoverEnabled: true; onClicked: Shell.toggleLauncher("", bar.screen) }
        }
        Item { width: 4; height: 1 }
        // Task View: your windows and workspaces
        TaskButton {
            onClicked: { Shell.closeAll(); bar.sh("auxo-overview || hyprctl dispatch overview:toggle") }
            Icon { anchors.centerIn: parent; name: "task-view"; size: 20; color: WinUI.text }
        }
        AppStrip { anchors.verticalCenter: parent.verticalCenter; barWindow: bar; win: true
                   cell: 40; iconSize: 24; spacing: 2 }
    }

    Row {
        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
        spacing: 2
        // hidden icons: the tray, behind the chevron
        TaskButton {
            id: trayBtn
            visible: SystemTray.items.values.length > 0
            width: 28; lit: trayPop.visible
            onClicked: trayPop.visible = !trayPop.visible
            Icon { anchors.centerIn: parent; name: "chevron-up"; size: 14; color: WinUI.text }
        }
        // quick settings: network, sound and the battery in one button
        TaskButton {
            id: qs
            width: qsRow.implicitWidth + 22; lit: Shell.control
            onClicked: Shell.toggleControl("main", bar.screen)
            Row {
                id: qsRow; anchors.centerIn: parent; spacing: 10
                Icon { name: Net.kind === "ethernet" ? "computer" : "wifi"; size: 16; color: WinUI.text
                       opacity: Net.kind === "none" ? 0.55 : 1 }
                Icon { name: Audio.icon; size: 16; color: WinUI.text }
                Icon { visible: Sys.hasBattery; name: Sys.batteryIcon; size: 16; color: WinUI.text }
            }
        }
        // the clock, the date and the bell: the notification center and calendar
        TaskButton {
            id: clockBtn
            width: clockRow.implicitWidth + 20; lit: Shell.notifs
            onClicked: Shell.toggleNotifs(bar.screen)
            SystemClock { id: clk; precision: SystemClock.Minutes }
            Row {
                id: clockRow; anchors.centerIn: parent; spacing: 10
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    Text { anchors.right: parent.right; color: WinUI.text; font { family: WinUI.font; pixelSize: WinUI.caption }
                           text: Config.twelveHour ? Qt.formatTime(clk.date, "h:mm AP")
                                                   : Qt.formatTime(clk.date, Qt.locale().timeFormat(Locale.ShortFormat)) }
                    Text { anchors.right: parent.right; color: WinUI.text; font { family: WinUI.font; pixelSize: WinUI.caption }
                           text: Qt.formatDate(clk.date, Qt.locale().dateFormat(Locale.ShortFormat)) }
                }
                Item {
                    width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter
                    Icon { anchors.centerIn: parent; name: Notifs.dnd ? "bell-off" : "bell"; size: 16; color: WinUI.text }
                    Rectangle { visible: Notifs.count > 0 && !Notifs.dnd; width: 7; height: 7; radius: 3.5
                                anchors { right: parent.right; top: parent.top } color: WinUI.accent }
                }
            }
        }
        // Show desktop: the thin strip at the very edge
        Item {
            width: 8; height: 48
            Rectangle { anchors.centerIn: parent; width: 1; height: 16; color: WinUI.divider; visible: sdm.containsMouse }
            MouseArea { id: sdm; anchors.fill: parent; hoverEnabled: true
                        onClicked: { Shell.closeAll(); bar.sh("hyprctl dispatch workspace empty") } }
        }
    }

    // the hidden icons pop-up (Windows 11: a little card above the chevron)
    PopupWindow {
        id: trayPop
        anchor.item: trayBtn
        anchor.edges: Edges.Top
        anchor.gravity: Edges.Top
        anchor.adjustment: PopupAdjustment.All
        anchor.margins.top: -10
        implicitWidth: trayCard.width; implicitHeight: trayCard.height
        visible: false
        color: "transparent"
        Rectangle {
            id: trayCard
            width: Math.max(1, Math.min(4, SystemTray.items.values.length)) * 40 + 12
            height: Math.ceil(SystemTray.items.values.length / 4) * 40 + 12
            radius: WinUI.radiusFlyout; color: WinUI.flyout; border.width: 1; border.color: WinUI.strokeStrong
            Grid {
                anchors.centerIn: parent; columns: 4
                Repeater {
                    model: SystemTray.items
                    Item { required property var modelData; width: 40; height: 40
                           TrayIcon { item: parent.modelData; barWindow: bar; below: false
                                      anchors.centerIn: parent; width: 18; height: 18 } }
                }
            }
        }
    }
}
