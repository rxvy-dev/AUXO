import QtQuick
import Quickshell
import Quickshell.Wayland
import qs

// A full-screen dimmed overlay that fades in; its content scales in.
PanelWindow {
    id: win
    property bool open: false
    property string ns: "auxo-overlay"
    default property alias content: holder.data
    signal close()
    visible: open || dim.opacity > 0
    screen: Shell.at || Config.mainScreens()[0] || null      // the power menu, wallpapers, screenshots
    anchors { top: true; bottom: true; left: true; right: true }
color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: ns
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: open ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None
    Rectangle {
        id: dim
        anchors.fill: parent
        color: "#000000"
        opacity: win.open ? (Theme.pixel ? 0.72 : 0.45) : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        MouseArea { anchors.fill: parent; onClicked: win.close() }
    }
    Item {
        id: holder
        anchors.fill: parent
        opacity: win.open ? 1 : 0
        scale: win.open ? 1 : Theme.popFrom
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        focus: win.open
        Keys.onEscapePressed: win.close()
    }
}
