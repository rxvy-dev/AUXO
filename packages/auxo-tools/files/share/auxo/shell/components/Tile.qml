import QtQuick
import qs

// A quick-settings tile: icon, title, state line. A square pixel key: on = solid accent with a hard
// shadow, and it presses down when you click it.
Item {
    id: t
    property string icon: "frame"
    property string title: ""
    property string sub: ""
    property bool on: false
    signal toggled()
    signal more()
    implicitHeight: 58
    readonly property int lift: mouse.pressed ? 0 : 3

    Rectangle { x: 3; y: 3; width: parent.width - 3; height: parent.height - 3; color: Theme.shadowColor }
    Rectangle {
        id: face
        x: 3 - t.lift; y: 3 - t.lift
        width: parent.width - 3; height: parent.height - 3
        color: t.on ? Theme.accent : mouse.containsMouse ? Theme.bg3 : Theme.bg2
        border.width: Theme.stroke
        border.color: t.on ? Theme.accent : mouse.containsMouse ? Theme.muted : Theme.line
        Behavior on color { ColorAnimation { duration: Theme.fast } }
        Row {
            anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 10
            Icon { name: t.icon; size: 20; color: t.on ? Theme.accentFg : Theme.fg; anchors.verticalCenter: parent.verticalCenter }
            Column {
                anchors.verticalCenter: parent.verticalCenter
                PText { text: t.title; font.pixelSize: Theme.text; color: t.on ? Theme.accentFg : Theme.fg; width: t.width - 60 }
                PText { visible: t.sub !== ""; text: t.sub; font.pixelSize: Theme.textS - 1; width: t.width - 60
                        color: t.on ? Theme.alpha(Theme.accentFg, 0.8) : Theme.muted }
            }
        }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.PointingHandCursor
        onClicked: e => e.button === Qt.RightButton ? t.more() : t.toggled()
    }
}
