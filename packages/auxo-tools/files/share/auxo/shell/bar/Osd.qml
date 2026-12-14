import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// Volume and brightness, shown for a moment when they change (layouts without the island).
PanelWindow {
    id: win
    screen: where || Config.mainScreens()[0] || null
    anchors.bottom: true
    margins.bottom: (Config.layout === "bar" && Config.dockOn && !Config.dockAutohide ? Config.dockSize + 40 : 0) + 70
    implicitWidth: 320; implicitHeight: 64
    exclusionMode: ExclusionMode.Ignore
    color: "transparent"
    visible: card.opacity > 0
    WlrLayershell.namespace: "auxo-osd"
    WlrLayershell.layer: WlrLayer.Overlay
    property string kind: "volume"
    property bool on: false
    property var where: null
    Timer { id: hide; interval: 1500; onTriggered: win.on = false }
    function show(k) { if (!on) where = Shell.here(); kind = k; on = true; hide.restart() }
    Connections { target: Audio; function onChanged() { if (!Shell.control) win.show("volume") } }
    Connections { target: Brightness; function onChanged() { if (!Shell.control) win.show("brightness") } }
    Connections { target: Shell; function onOsd(k) { win.show(k) } }

    Panel {
        id: card
        anchors { fill: parent; margins: 8 }
        radius: Theme.pixel ? 0 : height / 2
        opacity: win.on ? 1 : 0
        scale: win.on ? 1 : 0.9
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
        Row {
            anchors { fill: parent; leftMargin: 18; rightMargin: 18 }
            spacing: 12
            Icon { anchors.verticalCenter: parent.verticalCenter; size: 20
                   name: win.kind === "brightness" ? "sun" : win.kind === "mic" ? (Audio.micMuted ? "mic-off" : "mic") : Audio.icon }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 96; height: 6; radius: 3; color: Theme.alpha(Theme.fg, 0.14)
                Rectangle {
                    height: parent.height; radius: 3; color: Theme.accent
                    width: parent.width * Math.min(1, win.kind === "brightness" ? Brightness.value : Audio.muted ? 0 : Audio.volume)
                    Behavior on width { NumberAnimation { duration: Theme.fast } }
                }
            }
            PText { anchors.verticalCenter: parent.verticalCenter; width: 40; horizontalAlignment: Text.AlignRight
                    font.pixelSize: Theme.textS
                    text: Math.round((win.kind === "brightness" ? Brightness.value : Audio.muted ? 0 : Audio.volume) * 100) + "%" }
        }
    }
}
