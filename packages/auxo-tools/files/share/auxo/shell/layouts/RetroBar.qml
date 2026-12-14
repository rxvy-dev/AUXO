import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.services

// The retro layout (auxo-tweak style retro): a grey 3D taskbar with Start, quick launch, a button
// per window and the tray with the clock. Like 1998, in Auxo's own art (no one else's).
PanelWindow {
    id: bar
    required property var modelData
    screen: modelData
    anchors { bottom: true; left: true; right: true }
    implicitHeight: 34
    color: "transparent"
    WlrLayershell.namespace: "auxo-taskbar"

    readonly property color ink: "#000000"
    readonly property string font: "Pixelify Sans"

    Rectangle {
        anchors.fill: parent
        color: "#c0c0c0"
        Rectangle { anchors { top: parent.top; left: parent.left; right: parent.right } height: 1; color: "#dfdfdf" }
        Rectangle { y: 1; anchors { left: parent.left; right: parent.right } height: 1; color: "#ffffff" }
    }

    Row {
        id: left
        anchors { left: parent.left; leftMargin: 3; verticalCenter: parent.verticalCenter; verticalCenterOffset: 1 }
        spacing: 4

        // Start
        Bevel {
            id: startBtn
            width: startRow.implicitWidth + 14; height: 26
            sunken: Shell.start
            Row {
                id: startRow
                anchors.centerIn: parent
                anchors.horizontalCenterOffset: Shell.start ? 1 : 0
                anchors.verticalCenterOffset: Shell.start ? 1 : 0
                spacing: 5
                AuxoLogo { width: 18; height: 18; anchors.verticalCenter: parent.verticalCenter }
                Text { text: "Start"; font.family: bar.font; font.bold: true; font.pixelSize: 15; color: bar.ink
                       anchors.verticalCenter: parent.verticalCenter }
            }
            MouseArea { anchors.fill: parent; onPressed: { Sound.play("click"); Shell.toggleStart(bar.screen) } }
        }
        Etch {}
        // quick launch
        Repeater {
            model: ["auxo-browser", "auxo-files", "kitty"]
            Item {
                required property var modelData
                readonly property var app: Apps.byId(modelData)
                visible: !!app
                width: visible ? 24 : 0; height: 24
                anchors.verticalCenter: parent.verticalCenter
                Bevel { anchors.fill: parent; visible: ql.containsMouse; sunken: ql.pressed; deep: false }
                Image { anchors.centerIn: parent; width: 16; height: 16; smooth: false
                        source: parent.app ? Quickshell.iconPath(parent.app.icon, "application-x-executable") : "" }
                MouseArea { id: ql; anchors.fill: parent; hoverEnabled: true
                            onClicked: { Sound.play("click"); Apps.launch(parent.app) } }
            }
        }
        Etch {}
    }

    // a button for every window
    Row {
        id: tasks
        anchors { left: left.right; leftMargin: 4; right: tray.left; rightMargin: 6; verticalCenter: parent.verticalCenter; verticalCenterOffset: 1 }
        spacing: 3
        readonly property var wins: ToplevelManager.toplevels.values.filter(t => !(t.appId || "").startsWith("auxo-axo"))
        readonly property real each: Math.min(170, wins.length ? (width - spacing * (wins.length - 1)) / wins.length : 170)
        Repeater {
            model: tasks.wins
            Bevel {
                id: task
                required property var modelData
                readonly property var app: Apps.byId(modelData.appId)
                width: tasks.each; height: 26
                sunken: modelData.activated
                // a pressed window button has the dotted "checked" face
                color: modelData.activated ? "#d8d8d8" : face
                Row {
                    anchors { left: parent.left; leftMargin: 6; right: parent.right; rightMargin: 6; verticalCenter: parent.verticalCenter
                              verticalCenterOffset: task.sunken ? 1 : 0 }
                    spacing: 5
                    Image { width: 16; height: 16; smooth: false; anchors.verticalCenter: parent.verticalCenter
                            source: Quickshell.iconPath(task.app ? task.app.icon : (task.modelData.appId || ""), "application-x-executable") }
                    Text { width: parent.width - 21; elide: Text.ElideRight; anchors.verticalCenter: parent.verticalCenter
                           text: task.modelData.title || (task.app ? task.app.name : task.modelData.appId)
                           font.family: bar.font; font.pixelSize: 13; font.bold: task.modelData.activated; color: bar.ink }
                }
                MouseArea {
                    anchors.fill: parent
                    acceptedButtons: Qt.LeftButton | Qt.MiddleButton
                    onClicked: e => { if (e.button === Qt.MiddleButton) task.modelData.close(); else task.modelData.activate() }
                }
            }
        }
    }

    // the tray: icons, Axo, the clock — sunken
    Bevel {
        id: tray
        anchors { right: parent.right; rightMargin: 3; verticalCenter: parent.verticalCenter; verticalCenterOffset: 1 }
        deep: false; sunken: true
        width: trayRow.implicitWidth + 16; height: 26
        Row {
            id: trayRow
            anchors.centerIn: parent
            spacing: 8
            Repeater {
                model: SystemTray.items
                TrayIcon { required property var modelData; item: modelData; barWindow: bar; below: false
                           width: 16; height: 16; anchors.verticalCenter: parent.verticalCenter }
            }
            AxoMini { anchors.verticalCenter: parent.verticalCenter }
            Icon { name: Net.icon; size: 15; color: bar.ink; anchors.verticalCenter: parent.verticalCenter
                   MouseArea { anchors.fill: parent; anchors.margins: -4; onClicked: Shell.toggleControl("main", bar.screen) } }
            Icon {
                name: Audio.icon; size: 15; color: bar.ink; anchors.verticalCenter: parent.verticalCenter
                MouseArea { anchors.fill: parent; anchors.margins: -4; acceptedButtons: Qt.LeftButton | Qt.RightButton
                            onClicked: e => e.button === Qt.RightButton ? Shell.soundApp() : Shell.openSound(bar.screen)
                            onWheel: e => Audio.setVolume(Audio.volume + (e.angleDelta.y > 0 ? 0.05 : -0.05)) }
            }
            Text { visible: Sys.hasBattery; text: Sys.batteryPct + "%"; font.family: bar.font; font.pixelSize: 13
                   color: bar.ink; anchors.verticalCenter: parent.verticalCenter }
            Text {
                SystemClock { id: clk; precision: SystemClock.Minutes }
                text: Qt.formatDateTime(clk.date, Config.c.clock === "24h" ? "HH:mm" : "h:mm AP")
                font.family: bar.font; font.pixelSize: 14; color: bar.ink; anchors.verticalCenter: parent.verticalCenter
                MouseArea { anchors.fill: parent; onClicked: Shell.toggleControl("main", bar.screen) }
            }
        }
    }

    component Etch: Item {
        width: 4; height: 24; anchors.verticalCenter: parent ? parent.verticalCenter : undefined
        Rectangle { x: 1; width: 1; height: parent.height; color: "#808080" }
        Rectangle { x: 2; width: 1; height: parent.height; color: "#ffffff" }
    }
}
