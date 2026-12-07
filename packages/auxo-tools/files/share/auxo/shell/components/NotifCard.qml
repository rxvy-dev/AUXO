import QtQuick
import Quickshell
import qs
import qs.services

// One notification: app icon, summary, body, actions. Click: the default action (or dismiss).
Rectangle {
    id: card
    property var n: null
    property bool compact: false
    implicitHeight: col.implicitHeight + 20
    radius: Theme.radius
    color: mouse.containsMouse ? Theme.bg3 : Theme.bg2
    border.width: 1
    border.color: n && n.urgency === 2 ? Theme.urgent : Theme.line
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
        anchors { left: parent.left; top: parent.top; margins: 10 }
width: 34; height: 34
        source: card.n ? (card.n.image || (card.n.appIcon ? Quickshell.iconPath(card.n.appIcon, true) : "")) : ""
        visible: source != "" && status === Image.Ready
        fillMode: Image.PreserveAspectFit; asynchronous: true
    }
    Icon { anchors.centerIn: icon; name: "bell"; size: 22; visible: !icon.visible; color: Theme.accent }
    Column {
        id: col
        anchors { left: icon.right; leftMargin: 10; right: close.left; rightMargin: 6; top: parent.top; topMargin: 10 }
spacing: 3
        Row {
            spacing: 8
            PText { text: card.n ? card.n.appName : ""; font.pixelSize: Theme.textS; color: Theme.accent }
        }
        PText { width: parent.width; text: card.n ? card.n.summary : ""; font.bold: true; font.pixelSize: Theme.text }
        PText { width: parent.width; text: card.n ? card.n.body : ""; color: Theme.muted; font.pixelSize: Theme.textS + 1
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
