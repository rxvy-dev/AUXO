import QtQuick
import qs
import qs.services

// Axo's pet (cat, drone, slime or baby Axo): its frames from auxo-axo, crisp pixels, next to him.
Item {
    id: pet
    property int px: 3
    property bool flip: false
    property int frame: 0
    visible: Axo.pet !== ""
    width: Axo.pw * px
    height: Axo.ph * px
    clip: true
    Image {
        x: -pet.frame * pet.width
        width: pet.width * Math.max(1, Axo.petFrames)
        height: pet.height
        source: Axo.pet !== "" && Axo.sprites ? Axo.sprites + "/pet.png" : ""
        smooth: false
        cache: false
        sourceSize: Qt.size(Axo.pw * Math.max(1, Axo.petFrames), Axo.ph)
        transform: Scale { origin.x: pet.frame * pet.width + pet.width / 2; xScale: pet.flip ? -1 : 1 }
    }
    Timer {
        interval: Axo.pet === "drone" ? 160 : Axo.pet === "slime" ? 260 : 420
        running: pet.visible && Theme.animations
        repeat: true
        onTriggered: pet.frame = (pet.frame + 1) % Math.max(1, Axo.petFrames)
    }
}
