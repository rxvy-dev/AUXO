pragma Singleton
import QtQuick
import Quickshell
import Quickshell.Hyprland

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

    // 5.10.5: the monitor a menu opens on. Start, Launchpad, quick settings… used to open on the first
    // monitor whatever you were on. Now: the monitor of the bar you clicked, or (keys, `auxo-shell`) the
    // one Hyprland has focused; the main monitor when neither is known.
    property var at: null
    function here(scr) {
        if (scr) return scr
        const m = Hyprland.focusedMonitor
        const s = m ? Quickshell.screens.find(x => x.name === m.name) : null
        return s || Config.mainScreens()[0] || Quickshell.screens[0] || null
    }
    function place(scr) { at = here(scr) }

    function closeAll() { launcher = false; control = false; power = false; wallpapers = false; screenshot = false; start = false; launchpad = false; notifs = false }
    // each takes the screen it was opened from (a bar's); left out, the focused monitor
    function toggleStart(scr) { const was = start; closeAll(); if (!was) place(scr); start = !was }
    function toggleNotifs(scr) { const was = notifs; closeAll(); if (!was) place(scr); notifs = !was; if (notifs) openedAt = Date.now() }
    function toggleLaunchpad(scr) { const was = launchpad; closeAll(); if (!was) place(scr); launchpad = !was }
    // Super (and `auxo-shell launcher`): each layout's own menu. Windows and retro: Start;
    // Mac: Spotlight (the launcher, drawn as a search bar); the others: the command center.
    function menu(scr) {
        if (Config.layout === "windows" || Config.layout === "retro") toggleStart(scr)
        else toggleLauncher("", scr)
    }
    function toggleLauncher(text, scr) { const was = launcher; closeAll(); launcherText = text || ""; if (!was) place(scr); launcher = !was }
    function toggleControl(page, scr) { const was = control; closeAll(); controlPage = page || "main"; if (!was) place(scr); control = !was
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
    function openSound(scr) {
        toggleControl("sound", scr)
        if (control) soundCheck.restart()
    }
    function soundApp() { closeAll(); Quickshell.execDetached(["sh", "-c", "auxo-sound || pavucontrol"]) }
    property Timer soundCheck: Timer {
        interval: 700
        onTriggered: if (!control) soundApp()
    }
    function togglePower(scr) { const was = power; closeAll(); if (!was) place(scr); power = !was }
    function toggleWallpapers(scr) { const was = wallpapers; closeAll(); if (!was) place(scr); wallpapers = !was }
    function toggleScreenshot(scr) { const was = screenshot; closeAll(); if (!was) place(scr); screenshot = !was }
}
