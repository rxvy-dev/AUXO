import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.services

// Pinned apps, then open apps that aren't pinned. A bar under an app means it's open (wider:
// focused). Click: open / switch to it; right-click: pin, unpin, close; scroll: next window.
Row {
    id: strip
    property int iconSize: 30
    property int cell: 44
    property bool magnify: false        // the Mac dock: icons grow under the mouse
    property bool mac: false            // the Mac dock: no tiles, a dot under open apps, a name label on hover
    property bool win: false            // the Windows taskbar: Windows 11's square hover, and its pill under open apps
    property bool vertical: false
    property var barWindow: null
    property real mouseX: -1000
    spacing: 4

    function key(s) { return (s || "").toLowerCase().replace(/\.desktop$/, "").split(".").pop() }
    function windowsOf(app) {
        const ks = [key(app.id), key(app.startupClass), key(app.command && app.command[0] ? app.command[0].split("/").pop() : "")]
        return ToplevelManager.toplevels.values.filter(t => ks.indexOf(key(t.appId)) >= 0 && key(t.appId) !== "")
    }
    readonly property var entries: {
        const pinned = Pins.apps.map(a => ({ app: a, pinned: true }))
        const taken = new Set()
        for (const e of pinned) for (const t of windowsOf(e.app)) taken.add(t)
        const extra = []
        for (const t of ToplevelManager.toplevels.values) {
            if (taken.has(t) || (t.appId || "").startsWith("auxo-")) continue
            const app = Apps.byId(t.appId)
            if (extra.some(e => e.app && app && e.app.id === app.id)) continue
            extra.push({ app: app, pinned: false, toplevel: t })
        }
        return pinned.concat(extra)
    }

    Menu { id: menu }

    Repeater {
        model: strip.entries
        Item {
            id: cellItem
            required property var modelData
            readonly property var wins: modelData.app ? strip.windowsOf(modelData.app) : [modelData.toplevel]
            readonly property bool open: wins.length > 0
            readonly property bool focused: wins.some(w => w && w.activated)
            readonly property real dist: strip.magnify ? Math.abs(strip.mouseX - (x + width / 2)) : 999
            readonly property real grow: strip.magnify && dist < 140 ? 1 + 0.55 * Math.pow(1 - dist / 140, 1.6) : 1
            width: strip.cell * grow
            height: strip.cell * grow
            anchors.bottom: parent ? parent.bottom : undefined
            Behavior on width { NumberAnimation { duration: Theme.fast; easing.type: Theme.easing } }
            Behavior on height { NumberAnimation { duration: Theme.fast; easing.type: Theme.easing } }

            Rectangle {
                visible: !strip.mac
                anchors.fill: parent
                radius: strip.win ? WinUI.radius : Theme.radius
                color: strip.win ? (am.pressed ? WinUI.subtleDown : am.containsMouse || cellItem.focused ? WinUI.subtleHover : "transparent")
                                 : am.containsMouse ? Theme.bg3 : cellItem.focused ? Theme.alpha(Theme.accent, 0.14) : "transparent"
                Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
            }
            Image {
                anchors.centerIn: parent
                width: (strip.mac ? strip.iconSize - 2 : strip.iconSize) * cellItem.grow; height: width
                anchors.verticalCenterOffset: 0
                source: modelData.app ? Quickshell.iconPath(modelData.app.icon, "application-x-executable")
                                      : Quickshell.iconPath((modelData.toplevel && modelData.toplevel.appId) || "", "application-x-executable")
                asynchronous: true
                scale: am.pressed ? 0.88 : 1
                Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
            }
            // Mac: a small dot under an open app, and its name over the icon under the mouse
            Rectangle {
                visible: strip.mac && cellItem.open
                anchors { top: parent.bottom; topMargin: 2; horizontalCenter: parent.horizontalCenter }
                width: 4; height: 4; radius: 2
                color: Theme.alpha(Theme.fg, 0.85)
            }
            // the name over the icon: shown while the mouse moves over it. Its own flag and a timer, not just
            // containsMouse: after a right-click menu, or a fast exit off the dock, Qt never heard the mouse
            // leave and the name stayed up
            property bool tip: false
            Timer { id: tipTimer; interval: 2500; onTriggered: cellItem.tip = false }
            Rectangle {
                visible: strip.mac && cellItem.tip
                anchors { bottom: parent.top; bottomMargin: 10; horizontalCenter: parent.horizontalCenter }
                width: tipText.implicitWidth + 18; height: 24; radius: 7
                color: Theme.alpha(Theme.bg2, 0.92); border.width: 1; border.color: Theme.alpha(Theme.fg, 0.12)
                Text { id: tipText; anchors.centerIn: parent; color: Theme.fg
                       text: cellItem.modelData.app ? cellItem.modelData.app.name : ((cellItem.modelData.toplevel && cellItem.modelData.toplevel.title) || "")
                       font { family: "Inter"; pixelSize: 12; weight: Font.Medium } }
            }
            Rectangle {
                visible: !strip.mac && cellItem.open
                anchors { bottom: parent.bottom; bottomMargin: strip.win ? 2 : 1; horizontalCenter: parent.horizontalCenter }
                height: 3; radius: strip.win ? 1.5 : 1
                width: cellItem.focused ? (strip.win ? 16 : 18) : 6
                color: cellItem.focused ? (strip.win ? WinUI.accent : Theme.accent) : (strip.win ? WinUI.text3 : Theme.muted)
                Behavior on width { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
            }
            MouseArea {
                id: am
                anchors.fill: parent
                hoverEnabled: true
                acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
                cursorShape: Qt.PointingHandCursor
                onEntered: { cellItem.tip = true; tipTimer.restart() }
                onPositionChanged: { cellItem.tip = true; tipTimer.restart() }
                onExited: cellItem.tip = false
                onPressed: cellItem.tip = false
                onClicked: e => {
                    const app = cellItem.modelData.app
                    if (e.button === Qt.RightButton) {
                        const items = []
                        if (app) items.push({ t: "Open new window", icon: "plus", run: () => Apps.launch(app) })
                        if (app) items.push(Pins.has(app.id) ? { t: "Unpin", icon: "close", run: () => Pins.unpin(app.id) }
                                                             : { t: "Pin", icon: "check", run: () => Pins.pin(app.id) })
                        if (cellItem.open) items.push({ t: cellItem.wins.length > 1 ? "Close all" : "Close", icon: "close",
                                                        run: () => cellItem.wins.forEach(w => w.close()) })
                        menu.items = items
                        menu.above = !strip.vertical
                        menu.openAt(cellItem)
                    } else if (e.button === Qt.MiddleButton) {
                        if (app) Apps.launch(app)
                    } else if (cellItem.open) {
                        const ws = cellItem.wins
                        const i = ws.findIndex(w => w.activated)
                        ws[(i + 1) % ws.length].activate()
                    } else if (app) {
                        Apps.launch(app)
                    }
                }
            }
        }
    }
}
