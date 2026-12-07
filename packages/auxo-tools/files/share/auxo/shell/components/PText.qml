import QtQuick
import qs

// Text in the shell's font (Inter, or the pixel font in the pixel look, kept crisp).
Text {
    color: Theme.fg
    font.family: Theme.font
    font.pixelSize: Theme.text
    renderType: Theme.pixel ? Text.NativeRendering : Text.QtRendering
    font.hintingPreference: Font.PreferFullHinting
    elide: Text.ElideRight
    verticalAlignment: Text.AlignVCenter
}
