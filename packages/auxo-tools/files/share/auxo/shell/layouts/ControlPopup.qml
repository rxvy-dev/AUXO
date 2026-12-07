import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components

// Quick settings for the bar (top right), Windows (bottom right) and Mac (top right) layouts.
PanelWindow {
    id: win
    property bool top: false
    // under the bar (or above it), on your main monitor
    readonly property int barRoom: Config.layout === "bar" ? Config.barHeight + (Config.barFloating ? 14 : 4) : 0
    screen: Config.mainScreens()[0] || null
    visible: Shell.control || panel.opacity > 0
    anchors { right: true; top: win.top; bottom: !win.top }
    margins { right: Config.layout === "bar" && Config.barFloating ? 12 : 10; top: win.top ? 6 + barRoom : 0
              bottom: win.top ? 0 : 6 + barRoom }
    implicitWidth: 540
    implicitHeight: cc.implicitHeight + 36
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    WlrLayershell.namespace: "auxo-quick"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.control ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    HyprlandFocusGrab {
        id: grab
        property bool rearm: false
        windows: [win]
        active: Shell.control && !rearm
        onCleared: if (!Shell.grabCleared()) { rearm = true; Qt.callLater(() => grab.rearm = false) }
    }
    Panel {
        id: panel
        anchors.fill: parent
        opacity: Shell.control ? 1 : 0
        anchors.topMargin: Shell.control ? 0 : (win.top ? -20 : 20)
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        Behavior on anchors.topMargin { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        ControlCenter { id: cc; anchors { fill: parent; margins: 18 } }
        focus: Shell.control
        Keys.onEscapePressed: Shell.control = false
    }
}
