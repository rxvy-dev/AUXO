import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import QtQuick3D.AssetUtils
import QtQuick3D.Physics

// Auxo Chess in 3D (5.10): Axo sits across the table from you, in his room, and plays.
//
//  · the boxwood & ebony set on the photoreal board, on a walnut table, the Auxo sign glowing on the wall
//  · Axo is a real 3D robot (axo-*.glb, in your accent): his eyes and mouth follow his mood, he looks at
//    what you pick up, thinks with a hand on his chin, and moves his own pieces with his hand
//  · taken pieces stand beside the board
//  · when he loses, he smashes the board: the pieces fly (real physics: Qt Quick 3D Physics) and he sulks;
//    when he wins he spins; a draw gets a shrug. A new game (or a take-back) sets the table again.
//
// Drag to walk round, scroll to come closer, click a piece and then a square.
// Python (auxo_chess3d.py) sets the properties. A square is 100 units; up is +y; you sit at +z, Axo at -z.
Item {
    id: root
    // ── from Python ──────────────────────────────────────────────────────────────────────────────────
    property var slots: []          // [{p: "N", sq: 6, tk: 0}] one per piece; sq -1 = taken (tk: its place in the row)
    property int selected: -1
    property var targets: []
    property var last: []
    property int check: -1
    property bool flipped: false
    property string art: ""         // the set: pieces and studio.hdr
    property string axoArt: ""      // Axo's parts, in your accent
    property string boardImage: ""
    property color accent: "#e11d2e"
    property color accent2: "#ff5a3c"
    property bool axoWhite: false   // the colour Axo plays
    property string mood: "wave"    // the 2D face's mood: wave idle think happy celebrate excited oops watch sad
    property string over: ""        // "" playing · "you" won (he smashes the board) · "axo" won · "draw"
    property string speech: ""
    property bool armed: false      // after the first sync: opening on a lost game doesn't smash it again
    property bool salty: false
    property real textScale: 1      // the bubble's text (bigger for videos)      // salty Axo (Settings): what he yells as his fists land
    signal squareClicked(int sq)
    signal smashed()

    // ── the table's geometry ─────────────────────────────────────────────────────────────────────────
    readonly property real s: 100
    readonly property real frame: 8 * 0.065 / (1 - 2 * 0.065)
    readonly property real half: (4 + frame) * s
    readonly property var heights: ({ K: 178, Q: 157, B: 131, N: 124, R: 105, P: 94 })
    readonly property vector3d axoAt: Qt.vector3d(0, 0, -780)

    function sqPos(sq, y) {
        let f = sq % 8, r = Math.floor(sq / 8)
        if (flipped) { f = 7 - f; r = 7 - r }
        return Qt.vector3d((f - 3.5) * s, y || 0, (3.5 - r) * s)
    }
    function squareAt(p) {
        let f = Math.floor(p.x / s + 4), r = Math.floor(4 - p.z / s)
        if (flipped) { f = 7 - f; r = 7 - r }
        return f >= 0 && f < 8 && r >= 0 && r < 8 ? r * 8 + f : -1
    }
    // what's under the pointer at (x, y) in the view: the piece itself where you see one (its real shape: the
    // set's meshes are made pickable as they load), else the square of the board. (It used to be an invisible
    // column, as tall as a queen, round every piece: a pawn's stood in front of the squares behind it, and a
    // click on the top of a piece went to the column in front of it.)
    function pieceOf(o) {
        for (let n = o; n; n = n.parent) if (n.kind !== undefined && n.sq !== undefined) return n
        return null
    }
    function squareUnder(x, y) {
        let piece = -1, board = -1
        for (const hit of view.pickAll(x, y)) {            // nearest first
            const o = hit.objectHit
            if (!o) continue
            const pc = pieceOf(o)
            if (pc && pc.sq >= 0 && piece < 0 && board < 0) piece = pc.sq
            if (o.isBoard && board < 0) board = squareAt(hit.scenePosition)
            if (board >= 0) break
        }
        if (piece < 0 || targets.indexOf(piece) >= 0) return piece < 0 ? board : piece
        // a piece stands in front of where you pointed: with a piece picked up and the square behind it one it
        // can go to, that's the move (the board is seen from low down, so the front rows hide the squares behind)
        return selected >= 0 && targets.indexOf(board) >= 0 ? board : piece
    }
    function pickable(n) {
        for (const c of n.children || []) { if (c.pickable !== undefined) c.pickable = true; pickable(c) }
    }
    // where a piece stands: its square, or (taken) in a row beside the board, by whoever took it
    function place(sq, tk, white) {
        if (sq >= 0) return sqPos(sq, 0)
        const axos = white === axoWhite, col = tk % 2, row = Math.floor(tk / 2)
        return axos ? Qt.vector3d(half + 78 + col * 86, 0, 360 - row * 86)        // his losses: by you
                    : Qt.vector3d(-half - 78 - col * 86, 0, -360 + row * 86)      // yours: by him
    }
    function lerp(a, b, t) { return Qt.vector3d(a.x + (b.x - a.x) * t, a.y + (b.y - a.y) * t, a.z + (b.z - a.z) * t) }

    // ── the pieces: one row each, so a move slides (or Axo carries it) instead of jumping ────────────────
    ListModel { id: pieces }
    property bool setting: false
    onSlotsChanged: {
        if (pieces.count !== slots.length) {
            setting = true
            pieces.clear()
            for (const x of slots) pieces.append({ p: x.p, sq: x.sq, tk: x.tk || 0 })
            setting = false
        } else {
            const moved = [], taken = [], back = [], shuffled = []
            for (let i = 0; i < slots.length; i++) {
                const x = slots[i], m = pieces.get(i)
                const was = m.sq
                if (m.p !== x.p) pieces.setProperty(i, "p", x.p)
                if (m.tk !== (x.tk || 0)) pieces.setProperty(i, "tk", x.tk || 0)
                if (was !== x.sq) pieces.setProperty(i, "sq", x.sq)
                if (was !== x.sq) (x.sq < 0 ? taken : was < 0 ? back : moved).push(i)
                else if (x.sq < 0 && m.tk !== (x.tk || 0)) shuffled.push(i)
            }
            if (!wrecked) choreograph(moved, taken, back, shuffled)
        }
    }

    // ── how a move is played out: one thing after another, like real hands would ───────────────────────
    //  his move: a hand lifts the piece he takes and sets it in his row, then he carries his own piece over
    //  yours: his taken piece is lifted off and set beside the board, then yours slides in
    //  a take-back: everything glides back where it was
    function isHis(i) { const p = pieces.get(i).p; return (p === p.toUpperCase()) === axoWhite }
    function choreograph(moved, taken, back, shuffled) {
        const steps = []
        const glide = (i, delay) => ({ i: i, lift: pieces.get(i).p.toUpperCase() === "N" ? 90 : 26, ms: 420,
                                       delay: delay || 0, parallel: true })
        const hisTurn = act === "play" && moved.length > 0 && moved.length <= 2 && back.length === 0
                        && moved.every(isHis)
        if (hisTurn) {
            for (const i of taken) steps.push({ i: i, hand: true, lift: 200, ms: 900, land: true })
            for (const i of moved) steps.push({ i: i, hand: true, lift: 150, ms: 760 })
        } else if (back.length === 0 && taken.length > 0) {
            for (const i of taken) steps.push({ i: i, lift: 110, ms: 640, land: true, parallel: true })
            for (const i of moved) steps.push(glide(i, 260))
        } else {
            for (const i of taken) steps.push({ i: i, lift: 110, ms: 560, land: true, parallel: true })
            for (const i of back) steps.push({ i: i, lift: 110, ms: 560, parallel: true })
            for (const i of moved) steps.push(glide(i, 0))
        }
        for (const i of shuffled) steps.push({ i: i, lift: 18, ms: 300, parallel: true })
        perform(steps)
    }
    property var queue: []
    property bool busy: false
    property var carrier: null      // the hand that's carrying a piece
    function perform(steps) { queue = queue.concat(steps); if (!busy) next() }
    function next() {
        const st = queue.shift()
        if (!st || wrecked) { queue = []; busy = false; return }
        busy = true
        const b = men.objectAt(st.i)
        if (!b) { next(); return }
        if (st.hand) {               // the nearer hand: where the piece is, and where it's going
            const hd = b.position.x + b.home.x < 0 ? handL : hand
            hd.reach(b.position.plus(Qt.vector3d(0, b.h + 34, 0)), st.i)
            b.go(380, st.lift, st.ms, st.land, () => breath.restart())
        } else if (st.parallel) {
            b.go(st.delay || 0, st.lift, st.ms, st.land, null)
            next()
        } else b.go(st.delay || 0, st.lift, st.ms, st.land, () => next())
    }
    // the beats and waits run on the animation clock (not timers), so they keep time with everything else
    SequentialAnimation { id: breath; PauseAnimation { duration: 150 } ScriptAction { script: root.next() } }   // a beat between hand jobs

    // ── what Axo is doing ───────────────────────────────────────────────────────────────────────────
    property string act: "play"     // play · windup · slam · sulk · cheer · shrug
    property bool wrecked: false
    property int carry: -1          // the piece Axo's hand is carrying
    readonly property string face: act === "windup" || act === "slam" ? "angry"
                                 : act === "sulk" ? "sulk" : act === "cheer" ? "celebrate" : act === "shrug" ? "think"
                                 : mood
    onOverChanged: {
        if (over === "you" && armed && !wrecked) smash.restart()
        else if (over === "axo" && armed) { act = "cheer"; cheer.restart() }
        else if (over === "draw" && armed) act = "shrug"
        else if (over === "") { if (wrecked) unwreck(); act = "play" }
    }

    PhysicsWorld {
        id: world
        objectName: "world"
        scene: view.scene
        running: false
        gravity: Qt.vector3d(0, -9000, 0)
        typicalLength: 60
        typicalSpeed: 2500
        enableCCD: true
        property bool kick: false
        onFrameDone: if (kick) { kick = false; root.launch() }
    }
    PhysicsMaterial { id: wood; staticFriction: 0.55; dynamicFriction: 0.45; restitution: 0.32 }
    SequentialAnimation { id: settle; PauseAnimation { duration: 9000 } ScriptAction { script: world.running = false } }   // all down

    View3D {
        id: view
        anchors.fill: parent
        camera: cam
        environment: ExtendedSceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: "#0b0809"
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.VeryHigh
            specularAAEnabled: true
            tonemapMode: SceneEnvironment.TonemapModeAces
            exposure: 1.0
            aoEnabled: true
            aoStrength: 55
            aoDistance: 9
            aoSoftness: 45
            glowEnabled: true                       // the eyes, the sign and the jet bloom a little
            glowStrength: 1.0
            glowIntensity: 0.7
            glowBloom: 0.2
            glowHDRMinimumValue: 1.5
            glowQualityHigh: true
            glowUseBicubicUpscale: true
            lightProbe: Texture { source: root.art ? "file://" + root.art + "/studio.hdr" : "" }
            probeExposure: 1.1
            probeOrientation: Qt.vector3d(0, -60, 0)
        }

        Node {
            id: orbit
            objectName: "orbit"
            position: Qt.vector3d(0, 210, -170)
            eulerRotation: Qt.vector3d(-19, 0, 0)
            // further back in a narrow window, so the rows of taken pieces stay in view
            PerspectiveCamera { id: cam; objectName: "cam"; z: 2250 * Math.max(1, 1.12 * view.height / Math.max(1, view.width)); fieldOfView: 34; clipNear: 10; clipFar: 30000 }
        }

        // a window to the front left, a cool fill, the sign's glow behind him
        DirectionalLight {
            eulerRotation: Qt.vector3d(-50, -34, 0)
            color: "#fff1de"
            brightness: 1.9
            castsShadow: true
            shadowMapQuality: Light.ShadowMapQualityVeryHigh
            shadowFactor: 75
            pcfFactor: 6
            shadowMapFar: 6000
        }
        DirectionalLight { eulerRotation: Qt.vector3d(-24, 140, 0); color: "#c8d8ff"; brightness: 0.45 }
        PointLight {            // the sign, lighting the wall and the back of his head
            position: Qt.vector3d(620, 640, -1520)
            color: root.accent2
            brightness: 6
            quadraticFade: 1.2
            constantFade: 0.6
        }

        // ── the room ─────────────────────────────────────────────────────────────────────────────────
        StaticRigidBody {       // the table: walnut, a big one
            position: Qt.vector3d(0, -56, 0)
            physicsMaterial: wood
            collisionShapes: BoxShape { extents: Qt.vector3d(3400, 80, 3000) }
            Model {
                source: "#Cube"
                scale: Qt.vector3d(34, 0.8, 30)
                materials: PrincipledMaterial { baseColor: "#1a100a"; roughness: 0.55; clearcoatAmount: 0.15   // satin: no
                                                clearcoatRoughnessAmount: 0.4 }                             // softbox in it
            }
        }
        StaticRigidBody {       // the floor (for pieces that fly off the table)
            position: Qt.vector3d(0, -1400, 0)
            eulerRotation.x: -90
            collisionShapes: PlaneShape {}
            Model { source: "#Rectangle"; scale: Qt.vector3d(120, 120, 1)
                    materials: PrincipledMaterial { baseColor: "#100c0b"; roughness: 0.8 } }
        }
        StaticRigidBody {       // the wall behind him
            position: Qt.vector3d(0, 400, -1760)
            collisionShapes: BoxShape { extents: Qt.vector3d(9000, 4000, 80) }
            Model { source: "#Cube"; scale: Qt.vector3d(90, 40, 0.8)
                    materials: PrincipledMaterial { baseColor: "#17110f"; roughness: 0.92 } }
        }
        RuntimeLoader {         // the Auxo sign, in neon
            source: root.axoArt ? "file://" + root.axoArt + "/axo-sign.glb" : ""
            position: Qt.vector3d(620, 640, -1700)
            scale: Qt.vector3d(160, 160, 160)
        }

        // ── the board ────────────────────────────────────────────────────────────────────────────────
        DynamicRigidBody {
            id: board
            position: Qt.vector3d(0, -8, 0)
            eulerRotation.y: root.flipped ? 180 : 0
            physicsMaterial: wood
            density: 0.0006
            collisionShapes: BoxShape { extents: Qt.vector3d(2 * root.half, 16, 2 * root.half) }
            Model {
                source: "#Cube"
                pickable: true
                property bool isBoard: true
                scale: Qt.vector3d(2 * root.half / 100, 0.16, 2 * root.half / 100)
                materials: PrincipledMaterial {
                    baseColorMap: Texture { source: root.boardImage; generateMipmaps: true; mipFilter: Texture.Linear }
                    roughness: 0.32
                    clearcoatAmount: 0.35
                    clearcoatRoughnessAmount: 0.15
                }
            }
        }

        // the last move, the picked piece, check, where it can go
        Node {
            visible: !root.wrecked
            Repeater3D {
                model: root.last
                Model {
                    required property int modelData
                    source: "#Rectangle"; eulerRotation.x: -90; position: root.sqPos(modelData, 0.4)
                    materials: PrincipledMaterial { baseColor: "#f5d76e"; opacity: 0.28; lighting: PrincipledMaterial.NoLighting }
                }
            }
            Model {     // the square under the pointer: what a click picks
                visible: root.hover >= 0
                source: "#Rectangle"; eulerRotation.x: -90; position: root.sqPos(Math.max(0, root.hover), 0.5)
                materials: PrincipledMaterial { baseColor: root.targets.indexOf(root.hover) >= 0 ? root.accent : "#ffffff"
                                                opacity: 0.22; lighting: PrincipledMaterial.NoLighting }
            }
            Model {
                visible: root.selected >= 0
                source: "#Rectangle"; eulerRotation.x: -90; position: root.sqPos(Math.max(0, root.selected), 0.6)
                materials: PrincipledMaterial { baseColor: root.accent; opacity: 0.45; lighting: PrincipledMaterial.NoLighting }
            }
            Model {
                visible: root.check >= 0
                source: "#Rectangle"; eulerRotation.x: -90; position: root.sqPos(Math.max(0, root.check), 0.7)
                materials: PrincipledMaterial { baseColor: "#ff2a1a"; opacity: 0.5; lighting: PrincipledMaterial.NoLighting }
            }
            Repeater3D {
                model: root.targets
                Model {
                    required property int modelData
                    source: "#Cylinder"; position: root.sqPos(modelData, 1)
                    scale: Qt.vector3d(0.22, 0.01, 0.22)
                    materials: PrincipledMaterial { baseColor: root.accent; opacity: 0.75; lighting: PrincipledMaterial.NoLighting }
                }
            }
        }

        // ── the pieces ───────────────────────────────────────────────────────────────────────────────
        Repeater3D {
            id: men
            model: pieces
            DynamicRigidBody {
                id: pc
                required property int index
                required property string p
                required property int sq
                required property int tk
                readonly property bool white: p === p.toUpperCase()
                readonly property string kind: ({ K: "king", Q: "queen", R: "rook", B: "bishop", N: "knight", P: "pawn" })[p.toUpperCase()]
                readonly property real h: root.heights[p.toUpperCase()]
                readonly property vector3d home: root.place(sq, tk, white)
                property vector3d from: home
                property vector3d to: home
                property vector3d fromRot: Qt.vector3d(0, 0, 0)
                property real lift: 0
                property real t: 1
                property real rock: 0           // a taken piece set down beside the board rocks and settles
                property bool land: false
                property var done: null
                physicsMaterial: wood
                density: 0.0012
                collisionShapes: CapsuleShape { diameter: 64; height: Math.max(10, pc.h - 64); eulerRotation.z: 90; y: pc.h / 2 }

                function pose() {
                    const k = Math.sin(Math.PI * t)
                    position = root.lerp(from, to, t).plus(Qt.vector3d(0, lift * k, 0))
                    eulerRotation = Qt.vector3d(fromRot.x * (1 - t), fromRot.y * (1 - t), fromRot.z * (1 - t))
                    if (root.carry === index && root.carrier) root.carrier.carryTo(position.plus(Qt.vector3d(0, h + 34, 0)))
                }
                onTChanged: if (!root.wrecked) pose()
                // to `home` (root.choreograph decides when, how high and how fast); then() runs when it's down
                function go(delay, liftBy, ms, landing, then) {
                    from = position; to = home; lift = liftBy; t = 0; land = !!landing; done = then || null
                    walk.pause = delay; walk.ms = ms
                    walk.restart()
                }
                // a new game: the pieces drop onto their squares, a row at a time
                Component.onCompleted: { from = home.plus(Qt.vector3d(0, 520, 0)); to = home; lift = 0; t = 0
                                         walk.pause = 60 + Math.floor(Math.abs(home.z) / 100) * 70 + (index % 8) * 18
                                         walk.ms = 520; walk.easing = Easing.OutBounce; walk.restart() }
                SequentialAnimation {
                    id: walk
                    property int pause: 0
                    property int ms: 420
                    property int easing: Easing.InOutCubic
                    PauseAnimation { duration: walk.pause }
                    NumberAnimation { target: pc; property: "t"; from: 0; to: 1; duration: walk.ms; easing.type: walk.easing }
                    ScriptAction { script: {
                        walk.easing = Easing.InOutCubic
                        if (root.carry === pc.index && root.carrier) root.carrier.release()
                        if (pc.land) settleDown.restart()
                        const f = pc.done; pc.done = null
                        if (f) f()
                    } }
                }
                SequentialAnimation {
                    id: settleDown
                    NumberAnimation { target: pc; property: "rock"; to: 7; duration: 70; easing.type: Easing.OutQuad }
                    NumberAnimation { target: pc; property: "rock"; to: -4.5; duration: 120; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pc; property: "rock"; to: 2; duration: 110; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pc; property: "rock"; to: 0; duration: 120; easing.type: Easing.OutQuad }
                }

                RuntimeLoader {
                    source: root.art ? "file://" + root.art + "/" + (pc.white ? "w-" : "b-") + pc.kind + ".glb" : ""
                    onStatusChanged: if (status === RuntimeLoader.Success) root.pickable(this)
                    scale: Qt.vector3d(100, 100, 100)
                    eulerRotation: Qt.vector3d(pc.rock, (pc.kind === "knight" ? (pc.white ? -40 : 140) : 0) + (root.flipped ? 180 : 0),
                                               pc.rock * 0.6)
                }
            }
        }

        // ── Axo ──────────────────────────────────────────────────────────────────────────────────────
        Node {
            id: axo
            position: root.axoAt.plus(Qt.vector3d(shake, 0, 0))
            property real bob: 0
            property real shake: 0
            property real rise: 0
            property real spin: 0
            property real turn: root.act === "sulk" ? 32 : 0
            Behavior on turn { NumberAnimation { duration: 700; easing.type: Easing.InOutCubic } }
            eulerRotation.y: spin + turn
            SequentialAnimation on bob {          // he hovers on his jet
                loops: Animation.Infinite
                NumberAnimation { from: 0; to: 14; duration: 1300; easing.type: Easing.InOutSine }
                NumberAnimation { from: 14; to: 0; duration: 1300; easing.type: Easing.InOutSine }
            }

            Node {
                id: torso
                y: 236 + axo.bob + axo.rise
                RuntimeLoader { source: root.axoArt ? "file://" + root.axoArt + "/axo-body.glb" : ""; scale: Qt.vector3d(100, 100, 100) }
                // the jet under him
                Node {
                    y: -178
                    Model {
                        id: flame
                        source: "#Cone"
                        eulerRotation.x: 180
                        y: -34
                        property real flick: 1
                        scale: Qt.vector3d(0.36, 0.75 * flick * (root.act === "windup" ? 1.6 : 1), 0.36)
                        materials: PrincipledMaterial {
                            lighting: PrincipledMaterial.NoLighting
                            baseColor: root.accent2
                            emissiveFactor: Qt.vector3d(1.4, 1.4, 1.4)
                            opacity: 0.7
                            blendMode: PrincipledMaterial.Screen
                        }
                        SequentialAnimation on flick {
                            loops: Animation.Infinite
                            NumberAnimation { to: 1.25; duration: 70 }
                            NumberAnimation { to: 0.85; duration: 90 }
                            NumberAnimation { to: 1.1; duration: 60 }
                            NumberAnimation { to: 0.9; duration: 80 }
                        }
                    }
                    Model {
                        source: "#Sphere"
                        y: -6
                        scale: Qt.vector3d(0.34, 0.2, 0.34)
                        materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: "#ffd9cc"
                                                        emissiveFactor: Qt.vector3d(2, 2, 2) }
                    }
                    PointLight { y: -40; color: root.accent2; brightness: 2.2 * flame.flick; quadraticFade: 2.5; constantFade: 0.4 }
                }

                // the head: it looks at what you're doing, tilts when he thinks, hangs when he's sad
                Node {
                    id: head
                    y: 6
                    property vector3d look: root.selected >= 0 ? root.sqPos(root.selected, 60)
                                          : root.last.length > 1 ? root.sqPos(root.last[1], 60) : Qt.vector3d(0, 0, 300)
                    readonly property real yawLook: Math.atan2(look.x, look.z - root.axoAt.z) * 180 / Math.PI * 0.6
                    readonly property real pitchLook: -Math.atan2(420 - look.y, look.z - root.axoAt.z) * 180 / Math.PI * 0.45
                    eulerRotation: {
                        switch (root.face) {
                        case "think": return Qt.vector3d(11, 18, 12)
                        case "sad": return Qt.vector3d(-16, 0, -4)
                        case "sulk": return Qt.vector3d(-6, 24, 0)
                        case "oops": return Qt.vector3d(12, 0, 0)
                        case "angry": return Qt.vector3d(-10, 0, 0)
                        case "celebrate": return Qt.vector3d(10, 0, Math.sin(axo.bob / 3) * 6)
                        default: return Qt.vector3d(head.pitchLook, head.yawLook, 0)
                        }
                    }
                    Behavior on eulerRotation { Vector3dAnimation { duration: 420; easing.type: Easing.OutCubic } }
                    RuntimeLoader { source: root.axoArt ? "file://" + root.axoArt + "/axo-head.glb" : ""; scale: Qt.vector3d(100, 100, 100) }

                    // the antenna's ball: pulses while he thinks, flashes when he's angry
                    Model {
                        source: "#Sphere"
                        position: Qt.vector3d(42, 427, 0)
                        scale: Qt.vector3d(0.4, 0.4, 0.4)
                        property real glow: 1
                        materials: PrincipledMaterial {
                            lighting: PrincipledMaterial.NoLighting
                            baseColor: root.accent2
                            emissiveFactor: Qt.vector3d(parent.glow, parent.glow, parent.glow)
                        }
                        SequentialAnimation on glow {
                            loops: Animation.Infinite
                            NumberAnimation { to: root.face === "angry" ? 3 : 1.7; duration: root.face === "angry" ? 90 : root.face === "think" ? 380 : 1100; easing.type: Easing.InOutSine }
                            NumberAnimation { to: 0.7; duration: root.face === "angry" ? 90 : root.face === "think" ? 380 : 1100; easing.type: Easing.InOutSine }
                        }
                    }

                    // the face, on the visor
                    Eye { side: -1 }
                    Eye { side: 1 }
                    Node {
                        id: mouth
                        position: Qt.vector3d(0, 110 + (root.face === "sad" || root.face === "angry" || root.face === "sulk" ? -8 : 0), 164)
                        readonly property string shape: root.face === "oops" ? "o"
                                                      : ["sad", "angry", "sulk"].indexOf(root.face) >= 0 ? "frown"
                                                      : root.face === "think" ? "flat" : "smile"
                        RuntimeLoader {
                            visible: mouth.shape !== "o"
                            source: root.axoArt ? "file://" + root.axoArt + "/axo-mouth.glb" : ""
                            eulerRotation.z: mouth.shape === "frown" ? 180 : 0
                            scale: Qt.vector3d(100 * (root.face === "celebrate" || root.face === "excited" ? 1.25 : root.face === "sulk" ? 0.7 : 1),
                                               100 * (mouth.shape === "flat" ? 0.25 : 1), 100)
                        }
                        RuntimeLoader {
                            visible: mouth.shape === "o"
                            source: root.axoArt ? "file://" + root.axoArt + "/axo-mouth-o.glb" : ""
                            scale: Qt.vector3d(100, 100, 100)
                        }
                    }
                }
            }
        }
        // his head and body, so flying pieces bounce off him (only while the physics runs: after the smash)
        DynamicRigidBody {
            isKinematic: true
            kinematicPosition: Qt.vector3d(root.axoAt.x + axo.shake, torso.y + 171, root.axoAt.z)
            physicsMaterial: wood
            collisionShapes: [
                BoxShape { extents: Qt.vector3d(420, 330, 300) },
                BoxShape { extents: Qt.vector3d(170, 165, 150); y: -255 }
            ]
        }
        Hand { id: hand; side: 1 }
        Hand { id: handL; side: -1 }
    }

    // ── his eyes: a glowing pill, ∩ when he's happy; they blink, slant, squint and look about ────────────
    component Eye: Node {
        id: eye
        property int side: 1
        property real blink: 1
        readonly property bool happy: ["happy", "celebrate", "wave"].indexOf(root.face) >= 0
        readonly property var look: ({   // [sx, sy, tilt (+: the inner end down, angry), dx, dy]
            idle: [1, 1, 0, 0, 0], watch: [1, 1, 0, 0, 0], think: [1, 0.85, 0, -14, 12],
            excited: [1.18, 1.18, 0, 0, 0], oops: [0.72, 0.72, 0, 0, 4], sad: [1, 0.78, -18, 0, -4],
            angry: [1.22, 0.5, 24, 0, -6], sulk: [1.05, 0.3, 0, 22, -10], celebrate: [1, 1, 0, 0, 0],
            happy: [1, 1, 0, 0, 0], wave: [1, 1, 0, 0, 0] })[root.face] || [1, 1, 0, 0, 0]
        position: Qt.vector3d(side * 70 + look[3], 173 + look[4], 164)
        eulerRotation.z: side * look[2]
        Behavior on eulerRotation { Vector3dAnimation { duration: 220 } }
        Behavior on position { Vector3dAnimation { duration: 260; easing.type: Easing.OutCubic } }
        RuntimeLoader {
            visible: !eye.happy
            source: root.axoArt ? "file://" + root.axoArt + "/axo-eye.glb" : ""
            scale: Qt.vector3d(100 * eye.look[0], 100 * eye.look[1] * eye.blink, 100)
        }
        RuntimeLoader {
            visible: eye.happy
            source: root.axoArt ? "file://" + root.axoArt + "/axo-eye-happy.glb" : ""
            scale: Qt.vector3d(100, 100, 100)
        }
        SequentialAnimation {           // a blink every few seconds (both eyes together: same clock)
            running: true
            loops: Animation.Infinite
            PauseAnimation { duration: 3400 }
            NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
            NumberAnimation { target: eye; property: "blink"; to: 1; duration: 110 }
            PauseAnimation { duration: 2100 }
            NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
            NumberAnimation { target: eye; property: "blink"; to: 1; duration: 90 }
            NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
            NumberAnimation { target: eye; property: "blink"; to: 1; duration: 110 }
        }
    }

    // ── his hands: they float beside him, carry his pieces, wave, cheer, and smash ────────────────────
    component Hand: Node {
        id: hd
        property int side: 1
        property bool holding: false
        property real wig: 0
        SequentialAnimation on wig {
            loops: Animation.Infinite
            NumberAnimation { from: -1; to: 1; duration: root.face === "wave" ? 260 : root.face === "celebrate" ? 200 : 1500; easing.type: Easing.InOutSine }
            NumberAnimation { from: 1; to: -1; duration: root.face === "wave" ? 260 : root.face === "celebrate" ? 200 : 1500; easing.type: Easing.InOutSine }
        }
        // where it floats for each thing he does (relative to him), the right hand (side 1) and the left
        function rest() {
            const a = root.axoAt, b = axo.bob, w = wig, x = side
            switch (root.act) {
            case "windup": return Qt.vector3d(x * 250, 720, a.z + 230)
            case "slam": return Qt.vector3d(x * 210, 42, -330)
            case "sulk": return Qt.vector3d(x * 80 + 60, 160 + b + (x > 0 ? 22 : 0), a.z + 170)
            case "cheer": return Qt.vector3d(x * 330, 600 + b + w * 40, a.z + 60)
            case "shrug": return Qt.vector3d(x * 420, 300 + b, a.z + 140)
            }
            switch (root.face) {
            case "wave": return x > 0 ? Qt.vector3d(380 + w * 40, 540 + b, a.z + 80) : Qt.vector3d(-310, 150 + b, a.z + 170)
            case "think": return x > 0 ? Qt.vector3d(95, 214 + b, a.z + 200) : Qt.vector3d(-310, 150 + b, a.z + 170)
            case "celebrate": return Qt.vector3d(x * 330, 560 + b + w * 40, a.z + 60)
            case "excited": return Qt.vector3d(x * 290, 260 + b + w * 12, a.z + 250)
            case "oops": return Qt.vector3d(x * 230, 380 + b, a.z + 260)
            case "sad": return Qt.vector3d(x * 250, 70 + b, a.z + 150)
            }
            return Qt.vector3d(x * 310, 150 + b + w * 8, a.z + 170)
        }
        // each frame it eases towards where it should be (it follows him as he bobs); carrying a piece, it
        // reaches over it first, then sticks to it (the piece calls carryTo as it goes)
        readonly property vector3d restPos: rest()
        property vector3d goal
        property bool snap: false
        Component.onCompleted: position = restPos
        FrameAnimation {
            running: true
            onTriggered: {
                const fast = root.act === "slam" ? 38 : hd.holding ? 11 : 7
                const k = hd.snap ? 1 : 1 - Math.exp(-frameTime * fast)
                hd.position = root.lerp(hd.position, hd.holding ? hd.goal : hd.restPos, k)
            }
        }
        function reach(at, idx) { root.carry = idx; root.carrier = hd; goal = at; snap = false; holding = true }
        function carryTo(at) { goal = at; snap = true; holding = true }
        function release() { if (root.carrier === hd) { root.carry = -1; root.carrier = null } snap = false; holding = false }
        RuntimeLoader {
            source: root.axoArt ? "file://" + root.axoArt + "/axo-hand.glb" : ""
            scale: Qt.vector3d(100, 100, 100)
            eulerRotation: Qt.vector3d(hd.wig * 6, 0, hd.side * 8 + hd.wig * 5)
        }
    }

    // ── he lost: he gets angry, rises, and smashes the board ────────────────────────────────────────
    SequentialAnimation {
        id: smash
        ScriptAction { script: { root.act = "windup"; trembling.restart() } }
        NumberAnimation { target: axo; property: "rise"; to: 90; duration: 700; easing.type: Easing.OutCubic }
        PauseAnimation { duration: 450 }
        ScriptAction { script: { trembling.stop(); axo.shake = 0; root.act = "slam" } }
        NumberAnimation { target: axo; property: "rise"; to: -20; duration: 110; easing.type: Easing.InQuad }
        ScriptAction { script: root.wreck() }
        PauseAnimation { duration: 700 }
        NumberAnimation { target: axo; property: "rise"; to: 0; duration: 500; easing.type: Easing.OutCubic }
        ScriptAction { script: root.act = "sulk" }
    }
    SequentialAnimation {
        id: trembling
        loops: Animation.Infinite
        NumberAnimation { target: axo; property: "shake"; to: 7; duration: 30 }
        NumberAnimation { target: axo; property: "shake"; to: -7; duration: 30 }
    }
    SequentialAnimation {
        id: cheer
        NumberAnimation { target: axo; property: "rise"; to: 120; duration: 260; easing.type: Easing.OutQuad }
        ParallelAnimation {
            NumberAnimation { target: axo; property: "spin"; from: 0; to: 360; duration: 900; easing.type: Easing.InOutCubic }
            SequentialAnimation {
                PauseAnimation { duration: 500 }
                NumberAnimation { target: axo; property: "rise"; to: 0; duration: 400; easing.type: Easing.OutBounce }
            }
        }
        ScriptAction { script: axo.spin = 0 }
        PauseAnimation { duration: 2200 }
        ScriptAction { script: if (root.act === "cheer") root.act = "play" }
    }
    SequentialAnimation {
        id: quake               // the camera jumps when his fists land
        NumberAnimation { target: orbit; property: "y"; to: 192; duration: 40 }
        NumberAnimation { target: orbit; property: "y"; to: 224; duration: 50 }
        NumberAnimation { target: orbit; property: "y"; to: 202; duration: 60 }
        NumberAnimation { target: orbit; property: "y"; to: 214; duration: 70 }
        NumberAnimation { target: orbit; property: "y"; to: 210; duration: 80 }
    }

    function wreck() {
        wrecked = true
        bubble.show(salty ? "FUUUUUUCK!!" : "NOOOOOOO!!")
        queue = []
        busy = false
        hand.release()
        handL.release()
        quake.restart()
        smashed()
        for (let i = 0; i < men.count; i++) {      // everything takes off from where it stands now
            const b = men.objectAt(i)
            if (!b) continue
            b.reset(b.position, b.eulerRotation)
        }
        board.reset(board.position, board.eulerRotation)
        world.running = true
        world.kick = true
        settle.restart()
    }
    // the first physics frame: the fists land: everything near them flies, the rest jumps
    function launch() {
        const fists = [Qt.vector3d(210, 0, -330), Qt.vector3d(-210, 0, -330)]
        for (let i = 0; i < men.count; i++) {
            const b = men.objectAt(i)
            if (!b) continue
            const at = b.position
            let near = fists[0].minus(at).length() < fists[1].minus(at).length() ? fists[0] : fists[1]
            let away = at.minus(near); away.y = 0
            const d = Math.max(60, away.length())
            away = away.normalized()
            const blast = Math.max(0.45, 1.2 - d / 1000)
            const r = () => Math.random() * 2 - 1
            b.setLinearVelocity(Qt.vector3d(away.x * 850 * blast + r() * 240, (1500 + Math.random() * 1250) * blast,
                                            away.z * 850 * blast + 420 + r() * 240))
            b.setAngularVelocity(Qt.vector3d(r() * 16, r() * 10, r() * 16))
        }
        board.setLinearVelocity(Qt.vector3d(0, 1700, 300))
        board.setAngularVelocity(Qt.vector3d(-4.2, (Math.random() - 0.5) * 1.6, (Math.random() - 0.5) * 2))
    }
    // a new game, or a take-back: the board flies home and every piece back to its square
    function unwreck() {
        world.running = false
        settle.stop()
        boardHome.fromPos = board.position
        boardHome.fromRot = board.eulerRotation
        boardHome.restart()
        wrecked = false
        for (let i = 0; i < men.count; i++) {
            const b = men.objectAt(i)
            if (!b) continue
            b.fromRot = b.eulerRotation
            b.go(120 + i * 22, 320, 700, false, null)
        }
    }
    SequentialAnimation {
        id: boardHome
        property vector3d fromPos
        property vector3d fromRot
        property real k: 0
        NumberAnimation { target: boardHome; property: "k"; from: 0; to: 1; duration: 600; easing.type: Easing.InOutCubic }
        onKChanged: {
            board.position = root.lerp(fromPos, Qt.vector3d(0, -8, 0), k).plus(Qt.vector3d(0, 260 * Math.sin(Math.PI * k), 0))
            board.eulerRotation = root.lerp(fromRot, Qt.vector3d(0, root.flipped ? 180 : 0, 0), k)
        }
    }

    // ── what he says, in a bubble by his head ───────────────────────────────────────────────────────
    Rectangle {
        id: bubble
        property string text: ""
        property point at: Qt.point(0, 0)
        visible: opacity > 0
        opacity: 0
        Behavior on opacity { NumberAnimation { duration: 220 } }
        x: Math.min(root.width - width - 12, Math.max(12, at.x + 40))
        y: Math.max(12, at.y - height - 6)
        width: Math.min(340 * root.textScale, said.implicitWidth + 28 * root.textScale)
        height: said.implicitHeight + 20 * root.textScale
        radius: 16 * root.textScale
        color: "#f2161214"
        border.color: root.accent
        border.width: 1.5
        Text {
            id: said
            anchors.centerIn: parent
            width: Math.min(312 * root.textScale, implicitWidth)
            text: bubble.text
            wrapMode: Text.WordWrap
            color: "#f4eeee"
            font.pixelSize: 14 * root.textScale
            font.bold: root.textScale > 1
        }
        SequentialAnimation { id: hush; PauseAnimation { duration: 6000 } ScriptAction { script: bubble.opacity = 0 } }
        function show(t) {
            text = t
            const p = view.mapFrom3DScene(Qt.vector3d(150, 720, root.axoAt.z))
            at = Qt.point(p.x, p.y)
            opacity = t ? 1 : 0
            if (t) hush.restart()
        }
    }
    onSpeechChanged: bubble.show(speech)

    OrbitCameraController {
        anchors.fill: parent
        origin: orbit
        camera: cam
        panEnabled: false
    }
    property int hover: -1
    function under(pos) {
        if (wrecked) return -1
        const p = view.mapFromItem(root, pos.x, pos.y)
        return squareUnder(p.x, p.y)
    }
    HoverHandler {
        cursorShape: root.hover >= 0 ? Qt.PointingHandCursor : Qt.ArrowCursor
        onPointChanged: root.hover = hovered ? root.under(point.position) : -1
        onHoveredChanged: if (!hovered) root.hover = -1
    }
    TapHandler {
        onTapped: (pt) => {
            const sq = root.under(pt.position)
            root.hover = sq
            if (sq >= 0) root.squareClicked(sq)
        }
    }
}
