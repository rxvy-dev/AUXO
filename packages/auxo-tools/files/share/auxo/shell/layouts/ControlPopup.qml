import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components

// Quick settings for the Windows (bottom right) and Mac (top right) layouts.
PanelWindow {
    id: win
    property bool top: false
    visible: Shell.control || panel.opacity > 0
    anchors { right: true; top: win.top; bottom: !win.top }
margins { right: 10; top: win.top ? 6 : 0; bottom: win.top ? 0 : 6 }
    implicitWidth: 440
    implicitHeight: cc.implicitHeight + 36
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "auxo-quick"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.control ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    HyprlandFocusGrab { windows: [win]; active: Shell.control; onCleared: Shell.control = false }
    Panel {
        id: panel
        anchors.fill: parent
        opacity: Shell.control ? 1 : 0
        anchors.topMargin: Shell.control ? 0 : (win.top ? -20 : 20)
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        Behavior on anchors.topMargin { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        ControlCenter { id: cc; anchors { fill: parent; margins: 18 } }
        focus: Shell.control
        Keys.onEscapePressed: Shell.control = false
    }
}
