pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Services.UPower

// CPU, memory and battery for the widgets.
Singleton {
    id: root
    property real cpu: 0
    property real mem: 0
    property real memTotal: 0
    property var _last: null
    readonly property var battery: UPower.displayDevice
    readonly property bool hasBattery: !!battery && battery.isLaptopBattery
    readonly property int batteryPct: hasBattery ? Math.round(battery.percentage * (battery.percentage <= 1 ? 100 : 1)) : 0
    readonly property bool charging: hasBattery && battery.state === UPowerDeviceState.Charging
    readonly property string batteryIcon: !hasBattery ? "zap" : batteryPct > 80 ? "battery-full" : batteryPct > 40 ? "battery-medium" : batteryPct > 15 ? "battery" : "battery-low"

    FileView { id: stat; path: "/proc/stat"; printErrors: false }
    FileView { id: meminfo; path: "/proc/meminfo"; printErrors: false }
    Timer {
        interval: 2000; running: true; repeat: true; triggeredOnStart: true
        onTriggered: {
            stat.reload(); meminfo.reload()
            const c = stat.text().split("\n")[0].trim().split(/\s+/).slice(1).map(Number)
            const idle = c[3] + (c[4] || 0), total = c.reduce((a, b) => a + b, 0)
            if (root._last) {
                const dt = total - root._last.total, di = idle - root._last.idle
                root.cpu = dt > 0 ? Math.max(0, Math.min(1, 1 - di / dt)) : 0
            }
            root._last = { total: total, idle: idle }
            const m = {}
            for (const l of meminfo.text().split("\n")) { const f = l.split(/:\s+/); if (f[1]) m[f[0]] = parseInt(f[1]) }
            root.memTotal = (m.MemTotal || 0) / 1048576
            root.mem = m.MemTotal ? 1 - (m.MemAvailable || 0) / m.MemTotal : 0
        }
    }
}
