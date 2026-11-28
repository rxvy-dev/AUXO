import QtQuick
import qs

// The Auxo 5 surface: near-black, a hairline border and a thin accent edge on top.
Rectangle {
    id: panel
    property bool accentEdge: true
    property real fill: 0.94
    color: Theme.alpha(Theme.bg, fill)
    radius: Theme.radiusBig
    border.width: 1
    border.color: Theme.line
    Rectangle {
        visible: panel.accentEdge
        anchors { top: parent.top; horizontalCenter: parent.horizontalCenter; topMargin: 0 }
width: Math.min(parent.width - panel.radius * 2, 120)
        height: 2
        color: Theme.accent
        opacity: 0.9
    }
}
