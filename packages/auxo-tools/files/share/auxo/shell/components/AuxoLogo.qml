import QtQuick
import QtQuick.Shapes
import qs

// The real Auxo mark (pixmaps/auxo-logo.svg: the peak, the trail and the dot), drawn as vectors
// in the shell's colours so it follows the wallpaper accent.
Item {
    id: logo
    property color color: Theme.accent
    property color color2: Theme.accent2
    implicitWidth: 22
    implicitHeight: 22
    readonly property real k: Math.min(width, height) / 128

    Shape {
        anchors.centerIn: parent
        width: 128 * logo.k
        height: 128 * logo.k
        preferredRendererType: Shape.CurveRenderer
        ShapePath {                               // the peak
            strokeColor: logo.color; strokeWidth: 13 * logo.k; fillColor: "transparent"
            capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            startX: 16 * logo.k; startY: 112 * logo.k
            PathLine { x: 64 * logo.k; y: 22 * logo.k }
            PathLine { x: 112 * logo.k; y: 112 * logo.k }
        }
        ShapePath {                               // the trail
            strokeColor: logo.color2; strokeWidth: 8.1 * logo.k; fillColor: "transparent"
            capStyle: ShapePath.RoundCap; joinStyle: ShapePath.RoundJoin
            startX: 40 * logo.k; startY: 96 * logo.k
            PathLine { x: 56 * logo.k; y: 78 * logo.k }
            PathLine { x: 68 * logo.k; y: 90 * logo.k }
            PathLine { x: 86 * logo.k; y: 68 * logo.k }
        }
    }
    Rectangle {                                   // the dot
        width: 13 * logo.k; height: width; radius: width / 2; color: logo.color2
        x: (logo.width - 128 * logo.k) / 2 + (64 - 6.5) * logo.k
        y: (logo.height - 128 * logo.k) / 2 + (9 - 6.5) * logo.k
    }
}
