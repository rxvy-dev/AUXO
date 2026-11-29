import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import Quickshell
import Quickshell.Io
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// The command center (Super): search apps, settings, files and the web, do maths, run commands;
// with nothing typed: your apps, quick actions, the time, now playing, the system and a calendar.
PanelWindow {
    id: win
    visible: Shell.launcher || panel.opacity > 0
    anchors { top: true; bottom: true; left: true; right: true }
color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "auxo-launcher"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: Shell.launcher ? WlrKeyboardFocus.Exclusive : WlrKeyboardFocus.None

    property string query: ""
    property var results: []
    property int current: 0
    property var files: []
    property var axoAnswers: []

    readonly property var settingsPages: [
        { t: "Look & colours", k: "theme accent colour color wallpaper dark font", page: "look" },
        { t: "Windows & bar", k: "gaps blur animations rounding border", page: "windows" },
        { t: "Desktop & style", k: "desktop style windows mac auxo layout", page: "desktop" },
        { t: "Displays", k: "monitor resolution refresh scale screen", page: "displays" },
        { t: "Taskbar & widgets", k: "pin dock taskbar widgets", page: "taskbar" },
        { t: "VPN", k: "vpn mullvad proton wireguard", page: "vpn" },
        { t: "System", k: "services snapshots updates boot grub kernel", page: "system" },
        { t: "Health", k: "doctor problems fix", page: "health" },
        { t: "Axo", k: "axo helper robot buddy corner walk bar talk tips aether", page: "axo" }]
    readonly property var actions: [
        { t: "Lock", k: "lock screen", icon: "lock", run: () => Quickshell.execDetached(["loginctl", "lock-session"]) },
        { t: "Shut down", k: "power off shutdown", icon: "power", run: () => Quickshell.execDetached(["loginctl", "poweroff"]) },
        { t: "Restart", k: "reboot", icon: "reload", run: () => Quickshell.execDetached(["loginctl", "reboot"]) },
        { t: "Sleep", k: "suspend", icon: "moon", run: () => Quickshell.execDetached(["loginctl", "suspend"]) },
        { t: "Log out", k: "exit logout sign out", icon: "logout", run: () => Quickshell.execDetached(["hyprctl", "dispatch", "exit"]) },
        { t: "Screenshot", k: "capture print screen", icon: "camera", run: () => { Shell.closeAll(); Shell.screenshot = true } },
        { t: "Change wallpaper", k: "background picture", icon: "image", run: () => { Shell.closeAll(); Shell.wallpapers = true } },
        { t: "Update the system", k: "upgrade auxo-update", icon: "download", run: () => Quickshell.execDetached(["kitty", "-e", "auxo-update"]) }]
    // moods: the whole desktop in a new colour (auxo-tweak mood)
    readonly property var moods: [
        { n: "bloodmoon", t: "Bloodmoon", k: "blood a blood-red moon over the Auxo peak" },
        { n: "void", t: "Void", k: "violet a violet moon in an empty sky" },
        { n: "abyss", t: "Abyss", k: "cyan a cold cyan glow over dark water-blue ridges" },
        { n: "verdant", t: "Verdant", k: "emerald an emerald moon over green hills" },
        { n: "dusk", t: "Dusk", k: "amber a low amber moon at the end of the day" },
        { n: "rosefall", t: "Rosefall", k: "rose a rose moon and pink haze" },
        { n: "tide", t: "Tide", k: "blue a deep blue moon, still as the sea" },
        { n: "eclipse", t: "Eclipse", k: "mono black and white, a silver moon" },
        { n: "toxic", t: "Toxic", k: "toxic an acid-green moon over poisoned peaks" },
        { n: "ember", t: "Ember", k: "ember a burning orange moon" },
        { n: "sakura", t: "Sakura", k: "sakura a soft pink moon in spring" },
        { n: "harvest", t: "Harvest", k: "gold a huge golden harvest moon" },
        { n: "frost", t: "Frost", k: "ice a pale ice moon over frozen ridges" }]

    onQueryChanged: { current = 0; files = []; fileTimer.restart(); if (query.trim().startsWith("?")) axoTimer.restart(); results = build() }
    Connections {
        target: Shell
        function onLauncherChanged() {
            if (Shell.launcher) { input.text = Shell.launcherText; win.query = input.text; input.forceActiveFocus() }
        }
    }

    function calc(q) {
        const e = q.replace(/^=/, "").replace(/\^/g, "**").replace(/×/g, "*").replace(/÷/g, "/")
        if (!/^[\d\s+\-*/().%*]+$/.test(e) || !/\d/.test(e) || !/[+\-*/%]/.test(e)) return null
        try { const v = Function('"use strict"; return (' + e + ')')(); return isFinite(v) ? +v.toFixed(10) : null } catch (x) { return null }
    }
    function build() {
        const q = query.trim(), ql = q.toLowerCase(), out = []
        if (!q) return out
        if (q.startsWith("?")) {
            // Ask Axo: his answers (offline) as you type; Enter on the first asks him out loud
            const ask = q.slice(1).trim()
            if (!ask) {
                out.push({ icon: "message", t: "Ask Axo anything", s: "like: ?how do I change my wallpaper", run: () => {} })
                return out
            }
            for (const a of axoAnswers)
                out.push({ icon: "message", t: a.answer, s: a.command || "Axo", run: () => win.runAxo(a.command) })
            out.push({ icon: "android", t: "Ask Axo: " + ask, s: axoAnswers.length ? "he'll say it on the desktop"
                                                                  : "he'll think about it (Auxo AI knows more)",
                       run: () => Axo.ask(ask) })
            return out
        }
        if (q.startsWith(">")) {
            const cmd = q.slice(1).trim()
            out.push({ icon: "terminal", t: "Run: " + cmd, s: "in a terminal", run: () => Quickshell.execDetached(["kitty", "--hold", "sh", "-c", cmd]) })
            return out
        }
        const v = calc(q)
        if (v !== null) out.push({ icon: "calculator", t: "= " + v, s: "Copy the answer", run: () => Quickshell.clipboardText = String(v) })
        for (const a of Apps.search(q)) out.push({ app: a, t: a.name, s: a.genericName || a.comment || "App", run: () => Apps.launch(a) })
        for (const p of settingsPages)
            if ((p.t + " " + p.k).toLowerCase().indexOf(ql) >= 0)
                out.push({ icon: "settings-cog", t: p.t, s: "Settings", run: () => Quickshell.execDetached(["auxo-settings", p.page]) })
        for (const x of actions)
            if ((x.t + " " + x.k).toLowerCase().indexOf(ql) >= 0) out.push({ icon: x.icon, t: x.t, s: "Action", run: x.run })
        for (const m of moods)
            if (("mood theme colour color " + m.t + " " + m.k).toLowerCase().indexOf(ql) >= 0)
                out.push({ icon: "colors-swatch", t: "Mood: " + m.t, s: m.k.slice(m.k.indexOf(" ") + 1),
                           run: () => Quickshell.execDetached(["auxo-tweak", "mood", m.n]) })
        for (const f of files) out.push({ icon: f.dir ? "folder" : "file", t: f.name, s: f.path, run: () => Quickshell.execDetached(["xdg-open", f.path]) })
        out.push({ icon: "earth", t: "Search the web for “" + q + "”", s: "DuckDuckGo",
                   run: () => Quickshell.execDetached(["xdg-open", "https://duckduckgo.com/?q=" + encodeURIComponent(q)]) })
        return out
    }
    // Axo's commands: placeholders are copied for you to fill in; terminal things open a terminal
    function runAxo(cmd) {
        if (!cmd) return
        if (/[A-Z]{2,}|MM-DD/.test(cmd)) { Quickshell.clipboardText = cmd; Quickshell.execDetached(["notify-send", "-a", "Axo", "Copied", cmd]); return }
        if (/^(sudo |nmtui|auxo-update|auxo-fetch|passwd|auxo-rollback|auxo-tweak|flatpak|auxo-axo|kitty)/.test(cmd))
            Quickshell.execDetached(["kitty", "--hold", "sh", "-c", cmd])
        else
            Quickshell.execDetached(["sh", "-c", cmd])
    }
    Timer { id: axoTimer; interval: 180; onTriggered: { axoProc.running = false; axoProc.running = true } }
    Process {
        id: axoProc
        command: ["auxo-axo", "ask", "--json", "--offline", win.query.trim().slice(1).trim() || "-"]
        stdout: StdioCollector {
            onStreamFinished: { try { win.axoAnswers = JSON.parse(text).answers || [] } catch (e) { win.axoAnswers = [] }
                                win.results = win.build() }
        }
    }
    Timer {
        id: fileTimer; interval: 260
        onTriggered: if (win.query.trim().length >= 3 && !win.query.startsWith(">") && !win.query.trim().startsWith("?")) { finder.running = false; finder.running = true }
    }
    Process {
        id: finder
        command: ["sh", "-c", "find \"$HOME\" -maxdepth 4 \\( -path '*/.*' -o -path '*/node_modules' \\) -prune -o -iname \"*$1*\" -printf '%y\\t%p\\n' 2>/dev/null | head -n 6",
                  "sh", win.query.trim()]
        stdout: StdioCollector {
            onStreamFinished: {
                win.files = text.trim().split("\n").filter(l => l).map(l => { const f = l.split("\t"); return { dir: f[0] === "d", path: f[1], name: f[1].split("/").pop() } })
                win.results = win.build()
            }
        }
    }
    function run(i) {
        const r = results[i]
        if (!r) return
        Shell.launcher = false
        r.run()
    }

    // dim the desktop; click to close
    Rectangle {
        anchors.fill: parent
        color: "#000000"
        opacity: Shell.launcher ? 0.62 : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal } }
        MouseArea { anchors.fill: parent; onClicked: Shell.launcher = false }
    }

    Panel {
        id: panel
        width: Math.min(parent.width - 80, 940)
        height: 620
        anchors.centerIn: parent
        anchors.verticalCenterOffset: Shell.launcher ? -20 : 10
        opacity: Shell.launcher ? 1 : 0
        scale: Shell.launcher ? 1 : 0.94
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Easing.OutCubic } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutBack } }
        Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: Theme.slow; easing.type: Easing.OutCubic } }
        MouseArea { anchors.fill: parent }       // clicks inside don't close it

        // search
        Rectangle {
            id: searchBox
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 20 }
height: 56; radius: Theme.radius
            color: Theme.bg2; border.width: 1; border.color: input.activeFocus ? Theme.accent : Theme.line
            Icon { id: sicon; name: "search"; size: 24; color: Theme.accent
                   anchors { left: parent.left; leftMargin: 16; verticalCenter: parent.verticalCenter } }
            TextInput {
                id: input
                anchors { left: sicon.right; leftMargin: 14; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
color: Theme.fg; font.family: Theme.font; font.pixelSize: 22; renderType: Text.NativeRendering
                selectionColor: Theme.accent; selectedTextColor: Theme.accentFg
                onTextChanged: win.query = text
                Keys.onEscapePressed: Shell.launcher = false
                Keys.onDownPressed: win.current = Math.min(win.results.length - 1, win.current + 1)
                Keys.onUpPressed: win.current = Math.max(0, win.current - 1)
                Keys.onReturnPressed: win.query ? win.run(win.current) : (Apps.recent[0] && (Shell.launcher = false, Apps.launch(Apps.recent[0])))
                Keys.onEnterPressed: Keys.onReturnPressed(event)
                PText {
                    visible: !input.text; anchors.verticalCenter: parent.verticalCenter
                    text: "Search apps, settings, files and the web · = maths · > command"
                    color: Theme.muted; font.pixelSize: 18
                }
            }
        }

        // ── results
        ListView {
            id: list
            visible: win.query !== ""
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; margins: 20 }
clip: true; spacing: 4
            model: win.results
            currentIndex: win.current
            highlightMoveDuration: Theme.fast
            delegate: Rectangle {
                required property var modelData
                required property int index
                width: list.width; height: 54; radius: Theme.radius
                color: index === win.current ? Theme.alpha(Theme.accent, 0.16) : rm.containsMouse ? Theme.bg2 : "transparent"
                border.width: index === win.current ? 1 : 0; border.color: Theme.accent
                Behavior on color { ColorAnimation { duration: Theme.fast } }
                Item {
                    id: ic; width: 36; height: 36
                    anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
Image { anchors.fill: parent; visible: !!modelData.app; asynchronous: true
                            source: modelData.app ? Quickshell.iconPath(modelData.app.icon, "application-x-executable") : "" }
                    Icon { anchors.centerIn: parent; visible: !modelData.app; name: modelData.icon || "frame"; size: 24; color: Theme.accent }
                }
                Column {
                    anchors { left: ic.right; leftMargin: 14; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
PText { width: parent.width; text: modelData.t; font.pixelSize: Theme.textL - 1 }
                    PText { width: parent.width; text: modelData.s || ""; color: Theme.muted; font.pixelSize: Theme.textS }
                }
                MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onEntered: win.current = index; onClicked: win.run(index) }
            }
            PText { anchors.centerIn: parent; visible: win.results.length === 0; text: "Nothing found"; color: Theme.muted }
        }

        // ── nothing typed: the command center
        Item {
            visible: win.query === ""
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; margins: 20 }
Column {
                id: leftCol
                width: parent.width - side.width - 24
                spacing: 14
                PText { text: "YOUR APPS"; color: Theme.muted; font.pixelSize: Theme.textS; font.letterSpacing: 2 }
                Grid {
                    columns: 4; spacing: 10
                    Repeater {
                        model: Apps.recent
                        Rectangle {
                            required property var modelData
                            width: (leftCol.width - 30) / 4; height: 104; radius: Theme.radius
                            color: am.containsMouse ? Theme.bg3 : Theme.bg2
                            border.width: 1; border.color: am.containsMouse ? Theme.accent : Theme.line
                            scale: am.pressed ? 0.95 : 1
                            Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutBack } }
                            Behavior on color { ColorAnimation { duration: Theme.fast } }
                            Image { id: ai; width: 44; height: 44; anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 16 }
source: Quickshell.iconPath(modelData.icon, "application-x-executable"); asynchronous: true }
                            PText { anchors { top: ai.bottom; topMargin: 10; horizontalCenter: parent.horizontalCenter }
width: parent.width - 12; horizontalAlignment: Text.AlignHCenter; text: modelData.name; font.pixelSize: Theme.textS + 1 }
                            MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                        onClicked: { Shell.launcher = false; Apps.launch(modelData) } }
                        }
                    }
                }
                PText { text: "QUICK ACTIONS"; color: Theme.muted; font.pixelSize: Theme.textS; font.letterSpacing: 2 }
                Grid {
                    columns: 6; spacing: 8
                    IconButton { icon: "terminal"; label: "Terminal"; onClicked: { Shell.launcher = false; Quickshell.execDetached(["kitty"]) } }
                    IconButton { icon: "folder"; label: "Files"; onClicked: { Shell.launcher = false; Quickshell.execDetached(["xdg-open", Quickshell.env("HOME")]) } }
                    IconButton { icon: "camera"; label: "Capture"; onClicked: { Shell.closeAll(); Shell.screenshot = true } }
                    IconButton { icon: "image"; label: "Wallpaper"; onClicked: { Shell.closeAll(); Shell.wallpapers = true } }
                    IconButton { icon: "settings-cog"; label: "Settings"; onClicked: { Shell.launcher = false; Quickshell.execDetached(["auxo-settings"]) } }
                    IconButton { icon: "power"; label: "Power"; onClicked: { Shell.closeAll(); Shell.power = true } }
                }
            }
            Column {
                id: side
                width: 270
                anchors.right: parent.right
                spacing: 12
                SystemClock { id: clk; precision: SystemClock.Seconds }
                Rectangle {
                    width: parent.width; height: 112; radius: Theme.radius; color: Theme.bg2; border.width: 1; border.color: Theme.line
                    Column {
                        anchors.centerIn: parent
                        PText { anchors.horizontalCenter: parent.horizontalCenter; font.pixelSize: Theme.textHuge - 8; font.bold: true; color: Theme.accent
                                text: Qt.formatDateTime(clk.date, Config.twelveHour ? "h:mm" : "HH:mm") }
                        PText { anchors.horizontalCenter: parent.horizontalCenter; color: Theme.muted; text: Qt.formatDateTime(clk.date, "dddd d MMMM") }
                    }
                }
                Rectangle {
                    visible: Media.active
                    width: parent.width; height: 84; radius: Theme.radius; color: Theme.bg2; border.width: 1; border.color: Theme.line
                    MediaCard { anchors { fill: parent; margins: 10 }
big: false }
                    MouseArea { anchors.fill: parent; onClicked: Media.toggle(); cursorShape: Qt.PointingHandCursor }
                }
                Rectangle {
                    width: parent.width; height: 74; radius: Theme.radius; color: Theme.bg2; border.width: 1; border.color: Theme.line
                    Column {
                        anchors { fill: parent; margins: 12 }
spacing: 8
                        Repeater {
                            model: [["CPU", Sys.cpu], ["RAM", Sys.mem]]
                            Row {
                                required property var modelData
                                spacing: 8
                                PText { text: modelData[0]; width: 36; font.pixelSize: Theme.textS; color: Theme.muted }
                                Rectangle {
                                    width: 160; height: 8; radius: 2; color: Theme.bg3; anchors.verticalCenter: parent.verticalCenter
                                    Rectangle { width: parent.width * modelData[1]; height: parent.height; radius: 2; color: Theme.accent
                                                Behavior on width { NumberAnimation { duration: Theme.normal } } }
                                }
                                PText { text: Math.round(modelData[1] * 100) + "%"; font.pixelSize: Theme.textS }
                            }
                        }
                    }
                }
                Rectangle {
                    width: parent.width; height: 196; radius: Theme.radius; color: Theme.bg2; border.width: 1; border.color: Theme.line
                    Column {
                        anchors { fill: parent; margins: 8 }
DayOfWeekRow { width: parent.width; locale: Qt.locale()
                            delegate: PText { required property string shortName; text: shortName.slice(0, 2); color: Theme.muted
                                              horizontalAlignment: Text.AlignHCenter; font.pixelSize: Theme.textS - 1 } }
                        MonthGrid {
                            width: parent.width; height: 150; month: clk.date.getMonth(); year: clk.date.getFullYear(); locale: Qt.locale()
                            delegate: Rectangle {
                                required property var model
                                readonly property bool today: model.today
                                color: today ? Theme.accent : "transparent"; radius: 3
                                PText { anchors.centerIn: parent; text: model.day; font.pixelSize: Theme.textS
                                        color: today ? Theme.accentFg : model.month === clk.date.getMonth() ? Theme.fg : Theme.alpha(Theme.muted, 0.5) }
                            }
                        }
                    }
                }
            }
        }
    }
}
