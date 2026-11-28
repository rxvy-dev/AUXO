import QtQuick
import Quickshell
import qs
import qs.components

// Lock · Sleep · Log out · Restart · Shut down. Arrow keys + Enter, or click.
Sheet {
    id: o
    ns: "auxo-power"
    open: Shell.power
    onClose: Shell.power = false
    property int current: 0
    readonly property var items: [
        { icon: "lock", t: "Lock", cmd: ["loginctl", "lock-session"] },
        { icon: "moon", t: "Sleep", cmd: ["loginctl", "suspend"] },
        { icon: "logout", t: "Log out", cmd: ["sh", "-c", "hyprctl dispatch exit || swaymsg exit"] },
        { icon: "reload", t: "Restart", cmd: ["loginctl", "reboot"] },
        { icon: "power", t: "Shut down", cmd: ["loginctl", "poweroff"] }]
    function run(i) { Shell.power = false; Quickshell.execDetached(items[i].cmd) }
    onOpenChanged: if (open) { current = 0; row.forceActiveFocus() }

    Column {
        anchors.centerIn: parent
        spacing: 28
        PText { anchors.horizontalCenter: parent.horizontalCenter; text: "SEE YOU SOON"; font.pixelSize: Theme.textXL
                color: Theme.accent; font.letterSpacing: 4 }
        Row {
            id: row
            spacing: 18
            focus: true
            Keys.onLeftPressed: o.current = (o.current + 4) % 5
            Keys.onRightPressed: o.current = (o.current + 1) % 5
            Keys.onReturnPressed: o.run(o.current)
            Keys.onEscapePressed: Shell.power = false
            Repeater {
                model: o.items
                Rectangle {
                    required property var modelData
                    required property int index
                    readonly property bool hot: o.current === index
                    width: 132; height: 150; radius: Theme.radiusBig
                    color: hot ? Theme.accent : Theme.bg2
                    border.width: 1; border.color: hot ? Theme.accent : Theme.line
                    scale: hot ? 1.06 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutBack } }
                    Behavior on color { ColorAnimation { duration: Theme.fast } }
                    Column {
                        anchors.centerIn: parent; spacing: 14
                        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icon; size: 44
                               color: hot ? Theme.accentFg : Theme.fg }
                        PText { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.t; font.pixelSize: Theme.textL
                                color: hot ? Theme.accentFg : Theme.fg }
                    }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onEntered: o.current = index; onClicked: o.run(index) }
                }
            }
        }
    }
}
