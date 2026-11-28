import QtQuick
import qs

// A square pixel button with an icon, an optional label under it and a hover glow.
Rectangle {
    id: b
    property string icon: "frame"
    property string label: ""
    property bool active: false
    property int iconSize: 20
    property string tip: ""
    signal clicked()
    signal rightClicked()
    implicitWidth: label ? 84 : 36
    implicitHeight: label ? 72 : 36
    radius: Theme.radius
    color: active ? Theme.accent : mouse.containsMouse ? Theme.bg3 : "transparent"
    border.width: mouse.containsMouse && !active ? 1 : 0
    border.color: Theme.alpha(Theme.accent, 0.6)
    Behavior on color { ColorAnimation { duration: Theme.fast } }
    scale: mouse.pressed ? 0.92 : 1
    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutBack } }

    Column {
        anchors.centerIn: parent
        spacing: 6
        Icon { anchors.horizontalCenter: parent.horizontalCenter; name: b.icon; size: b.iconSize
               color: b.active ? Theme.accentFg : Theme.fg }
        PText { visible: b.label !== ""; anchors.horizontalCenter: parent.horizontalCenter; text: b.label
                font.pixelSize: Theme.textS; color: b.active ? Theme.accentFg : Theme.muted }
    }
    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        cursorShape: Qt.PointingHandCursor
        onClicked: e => e.button === Qt.RightButton ? b.rightClicked() : b.clicked()
    }
}
