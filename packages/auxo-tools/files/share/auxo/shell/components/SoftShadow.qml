import QtQuick
import qs

// A soft shadow under a rounded surface: a few rounded layers, each a little bigger and fainter.
// Drawn with plain rectangles so it looks the same with or without a GPU. In the pixel look it's
// the old hard shadow instead.
Item {
    id: sh
    property real radius: Theme.radiusBig
    property real strength: 1.0
    property int spread: 18
    property int drop: 8
    Repeater {
        model: Theme.pixel ? 0 : 7
        Rectangle {
            required property int index
            readonly property real k: (index + 1) / 7
            x: -sh.spread * k; y: -sh.spread * k + sh.drop * k
            width: sh.width + 2 * sh.spread * k; height: sh.height + 2 * sh.spread * k
            radius: sh.radius + sh.spread * k
            color: Qt.rgba(0, 0, 0, 0.055 * sh.strength * (1 - k * 0.55))
        }
    }
    Rectangle {
        visible: Theme.pixel
        x: Theme.shadow; y: Theme.shadow; width: sh.width; height: sh.height
        color: Theme.shadowColor
    }
}
