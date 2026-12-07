import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import qs
import qs.services

// Quick settings, sliders, media and notifications: the island's big state, and the
// Windows/Mac quick-settings popup.
Item {
    id: cc
    property string page: "main"
    property bool nightLight: false
    property string powerMode: "balanced"
    implicitHeight: page === "main" ? main.implicitHeight : page === "sound" ? sound.implicitHeight : wifi.implicitHeight
    signal closeRequested()

    Process { id: nlCheck; command: ["pgrep", "-x", "gammastep"]; onExited: (code) => cc.nightLight = code === 0 }
    Process { id: pmCheck; command: ["powerprofilesctl", "get"]
              stdout: StdioCollector { onStreamFinished: cc.powerMode = text.trim() || "balanced" } }
    Component.onCompleted: { nlCheck.running = true; pmCheck.running = true; Net.scanNetworks(); cc.page = Shell.controlPage }
    Connections { target: Shell; function onControlChanged() { if (Shell.control) cc.page = Shell.controlPage } }
    onPageChanged: if (page === "sound") Audio.refreshChoices()

    Column {
        id: main
        width: parent.width
        spacing: 12
        visible: cc.page === "main"
        opacity: visible ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }

        // header: time, and the four big actions
        Item {
            width: parent.width; height: 48
            Column {
                anchors.verticalCenter: parent.verticalCenter
                SystemClock { id: clk; precision: SystemClock.Minutes }
                PText { text: Qt.formatDateTime(clk.date, Config.twelveHour ? "h:mm ap" : "HH:mm"); font.pixelSize: Theme.textXL; font.bold: true }
                PText { text: Qt.formatDateTime(clk.date, "dddd d MMMM"); color: Theme.muted; font.pixelSize: Theme.textS }
            }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
spacing: 4
                IconButton { icon: "camera"; tip: "Screenshot"; onClicked: { Shell.closeAll(); Shell.screenshot = true } }
                IconButton { icon: "image"; tip: "Wallpaper"; onClicked: { Shell.closeAll(); Shell.wallpapers = true } }
                IconButton { icon: "settings-cog"; tip: "Settings"; onClicked: { Shell.closeAll(); Quickshell.execDetached(["auxo-settings"]) } }
                IconButton { icon: "power"; tip: "Power"; onClicked: { Shell.closeAll(); Shell.power = true } }
            }
        }

        Grid {
            width: parent.width
            columns: 3; spacing: 8
            readonly property real w: (width - spacing * 2) / 3
            Tile { width: parent.w; icon: "wifi"; title: "Wi-Fi"; sub: Net.label; on: Net.wifiOn
                   onToggled: Net.setWifi(!Net.wifiOn); onMore: cc.page = "wifi" }
            Tile { width: parent.w; icon: "radio"; title: "Bluetooth"; sub: Bt.label; on: Bt.on
                   onToggled: Bt.toggle(); onMore: Quickshell.execDetached(["blueman-manager"]) }
            Tile { width: parent.w; icon: Notifs.dnd ? "bell-off" : "bell"; title: "Do not disturb"
                   sub: Notifs.dnd ? "On" : "Off"; on: Notifs.dnd; onToggled: Notifs.dnd = !Notifs.dnd }
            Tile { width: parent.w; icon: "moon"; title: "Night light"; sub: cc.nightLight ? "Warm" : "Off"; on: cc.nightLight
                   onToggled: { Quickshell.execDetached(["sh", "-c", cc.nightLight ? "pkill -x gammastep" : "setsid gammastep -O 3800 >/dev/null 2>&1 &"]); cc.nightLight = !cc.nightLight } }
            Tile { width: parent.w; icon: "zap"; title: "Power mode"; on: cc.powerMode === "performance"
                   sub: cc.powerMode === "power-saver" ? "Saver" : cc.powerMode === "performance" ? "Performance" : "Balanced"
                   onToggled: { const order = ["power-saver", "balanced", "performance"]
                                cc.powerMode = order[(order.indexOf(cc.powerMode) + 1) % 3]
                                Quickshell.execDetached(["powerprofilesctl", "set", cc.powerMode]) } }
            Tile { width: parent.w; icon: Audio.micMuted ? "mic-off" : "mic"; title: "Microphone"
                   sub: Audio.micMuted ? "Muted" : "On"; on: !Audio.micMuted; onToggled: Audio.toggleMic() }
        }

        Rectangle {
            width: parent.width; height: sliders.implicitHeight + 20; radius: Theme.radius
            color: Theme.bg2; border.width: 1; border.color: Theme.line
            Column {
                id: sliders
                anchors { left: parent.left; right: parent.right; verticalCenter: parent.verticalCenter; margins: 12 }
spacing: 6
                Row {
                    width: parent.width; spacing: 4
                    PSlider { width: parent.width - 40; icon: Audio.icon; value: Audio.volume
                              onMoved: v => Audio.setVolume(v); onIconClicked: Audio.toggleMute() }
                    // speakers, headphones, microphone and app volumes
                    IconButton { icon: "chevron-right"; tip: "Sound output · " + Audio.label(Audio.sink)
                                 anchors.verticalCenter: parent.verticalCenter; onClicked: cc.page = "sound" }
                }
                PSlider { width: parent.width; icon: "sun"; value: Brightness.value; visible: Brightness.available
                          onMoved: v => Brightness.set(v) }
            }
        }

        Rectangle {
            visible: Media.active
            width: parent.width; height: 140; radius: Theme.radius
            color: Theme.bg2; border.width: 1; border.color: Theme.line
            MediaCard { anchors { fill: parent; margins: 12 } }
        }

        Item {
            width: parent.width; height: 22
            PText { text: Notifs.count ? "Notifications · " + Notifs.count : "No notifications"; color: Theme.muted; font.pixelSize: Theme.textS }
            PText { anchors.right: parent.right; visible: Notifs.count > 0; text: "Clear all"; color: Theme.accent; font.pixelSize: Theme.textS
                    MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Notifs.clear() } }
        }
        ListView {
            id: nlist
            width: parent.width
            height: Math.min(contentHeight, 240)
            visible: Notifs.count > 0
            clip: true; spacing: 6
            model: Notifs.list.slice().reverse()
            delegate: NotifCard { required property var modelData; width: nlist.width; n: modelData; compact: true }
            add: Transition { NumberAnimation { property: "opacity"; from: 0; to: 1; duration: Theme.normal } }
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
        }
    }

    // Sound: pick the output and the microphone, and each playing app's volume
    Column {
        id: sound
        width: parent.width
        spacing: 8
        visible: cc.page === "sound"
        Row {
            spacing: 8
            IconButton { icon: "chevron-left"; onClicked: cc.page = "main" }
            PText { text: "Sound"; font.pixelSize: Theme.textL; font.bold: true; height: 36 }
        }
        PText { text: "Output"; color: Theme.muted; font.pixelSize: Theme.textS }
        // every port of every card (auxo-audio); the plain PipeWire list if that isn't available
        Repeater {
            model: Audio.outChoices
            DeviceRow { required property var modelData; text: modelData.label; current: modelData.current
                        icon: modelData.type === "Headphones" || /headphone|headset|buds|wh-|airpods/i.test(modelData.label) ? "headphone" : "volume-2"
                        onPicked: Audio.useChoice(modelData, false) }
        }
        Repeater {
            model: Audio.outChoices.length ? [] : Audio.outputs
            DeviceRow { required property var modelData; text: Audio.label(modelData); icon: "volume-2"
                        current: Audio.sink === modelData; onPicked: Audio.setOutput(modelData) }
        }
        PText { visible: !Audio.outChoices.length && Audio.outputs.length === 0; text: "No speakers or headphones found"; color: Theme.muted }
        PText { text: "Input"; color: Theme.muted; font.pixelSize: Theme.textS; topPadding: 4 }
        Repeater {
            model: Audio.inChoices
            DeviceRow { required property var modelData; text: modelData.label; current: modelData.current; icon: "mic"
                        onPicked: Audio.useChoice(modelData, true) }
        }
        Repeater {
            model: Audio.inChoices.length ? [] : Audio.inputs
            DeviceRow { required property var modelData; text: Audio.label(modelData); icon: "mic"
                        current: Audio.source === modelData; onPicked: Audio.setInput(modelData) }
        }
        PText { visible: !Audio.inChoices.length && Audio.inputs.length === 0; text: "No microphone found"; color: Theme.muted }
        PText { visible: Audio.streams.length > 0; text: "Apps"; color: Theme.muted; font.pixelSize: Theme.textS; topPadding: 4 }
        Repeater {
            model: Audio.streams
            Column {
                required property var modelData
                width: sound.width; spacing: 2
                PText { text: Audio.label(modelData); font.pixelSize: Theme.textS; elide: Text.ElideRight; width: parent.width }
                PSlider { width: parent.width; icon: modelData.audio && modelData.audio.muted ? "volume-x" : "volume-2"
                          value: modelData.audio ? modelData.audio.volume : 0
                          onMoved: v => Audio.setStreamVolume(modelData, v)
                          onIconClicked: if (modelData.audio) modelData.audio.muted = !modelData.audio.muted }
            }
        }
        PText { text: "More in the Sound app (right-click the speaker)"; color: Theme.muted; font.pixelSize: Theme.textS; topPadding: 4
                MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor
                            onClicked: Quickshell.execDetached(["sh", "-c", "auxo-sound || pavucontrol"]) } }
    }

    component DeviceRow: Rectangle {
        id: dr
        property string text
        property string icon
        property bool current
        signal picked()
        width: sound.width; height: 40; radius: Theme.radius
        color: current ? Theme.alpha(Theme.accent, 0.18) : drm.containsMouse ? Theme.bg3 : Theme.bg2
        border.width: 1; border.color: current ? Theme.accent : Theme.line
        Row {
            anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
            spacing: 10
            Icon { name: dr.icon; size: 16; color: dr.current ? Theme.accent : Theme.fg }
            PText { text: dr.text; width: sound.width - 70; elide: Text.ElideRight }
            Icon { name: "check"; size: 14; visible: dr.current; color: Theme.accent }
        }
        MouseArea { id: drm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: dr.picked() }
    }

    // Wi-Fi networks
    Column {
        id: wifi
        width: parent.width
        spacing: 8
        visible: cc.page === "wifi"
        Row {
            spacing: 8
            IconButton { icon: "chevron-left"; onClicked: cc.page = "main" }
            PText { text: "Wi-Fi"; font.pixelSize: Theme.textL; font.bold: true; height: 36 }
        }
        Repeater {
            model: Net.networks
            Rectangle {
                required property var modelData
                width: wifi.width; height: 40; radius: Theme.radius
                color: modelData.active ? Theme.alpha(Theme.accent, 0.18) : wm.containsMouse ? Theme.bg3 : Theme.bg2
                border.width: 1; border.color: modelData.active ? Theme.accent : Theme.line
                Row {
                    anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
spacing: 10
                    Icon { name: "wifi"; size: 16; opacity: 0.4 + modelData.signal / 160 }
                    PText { text: modelData.ssid; width: wifi.width - 110 }
                    Icon { name: "lock"; size: 14; visible: modelData.secure; color: Theme.muted }
                }
                MouseArea { id: wm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: Net.connect(modelData.ssid) }
            }
        }
        PText { visible: Net.networks.length === 0; text: "Looking for networks…"; color: Theme.muted }
    }
}
