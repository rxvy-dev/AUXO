import QtQuick
import Quickshell
import qs

// An app's icon in the tray (Discord, Steam, Wi-Fi…), the same in every bar. Click: open the app.
// Right-click: its own menu (Quit, Settings…); an app without one gets its second action.
// Middle-click: its second action. Apps that only have a menu open it on any click.
Image {
    id: ti
    required property var item
    property var barWindow: null
    property bool below: true            // a bar at the top: the menu opens under it
    source: item ? item.icon : ""
    smooth: true
    MouseArea {
        anchors.fill: parent
        anchors.margins: -4
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        cursorShape: Qt.PointingHandCursor
        onClicked: e => {
            const it = ti.item
            if (!it) return
            if (e.button === Qt.MiddleButton) { it.secondaryActivate(); return }
            if ((e.button === Qt.RightButton || it.onlyMenu) && it.hasMenu && ti.barWindow) {
                const p = ti.mapToItem(null, 0, ti.below ? ti.height + 8 : -8)
                it.display(ti.barWindow, p.x, p.y)
            } else if (e.button === Qt.RightButton) {
                it.secondaryActivate()
            } else {
                it.activate()
            }
        }
    }
}
