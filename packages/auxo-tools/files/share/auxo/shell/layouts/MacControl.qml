import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components
import qs.services

// The Mac layout's Control Center (the switches in the menu bar), like macOS's: rounded modules on
// frosted glass. Wi-Fi, Bluetooth and the microphone together; Focus; two small ones (Night Shift, a
// screenshot); Display and Sound sliders; and what's playing.
PanelWindow {
    id: win
    screen: Shell.at || Config.mainScreens()[0] || null
    visible: Shell.control || card.opacity > 0
    anchors { right: true; top: true }
    margins { right: 8 - room; top: 4 - room }
    readonly property int room: 24
    implicitWidth: 320 + room * 2
    implicitHeight: card.height + room * 2
    exclusionMode: ExclusionMode.Normal              // under the menu bar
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

    // macOS's Control Center, in Liquid Glass
    readonly property color offCircle: Qt.rgba(1, 1, 1, 0.16)
    readonly property color text: "#ffffff"
    readonly property color text2: Qt.rgba(1, 1, 1, 0.62)
    readonly property color on: Theme.accent
    readonly property int r: 18

    property string page: "main"
    property bool nightLight: false
    Process { id: nlCheck; command: ["pgrep", "-x", "gammastep"]; onExited: (code) => win.nightLight = code === 0 }
    Connections {
        target: Shell
        function onControlChanged() {
            if (!Shell.control) return
            win.open(Shell.controlPage || "main")
            nlCheck.running = true; Net.scanNetworks()
        }
    }
    function open(p) { if (p !== "main") sub.page = p; win.page = p }
    function run(cmd) { Quickshell.execDetached(["sh", "-c", cmd]) }

    SoftShadow { anchors.fill: card; radius: card.radius; opacity: card.opacity }
    Item {
        id: card
        x: win.room; y: win.room
        width: 320
        height: win.page === "main" ? grid.implicitHeight + 20 : sub.implicitHeight + 32
        readonly property real radius: 26
        clip: true
        // Liquid Glass: the panel, and each module a lighter pane of glass on it
        Glass { anchors.fill: parent; radius: card.radius }
        opacity: Shell.control ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 120; easing.type: Easing.OutQuad } }
        Behavior on height { NumberAnimation { duration: 220; easing.type: Easing.OutCubic } }
        focus: Shell.control
        Keys.onEscapePressed: Shell.control = false

        Column {
            id: grid
            visible: win.page === "main"
            x: 10; y: 10; width: 300; spacing: 10
            Row {
                spacing: 10
                // Wi-Fi, Bluetooth, the microphone
                Module {
                    width: 145; height: 145
                    Column {
                        anchors { fill: parent; margins: 11 }
                        spacing: 9
                        Toggle { icon: "wifi"; title: "Wi‑Fi"; sub: Net.kind === "ethernet" ? "Ethernet" : Net.wifiOn ? (Net.kind === "wifi" ? Net.name : "Not Connected") : "Off"
                                 on: Net.wifiOn; onToggled: Net.setWifi(!Net.wifiOn); onMore: win.open("wifi") }
                        Toggle { icon: "bluetooth"; title: "Bluetooth"; sub: Bt.available ? (Bt.on ? (Bt.connected.length ? Bt.connected[0].name : "On") : "Off") : "Unavailable"
                                 on: Bt.on; onToggled: Bt.toggle(); onMore: win.run("blueman-manager || auxo-settings") }
                        Toggle { icon: Audio.micMuted ? "mic-off" : "mic"; title: "Microphone"; sub: Audio.micMuted ? "Muted" : "On"
                                 on: !Audio.micMuted; onToggled: Audio.toggleMic() }
                    }
                }
                Column {
                    spacing: 10
                    // Focus (Do Not Disturb)
                    Module {
                        width: 145; height: 67
                        clickable: true; onClicked: Notifs.dnd = !Notifs.dnd
                        Row {
                            anchors { left: parent.left; leftMargin: 11; verticalCenter: parent.verticalCenter }
                            spacing: 9
                            Circle { icon: "moon"; on: Notifs.dnd; onColor: "#5e5ce6" }
                            Column { anchors.verticalCenter: parent.verticalCenter
                                     MText { text: "Focus"; bold: true }
                                     MText { text: Notifs.dnd ? "Do Not Disturb" : "Off"; small: true } }
                        }
                    }
                    Row {
                        spacing: 10
                        Small { icon: "sun"; label: "Night Shift"; on: win.nightLight
                                onClicked: { win.run(win.nightLight ? "pkill -x gammastep" : "setsid gammastep -O 3800 >/dev/null 2>&1 &"); win.nightLight = !win.nightLight } }
                        Small { icon: "camera"; label: "Screenshot"; onClicked: { Shell.closeAll(); Shell.screenshot = true } }
                    }
                }
            }
            // Display
            Module {
                visible: Brightness.available
                width: 300; height: 62
                Column { anchors { fill: parent; margins: 11 } spacing: 7
                         MText { text: "Display"; bold: true }
                         Bar { width: parent.width; icon: "sun"; value: Brightness.value; onMoved: v => Brightness.set(v) } }
            }
            // Sound
            Module {
                width: 300; height: 62
                Column { anchors { fill: parent; margins: 11 } spacing: 7
                         MText { text: "Sound"; bold: true }
                         Row { spacing: 8; width: parent.width
                               Bar { width: parent.width - 30; icon: Audio.icon; value: Audio.muted ? 0 : Audio.volume
                                     onMoved: v => Audio.setVolume(v); onIconClicked: Audio.toggleMute() }
                               Rectangle { width: 22; height: 22; radius: 11; anchors.verticalCenter: parent.verticalCenter
                                           color: om.containsMouse ? Qt.rgba(1, 1, 1, 0.14) : "transparent"
                                           Icon { anchors.centerIn: parent; name: "cast"; size: 14; color: win.text }
                                           MouseArea { id: om; anchors.fill: parent; hoverEnabled: true; onClicked: win.open("sound") } } } }
            }
            // Now Playing
            Module {
                visible: Media.active
                width: 300; height: 66
                Row {
                    anchors { left: parent.left; leftMargin: 11; verticalCenter: parent.verticalCenter }
                    spacing: 10
                    Rectangle { width: 44; height: 44; radius: 8; color: Qt.rgba(1, 1, 1, 0.1); clip: true
                                Image { anchors.fill: parent; source: Media.art; fillMode: Image.PreserveAspectCrop; asynchronous: true }
                                Icon { visible: Media.art === ""; anchors.centerIn: parent; name: "music"; size: 18; color: win.text2 } }
                    Column { anchors.verticalCenter: parent.verticalCenter; width: 150
                             MText { text: Media.title; bold: true; width: parent.width }
                             MText { text: Media.artist; small: true; width: parent.width } }
                }
                Row {
                    anchors { right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    spacing: 6
                    Repeater {
                        model: [{ i: Media.playing ? "pause-solid" : "play", f: () => Media.toggle() }, { i: "skip-forward", f: () => Media.next() }]
                        Rectangle { required property var modelData
                                    width: 28; height: 28; radius: 14; color: pm.containsMouse ? Qt.rgba(1, 1, 1, 0.12) : "transparent"
                                    Icon { anchors.centerIn: parent; name: parent.modelData.i; size: 16; color: win.text }
                                    MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; onClicked: parent.modelData.f() } }
                    }
                }
            }
        }

        // Wi-Fi networks and sound outputs: Auxo's own lists, inside the panel
        ControlCenter {
            id: sub
            visible: win.page !== "main"
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 16 }
            onPageChanged: if (page === "main") win.page = "main"
        }
    }

    // ── macOS's controls ──
    component Module: Item {
        id: m
        property bool clickable: false
        signal clicked()
        Glass { anchors.fill: parent; radius: win.r; inner: true }
        Rectangle { anchors.fill: parent; radius: win.r; color: Qt.rgba(1, 1, 1, 0.08); visible: m.clickable && mm.pressed }
        MouseArea { id: mm; anchors.fill: parent; enabled: m.clickable; onClicked: m.clicked() }
    }
    component MText: Text {
        property bool bold: false
        property bool small: false
        color: small ? win.text2 : win.text
        elide: Text.ElideRight
        font { family: Theme.font; pixelSize: small ? 11 : 13; weight: bold ? Font.DemiBold : Font.Normal }
    }
    component Circle: Rectangle {
        id: c
        property string icon: "wifi"
        property bool on: false
        property color onColor: win.on
        width: 28; height: 28; radius: 14
        color: on ? onColor : win.offCircle
        Behavior on color { ColorAnimation { duration: 120 } }
        Icon { anchors.centerIn: parent; name: c.icon; size: 15; color: "#ffffff" }
    }
    // a row in the big module: the round switch, then the name and its state (click the words for more)
    component Toggle: Item {
        id: t
        property string icon: "wifi"
        property string title: ""
        property string sub: ""
        property bool on: false
        signal toggled()
        signal more()
        width: parent ? parent.width : 120; height: 36
        Circle { id: tc; anchors.verticalCenter: parent.verticalCenter; icon: t.icon; on: t.on
                 MouseArea { anchors.fill: parent; onClicked: t.toggled() } }
        Column {
            anchors { left: tc.right; leftMargin: 9; right: parent.right; verticalCenter: parent.verticalCenter }
            MText { text: t.title; bold: true; width: parent.width }
            MText { text: t.sub; small: true; width: parent.width }
            MouseArea { anchors.fill: parent; onClicked: t.more() }
        }
    }
    // a small square module: an icon, its name underneath
    component Small: Item {
        id: s
        property string icon: "sun"
        property string label: ""
        property bool on: false
        signal clicked()
        width: 67; height: 67
        Glass { anchors.fill: parent; radius: win.r; inner: true }
        Rectangle { anchors.fill: parent; radius: win.r; color: Qt.rgba(1, 1, 1, 0.08); visible: sm.pressed }
        Column {
            anchors.centerIn: parent; spacing: 5
            Circle { anchors.horizontalCenter: parent.horizontalCenter; icon: s.icon; on: s.on; onColor: "#ff9f0a" }
            MText { anchors.horizontalCenter: parent.horizontalCenter; text: s.label; small: true; font.pixelSize: 10 }
        }
        MouseArea { id: sm; anchors.fill: parent; onClicked: s.clicked() }
    }
    // macOS's slider: a white pill that fills from the left, the icon inside it, and a round knob
    component Bar: Item {
        id: b
        property string icon: "sun"
        property real value: 0
        signal moved(real v)
        signal iconClicked()
        height: 22
        readonly property real v: Math.max(0, Math.min(1, value))
        Rectangle { anchors.fill: parent; radius: height / 2; color: Qt.rgba(1, 1, 1, 0.16) }
        Rectangle {
            width: Math.max(parent.height, parent.width * b.v); height: parent.height; radius: height / 2
            color: Qt.rgba(1, 1, 1, 0.92)
        }
        Rectangle {     // the knob
            x: Math.max(0, Math.min(parent.width - width, parent.width * b.v - width / 2)); width: parent.height; height: parent.height
            radius: height / 2; color: "#ffffff"; border.width: 1; border.color: Qt.rgba(0, 0, 0, 0.12)
        }
        Icon { x: 5; anchors.verticalCenter: parent.verticalCenter; name: b.icon; size: 13; color: Qt.rgba(0, 0, 0, 0.6) }
        MouseArea {
            anchors.fill: parent
            function at(x) { return Math.max(0, Math.min(1, x / width)) }
            onPressed: e => { if (e.x < 22) b.iconClicked(); else b.moved(at(e.x)) }
            onPositionChanged: e => { if (pressed && e.x >= 22) b.moved(at(e.x)) }
            onWheel: w => b.moved(Math.max(0, Math.min(1, b.v + (w.angleDelta.y > 0 ? 0.05 : -0.05))))
        }
    }
}
