import QtQuick
import QtQuick.Controls
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The Windows layout's Start menu (Start button or Super), like Windows 11's: a search box, Pinned
// apps, Recommended (the files you opened lately, then the apps you use most), All apps A to Z, and
// you and the power button along the bottom. Typing in the search box hands over to the search
// (the launcher, drawn in the same place). Esc or a click outside closes it.
PanelWindow {
    id: win
    visible: Shell.start || card.opacity > 0
    screen: Quickshell.screens.length ? Quickshell.screens[0] : null
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Normal          // stays above the taskbar
    WlrLayershell.namespace: "auxo-start"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.start ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    property bool allApps: false
    property var files: []                       // recently opened files (recently-used.xbel)

    Connections {
        target: Shell
        function onStartChanged() {
            if (!Shell.start) return
            win.allApps = false; search.text = ""; search.forceActiveFocus()
            pinnedView.contentY = 0; allList.positionViewAtBeginning()
            recentProc.running = false; recentProc.running = true
        }
    }

    function go(f) { Shell.start = false; f() }
    function app(id) { const a = Apps.byId(id); if (a) Apps.launch(a) }

    // pinned: your taskbar's apps, then the ones you use most, then the starters, then the rest A–Z
    readonly property var pinned: {
        const out = [], seen = {}
        for (const a of Pins.apps.concat(Apps.recent, Apps.all))
            if (a && !seen[a.id] && Apps.all.indexOf(a) >= 0) { seen[a.id] = 1; out.push(a) }
        return out.slice(0, 18)
    }
    // recommended: recent files first, then the apps you use most
    readonly property var recommended: {
        const out = win.files.slice(0, 6).map(f => ({ file: f, t: f.name, s: f.when }))
        for (const a of Apps.recent) {
            if (out.length >= 6) break
            out.push({ app: a, t: a.name, s: Apps.usage[a.id] ? "Recently used" : "Get started" })
        }
        return out
    }
    // all apps, with a letter before each new one
    readonly property var lettered: {
        const out = []
        let last = ""
        for (const a of Apps.all) {
            const c = a.name.charAt(0).toUpperCase(), l = /[A-Z]/.test(c) ? c : "#"
            if (l !== last) { out.push({ letter: l }); last = l }
            out.push({ app: a })
        }
        return out
    }

    Process {
        id: recentProc
        command: ["python3", "-c", "import json,os,re,time,urllib.parse as u\n" +
            "p=os.path.expanduser('~/.local/share/recently-used.xbel')\n" +
            "try: t=open(p,encoding='utf-8',errors='replace').read()\nexcept OSError: t=''\n" +
            "seen=set();out=[]\n" +
            "for h,m in sorted(re.findall(r'href=\"file://([^\"]+)\"[^>]*?modified=\"([^\"]+)\"',t),key=lambda x:x[1],reverse=True):\n" +
            " f=u.unquote(h)\n" +
            " if f in seen or not os.path.isfile(f): continue\n" +
            " seen.add(f);out.append({'path':f,'name':os.path.basename(f),'when':m[:10]})\n" +
            " if len(out)>=6: break\n" +
            "print(json.dumps(out))"]
        stdout: StdioCollector {
            onStreamFinished: { try { win.files = JSON.parse(text) } catch (e) { win.files = [] } }
        }
    }

    MouseArea { anchors.fill: parent; onClicked: Shell.start = false }

    SoftShadow { anchors.fill: card; radius: card.radius; visible: !Theme.pixel; opacity: card.opacity }
    Rectangle {
        id: card
        width: Math.min(parent.width - 24, 642)
        height: Math.min(parent.height - 24, 726)
        x: (parent.width - width) / 2
        y: parent.height - height - 12 + (Shell.start ? 0 : 40)
        radius: Theme.pixel ? 0 : 8
        // Windows 11's own greys (acrylic), not Auxo's tinted panel; light mode: its light greys
        readonly property bool lightUI: Theme.bg.hslLightness > 0.5
        color: Theme.pixel ? Theme.bg : lightUI ? Qt.rgba(0.95, 0.95, 0.95, 0.94) : WinUI.flyout
        border.width: 1; border.color: Theme.pixel ? Theme.line : WinUI.strokeStrong
        opacity: Shell.start ? 1 : 0
        Behavior on y { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } }
        Behavior on opacity { NumberAnimation { duration: Theme.fast; easing.type: Theme.fade } }
        MouseArea { anchors.fill: parent }                     // clicks inside don't close it

        // ── search: typing opens the search (the launcher) right here
        Rectangle {
            id: searchBox
            anchors { top: parent.top; left: parent.left; right: parent.right; topMargin: 26; leftMargin: 32; rightMargin: 32 }
            height: 40; radius: Theme.pixel ? 0 : 20
            color: Theme.pixel ? Theme.bg2 : card.lightUI ? Qt.rgba(1, 1, 1, 0.8) : Qt.rgba(0.11, 0.11, 0.11, 0.9)
            border.width: 1
            border.color: Theme.alpha(Theme.fg, 0.1)
            Rectangle {     // the accent line along the bottom when it has focus, like Windows
                visible: search.activeFocus && !Theme.pixel
                anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                width: parent.width - 2 * parent.radius; height: 2; color: Theme.accent
            }
            Icon { id: sicon; name: "search"; size: 16; color: WinUI.text2
                   anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter } }
            TextInput {
                id: search
                anchors { left: sicon.right; leftMargin: 12; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                color: Theme.fg; font.family: Theme.font; font.pixelSize: Theme.text
                selectionColor: Theme.accent; selectedTextColor: Theme.accentFg
                onTextChanged: if (text) { const t = text; Shell.closeAll(); Shell.launcherText = t; Shell.launcher = true }
                Keys.onEscapePressed: Shell.start = false
                Keys.onReturnPressed: if (win.pinned[0]) win.go(() => Apps.launch(win.pinned[0]))
                PText { visible: !search.text; anchors.verticalCenter: parent.verticalCenter
                        text: "Search for apps, settings, and documents"; color: WinUI.text2; font.pixelSize: Theme.text - 1 }
            }
        }

        // ── the start page: Pinned and Recommended
        Item {
            id: page
            visible: !win.allApps
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: footer.top
                      topMargin: 22; leftMargin: 32; rightMargin: 32; bottomMargin: 12 }

            Header { id: pinHead; text: "Pinned"; button: "All apps"; arrow: "›"; onPressed: win.allApps = true }
            Flickable {
                id: pinnedView
                anchors { top: pinHead.bottom; topMargin: 8; left: parent.left; right: parent.right }
                height: 3 * 92
                clip: true; contentHeight: pinGrid.height; boundsBehavior: Flickable.StopAtBounds
                Grid {
                    id: pinGrid
                    columns: 6
                    Repeater {
                        model: win.pinned
                        Tile { required property var modelData; app: modelData; width: pinnedView.width / 6; height: 92 }
                    }
                }
            }

            Header { id: recHead; anchors.top: pinnedView.bottom; anchors.topMargin: 18; text: "Recommended"
                     button: "More"; arrow: "›"; onPressed: win.allApps = true }
            Grid {
                id: recGrid
                anchors { top: recHead.bottom; topMargin: 8; left: parent.left; right: parent.right }
                columns: 2; columnSpacing: 8; rowSpacing: 4
                Repeater {
                    model: win.recommended
                    Rectangle {
                        id: rec
                        required property var modelData
                        width: (recGrid.width - 8) / 2; height: 56; radius: WinUI.radius
                        color: rm.containsMouse ? WinUI.subtleHover : "transparent"
                        Item {
                            id: ri; width: 32; height: 32
                            anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                            Image { anchors.fill: parent; visible: !!rec.modelData.app; asynchronous: true
                                    sourceSize: Qt.size(64, 64)
                                    source: rec.modelData.app ? Quickshell.iconPath(rec.modelData.app.icon, "application-x-executable") : "" }
                            Icon { anchors.centerIn: parent; visible: !rec.modelData.app; name: "file"; size: 24; color: Theme.accent }
                        }
                        Column {
                            anchors { left: ri.right; leftMargin: 12; right: parent.right; rightMargin: 8; verticalCenter: parent.verticalCenter }
                            PText { width: parent.width; text: rec.modelData.t; font.pixelSize: Theme.textS + 1; font.weight: Font.Medium }
                            PText { width: parent.width; text: rec.modelData.s; font.pixelSize: Theme.textS - 1; color: WinUI.text2 }
                        }
                        MouseArea {
                            id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: win.go(() => rec.modelData.app ? Apps.launch(rec.modelData.app)
                                                                      : Quickshell.execDetached(["xdg-open", rec.modelData.file.path]))
                        }
                    }
                }
            }
            PText {
                visible: win.recommended.length === 0
                anchors { top: recHead.bottom; topMargin: 24; horizontalCenter: parent.horizontalCenter }
                text: "The files you open and the apps you use will show up here."; color: WinUI.text2; font.pixelSize: Theme.textS
            }
        }

        // ── All apps, A to Z
        Item {
            visible: win.allApps
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: footer.top
                      topMargin: 22; leftMargin: 32; rightMargin: 24; bottomMargin: 8 }
            Header { id: allHead; text: "All apps"; button: "Back"; arrow: "‹"; arrowFirst: true; onPressed: win.allApps = false }
            ListView {
                id: allList
                anchors { top: allHead.bottom; topMargin: 8; left: parent.left; right: parent.right; bottom: parent.bottom }
                clip: true; boundsBehavior: Flickable.StopAtBounds
                model: win.lettered
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                delegate: Item {
                    id: row
                    required property var modelData
                    width: allList.width - 10
                    height: modelData.letter ? 36 : 44
                    PText { visible: !!row.modelData.letter; text: row.modelData.letter || ""; leftPadding: 12
                            anchors.verticalCenter: parent.verticalCenter; font.weight: Font.DemiBold; color: Theme.fg }
                    Rectangle {
                        visible: !!row.modelData.app
                        anchors.fill: parent; radius: WinUI.radius
                        color: am.containsMouse ? WinUI.subtleHover : "transparent"
                        Image { id: ai; width: 28; height: 28; asynchronous: true; sourceSize: Qt.size(56, 56)
                                anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
                                source: row.modelData.app ? Quickshell.iconPath(row.modelData.app.icon, "application-x-executable") : "" }
                        PText { anchors { left: ai.right; leftMargin: 14; right: parent.right; verticalCenter: parent.verticalCenter }
                                text: row.modelData.app ? row.modelData.app.name : ""; font.pixelSize: Theme.textS + 1 }
                        MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                                    onClicked: e => e.button === Qt.RightButton ? win.menuFor(row.modelData.app, row)
                                                                                : win.go(() => Apps.launch(row.modelData.app)) }
                    }
                }
            }
        }

        // ── you, and the power button
        Rectangle {
            id: footer
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 1 }
            height: 64
            radius: card.radius
            color: Theme.pixel ? Theme.alpha(Theme.bg2, 0.7) : card.lightUI ? Qt.rgba(0.93, 0.93, 0.93, 0.95) : WinUI.footer
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: parent.radius; color: parent.color }
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top } height: 1; color: WinUI.divider }
            Rectangle {
                anchors { left: parent.left; leftMargin: 40; verticalCenter: parent.verticalCenter }
                width: you.implicitWidth + 20; height: 44; radius: WinUI.radius
                color: um.containsMouse ? WinUI.subtleHover : "transparent"
                Row {
                    id: you
                    anchors { left: parent.left; leftMargin: 10; verticalCenter: parent.verticalCenter }
                    spacing: 12
                    Avatar { size: 32; anchors.verticalCenter: parent.verticalCenter }
                    PText { text: User.name; font.pixelSize: Theme.textS + 1; anchors.verticalCenter: parent.verticalCenter }
                }
                MouseArea { id: um; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onClicked: win.go(() => Quickshell.execDetached(["auxo-settings"])) }
            }
            Row {
                anchors { right: parent.right; rightMargin: 36; verticalCenter: parent.verticalCenter }
                spacing: 2
                IconButton { icon: "folder"; tip: "Files"; onClicked: win.go(() => win.app("auxo-files")) }
                IconButton { icon: "settings-cog"; tip: "Settings"; onClicked: win.go(() => Quickshell.execDetached(["auxo-settings"])) }
                IconButton { icon: "power"; tip: "Power"; onClicked: { Shell.start = false; Shell.togglePower() } }
            }
        }
    }

    function menuFor(a, item) {
        if (!a) return
        appMenu.items = [
            { t: "Open", icon: "external-link", run: () => win.go(() => Apps.launch(a)) },
            Pins.has(a.id) ? { t: "Unpin from taskbar", icon: "minus", run: () => Pins.unpin(a.id) }
                           : { t: "Pin to taskbar", icon: "plus", run: () => Pins.pin(a.id) },
            { t: "Hide from Start", icon: "eye", run: () => Apps.hide(a) }]
        appMenu.openAt(item)
    }
    Menu { id: appMenu; above: false }

    // "Pinned          [All apps ›]"
    component Header: Item {
        id: h
        property string text
        property string button: ""
        property string arrow: ""
        property bool arrowFirst: false
        signal pressed()
        anchors { left: parent.left; right: parent.right }
        height: 30
        PText { anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
                text: h.text; font.pixelSize: Theme.text; font.weight: Font.DemiBold }
        Rectangle {
            visible: h.button !== ""
            anchors { right: parent.right; verticalCenter: parent.verticalCenter }
            width: bl.implicitWidth + 24; height: 28; radius: WinUI.radius
            color: bm.pressed ? WinUI.controlDown : bm.containsMouse ? WinUI.controlHover : WinUI.control
            border.width: 1; border.color: WinUI.stroke
            PText { id: bl; anchors.centerIn: parent; font.pixelSize: Theme.textS
                    text: h.arrowFirst ? h.arrow + "  " + h.button : h.button + "  " + h.arrow }
            MouseArea { id: bm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: h.pressed() }
        }
    }

    // a pinned app: its icon and name; right-click to pin to the taskbar or hide it
    component Tile: Item {
        id: t
        property var app
        Rectangle {
            anchors { fill: parent; margins: 3 }
            radius: WinUI.radius
            color: tm.containsMouse ? WinUI.subtleHover : "transparent"
            scale: tm.pressed ? 0.95 : 1
            Behavior on scale { NumberAnimation { duration: Theme.fast } }
            Image { id: ti; width: 36; height: 36; asynchronous: true; sourceSize: Qt.size(72, 72)
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 14 }
                    source: t.app ? Quickshell.iconPath(t.app.icon, "application-x-executable") : "" }
            PText { anchors { top: ti.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                    width: parent.width - 8; horizontalAlignment: Text.AlignHCenter
                    text: t.app ? t.app.name : ""; font.pixelSize: Theme.textS - 1 }
            MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                        acceptedButtons: Qt.LeftButton | Qt.RightButton
                        onClicked: e => e.button === Qt.RightButton ? win.menuFor(t.app, t) : win.go(() => Apps.launch(t.app)) }
        }
    }
}
