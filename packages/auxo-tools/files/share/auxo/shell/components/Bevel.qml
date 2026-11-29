import QtQuick

// A 1998 bevel: light on the top and left, dark on the bottom and right (raised), or the
// other way round (sunken: a pressed button, the tray, the clock).
Rectangle {
    id: b
    property bool sunken: false
    property bool deep: true                      // two-pixel edges (buttons, windows) or one (the tray)
    readonly property color face: "#c0c0c0"
    readonly property color light: "#ffffff"
    readonly property color shade: "#808080"
    readonly property color dark: "#0a0a0a"
    color: face
    // outer edge
    Rectangle { anchors { left: parent.left; top: parent.top; right: parent.right } height: 1
                color: b.sunken ? (b.deep ? b.dark : b.shade) : (b.deep ? b.light : b.light) }
    Rectangle { anchors { left: parent.left; top: parent.top; bottom: parent.bottom } width: 1
                color: b.sunken ? (b.deep ? b.dark : b.shade) : b.light }
    Rectangle { anchors { left: parent.left; bottom: parent.bottom; right: parent.right } height: 1
                color: b.sunken ? b.light : b.dark }
    Rectangle { anchors { right: parent.right; top: parent.top; bottom: parent.bottom } width: 1
                color: b.sunken ? b.light : b.dark }
    // inner edge
    Rectangle { visible: b.deep; x: 1; y: 1; width: parent.width - 2; height: 1; color: b.sunken ? b.shade : b.face }
    Rectangle { visible: b.deep; x: 1; y: 1; width: 1; height: parent.height - 2; color: b.sunken ? b.shade : b.face }
    Rectangle { visible: b.deep; x: 1; y: parent.height - 2; width: parent.width - 2; height: 1; color: b.sunken ? b.face : b.shade }
    Rectangle { visible: b.deep; x: parent.width - 2; y: 1; width: 1; height: parent.height - 2; color: b.sunken ? b.face : b.shade }
}
