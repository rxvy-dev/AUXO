import QtQuick
import qs

// Liquid Glass (the Mac layout): a pane of frosted glass. See-through (Hyprland blurs what's behind it),
// a rim that catches the light along the top and fades round the sides, a softer one along the bottom,
// a sheen across the top and a faint inner glow, as macOS draws its menus and panels.
// Settings → Windows & bar → Liquid Glass: clear or tinted, how see-through, how much shine.
Item {
    id: g
    property real radius: 22
    property bool inner: false               // a module inside another pane of glass: lighter, fainter rims
    property real shine: Theme.glassShine
    // without a blurring compositor the glass has nothing to frost, so it stays solid enough to read
    readonly property real body: Theme.macGlass ? Theme.glassAlpha : 0.9
    readonly property bool tinted: !!Theme.glass.tinted
    readonly property bool lightUI: Theme.bg.hslLightness > 0.5

    // the body: clear glass is a cool, light veil; tinted glass takes the wallpaper's accent
    Rectangle {
        anchors.fill: parent
        radius: g.radius
        color: g.inner ? (g.lightUI ? Qt.rgba(1, 1, 1, 0.45) : Qt.rgba(1, 1, 1, 0.07 + 0.05 * g.shine))
             : g.tinted ? Qt.tint(Qt.rgba(0.11, 0.11, 0.12, g.body), Theme.alpha(Theme.accent, 0.16))
             : g.lightUI ? Qt.rgba(0.97, 0.97, 0.98, g.body) : Qt.rgba(0.11, 0.11, 0.12, g.body)
    }
    // the sheen: light pooled along the top, fading by the middle
    Rectangle {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: Math.min(parent.height * 0.55, 90)
        radius: g.radius
        gradient: Gradient {
            GradientStop { position: 0; color: Qt.rgba(1, 1, 1, (g.inner ? 0.05 : 0.09) + 0.13 * g.shine) }
            GradientStop { position: 1; color: "transparent" }
        }
    }
    // the inner glow: a soft brightening just inside the edge, all the way round
    Rectangle {
        anchors { fill: parent; margins: 1 }
        radius: Math.max(0, g.radius - 1)
        color: "transparent"
        border.width: 2
        border.color: Qt.rgba(1, 1, 1, (g.inner ? 0.02 : 0.035) + 0.04 * g.shine)
    }
    // the rim: bright along the top...
    Item {
        anchors { left: parent.left; right: parent.right; top: parent.top }
        height: Math.max(g.radius, parent.height * 0.5)
        clip: true
        Rectangle {
            width: parent.width; height: g.height
            radius: g.radius
            color: "transparent"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, (g.inner ? 0.14 : 0.22) + 0.32 * g.shine)
        }
    }
    // ...and softer along the bottom, where less light reaches
    Item {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
        height: parent.height * 0.5
        clip: true
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width; height: g.height
            radius: g.radius
            color: "transparent"
            border.width: 1
            border.color: Qt.rgba(1, 1, 1, (g.inner ? 0.06 : 0.08) + 0.10 * g.shine)
        }
    }
}
