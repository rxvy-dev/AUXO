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
// with nothing typed: your most used apps. It takes each layout's look:
//   Mac:     Spotlight (Super): a search bar high up the screen; results drop down under it
//   Windows: Search (the taskbar's search box, or typing in Start): where Start opens, top apps first
//   others:  the Auxo command center, in the middle of the screen
PanelWindow {
    id: win
    readonly property string look: Config.layout === "mac" ? "spotlight" : Config.layout === "windows" ? "windows" : "auxo"
    visible: Shell.launcher || panel.opacity > 0
    screen: Shell.at || Config.mainScreens()[0] || null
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
        opacity: Shell.launcher && win.look === "auxo" ? (Theme.pixel ? 0.62 : 0.38) : 0
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        MouseArea { anchors.fill: parent; onClicked: Shell.launcher = false }
    }

    Panel {
        id: panel
        title: "Launcher"
        width: win.look === "spotlight" ? Math.min(parent.width - 80, 700)
             : win.look === "windows" ? Math.min(parent.width - 24, 660) : Math.min(parent.width - 80, 860)
        height: win.look === "spotlight" ? 74 + (win.query !== "" ? Math.min(list.contentHeight + 18, 470) : 0)
              : win.look === "windows" ? Math.min(parent.height - 86, 720) : Math.min(parent.height - 80, 660)
        radius: Theme.pixel ? 0 : win.look === "spotlight" ? 18 : win.look === "windows" ? 10 : Theme.radiusBig
        x: (parent.width - width) / 2
        // Spotlight sits high up; Windows Search where Start opens, above the 50 px taskbar
        y: (win.look === "spotlight" ? parent.height * 0.2
            : win.look === "windows" ? parent.height - height - 62 : (parent.height - height) / 2 - 20) + lift
        property real lift: Shell.launcher ? 0 : (win.look === "windows" ? 40 : 20)
        opacity: Shell.launcher ? 1 : 0
        scale: Shell.launcher || win.look === "windows" ? 1 : Theme.popFrom
        Behavior on opacity { NumberAnimation { duration: Theme.normal; easing.type: Theme.fade } }
        Behavior on scale { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on lift { NumberAnimation { duration: Theme.slow; easing.type: Theme.easing } }
        Behavior on height { enabled: win.look === "spotlight"; NumberAnimation { duration: Theme.fast; easing.type: Theme.easing } }
        MouseArea { anchors.fill: parent }       // clicks inside don't close it

        // search
        Rectangle {
            id: searchBox
            anchors { top: parent.top; left: parent.left; right: parent.right
                      margins: win.look === "spotlight" ? 10 : 20; leftMargin: win.look === "windows" ? 32 : anchors.margins
                      rightMargin: win.look === "windows" ? 32 : anchors.margins; topMargin: win.look === "windows" ? 26 : anchors.margins }
            height: win.look === "spotlight" ? 54 : win.look === "windows" ? 40 : 54
            radius: Theme.pixel ? 0 : height / 2
            // Spotlight: the whole panel is the search bar, so the field itself has no box
            color: Theme.pixel ? Theme.bg2 : win.look === "spotlight" ? "transparent" : Theme.alpha(Theme.fg, 0.06)
            border.width: win.look === "spotlight" && !Theme.pixel ? 0 : Theme.pixel ? Theme.stroke : 1
            border.color: Theme.pixel ? (input.activeFocus ? Theme.accent : Theme.line) : Theme.alpha(Theme.fg, win.look === "windows" ? 0.1 : 0.08)
            Rectangle {     // Windows: the accent line along the bottom of the box
                visible: win.look === "windows" && !Theme.pixel
                anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter }
                width: parent.width - 2 * parent.radius; height: 2; color: Theme.accent
            }
            Icon { id: sicon; name: "search"; size: win.look === "spotlight" ? 26 : win.look === "windows" ? 16 : 22; color: Theme.muted
                   anchors { left: parent.left; leftMargin: Theme.pixel ? 16 : 20; verticalCenter: parent.verticalCenter } }
            TextInput {
                id: input
                anchors { left: sicon.right; leftMargin: 14; right: parent.right; rightMargin: 16; verticalCenter: parent.verticalCenter }
                color: Theme.fg; font.family: Theme.font
                font.pixelSize: Theme.pixel ? 22 : win.look === "spotlight" ? 26 : win.look === "windows" ? Theme.text : 20
                font.weight: win.look === "spotlight" ? Font.Light : Font.Normal
                renderType: Theme.pixel ? Text.NativeRendering : Text.QtRendering
                selectionColor: Theme.accent; selectedTextColor: Theme.accentFg
                onTextChanged: win.query = text
                Keys.onEscapePressed: { if (input.text) input.text = ""; else Shell.launcher = false }
                Keys.onTabPressed: { const g = Apps.groups; win.group = g[(g.findIndex(x => x.k === win.group) + 1) % g.length].k }
                Keys.onDownPressed: win.current = Math.min(win.results.length - 1, win.current + 1)
                Keys.onUpPressed: win.current = Math.max(0, win.current - 1)
                Keys.onReturnPressed: win.query ? win.run(win.current) : (Apps.recent[0] && (Shell.launcher = false, Apps.launch(Apps.recent[0])))
                Keys.onEnterPressed: Keys.onReturnPressed(event)
                PText {
                    visible: !input.text; anchors.verticalCenter: parent.verticalCenter
                    text: win.look === "spotlight" ? "Spotlight Search"
                        : win.look === "windows" ? "Search for apps, settings and documents" : "Search apps, files and settings"
                    color: Theme.muted
                    font.pixelSize: Theme.pixel ? 18 : win.look === "spotlight" ? 26 : win.look === "windows" ? Theme.text : 19
                    font.weight: input.font.weight
                }
            }
        }

        Rectangle {     // Spotlight: a hairline between the search bar and the results
            visible: win.look === "spotlight" && win.query !== ""
            anchors { top: searchBox.bottom; topMargin: 9; left: parent.left; right: parent.right }
            height: 1; color: Theme.alpha(Theme.fg, 0.1)
        }
        // ── results
        ListView {
            id: list
            visible: win.query !== ""
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: parent.bottom
                      margins: win.look === "spotlight" ? 10 : 20; leftMargin: win.look === "windows" ? 32 : anchors.margins
                      rightMargin: win.look === "windows" ? 32 : anchors.margins }
            clip: true; spacing: win.look === "spotlight" ? 2 : 4
            model: win.results
            currentIndex: win.current
            highlightMoveDuration: Theme.fast
            delegate: Rectangle {
                required property var modelData
                required property int index
                width: list.width; height: win.look === "spotlight" ? 46 : 56
                radius: win.look === "spotlight" ? 8 : Theme.radius
                // the chosen row: a soft accent highlight (pixel look: a solid block, like an old computer)
                color: index === win.current ? Theme.selected : rm.containsMouse ? Theme.hover : "transparent"
                Rectangle { visible: Theme.pixel && index === win.current; width: 6; height: parent.height; color: Theme.accent }
                Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                Item {
                    id: ic; width: win.look === "spotlight" ? 28 : 36; height: width
                    anchors { left: parent.left; leftMargin: 12; verticalCenter: parent.verticalCenter }
Image { anchors.fill: parent; visible: !!modelData.app; asynchronous: true
                            source: modelData.app ? Quickshell.iconPath(modelData.app.icon, "application-x-executable") : "" }
                    Icon { anchors.centerIn: parent; visible: !modelData.app; name: modelData.icon || "frame"; size: 24
                           color: index === win.current ? Theme.selectedText : Theme.fg }
                }
                Column {
                    anchors { left: ic.right; leftMargin: 14; right: parent.right; rightMargin: 12; verticalCenter: parent.verticalCenter }
                    PText { width: parent.width; text: modelData.t; font.pixelSize: win.look === "spotlight" ? Theme.text : Theme.textL - 2
                            font.weight: Font.Medium
                            color: index === win.current ? Theme.selectedText : Theme.fg }
                    PText { width: parent.width; text: modelData.s || ""; font.pixelSize: Theme.textS
                            visible: win.look !== "spotlight" || index === win.current
                            color: index === win.current ? Theme.alpha(Theme.selectedText, 0.7) : Theme.muted }
                }
                MouseArea { id: rm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                            onEntered: win.current = index; onClicked: win.run(index) }
            }
            PText { anchors.centerIn: parent; visible: win.results.length === 0; text: "Nothing found"; color: Theme.muted }
        }

        // ── nothing typed: tabs, your pinned apps, every app; you and the power buttons at the bottom
        Item {
            id: home
            visible: win.query === "" && win.look === "auxo"
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: footer.top
                      topMargin: 14; leftMargin: 20; rightMargin: 20; bottomMargin: 8 }
            Row {   // the tabs
                id: tabs
                spacing: 6
                Repeater {
                    model: Apps.groups.filter(g => g.k === "all" || Apps.inGroup(g.k).length > 0)
                    Rectangle {
                        required property var modelData
                        readonly property bool sel: win.group === modelData.k
                        height: 32; width: tl.implicitWidth + 28
                        radius: Theme.pixel ? 0 : height / 2
                        color: sel ? Theme.accent : tm.containsMouse ? Theme.hover : Theme.alpha(Theme.fg, Theme.pixel ? 0 : 0.05)
                        border.width: Theme.pixel ? Theme.stroke : 0; border.color: sel ? Theme.accent : Theme.line
                        Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
                        PText { id: tl; anchors.centerIn: parent; text: modelData.t; font.pixelSize: Theme.textS
                                font.weight: Font.Medium; color: sel ? Theme.accentFg : Theme.fg }
                        MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                    onClicked: win.group = modelData.k }
                    }
                }
            }
            Flickable {
                id: scroller
                anchors { top: tabs.bottom; topMargin: 14; left: parent.left; right: parent.right; bottom: parent.bottom }
                clip: true
                contentHeight: body.implicitHeight
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                Column {
                    id: body
                    width: scroller.width
                    spacing: 10
                    // pinned (the dock's apps) and the ones you use most, on the All tab
                    PText { visible: win.group === "all" && win.top.length > 0; text: "Pinned & frequent"
                            color: Theme.muted; font.pixelSize: Theme.textS; font.weight: Font.Medium; leftPadding: 4 }
                    Rectangle {
                        visible: win.group === "all" && win.top.length > 0
                        width: parent.width; height: 112
                        radius: Theme.pixel ? 0 : Theme.radiusBig
                        color: Theme.pixel ? Theme.bg2 : Theme.alpha(Theme.fg, 0.04)
                        border.width: Theme.pixel ? Theme.stroke : 1; border.color: Theme.alpha(Theme.fg, Theme.pixel ? 1 : 0.06)
                        Row {
                            anchors { centerIn: parent }
                            Repeater {
                                model: win.top
                                AppCell { required property var modelData; app: modelData; width: (body.width - 12) / 7; height: 100; big: true }
                            }
                        }
                    }
                    PText { text: win.group === "all" ? "All apps" : Apps.groups.find(g => g.k === win.group).t
                            color: Theme.muted; font.pixelSize: Theme.textS; font.weight: Font.Medium; leftPadding: 4; topPadding: 4 }
                    Grid {
                        id: grid
                        columns: 7
                        Repeater {
                            model: Apps.inGroup(win.group)
                            AppCell { required property var modelData; app: modelData; width: body.width / 7; height: 96 }
                        }
                    }
                    PText { visible: Apps.hidden.length > 0 && win.group === "all"
                            text: Apps.hidden.length + " hidden · show them again"; color: Theme.accent; font.pixelSize: Theme.textS
                            leftPadding: 4; topPadding: 6
                            MouseArea { anchors.fill: parent; cursorShape: Qt.PointingHandCursor; onClicked: Apps.unhideAll() } }
                }
            }
        }

        // ── Windows Search with nothing typed: your top apps
        Item {
            visible: win.query === "" && win.look === "windows"
            anchors { top: searchBox.bottom; left: parent.left; right: parent.right; bottom: parent.bottom
                      topMargin: 22; leftMargin: 32; rightMargin: 32 }
            PText { id: topHead; text: "Top apps"; leftPadding: 12; font.pixelSize: Theme.text; font.weight: Font.DemiBold }
            Grid {
                id: topGrid
                anchors { top: topHead.bottom; topMargin: 10; left: parent.left; right: parent.right }
                columns: 6
                Repeater {
                    model: win.top.slice(0, 6)
                    AppCell { required property var modelData; app: modelData; width: topGrid.width / 6; height: 96 }
                }
            }
            PText { anchors { top: topGrid.bottom; topMargin: 18; left: parent.left; leftMargin: 12 }
                    text: "Type to search apps, settings, files and the web.  = maths   > command   ? ask Axo"
                    color: Theme.muted; font.pixelSize: Theme.textS }
        }

        // ── you, what else the search box does, and the power buttons
        Rectangle {
            id: footer
            visible: win.look === "auxo"
            anchors { left: parent.left; right: parent.right; bottom: parent.bottom }
            height: visible ? 64 : 0
            color: Theme.pixel ? Theme.bg2 : "transparent"
            Rectangle { anchors { left: parent.left; right: parent.right; top: parent.top; leftMargin: Theme.pixel ? 0 : 20
                                  rightMargin: Theme.pixel ? 0 : 20 } height: Theme.pixel ? Theme.stroke : 1
                        color: Theme.pixel ? Theme.line : Theme.alpha(Theme.fg, 0.08) }
            Row {
                anchors { left: parent.left; leftMargin: 20; verticalCenter: parent.verticalCenter }
                spacing: 12
                Avatar { size: 36; anchors.verticalCenter: parent.verticalCenter }
                Column {
                    anchors.verticalCenter: parent.verticalCenter
                    PText { text: User.name; font.pixelSize: Theme.text; font.weight: Font.Medium }
                    PText { text: "up " + User.uptime; font.pixelSize: Theme.textS - 1; color: Theme.muted }
                }
            }
            Row {   // what else the search box does
                anchors.centerIn: parent
                spacing: 16
                Repeater {
                    model: [["=", "maths"], [">", "command"], ["?", "ask Axo"]]
                    Row {
                        required property var modelData
                        spacing: 6
                        Rectangle { width: 22; height: 22; radius: Theme.radiusSmall
                                    color: Theme.pixel ? Theme.bg3 : Theme.alpha(Theme.fg, 0.08)
                                    border.width: Theme.pixel ? Theme.stroke : 0; border.color: Theme.line
                                    PText { anchors.centerIn: parent; text: modelData[0]; font.pixelSize: Theme.textS - 1; color: Theme.fg } }
                        PText { anchors.verticalCenter: parent.verticalCenter; text: modelData[1]; color: Theme.muted; font.pixelSize: Theme.textS - 1 }
                    }
                }
            }
            Row {
                anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
                spacing: 4
                IconButton { icon: "settings-cog"; tip: "Settings"; onClicked: { Shell.launcher = false; Quickshell.execDetached(["auxo-settings"]) } }
                IconButton { icon: "lock"; tip: "Lock"; onClicked: { Shell.launcher = false; Quickshell.execDetached(["loginctl", "lock-session"]) } }
                IconButton { icon: "power"; tip: "Power"; onClicked: { Shell.launcher = false; Shell.power = true } }
            }
        }
    }

    // pinned first, then the ones you use most (up to 7)
    property string group: "all"
    readonly property var top: {
        const out = [], seen = {}
        for (const a of Pins.apps.concat(Apps.recent)) if (a && !seen[a.id] && Apps.all.indexOf(a) >= 0) { seen[a.id] = 1; out.push(a) }
        return out.slice(0, 7)
    }
    Connections { target: Shell; function onLauncherChanged() { if (Shell.launcher) { win.group = "all"; scroller.contentY = 0 } } }

    // one app: its icon and name; right-click for pin / hide
    component AppCell: Item {
        id: cell
        property var app
        property bool big: false
        Rectangle {
            anchors { fill: parent; margins: 3 }
            radius: Theme.pixel ? 0 : Theme.radius + 4
            border.width: Theme.pixel && am.containsMouse ? Theme.stroke : 0; border.color: Theme.line
            color: am.containsMouse ? Theme.hover : "transparent"
            scale: am.pressed ? 0.95 : 1
            Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
            Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
            Image { id: ai; width: cell.big ? 52 : 46; height: width
                    anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: cell.big ? 10 : 12 }
                    source: cell.app ? Quickshell.iconPath(cell.app.icon, "application-x-executable") : ""
                    sourceSize: Qt.size(width * 2, height * 2); asynchronous: true
                    scale: am.containsMouse && !Theme.pixel ? 1.06 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.normal; easing.type: Theme.easing } } }
            PText { anchors { top: ai.bottom; topMargin: 8; horizontalCenter: parent.horizontalCenter }
                    width: parent.width - 10; horizontalAlignment: Text.AlignHCenter; elide: Text.ElideRight
                    text: cell.app ? cell.app.name : ""; font.pixelSize: Theme.textS }
            Rectangle {   // pinned: a small dot
                visible: !cell.big && cell.app && Pins.has(cell.app.id)
                width: 5; height: 5; radius: Theme.pixel ? 0 : 3; color: Theme.accent
                anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom; bottomMargin: 4 }
            }
            MouseArea {
                id: am; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                acceptedButtons: Qt.LeftButton | Qt.RightButton
                onClicked: e => {
                    if (e.button === Qt.RightButton) {
                        appMenu.app = cell.app
                        appMenu.items = [
                            { t: "Open", icon: "external-link", run: () => { Shell.launcher = false; Apps.launch(cell.app) } },
                            Pins.has(cell.app.id) ? { t: "Unpin from the dock", icon: "minus", run: () => Pins.unpin(cell.app.id) }
                                                  : { t: "Pin to the dock", icon: "plus", run: () => Pins.pin(cell.app.id) },
                            { t: "Hide from the launcher", icon: "eye", run: () => Apps.hide(cell.app) }]
                        appMenu.openAt(cell)
                    } else { Shell.launcher = false; Apps.launch(cell.app) }
                }
            }
        }
    }
    Menu { id: appMenu; property var app: null; above: false }
}
