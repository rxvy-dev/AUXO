import QtQuick
import qs
import qs.services

// Axo in the bar (Settings → Axo → In the bar): small, still animated. Click to ask him something.
Item {
    visible: Axo.shown && Axo.mode === "bar"
    width: visible ? sprite.width : 0
    height: sprite.height
    AxoSprite {
        id: sprite
        px: 1
        opacity: Axo.mood === "hide" ? 0.35 : 1
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
    }
    MouseArea {
        anchors.fill: parent; anchors.margins: -4
        cursorShape: Qt.PointingHandCursor
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: e => e.button === Qt.RightButton ? Axo.poke() : Shell.toggleLauncher("?")
    }
}
