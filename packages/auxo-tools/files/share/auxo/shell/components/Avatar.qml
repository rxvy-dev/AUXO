import QtQuick
import qs
import qs.services

// Your picture in a circle (a square in the pixel look), or your initial on the accent.
Item {
    id: a
    property int size: 40
    width: size; height: size
    Rectangle {
        id: disc
        anchors.fill: parent
        radius: Theme.pixel ? 0 : width / 2
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.accent }
            GradientStop { position: 1; color: Theme.accent2 }
        }
        PText { anchors.centerIn: parent; visible: pic.status !== Image.Ready; text: User.initial
                font.pixelSize: a.size * 0.42; font.weight: Font.DemiBold; color: Theme.accentFg }
    }
    Image {
        id: pic
        anchors.fill: parent
        visible: false
        source: User.face ? "file://" + User.face : ""
        fillMode: Image.PreserveAspectCrop
        sourceSize: Qt.size(a.size * 2, a.size * 2)
        asynchronous: true
        cache: false
    }
    // the picture, clipped round (a rounded mask without extra modules: draw it in a Canvas)
    Canvas {
        anchors.fill: parent
        visible: pic.status === Image.Ready
        onVisibleChanged: requestPaint()
        Connections { target: pic; function onStatusChanged() { if (pic.status === Image.Ready) parent.requestPaint() } }
        onPaint: {
            const c = getContext("2d")
            c.reset()
            c.save()
            c.beginPath()
            if (Theme.pixel) c.rect(0, 0, width, height)
            else c.arc(width / 2, height / 2, width / 2, 0, Math.PI * 2)
            c.closePath()
            c.clip()
            c.drawImage(pic, 0, 0, width, height)
            c.restore()
        }
    }
    Rectangle { anchors.fill: parent; radius: disc.radius; color: "transparent"
                border.width: 1; border.color: Theme.alpha(Theme.fg, 0.12) }
}
