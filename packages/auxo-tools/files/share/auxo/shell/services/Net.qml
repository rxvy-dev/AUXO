pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io

// Wi-Fi and wired state through nmcli (NetworkManager): read every few seconds, change on demand.
Singleton {
    id: root
    property bool wifiOn: true
    property string kind: "none"            // wifi | ethernet | none
    property string name: ""
    property int strength: 0
    property var networks: []               // [{ssid, signal, secure, active}]
    readonly property string icon: kind === "ethernet" ? "computer" : kind === "wifi" ? "wifi" : "close"
    readonly property string label: kind === "wifi" ? name : kind === "ethernet" ? "Wired" : wifiOn ? "Not connected" : "Wi-Fi off"

    Process {
        id: poll
        command: ["sh", "-c", "nmcli -t -f WIFI radio 2>/dev/null; nmcli -t -f TYPE,STATE,CONNECTION device 2>/dev/null; nmcli -t -f IN-USE,SIGNAL dev wifi list --rescan no 2>/dev/null | grep '^\\*'"]
        stdout: StdioCollector {
            onStreamFinished: {
                const lines = text.trim().split("\n")
                root.wifiOn = (lines[0] || "") === "enabled"
                let kind = "none", name = "", strength = 0
                for (const l of lines.slice(1)) {
                    const f = l.split(":")
                    if (f[0] === "*") { strength = parseInt(f[1]) || 0; continue }
                    if (f[1] !== "connected") continue
                    if (f[0] === "ethernet" && kind !== "ethernet") { kind = "ethernet"; name = f.slice(2).join(":") }
                    else if (f[0] === "wifi" && kind === "none") { kind = "wifi"; name = f.slice(2).join(":") }
                }
                root.kind = kind; root.name = name; root.strength = strength
            }
        }
    }
    Process {
        id: scan
        command: ["nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list"]
        stdout: StdioCollector {
            onStreamFinished: {
                const seen = {}, out = []
                for (const l of text.trim().split("\n")) {
                    const f = l.replace(/\\:/g, "\u0001").split(":").map(x => x.replace(/\u0001/g, ":"))
                    if (f.length < 4 || !f[1] || seen[f[1]]) continue
                    seen[f[1]] = true
                    out.push({ ssid: f[1], signal: parseInt(f[2]) || 0, secure: f[3] !== "" && f[3] !== "--", active: f[0] === "*" })
                }
                root.networks = out.sort((a, b) => b.active - a.active || b.signal - a.signal).slice(0, 12)
            }
        }
    }
    Timer { interval: 5000; running: true; repeat: true; triggeredOnStart: true; onTriggered: poll.running = true }

    function refresh() { poll.running = true }
    function scanNetworks() { scan.running = true }
    function setWifi(on) { Quickshell.execDetached(["nmcli", "radio", "wifi", on ? "on" : "off"]); wifiOn = on; refreshSoon.restart() }
    function connect(ssid) { Quickshell.execDetached(["sh", "-c", "nmcli connection up id \"$1\" || nmcli dev wifi connect \"$1\"", "sh", ssid]); refreshSoon.restart() }
    Timer { id: refreshSoon; interval: 1500; onTriggered: { root.refresh(); root.scanNetworks() } }
}
