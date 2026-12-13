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
    property bool start: false            // the Start menu (the Windows and retro layouts)
    property bool launchpad: false        // the Mac layout's Launchpad
    property bool notifs: false           // the Windows layout's notification center and calendar (the clock)
    property string launcherText: ""
    property string controlPage: "main"   // which page the control center opens on (main, sound, wifi)
    signal osd(string kind)              // "volume" | "brightness" | "mic"

    function closeAll() { launcher = false; control = false; power = false; wallpapers = false; screenshot = false; start = false; launchpad = false; notifs = false }
    function toggleStart() { const was = start; closeAll(); start = !was }
    function toggleNotifs() { const was = notifs; closeAll(); notifs = !was; if (notifs) openedAt = Date.now() }
    function toggleLaunchpad() { const was = launchpad; closeAll(); launchpad = !was }
    // Super (and `auxo-shell launcher`): each layout's own menu. Windows and retro: Start;
    // Mac: Spotlight (the launcher, drawn as a search bar); the others: the command center.
    function menu() {
        if (Config.layout === "windows" || Config.layout === "retro") toggleStart()
        else toggleLauncher("")
    }
    function toggleLauncher(text) { const was = launcher; closeAll(); launcherText = text || ""; launcher = !was }
    function toggleControl(page) { const was = control; closeAll(); controlPage = page || "main"; control = !was
                                   if (control) openedAt = Date.now() }
    property real openedAt: 0
    // On Hyprland the control center closes when you click outside it (HyprlandFocusGrab). Right
    // after it opens, Hyprland can report that grab as gone before it really took hold, which
    // closed the panel at once: clicking the speaker looked like it did nothing. Clears that
    // early are ignored now.
    // returns true when it closed the panel; false means "too early, grab again"
    function grabCleared() { if (Date.now() - openedAt > 450) { control = false; notifs = false; return true } return false }

    // The speaker icon: the sound page of the control center. If that didn't stay open (or
    // there's no Auxo Shell panel to show it in), the Sound app opens instead, so a click always
    // gets you somewhere. Right-click: always the Sound app window.
    function openSound() {
        toggleControl("sound")
        if (control) soundCheck.restart()
    }
    function soundApp() { closeAll(); Quickshell.execDetached(["sh", "-c", "auxo-sound || pavucontrol"]) }
    property Timer soundCheck: Timer {
        interval: 700
        onTriggered: if (!control) soundApp()
    }
    function togglePower() { const was = power; closeAll(); power = !was }
    function toggleWallpapers() { const was = wallpapers; closeAll(); wallpapers = !was }
    function toggleScreenshot() { const was = screenshot; closeAll(); screenshot = !was }
}
