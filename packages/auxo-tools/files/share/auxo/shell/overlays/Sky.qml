import QtQuick
import Quickshell
import Quickshell.Wayland
import qs

// The living sky. Auxo's pixel wallpapers (Bloodmoon and the moods) are drawn on a 320×180 grid;
// this layer sits just above the wallpaper and lights a few of that grid's sky pixels at a time,
// so the stars twinkle, and now and then a shooting star crosses. It ticks a few times a second
// (no per-frame animation), so it costs next to nothing, and it never takes a click.
PanelWindow {
    id: sky
    required property var modelData
    screen: modelData
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "auxo-sky"
    WlrLayershell.layer: WlrLayer.Bottom
    mask: Region {}

    readonly property real cell: Math.max(width / 320, height / 180)
    readonly property real ox: (width - 320 * cell) / 2
    readonly property real oy: (height - 180 * cell) / 2

    function freeCell() {
        // somewhere in the sky: above the ridges, not on the moon (centre 226,58; radius 30)
        for (let i = 0; i < 20; i++) {
            const x = Math.floor(Math.random() * 320), y = Math.floor(Math.random() * 100)
            if (Math.hypot(x - 226, y - 58) > 40) return [x, y]
        }
        return [20, 20]
    }

    Repeater {
        id: stars
        model: 28
        Rectangle {
            property var at: sky.freeCell()
            property real glow: 0
            x: sky.ox + at[0] * sky.cell; y: sky.oy + at[1] * sky.cell
            width: sky.cell; height: sky.cell
            color: Qt.rgba(1, 0.93, 0.93, 1)
            opacity: glow
        }
    }
    Timer {                                      // twinkle: brighten some, fade others, move a few
        interval: 220; running: sky.visible; repeat: true
        onTriggered: {
            for (let i = 0; i < stars.count; i++) {
                const s = stars.itemAt(i)
                if (!s) continue
                if (s.glow > 0) s.glow = Math.max(0, s.glow - 0.25)
                else if (Math.random() < 0.04) { s.at = sky.freeCell(); s.glow = 1 }
            }
        }
    }

    // each scene's own weather: snow in Frost, embers in Ember, petals in Sakura and Rosefall,
    // bubbles in Abyss, spores in Toxic and Verdant. Grid-snapped pixels, moved a step per tick.
    readonly property var weather: ({
        frost: { n: 40, dx: [-1, 0, 0, 1], dy: 1, col: "#e6e6ec", up: false },
        ember: { n: 26, dx: [-1, 0, 0, 1], dy: -1, col: "accent2", up: true },
        sakura: { n: 22, dx: [1, 1, 0], dy: 1, col: "accent", up: false },
        rosefall: { n: 22, dx: [1, 0, 1], dy: 1, col: "accent", up: false },
        abyss: { n: 18, dx: [-1, 0, 1], dy: -1, col: "accent", up: true },
        toxic: { n: 16, dx: [-1, 0, 1, 0], dy: -1, col: "accent2", up: true },
        verdant: { n: 14, dx: [-1, 0, 1, 0], dy: -1, col: "accent2", up: true },
        // the occasions (auxo-occasion): confetti, snow, hearts, embers from the pumpkins
        birthday: { n: 60, dx: [-1, 0, 1], dy: 1, col: "party", up: false },
        newyear: { n: 40, dx: [-1, 0, 1], dy: 1, col: "party", up: false },
        christmas: { n: 50, dx: [-1, 0, 0, 1], dy: 1, col: "#eef2ff", up: false },
        valentine: { n: 24, dx: [-1, 0, 1], dy: -1, col: "#f43f80", up: true },
        halloween: { n: 18, dx: [-1, 0, 1, 0], dy: -1, col: "#ff8a1f", up: true }
    })[Theme.sceneName] || null
    Repeater {
        id: flakes
        model: sky.weather ? sky.weather.n : 0
        Rectangle {
            property int gx: Math.floor(Math.random() * 320)
            property int gy: Math.floor(Math.random() * 180)
            x: sky.ox + gx * sky.cell; y: sky.oy + gy * sky.cell
            width: sky.cell; height: sky.cell
            readonly property color party: ["#ffd148", "#4ade80", "#38bdf8", "#f472b6", "#a78bfa", "#ffffff"][index % 6]
            color: !sky.weather ? "transparent" : sky.weather.col === "party" ? party : sky.weather.col === "accent" ? Theme.accent
                 : sky.weather.col === "accent2" ? Theme.accent2 : sky.weather.col
            opacity: 0.85
        }
    }
    Timer {
        interval: 140; running: sky.visible && sky.weather !== null; repeat: true
        onTriggered: {
            const w = sky.weather
            for (let i = 0; i < flakes.count; i++) {
                const f = flakes.itemAt(i)
                if (!f || Math.random() < 0.35) continue        // not every flake moves every tick: it drifts
                f.gy += w.dy
                f.gx += w.dx[Math.floor(Math.random() * w.dx.length)]
                if (f.gy < 0 || f.gy >= 180 || f.gx < 0 || f.gx >= 320) {
                    f.gx = Math.floor(Math.random() * 320)
                    f.gy = w.up ? 179 : 0
                }
            }
        }
    }

    // a shooting star: a short pixel trail sliding down to the left
    Item {
        id: meteor
        visible: false
        property int step: 0
        property var from: [0, 0]
        Repeater {
            model: 5
            Rectangle {
                width: sky.cell; height: sky.cell
                x: sky.ox + (meteor.from[0] - meteor.step + index) * sky.cell
                y: sky.oy + (meteor.from[1] + meteor.step - index) * sky.cell
                color: Theme.accent2
                opacity: 1 - index * 0.2
            }
        }
    }
    Timer {
        id: fly
        interval: 45; repeat: true
        onTriggered: { meteor.step++; if (meteor.step > 26) { stop(); meteor.visible = false } }
    }
    Timer {
        interval: 9000; running: sky.visible; repeat: true
        onTriggered: if (!fly.running && Math.random() < 0.35) {
            meteor.from = [60 + Math.floor(Math.random() * 230), 4 + Math.floor(Math.random() * 30)]
            meteor.step = 0; meteor.visible = true; fly.start()
        }
    }
}
