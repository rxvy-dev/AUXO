import QtQuick
import qs
import qs.components
import qs.services

// Wi-Fi · volume · battery, in a row.
Row {
    spacing: 10
    property int size: 17
    AxoMini { anchors.verticalCenter: parent.verticalCenter }
    Icon { name: Net.icon; size: parent.size; color: Net.kind === "none" ? Theme.muted : Theme.fg }
    Icon { name: Bt.on ? "radio" : ""; size: parent.size; visible: Bt.on }
    Icon {
        name: Audio.icon; size: parent.size
        // click: pick speakers/headphones/mic; scroll: volume
        MouseArea { anchors.fill: parent; anchors.margins: -6; cursorShape: Qt.PointingHandCursor
                    acceptedButtons: Qt.LeftButton | Qt.RightButton
                    onClicked: e => e.button === Qt.RightButton ? Shell.soundApp() : Shell.openSound()
                    onWheel: e => Audio.setVolume(Audio.volume + (e.angleDelta.y > 0 ? 0.05 : -0.05)) }
    }
    Row {
        visible: Sys.hasBattery
        spacing: 3
        Icon { name: Sys.charging ? "zap" : Sys.batteryIcon; size: parent.parent.size
               color: Sys.batteryPct <= 15 && !Sys.charging ? Theme.urgent : Theme.fg }
        PText { text: Sys.batteryPct + "%"; font.pixelSize: Theme.textS; color: Theme.muted; height: parent.height }
    }
    Icon { name: "bell-off"; size: parent.size; visible: Notifs.dnd; color: Theme.accent }
}
