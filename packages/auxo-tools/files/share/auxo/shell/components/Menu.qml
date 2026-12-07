import QtQuick
import Quickshell
import qs

// A small right-click menu: Menu { id: m; items: [{t, icon, run}] } … m.openAt(item)
PopupWindow {
    id: menu
    property var items: []
    property bool above: true
    color: "transparent"
    implicitWidth: 210
    implicitHeight: col.implicitHeight + 12
    anchor.edges: above ? Edges.Top : Edges.Bottom
    anchor.gravity: above ? Edges.Top : Edges.Bottom
    anchor.adjustment: PopupAdjustment.All
    function openAt(item) { anchor.item = item; visible = true; openAnim.restart() }
    // it grows softly out of what you clicked
    ParallelAnimation {
        id: openAnim
        NumberAnimation { target: body; property: "opacity"; from: 0; to: 1; duration: Theme.normal; easing.type: Theme.fade }
        NumberAnimation { target: body; property: "scale"; from: Theme.popFrom; to: 1; duration: Theme.slow; easing.type: Theme.easing }
    }
    Panel {
        id: body
        anchors.fill: parent
        transformOrigin: menu.above ? Item.Bottom : Item.Top
        radius: Theme.pixel ? 0 : 14
        Column {
            id: col
            anchors { fill: parent; margins: 6 }
Repeater {
                model: menu.items
                Rectangle {
                    required property var modelData
                    width: col.width; height: 34; radius: Theme.radius
                    color: mm.containsMouse ? (Theme.pixel ? Theme.accent : Theme.selected) : "transparent"
                    Row {
                        anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
spacing: 10
                        Icon { name: modelData.icon || "frame"; size: 16; color: mm.containsMouse && Theme.pixel ? Theme.accentFg : Theme.fg }
                        PText { text: modelData.t; font.pixelSize: Theme.textS + 1; color: mm.containsMouse && Theme.pixel ? Theme.accentFg : Theme.fg }
                    }
                    MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true
                                onClicked: { menu.visible = false; modelData.run() } }
                }
            }
        }
    }
}
