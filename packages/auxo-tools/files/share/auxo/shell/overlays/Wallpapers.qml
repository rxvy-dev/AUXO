import QtQuick
import QtQuick.Controls
import Qt.labs.folderlistmodel
import Quickshell
import qs
import qs.components

// Pick a wallpaper: Auxo's own and ~/Pictures/Wallpapers. The colours follow the picture.
Sheet {
    id: o
    ns: "auxo-wallpapers"
    open: Shell.wallpapers
    onClose: Shell.wallpapers = false
    property string source: "/usr/share/wallpapers"
    function apply(path) {
        Quickshell.execDetached(["auxo-tweak", "look", "set", "wallpaper=" + path])
    }
    Panel {
        anchors.centerIn: parent
        width: Math.min(parent.width - 80, 1100); height: Math.min(parent.height - 120, 680)
        MouseArea { anchors.fill: parent }
        Row {
            id: head
            anchors { top: parent.top; left: parent.left; margins: 20 }
spacing: 12
            PText { text: "Wallpaper"; font.pixelSize: Theme.textXL; font.bold: true; height: 40 }
            Repeater {
                model: [["Auxo", "/usr/share/wallpapers"], ["Mine", Quickshell.env("HOME") + "/Pictures/Wallpapers"],
                        ["Pictures", Quickshell.env("HOME") + "/Pictures"]]
                Rectangle {
                    required property var modelData
                    height: 32; width: tl.implicitWidth + 24; radius: Theme.radius; anchors.verticalCenter: parent.verticalCenter
                    color: o.source === modelData[1] ? Theme.accent : tm.containsMouse ? Theme.bg3 : Theme.bg2
                    PText { id: tl; anchors.centerIn: parent; text: modelData[0]; color: o.source === modelData[1] ? Theme.accentFg : Theme.fg }
                    MouseArea { id: tm; anchors.fill: parent; hoverEnabled: true; onClicked: o.source = modelData[1] }
                }
            }
        }
        PText { anchors { top: parent.top; right: parent.right; margins: 28 }
color: Theme.muted; font.pixelSize: Theme.textS
                text: "Colours follow the wallpaper · Esc to close" }
        GridView {
            id: grid
            anchors { top: head.bottom; left: parent.left; right: parent.right; bottom: parent.bottom; margins: 20 }
clip: true
            cellWidth: width / 4; cellHeight: cellWidth * 0.62
            model: FolderListModel {
                folder: "file://" + o.source
                nameFilters: ["*.png", "*.jpg", "*.jpeg", "*.webp"]
                showDirs: false
            }
            delegate: Item {
                required property string filePath
                width: grid.cellWidth; height: grid.cellHeight
                Rectangle {
                    anchors { fill: parent; margins: 6 }
radius: Theme.radius; color: Theme.bg3; clip: true
                    border.width: wm.containsMouse ? 2 : 1; border.color: wm.containsMouse ? Theme.accent : Theme.line
                    Image { anchors { fill: parent; margins: 2 }
source: "file://" + filePath; asynchronous: true
                            sourceSize.width: 320; fillMode: Image.PreserveAspectCrop }
                    scale: wm.pressed ? 0.96 : wm.containsMouse ? 1.03 : 1
                    Behavior on scale { NumberAnimation { duration: Theme.fast; easing.type: Easing.OutCubic } }
                    MouseArea { id: wm; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor
                                onClicked: o.apply(filePath) }
                }
            }
            ScrollBar.vertical: ScrollBar {}
            PText { anchors.centerIn: parent; visible: grid.count === 0; color: Theme.muted
                    text: "No pictures here yet. Put some in ~/Pictures/Wallpapers" }
        }
    }
}
