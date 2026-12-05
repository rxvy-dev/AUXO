import QtQuick
import qs

// A quick-settings tile: icon, title, state line; on = filled with the accent.
Rectangle {
    id: t
    property string icon: "frame"
    property string title: ""
    property string sub: ""
    property bool on: false
    signal toggled()
    signal more()
    implicitHeight: 58
    radius: Theme.radius
    color: on ? Theme.accent : mouse.containsMouse ? Theme.bg3 : Theme.bg2
    border.width: 1
    border.color: on ? Theme.accent : Theme.line
    Behavior on color { ColorAnimation { duration: Theme.normal } }
    scale: mouse.pressed ? 0.96 : 1
    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
    Row {
        anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
spacing: 10
        Icon { name: t.icon; size: 20; color: t.on ? Theme.accentFg : Theme.fg; anchors.verticalCenter: parent.verticalCenter }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            PText { text: t.title; font.pixelSize: Theme.text; color: t.on ? Theme.accentFg : Theme.fg; width: t.width - 60 }
            PText { visible: t.sub !== ""; text: t.sub; font.pixelSize: Theme.textS - 1; width: t.width - 60
                    color: t.on ? Theme.alpha(Theme.accentFg, 0.75) : Theme.muted }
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
