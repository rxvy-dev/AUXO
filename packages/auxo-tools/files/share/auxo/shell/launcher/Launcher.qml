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
// with nothing typed: your most used apps.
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
    property var assist: []          // 5.8: things Axo can do for what you typed (auxo-assist, offline)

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

    onQueryChanged: { current = 0; files = []; assist = []; fileTimer.restart(); assistTimer.restart()
                      if (query.trim().startsWith("?")) axoTimer.restart(); results = build() }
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
                out.push({ icon: "message", t: "Ask Axo a question", s: "For example: ?how do I change the wallpaper", run: () => {} })
                return out
            }
            for (const x of assist) out.push(win.assistRow(x))
            for (const a of axoAnswers)
                out.push({ icon: "message", t: a.answer, s: a.command || "Axo", run: () => win.runAxo(a.command) })
            out.push({ icon: "android", t: "Ask Axo: " + ask, s: axoAnswers.length ? "Answers on the desktop"
                                                                  : "Answers on the desktop (Auxo AI knows more, if it's on)",
                       run: () => Axo.ask(ask) })
            return out
        }
        if (q.startsWith(">")) {
            const cmd = q.slice(1).trim()
            out.push({ icon: "terminal", t: "Run: " + cmd, s: "in a terminal", run: () => Quickshell.execDetached(["kitty", "--hold", "sh", "-c", cmd]) })
            return out
        }
        const v = calc(q)
        if (v !== null) out.push({ icon: "calculator", t: "= " + v, s: "Enter copies it", run: () => Quickshell.clipboardText = String(v) })
        for (const x of assist) out.push(win.assistRow(x))
        for (const a of Apps.search(q)) out.push({ app: a, t: a.name, s: a.genericName || a.comment || "App", run: () => Apps.launch(a) })
        for (const p of settingsPages)
            if ((p.t + " " + p.k).toLowerCase().indexOf(ql) >= 0)
                out.push({ icon: "settings-cog", t: p.t, s: "Settings", run: () => Quickshell.execDetached(["auxo-settings", p.page]) })
        for (const x of actions)
            if ((x.t + " " + x.k).toLowerCase().indexOf(ql) >= 0) out.push({ icon: x.icon, t: x.t, s: "Action", run: x.run })
        for (const m of moods)
            if (("mood theme colour color " + m.t + " " + m.k).toLowerCase().indexOf(ql) >= 0)
                out.push({ icon: "colors-swatch", t: "Theme: " + m.t, s: "Accent colour and wallpaper",
                           run: () => Quickshell.execDetached(["auxo-tweak", "mood", m.n]) })
        for (const f of files) out.push({ icon: f.dir ? "folder" : "file", t: f.name, s: f.path, run: () => Quickshell.execDetached(["xdg-open", f.path]) })
        out.push({ icon: "earth", t: "Search the web for “" + q + "”", s: "DuckDuckGo",
                   run: () => Quickshell.execDetached(["xdg-open", "https://duckduckgo.com/?q=" + encodeURIComponent(q)]) })
        return out
    }
    function assistRow(x) {
        return { icon: x.answer ? "info-box" : "zap", t: x.title, s: x.sub || (x.answer ? "Axo" : "Axo does it for you"),
                 run: () => { if (x.argv) Quickshell.execDetached(x.argv); else if (x.answer) Quickshell.execDetached(["notify-send", "-a", "Axo", x.title]) } }
    }
    Timer { id: assistTimer; interval: 160
            onTriggered: { const q = win.query.trim().replace(/^\?/, "").trim()
                           if (q.length >= 3 && !win.query.startsWith(">")) { assistProc.running = false; assistProc.running = true } } }
    Process {
        id: assistProc
        command: ["auxo-assist", "--json", win.query.trim().replace(/^\?/, "").trim() || "-"]
        stdout: StdioCollector {
            onStreamFinished: { try { win.assist = JSON.parse(text).actions || [] } catch (e) { win.assist = [] }
                                win.results = win.build() }
        }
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
        opacity: Shell.launcher ? (Theme.pixel ? 0.62 : 0.38) : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        MouseArea { anchors.fill: parent; onClicked: Shell.launcher = false }
    }

    Panel {
        id: panel
        title: "Launcher"
        width: Math.min(parent.width - 80, 780)
        height: 560
        anchors.centerIn: parent
        anchors.verticalCenterOffset: Shell.launcher ? -20 : 0
        opacity: Shell.launcher ? 1 : 0
        scale: Shell.launcher ? 1 : Theme.popFrom
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on anchors.verticalCenterOffset { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        MouseArea { anchors.fill: parent }       // clicks inside don't close it

        // search
        Rectangle {
            id: searchBox
            anchors { top: parent.top; left: parent.left; right: parent.right; margins: 20 }
            height: 54; radius: Theme.pixel ? 0 : height / 2
            color: Theme.pixel ? Theme.bg2 : Theme.alpha(Theme.fg, 0.07)
            border.width: Theme.pixel ? Theme.stroke : 1
            border.color: Theme.pixel ? (input.activeFocus ? Theme.accent : Theme.line) : Theme.alpha(Theme.accent, input.activeFocus ? 0.55 : 0)
            Icon { id: sicon; name: "search"; size: 22; color: Theme.muted
                   anchors { left: parent.left; leftMargin: Theme.pixel ? 16 : 20; verticalCenter: parent.verticalCenter } }
            TextInput {
                id: input
                anchors { left: sicon.right; leftMargin: 14; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                color: Theme.fg; font.family: Theme.font; font.pixelSize: Theme.pixel ? 22 : 20
                renderType: Theme.pixel ? Text.NativeRendering : Text.QtRendering
                selectionColor: Theme.accent; selectedTextColor: Theme.accentFg
                onTextChanged: win.query = text
                Keys.onEscapePressed: Shell.launcher = false
                Keys.onDownPressed: win.current = Math.min(win.results.length - 1, win.current + 1)
                Keys.onUpPressed: win.current = Math.max(0, win.current - 1)
                Keys.onReturnPressed: win.query ? win.run(win.current) : (Apps.recent[0] && (Shell.launcher = false, Apps.launch(Apps.recent[0])))
                Keys.onEnterPressed: Keys.onReturnPressed(event)
                PText {
                    visible: !input.text; anchors.verticalCenter: parent.verticalCenter
                    text: "Search apps, files and settings"
                    color: Theme.muted; font.pixelSize: Theme.pixel ? 18 : 19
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
                width: list.width; height: 56; radius: Theme.radius
                // the chosen row: a soft accent highlight (pixel look: a solid block, like an old computer)
                color: index === win.current ? Theme.selected : rm.containsMouse ? Theme.hover : "transparent"
                Rectangle { visible: Theme.pixel && index === win.current; width: 6; height: parent.height; color: Theme.accent }
                Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                Item {
                    id: ic; width: 36; height: 36
                    anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
Image { anchors.fill: parent; visible: !!modelData.app; asynchronous: true
                            source: modelData.app ? Quickshell.iconPath(modelData.app.icon, "application-x-executable") : "" }
                    Icon { anchors.centerIn: parent; visible: !modelData.app; name: modelData.icon || "frame"; size: 24
                           color: index === win.current ? Theme.selectedText : Theme.fg }
                }
                Column {
                    anchors { left: ic.right; leftMargin: 14; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    PText { width: parent.width; text: modelData.t; font.pixelSize: Theme.textL - 2; font.weight: Font.Medium
                            color: index === win.current ? Theme.selectedText : Theme.fg }
                    PText { width: parent.width; text: modelData.s || ""; font.pixelSize: Theme.textS
                            color: index === win.current ? Theme.alpha(Theme.selectedText, 0.7) : Theme.muted }
                }
                MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onEntered: win.current = index; onClicked: win.run(index) }
            }
            PText { anchors.centerIn: parent; visible: win.results.length === 0; text: "Nothing found"; color: Theme.muted }
        }

        // ── nothing typed: your apps, and a line on what else the box can do
        Item {
            visible: win.query === ""
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; margins: 20 }
            PText { id: appsTitle; text: Theme.pixel ? "Apps" : "All apps"; color: Theme.muted; font.pixelSize: Theme.textS
                    font.weight: Font.Medium; leftPadding: Theme.pixel ? 0 : 6 }
            GridView {
                id: appGrid
                anchors { top: appsTitle.bottom; topMargin: 10; left: parent.left; right: parent.right; bottom: hints.top; bottomMargin: 16 }
                clip: true
                cellWidth: width / 6; cellHeight: height / Math.max(1, Math.floor(height / 96))
                boundsBehavior: Flickable.StopAtBounds
                // the ones you use most first, then every other app A to Z
                model: { const r = Apps.recent.slice(0, 6), ids = r.map(a => a.id)
                         return r.concat(Apps.all.filter(a => ids.indexOf(a.id) < 0).sort((x, y) => x.name.localeCompare(y.name))) }
                delegate: Item {
                    required property var modelData
                    width: appGrid.cellWidth; height: appGrid.cellHeight
                    Rectangle {
                        anchors { fill: parent; margins: 4 }
                        radius: Theme.radius + 4
                        border.width: Theme.pixel && am.containsMouse ? Theme.stroke : 0; border.color: Theme.line
                        color: am.containsMouse ? Theme.hover : "transparent"
                        scale: am.pressed ? 0.95 : 1
                        Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
                        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                        Image { id: ai; width: 44; height: 44; anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 14 }
                                source: Quickshell.iconPath(modelData.icon, "application-x-executable"); asynchronous: true }
                        PText { anchors { top: ai.bottom; topMargin: 10; horizontalCenter: parent.horizontalCenter }
                                width: parent.width - 10; horizontalAlignment: Text.AlignHCenter; text: modelData.name; font.pixelSize: Theme.textS }
                        MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: { Shell.launcher = false; Apps.launch(modelData) } }
                    }
                }
            }
            Row {   // what else the search box does
                id: hints
                anchors { left: parent.left; bottom: parent.bottom }
                spacing: 22
                Repeater {
                    model: [["=", "maths"], [">", "run a command"], ["?", "tell Axo what to do"]]
                    Row {
                        required property var modelData
                        spacing: 8
                        Rectangle { width: 24; height: 24; radius: Theme.radiusSmall
                                    color: Theme.pixel ? Theme.bg3 : Theme.alpha(Theme.fg, 0.08)
                                    border.width: Theme.pixel ? Theme.stroke : 0; border.color: Theme.line
                                    PText { anchors.centerIn: parent; text: modelData[0]; font.pixelSize: Theme.textS; color: Theme.fg } }
                        PText { anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; color: Theme.muted; font.pixelSize: Theme.textS }
                    }
                }
            }
        }
    }
}
