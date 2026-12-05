import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.services

// Live pixel wallpapers, drawn on a 320×180 grid and scaled up with whole pixels:
//   aurora    northern lights moving over snowy ridges
//   rain      rain on a pixel city at night, lights in the puddles, lightning now and then
//   snow      snow falling on the Auxo peak
//   daynight  the Auxo peak at the real time of day: dawn, day, dusk and night, the sun and moon moving
// About 12 frames a second on a tiny canvas, so it's light on the GPU and CPU. Never takes a click.
PanelWindow {
    id: win
    required property var modelData
    screen: modelData
    anchors { top: true; bottom: true; left: true; right: true }
    color: "#000000"
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "auxo-live-wallpaper"
    WlrLayershell.layer: WlrLayer.Bottom
    mask: Region {}

    readonly property int gw: 320
    readonly property int gh: 180
    readonly property real cell: Math.ceil(Math.max(width / gw, height / gh))
    property real t: 0

    Canvas {
        id: cv
        width: win.gw; height: win.gh
        x: (win.width - win.gw * win.cell) / 2
        y: (win.height - win.gh * win.cell) / 2
        scale: win.cell
        transformOrigin: Item.TopLeft
        renderStrategy: Canvas.Threaded
        layer.enabled: true
        layer.smooth: false
        smooth: false

        // ── tiny helpers ──
        function rnd(i) { const s = Math.sin(i * 12.9898) * 43758.5453; return s - Math.floor(s) }
        function px(c, x, y, col) { c.fillStyle = col; c.fillRect(Math.floor(x), Math.floor(y), 1, 1) }
        function sky(c, top, bottom) {
            for (let y = 0; y < win.gh; y++) {
                const k = y / win.gh
                c.fillStyle = Qt.rgba(top.r + (bottom.r - top.r) * k, top.g + (bottom.g - top.g) * k, top.b + (bottom.b - top.b) * k, 1)
                c.fillRect(0, y, win.gw, 1)
            }
        }
        function stars(c, n, alpha) {
            for (let i = 0; i < n; i++) {
                const tw = 0.5 + 0.5 * Math.sin(win.t * 2 + i * 7)
                c.fillStyle = Qt.rgba(1, 1, 1, alpha * (0.3 + 0.7 * tw) * rnd(i + 3))
                c.fillRect(Math.floor(rnd(i) * win.gw), Math.floor(rnd(i + 1) * win.gh * 0.55), 1, 1)
            }
        }
        function ridge(c, base, amp, seed, col, snow) {
            for (let x = 0; x < win.gw; x++) {
                const h = amp * (0.55 + 0.3 * Math.sin(x / (23 + seed * 5) + seed) + 0.15 * Math.sin(x / (7 + seed) + seed * 3))
                const top = Math.floor(base - h)
                c.fillStyle = col
                c.fillRect(x, top, 1, win.gh - top)
                if (snow && h > amp * 0.72) { c.fillStyle = snow; c.fillRect(x, top, 1, 2) }
            }
        }
        function disc(c, cx, cy, r, col) {                         // a round pixel disc (sun, moon)
            c.fillStyle = col
            for (let y = -r; y <= r; y++) {
                const w = Math.floor(Math.sqrt(r * r - y * y) + 0.35)
                c.fillRect(Math.floor(cx) - w, Math.floor(cy) + y, w * 2 + 1, 1)
            }
        }
        function peak(c, cx, base, h, col, snowCol) {            // the Auxo mountain, with its summit dot
            for (let y = 0; y < h; y++) {
                const half = Math.floor(y * 1.15)
                c.fillStyle = y < h * 0.22 && snowCol ? snowCol : col
                c.fillRect(cx - half, base - h + y, half * 2 + 1, 1)
            }
            c.fillStyle = snowCol || col
            c.fillRect(cx, base - h - 4, 1, 2)
        }

        onPaint: {
            const c = getContext("2d")
            const t = win.t
            if (Live.scene === "aurora") {
                sky(c, Qt.rgba(0.02, 0.03, 0.07, 1), Qt.rgba(0.04, 0.09, 0.14, 1))
                stars(c, 110, 0.9)
                const bands = [[0.24, Qt.rgba(0.24, 0.88, 0.63, 1), 1.0], [0.18, Qt.rgba(0.31, 0.71, 1, 1), 0.6], [0.13, Qt.rgba(0.6, 0.48, 1, 1), 0.45]]
                for (let b = 0; b < bands.length; b++) {
                    const [off, col, amp] = bands[b]
                    for (let x = 0; x < win.gw; x++) {
                        const cy = win.gh * (off + 0.06 * Math.sin(x / 41 + t * 0.35 + b) + 0.025 * Math.sin(x / 13 - t * 0.6))
                        const curtain = 0.55 + 0.45 * Math.sin(x / 3.1 + t * 1.3 + b * 2) * Math.sin(x / 11 - t * 0.4)
                        for (let k = 0; k < 26; k++) {
                            const a = amp * curtain * Math.exp(-k / 9) * (k < 2 ? k / 2 : 1) * 0.55
                            if (a > 0.03) { c.fillStyle = Qt.rgba(col.r, col.g, col.b, a); c.fillRect(x, Math.floor(cy + k), 1, 1) }
                        }
                    }
                }
                ridge(c, 150, 46, 1, "#1c2a40", "#cfe0ef")
                ridge(c, 168, 30, 2, "#0c121c", "#8fa4bb")
            } else if (Live.scene === "rain") {
                const flash = rnd(Math.floor(t * 0.5)) > 0.93 && (t * 0.5 % 1) < 0.08
                sky(c, flash ? Qt.rgba(0.35, 0.38, 0.5, 1) : Qt.rgba(0.04, 0.05, 0.09, 1), Qt.rgba(0.09, 0.08, 0.15, 1))
                for (let i = 0; i < 26; i++) {                       // the city: buildings with lit windows
                    const bw = 8 + Math.floor(rnd(i) * 14), bx = Math.floor(rnd(i + 50) * (win.gw + 10)) - 10
                    const bh = 30 + Math.floor(rnd(i + 9) * 70), by = 150 - bh
                    c.fillStyle = i % 3 ? "#0d0d18" : "#121222"
                    c.fillRect(bx, by, bw, bh)
                    for (let wy = by + 3; wy < 147; wy += 4)
                        for (let wx = bx + 2; wx < bx + bw - 1; wx += 3) {
                            const on = rnd(wx * 3 + wy * 7 + i) > 0.62 && rnd(Math.floor(t / 4) + wx + wy) > 0.05
                            if (on) px(c, wx, wy, rnd(wx + wy) > 0.8 ? "#ff8a5c" : "#ffd27a")
                        }
                }
                c.fillStyle = "#07070c"; c.fillRect(0, 150, win.gw, 30)           // wet street
                for (let x = 0; x < win.gw; x += 1)                                // lights in the puddles
                    if (rnd(x * 5) > 0.86) {
                        const wob = Math.sin(t * 3 + x) > 0 ? 1 : 0
                        c.fillStyle = Qt.rgba(1, 0.8, 0.45, 0.25); c.fillRect(x + wob, 152 + Math.floor(rnd(x) * 22), 1, 2)
                    }
                c.fillStyle = Qt.rgba(0.7, 0.8, 1, 0.45)                          // the rain
                for (let i = 0; i < 240; i++) {
                    const x = (rnd(i) * win.gw + t * 40) % win.gw, y = (rnd(i + 7) * win.gh + t * (120 + rnd(i) * 60)) % win.gh
                    c.fillRect(Math.floor(x), Math.floor(y), 1, 3)
                }
            } else if (Live.scene === "snow") {
                sky(c, Qt.rgba(0.05, 0.07, 0.14, 1), Qt.rgba(0.18, 0.22, 0.34, 1))
                stars(c, 60, 0.6)
                disc(c, 257, 33, 8, "#e8eef8")                                    // the moon
                c.fillStyle = "#cfd8e8"; c.fillRect(253, 30, 3, 3); c.fillRect(259, 35, 2, 2)
                ridge(c, 150, 30, 4, "#33415f", "#dfe8f5")
                peak(c, 140, 160, 96, "#3a4866", "#f2f6fc")
                c.fillStyle = "#e9eff8"; c.fillRect(0, 160, win.gw, 20)
                for (let i = 0; i < 180; i++) {                                    // snowflakes drifting
                    const sp = 10 + rnd(i) * 22
                    const y = (rnd(i + 2) * win.gh + t * sp) % win.gh
                    const x = (rnd(i + 5) * win.gw + Math.sin(t * 0.8 + i) * 4 + t * 3) % win.gw
                    c.fillStyle = Qt.rgba(1, 1, 1, 0.5 + 0.5 * rnd(i + 9))
                    c.fillRect(Math.floor(x), Math.floor(y), rnd(i) > 0.85 ? 2 : 1, rnd(i) > 0.85 ? 2 : 1)
                }
            } else {                                                                // daynight: the real time
                const now = new Date(), h = now.getHours() + now.getMinutes() / 60
                const keys = [[0, [0.02, 0.03, 0.08], [0.06, 0.07, 0.14]], [5.5, [0.1, 0.08, 0.2], [0.85, 0.45, 0.35]],
                              [7.5, [0.35, 0.6, 0.9], [0.8, 0.88, 0.95]], [17, [0.3, 0.55, 0.85], [0.85, 0.85, 0.9]],
                              [19, [0.2, 0.12, 0.3], [0.95, 0.5, 0.3]], [21, [0.03, 0.04, 0.1], [0.08, 0.08, 0.16]],
                              [24, [0.02, 0.03, 0.08], [0.06, 0.07, 0.14]]]
                let i = 0
                while (i < keys.length - 2 && h >= keys[i + 1][0]) i++
                const k = (h - keys[i][0]) / (keys[i + 1][0] - keys[i][0])
                const mix = (a, b) => Qt.rgba(a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k, 1)
                sky(c, mix(keys[i][1], keys[i + 1][1]), mix(keys[i][2], keys[i + 1][2]))
                const night = h < 6 || h > 20
                if (night) stars(c, 100, h > 21 || h < 5 ? 0.9 : 0.4)
                const sunH = (h - 6) / 14, moonH = ((h + 24 - 18) % 24) / 12      // across the sky, left to right
                if (sunH > 0 && sunH < 1) {
                    const sx = 20 + sunH * 280, sy = 120 - Math.sin(sunH * Math.PI) * 95
                    disc(c, sx, sy, 7, "#ffd97a")
                    disc(c, sx, sy, 4, "#fff3c4")
                }
                if (moonH > 0 && moonH < 1) {
                    const mx = 20 + moonH * 280, my = 120 - Math.sin(moonH * Math.PI) * 95
                    disc(c, mx, my, 6, "#e8eef8")
                    c.fillStyle = "#c8d2e2"; c.fillRect(Math.floor(mx) - 2, Math.floor(my) - 2, 2, 2)
                }
                const dark = night ? 0.25 : h < 7.5 || h > 18.5 ? 0.55 : 1
                const tone = (r, g, b) => Qt.rgba(r * dark, g * dark, b * dark, 1)
                ridge(c, 146, 34, 6, tone(0.32, 0.36, 0.5), null)
                peak(c, 160, 162, 92, tone(0.24, 0.27, 0.38), tone(0.95, 0.96, 1))
                ridge(c, 172, 22, 8, tone(0.14, 0.16, 0.22), null)
                if (night)                                                          // lit windows in the valley
                    for (let i = 0; i < 14; i++) px(c, 20 + rnd(i) * 280, 168 + rnd(i + 1) * 9, "#ffd27a")
            }
        }
    }
    Timer {
        interval: Live.scene === "daynight" ? 1000 : 83
        running: win.visible && Theme.animations
        repeat: true
        onTriggered: { win.t += interval / 1000; cv.requestPaint() }
    }
    Component.onCompleted: cv.requestPaint()
}
