pragma Singleton
import QtQuick
import Quickshell

// The Windows layout's look: Windows 11's dark theme (Fluent), so the taskbar, Start, quick settings and
// the notification center read like the real thing. Your accent colour stays yours (Windows lets you pick
// one too). The fonts are Inter (Segoe UI isn't free to ship).
Singleton {
    // surfaces
    readonly property color taskbar: Qt.rgba(0.11, 0.11, 0.11, 0.94)       // the taskbar (Mica, without the blur)
    readonly property color flyout: Qt.rgba(0.173, 0.173, 0.173, 0.985)    // Start, quick settings (acrylic)
    readonly property color footer: Qt.rgba(0.125, 0.125, 0.125, 0.98)     // the strip along a flyout's bottom
    readonly property color layer: Qt.rgba(1, 1, 1, 0.035)                 // a card inside a flyout
    // controls (buttons, tiles, fields)
    readonly property color control: Qt.rgba(1, 1, 1, 0.0605)
    readonly property color controlHover: Qt.rgba(1, 1, 1, 0.0837)
    readonly property color controlDown: Qt.rgba(1, 1, 1, 0.0326)
    readonly property color subtleHover: Qt.rgba(1, 1, 1, 0.06)            // icon buttons on the taskbar
    readonly property color subtleDown: Qt.rgba(1, 1, 1, 0.04)
    readonly property color stroke: Qt.rgba(1, 1, 1, 0.07)
    readonly property color strokeStrong: Qt.rgba(1, 1, 1, 0.09)
    readonly property color divider: Qt.rgba(1, 1, 1, 0.08)
    readonly property color track: Qt.rgba(1, 1, 1, 0.54)                  // a slider's empty track
    // text
    readonly property color text: "#ffffff"
    readonly property color text2: Qt.rgba(1, 1, 1, 0.786)
    readonly property color text3: Qt.rgba(1, 1, 1, 0.544)
    // the accent, a touch lighter on dark (as Windows draws it), and what goes on it
    readonly property color accent: Qt.lighter(Theme.accent, 1.18)
    readonly property color onAccent: Theme.accentFg
    // shape and type
    readonly property int radius: 4
    readonly property int radiusFlyout: 8
    readonly property int body: 14
    readonly property int caption: 12
    readonly property string font: Theme.font
}
