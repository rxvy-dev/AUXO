import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The retro layout's Start menu: a banner down the side, the usual places, Programs (every app),
// Ask Axo, Run…, Shut Down…. Esc or a click outside closes it.
PanelWindow {
    id: win
    visible: Shell.start
    screen: Shell.at || Config.mainScreens()[0] || null
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Normal
    WlrLayershell.namespace: "auxo-start"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.start ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    readonly property string font: "Pixelify Sans"
    property bool programs: false
    onVisibleChanged: programs = false

    function go(f) { Shell.start = false; Sound.play("click"); f() }
    function app(id) { const a = Apps.byId(id); if (a) Apps.launch(a) }

    readonly property var items: [
        { t: "Programs", icon: "applications-other", sub: true },
        { t: "Auxo Browser", icon: "auxo-browser", run: () => win.app("auxo-browser") },
        { t: "Files", icon: "system-file-manager", run: () => win.app("auxo-files") },
        { t: "App Store", icon: "auxo-store", run: () => win.app("auxo-store") },
        { t: "Settings", icon: "preferences-system", run: () => Quickshell.execDetached(["auxo-settings"]) },
        { sep: true },
        { t: "Find…", icon: "system-search", run: () => Shell.toggleLauncher("", win.screen) },
        { t: "Ask Axo…", icon: "help-browser", run: () => Shell.toggleLauncher("?", win.screen) },
        { t: "Run…", icon: "utilities-terminal", run: () => Shell.toggleLauncher(">", win.screen) },
        { sep: true },
        { t: "Shut Down…", icon: "system-shutdown", run: () => Shell.togglePower(win.screen) }]

    MouseArea { anchors.fill: parent; onClicked: Shell.start = false }
    Item { focus: true; Keys.onEscapePressed: Shell.start = false }

    Bevel {
        id: menu
        x: 2
        y: parent.height - height - 1
        width: 250
        height: list.implicitHeight + 6
        MouseArea { anchors.fill: parent }          // clicks on the menu don't close it
        // the banner down the left
        Rectangle {
            id: banner
            x: 3; y: 3; width: 28; height: parent.height - 6
            gradient: Gradient {
                GradientStop { position: 0; color: Theme.accent }
                GradientStop { position: 1; color: "#000080" }
            }
            Text {
                anchors.centerIn: parent
                rotation: -90
                text: "<b>Auxo</b> 5.10"
                textFormat: Text.StyledText
                font.family: win.font; font.pixelSize: 20; color: "#ffffff"
                anchors.verticalCenterOffset: parent.height / 2 - width / 2 - 10
            }
        }
        Column {
            id: list
            x: banner.x + banner.width + 1; y: 3
            width: parent.width - x - 3
            Repeater {
                model: win.items
                Item {
                    id: row
                    required property var modelData
                    width: list.width
                    height: modelData.sep ? 8 : 34
                    readonly property bool hot: ma.containsMouse || (!!modelData.sub && win.programs)
                    Rectangle { visible: !!row.modelData.sep; anchors.centerIn: parent; width: parent.width - 4; height: 2
                                color: "#808080"
                                Rectangle { y: 1; width: parent.width; height: 1; color: "#ffffff" } }
                    Rectangle { visible: !row.modelData.sep && row.hot; anchors.fill: parent; color: "#000080" }
                    Row {
                        visible: !row.modelData.sep
                        anchors { left: parent.left; leftMargin: 8; verticalCenter: parent.verticalCenter }
                        spacing: 10
                        Image { width: 24; height: 24; smooth: false; anchors.verticalCenter: parent.verticalCenter
                                source: row.modelData.icon ? Quickshell.iconPath(row.modelData.icon, "application-x-executable") : "" }
                        Text { text: row.modelData.t || ""; font.family: win.font; font.pixelSize: 15
                               color: row.hot ? "#ffffff" : "#000000"; anchors.verticalCenter: parent.verticalCenter }
                    }
                    Text { visible: !!row.modelData.sub; text: "▸"; anchors { right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                           color: row.hot ? "#ffffff" : "#000000"; font.pixelSize: 13 }
                    MouseArea {
                        id: ma
                        enabled: !row.modelData.sep
                        anchors.fill: parent; hoverEnabled: true
                        onEntered: if (row.modelData.sub) win.programs = true; else win.programs = false
                        onClicked: if (row.modelData.sub) win.programs = !win.programs; else win.go(row.modelData.run)
                    }
                }
            }
        }
    }

    // Programs: every app, A to Z
    Bevel {
        visible: win.programs
        x: menu.x + menu.width - 3
        width: 260
        height: Math.min(win.height - 60, progList.contentHeight + 6)
        y: Math.max(4, menu.y + 3 - 0)
        MouseArea { anchors.fill: parent }
        ListView {
            id: progList
            anchors { fill: parent; margins: 3 }
            clip: true
            model: Apps.all.slice().sort((a, b) => a.name.localeCompare(b.name))
            ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
            delegate: Item {
                id: pr
                required property var modelData
                width: progList.width; height: 26
                Rectangle { anchors.fill: parent; color: pm.containsMouse ? "#000080" : "transparent" }
                Row {
                    anchors { left: parent.left; leftMargin: 6; verticalCenter: parent.verticalCenter }
                    spacing: 8
                    Image { width: 16; height: 16; smooth: false; anchors.verticalCenter: parent.verticalCenter
                            source: Quickshell.iconPath(pr.modelData.icon, "application-x-executable") }
                    Text { text: pr.modelData.name; font.family: win.font; font.pixelSize: 14
                           color: pm.containsMouse ? "#ffffff" : "#000000"; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea { id: pm; anchors.fill: parent; hoverEnabled: true; onClicked: win.go(() => Apps.launch(pr.modelData)) }
            }
        }
    }
}
