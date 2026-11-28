import QtQuick
import qs

// Text in the Auxo pixel font, kept crisp.
Text {
    color: Theme.fg
    font.family: Theme.font
    font.pixelSize: Theme.text
    renderType: Text.NativeRendering
    font.hintingPreference: Font.PreferFullHinting
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
