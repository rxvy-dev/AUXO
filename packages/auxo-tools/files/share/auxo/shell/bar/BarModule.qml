import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Hyprland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.island
import qs.services

// One piece of the bar. Which one is `kind`:
//   launcher · search · workspaces · window · clock · date · media · tray · status · notifications
//   · sysinfo · battery · axo · power · spacer
Item {
    id: m
    property string kind: ""
    property var barWindow: null
    readonly property int h: Config.barHeight - 10
    implicitWidth: loader.item ? loader.item.implicitWidth : 0
    implicitHeight: h
    visible: implicitWidth > 0

    Loader {
        id: loader
        anchors.verticalCenter: parent.verticalCenter
        sourceComponent: ({ launcher: launcherC, search: searchC, workspaces: workspacesC, window: windowC, clock: clockC,
                            date: dateC, media: mediaC, tray: trayC, status: statusC, notifications: notifC,
                            sysinfo: sysC, battery: batteryC, axo: axoC, power: powerC, spacer: spacerC })[m.kind] || null
    }

    // a rounded hover chip that every clickable module sits on
    component Chip: Rectangle {
        id: chip
        property alias hovered: ma.containsMouse
        property bool active: false
        default property alias inner: row.data
        signal clicked()
        signal rightClicked()
        signal wheel(int dy)
        implicitWidth: row.implicitWidth + 20
        implicitHeight: m.h
        radius: Theme.pixel ? 0 : height / 2
        color: active ? Theme.alpha(Theme.accent, 0.25) : ma.containsMouse ? Theme.hover : "transparent"
        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
        Row { id: row; anchors.centerIn: parent; spacing: 8 }
        MouseArea {
            id: ma; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: e => e.button === Qt.RightButton ? chip.rightClicked() : chip.clicked()
            onWheel: e => chip.wheel(e.angleDelta.y)
        }
    }

    Component {
        id: launcherC
        Chip {
            active: Shell.launcher
            onClicked: Shell.toggleLauncher()
            implicitWidth: m.h + 8
            AuxoLogo { width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component {
        id: searchC
        Chip {
            onClicked: Shell.toggleLauncher()
            color: hovered ? Theme.alpha(Theme.fg, 0.12) : Theme.alpha(Theme.fg, 0.06)
            implicitWidth: 200
            Icon { name: "search"; size: 15; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
            PText { text: "Search"; color: Theme.muted; font.pixelSize: Theme.textS; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component {
        id: workspacesC
        Row {
            spacing: 4
            visible: !!Quickshell.env("HYPRLAND_INSTANCE_SIGNATURE")
            readonly property var mine: Hyprland.workspaces.values.filter(w => w.id > 0 && (!m.barWindow || !w.monitor
                                         || w.monitor.name === m.barWindow.screen.name)).sort((a, b) => a.id - b.id)
            Repeater {
                model: parent.mine
                Rectangle {
                    required property var modelData
                    readonly property bool on: Hyprland.focusedWorkspace && Hyprland.focusedWorkspace.id === modelData.id
                    width: on ? 30 : 12; height: 12; radius: Theme.pixel ? 0 : 6
                    anchors.verticalCenter: parent.verticalCenter
                    color: on ? Theme.accent : wm.containsMouse ? Theme.fg : Theme.alpha(Theme.fg, 0.35)
                    Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
                    Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                    MouseArea { id: wm; anchors.fill: parent; anchors.margins: -4; hoverEnabled: true
                                cursorShape: Qt.PointingHandCursor
                                onClicked: Hyprland.dispatch("workspace " + modelData.id) }
                }
            }
        }
    }
    Component {
        id: windowC
        PText {
            readonly property var active: ToplevelManager.activeToplevel
            text: active ? (active.title || active.appId || "") : ""
            width: Math.min(implicitWidth, 340); font.pixelSize: Theme.textS + 1; color: Theme.fg
            font.weight: Font.Medium
        }
    }
    Component {
        id: clockC
        Chip {
            onClicked: Shell.toggleControl()
            SystemClock { id: clk; precision: Config.showSeconds ? SystemClock.Seconds : SystemClock.Minutes }
            PText { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Theme.text; font.weight: Font.DemiBold
                    text: Qt.formatDateTime(clk.date, (Config.twelveHour ? "h:mm" : "HH:mm") + (Config.showSeconds ? ":ss" : "") + (Config.twelveHour ? " ap" : "")) }
            PText { anchors.verticalCenter: parent.verticalCenter; font.pixelSize: Theme.textS; color: Theme.muted
                    text: Qt.formatDateTime(clk.date, "ddd d MMM") }
        }
    }
    Component {
        id: dateC
        PText {
            SystemClock { id: dclk; precision: SystemClock.Minutes }
            text: Qt.formatDateTime(dclk.date, "dddd d MMMM"); color: Theme.muted; font.pixelSize: Theme.textS
        }
    }
    Component {
        id: mediaC
        Chip {
            visible: Media.active
            implicitWidth: Media.active ? row2.implicitWidth + 20 : 0
            onClicked: Media.player && Media.player.togglePlaying()
            onRightClicked: Media.player && Media.player.next()
            Row {
                id: row2; spacing: 8; anchors.verticalCenter: parent.verticalCenter
                Rectangle { width: 20; height: 20; radius: Theme.pixel ? 0 : 5; color: Theme.bg3; clip: true
                            anchors.verticalCenter: parent.verticalCenter
                            Image { anchors.fill: parent; source: Media.art; fillMode: Image.PreserveAspectCrop } }
                PText { text: Media.title + (Media.artist ? "  ·  " + Media.artist : ""); width: Math.min(implicitWidth, 220)
                        font.pixelSize: Theme.textS; anchors.verticalCenter: parent.verticalCenter }
                Equalizer { playing: Media.playing; anchors.verticalCenter: parent.verticalCenter }
            }
        }
    }
    Component {
        id: trayC
        Row {
            spacing: 10
            Repeater {
                model: SystemTray.items
                Image {
                    required property var modelData
                    width: 17; height: 17; anchors.verticalCenter: parent.verticalCenter
                    source: modelData.icon; smooth: true
                    MouseArea { anchors.fill: parent; anchors.margins: -4; acceptedButtons: Qt.LeftButton | Qt.RightButton
                                cursorShape: Qt.PointingHandCursor
                                onClicked: e => e.button === Qt.RightButton && modelData.hasMenu && m.barWindow
                                           ? modelData.display(m.barWindow, mapToItem(null, 0, 0).x, Config.barHeight)
                                           : modelData.activate() }
                }
            }
        }
    }
    Component {
        id: statusC
        Chip {
            active: Shell.control
            onClicked: Shell.toggleControl()
            onWheel: dy => Audio.setVolume(Audio.volume + (dy > 0 ? 0.05 : -0.05))
            StatusIcons { anchors.verticalCenter: parent.verticalCenter; size: 16 }
        }
    }
    Component {
        id: notifC
        Chip {
            onClicked: Shell.toggleControl()
            onRightClicked: Notifs.dnd = !Notifs.dnd
            Icon { name: Notifs.dnd ? "bell-off" : "bell"; size: 16; anchors.verticalCenter: parent.verticalCenter
                   color: Notifs.dnd ? Theme.accent : Theme.fg }
            Rectangle {
                visible: Notifs.count > 0; anchors.verticalCenter: parent.verticalCenter
                width: Math.max(18, cnt.implicitWidth + 10); height: 18; radius: 9; color: Theme.accent
                PText { id: cnt; anchors.centerIn: parent; text: Notifs.count; font.pixelSize: 11; color: Theme.accentFg; font.weight: Font.DemiBold }
            }
        }
    }
    Component {
        id: sysC
        Chip {
            onClicked: Quickshell.execDetached(["auxo-monitor"])
            Icon { name: "cpu"; size: 15; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
            PText { text: Math.round(Sys.cpu * 100) + "%"; font.pixelSize: Theme.textS; anchors.verticalCenter: parent.verticalCenter }
            Icon { name: "device-desktop-analytics"; size: 15; color: Theme.muted; anchors.verticalCenter: parent.verticalCenter }
            PText { text: Math.round(Sys.mem * 100) + "%"; font.pixelSize: Theme.textS; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component {
        id: batteryC
        Chip {
            visible: Sys.hasBattery
            implicitWidth: Sys.hasBattery ? 70 : 0
            Icon { name: Sys.charging ? "zap" : Sys.batteryIcon; size: 16; anchors.verticalCenter: parent.verticalCenter
                   color: Sys.batteryPct <= 15 && !Sys.charging ? Theme.urgent : Theme.fg }
            PText { text: Sys.batteryPct + "%"; font.pixelSize: Theme.textS; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component {
        id: axoC
        Chip {
            onClicked: { Shell.closeAll(); Shell.launcherText = "?"; Shell.launcher = true }
            AxoMini { anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component {
        id: powerC
        Chip {
            onClicked: Shell.togglePower()
            implicitWidth: m.h + 8
            Icon { name: "power"; size: 16; anchors.verticalCenter: parent.verticalCenter }
        }
    }
    Component { id: spacerC; Item { implicitWidth: 16; implicitHeight: 1 } }
}
