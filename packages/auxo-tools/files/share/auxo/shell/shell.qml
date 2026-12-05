//@ pragma UseQApplication
//@ pragma Env QS_NO_RELOAD_POPUP=1
import QtQuick
import Quickshell
import Quickshell.Io
import qs
import qs.island
import qs.launcher
import qs.layouts
import qs.overlays
import qs.services

// Auxo 5.5 "Eclipse": the Auxo Shell (Axo lives here now).
//   layout "auxo":    the island at the top + the command center (Super)
//   layout "windows": a taskbar with Start in the middle
//   layout "mac":     a menu bar and a dock
//   layout "retro":   a grey 3D taskbar and a Start menu (1998)
// Control it: auxo-shell launcher | control | power | wallpapers | screenshot  (or qs ipc call shell …)
ShellRoot {
    Variants {      // a live pixel wallpaper (aurora, rain, snow, day and night), when you picked one
        model: Live.scene !== "" ? Quickshell.screens : []
        LiveScene {}
    }
    Variants {
        model: Config.sky && Theme.scene && Theme.animations && Config.layout !== "retro" && Live.scene === "" ? Quickshell.screens : []
        Sky {}
    }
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
    Occasion {}
    AxoBuddy {}
    LazyLoader { active: Config.layout !== "auxo"; ControlPopup { top: Config.layout === "mac" } }
    LazyLoader { active: Config.layout !== "auxo"; Toasts { } }

    Launcher {}
    PowerMenu {}
    Wallpapers {}
    Capture {}

    IpcHandler {
        target: "shell"
        function launcher(): void { Shell.toggleLauncher("") }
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
        function ask(): void { Shell.closeAll(); Shell.launcherText = "?"; Shell.launcher = true }
        function debug(): string { return "apps=" + Apps.all.length + " recent=" + Apps.recent.length + " ids=" + Apps.all.slice(0, 6).map(a => a.id).join(",") }
    }
}
