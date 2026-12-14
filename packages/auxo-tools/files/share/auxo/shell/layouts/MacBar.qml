import QtQuick
import Quickshell
import Quickshell.Wayland
import Quickshell.Services.SystemTray
import qs
import qs.components
import qs.island
import qs.services

// The Mac layout's menu bar, built like macOS's: thin frosted glass across the top, the logo
// menu, the focused app's name in bold and its menus; on the right the tray, status icons, the
// Control Center glyph and the date and time. Text uses Inter (macOS-like), not the pixel font.
PanelWindow {
    id: bar
    required property var modelData
    screen: modelData
    anchors { top: true; left: true; right: true }
    implicitHeight: 28
    color: Theme.alpha(Theme.bg, Theme.macGlass ? Theme.glassAlpha * 0.72 : 0.42)   // Hyprland blurs it (layerrule auxo-menubar)
    WlrLayershell.namespace: "auxo-menubar"

    readonly property string sans: "Inter"
    readonly property var active: ToplevelManager.activeToplevel
    readonly property string appName: active ? (Apps.byId(active.appId) || { name: active.appId || "Finder" }).name : "Auxo Files"

    function hypr(args) { Quickshell.execDetached(["hyprctl", "dispatch"].concat(args)) }
    // About This PC: a floating window, like the Mac's
    function about() { Quickshell.execDetached(["sh", "-c", "hyprctl dispatch exec '[float; center] auxo-about --mac' >/dev/null 2>&1 || auxo-about --mac"]) }
    function open(cmd) { Quickshell.execDetached(["sh", "-c", cmd]) }

    // the menus every app gets (the compositor does the work, so they mean something everywhere)
    readonly property var menus: [
        { t: "File", items: [
            { t: "New Window", icon: "plus", run: () => { const a = bar.active && Apps.byId(bar.active.appId); if (a) Apps.launch(a) } },
            { t: "Open Auxo Files", icon: "folder", run: () => bar.open("auxo-files") },
            { sep: true },
            { t: "Close Window", icon: "close", key: "⌘Q", run: () => bar.hypr(["killactive"]) } ] },
        { t: "Edit", items: [
            { t: "Clipboard History", icon: "copy", key: "⇧⌘V", run: () => bar.open("auxo-clipboard || cliphist list | wofi --dmenu | cliphist decode | wl-copy") },
            { sep: true },
            { t: "Emoji & Symbols", icon: "heart", key: "⌘.", run: () => bar.open("rofimoji") } ] },
        { t: "View", items: [
            { t: "Enter Full Screen", icon: "expand", key: "⌘F", run: () => bar.hypr(["fullscreen", "0"]) },
            { t: "Float / Tile", icon: "layout", key: "⌘V", run: () => bar.hypr(["togglefloating"]) },
            { sep: true },
            { t: "Mission Control", icon: "grid-3x3", run: () => bar.open("auxo-overview") } ] },
        { t: "Window", items: [
            { t: "Minimize", icon: "minus", run: () => bar.hypr(["movetoworkspacesilent", "special:minimized"]) },
            { t: "Show Minimized", icon: "eye", run: () => bar.hypr(["togglespecialworkspace", "minimized"]) },
            { t: "Center", icon: "frame", run: () => bar.hypr(["centerwindow"]) },
            { sep: true },
            { t: "Next Desktop", icon: "arrow-right", run: () => bar.hypr(["workspace", "e+1"]) } ] },
        { t: "Help", items: [
            { t: "Keyboard Shortcuts", icon: "keyboard", key: "⌘/", run: () => bar.open("auxo-keys") },
            { t: "Ask Axo (terminal)", icon: "message", run: () => bar.open("kitty -e sh -c 'axo; exec $SHELL' || foot sh -c 'axo; exec $SHELL'") },
            { t: "Auxo Settings", icon: "sliders", run: () => bar.open("auxo-settings") } ] },
    ]

    Menu { id: dropdown; above: false }

    Row {
        anchors { left: parent.left; leftMargin: 14; verticalCenter: parent.verticalCenter }
        spacing: 2
        // the logo menu (like the Apple menu)
        Item {
            width: 30; height: 22
            Rectangle { anchors.fill: parent; radius: Theme.radiusSmall; color: lm.containsMouse ? Theme.alpha(Theme.fg, 0.14) : "transparent" }
            AuxoLogo { width: 15; height: 15; anchors.centerIn: parent }
            MouseArea {
                id: lm; anchors.fill: parent; hoverEnabled: true
                onClicked: {
                    // the Apple menu, as on a Mac
                    dropdown.items = [
                        { t: "About This PC", icon: "info-box", run: () => bar.about() },
                        { sep: true },
                        { t: "System Settings…", icon: "sliders", key: "⌘I", run: () => bar.open("auxo-settings") },
                        { t: "App Store…", icon: "download", run: () => bar.open("auxo-store") },
                        { sep: true },
                        { t: "Force Quit…", icon: "close", run: () => bar.open("hyprctl kill") },
                        { sep: true },
                        { t: "Sleep", icon: "moon", run: () => bar.open("loginctl suspend") },
                        { t: "Restart…", icon: "refresh", run: () => Shell.togglePower(bar.screen) },
                        { t: "Shut Down…", icon: "power", run: () => Shell.togglePower(bar.screen) },
                        { sep: true },
                        { t: "Lock Screen", icon: "lock", key: "⌘L", run: () => bar.open("hyprlock") },
                        { t: "Log Out " + User.name + "…", icon: "logout", key: "⇧⌘E", run: () => Shell.togglePower(bar.screen) } ]
                    dropdown.openAt(parent)
                }
            }
        }
        // the focused app, bold
        Item {
            width: appText.implicitWidth + 18; height: 22
            Rectangle { anchors.fill: parent; radius: Theme.radiusSmall; color: am.containsMouse ? Theme.alpha(Theme.fg, 0.14) : "transparent" }
            Text { id: appText; anchors.centerIn: parent; text: bar.appName; color: Theme.fg
                   font { family: bar.sans; pixelSize: 13; weight: Font.Bold } }
            MouseArea { id: am; anchors.fill: parent; hoverEnabled: true
                        onClicked: { dropdown.items = [
                            { t: "About " + bar.appName, icon: "info-box", off: true, run: () => {} },
                            { sep: true },
                            { t: "Settings…", icon: "sliders", key: "⌘,", run: () => bar.open("auxo-settings") },
                            { sep: true },
                            { t: "Hide " + bar.appName, icon: "eye", run: () => bar.hypr(["movetoworkspacesilent", "special:minimized"]) },
                            { t: "Show All", icon: "eye", run: () => bar.hypr(["togglespecialworkspace", "minimized"]) },
                            { sep: true },
                            { t: "Quit " + bar.appName, icon: "close", key: "⌘Q", run: () => bar.hypr(["killactive"]) } ]
                            dropdown.openAt(parent) } }
        }
        Repeater {
            model: bar.menus
            Item {
                required property var modelData
                width: mt.implicitWidth + 18; height: 22
                Rectangle { anchors.fill: parent; radius: Theme.radiusSmall; color: mm.containsMouse ? Theme.alpha(Theme.fg, 0.14) : "transparent" }
                Text { id: mt; anchors.centerIn: parent; text: modelData.t; color: Theme.fg
                       font { family: bar.sans; pixelSize: 13; weight: Font.Medium } }
                MouseArea { id: mm; anchors.fill: parent; hoverEnabled: true
                            onClicked: { dropdown.items = modelData.items; dropdown.openAt(parent) } }
            }
        }
    }

    Row {
        anchors { right: parent.right; rightMargin: 14; verticalCenter: parent.verticalCenter }
        spacing: 14
        Repeater {
            model: SystemTray.items
            TrayIcon { required property var modelData; item: modelData; barWindow: bar
                       width: 15; height: 15; anchors.verticalCenter: parent.verticalCenter }
        }
        StatusIcons { size: 15; anchors.verticalCenter: parent.verticalCenter }
        // the Control Center glyph: two switches
        Item {
            width: 18; height: 16; anchors.verticalCenter: parent.verticalCenter
            Column {
                anchors.centerIn: parent; spacing: 3
                Rectangle { width: 16; height: 6; radius: Theme.pixel ? 0 : 2; color: "transparent"; border.color: Theme.fg; border.width: 1.4
                            Rectangle { width: 4; height: 4; radius: Theme.pixel ? 0 : 1; color: Theme.fg; x: 1; anchors.verticalCenter: parent.verticalCenter } }
                Rectangle { width: 16; height: 6; radius: Theme.pixel ? 0 : 2; color: "transparent"; border.color: Theme.fg; border.width: 1.4
                            Rectangle { width: 4; height: 4; radius: Theme.pixel ? 0 : 1; color: Theme.fg; x: 11; anchors.verticalCenter: parent.verticalCenter } }
            }
            MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor; onClicked: Shell.toggleControl("main", bar.screen) }
        }
        Text {
            SystemClock { id: clk; precision: SystemClock.Minutes }
            anchors.verticalCenter: parent.verticalCenter
            text: Qt.formatDateTime(clk.date, Config.twelveHour ? "ddd d MMM  h:mm AP" : "ddd d MMM  HH:mm")
            color: Theme.fg
            font { family: bar.sans; pixelSize: 13; weight: Font.Medium }
            MouseArea { anchors.fill: parent; anchors.margins: -6; onClicked: Shell.toggleControl("main", bar.screen) }
        }
    }
}
