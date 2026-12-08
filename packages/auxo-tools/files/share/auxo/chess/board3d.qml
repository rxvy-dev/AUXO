import QtQuick
import QtQuick3D
import QtQuick3D.Helpers
import QtQuick3D.AssetUtils

// Auxo Chess in 3D: the photoreal board and the boxwood & ebony set on a table, lit by a window.
// Drag to walk round it, scroll to come closer, click a piece and then a square.
// Python (auxo_chess3d.py) sets the properties; the slots keep each piece's identity so moves slide.
Item {
    id: root
    property var slots: []          // [{p: "N", sq: 6}] one per piece of the starting position; sq -1 = taken
    property int selected: -1
    property var targets: []
    property var last: []
    property int check: -1
    property bool flipped: false
    property string art: ""
    property string boardImage: ""
    property color accent: "#e11d2e"
    signal squareClicked(int sq)

    readonly property real s: 100                   // one square
    readonly property real frame: 8 * 0.065 / (1 - 2 * 0.065)
    function sqPos(sq, y) {
        const f = sq % 8, r = Math.floor(sq / 8)
        return Qt.vector3d((f - 3.5) * s, y || 0, (3.5 - r) * s)
    }
    function squareAt(p) {
        const f = Math.floor(p.x / s + 4), r = Math.floor(4 - p.z / s)
        return f >= 0 && f < 8 && r >= 0 && r < 8 ? r * 8 + f : -1
    }

    // the pieces keep their row, so a move animates instead of jumping
    ListModel { id: pieces }
    onSlotsChanged: {
        if (pieces.count !== slots.length) {
            pieces.clear()
            for (const x of slots) pieces.append({ p: x.p, sq: x.sq })
        } else {
            for (let i = 0; i < slots.length; i++) {
                if (pieces.get(i).sq !== slots[i].sq) pieces.setProperty(i, "sq", slots[i].sq)
                if (pieces.get(i).p !== slots[i].p) pieces.setProperty(i, "p", slots[i].p)
            }
        }
    }

    View3D {
        id: view
        anchors.fill: parent
        camera: cam
        environment: ExtendedSceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: "#0c0a09"
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.VeryHigh
            specularAAEnabled: true
            tonemapMode: SceneEnvironment.TonemapModeAces
            aoEnabled: true
            aoStrength: 60
            aoDistance: 9
            aoSoftness: 45
            exposure: 1.15
            // the room round the board (studio.hdr, rendered with the set): light and reflections
            lightProbe: Texture { source: root.art ? "file://" + root.art + "/studio.hdr" : "" }
            probeExposure: 1.3
            probeOrientation: Qt.vector3d(0, -60, 0)
        }

        Node {
            id: orbit
            eulerRotation: Qt.vector3d(-46, root.flipped ? 180 : 0, 0)
            PerspectiveCamera { id: cam; z: 1600; fieldOfView: 34; clipNear: 10; clipFar: 20000 }
        }

        // a window to the top left, a cool fill, a warm lamp
        DirectionalLight {
            eulerRotation: Qt.vector3d(-52, -38, 0)
            color: "#fff1de"
            brightness: 2.0
            castsShadow: true
            shadowMapQuality: Light.ShadowMapQualityVeryHigh
            shadowFactor: 78
            pcfFactor: 6
            shadowMapFar: 4000
        }
        DirectionalLight { eulerRotation: Qt.vector3d(-28, 145, 0); color: "#c8d8ff"; brightness: 0.5 }

        // the table
        Model {
            source: "#Rectangle"
            eulerRotation.x: -90
            y: -16
            scale: Qt.vector3d(60, 60, 1)
            materials: PrincipledMaterial { baseColor: "#0f0a07"; roughness: 0.6 }
        }
        // the board: the same render as the 2D board, on a block of wood
        Model {
            id: board
            source: "#Cube"
            pickable: true
            y: -8
            scale: Qt.vector3d(8 + 2 * root.frame, 0.16, 8 + 2 * root.frame)
            materials: PrincipledMaterial {
                baseColorMap: Texture { source: root.boardImage; generateMipmaps: true; mipFilter: Texture.Linear }
                roughness: 0.32
                clearcoatAmount: 0.35
                clearcoatRoughnessAmount: 0.15
            }
        }

        // the last move, the picked piece, check
        Repeater3D {
            model: root.last
            Model {
                required property int modelData
                source: "#Rectangle"; eulerRotation.x: -90; position: root.sqPos(modelData, 0.4)
                materials: PrincipledMaterial { baseColor: "#f5d76e"; opacity: 0.28; lighting: PrincipledMaterial.NoLighting }
            }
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

        // the pieces
        Repeater3D {
            model: pieces
            Node {
                id: pc
                required property string p
                required property int sq
                readonly property bool white: p === p.toUpperCase()
                readonly property string kind: ({ K: "king", Q: "queen", R: "rook", B: "bishop", N: "knight", P: "pawn" })[p.toUpperCase()]
                visible: sq >= 0
                position: root.sqPos(Math.max(0, sq), 0)
                Behavior on position { Vector3dAnimation { duration: 420; easing.type: Easing.InOutCubic } }
                RuntimeLoader {
                    source: root.art ? "file://" + root.art + "/" + (pc.white ? "w-" : "b-") + pc.kind + ".glb" : ""
                    scale: Qt.vector3d(100, 100, 100)
                    eulerRotation.y: pc.kind === "knight" ? (pc.white ? -40 : 140) : 0
                }
                Model {   // what a click hits: the piece's own square
                    property int square: pc.sq
                    source: "#Cylinder"
                    pickable: true
                    y: 80
                    scale: Qt.vector3d(0.75, 1.6, 0.75)
                    materials: PrincipledMaterial { opacity: 0.0; lighting: PrincipledMaterial.NoLighting }
                }
            }
        }
    }

    OrbitCameraController {
        anchors.fill: parent
        origin: orbit
        camera: cam
        panEnabled: false
    }
    TapHandler {
        onTapped: (pt) => {
            const hit = view.pick(pt.position.x, pt.position.y)
            if (!hit.objectHit) return
            const sq = hit.objectHit.square !== undefined ? hit.objectHit.square : root.squareAt(hit.scenePosition)
            if (sq >= 0) root.squareClicked(sq)
        }
    }
}
