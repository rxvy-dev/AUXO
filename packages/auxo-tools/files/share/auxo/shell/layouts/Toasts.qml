import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// New notifications as cards in the corner (Windows: bottom right, Mac: top right); 5 s each.
PanelWindow {
    id: win
    readonly property bool top: Config.layout === "mac" || (Config.layout === "bar" && Config.barPosition === "top")
    screen: Config.mainScreens()[0] || null
    anchors { right: true; top: win.top; bottom: !win.top }
    margins { right: 12; top: 10 + (Config.layout === "bar" ? Config.barHeight + 14 : 0)
              bottom: 10 + (Config.layout === "windows" ? 50 : Config.layout === "retro" ? 34
                            : Config.layout === "bar" ? (Config.barPosition === "bottom" ? Config.barHeight + 14 : Config.dockOn && !Config.dockAutohide ? Config.dockSize + 30 : 0) : 0) }
    implicitWidth: 400
    implicitHeight: Math.max(1, col.implicitHeight)
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    visible: shown.length > 0
    WlrLayershell.namespace: "auxo-toasts"
    WlrLayershell.layer: WlrLayer.Overlay
    property var shown: []
    Connections {
        target: Notifs
        function onArrived(n) { if (!Shell.control) { win.shown = [n].concat(win.shown).slice(0, 4); Sound.play("ding") } }
    }
    Column {
        id: col
        width: parent.width
        spacing: 8
        Repeater {
            model: win.shown
            Panel {
                required property var modelData
                width: col.width; height: card.implicitHeight + 8
                NotifCard { id: card; anchors { fill: parent; margins: 4 }
n: modelData; color: "transparent"; border.width: 0; compact: true }
                Timer { interval: 5200; running: !hov.hovered; onTriggered: win.shown = win.shown.filter(x => x !== modelData) }
                HoverHandler { id: hov }
                opacity: 0
                transform: Translate { id: slide; x: 36
                    Behavior on x { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } } }
                Component.onCompleted: { opacity = 1; slide.x = 0 }
                Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
            }
        }
    }
}
