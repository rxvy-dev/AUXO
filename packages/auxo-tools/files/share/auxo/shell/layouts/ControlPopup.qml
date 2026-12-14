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
    screen: Shell.at || Config.mainScreens()[0] || null
    visible: Shell.control || panel.opacity > 0
    anchors { right: true; top: win.top; bottom: !win.top }
    // the window is a little bigger than the card, so its soft shadow isn't cut off
    readonly property int room: Theme.pixel ? 8 : 22
    margins { right: (Config.layout === "bar" && Config.barFloating ? 12 : 10) - room; top: win.top ? 6 + barRoom - room / 2 : 0
              bottom: win.top ? 0 : 6 + barRoom - room / 2 }
    implicitWidth: 540 + room * 2
    implicitHeight: cc.implicitHeight + 36 + room * 2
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
        anchors { fill: parent; margins: win.room }
        opacity: Shell.control ? 1 : 0
        anchors.topMargin: win.room + (Shell.control ? 0 : (win.top ? -14 : 14))
        scale: Shell.control ? 1 : Theme.popFrom
        transformOrigin: win.top ? Item.TopRight : Item.BottomRight
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on anchors.topMargin { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        ControlCenter { id: cc; anchors { fill: parent; margins: 18 } }
        focus: Shell.control
        Keys.onEscapePressed: Shell.control = false
    }
}
