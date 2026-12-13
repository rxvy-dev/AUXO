import QtQuick
import Quickshell
import qs
import qs.components
import qs.services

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
        spacing: 34
        // you, and how long it's been on
        Column {
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: 10
            Avatar { size: 84; anchors.horizontalCenter: parent.horizontalCenter }
            PText { anchors.horizontalCenter: parent.horizontalCenter; text: "See you soon, " + User.first
                    font.pixelSize: Theme.textXL; font.weight: Font.DemiBold }
            PText { anchors.horizontalCenter: parent.horizontalCenter; text: "Up " + User.uptime; color: Theme.muted
                    font.pixelSize: Theme.textS }
        }
        Row {
            id: row
            anchors.horizontalCenter: parent.horizontalCenter
            spacing: Theme.pixel ? 18 : 26
            focus: true
            Keys.onLeftPressed: o.current = (o.current + 4) % 5
            Keys.onRightPressed: o.current = (o.current + 1) % 5
            Keys.onReturnPressed: o.run(o.current)
            Keys.onEnterPressed: o.run(o.current)
            Keys.onEscapePressed: Shell.power = false
            // a letter for each: L S E R P
            Keys.onPressed: e => { const k = "lserp".indexOf(e.text.toLowerCase()); if (k >= 0) o.run(k) }
            Repeater {
                model: o.items
                Column {
                    required property var modelData
                    required property int index
                    readonly property bool hot: o.current === index
                    spacing: 12
                    Item {
                        width: Theme.pixel ? 120 : 100; height: width
                        anchors.horizontalCenter: parent.horizontalCenter
                        scale: hot && !Theme.pixel ? 1.06 : 1
                        Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
                        SoftShadow { anchors.fill: parent; radius: Theme.pixel ? 0 : width / 2; strength: hot ? 1.3 : 0.6 }
                        Rectangle {   // rounded: a frosted circle, the chosen one in your accent (pixel look: a solid block)
                            anchors.fill: parent
                            radius: Theme.pixel ? 0 : width / 2
                            readonly property bool glass: Config.layout === "mac" && !Theme.pixel && !hot   // Liquid Glass
                            color: hot ? (Theme.pixel ? Theme.fg : Theme.accent) : glass ? "transparent" : Theme.alpha(Theme.bg2, Theme.panelAlpha)
                            border.width: glass ? 0 : Theme.stroke; border.color: hot ? (Theme.pixel ? Theme.fg : Theme.accent) : Theme.panelLine
                            Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                            Glass { anchors.fill: parent; radius: parent.radius; visible: parent.glass }
                            Rectangle { visible: hot && Theme.pixel; width: parent.width; height: 6; color: Theme.accent }
                        }
                        Icon { anchors.centerIn: parent; name: modelData.icon; size: 34
                               color: hot ? (Theme.pixel ? Theme.bg : Theme.accentFg) : Theme.fg }
                        MouseArea { anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onEntered: o.current = index; onClicked: o.run(index) }
                    }
                    PText { anchors.horizontalCenter: parent.horizontalCenter; text: modelData.t; font.pixelSize: Theme.text
                            font.weight: hot ? Font.DemiBold : Font.Normal; color: hot ? Theme.fg : Theme.muted }
                }
            }
        }
        PText {
            anchors.horizontalCenter: parent.horizontalCenter
            text: "← →  choose     Enter  go     L S E R P  straight away     Esc  cancel"
            color: Theme.alpha(Theme.fg, 0.4); font.pixelSize: Theme.textS - 1
        }
    }
}
