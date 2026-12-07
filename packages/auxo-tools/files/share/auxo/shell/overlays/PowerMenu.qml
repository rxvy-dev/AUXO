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
                Item {
                    required property var modelData
                    required property int index
                    readonly property bool hot: o.current === index
                    width: 128; height: 128
                    scale: hot && !Theme.pixel ? 1.04 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
                    SoftShadow { anchors.fill: parent; radius: 28; strength: hot ? 1.2 : 0.7 }
                    Rectangle {   // rounded: frosted, the chosen one in your accent (pixel look: a solid block)
                        anchors.fill: parent
                        radius: Theme.pixel ? 0 : 28
                        color: hot ? (Theme.pixel ? Theme.fg : Theme.accent) : Theme.alpha(Theme.bg2, Theme.panelAlpha)
                        border.width: Theme.stroke; border.color: hot ? (Theme.pixel ? Theme.fg : Theme.accent) : Theme.panelLine
                        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                        Rectangle { visible: hot && Theme.pixel; width: parent.width; height: 6; color: Theme.accent }
                    }
                    Column {
                        anchors.centerIn: parent; spacing: 14
                        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: modelData.icon; size: 36
                               color: hot ? (Theme.pixel ? Theme.bg : Theme.accentFg) : Theme.fg }
                        PText { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.t; font.pixelSize: Theme.text
                                font.weight: Font.Medium
                                color: hot ? (Theme.pixel ? Theme.bg : Theme.accentFg) : Theme.muted }
                    }
                    MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onEntered: o.current = index; onClicked: o.run(index) }
                }
            }
        }
    }
}
