pragma Singleton
import QtQuick
import Quickshell

// What's open right now (set by clicks, keys and `auxo-shell` / `qs ipc call shell …`).
Singleton {
    property bool launcher: false
    property bool control: false          // control center: in the island (Auxo) or a popup (Windows/Mac)
    property bool power: false
    property bool wallpapers: false
    property bool screenshot: false
    property bool start: false            // the retro layout's Start menu
    property string launcherText: ""
    property string controlPage: "main"   // which page the control center opens on (main, sound, wifi)
    signal osd(string kind)              // "volume" | "brightness" | "mic"

    function closeAll() { launcher = false; control = false; power = false; wallpapers = false; screenshot = false; start = false }
    function toggleStart() { const was = start; closeAll(); start = !was }
    function toggleLauncher(text) { const was = launcher; closeAll(); launcherText = text || ""; launcher = !was }
    function toggleControl(page) { const was = control; closeAll(); controlPage = page || "main"; control = !was }
    function togglePower() { const was = power; closeAll(); power = !was }
    function toggleWallpapers() { const was = wallpapers; closeAll(); wallpapers = !was }
    function toggleScreenshot() { const was = screenshot; closeAll(); screenshot = !was }
}
