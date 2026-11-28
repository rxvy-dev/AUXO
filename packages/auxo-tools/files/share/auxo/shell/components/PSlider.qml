import QtQuick
import qs

// A chunky pixel slider: 0..1. Scroll or drag.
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
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width; height: 10; radius: 2
                color: Theme.bg3
                border.width: 1; border.color: Theme.line
                Rectangle {
                    width: Math.max(4, parent.width * Math.max(0, Math.min(1, s.value)))
                    height: parent.height; radius: 2
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Theme.accent }
                        GradientStop { position: 1; color: Theme.accent2 } }
                    Behavior on width { enabled: !drag.pressed; NumberAnimation { duration: Theme.fast } }
                }
            }
            MouseArea {
                id: drag
                anchors.fill: parent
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
