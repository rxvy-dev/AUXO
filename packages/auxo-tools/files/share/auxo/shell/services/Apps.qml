pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Installed apps, the ones you use most, and search.
Singleton {
    id: root
    readonly property var all: DesktopEntries.applications.values.filter(a => !a.noDisplay)
                                 .sort((a, b) => a.name.localeCompare(b.name))
    property var usage: ({})
    readonly property var recent: all.slice().filter(a => usage[a.id]).sort((a, b) => usage[b.id] - usage[a.id])
                                   .concat(all.filter(a => !usage[a.id] && root.starter.indexOf(a.id) >= 0)).slice(0, 8)
    // Quickshell's desktop ids have no ".desktop"
    readonly property var starter: ["auxo-files", "auxo-browser", "kitty", "auxo-store", "auxo-settings", "steam",
                                    "com.discordapp.Discord", "auxo-monitor", "org.xfce.thunar", "auxo-welcome"]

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
        return all.map(a => ({ a: a, s: score(a, q) + Math.min(10, usage[a.id] || 0) })).filter(x => x.s > 10)
                  .sort((x, y) => y.s - x.s).slice(0, 8).map(x => x.a)
    }
    function byId(id) {
        id = (id || "").replace(/\.desktop$/, "")
        return id ? (DesktopEntries.byId(id) || DesktopEntries.heuristicLookup(id)) : null
    }
}
