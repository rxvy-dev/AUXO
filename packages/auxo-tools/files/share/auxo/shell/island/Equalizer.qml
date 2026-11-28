import QtQuick
import qs

// Three bouncing pixel bars while music plays.
Row {
    id: eq
    property bool playing: true
    spacing: 2
    height: 14
    Repeater {
        model: 3
        Rectangle {
            width: 3; anchors.bottom: parent.bottom; color: Theme.accent
            height: 4
            SequentialAnimation on height {
                running: eq.playing && Theme.animations; loops: Animation.Infinite
                NumberAnimation { to: 14 - index * 3; duration: 260 + index * 90 }
                NumberAnimation { to: 4 + index * 2; duration: 220 + index * 70 }
            }
        }
    }
}
