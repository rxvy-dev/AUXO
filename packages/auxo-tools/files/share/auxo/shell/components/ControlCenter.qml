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

        // header: you, the date, and the four big actions
        Item {
            width: parent.width; height: 52
            SystemClock { id: clk; precision: SystemClock.Minutes }
            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 12
                Avatar { size: 44; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 1
                    PText { text: User.name; font.pixelSize: Theme.textL; font.weight: Font.DemiBold }
                    PText { text: Qt.formatDateTime(clk.date, "dddd d MMMM") + " · up " + User.uptime
                                  + (Sys.hasBattery ? " · " + Sys.batteryPct + "%" : "")
                            color: Theme.muted; font.pixelSize: Theme.textS }
                }
            }
            Row {
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                spacing: 6
                RoundButton { icon: "camera"; tip: "Screenshot"; onClicked: { Shell.closeAll(); Shell.screenshot = true } }
                RoundButton { icon: "image"; tip: "Wallpaper"; onClicked: { Shell.closeAll(); Shell.wallpapers = true } }
                RoundButton { icon: "settings-cog"; tip: "Settings"; onClicked: { Shell.closeAll(); Quickshell.execDetached(["auxo-settings"]) } }
                RoundButton { icon: "power"; tip: "Power"; onClicked: { Shell.closeAll(); Shell.power = true } }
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
            Tile { width: parent.w; icon: Notifs.dnd ? "bell-off" : "bell"; title: "Quiet"
                   sub: Notifs.dnd ? "No pop-ups" : "Off"; on: Notifs.dnd; onToggled: Notifs.dnd = !Notifs.dnd }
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

        Column {
            width: parent.width
            spacing: 8
            Row {
                width: parent.width; spacing: 8
                BigSlider { width: parent.width - 54; icon: Audio.icon; value: Audio.muted ? 0 : Audio.volume
                            onMoved: v => Audio.setVolume(v); onIconClicked: Audio.toggleMute() }
                // speakers, headphones, microphone and app volumes
                RoundButton { size: 46; icon: "chevron-right"; tip: "Sound output · " + Audio.label(Audio.sink)
                              onClicked: cc.page = "sound" }
            }
            BigSlider { width: parent.width - 54; icon: "sun"; value: Brightness.value; visible: Brightness.available
                        onMoved: v => Brightness.set(v) }
        }

        Rectangle {
            visible: Media.active
            width: parent.width; height: 140; radius: Theme.radius
            color: Theme.bg2; border.width: 1; border.color: Theme.line
            MediaCard { anchors { fill: parent; margins: 12 } }
        }

        Item {
            width: parent.width; height: 28
            Row {
                anchors.verticalCenter: parent.verticalCenter
                spacing: 8
                PText { text: "Notifications"; font.pixelSize: Theme.text; font.weight: Font.DemiBold; anchors.verticalCenter: parent.verticalCenter }
                Rectangle { visible: Notifs.count > 0; anchors.verticalCenter: parent.verticalCenter
                            height: 20; width: Math.max(20, cnt.implicitWidth + 12); radius: Theme.pixel ? 0 : 10; color: Theme.accent
                            PText { id: cnt; anchors.centerIn: parent; text: Notifs.count; font.pixelSize: Theme.textS - 1; color: Theme.accentFg } }
            }
            Rectangle {
                visible: Notifs.count > 0
                anchors { right: parent.right; verticalCenter: parent.verticalCenter }
                height: 26; width: clr.implicitWidth + 20; radius: Theme.pixel ? 0 : 13
                color: clm.containsMouse ? Theme.hover : Theme.alpha(Theme.fg, 0.06)
                PText { id: clr; anchors.centerIn: parent; text: "Clear all"; font.pixelSize: Theme.textS }
                MouseArea { id: clm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: Notifs.clear() }
            }
        }
        Item {   // nothing new
            visible: Notifs.count === 0
            width: parent.width; height: 74
            Column {
                anchors.centerIn: parent
                spacing: 6
                Icon { anchors.horizontalCenter: parent.horizontalCenter; name: "bell"; size: 22; color: Theme.alpha(Theme.fg, 0.35) }
                PText { anchors.horizontalCenter: parent.horizontalCenter; text: "You're all caught up"; color: Theme.muted; font.pixelSize: Theme.textS }
            }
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

    // a round icon button with a soft background (quick settings' header)
    component RoundButton: Rectangle {
        id: rb
        property string icon
        property string tip
        property int size: 38
        signal clicked()
        width: size; height: size; radius: Theme.pixel ? 0 : size / 2
        color: rbm.containsMouse ? Theme.alpha(Theme.fg, 0.14) : Theme.alpha(Theme.fg, Theme.pixel ? 0 : 0.07)
        border.width: Theme.pixel ? Theme.stroke : 0; border.color: Theme.line
        scale: rbm.pressed ? 0.92 : 1
        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
        Icon { anchors.centerIn: parent; name: rb.icon; size: 18 }
        MouseArea { id: rbm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: rb.clicked() }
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
