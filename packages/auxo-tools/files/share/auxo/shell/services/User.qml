pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Who's here: your name (from the account), your picture (~/.face) and how long the PC has been up,
// for the launcher, quick settings and the power menu.
Singleton {
    id: root
    readonly property string login: Quickshell.env("USER") || "you"
    property string realName: ""
    readonly property string name: realName || (login.charAt(0).toUpperCase() + login.slice(1))
    readonly property string first: name.split(" ")[0]
    readonly property string initial: name.charAt(0).toUpperCase()
    property string face: ""
    property string uptime: ""

    Process {
        running: true
        command: ["sh", "-c", "getent passwd \"$USER\" | cut -d: -f5 | cut -d, -f1; for f in \"$HOME/.face\" \"$HOME/.face.icon\" \"/var/lib/AccountsService/icons/$USER\"; do [ -s \"$f\" ] && { echo \"$f\"; break; }; done"]
        stdout: StdioCollector {
            onStreamFinished: {
                const l = text.split("\n")
                root.realName = (l[0] || "").trim()
                root.face = (l[1] || "").trim()
            }
        }
    }
    FileView { id: up; path: "/proc/uptime"; printErrors: false }
    Timer {
        interval: 60000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            up.reload()
            const s = Math.floor(parseFloat(up.text()) || 0), d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60)
            root.uptime = d ? d + "d " + h + "h" : h ? h + "h " + m + "m" : m + "m"
        }
    }
}
