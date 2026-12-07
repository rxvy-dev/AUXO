import QtQuick
import qs
import qs.services

// What Axo is saying: a pixel speech bubble. `tail` is the side Axo is on ("bottom-right" means the
// little point sits at the bottom, near the right edge).
Item {
    id: b
    property string tail: "bottom-right"
    property int maxWidth: 340
    readonly property var line: Axo.say
    readonly property bool open: !!line && !!line.text
    property string text: ""
    onLineChanged: if (line && line.text) text = line.text
    width: Math.min(maxWidth, label.implicitWidth + 28)
    height: label.implicitHeight + 22 + 8
    opacity: open ? 1 : 0
    scale: open ? 1 : 0.85
    visible: opacity > 0
    transformOrigin: tail.indexOf("center") > 0 ? Item.Top : tail.indexOf("bottom") === 0 ? (tail.indexOf("right") > 0 ? Item.BottomRight : Item.BottomLeft)
                                                 : (tail.indexOf("right") > 0 ? Item.TopRight : Item.TopLeft)
    Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
    Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutBack } }

    readonly property bool up: tail.indexOf("top") === 0
    Rectangle {
        id: box
        y: b.up ? 8 : 0
        width: parent.width
        height: parent.height - 8
        color: Theme.alpha(Theme.bg, 0.96)
        border.width: 2
        border.color: Theme.accent
        radius: 2
        PText {
            id: label
            x: 14; y: 11
            width: Math.min(b.maxWidth - 28, implicitWidth)
            text: b.text
            wrapMode: Text.Wrap
            elide: Text.ElideNone
            font.pixelSize: Theme.textS + 1
            lineHeight: 1.15
            Component.onCompleted: width = Qt.binding(() => Math.min(b.maxWidth - 28, implicitWidth))
        }
    }
    // the point, in pixel steps
    Column {
        x: b.tail.indexOf("center") > 0 ? b.width / 2 - 8 : b.tail.indexOf("right") > 0 ? b.width - 34 : 20
        y: b.up ? 0 : box.height - 2
        rotation: b.up ? 180 : 0
        Repeater {
            model: 4
            Rectangle { width: (4 - index) * 4; height: 2; color: Theme.accent }
        }
    }
}
