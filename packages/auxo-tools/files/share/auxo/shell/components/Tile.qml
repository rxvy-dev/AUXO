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
    readonly property int lift: Theme.pixel && !mouse.pressed ? 3 : 0

    Rectangle { visible: Theme.pixel; x: 3; y: 3; width: parent.width - 3; height: parent.height - 3; color: Theme.shadowColor }
    Rectangle {
        id: face
        x: Theme.pixel ? 3 - t.lift : 0; y: Theme.pixel ? 3 - t.lift : 0
        width: parent.width - (Theme.pixel ? 3 : 0); height: parent.height - (Theme.pixel ? 3 : 0)
        radius: Theme.pixel ? 0 : height / 2
        scale: !Theme.pixel && mouse.pressed ? 0.97 : 1
        Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        color: t.on ? Theme.accent : mouse.containsMouse ? (Theme.pixel ? Theme.bg3 : Theme.alpha(Theme.fg, 0.12))
                                                          : (Theme.pixel ? Theme.bg2 : Theme.alpha(Theme.fg, 0.07))
        border.width: Theme.pixel ? Theme.stroke : 0
        border.color: t.on ? Theme.accent : mouse.containsMouse ? Theme.muted : Theme.line
        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
        Row {
            anchors { left: parent.left; leftMargin: Theme.pixel ? 12 : 16; verticalCenter: parent.verticalCenter }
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
