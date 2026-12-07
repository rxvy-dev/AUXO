import QtQuick
import qs

// A button with an icon and an optional label under it (rounded, or square in the pixel look).
Rectangle {
    id: b
    property string icon: "frame"
    property string label: ""
    property bool active: false
    property bool logo: false              // show the real Auxo mark instead of an icon (Start buttons)
    property int iconSize: 20
    property string tip: ""
    signal clicked()
    signal rightClicked()
    implicitWidth: label ? 84 : 36
    implicitHeight: label ? 72 : 36
    radius: Theme.radius
    color: active ? Theme.accent : mouse.containsMouse ? Theme.hover : "transparent"
    border.width: Theme.pixel && mouse.containsMouse && !active ? Theme.stroke : 0
    border.color: Theme.line
    Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
    transform: Translate { y: Theme.pixel && mouse.pressed ? 2 : 0 }
    scale: !Theme.pixel && mouse.pressed ? 0.94 : 1
    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }

    Column {
        anchors.centerIn: parent
        spacing: 6
        Icon { visible: !b.logo; anchors.horizontalCenter: parent.horizontalCenter; name: b.icon; size: b.iconSize
               color: b.active ? Theme.accentFg : Theme.fg }
        AuxoLogo { visible: b.logo; anchors.horizontalCenter: parent.horizontalCenter
                   width: b.iconSize + 2; height: b.iconSize + 2
                   color: b.active ? Theme.accentFg : Theme.accent; color2: b.active ? Theme.accentFg : Theme.accent2 }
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
