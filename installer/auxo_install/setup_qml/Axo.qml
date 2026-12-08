import QtQuick
import QtQuick3D
import QtQuick3D.AssetUtils

// Axo, in 3D, as the installer's guide: he hovers on his jet, blinks, looks about, and his face and hands
// follow his mood. Parts: axo-*.glb (branding/chess3d/axo3d.py), recoloured to the accent by the backend.
Node {
    id: axo
    property string art: ""
    property string mood: "wave"      // wave idle happy think point excited celebrate oops work
    property color accent: "#e11d2e"
    property color accent2: "#ff5a3c"
    property real bob: 0
    property real lift: 0
    property real spin: 0
    property real lookX: 0           // -1 … 1: where he looks (the panel is to his right)
    eulerRotation.y: spin

    SequentialAnimation on bob {
        loops: Animation.Infinite
        NumberAnimation { from: 0; to: 16; duration: 1400; easing.type: Easing.InOutSine }
        NumberAnimation { from: 16; to: 0; duration: 1400; easing.type: Easing.InOutSine }
    }

    function part(n) { return art ? "file://" + art + "/" + n + ".glb" : "" }

    Node {
        id: torso
        y: 236 + axo.bob + axo.lift
        RuntimeLoader { source: axo.part("axo-body"); scale: Qt.vector3d(100, 100, 100) }
        // the jet
        Node {
            y: -178
            Model {
                id: flame
                source: "#Cone"; eulerRotation.x: 180; y: -34
                property real flick: 1
                scale: Qt.vector3d(0.36, 0.75 * flick, 0.36)
                materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: axo.accent2
                                                emissiveFactor: Qt.vector3d(1.4, 1.4, 1.4); opacity: 0.7
                                                blendMode: PrincipledMaterial.Screen }
                SequentialAnimation on flick {
                    loops: Animation.Infinite
                    NumberAnimation { to: 1.25; duration: 70 }
                    NumberAnimation { to: 0.85; duration: 90 }
                    NumberAnimation { to: 1.1; duration: 60 }
                    NumberAnimation { to: 0.9; duration: 80 }
                }
            }
            Model { source: "#Sphere"; y: -6; scale: Qt.vector3d(0.34, 0.2, 0.34)
                    materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: "#ffd9cc"
                                                    emissiveFactor: Qt.vector3d(2, 2, 2) } }
            PointLight { y: -40; color: axo.accent2; brightness: 2.2 * flame.flick; quadraticFade: 2.5; constantFade: 0.4 }
        }
        Node {
            id: head
            y: 6
            eulerRotation: {
                switch (axo.mood) {
                case "think": return Qt.vector3d(11, 18, 12)
                case "point": return Qt.vector3d(-4, 26, -6)
                case "oops": return Qt.vector3d(12, 0, 0)
                case "work": return Qt.vector3d(-14, 10, 0)
                case "celebrate": return Qt.vector3d(10, 0, Math.sin(axo.bob / 3) * 7)
                default: return Qt.vector3d(-3, 14 + axo.lookX * 16, 0)
                }
            }
            Behavior on eulerRotation { Vector3dAnimation { duration: 450; easing.type: Easing.OutCubic } }
            RuntimeLoader { source: axo.part("axo-head"); scale: Qt.vector3d(100, 100, 100) }
            Model {
                source: "#Sphere"; position: Qt.vector3d(42, 427, 0); scale: Qt.vector3d(0.4, 0.4, 0.4)
                property real glow: 1
                materials: PrincipledMaterial { lighting: PrincipledMaterial.NoLighting; baseColor: axo.accent2
                                                emissiveFactor: Qt.vector3d(parent.glow, parent.glow, parent.glow) }
                SequentialAnimation on glow {
                    loops: Animation.Infinite
                    NumberAnimation { to: 1.8; duration: axo.mood === "work" ? 300 : 1100; easing.type: Easing.InOutSine }
                    NumberAnimation { to: 0.7; duration: axo.mood === "work" ? 300 : 1100; easing.type: Easing.InOutSine }
                }
            }
            Repeater3D {
                model: [-1, 1]
                Node {
                    id: eye
                    required property int modelData
                    property real blink: 1
                    readonly property bool happy: ["happy", "celebrate", "wave"].indexOf(axo.mood) >= 0
                    readonly property var look: ({ think: [1, 0.85, 0, -14, 12], excited: [1.18, 1.18, 0, 0, 0],
                                                   oops: [0.72, 0.72, 0, 0, 4], work: [1.05, 0.55, 0, 6, -10],
                                                   point: [1, 1, 0, 16, 2] })[axo.mood] || [1, 1, 0, axo.lookX * 12, 0]
                    position: Qt.vector3d(modelData * 70 + look[3], 173 + look[4], 164)
                    Behavior on position { Vector3dAnimation { duration: 260; easing.type: Easing.OutCubic } }
                    RuntimeLoader { visible: !eye.happy; source: axo.part("axo-eye")
                                    scale: Qt.vector3d(100 * eye.look[0], 100 * eye.look[1] * eye.blink, 100) }
                    RuntimeLoader { visible: eye.happy; source: axo.part("axo-eye-happy"); scale: Qt.vector3d(100, 100, 100) }
                    SequentialAnimation {
                        running: true; loops: Animation.Infinite
                        PauseAnimation { duration: 3300 }
                        NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
                        NumberAnimation { target: eye; property: "blink"; to: 1; duration: 110 }
                        PauseAnimation { duration: 2400 }
                        NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
                        NumberAnimation { target: eye; property: "blink"; to: 1; duration: 90 }
                        NumberAnimation { target: eye; property: "blink"; to: 0.08; duration: 60 }
                        NumberAnimation { target: eye; property: "blink"; to: 1; duration: 110 }
                    }
                }
            }
            Node {
                position: Qt.vector3d(0, 110, 164)
                RuntimeLoader { visible: axo.mood !== "oops"; source: axo.part("axo-mouth")
                                scale: Qt.vector3d(100 * (axo.mood === "celebrate" || axo.mood === "excited" ? 1.25 : 1),
                                                   100 * (axo.mood === "think" || axo.mood === "work" ? 0.25 : 1), 100) }
                RuntimeLoader { visible: axo.mood === "oops"; source: axo.part("axo-mouth-o"); scale: Qt.vector3d(100, 100, 100) }
            }
        }
    }

    // the hands
    Repeater3D {
        model: [1, -1]
        Node {
            id: hd
            required property int modelData
            readonly property int side: modelData
            property real wig: 0
            SequentialAnimation on wig {
                loops: Animation.Infinite
                NumberAnimation { from: -1; to: 1; duration: axo.mood === "wave" ? 260 : axo.mood === "celebrate" ? 200 : axo.mood === "work" ? 180 : 1500; easing.type: Easing.InOutSine }
                NumberAnimation { from: 1; to: -1; duration: axo.mood === "wave" ? 260 : axo.mood === "celebrate" ? 200 : axo.mood === "work" ? 180 : 1500; easing.type: Easing.InOutSine }
            }
            readonly property vector3d goal: {
                const b = axo.bob + axo.lift, w = wig, x = side
                switch (axo.mood) {
                case "wave": return x > 0 ? Qt.vector3d(380 + w * 40, 540 + b, 80) : Qt.vector3d(-310, 150 + b, 170)
                case "think": return x > 0 ? Qt.vector3d(95, 214 + b, 200) : Qt.vector3d(-310, 150 + b, 170)
                case "point": return x > 0 ? Qt.vector3d(470, 330 + b + w * 6, 120) : Qt.vector3d(-300, 150 + b, 170)
                case "celebrate": return Qt.vector3d(x * 330, 560 + b + w * 40, 60)
                case "excited": return Qt.vector3d(x * 290, 260 + b + w * 12, 250)
                case "oops": return Qt.vector3d(x * 230, 380 + b, 260)
                case "work": return Qt.vector3d(x * 150 + w * 18, 120 + b + Math.abs(w) * 30, 300)
                }
                return Qt.vector3d(x * 310, 150 + b + w * 8, 170)
            }
            Component.onCompleted: position = goal
            FrameAnimation {
                running: true
                onTriggered: hd.position = hd.position.plus(hd.goal.minus(hd.position).times(1 - Math.exp(-frameTime * 7)))
            }
            RuntimeLoader { source: axo.part("axo-hand"); scale: Qt.vector3d(100, 100, 100)
                            eulerRotation: Qt.vector3d(hd.wig * 6, 0, hd.side * 8 + hd.wig * 5) }
        }
    }
}
