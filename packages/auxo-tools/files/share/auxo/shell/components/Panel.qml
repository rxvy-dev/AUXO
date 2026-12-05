import QtQuick
import qs

// The Auxo surface: a square panel with a solid 2px outline and a hard pixel shadow (like a window
// on an old computer). Give it a title and it gets a title bar: the name on the left, a small
// pixel pattern on the right.
Item {
    id: panel
    property string title: ""
    property real fill: 0.97
    property alias color: face.color
    property int radius: 0                      // kept so older callers still work
    property alias border: face.border
    readonly property int barHeight: title !== "" ? 30 : 0
    default property alias content: inner.data

    Rectangle {   // the shadow
        x: Theme.shadow; y: Theme.shadow
        width: parent.width; height: parent.height
        color: Theme.shadowColor
    }
    Rectangle {
        id: face
        anchors.fill: parent
        color: Theme.alpha(Theme.bg, panel.fill)
        border.width: Theme.stroke
        border.color: Theme.line
    }
    Rectangle {   // the title bar
        visible: panel.title !== ""
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: Theme.stroke }
        height: panel.barHeight - Theme.stroke
        color: Theme.bg3
        PText { anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
                text: panel.title.toUpperCase(); font.pixelSize: Theme.textS; color: Theme.fg }
        Row {   // a little pixel pattern, the Auxo accent
            anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 3
            Repeater { model: 4; Rectangle { width: 6; height: 6; color: index === 0 ? Theme.accent : Theme.line } }
        }
        Rectangle { anchors { left: parent.left; right: parent.right; bottom: parent.bottom } height: Theme.stroke; color: Theme.line }
    }
    Item {
        id: inner
        anchors { fill: parent; topMargin: panel.barHeight }
    }
}
