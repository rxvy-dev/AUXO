import QtQuick
import qs
import qs.services

// Album art, title, artist, controls and progress for the current player.
Item {
    id: card
    property bool big: true
    implicitHeight: big ? 116 : 64
    visible: Media.active
    Rectangle {
        id: artBox
        width: card.big ? 96 : 52; height: width; radius: Theme.radius
        anchors.verticalCenter: parent.verticalCenter
        color: Theme.bg3; border.width: 1; border.color: Theme.line
        clip: true
        Image { anchors.fill: parent; source: Media.art; fillMode: Image.PreserveAspectCrop; asynchronous: true
                visible: status === Image.Ready; smooth: false }
        Icon { anchors.centerIn: parent; name: "music"; size: 28; color: Theme.muted; visible: Media.art === "" }
    }
    Column {
        anchors { left: artBox.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter }
spacing: 4
        PText { width: parent.width; text: Media.title || "Nothing playing"; font.pixelSize: Theme.textL; font.bold: true }
        PText { width: parent.width; text: Media.artist; color: Theme.muted; font.pixelSize: Theme.text; visible: text !== "" }
        Row {
            spacing: 6
            visible: card.big
            IconButton { icon: "chevron-left"; onClicked: Media.previous() }
            IconButton { icon: Media.playing ? "pause" : "play"; active: true; onClicked: Media.toggle() }
            IconButton { icon: "chevron-right"; onClicked: Media.next() }
        }
        Rectangle {
            visible: card.big && Media.length > 0
            width: parent.width; height: 4; radius: 1; color: Theme.bg3
            Rectangle { height: parent.height; radius: 1; color: Theme.accent
                        width: Media.length > 0 ? parent.width * Math.min(1, Media.position / Media.length) : 0 }
        }
    }
}
