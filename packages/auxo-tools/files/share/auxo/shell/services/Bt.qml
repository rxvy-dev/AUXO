pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Bluetooth

// Bluetooth through BlueZ.
Singleton {
    readonly property var adapter: Bluetooth.defaultAdapter
    readonly property bool available: !!adapter
    readonly property bool on: available && adapter.enabled
    readonly property var connected: available ? adapter.devices.values.filter(d => d.connected) : []
    readonly property string label: !available ? "No Bluetooth" : !on ? "Off" : connected.length ? connected[0].name : "On"
    function toggle() { if (available) adapter.enabled = !adapter.enabled }
}
