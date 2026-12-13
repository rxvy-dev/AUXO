import QtQuick
import Quickshell
import qs

// A small menu (right-click, the menu bar, Start's right-click…):
//   Menu { id: m; items: [{t, icon, run, key, sep, off}] } … m.openAt(item)
// { sep: true } draws a separator line; key: a shortcut shown on the right; off: greyed out.
// It looks like the style around it: macOS's menus in the Mac style (glass, no icons, the row you
// point at filled with your accent), Windows 11's in the Windows style, Auxo's own elsewhere.
PopupWindow {
    id: menu
    property var items: []
    property bool above: true
    property string look: Config.layout === "mac" ? "mac" : Config.layout === "windows" ? "windows" : "auxo"
    readonly property bool mac: look === "mac" && !Theme.pixel
    readonly property bool win: look === "windows" && !Theme.pixel
    readonly property bool lightUI: Theme.bg.hslLightness > 0.5
    readonly property int rowH: mac ? 24 : win ? 34 : 34
    readonly property int sepH: mac ? 11 : 9
    readonly property int inset: mac ? 5 : win ? 4 : 6
    color: "transparent"
    implicitWidth: mac ? 250 : win ? 260 : 220
    implicitHeight: col.implicitHeight + 2 * inset
    anchor.edges: above ? Edges.Top : Edges.Bottom
    anchor.gravity: above ? Edges.Top : Edges.Bottom
    anchor.adjustment: PopupAdjustment.All
    function openAt(item) { anchor.item = item; visible = true; openAnim.restart() }
    // it grows softly out of what you clicked (macOS's just appear, with a quick fade)
    ParallelAnimation {
        id: openAnim
        NumberAnimation { target: body; property: "opacity"; from: 0; to: 1; duration: menu.mac ? 90 : Theme.normal; easing.type: Theme.fade }
        NumberAnimation { target: body; property: "scale"; from: menu.mac ? 1 : Theme.popFrom; to: 1; duration: Theme.slow; easing.type: Theme.easing }
    }

    // the surface: Auxo's panel, or macOS / Windows 11 glass
    Item {
        id: body
        anchors.fill: parent
        transformOrigin: menu.above ? Item.Bottom : Item.Top
        Panel { anchors.fill: parent; visible: !menu.mac && !menu.win; radius: Theme.pixel ? 0 : 14 }
        SoftShadow { anchors.fill: parent; visible: menu.mac || menu.win; radius: face.radius }
        Glass { anchors.fill: parent; visible: menu.mac; radius: face.radius }     // the Mac layout: Liquid Glass
        Rectangle {
            id: face
            anchors.fill: parent
            visible: menu.win
            radius: menu.mac ? 14 : 8
            color: menu.mac ? (menu.lightUI ? Qt.rgba(0.97, 0.97, 0.97, Math.max(0.55, Theme.glassAlpha + 0.2))
                                            : Qt.rgba(0.16, 0.16, 0.17, Math.max(0.55, Theme.glassAlpha + 0.2)))
                            : (menu.lightUI ? Qt.rgba(0.98, 0.98, 0.98, 0.97) : Qt.rgba(0.17, 0.17, 0.17, 0.97))
            border.width: 1
            border.color: menu.lightUI ? Qt.rgba(0, 0, 0, 0.12) : Qt.rgba(1, 1, 1, menu.mac ? 0.10 + 0.12 * Theme.glassShine : 0.08)
        }

        Column {
            id: col
            anchors { fill: parent; margins: menu.inset }
            Repeater {
                model: menu.items
                Item {
                    id: row
                    required property var modelData
                    readonly property bool sep: !!modelData.sep
                    readonly property bool off: !!modelData.off
                    readonly property bool hot: mm.containsMouse && !sep && !off
                    width: col.width
                    height: sep ? menu.sepH : menu.rowH
                    // a separator
                    Rectangle {
                        visible: row.sep
                        anchors { verticalCenter: parent.verticalCenter; left: parent.left; right: parent.right
                                  leftMargin: menu.mac ? 10 : menu.win ? -menu.inset : 6; rightMargin: menu.mac ? 10 : menu.win ? -menu.inset : 6 }
                        height: 1
                        color: Theme.alpha(Theme.fg, menu.mac ? 0.12 : 0.09)
                    }
                    // the row you point at
                    Rectangle {
                        visible: !row.sep
                        anchors.fill: parent
                        radius: menu.mac ? 5 : menu.win ? 4 : Theme.radius
                        color: !row.hot ? "transparent"
                             : menu.mac ? Theme.accent
                             : menu.win ? Theme.alpha(Theme.fg, 0.07)
                             : (Theme.pixel ? Theme.accent : Theme.selected)
                    }
                    Row {
                        visible: !row.sep
                        anchors { left: parent.left; leftMargin: menu.mac ? 14 : 12; verticalCenter: parent.verticalCenter }
                        spacing: menu.win ? 14 : 10
                        Icon { visible: !menu.mac; name: row.modelData.icon || "frame"; size: 16
                               color: row.hot && Theme.pixel ? Theme.accentFg : Theme.fg; opacity: row.off ? 0.4 : 1 }
                        Text {
                            text: row.modelData.t || ""
                            color: (row.hot && (menu.mac || Theme.pixel)) ? Theme.accentFg : Theme.fg
                            opacity: row.off ? 0.4 : 1
                            font { family: menu.mac || menu.win ? "Inter" : Theme.font
                                   pixelSize: menu.mac ? 13 : menu.win ? 14 : Theme.textS + 1 }
                        }
                    }
                    Text {          // the shortcut, on the right
                        visible: !row.sep && !!row.modelData.key
                        anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                        text: row.modelData.key || ""
                        color: row.hot && menu.mac ? Theme.alpha(Theme.accentFg, 0.85) : Theme.muted
                        font { family: "Inter"; pixelSize: menu.mac ? 13 : 12 }
                    }
                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true; enabled: !row.sep
                                onClicked: { if (row.off) return; menu.visible = false; if (row.modelData.run) row.modelData.run() } }
                }
            }
        }
    }
}
