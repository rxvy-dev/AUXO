import QtQuick
import qs

// An icon by name: Icon { name: "wifi" }. Line icons in the rounded look, pixel ones in the pixel look
// (a name only the pixel set has falls back to it).
Text {
    property string name: "frame"
    property int size: 18
    readonly property bool lineIcon: !Theme.pixel && Icons.line[name] !== undefined
    text: lineIcon ? Icons.line[name] : Icons.get(name)
    color: Theme.fg
    font.family: lineIcon ? Icons.lineFamily : Icons.family
    font.pixelSize: lineIcon ? Math.round(size * 1.05) : size
    renderType: lineIcon ? Text.QtRendering : Text.NativeRendering
    horizontalAlignment: Text.AlignHCenter
    verticalAlignment: Text.AlignVCenter
}
