import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import qs
import qs.components
import qs.services

// The Auxo island: a floating pill at the top of the screen that changes shape for what's going on:
// the time and status, now playing, volume/brightness, a new notification, and the control center.
PanelWindow {
    id: win
    required property var modelData
    screen: modelData

    anchors.top: true
    implicitWidth: 760
    implicitHeight: 720
    color: "transparent"
    exclusiveZone: 50
    WlrLayershell.namespace: "auxo-island"
    WlrLayershell.layer: WlrLayer.Top
    WlrLayershell.keyboardFocus: Shell.control ? WlrKeyboardFocus.OnDemand : WlrKeyboardFocus.None
    mask: Region { item: pill }

    // idle | media | osd | notif | control
    property string mode: Shell.control ? "control" : flashMode !== "" ? flashMode : hoverMedia ? "media" : "idle"
    property string flashMode: ""
    property bool hoverMedia: false
    property string osdKind: "volume"
    property var notif: null
    property var queue: []

    Timer { id: transientTimer; onTriggered: { win.flashMode = ""; win.nextNotif() } }
    function flash(kind, ms) { flashMode = kind; transientTimer.interval = ms; transientTimer.restart() }
    function nextNotif() {
        if (queue.length && flashMode === "") { notif = queue[0]; queue = queue.slice(1); flash("notif", 5200) }
    }
    Connections { target: Audio; function onChanged() { if (!Shell.control) { win.osdKind = "volume"; win.flash("osd", 1600) } } }
    Connections { target: Brightness; function onChanged() { if (!Shell.control) { win.osdKind = "brightness"; win.flash("osd", 1600) } } }
    Connections { target: Shell; function onOsd(kind) { win.osdKind = kind; win.flash("osd", 1600) } }
    Connections {
        target: Notifs
        function onArrived(n) {
            if (Shell.control) return
            win.queue = win.queue.concat([n])
            if (win.flashMode === "" || win.flashMode === "osd") { win.flashMode = ""; win.nextNotif() }
        }
    }

    readonly property var sizes: ({
        idle: [Media.playing ? 500 : 410, 38], media: [470, 150], osd: [330, 50],
        notif: [500, Math.max(92, notifCard.implicitHeight + 20)], control: [560, Math.min(700, control.implicitHeight + 32)]
    })

    // its shadow: soft (or the pixel look's hard one)
    SoftShadow {
        x: pill.x; y: pill.y; width: pill.width; height: pill.height
        radius: pill.radius; strength: 1.2; spread: 14; drop: 6
    }

    Rectangle {
        id: pill
        anchors.horizontalCenter: parent.horizontalCenter
        y: 8
        width: win.sizes[win.mode][0]
        height: win.sizes[win.mode][1]
        // a pill when it's small, a rounded card when it opens up
        radius: Theme.pixel ? 0 : (win.mode === "idle" || win.mode === "osd" ? height / 2 : 24)
        color: Theme.pixel ? "#000000" : Qt.rgba(0.02, 0.02, 0.03, Theme.blur ? 0.9 : 0.97)
        border.width: Theme.stroke
        border.color: Theme.panelLine
        clip: true
        Behavior on width { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on height { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on radius { NumberAnimation { duration: Theme.normal } }
        Behavior on border.color { ColorAnimation { duration: Theme.normal } }

        HoverHandler { id: hover }
        WheelHandler {
            enabled: win.mode === "idle" || win.mode === "osd"
            onWheel: e => Audio.setVolume(Audio.volume + (e.angleDelta.y > 0 ? 0.05 : -0.05))
        }

        // ── idle: time · now playing · status
        Item {
            id: idle
            anchors.fill: parent
            opacity: win.mode === "idle" ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Theme.fade } }
            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleControl("main", win.screen) }
            // the launch button: the real Auxo mark (Super does the same)
            AuxoLogo {
                id: launchLogo
                width: 18; height: 18
                anchors { left: parent.left; leftMargin: Theme.pixel ? 14 : 18; verticalCenter: parent.verticalCenter }
                MouseArea { id: lm; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleLauncher("", win.screen) }
            }
            Clock { anchors { left: launchLogo.right; leftMargin: 10; verticalCenter: parent.verticalCenter } }
            Row {
                id: np
                visible: Media.active
                anchors.centerIn: parent
                spacing: 8
                Rectangle {
                    width: 22; height: 22; radius: Theme.pixel ? 0 : 6; color: Theme.bg3; clip: true
                    anchors.verticalCenter: parent.verticalCenter
                    Image { anchors.fill: parent; source: Media.art; fillMode: Image.PreserveAspectCrop; smooth: false }
                }
                PText { text: Media.title; width: Math.min(implicitWidth, 120); font.pixelSize: Theme.textS + 1 }
                Equalizer { playing: Media.playing; anchors.verticalCenter: parent.verticalCenter }
                HoverHandler { onHoveredChanged: if (hovered) { win.hoverMedia = true; leaveMedia.stop() } }
            }
            StatusIcons { anchors { right: parent.right; rightMargin: Theme.pixel ? 16 : 20; verticalCenter: parent.verticalCenter } }
        }

        // ── now playing, big
        Item {
            anchors { fill: parent; margins: 16 }
opacity: win.mode === "media" ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
            HoverHandler { onHoveredChanged: if (!hovered) leaveMedia.restart(); else leaveMedia.stop() }
            MediaCard { anchors.fill: parent }
        }
        Timer { id: leaveMedia; interval: 700; onTriggered: win.hoverMedia = false }

        // ── volume / brightness
        Row {
            anchors { fill: parent; leftMargin: 18; rightMargin: 18 }
spacing: 12
            opacity: win.mode === "osd" ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Theme.fade } }
            Icon {
                anchors.verticalCenter: parent.verticalCenter; size: 22
                name: win.osdKind === "brightness" ? "sun" : win.osdKind === "mic" ? (Audio.micMuted ? "mic-off" : "mic") : Audio.icon
            }
            Rectangle {
                anchors.verticalCenter: parent.verticalCenter
                width: parent.width - 100; height: 8; radius: Theme.pixel ? 0 : 4; color: Theme.bg3
                Rectangle {
                    height: parent.height; radius: Theme.pixel ? 0 : 4
                    width: parent.width * Math.min(1, win.osdKind === "brightness" ? Brightness.value : Audio.muted ? 0 : Audio.volume)
                    Behavior on width { NumberAnimation { duration: Theme.fast } }
                    gradient: Gradient { orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: Theme.accent } GradientStop { position: 1; color: Theme.accent2 } }
                }
            }
            PText {
                anchors.verticalCenter: parent.verticalCenter; width: 44; horizontalAlignment: Text.AlignRight
                text: Math.round((win.osdKind === "brightness" ? Brightness.value : Audio.muted ? 0 : Audio.volume) * 100) + "%"
            }
        }

        // ── a new notification
        Item {
            anchors { fill: parent; margins: 10 }
opacity: win.mode === "notif" ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
            HoverHandler { onHoveredChanged: hovered ? transientTimer.stop() : transientTimer.restart() }
            NotifCard { id: notifCard; width: parent.width; n: win.notif; color: "transparent"; border.width: 0 }
        }

        // ── the control center
        Item {
            anchors { fill: parent; margins: 16 }
opacity: win.mode === "control" ? 1 : 0
            visible: opacity > 0
            Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
            ControlCenter { id: control; width: parent.width }
            Keys.onEscapePressed: Shell.control = false
            focus: win.mode === "control"
        }
    }

    // a click outside the island closes the control center (on Hyprland)
    HyprlandFocusGrab {
        id: grab
        property bool rearm: false
        windows: [win]
        active: Shell.control && !rearm
        onCleared: if (!Shell.grabCleared()) { rearm = true; Qt.callLater(() => grab.rearm = false) }
    }
}
