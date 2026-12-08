import QtQuick
import qs

// A big pill slider for quick settings: the fill is the slider (like a phone's), with the icon riding
// at its left end. Click the icon to mute; drag, click or scroll anywhere else.
Item {
    id: s
    property real value: 0
    property string icon: "volume-3"
    property bool showValue: true
    signal moved(real v)
    signal iconClicked()
    implicitHeight: 46
    readonly property real v: Math.max(0, Math.min(1, value))

    Rectangle {
        id: track
        anchors.fill: parent
        radius: Theme.pixel ? 0 : height / 2
        color: Theme.pixel ? Theme.bg3 : Theme.alpha(Theme.fg, 0.08)
        border.width: Theme.pixel ? Theme.stroke : 0; border.color: Theme.line
        clip: true
        Rectangle {
            id: fill
            height: parent.height
            width: Math.max(height, parent.width * s.v)
            radius: track.radius
            gradient: Gradient { orientation: Gradient.Horizontal
                GradientStop { position: 0; color: Theme.accent }
                GradientStop { position: 1; color: Qt.lighter(Theme.accent, 1.12) } }
            Behavior on width { enabled: !drag.pressed; NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
            // a little grip at the end
            Rectangle { visible: !Theme.pixel; width: 4; height: parent.height * 0.42; radius: 2
                        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                        color: Theme.alpha(Theme.accentFg, 0.55) }
        }
        Icon {
            id: ic
            anchors { left: parent.left; leftMargin: (track.height - 22) / 2; verticalCenter: parent.verticalCenter }
            name: s.icon; size: 22; color: Theme.accentFg
            MouseArea { anchors.fill: parent; anchors.margins: -10; cursorShape: Qt.PointingHandCursor; onClicked: s.iconClicked() }
        }
        PText {
            visible: s.showValue
            anchors { right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
            text: Math.round(s.v * 100) + "%"; font.pixelSize: Theme.textS; font.weight: Font.Medium
            color: fill.width > track.width - 54 ? Theme.accentFg : Theme.muted
        }
    }
    MouseArea {
        id: drag
        anchors { fill: parent; leftMargin: track.height }
        hoverEnabled: true
        cursorShape: Qt.PointingHandCursor
        function set(x) { s.moved(Math.max(0, Math.min(1, (x + track.height) / s.width))) }
        onPressed: e => set(e.x)
        onPositionChanged: e => { if (pressed) set(e.x) }
        onWheel: e => s.moved(Math.max(0, Math.min(1, s.v + (e.angleDelta.y > 0 ? 0.05 : -0.05))))
    }
}
