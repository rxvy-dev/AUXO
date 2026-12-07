import QtQuick
import qs

// A slider, 0..1: rounded with a knob (or chunky pixel bars). Scroll or drag.
Item {
    id: s
    property real value: 0
    property string icon: "volume-3"
    signal moved(real v)
    signal iconClicked()
    implicitHeight: 34
    Row {
        anchors.fill: parent
        spacing: 10
        Icon {
            id: ic
            name: s.icon; size: 20; width: 26; height: parent.height
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: s.iconClicked() }
        }
        Item {
            id: track
            width: parent.width - ic.width - pct.width - 20
            height: parent.height
            Rectangle {
                id: groove
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width; height: Theme.pixel ? 10 : 8; radius: Theme.pixel ? 2 : 4
                color: Theme.pixel ? Theme.bg3 : Theme.alpha(Theme.fg, 0.12)
                border.width: Theme.pixel ? 1 : 0; border.color: Theme.line
                Rectangle {
                    id: fillBar
                    width: Math.max(4, parent.width * Math.max(0, Math.min(1, s.value)))
                    height: parent.height; radius: groove.radius
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Theme.accent2 } }
                    Behavior on width { enabled: !drag.pressed; NumberAnimation { duration: Theme.fast } }
                }
                Rectangle {   // the knob (rounded look)
                    visible: !Theme.pixel
                    width: 18; height: 18; radius: 9; color: "#ffffff"
                    x: fillBar.width - width / 2; anchors.verticalCenter: parent.verticalCenter
                    scale: drag.pressed ? 1.15 : drag.containsMouse ? 1.05 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.fast } }
                    Rectangle { anchors.fill: parent; anchors.margins: -1; radius: 10; z: -1; color: Qt.rgba(0, 0, 0, 0.25) }
                }
            }
            MouseArea {
                id: drag
                anchors.fill: parent
                hoverEnabled: true
                cursorShape: Qt.PointingHandCursor
                function set(x) { s.moved(Math.max(0, Math.min(1, x / width))) }
                onPressed: e => set(e.x)
                onPositionChanged: e => { if (pressed) set(e.x) }
                onWheel: e => s.moved(Math.max(0, Math.min(1, s.value + (e.angleDelta.y > 0 ? 0.05 : -0.05))))
            }
        }
        PText { id: pct; width: 42; height: parent.height; text: Math.round(s.value * 100) + "%"
                font.pixelSize: Theme.textS; color: Theme.muted; horizontalAlignment: Text.AlignRight }
    }
}
