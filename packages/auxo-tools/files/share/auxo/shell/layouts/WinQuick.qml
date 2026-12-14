import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components
import qs.services

// The Windows layout's quick settings (network, sound, battery on the taskbar; Windows + A), like
// Windows 11's: toggle tiles with their name underneath (Wi-Fi and Bluetooth split: the arrow lists
// networks), brightness and volume, and the battery and Settings along the bottom.
PanelWindow {
    id: win
    screen: Shell.at || Config.mainScreens()[0] || null
    visible: Shell.control || card.opacity > 0
    anchors { right: true; bottom: true }
    margins { right: 12 - room; bottom: 12 - room }
    readonly property int room: 24                       // around the card, for its shadow
    implicitWidth: 360 + room * 2
    implicitHeight: card.height + room * 2
    exclusionMode: ExclusionMode.Normal                  // above the taskbar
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

    property string page: "main"                         // main, or the Wi-Fi / sound lists (ControlCenter's)
    property bool nightLight: false
    property string powerMode: "balanced"
    property bool airplane: false
    Process { id: nlCheck; command: ["pgrep", "-x", "gammastep"]; onExited: (code) => win.nightLight = code === 0 }
    Process { id: pmCheck; command: ["powerprofilesctl", "get"]
              stdout: StdioCollector { onStreamFinished: win.powerMode = text.trim() || "balanced" } }
    // airplane mode: every radio soft-blocked (and there is at least one)
    Process { id: apCheck; command: ["sh", "-c", "o=$(rfkill -rn -o SOFT 2>/dev/null); [ -n \"$o\" ] && ! printf '%s\\n' \"$o\" | grep -qv '^blocked' && echo on || echo off"]
              stdout: StdioCollector { onStreamFinished: win.airplane = text.trim() === "on" } }
    Connections {
        target: Shell
        function onControlChanged() {
            if (!Shell.control) return
            win.open(Shell.controlPage || "main")
            nlCheck.running = true; pmCheck.running = true; apCheck.running = true; Net.scanNetworks()
        }
    }
    function run(cmd) { Quickshell.execDetached(["sh", "-c", cmd]) }
    function open(p) { if (p !== "main") sub.page = p; win.page = p }

    SoftShadow { anchors.fill: card; radius: WinUI.radiusFlyout; opacity: card.opacity }
    Rectangle {
        id: card
        x: win.room
        y: win.room + (Shell.control ? 0 : 18)
        width: 360
        height: win.page === "main" ? main.implicitHeight : sub.implicitHeight + 40
        radius: WinUI.radiusFlyout
        color: WinUI.flyout
        border.width: 1; border.color: WinUI.strokeStrong
        clip: true
        opacity: Shell.control ? 1 : 0
        Behavior on opacity { NumberAnimation { duration: 140; easing.type: Easing.OutQuad } }
        Behavior on y { NumberAnimation { duration: 260; easing.type: Easing.OutCubic } }
        Behavior on height { NumberAnimation { duration: 200; easing.type: Easing.OutCubic } }
        focus: Shell.control
        Keys.onEscapePressed: Shell.control = false

        Column {
            id: main
            width: parent.width
            visible: win.page === "main"
            Item { width: 1; height: 20 }
            // the tiles: three to a row, each with its name underneath
            Grid {
                anchors.horizontalCenter: parent.horizontalCenter
                columns: 3; columnSpacing: 12; rowSpacing: 14
                QuickTile { icon: Net.kind === "ethernet" ? "computer" : "wifi"; on: Net.wifiOn || Net.kind === "ethernet"
                            label: Net.kind === "none" ? "Wi-Fi" : Net.label; split: true
                            onToggled: Net.setWifi(!Net.wifiOn); onMore: win.open("wifi") }
                QuickTile { icon: "bluetooth"; on: Bt.on; label: Bt.available ? (Bt.connected.length ? Bt.connected[0].name : "Bluetooth") : "Bluetooth"
                            split: true; enabled: Bt.available
                            onToggled: Bt.toggle(); onMore: win.run("blueman-manager || auxo-settings") }
                QuickTile { icon: "plane"; on: win.airplane; label: "Airplane mode"
                            onToggled: { win.run(win.airplane ? "rfkill unblock all" : "rfkill block all"); win.airplane = !win.airplane } }
                QuickTile { icon: "leaf"; on: win.powerMode === "power-saver"; label: "Energy saver"
                            onToggled: { win.powerMode = win.powerMode === "power-saver" ? "balanced" : "power-saver"
                                         Quickshell.execDetached(["powerprofilesctl", "set", win.powerMode]) } }
                QuickTile { icon: "moon"; on: win.nightLight; label: "Night light"
                            onToggled: { win.run(win.nightLight ? "pkill -x gammastep" : "setsid gammastep -O 3800 >/dev/null 2>&1 &"); win.nightLight = !win.nightLight } }
                QuickTile { icon: Notifs.dnd ? "bell-off" : "bell"; on: Notifs.dnd; label: "Do not disturb"
                            onToggled: Notifs.dnd = !Notifs.dnd }
            }
            Item { width: 1; height: 22 }
            // brightness, then volume (the speaker mutes; the arrow picks the output)
            Column {
                width: parent.width - 40; anchors.horizontalCenter: parent.horizontalCenter; spacing: 6
                SliderRow { visible: Brightness.available; icon: "sun"; value: Brightness.value; onMoved: v => Brightness.set(v) }
                SliderRow { icon: Audio.icon; value: Audio.muted ? 0 : Audio.volume; iconButton: true; more: true
                            onMoved: v => Audio.setVolume(v); onIconClicked: Audio.toggleMute(); onMoreClicked: win.open("sound") }
            }
            Item { width: 1; height: 18 }
            // the strip along the bottom: the battery, and Settings
            Rectangle {
                width: parent.width; height: 48
                color: WinUI.footer
                Rectangle { anchors { top: parent.top; left: parent.left; right: parent.right }
                            height: 1; color: WinUI.divider }
                Row {
                    anchors { left: parent.left; leftMargin: 20; verticalCenter: parent.verticalCenter }
                    spacing: 8; visible: Sys.hasBattery
                    Icon { name: Sys.batteryIcon; size: 16; color: WinUI.text; anchors.verticalCenter: parent.verticalCenter }
                    Text { text: Sys.batteryPct + "%" + (Sys.charging ? " · charging" : ""); color: WinUI.text
                           font { family: WinUI.font; pixelSize: WinUI.caption } anchors.verticalCenter: parent.verticalCenter }
                }
                FooterButton { anchors { right: parent.right; rightMargin: 10; verticalCenter: parent.verticalCenter }
                               icon: "settings-cog"; onClicked: { Shell.closeAll(); Quickshell.execDetached(["auxo-settings"]) } }
                FooterButton { anchors { right: parent.right; rightMargin: 52; verticalCenter: parent.verticalCenter }
                               icon: "power"; onClicked: { Shell.closeAll(); Shell.power = true } }
            }
        }

        // the Wi-Fi and sound lists: Auxo's own pages, inside the flyout
        ControlCenter {
            id: sub
            visible: win.page !== "main"
            anchors { left: parent.left; right: parent.right; top: parent.top; margins: 20 }
            onPageChanged: if (page === "main") win.page = "main"
        }
    }

    // ── Windows 11's controls ──
    // a quick-settings tile: the button (accent when on), its name underneath; split ones have an arrow
    component QuickTile: Column {
        id: qt
        property string icon: "frame"
        property string label: ""
        property bool on: false
        property bool split: false
        signal toggled()
        signal more()
        width: 96; spacing: 8
        opacity: enabled ? 1 : 0.45
        Rectangle {
            width: 96; height: 48; radius: WinUI.radius
            color: qt.on ? WinUI.accent : WinUI.control
            border.width: qt.on ? 0 : 1; border.color: WinUI.stroke
            Rectangle {     // hover and press, over either colour
                anchors.fill: parent; radius: parent.radius
                color: (mainArea.pressed || moreArea.pressed) ? Qt.rgba(0, 0, 0, 0.12)
                       : (mainArea.containsMouse || moreArea.containsMouse) ? Qt.rgba(1, 1, 1, 0.06) : "transparent"
            }
            Icon { x: (qt.split ? 56 : 96) / 2 - width / 2; anchors.verticalCenter: parent.verticalCenter
                   name: qt.icon; size: 18; color: qt.on ? WinUI.onAccent : WinUI.text }
            Rectangle { visible: qt.split; x: 56; width: 1; height: 24; anchors.verticalCenter: parent.verticalCenter
                        color: qt.on ? Qt.rgba(0, 0, 0, 0.18) : WinUI.divider }
            Icon { visible: qt.split; x: 56 + 20 - width / 2; anchors.verticalCenter: parent.verticalCenter
                   name: "chevron-right"; size: 14; color: qt.on ? WinUI.onAccent : WinUI.text }
            MouseArea { id: mainArea; width: qt.split ? 56 : parent.width; height: parent.height; hoverEnabled: true
                        enabled: qt.enabled; onClicked: qt.toggled() }
            MouseArea { id: moreArea; x: 56; width: 40; height: parent.height; hoverEnabled: true
                        visible: qt.split; enabled: qt.enabled; onClicked: qt.more() }
        }
        Text {
            width: 96; horizontalAlignment: Text.AlignHCenter
            text: qt.label; color: WinUI.text; elide: Text.ElideRight
            font { family: WinUI.font; pixelSize: WinUI.caption }
        }
    }

    // a Windows 11 slider: a thin track, the accent part, and a round thumb with an accent dot
    component SliderRow: Item {
        id: sr
        property string icon: "sun"
        property real value: 0
        property bool iconButton: false
        property bool more: false
        signal moved(real v)
        signal iconClicked()
        signal moreClicked()
        width: parent ? parent.width : 320; height: 40
        Rectangle {
            id: ib
            width: 36; height: 36; radius: WinUI.radius; anchors.verticalCenter: parent.verticalCenter
            color: sr.iconButton && ibm.containsMouse ? WinUI.subtleHover : "transparent"
            Icon { anchors.centerIn: parent; name: sr.icon; size: 18; color: WinUI.text }
            MouseArea { id: ibm; anchors.fill: parent; hoverEnabled: true; enabled: sr.iconButton; onClicked: sr.iconClicked() }
        }
        Item {
            id: track
            anchors { left: ib.right; leftMargin: 8; right: sr.more ? mb.left : parent.right; rightMargin: sr.more ? 8 : 10
                      verticalCenter: parent.verticalCenter }
            height: 24
            readonly property real v: Math.max(0, Math.min(1, sr.value))
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width; height: 4; radius: 2; color: WinUI.track }
            Rectangle { anchors.verticalCenter: parent.verticalCenter; width: parent.width * track.v; height: 4; radius: 2; color: WinUI.accent }
            Rectangle {
                x: parent.width * track.v - width / 2; anchors.verticalCenter: parent.verticalCenter
                width: 20; height: 20; radius: 10; color: "#454545"; border.width: 1; border.color: WinUI.strokeStrong
                Rectangle { anchors.centerIn: parent; radius: width / 2; color: WinUI.accent
                            width: drag.pressed ? 10 : drag.containsMouse ? 14 : 12; height: width
                            Behavior on width { NumberAnimation { duration: 100 } } }
            }
            MouseArea {
                id: drag
                anchors { fill: parent; leftMargin: -8; rightMargin: -8 }
                hoverEnabled: true
                function at(x) { return Math.max(0, Math.min(1, (x - 8) / track.width)) }
                onPressed: e => sr.moved(at(e.x))
                onPositionChanged: e => { if (pressed) sr.moved(at(e.x)) }
                onWheel: w => sr.moved(Math.max(0, Math.min(1, track.v + (w.angleDelta.y > 0 ? 0.05 : -0.05))))
            }
        }
        Rectangle {
            id: mb
            visible: sr.more
            width: 36; height: 36; radius: WinUI.radius; anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            color: mbm.containsMouse ? WinUI.subtleHover : "transparent"
            Icon { anchors.centerIn: parent; name: "chevron-right"; size: 14; color: WinUI.text }
            MouseArea { id: mbm; anchors.fill: parent; hoverEnabled: true; onClicked: sr.moreClicked() }
        }
    }

    component FooterButton: Rectangle {
        id: fb
        property string icon: "settings-cog"
        signal clicked()
        width: 36; height: 36; radius: WinUI.radius
        color: fbm.pressed ? WinUI.subtleDown : fbm.containsMouse ? WinUI.subtleHover : "transparent"
        Icon { anchors.centerIn: parent; name: fb.icon; size: 16; color: WinUI.text }
        MouseArea { id: fbm; anchors.fill: parent; hoverEnabled: true; onClicked: fb.clicked() }
    }
}
