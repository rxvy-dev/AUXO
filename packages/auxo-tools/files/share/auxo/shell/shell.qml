//@ pragma UseQApplication
//@ pragma Env QS_NO_RELOAD_POPUP=1
import QtQuick
import Quickshell
import Quickshell.Io
import qs
import qs.bar
import qs.island
import qs.launcher
import qs.layouts
import qs.overlays
import qs.services

// The Auxo Shell (Axo lives here).
//   layout "bar":     a floating bar you build yourself + a dock (5.8, the default)
//   layout "auxo":    the island at the top + the command center (Super)
//   layout "windows": a taskbar with Start in the middle (Start: a Windows 11 Start menu)
//   layout "mac":     a menu bar and a dock (Super: Spotlight; the dock: Launchpad)
//   layout "retro":   a grey 3D taskbar and a Start menu (1998)
// Control it: auxo-shell launcher | start | launchpad | control | power | wallpapers | screenshot  (or qs ipc call shell …)
ShellRoot {
    Variants {      // a live pixel wallpaper (aurora, rain, snow, day and night), when you picked one
        model: Live.scene !== "" ? Quickshell.screens : []
        LiveScene {}
    }
    Variants {
        model: Config.sky && Theme.scene && Theme.animations && Config.layout !== "retro" && Live.scene === "" ? Quickshell.screens : []
        Sky {}
    }
    Variants {      // 5.8: the floating bar you build yourself, and the dock (on your main monitor)
        model: Config.layout === "bar" ? Config.barScreens() : []
        AuxoBar {}
    }
    Variants {
        model: Config.layout === "bar" && Config.dockOn ? Config.mainScreens() : []
        Dock {}
    }
    LazyLoader { active: Config.layout !== "auxo"; Osd {} }
    Variants {
        model: Config.layout === "auxo" ? Quickshell.screens : []
        Island {}
    }
    Variants {
        model: Config.layout === "windows" ? Quickshell.screens : []
        WindowsBar {}
    }
    Variants {
        model: Config.layout === "mac" ? Quickshell.screens : []
        MacBar {}
    }
    Variants {
        model: Config.layout === "mac" ? Quickshell.screens : []
        MacDock {}
    }
    Variants {
        model: Config.layout === "retro" ? Quickshell.screens : []
        RetroBar {}
    }
    LazyLoader { active: Config.layout === "retro"; RetroStart {} }
    LazyLoader { active: Config.layout === "windows"; WinStart {} }
    LazyLoader { active: Config.layout === "mac"; Launchpad {} }
    Occasion {}
    AxoBuddy {}
    LazyLoader { active: Config.layout === "bar" || Config.layout === "retro"; ControlPopup { top: Config.layout === "bar" && Config.barPosition === "top" } }
    LazyLoader { active: Config.layout === "windows"; WinQuick {} }      // Windows 11's quick settings
    LazyLoader { active: Config.layout === "windows"; WinNotify {} }     // ... and its notification center + calendar
    LazyLoader { active: Config.layout === "mac"; MacControl {} }        // macOS's Control Center
    LazyLoader { active: Config.layout !== "auxo"; Toasts { } }

    Launcher {}
    PowerMenu {}
    Wallpapers {}
    Capture {}

    IpcHandler {
        target: "shell"
        function launcher(): void { Shell.menu() }
        function launchpad(): void { Shell.toggleLaunchpad() }
        function search(text: string): void { Shell.closeAll(); Shell.launcherText = text; Shell.launcher = true }
        function control(): void { Shell.toggleControl() }
        function sound(): void { Shell.openSound() }
        function soundApp(): void { Shell.soundApp() }
        function output(name: string): string { const l = Audio.setOutputNamed(name); if (l) Shell.osd("volume"); return l }
        function power(): void { Shell.togglePower() }
        function wallpapers(): void { Shell.toggleWallpapers() }
        function screenshot(): void { Shell.toggleScreenshot() }
        function close(): void { Shell.closeAll() }
        function osd(kind: string): void { Shell.osd(kind) }
        function dnd(): bool { Notifs.dnd = !Notifs.dnd; return Notifs.dnd }
        function layout(): string { return Config.layout }
        function start(): void { Shell.toggleStart() }
        function notifs(): void { Shell.toggleNotifs() }
        function ask(): void { Shell.closeAll(); Shell.launcherText = "?"; Shell.launcher = true }
        function debug(): string { return "apps=" + Apps.all.length + " recent=" + Apps.recent.length + " ids=" + Apps.all.slice(0, 6).map(a => a.id).join(",") }
    }
}
