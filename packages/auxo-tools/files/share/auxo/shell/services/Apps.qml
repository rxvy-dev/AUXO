pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Installed apps, the ones you use most, and search.
Singleton {
    id: root
    // helpers that come with other apps and that nobody opens from a menu (they still open from their
    // apps, and still show when you search for them by name)
    readonly property var clutter: ["foot-server", "footclient", "xfce4-about", "blueman-adapters", "thunar-bulk-rename",
        "thunar-settings", "nm-connection-editor", "avahi-discover", "bssh", "bvnc", "lstopo", "qv4l2", "qvidcap",
        "designer", "assistant", "linguist", "qdbusviewer", "org.kde.kuserfeedback-console", "cmake-gui", "vim", "nvim",
        "gvim", "xterm", "uxterm", "electron", "jconsole-java", "jshell-java", "rofi", "rofi-theme-selector",
        "org.freedesktop.IBus.Setup", "ibus-setup", "mpv", "htop", "btop", "yelp", "gcr-prompter", "gcr-viewer",
        "org.gnome.Evince-previewer", "xdg-desktop-portal-gtk", "polkit-gnome-authentication-agent-1",
        "org.pulseaudio.pavucontrol", "pavucontrol-qt", "auxo-installer-tui", "kvantummanager", "qt5ct", "qt6ct",
        "nwg-look", "lxappearance", "gammastep", "gammastep-indicator", "redshift", "redshift-gtk"]
    property var hidden: []          // the ones you hid (right-click → Hide from the launcher)
    readonly property bool live: Quickshell.env("AUXO_LIVE") === "1"
    readonly property var everything: DesktopEntries.applications.values.filter(a => !a.noDisplay)
                                 .sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()))
    readonly property var all: everything.filter(a => root.clutter.indexOf(a.id) < 0 && root.hidden.indexOf(a.id) < 0
                                                      && (root.live || (a.id !== "auxo-installer" && a.id !== "auxo-install")))
    // the launcher's tabs, from each app's desktop categories
    readonly property var groups: [
        { k: "all", t: "All" }, { k: "games", t: "Games" }, { k: "internet", t: "Internet" }, { k: "media", t: "Media" },
        { k: "work", t: "Work" }, { k: "create", t: "Create" }, { k: "system", t: "System" }]
    function group(app) {
        const c = (app.categories || []).join(";")
        if (/Game/.test(c)) return "games"
        if (/WebBrowser|Network|Email|Chat|InstantMessaging|P2P|FileTransfer/.test(c)) return "internet"
        if (/AudioVideo|Audio|Video|Player|Music|TV/.test(c)) return "media"
        if (/Office|Education|Science|WordProcessor|Spreadsheet|Calendar|ContactManagement|Finance/.test(c)) return "work"
        if (/Graphics|Development|IDE|TextEditor|3DGraphics|Photography|Building/.test(c)) return "create"
        return "system"
    }
    function inGroup(k) { return k === "all" ? all : all.filter(a => group(a) === k) }
    FileView {
        path: Quickshell.env("HOME") + "/.config/auxo/launcher-hidden"
        watchChanges: true; printErrors: false
        onFileChanged: reload()
        onLoaded: root.hidden = text().split("\n").map(l => l.trim().replace(/\.desktop$/, "")).filter(l => l && !l.startsWith("#"))
        onLoadFailed: root.hidden = []
    }
    function hide(app) {
        if (!app) return
        Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.config/auxo\" && echo \"$1\" >> \"$HOME/.config/auxo/launcher-hidden\"", "sh", app.id])
        hidden = hidden.concat([app.id])
    }
    function unhideAll() { Quickshell.execDetached(["rm", "-f", Quickshell.env("HOME") + "/.config/auxo/launcher-hidden"]); hidden = [] }
    property var usage: ({})
    readonly property var recent: all.slice().filter(a => usage[a.id]).sort((a, b) => usage[b.id] - usage[a.id])
                                   .concat(all.filter(a => !usage[a.id] && root.starter.indexOf(a.id) >= 0)).slice(0, 8)
    // Quickshell's desktop ids have no ".desktop"
    readonly property var starter: ["auxo-files", "auxo-browser", "kitty", "auxo-store", "auxo-settings", "steam",
                                    "dev.vencord.Vesktop", "com.discordapp.Discord", "auxo-monitor", "org.xfce.thunar", "auxo-welcome"]

    FileView {
        id: store
        path: Quickshell.env("HOME") + "/.local/state/auxo/app-usage.json"
        printErrors: false
        onLoaded: { try { root.usage = JSON.parse(text()) } catch (e) { root.usage = {} } }
    }

    function launch(app) {
        if (!app) return
        const u = Object.assign({}, usage)
        u[app.id] = (u[app.id] || 0) + 1
        usage = u
        Quickshell.execDetached(["sh", "-c", "mkdir -p \"$HOME/.local/state/auxo\""])
        store.setText(JSON.stringify(u))
        app.execute()
    }

    function score(app, q) {
        const n = app.name.toLowerCase()
        if (n === q) return 100
        if (n.startsWith(q)) return 80
        if (n.split(/[ -]/).some(w => w.startsWith(q))) return 60
        if (n.indexOf(q) >= 0) return 40
        const extra = ((app.genericName || "") + " " + (app.keywords || []).join(" ") + " " + (app.comment || "")).toLowerCase()
        if (extra.indexOf(q) >= 0) return 20
        // letters in order ("fx" → firefox)
        let i = 0
        for (const ch of n) if (ch === q[i]) i++
        return i === q.length ? 10 : 0
    }
    function search(q) {
        q = q.toLowerCase().trim()
        if (!q) return []
        return everything.map(a => ({ a: a, s: score(a, q) + Math.min(10, usage[a.id] || 0) - (all.indexOf(a) < 0 ? 30 : 0) }))
                  .filter(x => x.s > 10)
                  .sort((x, y) => y.s - x.s).slice(0, 8).map(x => x.a)
    }
    function byId(id) {
        id = (id || "").replace(/\.desktop$/, "")
        return id ? (DesktopEntries.byId(id) || DesktopEntries.heuristicLookup(id)) : null
    }
}
