import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components
import qs.services

// The Windows layout's notification center (the clock on the taskbar; Windows + N), like Windows 11's:
// your notifications on top, and today's date with the month's calendar underneath.
PanelWindow {
    id: win
    screen: Shell.at || Config.mainScreens()[0] || null
    visible: Shell.notifs || col.opacity > 0
    anchors { right: true; bottom: true; top: true }
    margins { right: 12 - room; bottom: 12 - room }
    readonly property int room: 24
    implicitWidth: 360 + room * 2
    exclusionMode: ExclusionMode.Normal
    color: "transparent"
    WlrLayershell.namespace: "auxo-notifs"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.notifs ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    HyprlandFocusGrab {
        id: grab
        property bool rearm: false
        windows: [win]
        active: Shell.notifs && !rearm
        onCleared: if (!Shell.grabCleared()) { rearm = true; Qt.callLater(() => grab.rearm = false) }
    }
    mask: Region { item: col }

    SystemClock { id: clk; precision: SystemClock.Minutes }
    property date month: new Date(clk.date.getFullYear(), clk.date.getMonth(), 1)
    Connections { target: Shell; function onNotifsChanged() { if (Shell.notifs) win.month = new Date(clk.date.getFullYear(), clk.date.getMonth(), 1) } }
    function shift(n) { win.month = new Date(win.month.getFullYear(), win.month.getMonth() + n, 1) }
    // the six weeks on show, starting on your locale's first day of the week
    readonly property var days: {
        const first = Qt.locale().firstDayOfWeek % 7          // 0 = Sunday
        const lead = (win.month.getDay() - first + 7) % 7
        const out = []
        for (let i = 0; i < 42; i++) out.push(new Date(win.month.getFullYear(), win.month.getMonth(), 1 - lead + i))
        return out
    }
    function sameDay(a, b) { return a.getFullYear() === b.getFullYear() && a.getMonth() === b.getMonth() && a.getDate() === b.getDate() }

    Column {
        id: col
        x: win.room
        width: 360
        spacing: 12
        anchors.bottom: parent.bottom
        anchors.bottomMargin: win.room + (Shell.notifs ? 0 : 18)
        opacity: Shell.notifs ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
        Behavior on anchors.bottomMargin { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        focus: Shell.notifs
        Keys.onEscapePressed: Shell.notifs = false

        // ── notifications ──
        Rectangle {
            width: parent.width
            height: nHead.height + (Notifs.count ? Math.min(nlist.contentHeight, 420) + 12 : 92) + 8
            radius: WinUI.radiusFlyout; color: WinUI.flyout; border.width: 1; border.color: WinUI.strokeStrong
            Item {
                id: nHead
                width: parent.width; height: 52
                Text { anchors { left: parent.left; leftMargin: 18; verticalCenter: parent.verticalCenter }
                       text: "Notifications"; color: WinUI.text; font { family: WinUI.font; pixelSize: WinUI.body; weight: Font.DemiBold } }
                Rectangle {
                    visible: Notifs.count > 0
                    anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    width: clr.implicitWidth + 20; height: 30; radius: WinUI.radius
                    color: clm.pressed ? WinUI.controlDown : clm.containsMouse ? WinUI.controlHover : WinUI.control
                    border.width: 1; border.color: WinUI.stroke
                    Text { id: clr; anchors.centerIn: parent; text: "Clear all"; color: WinUI.text
                           font { family: WinUI.font; pixelSize: WinUI.caption } }
                    MouseArea { id: clm; anchors.fill: parent; hoverEnabled: true; onClicked: Notifs.clear() }
                }
                Rectangle {     // Do not disturb, as Windows 11 has it at the top
                    visible: Notifs.count === 0
                    anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                    width: 36; height: 30; radius: WinUI.radius
                    color: Notifs.dnd ? WinUI.accent : dnm.containsMouse ? WinUI.subtleHover : "transparent"
                    Icon { anchors.centerIn: parent; name: Notifs.dnd ? "bell-off" : "bell"; size: 16
                           color: Notifs.dnd ? WinUI.onAccent : WinUI.text }
                    MouseArea { id: dnm; anchors.fill: parent; hoverEnabled: true; onClicked: Notifs.dnd = !Notifs.dnd }
                }
            }
            Text {
                visible: Notifs.count === 0
                anchors { top: nHead.bottom; horizontalCenter: parent.horizontalCenter; topMargin: 22 }
                text: "No new notifications"; color: WinUI.text2; font { family: WinUI.font; pixelSize: WinUI.caption }
            }
            ListView {
                id: nlist
                visible: Notifs.count > 0
                anchors { top: nHead.bottom; left: parent.left; right: parent.right; margins: 12; topMargin: 0 }
                height: Math.min(contentHeight, 420)
                clip: true; spacing: 6
                model: Notifs.list.slice().reverse()
                delegate: NotifCard { required property var modelData; width: nlist.width; n: modelData; compact: true }
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            }
        }

        // ── the calendar ──
        Rectangle {
            width: parent.width
            height: calCol.implicitHeight
            radius: WinUI.radiusFlyout; color: WinUI.flyout; border.width: 1; border.color: WinUI.strokeStrong
            clip: true
            Column {
                id: calCol
                width: parent.width
                Item {
                    width: parent.width; height: 52
                    Text { anchors { left: parent.left; leftMargin: 18; verticalCenter: parent.verticalCenter }
                           text: Qt.formatDate(clk.date, "dddd, MMMM d"); color: WinUI.text
                           font { family: WinUI.font; pixelSize: WinUI.body; weight: Font.DemiBold } }
                }
                Rectangle { width: parent.width; height: 1; color: WinUI.divider }
                Item {
                    width: parent.width; height: 52
                    Text { anchors { left: parent.left; leftMargin: 18; verticalCenter: parent.verticalCenter }
                           text: Qt.formatDate(win.month, "MMMM yyyy"); color: WinUI.text
                           font { family: WinUI.font; pixelSize: WinUI.body; weight: Font.DemiBold } }
                    Row {
                        anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                        spacing: 2
                        Repeater {
                            model: [{ i: "chevron-up", d: -1 }, { i: "chevron-down", d: 1 }]
                            Rectangle {
                                required property var modelData
                                width: 32; height: 32; radius: WinUI.radius
                                color: am.containsMouse ? WinUI.subtleHover : "transparent"
                                Icon { anchors.centerIn: parent; name: parent.modelData.i; size: 14; color: WinUI.text }
                                MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; onClicked: win.shift(parent.modelData.d) }
                            }
                        }
                    }
                }
                Grid {
                    anchors.horizontalCenter: parent.horizontalCenter
                    columns: 7; columnSpacing: 2; rowSpacing: 2
                    Repeater {      // the weekday letters
                        model: 7
                        Text {
                            required property int index
                            width: 44; height: 32; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                            text: Qt.locale().dayName((Qt.locale().firstDayOfWeek + index) % 7, Locale.ShortFormat).slice(0, 2)
                            color: WinUI.text; font { family: WinUI.font; pixelSize: WinUI.caption }
                        }
                    }
                    Repeater {
                        model: win.days
                        Item {
                            required property var modelData
                            readonly property bool today: win.sameDay(modelData, clk.date)
                            readonly property bool inMonth: modelData.getMonth() === win.month.getMonth()
                            width: 44; height: 44
                            Rectangle {
                                anchors.centerIn: parent; width: 40; height: 40; radius: 20
                                color: parent.today ? WinUI.accent : dm.containsMouse ? WinUI.subtleHover : "transparent"
                            }
                            Text { anchors.centerIn: parent; text: parent.modelData.getDate()
                                   color: parent.today ? WinUI.onAccent : parent.inMonth ? WinUI.text : WinUI.text3
                                   font { family: WinUI.font; pixelSize: WinUI.body; weight: parent.today ? Font.DemiBold : Font.Normal } }
                            MouseArea { id: dm; anchors.fill: parent; hoverEnabled: true }
                        }
                    }
                }
                Item { width: 1; height: 12 }
            }
        }
    }
}
