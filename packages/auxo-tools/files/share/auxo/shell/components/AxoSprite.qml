import QtQuick
import qs
import qs.services

// Axo, animated: one mood's strip of frames (auxo-axo makes them in your accent), crisp pixels.
Item {
    id: sp
    property string mood: Axo.mood
    property int px: 3                     // how big a pixel is
    property bool flip: false              // facing left
    readonly property int count: Math.max(1, Axo.frames[mood] || 1)
    readonly property int speed: ({ idle: 420, walk: 150, sleepy: 750, yawn: 380, excited: 150, celebrate: 170,
                                    hide: 500, watch: 520, dance: 230, think: 450, oops: 110, happy: 300,
                                    wave: 260 })[mood] || 400
    property int frame: 0
    width: Axo.w * px
    height: Axo.h * px
    clip: true
    onMoodChanged: frame = 0

    Image {
        x: -sp.frame * sp.width
        width: sp.width * sp.count
        height: sp.height
        source: Axo.sprites ? Axo.sprites + "/axo-" + sp.mood + ".png" : ""
        smooth: false
        mipmap: false
        cache: false
        sourceSize: Qt.size(Axo.w * sp.count, Axo.h)
        transform: Scale { origin.x: sp.frame * sp.width + sp.width / 2; xScale: sp.flip ? -1 : 1 }
    }
    Timer {
        interval: sp.speed
        running: sp.visible && Theme.animations
        repeat: true
        onTriggered: sp.frame = (sp.frame + 1) % sp.count
    }
}
