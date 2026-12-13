import QtQuick
import qs

// The Auxo surface. Rounded (the default): a frosted, softly shadowed card with a hairline edge.
// Pixel: a square panel with a solid outline, a hard shadow and a title bar.
Item {
    id: panel
    property string title: ""
    property real fill: Theme.panelAlpha
    property alias color: face.color
    property int radius: Theme.radiusBig
    property alias border: face.border
    property bool shadow: true
    readonly property int barHeight: title !== "" && Theme.pixel ? 30 : 0
    default property alias content: inner.data
    // the Mac layout: every panel is Liquid Glass
    readonly property bool liquid: Config.layout === "mac" && !Theme.pixel

    SoftShadow { anchors.fill: parent; visible: panel.shadow; radius: panel.radius }
    Glass { anchors.fill: parent; visible: panel.liquid; radius: panel.radius }
    Rectangle {
        id: face
        anchors.fill: parent
        visible: !panel.liquid
        radius: panel.radius
        color: Theme.alpha(Theme.bg, panel.fill)
        border.width: Theme.stroke
        border.color: Theme.panelLine
        // a faint light along the top edge, like glass
        Rectangle {
            visible: !Theme.pixel
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 1 }
            height: Math.min(parent.height / 2, 60); radius: panel.radius
            gradient: Gradient {
                GradientStop { position: 0; color: Theme.macGlass ? Theme.alpha("#ffffff", 0.04 + 0.16 * Theme.glassShine)
                                                                  : Theme.alpha(Theme.fg, 0.05) }
                GradientStop { position: 1; color: "transparent" }
            }
        }
    }
    Rectangle {   // the pixel look's title bar
        visible: panel.barHeight > 0
        anchors { top: parent.top; left: parent.left; right: parent.right; margins: Theme.stroke }
        height: panel.barHeight - Theme.stroke
        color: Theme.bg3
        PText { anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
                text: panel.title.toUpperCase(); font.pixelSize: Theme.textS; color: Theme.fg }
        Row {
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
