import QtQuick
import Quickshell
import qs
import qs.services

// One notification: app icon, summary, body, actions. Click: the default action (or dismiss).
// In the Windows and Mac layouts it's drawn as theirs are: Windows 11's grey card (the app's name small
// and quiet above), macOS's frosted rounded one.
Rectangle {
    id: card
    property var n: null
    property bool compact: false
    readonly property bool win: Config.layout === "windows" && !Theme.pixel
    readonly property bool mac: Config.layout === "mac" && !Theme.pixel
    implicitHeight: col.implicitHeight + (mac ? 24 : 20)
    radius: win ? WinUI.radiusFlyout : mac ? 16 : Theme.radius
    color: win ? (mouse.containsMouse ? Qt.rgba(0.2, 0.2, 0.2, 0.98) : Qt.rgba(0.17, 0.17, 0.17, 0.98))
         : mac ? "transparent"
         : mouse.containsMouse ? Theme.bg3 : Theme.bg2
    border.width: mac ? 0 : 1
    Glass { anchors.fill: parent; visible: card.mac; radius: card.radius }     // Liquid Glass
    border.color: n && n.urgency === 2 ? Theme.urgent : win ? WinUI.strokeStrong : mac ? Qt.rgba(1, 1, 1, 0.12) : Theme.line
    Behavior on color { ColorAnimation { duration: Theme.fast; easing.type: Theme.fade } }
    MouseArea {
        id: mouse
        anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
        onClicked: {
            if (!card.n) return
            const def = card.n.actions.find(a => a.identifier === "default")
            if (def) def.invoke(); else card.n.dismiss()
        }
    }
    Image {
        id: icon
        anchors { left: parent.left; top: parent.top; margins: card.mac ? 12 : 10; topMargin: card.win ? 34 : card.mac ? 12 : 10 }
        width: card.win ? 32 : 34; height: width
        source: card.n ? (card.n.image || (card.n.appIcon ? Quickshell.iconPath(card.n.appIcon, true) : "")) : ""
        visible: source != "" && status === Image.Ready
        fillMode: Image.PreserveAspectFit; asynchronous: true
    }
    Icon { anchors.centerIn: icon; name: "bell"; size: 22; visible: !icon.visible; color: card.win || card.mac ? "#ffffff" : Theme.accent }
    Column {
        id: col
        anchors { left: icon.right; leftMargin: card.mac ? 12 : 10; right: close.left; rightMargin: 6; top: parent.top
                  topMargin: card.mac ? 12 : 10 }
        spacing: 3
        Row {   // the app's name (Windows: small and grey, on its own line above, across the card)
            spacing: 8
            x: card.win ? -icon.width - 10 : 0
            PText { text: card.n ? card.n.appName : ""; font.pixelSize: card.win ? WinUI.caption : Theme.textS
                    color: card.win ? WinUI.text2 : card.mac ? Qt.rgba(1, 1, 1, 0.55) : Theme.accent
                    visible: !card.mac }
        }
        Item { width: 1; height: card.win ? 6 : 0 }
        PText { width: parent.width; text: card.n ? card.n.summary : ""; font.bold: true
                font.pixelSize: card.win ? WinUI.body : card.mac ? 13 : Theme.text }
        PText { width: parent.width; text: card.n ? card.n.body : ""
                color: card.win ? WinUI.text2 : card.mac ? Qt.rgba(1, 1, 1, 0.82) : Theme.muted
                font.pixelSize: card.win ? WinUI.body : card.mac ? 13 : Theme.textS + 1
                wrapMode: Text.Wrap; maximumLineCount: card.compact ? 2 : 4; elide: Text.ElideRight
                visible: text !== "" }
        Row {
            spacing: 6
            visible: !card.compact && card.n && card.n.actions.length > 0
            Repeater {
                model: card.n ? card.n.actions.filter(a => a.identifier !== "default") : []
                Rectangle {
                    required property var modelData
                    height: 26; width: lbl.implicitWidth + 20; radius: Theme.radius
                    color: am.containsMouse ? Theme.accent : Theme.bg3
                    PText { id: lbl; anchors.centerIn: parent; text: modelData.text; font.pixelSize: Theme.textS
                            color: am.containsMouse ? Theme.accentFg : Theme.fg }
                    MouseArea { id: am; anchors.fill: parent; hoverEnabled: true; onClicked: modelData.invoke() }
                }
            }
        }
    }
    Icon {
        id: close
        anchors { right: parent.right; top: parent.top; margins: 8 }
name: "close"; size: 16; color: cm.containsMouse ? Theme.fg : Theme.muted
        MouseArea { id: cm; anchors.fill: parent; anchors.margins: -6; hoverEnabled: true; onClicked: if (card.n) card.n.dismiss() }
    }
}
