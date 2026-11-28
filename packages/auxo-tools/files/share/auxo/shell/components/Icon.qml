import QtQuick
import qs

// A pixel icon (Pixelarticons): Icon { name: "wifi" }
Text {
    property string name: "frame"
    property int size: 18
    text: Icons.get(name)
    color: Theme.fg
    font.family: Icons.family
    font.pixelSize: size
    renderType: Text.NativeRendering
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
}
