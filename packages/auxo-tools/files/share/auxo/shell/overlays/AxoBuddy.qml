import QtQuick
import Quickshell
import Quickshell.Wayland
import qs
import qs.components
import qs.services

// Axo on the desktop (auxo-axo writes his mood; Settings → Axo picks where he lives):
//   corner  he floats in a corner of the screen, above your windows
//   walk    he walks along the tops of your windows (and the bottom of the screen when there are none)
//   bar     he sits in the bar (components/AxoMini); only his speech bubble shows up here
// Clicks go through everywhere except Axo himself: click him to ask something, right-click to say hi.
// One Axo, on your first screen.
Scope {
    id: root
    readonly property var screen: Quickshell.screens.length ? Quickshell.screens[0] : null
    readonly property bool hiding: Axo.mood === "hide"

    // ── corner (and the bubble for "bar") ─────────────────────────────────────────────────
    LazyLoader {
        active: Axo.shown && (Axo.mode === "corner" || Axo.mode === "bar") && !!root.screen
        PanelWindow {
            id: cw
            screen: root.screen
            readonly property string corner: Axo.mode === "bar"
                ? (Config.layout === "windows" || Config.layout === "retro" ? "bottom-right"
                   : Config.layout === "auxo" ? "top-center" : "top-right")
                : Axo.corner
            readonly property bool isTop: corner.indexOf("top") === 0
            readonly property bool isRight: corner.indexOf("right") > 0
            readonly property bool isCenter: corner.indexOf("center") > 0     // under the island
            readonly property int px: Math.max(2, Math.round(screen.height / 270))
            anchors { top: cw.isTop; bottom: !cw.isTop; left: !cw.isRight && !cw.isCenter; right: cw.isRight }
            margins { top: cw.isCenter ? 50 : 18; bottom: 18; left: 22; right: 22 }
            implicitWidth: 390
            implicitHeight: (Axo.mode === "bar" ? 0 : sprite.height) + 150
            color: "transparent"
            exclusionMode: ExclusionMode.Normal
            WlrLayershell.namespace: "auxo-axo"
            WlrLayershell.layer: WlrLayer.Top
            mask: Region {
                Region { item: Axo.mode === "bar" ? null : sprite }
                Region { item: bubble.open ? bubble : null }
            }

            AxoSprite {
                id: sprite
                visible: Axo.mode !== "bar"
                px: cw.px
                x: cw.isRight ? parent.width - width : 0
                y: cw.isTop ? 0 : parent.height - height
                opacity: root.hiding ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: 1800 } }
                // a slow float, so he never looks stuck
                property real bob: 0
                transform: Translate { y: sprite.bob }
                SequentialAnimation on bob {
                    loops: Animation.Infinite; running: Theme.animations
                    NumberAnimation { to: -4; duration: 1600; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0; duration: 1600; easing.type: Easing.InOutSine }
                }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: e => e.button === Qt.RightButton ? Axo.poke() : Shell.toggleLauncher("?", root.screen)
                }
            }
            PetSprite {   // his pet sits beside him, on the inside of the corner
                visible: Axo.mode !== "bar" && Axo.pet !== ""
                px: cw.px
                flip: cw.isRight
                x: cw.isRight ? sprite.x - width - 2 * cw.px : sprite.x + sprite.width + 2 * cw.px
                y: sprite.y + sprite.height - height - 2 * cw.px
                opacity: sprite.opacity
            }
            AxoBubble {
                id: bubble
                tail: cw.corner
                x: cw.isCenter ? (parent.width - width) / 2
                   : cw.isRight ? parent.width - width - (Axo.mode === "bar" ? 0 : sprite.width * 0.25) : (Axo.mode === "bar" ? 0 : sprite.width * 0.25)
                y: Axo.mode === "bar" ? (cw.isTop ? 0 : parent.height - height)
                                      : (cw.isTop ? sprite.height + 2 : parent.height - sprite.height - height - 2)
            }
        }
    }

    // ── walking on your windows ──────────────────────────────────────────────────────────
    LazyLoader {
        active: Axo.shown && Axo.mode === "walk" && !!root.screen
        PanelWindow {
            id: ww
            screen: root.screen
            anchors { top: true; bottom: true; left: true; right: true }
            color: "transparent"
            exclusionMode: ExclusionMode.Ignore
            WlrLayershell.namespace: "auxo-axo"
            WlrLayershell.layer: WlrLayer.Top
            mask: Region {
                Region { item: walker }
                Region { item: wbubble.open ? wbubble : null }
            }
            readonly property int px: Math.max(2, Math.round(screen.height / 270))
            // the windows on this screen, in this screen's coordinates
            readonly property var perches: Axo.windows.map(w => ({ id: w.id || (w.class + w.x), x: w.x - screen.x,
                                                                    y: w.y - screen.y, w: w.w }))
                                                      .filter(p => p.x > -p.w && p.x < width && p.y > walker.height + 16 && p.y < height - 80)
            property string perchId: ""
            readonly property var perch: perches.find(p => p.id === perchId) || null
            // where he stands: on top of the window, or on the floor
            readonly property real groundY: perch ? perch.y - walker.height + ww.px * 2 : height - walker.height - 72
            property real tx: width * 0.7
            readonly property bool busy: ["idle", "watch", "happy"].indexOf(Axo.mood) < 0
            property bool moving: false

            function wander() {
                if (busy && (perch || !perches.length)) return     // busy (asleep, dancing…): stay put
                // sometimes hop to another window, mostly stroll along this one
                if (perches.length && (Math.random() < 0.3 || !perch)) perchId = perches[Math.floor(Math.random() * perches.length)].id
                else if (!perches.length) perchId = ""
                const left = perch ? Math.max(0, perch.x + 8) : 40
                const right = perch ? Math.min(width - walker.width, perch.x + perch.w - walker.width - 8) : width - walker.width - 40
                tx = left + Math.random() * Math.max(0, right - left)
            }
            Timer { interval: 5200; running: true; repeat: true; triggeredOnStart: true
                    onTriggered: if (Math.random() < 0.7) ww.wander() }
            onPerchesChanged: if (perchId && !perch) wander()      // his window closed or moved away

            PetSprite {   // his pet trots along behind him
                visible: Axo.pet !== ""
                px: ww.px
                flip: walker.flip
                x: walker.flip ? walker.x + walker.width : walker.x - width
                y: walker.y + walker.height - height
                opacity: walker.opacity
                Behavior on x { NumberAnimation { duration: 2900; easing.type: Easing.InOutQuad } }
            }
            AxoSprite {
                id: walker
                px: ww.px
                mood: ww.moving && !ww.busy ? "walk" : Axo.mood
                flip: ww.tx < x
                x: ww.tx
                y: ww.groundY
                opacity: root.hiding ? 0 : 1
                Behavior on opacity { NumberAnimation { duration: 1800 } }
                Behavior on x {
                    NumberAnimation { id: walkX; duration: 2600; easing.type: Easing.InOutQuad
                                      onRunningChanged: ww.moving = running }
                }
                Behavior on y { NumberAnimation { duration: 900; easing.type: Easing.InOutSine } }
                MouseArea {
                    anchors.fill: parent
                    cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: e => e.button === Qt.RightButton ? Axo.poke() : Shell.toggleLauncher("?", root.screen)
                }
            }
            AxoBubble {
                id: wbubble
                readonly property bool onRight: walker.x > ww.width / 2
                tail: onRight ? "bottom-right" : "bottom-left"
                x: onRight ? walker.x + walker.width * 0.75 - width : walker.x + walker.width * 0.25
                y: Math.max(8, walker.y - height - 2)
            }
        }
    }
}
